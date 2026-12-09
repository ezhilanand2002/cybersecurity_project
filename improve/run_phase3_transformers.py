"""Phase 3B: DistilBERT LR sweep {2e-5, 3e-5, 5e-5}, 3-seed evaluation, imbalance comparison, and multilingual mDistilBERT."""

import csv
import json
import os
import shutil
import sys
import time
from collections import Counter

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = r"C:\cyberbullying-detection-system"
sys.path.insert(0, ROOT)

from src.models.train_severity_pipeline import (
    HF4ClassDataset,
    LengthBucketBatchSampler,
    compute_metrics_4class,
    preprocess_corpus,
)
from src.preprocessing.clean_text import TextCleaner

DATA_V2 = os.path.join(ROOT, "data_v2")
IMP_DIR = os.path.join(ROOT, "improve")
MDL_DIR = os.path.join(IMP_DIR, "models_v2")
EXP_CSV = os.path.join(IMP_DIR, "experiments.csv")


def log_exp(row: dict):
    fieldnames = [
        "stage", "model", "config", "seed", "lr", "epochs_run", "imbalance_method",
        "val_acc", "val_macro_f1", "val_f1_none", "val_f1_low", "val_f1_med", "val_f1_high",
        "val_high_prec", "val_high_rec", "train_sec", "status", "notes"
    ]
    exists = os.path.exists(EXP_CSV)
    with open(EXP_CSV, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        if not exists:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in fieldnames})


class FocalLoss(nn.Module):
    def __init__(self, alpha=None, gamma: float = 2.0):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma

    def forward(self, logits, targets):
        ce = F.cross_entropy(logits, targets, weight=self.alpha, reduction="none")
        pt = torch.exp(-F.cross_entropy(logits, targets, reduction="none"))
        return (((1.0 - pt) ** self.gamma) * ce).mean()


def oversample_xy(texts, labels, seed=42):
    rng = np.random.RandomState(seed)
    counts = Counter(labels)
    max_n = max(counts.values())
    out_t, out_y = [], []
    arr_t = np.array(texts, dtype=object)
    arr_y = np.array(labels, dtype=int)
    for cls in sorted(counts.keys()):
        idx = np.where(arr_y == cls)[0]
        if len(idx) < max_n:
            extra = rng.choice(idx, size=max_n - len(idx), replace=True)
            chosen = np.concatenate([idx, extra])
        else:
            chosen = idx
        out_t.extend(arr_t[chosen].tolist())
        out_y.extend(arr_y[chosen].tolist())
    perm = rng.permutation(len(out_t))
    return [out_t[i] for i in perm], [int(out_y[i]) for i in perm]


def train_hf_run(
    model_name: str,
    X_train, y_train, X_val, y_val,
    save_dir: str,
    lr: float = 3e-5,
    max_epochs: int = 6,
    patience: int = 2,
    seed: int = 42,
    imb_method: str = "class_weights",
    max_length: int = 64,
    batch_size: int = 32,
):
    t_start = time.perf_counter()
    torch.manual_seed(seed)
    np.random.seed(seed)

    if imb_method == "oversampling":
        tr_texts, tr_labels = oversample_xy(X_train, y_train.tolist(), seed=seed)
    else:
        tr_texts, tr_labels = list(X_train), y_train.tolist()

    tok = AutoTokenizer.from_pretrained(model_name)
    mdl = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=4)

    counts = Counter(tr_labels)
    cw = torch.tensor([len(tr_labels) / (4.0 * max(1, counts[k])) for k in range(4)], dtype=torch.float)
    if imb_method == "class_weights":
        criterion = nn.CrossEntropyLoss(weight=cw)
    elif imb_method == "focal_loss":
        criterion = FocalLoss(alpha=cw, gamma=2.0)
    else:
        criterion = nn.CrossEntropyLoss()

    opt = torch.optim.AdamW(mdl.parameters(), lr=lr, weight_decay=0.01)

    def collate_fn(batch):
        b_texts = [b[0] for b in batch]
        b_labels = torch.tensor([b[1] for b in batch], dtype=torch.long)
        enc = tok(b_texts, padding=True, truncation=True, max_length=max_length, return_tensors="pt")
        enc["labels"] = b_labels
        return enc

    val_loader = DataLoader(HF4ClassDataset(list(X_val), y_val.tolist()), batch_size=batch_size, shuffle=False, collate_fn=collate_fn)

    def eval_val():
        mdl.eval()
        ps = []
        with torch.no_grad():
            for b in val_loader:
                out = mdl(input_ids=b["input_ids"], attention_mask=b["attention_mask"])
                ps.append(torch.softmax(out.logits, dim=-1).numpy())
        p_va = np.vstack(ps)
        return p_va, compute_metrics_4class(y_val, np.argmax(p_va, axis=1))

    best_f1 = -1.0
    best_metrics = None
    best_ep = 0
    patience_cnt = 0
    if os.path.exists(save_dir):
        shutil.rmtree(save_dir)
    os.makedirs(save_dir, exist_ok=True)

    for ep in range(1, max_epochs + 1):
        tr_lengths = [len(t.split()) for t in tr_texts]
        sampler = LengthBucketBatchSampler(tr_lengths, batch_size=batch_size, seed=seed + ep)
        tr_loader = DataLoader(HF4ClassDataset(tr_texts, tr_labels), batch_sampler=sampler, collate_fn=collate_fn)

        mdl.train()
        ep_t0 = time.perf_counter()
        ep_loss = 0.0
        for step, b in enumerate(tr_loader, 1):
            opt.zero_grad()
            out = mdl(input_ids=b["input_ids"], attention_mask=b["attention_mask"])
            loss = criterion(out.logits, b["labels"])
            loss.backward()
            nn.utils.clip_grad_norm_(mdl.parameters(), 1.0)
            opt.step()
            ep_loss += loss.item()
            if step % 35 == 0 or step == len(tr_loader):
                print(f"    step {step}/{len(tr_loader)} loss={ep_loss/step:.4f} ({time.perf_counter()-ep_t0:.1f}s)", flush=True)

        p_va, m = eval_val()
        print(
            f"  [{model_name} lr={lr} seed={seed} imb={imb_method}] Ep {ep}/{max_epochs}: "
            f"loss={ep_loss/len(tr_loader):.4f}, val_acc={m['accuracy']:.4f}, val_f1={m['f1_macro']:.4f} ({time.perf_counter()-ep_t0:.1f}s)",
            flush=True,
        )
        if m["f1_macro"] > best_f1:
            best_f1 = m["f1_macro"]
            best_metrics = m
            best_ep = ep
            patience_cnt = 0
            mdl.save_pretrained(save_dir)
            tok.save_pretrained(save_dir)
        else:
            patience_cnt += 1
            if patience_cnt >= patience:
                print(f"  Early stopping at epoch {ep} (best_ep={best_ep}, best_f1={best_f1:.4f})", flush=True)
                break

    total_sec = time.perf_counter() - t_start
    return best_metrics, best_ep, total_sec


def main():
    torch.set_num_threads(min(4, os.cpu_count() or 4))

    train_df = pd.read_csv(os.path.join(DATA_V2, "train_v2.csv"), keep_default_na=False)
    val_df = pd.read_csv(os.path.join(DATA_V2, "val_v2.csv"), keep_default_na=False)

    cleaner = TextCleaner(config_path=os.path.join(ROOT, "config.yaml"))
    X_train = preprocess_corpus(train_df, cleaner)
    X_val = preprocess_corpus(val_df, cleaner)
    y_train = train_df["severity"].astype(int).values
    y_val = val_df["severity"].astype(int).values

    # 1. DistilBERT LR sweep: {2e-5, 3e-5, 5e-5}, up to 6 epochs, early stopping patience=2
    lr_results = {}
    best_lr = None
    best_lr_f1 = -1.0
    for lr in [2e-5, 3e-5, 5e-5]:
        tmp_dir = os.path.join(MDL_DIR, f"distilbert_lr_{lr}")
        m, bep, dt = train_hf_run(
            "distilbert-base-uncased", X_train, y_train, X_val, y_val,
            save_dir=tmp_dir, lr=lr, max_epochs=6, patience=2, seed=42, imb_method="class_weights"
        )
        lr_results[str(lr)] = {"metrics": m, "best_epoch": bep, "train_sec": round(dt, 2), "dir": tmp_dir}
        log_exp({
            "stage": "3.1_lr_sweep", "model": "DistilBERT", "config": "distilbert-base-uncased,len=64,bs=32",
            "seed": 42, "lr": lr, "epochs_run": bep, "imbalance_method": "class_weights",
            "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
            "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
            "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
            "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
            "train_sec": round(dt, 2), "status": "ok", "notes": f"LR sweep best_ep={bep}"
        })
        if m["f1_macro"] > best_lr_f1:
            best_lr_f1 = m["f1_macro"]
            best_lr = lr

    print(f"\n>>> Best DistilBERT LR on val_v2: {best_lr} (Macro-F1={best_lr_f1:.4f})", flush=True)

    # 2. Additional 2 seeds (43, 44) at best_lr for 3-seed mean/std
    seed_runs = {42: lr_results[str(best_lr)]}
    for sd in [43, 44]:
        sdir = os.path.join(MDL_DIR, f"distilbert_lr{best_lr}_seed{sd}")
        m, bep, dt = train_hf_run(
            "distilbert-base-uncased", X_train, y_train, X_val, y_val,
            save_dir=sdir, lr=best_lr, max_epochs=6, patience=2, seed=sd, imb_method="class_weights"
        )
        seed_runs[sd] = {"metrics": m, "best_epoch": bep, "train_sec": round(dt, 2), "dir": sdir}
        log_exp({
            "stage": "3.1_3seed", "model": "DistilBERT", "config": "distilbert-base-uncased,len=64,bs=32",
            "seed": sd, "lr": best_lr, "epochs_run": bep, "imbalance_method": "class_weights",
            "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
            "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
            "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
            "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
            "train_sec": round(dt, 2), "status": "ok", "notes": f"3-seed run best_ep={bep}"
        })

    accs_3 = [seed_runs[s]["metrics"]["accuracy"] for s in (42, 43, 44)]
    f1s_3 = [seed_runs[s]["metrics"]["f1_macro"] for s in (42, 43, 44)]
    hr_3 = [seed_runs[s]["metrics"]["per_class"][3]["recall"] for s in (42, 43, 44)]
    best_seed = max((42, 43, 44), key=lambda s: seed_runs[s]["metrics"]["f1_macro"])
    best_db_dir = os.path.join(MDL_DIR, "distilbert_best_v2")
    if os.path.exists(best_db_dir):
        shutil.rmtree(best_db_dir)
    shutil.copytree(seed_runs[best_seed]["dir"], best_db_dir)

    # 3. Class-imbalance comparison on DistilBERT (focal_loss vs oversampling vs class_weights at best_lr)
    imb_summary = {"class_weights": seed_runs[42]["metrics"]}
    best_imb_method = "class_weights"
    best_imb_f1 = seed_runs[42]["metrics"]["f1_macro"]
    for imb in ["focal_loss", "oversampling"]:
        idir = os.path.join(MDL_DIR, f"distilbert_{imb}")
        m, bep, dt = train_hf_run(
            "distilbert-base-uncased", X_train, y_train, X_val, y_val,
            save_dir=idir, lr=best_lr, max_epochs=5, patience=2, seed=42, imb_method=imb
        )
        imb_summary[imb] = m
        log_exp({
            "stage": "3.4_imbalance", "model": "DistilBERT", "config": "distilbert-base-uncased,len=64,bs=32",
            "seed": 42, "lr": best_lr, "epochs_run": bep, "imbalance_method": imb,
            "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
            "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
            "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
            "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
            "train_sec": round(dt, 2), "status": "ok", "notes": f"Imbalance test best_ep={bep}"
        })
        if m["f1_macro"] > best_imb_f1 and m["f1_macro"] > seed_runs[best_seed]["metrics"]["f1_macro"]:
            best_imb_f1 = m["f1_macro"]
            best_imb_method = imb
            if os.path.exists(best_db_dir):
                shutil.rmtree(best_db_dir)
            shutil.copytree(idir, best_db_dir)

    # 4. Multilingual model: distilbert-base-multilingual-cased (Apache-2.0) on handle-stripped cleaned text
    # Pass raw cleaned text (without aggressive English-only stopword stripping removing short tokens, preserving casing/Tamil script!)
    X_tr_raw = train_df["text"].astype(str).tolist()
    X_va_raw = val_df["text"].astype(str).tolist()
    mdir = os.path.join(MDL_DIR, "mdistilbert_v2")
    m_multi, bep_m, dt_m = train_hf_run(
        "distilbert-base-multilingual-cased", X_tr_raw, y_train, X_va_raw, y_val,
        save_dir=mdir, lr=3e-5, max_epochs=4, patience=2, seed=42, imb_method="class_weights"
    )
    log_exp({
        "stage": "3.1_multilingual", "model": "mDistilBERT",
        "config": "distilbert-base-multilingual-cased (Apache-2.0)", "seed": 42, "lr": 3e-5,
        "epochs_run": bep_m, "imbalance_method": "class_weights",
        "val_acc": m_multi["accuracy"], "val_macro_f1": m_multi["f1_macro"],
        "val_f1_none": m_multi["per_class"][0]["f1"], "val_f1_low": m_multi["per_class"][1]["f1"],
        "val_f1_med": m_multi["per_class"][2]["f1"], "val_f1_high": m_multi["per_class"][3]["f1"],
        "val_high_prec": m_multi["per_class"][3]["precision"], "val_high_rec": m_multi["per_class"][3]["recall"],
        "train_sec": round(dt_m, 2), "status": "ok", "notes": f"Multilingual CPU run best_ep={bep_m}"
    })

    summary = {
        "best_lr": best_lr,
        "best_seed_overall": best_seed,
        "best_imbalance_method": best_imb_method,
        "distilbert_3seed_stats": {
            "seeds": [42, 43, 44],
            "val_acc_mean": round(float(np.mean(accs_3)), 4),
            "val_acc_std": round(float(np.std(accs_3, ddof=1)), 4),
            "val_macro_f1_mean": round(float(np.mean(f1s_3)), 4),
            "val_macro_f1_std": round(float(np.std(f1s_3, ddof=1)), 4),
            "val_high_rec_mean": round(float(np.mean(hr_3)), 4),
            "val_high_rec_std": round(float(np.std(hr_3, ddof=1)), 4),
        },
        "lr_sweep": {k: {"best_epoch": v["best_epoch"], "train_sec": v["train_sec"], "val_acc": v["metrics"]["accuracy"], "val_macro_f1": v["metrics"]["f1_macro"]} for k, v in lr_results.items()},
        "imbalance_comparison": {k: {"val_acc": v["accuracy"], "val_macro_f1": v["f1_macro"], "val_high_rec": v["per_class"][3]["recall"]} for k, v in imb_summary.items()},
        "mdistilbert": {
            "model_id": "distilbert-base-multilingual-cased",
            "license": "Apache-2.0",
            "best_epoch": bep_m,
            "train_sec": round(dt_m, 2),
            "val_acc": m_multi["accuracy"],
            "val_macro_f1": m_multi["f1_macro"],
            "val_high_prec": m_multi["per_class"][3]["precision"],
            "val_high_rec": m_multi["per_class"][3]["recall"],
        },
    }
    with open(os.path.join(MDL_DIR, "distilbert_stats.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print("\nPhase 3B Summary:\n" + json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
