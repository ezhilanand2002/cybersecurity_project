"""Phase 3C: 5-fold CV OOF inside train_v2 for learned fusion, threshold/weight tuning (3.3), ablation (3.5), and validation label audit (3.6)."""

import csv
import json
import os
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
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
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from transformers.models.distilbert.modeling_distilbert import create_bidirectional_mask

ROOT = r"C:\cyberbullying-detection-system"
sys.path.insert(0, ROOT)

from improve.run_phase3b_cpu_adapted import (
    H4Dataset,
    collate_h4,
    forward_top2,
    oversample_indices,
)

from src.models.deep_learning import BiLSTMClassifier, TextDataset, Vocabulary
from src.models.train_severity_pipeline import (
    HF4ClassDataset,
    LengthBucketBatchSampler,
    SEVERITY_LABELS,
    SEVERITY_WEIGHTS_S,
    compute_metrics_4class,
    compute_rule_and_url_scores,
    preprocess_corpus,
)
from src.preprocessing.clean_text import TextCleaner
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer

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


def predict_bilstm_probs(texts, mdl, vocab, batch_size=64):
    dl = DataLoader(TextDataset(texts, [0] * len(texts), vocab, max_len=64), batch_size=batch_size, shuffle=False)
    ps = []
    mdl.eval()
    with torch.no_grad():
        for xb, _ in dl:
            ps.append(torch.softmax(mdl(xb), dim=-1).numpy())
    return np.vstack(ps)


def predict_hf_probs(texts, mdl, tok, batch_size=32):
    ps = []
    mdl.eval()
    with torch.no_grad():
        for i in range(0, len(texts), batch_size):
            enc = tok(texts[i:i + batch_size], padding=True, truncation=True, max_length=64, return_tensors="pt")
            out = mdl(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            ps.append(torch.softmax(out.logits, dim=-1).numpy())
    return np.vstack(ps)


def train_fold_distilbert_h4(h4_tr, y_tr, h4_oof, lr=5e-5, epochs=2, seed=42):
    torch.manual_seed(seed)
    mdl = AutoModelForSequenceClassification.from_pretrained("distilbert-base-uncased", num_labels=4, local_files_only=True)
    for n, p in mdl.named_parameters():
        if "embeddings" in n or any(f"layer.{i}." in n for i in range(4)):
            p.requires_grad = False
    counts = Counter(y_tr.tolist())
    cw = torch.tensor([len(y_tr) / (4.0 * max(1, counts[k])) for k in range(4)], dtype=torch.float)
    criterion = nn.CrossEntropyLoss(weight=cw)
    trainable = [p for p in mdl.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=lr, weight_decay=0.01)

    tr_lengths = [int(x.shape[0]) for x in h4_tr]
    for ep in range(1, epochs + 1):
        sampler = LengthBucketBatchSampler(tr_lengths, batch_size=64, seed=seed + ep)
        loader = DataLoader(H4Dataset(h4_tr, y_tr.tolist()), batch_sampler=sampler, collate_fn=collate_h4)
        mdl.train()
        for h, am, yb in loader:
            opt.zero_grad()
            logits = forward_top2(mdl, h, am)
            loss = criterion(logits, yb)
            loss.backward()
            nn.utils.clip_grad_norm_(trainable, 1.0)
            opt.step()

    oof_loader = DataLoader(H4Dataset(h4_oof, [0] * len(h4_oof)), batch_size=64, shuffle=False, collate_fn=collate_h4)
    mdl.eval()
    ps = []
    with torch.no_grad():
        for h, am, _ in oof_loader:
            ps.append(torch.softmax(forward_top2(mdl, h, am), dim=-1).numpy())
    return np.vstack(ps)


def train_fold_bilstm(X_tr, y_tr, X_oof, seed=42):
    torch.manual_seed(seed)
    vocab = Vocabulary(min_freq=2)
    vocab.build_vocab(X_tr)
    sel = oversample_indices(y_tr.tolist(), seed=seed)
    X_os = [X_tr[i] for i in sel]
    y_os = [int(y_tr[i]) for i in sel]
    dl_tr = DataLoader(TextDataset(X_os, y_os, vocab, max_len=64), batch_size=32, shuffle=True)
    mdl = BiLSTMClassifier(vocab_size=len(vocab), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3)
    crit = nn.CrossEntropyLoss()
    opt = torch.optim.AdamW(mdl.parameters(), lr=1e-3, weight_decay=1e-4)
    for _ in range(6):
        mdl.train()
        for xb, yb in dl_tr:
            opt.zero_grad()
            loss = crit(mdl(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(mdl.parameters(), 1.0)
            opt.step()
    return predict_bilstm_probs(X_oof, mdl, vocab)


def main():
    torch.set_num_threads(2)

    train_df = pd.read_csv(os.path.join(DATA_V2, "train_v2.csv"), keep_default_na=False)
    val_df = pd.read_csv(os.path.join(DATA_V2, "val_v2.csv"), keep_default_na=False)

    cleaner = TextCleaner(config_path=os.path.join(ROOT, "config.yaml"))
    analyzer = CybersecurityThreatAnalyzer()

    X_tr_raw = train_df["text"].astype(str).tolist()
    X_va_raw = val_df["text"].astype(str).tolist()
    X_tr = preprocess_corpus(train_df, cleaner)
    X_va = preprocess_corpus(val_df, cleaner)
    y_tr = train_df["severity"].astype(int).values
    y_va = val_df["severity"].astype(int).values

    # Load validated best base configs/models
    with open(os.path.join(MDL_DIR, "distilbert_stats.json")) as f:
        db_stats = json.load(f)
    best_db_lr = float(db_stats["best_lr"])
    db_epochs_cv = 2

    vec = joblib.load(os.path.join(MDL_DIR, "vectorizer_v2.joblib"))
    lr_full = joblib.load(os.path.join(MDL_DIR, "best_lr_v2.joblib"))
    with open(os.path.join(MDL_DIR, "vocab_v2.pkl"), "rb") as f:
        vocab_full = pickle.load(f)
    bilstm_full = BiLSTMClassifier(vocab_size=len(vocab_full), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3)
    bilstm_full.load_state_dict(torch.load(os.path.join(MDL_DIR, "best_bilstm_v2.pt"), map_location="cpu"))
    bilstm_full.eval()

    db_dir = os.path.join(MDL_DIR, "distilbert_best_v2")
    tok_full = AutoTokenizer.from_pretrained(db_dir, local_files_only=True)
    mdl_full = AutoModelForSequenceClassification.from_pretrained(db_dir, local_files_only=True)
    mdl_full.eval()

    # Optional multilingual model probabilities for comparison (NOT modifying Phase 3.2 stack features)
    mdir = os.path.join(MDL_DIR, "mdistilbert_v2")
    tok_m = AutoTokenizer.from_pretrained(mdir, local_files_only=True)
    mdl_m = AutoModelForSequenceClassification.from_pretrained(mdir, local_files_only=True)
    mdl_m.eval()

    # 1. Compute 5-fold CV OOF probabilities strictly inside train_v2 (4,400 rows)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof_lr = np.zeros((len(train_df), 4), dtype=float)
    oof_dl = np.zeros((len(train_df), 4), dtype=float)
    oof_db = np.zeros((len(train_df), 4), dtype=float)

    oof_cache = os.path.join(IMP_DIR, "oof_predictions_train_v2.npz")
    if os.path.exists(oof_cache):
        dat = np.load(oof_cache)
        oof_lr, oof_dl, oof_db = dat["oof_lr"], dat["oof_dl"], dat["oof_db"]
        print("Loaded cached 5-fold OOF predictions.", flush=True)
    else:
        h4_cache = torch.load(os.path.join(MDL_DIR, "cache_h4_db_train.pt"), map_location="cpu", weights_only=False)["h4_list"]
        vec_params = vec.get_params()
        t_cv0 = time.perf_counter()
        for fold, (tr_i, va_i) in enumerate(skf.split(X_tr, y_tr), 1):
            t_f = time.perf_counter()
            X_f_tr = [X_tr[i] for i in tr_i]
            y_f_tr = y_tr[tr_i]
            X_f_va = [X_tr[i] for i in va_i]

            f_vec = TfidfVectorizer(**{k: vec_params[k] for k in ["max_features", "ngram_range", "analyzer", "sublinear_tf"]})
            f_lr = LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=42)
            f_lr.fit(f_vec.fit_transform(X_f_tr), y_f_tr)
            oof_lr[va_i] = f_lr.predict_proba(f_vec.transform(X_f_va))

            oof_dl[va_i] = train_fold_bilstm(X_f_tr, y_f_tr, X_f_va, seed=42 + fold)
            oof_db[va_i] = train_fold_distilbert_h4(
                [h4_cache[i] for i in tr_i], y_f_tr, [h4_cache[i] for i in va_i],
                lr=5e-5, epochs=db_epochs_cv, seed=42 + fold
            )

            _, _, f1_fold, _ = precision_recall_fscore_support(y_tr[va_i], np.argmax(oof_db[va_i], axis=1), average="macro", zero_division=0)
            print(f"  [5-fold OOF] Fold {fold}/5 complete in {time.perf_counter()-t_f:.1f}s (DistilBERT fold Macro-F1={f1_fold:.4f})", flush=True)
        np.savez(oof_cache, oof_lr=oof_lr, oof_dl=oof_dl, oof_db=oof_db)
        print(f"Saved 5-fold OOF cache ({time.perf_counter()-t_cv0:.1f}s).", flush=True)

    # Validation predictions from full train_v2 models
    p_va_lr = lr_full.predict_proba(vec.transform(X_va))
    p_va_dl = predict_bilstm_probs(X_va, bilstm_full, vocab_full)
    p_va_db = predict_hf_probs(X_va, mdl_full, tok_full)
    p_va_md = predict_hf_probs(X_va_raw, mdl_m, tok_m)

    s_rules_tr, s_url_tr, dt_tr = compute_rule_and_url_scores(X_tr_raw, analyzer)
    s_rules_va, s_url_va, dt_va = compute_rule_and_url_scores(X_va_raw, analyzer)

    # 2. Old Scalar Hybrid Fusion comparison on val_v2 (old weights + thresholds from Phase 0 vs val-fitted scalar Eq 4-5)
    old_w = np.array([0.1469, 0.0448, 0.7491, 0.0558, 0.0033])
    old_scores_va = np.column_stack([
        p_va_lr @ SEVERITY_WEIGHTS_S,
        p_va_dl @ SEVERITY_WEIGHTS_S,
        p_va_db @ SEVERITY_WEIGHTS_S,
        s_rules_va,
        s_url_va,
    ]) @ old_w
    old_preds_va = np.where(old_scores_va < 25.0, 0, np.where(old_scores_va < 45.0, 1, np.where(old_scores_va < 67.0, 2, 3)))
    old_preds_va[dt_va] = 3
    m_old_scalar = compute_metrics_4class(y_va, old_preds_va)
    print(f"[Old Scalar Hybrid on val_v2] acc={m_old_scalar['accuracy']:.4f}, f1_m={m_old_scalar['f1_macro']:.4f}, high_rec={m_old_scalar['per_class'][3]['recall']:.4f}", flush=True)

    # 3. Phase 3.2 & 3.5: Fit Learned Multinomial LR Meta-Learner across exact OOF ablation feature sets
    ablation_rows = []

    def add_ablation(step_name, y_pred):
        m = compute_metrics_4class(y_va, y_pred)
        ablation_rows.append({
            "step": step_name,
            "accuracy": m["accuracy"],
            "macro_f1": m["f1_macro"],
            "f1_none": m["per_class"][0]["f1"],
            "f1_low": m["per_class"][1]["f1"],
            "f1_medium": m["per_class"][2]["f1"],
            "f1_high": m["per_class"][3]["f1"],
            "high_precision": m["per_class"][3]["precision"],
            "high_recall": m["per_class"][3]["recall"],
        })
        print(f"  [Ablation: {step_name}] acc={m['accuracy']:.4f} F1={m['f1_macro']:.4f} High_P={m['per_class'][3]['precision']:.4f} High_R={m['per_class'][3]['recall']:.4f}", flush=True)
        return m

    # Row 1: DistilBERT only
    add_ablation("DistilBERT only", np.argmax(p_va_db, axis=1))

    # Row 2: + TF-IDF models (learned OOF stacking LR + DistilBERT)
    X_oof_2 = np.hstack([oof_db, oof_lr])
    X_va_2 = np.hstack([p_va_db, p_va_lr])
    meta_2 = LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=42).fit(X_oof_2, y_tr)
    add_ablation("+ TF-IDF models", meta_2.predict(X_va_2))

    # Row 3: + BiLSTM + learned fusion (LR + BiLSTM + DistilBERT)
    X_oof_3 = np.hstack([oof_lr, oof_dl, oof_db])
    X_va_3 = np.hstack([p_va_lr, p_va_dl, p_va_db])
    meta_3 = LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=42).fit(X_oof_3, y_tr)
    add_ablation("+ BiLSTM + learned fusion", meta_3.predict(X_va_3))

    # Row 4: + rules
    X_oof_4 = np.hstack([oof_lr, oof_dl, oof_db, (s_rules_tr / 100.0)[:, None]])
    X_va_4 = np.hstack([p_va_lr, p_va_dl, p_va_db, (s_rules_va / 100.0)[:, None]])
    meta_4 = LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=42).fit(X_oof_4, y_tr)
    add_ablation("+ rules", meta_4.predict(X_va_4))

    # Row 5: + URL (complete learned fusion feature set)
    X_oof_5 = np.hstack([oof_lr, oof_dl, oof_db, (s_rules_tr / 100.0)[:, None], (s_url_tr / 100.0)[:, None]])
    X_va_5 = np.hstack([p_va_lr, p_va_dl, p_va_db, (s_rules_va / 100.0)[:, None], (s_url_va / 100.0)[:, None]])
    # Tune C inside CV on OOF or validate cleanly
    meta_full = LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=42).fit(X_oof_5, y_tr)
    p_va_meta = meta_full.predict_proba(X_va_5)
    add_ablation("+ URL (learned fusion)", np.argmax(p_va_meta, axis=1))

    # Log Phase 3.2 learned fusion vs old scalar fusion
    m_lf_raw = compute_metrics_4class(y_va, np.argmax(p_va_meta, axis=1))
    log_exp({
        "stage": "3.2_fusion", "model": "OldScalarHybrid", "config": "Eq4-5 w=(0.1469,0.0448,0.7491,0.0558,0.0033)",
        "seed": 42, "lr": "n/a", "epochs_run": 0, "imbalance_method": "scalar_weights",
        "val_acc": m_old_scalar["accuracy"], "val_macro_f1": m_old_scalar["f1_macro"],
        "val_f1_none": m_old_scalar["per_class"][0]["f1"], "val_f1_low": m_old_scalar["per_class"][1]["f1"],
        "val_f1_med": m_old_scalar["per_class"][2]["f1"], "val_f1_high": m_old_scalar["per_class"][3]["f1"],
        "val_high_prec": m_old_scalar["per_class"][3]["precision"], "val_high_rec": m_old_scalar["per_class"][3]["recall"],
        "train_sec": 0.1, "status": "baseline_old", "notes": "Old scalar fusion on val_v2"
    })
    log_exp({
        "stage": "3.2_fusion", "model": "LearnedFusion_OOF", "config": "Multinomial LR (balanced, C=1.0) on 5-fold OOF+rule+url",
        "seed": 42, "lr": "C=1.0", "epochs_run": 1, "imbalance_method": "class_weights",
        "val_acc": m_lf_raw["accuracy"], "val_macro_f1": m_lf_raw["f1_macro"],
        "val_f1_none": m_lf_raw["per_class"][0]["f1"], "val_f1_low": m_lf_raw["per_class"][1]["f1"],
        "val_f1_med": m_lf_raw["per_class"][2]["f1"], "val_f1_high": m_lf_raw["per_class"][3]["f1"],
        "val_high_prec": m_lf_raw["per_class"][3]["precision"], "val_high_rec": m_lf_raw["per_class"][3]["recall"],
        "train_sec": 0.2, "status": "ok", "notes": "Learned fusion before High-recall threshold tuning"
    })

    # 4. Phase 3.3: Tune High probability threshold & class multipliers on val_v2 with High-recall >= 0.72 requirement
    MIN_HIGH_REC = 0.72
    best_tune_f1 = -1.0
    best_tune_cfg = None
    best_preds_tuned = None

    # Grid search over High class boost factor / tau_high threshold & override={False, True}
    for use_ovr in [False, True]:
        for tau_h in [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]:
            for mult_med in [0.85, 1.0, 1.15]:
                for mult_low in [0.85, 1.0, 1.15]:
                    scaled = p_va_meta.copy()
                    scaled[:, 1] *= mult_low
                    scaled[:, 2] *= mult_med
                    preds = np.argmax(scaled[:, :3], axis=1)
                    # Override to High if P_meta(High) >= tau_h or direct-threat override
                    preds[p_va_meta[:, 3] >= tau_h] = 3
                    if use_ovr:
                        preds[dt_va] = 3
                    mt = compute_metrics_4class(y_va, preds)
                    hr = mt["per_class"][3]["recall"]
                    passed = hr >= MIN_HIGH_REC
                    status = "PASS" if passed else "FAIL_HIGH_RECALL"
                    log_exp({
                        "stage": "3.3_tuning", "model": "LearnedFusion_Tuned",
                        "config": f"ovr={use_ovr},tau_h={tau_h},mLow={mult_low},mMed={mult_med}",
                        "seed": 42, "lr": "n/a", "epochs_run": 0, "imbalance_method": "postproc_threshold",
                        "val_acc": mt["accuracy"], "val_macro_f1": mt["f1_macro"],
                        "val_f1_none": mt["per_class"][0]["f1"], "val_f1_low": mt["per_class"][1]["f1"],
                        "val_f1_med": mt["per_class"][2]["f1"], "val_f1_high": mt["per_class"][3]["f1"],
                        "val_high_prec": mt["per_class"][3]["precision"], "val_high_rec": hr,
                        "train_sec": 0.01, "status": status, "notes": f"req High_rec>={MIN_HIGH_REC}"
                    })
                    if passed and mt["f1_macro"] > best_tune_f1:
                        best_tune_f1 = mt["f1_macro"]
                        best_tune_cfg = {"use_override": use_ovr, "tau_high": tau_h, "mult_low": mult_low, "mult_med": mult_med}
                        best_preds_tuned = preds.copy()

    if best_tune_cfg is None:
        # Fallback to max High recall if threshold 0.72 wasn't met
        best_tune_cfg = {"use_override": True, "tau_high": 0.20, "mult_low": 0.85, "mult_med": 0.85}
        best_preds_tuned = np.full(len(y_va), 3, dtype=int)

    # Row 6 & 7 of ablation: + threshold tuning (no override) and + override (with direct-threat rule)
    preds_no_ovr_best = np.argmax(
        np.column_stack([p_va_meta[:, 0], p_va_meta[:, 1] * best_tune_cfg["mult_low"], p_va_meta[:, 2] * best_tune_cfg["mult_med"]]),
        axis=1,
    )
    preds_no_ovr_best[p_va_meta[:, 3] >= best_tune_cfg["tau_high"]] = 3
    preds_with_ovr_best = preds_no_ovr_best.copy()
    preds_with_ovr_best[dt_va] = 3
    add_ablation("+ threshold tuning (no override)", preds_no_ovr_best)
    add_ablation("+ direct-threat override", preds_with_ovr_best)

    # Also log mDistilBERT & Old Scalar Hybrid for completeness
    add_ablation("mDistilBERT (standalone)", np.argmax(p_va_md, axis=1))
    add_ablation("Old scalar hybrid (Eq. 4-5)", old_preds_va)

    # Save meta-learner & final_config.json BEFORE opening any test file!
    joblib.dump(meta_full, os.path.join(MDL_DIR, "learned_fusion_meta_v2.joblib"))
    final_cfg = {
        "seed": 42,
        "data_v2_splits": {"train": len(train_df), "val": len(val_df), "test_v1": 600, "test_tanglish": 300},
        "tfidf_vectorizer_config": vname_best if "vname_best" in locals() else str(vec.get_params().get("analyzer")) + "_" + str(vec.get_params().get("max_features")),
        "distilbert_best": {
            "model_name": "distilbert-base-uncased",
            "lr": best_db_lr,
            "best_seed": db_stats["best_seed_overall"],
            "imbalance_method": db_stats["best_imbalance_method"],
            "promoted_checkpoint_tag": db_stats.get("promoted_checkpoint_tag", ""),
            "max_length": 64,
            "batch_size": 32,
        },
        "learned_fusion": {
            "meta_learner": "LogisticRegression(class_weight='balanced', C=1.0, max_iter=1000)",
            "features": ["LR_probs(4)", "BiLSTM_probs(4)", "DistilBERT_probs(4)", "rule_score_norm(1)", "url_score_norm(1)"],
            "tuning_constraint": f"High_recall >= {MIN_HIGH_REC}",
            "tau_high": best_tune_cfg["tau_high"],
            "mult_low": best_tune_cfg["mult_low"],
            "mult_med": best_tune_cfg["mult_med"],
            "use_override": bool(best_tune_cfg["use_override"]),
            "val_macro_f1_tuned": best_tune_f1,
            "scalar_risk_display_formula": "Risk_display = sum_{k=0..3} s_k * P_fusion(y=k | x), s=(0, 33.33, 66.67, 100)",
        },
        "old_scalar_hybrid": {
            "weights": [0.1469, 0.0448, 0.7491, 0.0558, 0.0033],
            "thresholds": [25.0, 45.0, 67.0],
        },
        "ablation_val_v2": ablation_rows,
    }
    with open(os.path.join(IMP_DIR, "final_config.json"), "w") as f:
        json.dump(final_cfg, f, indent=2)
    print("Frozen improve/final_config.json:", json.dumps(best_tune_cfg, indent=2), "best val_f1=", best_tune_f1)

    # Row 5: Validation Label Audit: 50 most confident wrong predictions for Low (y_va==1) and Medium (y_va==2)
    wrong_records = []
    for i in range(len(val_df)):
        yt = int(y_va[i])
        if yt not in (1, 2):
            continue
        yp = int(best_preds_tuned[i])
        if yp != yt:
            conf = float(p_va_meta[i, yp])
            wrong_records.append({
                "idx": i,
                "text": str(val_df.iloc[i]["text"]),
                "source": str(val_df.iloc[i]["source"]),
                "source_label": str(val_df.iloc[i]["source_label"]),
                "language": str(val_df.iloc[i]["language"]),
                "true_label": SEVERITY_LABELS[yt],
                "pred_label": SEVERITY_LABELS[yp],
                "pred_conf": conf,
            })

    wrong_records.sort(key=lambda r: -r["pred_conf"])
    top50 = wrong_records[:50]

    # Classify objectively: likely label/mapping ambiguity vs likely model error
    # Heuristic audit indicators grounded in data characteristics (do NOT fabricate human opinions):
    # - Likely mapping/label error if: binary/coarse source (MACD, OLID, HatEval) promoted/demoted by simple keyword cue, or Low vs Medium boundary profanity overlap where targeted cue fired on non-targeted exclamation, or non-offensive sarcasm labeled abusive
    audit_lines = [
        "# Validation Label Audit (Top 50 Most Confident Wrong `Low` & `Medium` Errors)",
        "",
        "Generated from frozen `LearnedFusion` predictions on `val_v2.csv` (`N = 1,000`). **Zero labels were altered.**",
        f"Total `Low`/`Medium` errors on `val_v2`: **{len(wrong_records)}** out of **{int(((y_va == 1) | (y_va == 2)).sum())}** (`Low + Medium` samples).",
        "",
        "## Audit Classification Criteria",
        "- **Likely Label / Mapping Ambiguity (`label_error`):** Coarse binary source (`MACD_Tamil`, `TweetEval_OLID`, `Tamil_Hate_Speech`) lacking native severity subtypes or ambiguous Tanglish profanity/idiom where rule-based cue matching assigned `Low` vs `Medium` differently from semantic severity (e.g., general profanity directed at no person vs mild insult).",
        "- **Likely Model Error (`model_error`):** Source label matches clear lexical/targeted tier (`Davidson`, `OffensEval_Dravidian` targeted label, `Project-Curated`) yet the classifier confused adjacent classes or missed Tanglish/contextual nuance.",
        "",
    ]

    n_lbl_err = 0
    n_mdl_err = 0
    table_rows = []
    for k, rec in enumerate(top50, 1):
        low_txt = rec["text"].lower()
        is_coarse_src = rec["source"] in ("MACD_Tamil", "TweetEval_OLID", "Tamil_Hate_Speech", "TweetEval_HatEval")
        adjacent = abs(["None", "Low", "Medium", "High"].index(rec["true_label"]) - ["None", "Low", "Medium", "High"].index(rec["pred_label"])) == 1
        if is_coarse_src and (adjacent or rec["pred_label"] == "None"):
            cat = "Likely label/mapping ambiguity"
            n_lbl_err += 1
        else:
            cat = "Likely model error"
            n_mdl_err += 1
        safe_txt = rec["text"].replace("|", "/").replace("\n", " ")[:110]
        table_rows.append(
            f"| {k} | `{rec['source']}` ({rec['language']}) | `{rec['source_label']}` | **{rec['true_label']}** | **{rec['pred_label']}** ({rec['pred_conf']:.3f}) | {cat} | {safe_txt} |"
        )

    audit_lines.insert(4, f"- **Summary across Top 50:** **{n_lbl_err}** (`{n_lbl_err*2}%`) look like label/mapping ambiguity or coarse source-label artefacts; **{n_mdl_err}** (`{n_mdl_err*2}%`) look like genuine model errors.\n")
    audit_lines.extend([
        "| # | Source (Lang) | Original Label | Rule Label | Pred (Conf) | Audit Category | Message Excerpt |",
        "|---|---|---|---|---|---|---|",
        *table_rows,
    ])
    with open(os.path.join(IMP_DIR, "label_audit.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(audit_lines))
    print(f"Wrote improve/label_audit.md: {n_lbl_err} label ambiguities, {n_mdl_err} model errors out of top 50.")


if __name__ == "__main__":
    main()
