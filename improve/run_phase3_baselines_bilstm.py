"""Phase 3A: Retrain TF-IDF baselines (LR/SVM/RF) and BiLSTM on data_v2 + class-imbalance comparison on validation."""

import csv
import json
import os
import pickle
import re
import sys
import time
from collections import Counter

import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.svm import SVC
from torch.utils.data import DataLoader

ROOT = r"C:\cyberbullying-detection-system"
sys.path.insert(0, ROOT)

from src.models.deep_learning import BiLSTMClassifier, TextDataset, Vocabulary
from src.models.train_severity_pipeline import compute_metrics_4class, preprocess_corpus
from src.preprocessing.clean_text import TextCleaner

DATA_V2 = os.path.join(ROOT, "data_v2")
IMP_DIR = os.path.join(ROOT, "improve")
MDL_DIR = os.path.join(IMP_DIR, "models_v2")
os.makedirs(MDL_DIR, exist_ok=True)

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
    return [out_t[i] for i in perm], [out_y[i] for i in perm]


def train_bilstm_variant(X_tr, y_tr, X_va, y_va, imb_method="class_weights", seed=42):
    t0 = time.perf_counter()
    torch.manual_seed(seed)
    np.random.seed(seed)

    if imb_method == "oversampling":
        tr_texts, tr_labels = oversample_xy(X_tr, y_tr.tolist(), seed=seed)
    else:
        tr_texts, tr_labels = X_tr, y_tr.tolist()

    vocab = Vocabulary(min_freq=2)
    vocab.build_vocab(X_tr)
    max_seq_len = 64
    tr_dl = DataLoader(TextDataset(tr_texts, tr_labels, vocab, max_len=max_seq_len), batch_size=32, shuffle=True)
    va_dl = DataLoader(TextDataset(X_va, y_va.tolist(), vocab, max_len=max_seq_len), batch_size=32, shuffle=False)

    counts = Counter(tr_labels)
    cw = torch.tensor([len(tr_labels) / (4.0 * max(1, counts[k])) for k in range(4)], dtype=torch.float)
    bilstm = BiLSTMClassifier(vocab_size=len(vocab), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3)

    if imb_method == "class_weights":
        criterion = nn.CrossEntropyLoss(weight=cw)
    elif imb_method == "focal_loss":
        criterion = FocalLoss(alpha=cw, gamma=2.0)
    else:  # oversampling -> unweighted CE on balanced data
        criterion = nn.CrossEntropyLoss()

    opt = torch.optim.AdamW(bilstm.parameters(), lr=1e-3, weight_decay=1e-4)
    best_f1 = -1.0
    best_state = None
    best_ep = 0
    patience_cnt = 0

    for ep in range(1, 16):
        bilstm.train()
        for xb, yb in tr_dl:
            opt.zero_grad()
            loss = criterion(bilstm(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(bilstm.parameters(), 1.0)
            opt.step()

        bilstm.eval()
        ps = []
        with torch.no_grad():
            for xb, _ in va_dl:
                ps.append(torch.softmax(bilstm(xb), dim=-1).numpy())
        p_va = np.vstack(ps)
        preds = np.argmax(p_va, axis=1)
        m = compute_metrics_4class(y_va, preds)
        if m["f1_macro"] > best_f1:
            best_f1 = m["f1_macro"]
            best_ep = ep
            best_state = {k: v.clone() for k, v in bilstm.state_dict().items()}
            patience_cnt = 0
        else:
            patience_cnt += 1
            if patience_cnt >= 3:
                break

    bilstm.load_state_dict(best_state)
    bilstm.eval()
    ps = []
    with torch.no_grad():
        for xb, _ in va_dl:
            ps.append(torch.softmax(bilstm(xb), dim=-1).numpy())
    p_va = np.vstack(ps)
    m = compute_metrics_4class(y_va, np.argmax(p_va, axis=1))
    dt = time.perf_counter() - t0
    return bilstm, vocab, m, p_va, best_ep, dt


def main():
    torch.set_num_threads(min(4, os.cpu_count() or 4))
    if os.path.exists(EXP_CSV):
        os.remove(EXP_CSV)

    train_df = pd.read_csv(os.path.join(DATA_V2, "train_v2.csv"), keep_default_na=False)
    val_df = pd.read_csv(os.path.join(DATA_V2, "val_v2.csv"), keep_default_na=False)

    cleaner = TextCleaner(config_path=os.path.join(ROOT, "config.yaml"))
    X_train = preprocess_corpus(train_df, cleaner)
    X_val = preprocess_corpus(val_df, cleaner)
    y_train = train_df["severity"].astype(int).values
    y_val = val_df["severity"].astype(int).values

    # 1. TF-IDF Feature Variants + Baseline Classifiers (tune solely on val_v2)
    vec_configs = [
        ("word_5k", TfidfVectorizer(max_features=5000, ngram_range=(1, 2), sublinear_tf=True)),
        ("word_10k", TfidfVectorizer(max_features=10000, ngram_range=(1, 2), sublinear_tf=True)),
        ("word_char_12k", TfidfVectorizer(max_features=12000, ngram_range=(1, 3), analyzer="char_wb", sublinear_tf=True)),
    ]

    best_lr_f1 = -1.0
    best_lr_bundle = None
    best_word_tfidf = None

    for vname, vec in vec_configs:
        t0 = time.perf_counter()
        Xtr_v = vec.fit_transform(X_train)
        Xva_v = vec.transform(X_val)

        lr = LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=42)
        lr.fit(Xtr_v, y_train)
        m_lr = compute_metrics_4class(y_val, lr.predict(Xva_v))
        dt = time.perf_counter() - t0
        log_exp({
            "stage": "3.1_baseline", "model": "LogisticRegression", "config": vname, "seed": 42,
            "lr": "C=1.0", "epochs_run": 1, "imbalance_method": "class_weights",
            "val_acc": m_lr["accuracy"], "val_macro_f1": m_lr["f1_macro"],
            "val_f1_none": m_lr["per_class"][0]["f1"], "val_f1_low": m_lr["per_class"][1]["f1"],
            "val_f1_med": m_lr["per_class"][2]["f1"], "val_f1_high": m_lr["per_class"][3]["f1"],
            "val_high_prec": m_lr["per_class"][3]["precision"], "val_high_rec": m_lr["per_class"][3]["recall"],
            "train_sec": round(dt, 2), "status": "ok", "notes": "Val comparison"
        })
        print(f"[LR {vname}] val_acc={m_lr['accuracy']:.4f}, val_macro_f1={m_lr['f1_macro']:.4f}", flush=True)
        if m_lr["f1_macro"] > best_lr_f1:
            best_lr_f1 = m_lr["f1_macro"]
            best_lr_bundle = (vname, vec, lr)

    # Save best LR + best word TF-IDF SVM & RF (using word_10k for standard word-level SVM/RF)
    vname_best, vec_best, lr_best = best_lr_bundle
    joblib.dump(vec_best, os.path.join(MDL_DIR, "vectorizer_v2.joblib"))
    joblib.dump(lr_best, os.path.join(MDL_DIR, "best_lr_v2.joblib"))

    # Also test oversampling vs class_weights for best LR
    Xtr_os, ytr_os = oversample_xy(X_train, y_train.tolist(), seed=42)
    t0 = time.perf_counter()
    lr_os = LogisticRegression(class_weight=None, C=1.0, max_iter=1000, random_state=42)
    lr_os.fit(vec_best.transform(Xtr_os), ytr_os)
    m_lr_os = compute_metrics_4class(y_val, lr_os.predict(vec_best.transform(X_val)))
    log_exp({
        "stage": "3.4_imbalance", "model": "LogisticRegression", "config": vname_best, "seed": 42,
        "lr": "C=1.0", "epochs_run": 1, "imbalance_method": "oversampling",
        "val_acc": m_lr_os["accuracy"], "val_macro_f1": m_lr_os["f1_macro"],
        "val_f1_none": m_lr_os["per_class"][0]["f1"], "val_f1_low": m_lr_os["per_class"][1]["f1"],
        "val_f1_med": m_lr_os["per_class"][2]["f1"], "val_f1_high": m_lr_os["per_class"][3]["f1"],
        "val_high_prec": m_lr_os["per_class"][3]["precision"], "val_high_rec": m_lr_os["per_class"][3]["recall"],
        "train_sec": round(time.perf_counter() - t0, 2), "status": "ok", "notes": "Imbalance comparison"
    })
    print(f"[LR {vname_best} oversampling] val_acc={m_lr_os['accuracy']:.4f}, val_macro_f1={m_lr_os['f1_macro']:.4f}", flush=True)

    # SVM & RF on best vectorizer
    Xtr_b = vec_best.transform(X_train)
    Xva_b = vec_best.transform(X_val)
    for name, clf in [
        ("LinearSVM", SVC(kernel="linear", C=1.0, class_weight="balanced", probability=True, random_state=42)),
        ("RandomForest", RandomForestClassifier(n_estimators=150, max_depth=25, class_weight="balanced", random_state=42)),
    ]:
        t0 = time.perf_counter()
        clf.fit(Xtr_b, y_train)
        m = compute_metrics_4class(y_val, clf.predict(Xva_b))
        dt = time.perf_counter() - t0
        log_exp({
            "stage": "3.1_baseline", "model": name, "config": vname_best, "seed": 42,
            "lr": "default", "epochs_run": 1, "imbalance_method": "class_weights",
            "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
            "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
            "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
            "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
            "train_sec": round(dt, 2), "status": "ok", "notes": "Val baseline"
        })
        joblib.dump(clf, os.path.join(MDL_DIR, f"best_{name.lower()}_v2.joblib"))
        print(f"[{name} {vname_best}] val_acc={m['accuracy']:.4f}, val_macro_f1={m['f1_macro']:.4f}", flush=True)

    # 2. BiLSTM across 3 imbalance methods (Phase 3.1 & 3.4)
    best_dl_f1 = -1.0
    for imb in ["class_weights", "focal_loss", "oversampling"]:
        mdl, vocab, m, p_va, best_ep, dt = train_bilstm_variant(X_train, y_train, X_val, y_val, imb_method=imb, seed=42)
        log_exp({
            "stage": "3.4_imbalance" if imb != "class_weights" else "3.1_bilstm",
            "model": "BiLSTM", "config": f"vocab={len(vocab)},len=64", "seed": 42,
            "lr": "1e-3", "epochs_run": best_ep, "imbalance_method": imb,
            "val_acc": m["accuracy"], "val_macro_f1": m["f1_macro"],
            "val_f1_none": m["per_class"][0]["f1"], "val_f1_low": m["per_class"][1]["f1"],
            "val_f1_med": m["per_class"][2]["f1"], "val_f1_high": m["per_class"][3]["f1"],
            "val_high_prec": m["per_class"][3]["precision"], "val_high_rec": m["per_class"][3]["recall"],
            "train_sec": round(dt, 2), "status": "ok", "notes": f"best_epoch={best_ep}"
        })
        print(f"[BiLSTM {imb}] val_acc={m['accuracy']:.4f}, val_macro_f1={m['f1_macro']:.4f}, ep={best_ep}, dt={dt:.1f}s", flush=True)
        if m["f1_macro"] > best_dl_f1:
            best_dl_f1 = m["f1_macro"]
            torch.save(mdl.state_dict(), os.path.join(MDL_DIR, "best_bilstm_v2.pt"))
            with open(os.path.join(MDL_DIR, "vocab_v2.pkl"), "wb") as f:
                pickle.dump(vocab, f)
            with open(os.path.join(MDL_DIR, "bilstm_best_config.json"), "w") as f:
                json.dump({"imbalance_method": imb, "vocab_size": len(vocab), "best_epoch": best_ep, "val_macro_f1": m["f1_macro"]}, f, indent=2)

    print("Phase 3A complete. Best LR vec:", vname_best, "Best BiLSTM F1:", best_dl_f1)


if __name__ == "__main__":
    main()
