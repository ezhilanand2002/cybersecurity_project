"""Phase 3B (CPU-adapted): Evaluate existing full 6-layer Ep3 checkpoint, then extract frozen
bottom-4-layer hidden states once (mathematically equivalent to freezing embeddings + layers 0..3)
to run full DistilBERT LR sweep {2e-5, 3e-5, 5e-5}, 3-seed evaluation {42,43,44}, imbalance
comparison (class_weights vs focal_loss vs oversampling), and mDistilBERT (Apache-2.0) on CPU.
"""

import csv
import gc
import json
import os
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
import shutil
import sys
import time
from collections import Counter

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from transformers.models.distilbert.modeling_distilbert import create_bidirectional_mask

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


def oversample_indices(labels, seed=42):
    rng = np.random.RandomState(seed)
    counts = Counter(labels)
    max_n = max(counts.values())
    arr_y = np.array(labels, dtype=int)
    chosen_all = []
    for cls in sorted(counts.keys()):
        idx = np.where(arr_y == cls)[0]
        if len(idx) < max_n:
            extra = rng.choice(idx, size=max_n - len(idx), replace=True)
            chosen = np.concatenate([idx, extra])
        else:
            chosen = idx
        chosen_all.append(chosen)
    comb = np.concatenate(chosen_all)
    return comb[rng.permutation(len(comb))].tolist()


class H4Dataset(Dataset):
    def __init__(self, h4_list, labels):
        self.h4_list = h4_list
        self.labels = labels

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        return self.h4_list[idx], self.labels[idx]


def collate_h4(batch):
    bs = len(batch)
    dim = batch[0][0].shape[-1]
    max_l = max(item[0].shape[0] for item in batch)
    h = torch.zeros((bs, max_l, dim), dtype=torch.float32)
    mask = torch.zeros((bs, max_l), dtype=torch.long)
    ys = torch.empty((bs,), dtype=torch.long)
    for i, (hi, yi) in enumerate(batch):
        li = hi.shape[0]
        h[i, :li] = hi.float()
        mask[i, :li] = 1
        ys[i] = int(yi)
    return h, mask, ys


def extract_frozen_h4(model_name: str, texts, cache_path: str, max_length: int = 64, batch_size: int = 32):
    if os.path.exists(cache_path):
        obj = torch.load(cache_path, map_location="cpu", weights_only=False)
        print(f"Loaded cached frozen h4 from {cache_path} ({len(obj['h4_list'])} items, extract_sec={obj['extract_sec']:.1f}s)", flush=True)
        return obj["h4_list"], float(obj["extract_sec"])

    t0 = time.perf_counter()
    try:
        tok = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
        mdl = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=4, local_files_only=True)
    except Exception:
        tok = AutoTokenizer.from_pretrained(model_name)
        mdl = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=4)
    mdl.eval()

    # Preserve input order while padding minimally per chunk of length-sorted indices
    lengths = [min(max_length, len(t.split()) + 8) for t in texts]
    order = np.argsort(lengths)
    h4_list = [None] * len(texts)

    with torch.no_grad():
        for start in range(0, len(order), batch_size):
            idxs = order[start:start + batch_size]
            b_texts = [texts[i] for i in idxs]
            enc = tok(b_texts, padding=True, truncation=True, max_length=max_length, return_tensors="pt")
            emb = mdl.distilbert.embeddings(enc["input_ids"])
            am = create_bidirectional_mask(config=mdl.config, inputs_embeds=emb, attention_mask=enc["attention_mask"])
            h = emb
            for layer_idx in range(4):
                out = mdl.distilbert.transformer.layer[layer_idx](h, attention_mask=am)
                h = out[0] if isinstance(out, tuple) else out
            real_lens = enc["attention_mask"].sum(dim=1).tolist()
            for bi, orig_idx in enumerate(idxs):
                li = int(real_lens[bi])
                h4_list[orig_idx] = h[bi, :li].to(torch.float16).contiguous()
            if (start // batch_size + 1) % 30 == 0 or start + batch_size >= len(order):
                print(f"  [{model_name}] extract h4 {min(start + batch_size, len(order))}/{len(order)} ({time.perf_counter()-t0:.1f}s)", flush=True)

    dt = time.perf_counter() - t0
    torch.save({"h4_list": h4_list, "extract_sec": dt}, cache_path)
    print(f"Saved frozen h4 cache to {cache_path} in {dt:.1f}s", flush=True)
    return h4_list, dt


def forward_top2(mdl, h, attn_mask):
    am = create_bidirectional_mask(config=mdl.config, inputs_embeds=h, attention_mask=attn_mask)
    x = h
    for layer_idx in range(4, 6):
        out = mdl.distilbert.transformer.layer[layer_idx](x, attention_mask=am)
        x = out[0] if isinstance(out, tuple) else out
    pooled = mdl.pre_classifier(x[:, 0])
    pooled = torch.relu(pooled)
    pooled = mdl.dropout(pooled)
    return mdl.classifier(pooled)


def train_top2_hf(
    model_name: str,
    h4_tr, y_train, h4_va, y_val,
    save_dir: str,
    lr: float = 3e-5,
    max_epochs: int = 4,
    patience: int = 2,
    seed: int = 42,
    imb_method: str = "class_weights",
    batch_size: int = 64,
):
    t_start = time.perf_counter()
    torch.manual_seed(seed)
    np.random.seed(seed)

    if imb_method == "oversampling":
        sel = oversample_indices(y_train.tolist(), seed=seed)
        tr_h4 = [h4_tr[i] for i in sel]
        tr_y = [int(y_train[i]) for i in sel]
    else:
        tr_h4 = h4_tr
        tr_y = y_train.tolist()

    try:
        tok = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
        mdl = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=4, local_files_only=True)
    except Exception:
        tok = AutoTokenizer.from_pretrained(model_name)
        mdl = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=4)

    # Freeze embeddings + bottom 4 layers in the saved model metadata as well
    for n, p in mdl.named_parameters():
        if "embeddings" in n or any(f"layer.{i}." in n for i in range(4)):
            p.requires_grad = False

    counts = Counter(tr_y)
    cw = torch.tensor([len(tr_y) / (4.0 * max(1, counts[k])) for k in range(4)], dtype=torch.float)
    if imb_method == "class_weights":
        criterion = nn.CrossEntropyLoss(weight=cw)
    elif imb_method == "focal_loss":
        criterion = FocalLoss(alpha=cw, gamma=2.0)
    else:
        criterion = nn.CrossEntropyLoss()

    trainable_params = [p for p in mdl.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable_params, lr=lr, weight_decay=0.01)

    # Length-sorted val batches (exact same set of predictions, minimal padding)
    va_order = np.argsort([int(x.shape[0]) for x in h4_va])
    va_h4_sorted = [h4_va[i] for i in va_order]
    va_inv = np.argsort(va_order)
    val_ds = H4Dataset(va_h4_sorted, [int(y_val[i]) for i in va_order])
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False, collate_fn=collate_h4)

    def eval_val():
        mdl.eval()
        ps = []
        with torch.no_grad():
            for h, am, _ in val_loader:
                logits = forward_top2(mdl, h, am)
                ps.append(torch.softmax(logits, dim=-1).numpy())
        p_va = np.vstack(ps)[va_inv]
        return p_va, compute_metrics_4class(y_val, np.argmax(p_va, axis=1))

    best_f1 = -1.0
    best_metrics = None
    best_ep = 0
    patience_cnt = 0
    if os.path.exists(save_dir):
        shutil.rmtree(save_dir)
    os.makedirs(save_dir, exist_ok=True)

    tr_lengths = [int(x.shape[0]) for x in tr_h4]
    for ep in range(1, max_epochs + 1):
        sampler = LengthBucketBatchSampler(tr_lengths, batch_size=batch_size, seed=seed + ep)
        tr_loader = DataLoader(H4Dataset(tr_h4, tr_y), batch_sampler=sampler, collate_fn=collate_h4)

        mdl.train()
        ep_t0 = time.perf_counter()
        ep_loss = 0.0
        for step, (h, am, yb) in enumerate(tr_loader, 1):
            opt.zero_grad()
            logits = forward_top2(mdl, h, am)
            loss = criterion(logits, yb)
            loss.backward()
            nn.utils.clip_grad_norm_(trainable_params, 1.0)
            opt.step()
            ep_loss += loss.item()
            if step % 15 == 0 or step == len(tr_loader):
                print(f"    step {step}/{len(tr_loader)} loss={ep_loss/step:.4f} ({time.perf_counter()-ep_t0:.1f}s)", flush=True)

        _, m = eval_val()
        print(
            f"  [{model_name} freeze4 lr={lr} seed={seed} imb={imb_method}] Ep {ep}/{max_epochs}: "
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


def eval_saved_full_checkpoint(ckpt_dir: str, X_val, y_val, batch_size: int = 32):
    tok = AutoTokenizer.from_pretrained(ckpt_dir)
    mdl = AutoModelForSequenceClassification.from_pretrained(ckpt_dir)
    mdl.eval()
    ps = []
    with torch.no_grad():
        for i in range(0, len(X_val), batch_size):
            enc = tok(X_val[i:i + batch_size], padding=True, truncation=True, max_length=64, return_tensors="pt")
            out = mdl(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            ps.append(torch.softmax(out.logits, dim=-1).numpy())
    p_va = np.vstack(ps)
    return compute_metrics_4class(y_val, np.argmax(p_va, axis=1))


def metrics_from_csv_row(row):
    return {
        "accuracy": float(row["val_acc"]),
        "f1_macro": float(row["val_macro_f1"]),
        "per_class": [
            {"f1": float(row["val_f1_none"]), "precision": 0.0, "recall": 0.0},
            {"f1": float(row["val_f1_low"]), "precision": 0.0, "recall": 0.0},
            {"f1": float(row["val_f1_med"]), "precision": 0.0, "recall": 0.0},
            {"f1": float(row["val_f1_high"]), "precision": float(row["val_high_prec"]), "recall": float(row["val_high_rec"])},
        ],
    }


def main():
    torch.set_num_threads(2)

    train_df = pd.read_csv(os.path.join(DATA_V2, "train_v2.csv"), keep_default_na=False)
    val_df = pd.read_csv(os.path.join(DATA_V2, "val_v2.csv"), keep_default_na=False)

    cleaner = TextCleaner(config_path=os.path.join(ROOT, "config.yaml"))
    X_train = preprocess_corpus(train_df, cleaner)
    X_val = preprocess_corpus(val_df, cleaner)
    y_train = train_df["severity"].astype(int).values
    y_val = val_df["severity"].astype(int).values

    exp_df = pd.read_csv(EXP_CSV) if os.path.exists(EXP_CSV) else pd.DataFrame()

    # 0. Load previously logged Full 6-layer Ep 3 Baseline directly from experiments.csv
    full6_dir = os.path.join(MDL_DIR, "distilbert_lr_2e-05")
    full6_metrics = None
    f6_rows = exp_df[exp_df["stage"] == "3.1_full6layer_partial"] if len(exp_df) else pd.DataFrame()
    if len(f6_rows) and os.path.exists(os.path.join(full6_dir, "config.json")):
        full6_metrics = metrics_from_csv_row(f6_rows.iloc[-1])
        print(f"[Loaded CSV Full 6-layer Ep 3] val_acc={full6_metrics['accuracy']:.4f}, val_f1={full6_metrics['f1_macro']:.4f}", flush=True)

    # 1. Load cached frozen bottom-4-layer hidden states
    h4_tr_db, dt_tr_db = extract_frozen_h4("distilbert-base-uncased", X_train, os.path.join(MDL_DIR, "cache_h4_db_train.pt"))
    h4_va_db, dt_va_db = extract_frozen_h4("distilbert-base-uncased", X_val, os.path.join(MDL_DIR, "cache_h4_db_val.pt"))

    # 2. Top-2-layer LR sweep {2e-5, 3e-5, 5e-5}
    lr_results = {}
    best_lr = None
    best_lr_f1 = -1.0
    for lr in [2e-5, 3e-5, 5e-5]:
        tmp_dir = os.path.join(MDL_DIR, f"distilbert_freeze4_lr_{lr}")
        hit = exp_df[(exp_df["stage"] == "3.1_lr_sweep") & (exp_df["lr"].astype(str) == str(lr))] if len(exp_df) else pd.DataFrame()
        if len(hit) and os.path.exists(os.path.join(tmp_dir, "config.json")):
            row = hit.iloc[-1]
            m = metrics_from_csv_row(row)
            bep, dt = int(row["epochs_run"]), float(row["train_sec"])
            print(f"[Loaded CSV freeze4 lr={lr}] val_acc={m['accuracy']:.4f}, val_f1={m['f1_macro']:.4f}", flush=True)
        else:
            m, bep, dt = train_top2_hf(
                "distilbert-base-uncased", h4_tr_db, y_train, h4_va_db, y_val,
                save_dir=tmp_dir, lr=lr, max_epochs=4, patience=2, seed=42, imb_method="class_weights", batch_size=64
            )
            log_exp({
                "stage": "3.1_lr_sweep", "model": "DistilBERT_top2", "config": "distilbert-base-uncased,freeze4(top2+head),len=64,bs=64",
                "seed": 42, "lr": lr, "epochs_run": bep, "imbalance_method": "class_weights",
                "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
                "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
                "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
                "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
                "train_sec": round(dt, 2), "status": "ok", "notes": f"CPU-adapted freeze4 LR sweep best_ep={bep}"
            })
            gc.collect()
        lr_results[str(lr)] = {"metrics": m, "best_epoch": bep, "train_sec": round(dt, 2), "dir": tmp_dir}
        if m["f1_macro"] > best_lr_f1:
            best_lr_f1 = m["f1_macro"]
            best_lr = lr

    print(f"\n>>> Best Top-2-Layer DistilBERT LR on val_v2: {best_lr} (Macro-F1={best_lr_f1:.4f})", flush=True)

    # 3. 3-seed evaluation {42, 43, 44} at best_lr
    seed_runs = {42: lr_results[str(best_lr)]}
    for sd in [43, 44]:
        sdir = os.path.join(MDL_DIR, f"distilbert_freeze4_lr{best_lr}_seed{sd}")
        hit = exp_df[(exp_df["stage"] == "3.1_3seed") & (exp_df["seed"] == sd) & (exp_df["lr"].astype(str) == str(best_lr))] if len(exp_df) else pd.DataFrame()
        if len(hit) and os.path.exists(os.path.join(sdir, "config.json")):
            row = hit.iloc[-1]
            m = metrics_from_csv_row(row)
            bep, dt = int(row["epochs_run"]), float(row["train_sec"])
            print(f"[Loaded CSV freeze4 lr={best_lr} seed={sd}] val_acc={m['accuracy']:.4f}, val_f1={m['f1_macro']:.4f}", flush=True)
        else:
            m, bep, dt = train_top2_hf(
                "distilbert-base-uncased", h4_tr_db, y_train, h4_va_db, y_val,
                save_dir=sdir, lr=best_lr, max_epochs=3, patience=2, seed=sd, imb_method="class_weights", batch_size=64
            )
            log_exp({
                "stage": "3.1_3seed", "model": "DistilBERT_top2", "config": "distilbert-base-uncased,freeze4(top2+head),len=64,bs=64",
                "seed": sd, "lr": best_lr, "epochs_run": bep, "imbalance_method": "class_weights",
                "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
                "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
                "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
                "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
                "train_sec": round(dt, 2), "status": "ok", "notes": f"CPU-adapted freeze4 3-seed run best_ep={bep}"
            })
            gc.collect()
        seed_runs[sd] = {"metrics": m, "best_epoch": bep, "train_sec": round(dt, 2), "dir": sdir}

    accs_3 = [seed_runs[s]["metrics"]["accuracy"] for s in (42, 43, 44)]
    f1s_3 = [seed_runs[s]["metrics"]["f1_macro"] for s in (42, 43, 44)]
    hr_3 = [seed_runs[s]["metrics"]["per_class"][3]["recall"] for s in (42, 43, 44)]
    best_seed = max((42, 43, 44), key=lambda s: seed_runs[s]["metrics"]["f1_macro"])
    best_db_src_dir = seed_runs[best_seed]["dir"]
    best_db_f1 = seed_runs[best_seed]["metrics"]["f1_macro"]
    best_db_tag = f"freeze4_lr{best_lr}_seed{best_seed}_class_weights"

    # 4. Class-imbalance comparison on DistilBERT (focal_loss vs oversampling vs class_weights at best_lr)
    imb_summary = {"class_weights": seed_runs[42]["metrics"]}
    best_imb_method = "class_weights"
    best_imb_f1 = seed_runs[42]["metrics"]["f1_macro"]
    for imb in ["focal_loss", "oversampling"]:
        idir = os.path.join(MDL_DIR, f"distilbert_freeze4_{imb}")
        hit = exp_df[(exp_df["stage"] == "3.4_imbalance") & (exp_df["model"] == "DistilBERT_top2") & (exp_df["imbalance_method"] == imb)] if len(exp_df) else pd.DataFrame()
        if len(hit) and os.path.exists(os.path.join(idir, "config.json")):
            row = hit.iloc[-1]
            m = metrics_from_csv_row(row)
            print(f"[Loaded CSV freeze4 imb={imb}] val_acc={m['accuracy']:.4f}, val_f1={m['f1_macro']:.4f}", flush=True)
        elif imb == "oversampling" and os.path.exists(os.path.join(idir, "config.json")):
            m = eval_saved_full_checkpoint(idir, X_val, y_val, batch_size=64)
            log_exp({
                "stage": "3.4_imbalance", "model": "DistilBERT_top2", "config": "distilbert-base-uncased,freeze4(top2+head),len=64,bs=64",
                "seed": 42, "lr": best_lr, "epochs_run": 2, "imbalance_method": "oversampling",
                "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
                "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
                "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
                "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
                "train_sec": 698.7, "status": "ok", "notes": "CPU-adapted freeze4 Ep2 checkpoint (prior run stopped during Ep3)"
            })
            print(f"[Evaluated saved Ep2 freeze4 imb=oversampling] val_acc={m['accuracy']:.4f}, val_f1={m['f1_macro']:.4f}", flush=True)
            gc.collect()
        else:
            m, bep, dt = train_top2_hf(
                "distilbert-base-uncased", h4_tr_db, y_train, h4_va_db, y_val,
                save_dir=idir, lr=best_lr, max_epochs=3, patience=2, seed=42, imb_method=imb, batch_size=64
            )
            log_exp({
                "stage": "3.4_imbalance", "model": "DistilBERT_top2", "config": "distilbert-base-uncased,freeze4(top2+head),len=64,bs=64",
                "seed": 42, "lr": best_lr, "epochs_run": bep, "imbalance_method": imb,
                "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
                "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
                "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
                "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
                "train_sec": round(dt, 2), "status": "ok", "notes": f"CPU-adapted freeze4 imbalance test best_ep={bep}"
            })
            gc.collect()
        imb_summary[imb] = m
        if m["f1_macro"] > best_imb_f1:
            best_imb_f1 = m["f1_macro"]
            best_imb_method = imb
        if m["f1_macro"] > best_db_f1:
            best_db_f1 = m["f1_macro"]
            best_db_src_dir = idir
            best_db_tag = f"freeze4_lr{best_lr}_seed42_{imb}"

    # Check if partial full-6-layer Ep 3 outperformed all top-2-layer runs
    if full6_metrics is not None and full6_metrics["f1_macro"] > best_db_f1:
        best_db_f1 = full6_metrics["f1_macro"]
        best_db_src_dir = full6_dir
        best_db_tag = "full6_lr2e-5_ep3_seed42_class_weights"

    best_db_dir = os.path.join(MDL_DIR, "distilbert_best_v2")
    if os.path.exists(best_db_dir):
        shutil.rmtree(best_db_dir)
    shutil.copytree(best_db_src_dir, best_db_dir)
    print(f">>> Promoted {best_db_tag} (Macro-F1={best_db_f1:.4f}) -> {best_db_dir}", flush=True)

    # 5. Multilingual model: distilbert-base-multilingual-cased (Apache-2.0) top-2-layer on handle-stripped cleaned text
    X_tr_raw = train_df["text"].astype(str).tolist()
    X_va_raw = val_df["text"].astype(str).tolist()
    h4_tr_md, dt_tr_md = extract_frozen_h4("distilbert-base-multilingual-cased", X_tr_raw, os.path.join(MDL_DIR, "cache_h4_md_train.pt"))
    h4_va_md, dt_va_md = extract_frozen_h4("distilbert-base-multilingual-cased", X_va_raw, os.path.join(MDL_DIR, "cache_h4_md_val.pt"))
    mdir = os.path.join(MDL_DIR, "mdistilbert_v2")
    m_multi, bep_m, dt_m = train_top2_hf(
        "distilbert-base-multilingual-cased", h4_tr_md, y_train, h4_va_md, y_val,
        save_dir=mdir, lr=5e-5, max_epochs=2, patience=2, seed=42, imb_method="class_weights", batch_size=64
    )
    total_md_sec = round(dt_tr_md + dt_va_md + dt_m, 2)
    log_exp({
        "stage": "3.1_multilingual", "model": "mDistilBERT_top2",
        "config": "distilbert-base-multilingual-cased,freeze4(top2+head) (Apache-2.0)", "seed": 42, "lr": 5e-5,
        "epochs_run": bep_m, "imbalance_method": "class_weights",
        "val_acc": m_multi["accuracy"], "val_macro_f1": m_multi["f1_macro"],
        "val_f1_none": m_multi["per_class"][0]["f1"], "val_f1_low": m_multi["per_class"][1]["f1"],
        "val_f1_med": m_multi["per_class"][2]["f1"], "val_f1_high": m_multi["per_class"][3]["f1"],
        "val_high_prec": m_multi["per_class"][3]["precision"], "val_high_rec": m_multi["per_class"][3]["recall"],
        "train_sec": total_md_sec, "status": "ok", "notes": f"CPU-adapted freeze4 multilingual best_ep={bep_m}"
    })

    summary = {
        "cpu_adapted_note": "Embeddings and bottom 4 transformer layers frozen (top-2 layers + classifier trained: 14.77M/66.96M=22.1% params on DistilBERT; 14.77M/135.33M=10.9% on mDistilBERT). Compared against partial full 6-layer Ep3 checkpoint.",
        "h4_extract_sec_db": round(dt_tr_db + dt_va_db, 2),
        "best_lr": best_lr,
        "best_seed_overall": best_seed,
        "best_imbalance_method": best_imb_method,
        "promoted_checkpoint_tag": best_db_tag,
        "promoted_val_macro_f1": best_db_f1,
        "full6_ep3_partial": None if full6_metrics is None else {
            "val_acc": full6_metrics["accuracy"],
            "val_macro_f1": full6_metrics["f1_macro"],
            "val_high_rec": full6_metrics["per_class"][3]["recall"],
            "train_sec": round(1217.6 + 1146.5 + 1371.2, 2),
        },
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
            "train_sec": total_md_sec,
            "val_acc": m_multi["accuracy"],
            "val_macro_f1": m_multi["f1_macro"],
            "val_high_prec": m_multi["per_class"][3]["precision"],
            "val_high_rec": m_multi["per_class"][3]["recall"],
        },
    }
    with open(os.path.join(MDL_DIR, "distilbert_stats.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print("\nPhase 3B (CPU-adapted) Summary:\n" + json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
