"""Forensic audit script investigating the origin of the reported 97.5% accuracy
and comparing legacy binary models vs. saved 4-class models vs. data_v2 models."""

import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from transformers import AutoTokenizer, AutoModelForSequenceClassification

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)


def eval_hf_model(model_dir, texts, batch_size=32, max_length=128):
    tok = AutoTokenizer.from_pretrained(model_dir)
    mdl = AutoModelForSequenceClassification.from_pretrained(model_dir)
    mdl.eval()
    probs = []
    with torch.no_grad():
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            enc = tok(batch, padding=True, truncation=True, max_length=max_length, return_tensors="pt")
            logits = mdl(**enc).logits
            p = torch.softmax(logits, dim=-1).cpu().numpy()
            probs.append(p)
    return np.vstack(probs)


def main():
    os.environ["OMP_NUM_THREADS"] = "2"
    torch.set_num_threads(2)

    audit = {"saved_models": {}, "datasets": {}, "evaluations": {}}

    ds_paths = {
        "sample_csv": os.path.join(ROOT, "data/raw/sample.csv"),
        "clean_csv": os.path.join(ROOT, "data/processed/clean.csv"),
        "dataset_v1_csv": os.path.join(ROOT, "data/raw/dataset.csv"),
        "train_4class_v1": os.path.join(ROOT, "data/processed/train_4class.csv"),
        "val_4class_v1": os.path.join(ROOT, "data/processed/val_4class.csv"),
        "test_4class_v1": os.path.join(ROOT, "data/processed/test_4class.csv"),
        "test_v1_csv": os.path.join(ROOT, "data_v2/test_v1.csv"),
        "test_tanglish_csv": os.path.join(ROOT, "data_v2/test_tanglish.csv"),
    }
    for k, p in ds_paths.items():
        if os.path.exists(p):
            df = pd.read_csv(p, comment="#")
            audit["datasets"][k] = {"rows": int(len(df)), "cols": list(df.columns)}

    # 1. Inspect legacy binary baseline model
    vec_bin = joblib.load(os.path.join(ROOT, "models_saved/baseline/vectorizer.joblib"))
    clf_bin = joblib.load(os.path.join(ROOT, "models_saved/baseline/best_model.joblib"))
    audit["saved_models"]["baseline_binary"] = {
        "vocab_size": len(vec_bin.vocabulary_),
        "ngram_range": list(vec_bin.ngram_range),
        "classes": clf_bin.classes_.tolist(),
        "sample_vocab_tokens": sorted(list(vec_bin.vocabulary_.keys()))[:25],
    }

    sample_df = pd.read_csv(ds_paths["sample_csv"], comment="#")
    X_sample = vec_bin.transform(sample_df["text"].astype(str))
    y_sample = sample_df["label"].astype(int).values
    p_sample = clf_bin.predict(X_sample)
    audit["evaluations"]["legacy_baseline_on_sample_csv"] = {
        "n": len(sample_df),
        "accuracy": float(accuracy_score(y_sample, p_sample)),
        "macro_f1": float(f1_score(y_sample, p_sample, average="macro")),
    }

    p_sample_db = eval_hf_model(os.path.join(ROOT, "models_saved/transformer"), sample_df["text"].astype(str).tolist())
    audit["evaluations"]["legacy_distilbert_binary_on_sample_csv"] = {
        "n": len(sample_df),
        "num_labels": int(p_sample_db.shape[1]),
        "accuracy": float(accuracy_score(y_sample, p_sample_db.argmax(axis=1))),
        "macro_f1": float(f1_score(y_sample, p_sample_db.argmax(axis=1), average="macro")),
    }

    # Evaluate on frozen test_v1 (600) and train_4class/test_4class
    v1_df = pd.read_csv(ds_paths["dataset_v1_csv"])
    tv1_df = pd.read_csv(ds_paths["test_v1_csv"])
    y_tv1_4 = tv1_df["severity"].astype(int).values
    y_tv1_bin = (y_tv1_4 > 0).astype(int)

    # Legacy binary model on test_v1 binary
    p_tv1_leg_base = clf_bin.predict(vec_bin.transform(tv1_df["text"].astype(str)))
    audit["evaluations"]["legacy_baseline_on_test_v1_binary"] = {
        "n": len(tv1_df),
        "accuracy": float(accuracy_score(y_tv1_bin, p_tv1_leg_base)),
        "macro_f1": float(f1_score(y_tv1_bin, p_tv1_leg_base, average="macro")),
    }

    p_tv1_leg_db = eval_hf_model(os.path.join(ROOT, "models_saved/transformer"), tv1_df["text"].astype(str).tolist(), max_length=128)
    audit["evaluations"]["legacy_distilbert_binary_on_test_v1_binary"] = {
        "n": len(tv1_df),
        "num_labels": int(p_tv1_leg_db.shape[1]),
        "accuracy": float(accuracy_score(y_tv1_bin, p_tv1_leg_db.argmax(axis=1))),
        "macro_f1": float(f1_score(y_tv1_bin, p_tv1_leg_db.argmax(axis=1), average="macro")),
    }

    # Test legacy baseline.py exact procedure (pre-split TF-IDF + LR) vs leak-free on dataset.csv (4000)
    for mode_name, y_all in [
        ("binary_none_vs_bullying", (v1_df["severity"] > 0).astype(int).values),
        ("four_class_severity", v1_df["severity"].astype(int).values),
    ]:
        vec_leak = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), sublinear_tf=True)
        X_leak = vec_leak.fit_transform(v1_df["text"].astype(str))
        Xtr, Xte, ytr, yte = train_test_split(X_leak, y_all, test_size=0.15, random_state=42, stratify=y_all)
        lr = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)
        lr.fit(Xtr, ytr)

        tr_txt, te_txt, ytr2, yte2 = train_test_split(v1_df["text"].astype(str), y_all, test_size=0.15, random_state=42, stratify=y_all)
        vec_clean = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), sublinear_tf=True)
        Xtr2 = vec_clean.fit_transform(tr_txt)
        Xte2 = vec_clean.transform(te_txt)
        lr2 = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)
        lr2.fit(Xtr2, ytr2)
        audit["evaluations"][f"v1_lr_{mode_name}"] = {
            "train_acc_leaky": float(accuracy_score(ytr, lr.predict(Xtr))),
            "test_acc_leaky": float(accuracy_score(yte, lr.predict(Xte))),
            "test_acc_leakfree": float(accuracy_score(yte2, lr2.predict(Xte2))),
            "test_f1_leakfree": float(f1_score(yte2, lr2.predict(Xte2), average="macro")),
        }

    # Check 4-class saved V1 models on test_v1 (600)
    vec4 = joblib.load(os.path.join(ROOT, "models_saved/baseline/vectorizer_4class.joblib"))
    X_tv1_4 = vec4.transform(tv1_df["text"].astype(str))
    for tag, fname in [("lr_4class_v1", "best_model_4class_lr.joblib"), ("svm_4class_v1", "best_model_4class_svm.joblib"), ("rf_4class_v1", "best_model_4class_rf.joblib")]:
        m = joblib.load(os.path.join(ROOT, "models_saved/baseline", fname))
        preds = m.predict(X_tv1_4)
        audit["evaluations"][f"saved_{tag}_on_test_v1"] = {
            "accuracy": float(accuracy_score(y_tv1_4, preds)),
            "macro_f1": float(f1_score(y_tv1_4, preds, average="macro")),
            "binary_collapsed_acc": float(accuracy_score(y_tv1_bin, (preds > 0).astype(int))),
        }

    p_db4 = eval_hf_model(os.path.join(ROOT, "models_saved/transformer_4class"), tv1_df["text"].astype(str).tolist(), max_length=64)
    preds_db4 = p_db4.argmax(axis=1)
    audit["evaluations"]["saved_transformer_4class_on_test_v1"] = {
        "accuracy": float(accuracy_score(y_tv1_4, preds_db4)),
        "macro_f1": float(f1_score(y_tv1_4, preds_db4, average="macro")),
        "binary_collapsed_acc": float(accuracy_score(y_tv1_bin, (preds_db4 > 0).astype(int))),
    }

    # Check data_v2 label noise / duplicate conflict rate inside train_v2 + val_v2
    tr_v2 = pd.read_csv(os.path.join(ROOT, "data_v2/train_v2.csv"))
    va_v2 = pd.read_csv(os.path.join(ROOT, "data_v2/val_v2.csv"))
    comb_v2 = pd.concat([tr_v2, va_v2], ignore_index=True)
    comb_v2["norm"] = comb_v2["text"].astype(str).str.lower().str.strip()
    dup_groups = comb_v2.groupby("norm")["severity"].nunique()
    audit["datasets"]["data_v2_train_val_noise"] = {
        "rows": int(len(comb_v2)),
        "unique_norm_texts": int(comb_v2["norm"].nunique()),
        "duplicate_norm_rows": int(comb_v2.duplicated(subset=["norm"], keep=False).sum()),
        "conflicting_severity_texts": int((dup_groups > 1).sum()),
    }

    out_json = os.path.join(ROOT, "improve/forensic_audit.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
