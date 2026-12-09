"""Phase 4: One-shot frozen evaluation on test_v1 (N=600) and test_tanglish (N=300), bootstrap CIs, CPU latency profiling, and Tanglish stats."""

import json
import os
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
import pickle
import platform
import re
import sys
import time

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
import torch
import transformers
from lime.lime_text import LimeTextExplainer
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = r"C:\cyberbullying-detection-system"
sys.path.insert(0, ROOT)

from src.models.deep_learning import BiLSTMClassifier, TextDataset
from src.models.train_severity_pipeline import (
    SEVERITY_LABELS,
    SEVERITY_WEIGHTS_S,
    compute_metrics_4class,
    compute_rule_and_url_scores,
    preprocess_corpus,
)
from src.preprocessing.clean_text import TextCleaner
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer
from src.threat_detection.fuzzy_url import AMBIGUOUS_SHORT_TOKENS, SHORTENERS, SUSPICIOUS_TLDS, fuzzy_match_best
from src.threat_detection.language_detector import TANGLISH_MARKERS, detect_language
from src.threat_detection.lexicon_rules import (
    DEFAULT_RULES,
    ENGLISH_CREDENTIALS,
    ENGLISH_FINANCIAL,
    ENGLISH_MALWARE,
    ENGLISH_PHISHING,
    ENGLISH_URGENCY,
    SAFE_EXEMPTIONS,
    TANGLISH_CREDENTIALS,
    TANGLISH_FINANCIAL,
    TANGLISH_PHISHING,
)
from src.threat_detection.normalization import LEET_MAP, NORMALIZATION_DICT, normalize_text

DATA_V2 = os.path.join(ROOT, "data_v2")
IMP_DIR = os.path.join(ROOT, "improve")
MDL_DIR = os.path.join(IMP_DIR, "models_v2")
FIG_DIR = os.path.join(IMP_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, n_boot: int = 1000, seed: int = 42):
    rng = np.random.RandomState(seed)
    n = len(y_true)
    accs, f1s = [], []
    for _ in range(n_boot):
        idx = rng.randint(0, n, size=n)
        yt = y_true[idx]
        yp = y_pred[idx]
        accs.append(float(accuracy_score(yt, yp)))
        _, _, f1_m, _ = precision_recall_fscore_support(yt, yp, average="macro", zero_division=0)
        f1s.append(float(f1_m))
    return {
        "accuracy_ci95": [round(float(np.percentile(accs, 2.5)), 4), round(float(np.percentile(accs, 97.5)), 4)],
        "macro_f1_ci95": [round(float(np.percentile(f1s, 2.5)), 4), round(float(np.percentile(f1s, 97.5)), 4)],
    }


def predict_bilstm(texts, mdl, vocab):
    dl = DataLoader(TextDataset(texts, [0] * len(texts), vocab, max_len=64), batch_size=64, shuffle=False)
    ps = []
    mdl.eval()
    with torch.no_grad():
        for xb, _ in dl:
            ps.append(torch.softmax(mdl(xb), dim=-1).numpy())
    return np.vstack(ps)


def predict_hf(texts, mdl, tok):
    ps = []
    mdl.eval()
    with torch.no_grad():
        for i in range(0, len(texts), 32):
            enc = tok(texts[i:i + 32], padding=True, truncation=True, max_length=64, return_tensors="pt")
            out = mdl(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            ps.append(torch.softmax(out.logits, dim=-1).numpy())
    return np.vstack(ps)


def eval_split(split_name, df, cleaner, analyzer, vec, lr_m, svm_m, rf_m, bilstm_m, vocab, hf_mdl, hf_tok, md_mdl, md_tok, meta_m, cfg):
    X_raw = df["text"].astype(str).tolist()
    X_clean = preprocess_corpus(df, cleaner)
    y_true = df["severity"].astype(int).values

    p_lr = lr_m.predict_proba(vec.transform(X_clean))
    p_svm = svm_m.predict_proba(vec.transform(X_clean))
    p_rf = rf_m.predict_proba(vec.transform(X_clean))
    p_dl = predict_bilstm(X_clean, bilstm_m, vocab)
    p_db = predict_hf(X_clean, hf_mdl, hf_tok)
    p_md = predict_hf(X_raw, md_mdl, md_tok)

    s_rules, s_url, dt_mask = compute_rule_and_url_scores(X_raw, analyzer)

    # Learned fusion predictions (with & without override)
    X_meta = np.hstack([p_lr, p_dl, p_db, (s_rules / 100.0)[:, None], (s_url / 100.0)[:, None]])
    p_meta = meta_m.predict_proba(X_meta)

    lf_cfg = cfg["learned_fusion"]
    tau_h = float(lf_cfg["tau_high"])
    mult_low = float(lf_cfg["mult_low"])
    mult_med = float(lf_cfg["mult_med"])

    scaled = np.column_stack([p_meta[:, 0], p_meta[:, 1] * mult_low, p_meta[:, 2] * mult_med])
    pred_lf_no_ovr = np.argmax(scaled, axis=1)
    pred_lf_no_ovr[p_meta[:, 3] >= tau_h] = 3
    pred_lf_with_ovr = pred_lf_no_ovr.copy()
    pred_lf_with_ovr[dt_mask] = 3
    pred_lf_final = pred_lf_with_ovr if lf_cfg.get("use_override", True) else pred_lf_no_ovr

    # Old scalar hybrid (Eq 4-5 with old weights & thresholds + override)
    old_w = np.array(cfg["old_scalar_hybrid"]["weights"], dtype=float)
    old_t1, old_t2, old_t3 = cfg["old_scalar_hybrid"]["thresholds"]
    old_scores = np.column_stack([
        p_lr @ SEVERITY_WEIGHTS_S,
        p_dl @ SEVERITY_WEIGHTS_S,
        p_db @ SEVERITY_WEIGHTS_S,
        s_rules,
        s_url,
    ]) @ old_w
    pred_old_scalar = np.where(old_scores < old_t1, 0, np.where(old_scores < old_t2, 1, np.where(old_scores < old_t3, 2, 3)))
    pred_old_scalar[dt_mask] = 3

    models_preds = {
        "Logistic Regression": np.argmax(p_lr, axis=1),
        "Linear SVM": np.argmax(p_svm, axis=1),
        "Random Forest": np.argmax(p_rf, axis=1),
        "BiLSTM": np.argmax(p_dl, axis=1),
        "DistilBERT (standalone)": np.argmax(p_db, axis=1),
        "mDistilBERT (standalone)": np.argmax(p_md, axis=1),
        "Old Scalar Hybrid": pred_old_scalar,
        "Learned Fusion (raw OOF)": np.argmax(p_meta, axis=1),
        "Learned Fusion (no override)": pred_lf_no_ovr,
        "Learned Fusion (with override)": pred_lf_with_ovr,
        "Final Learned Fusion": pred_lf_final,
    }

    results = {}
    for mname, yp in models_preds.items():
        m = compute_metrics_4class(y_true, yp)
        if mname in ("DistilBERT (standalone)", "Old Scalar Hybrid", "Final Learned Fusion"):
            m["bootstrap_ci_1000"] = bootstrap_ci(y_true, yp, n_boot=1000, seed=42)
        results[mname] = m
        print(f"[{split_name} | {mname}] Acc={m['accuracy']:.4f} F1={m['f1_macro']:.4f} HighP={m['per_class'][3]['precision']:.4f} HighR={m['per_class'][3]['recall']:.4f}", flush=True)

    return {
        "n_samples": int(len(df)),
        "direct_threat_override_count": int(dt_mask.sum()),
        "models": results,
    }


def main():
    torch.set_num_threads(2)
    cfg_path = os.path.join(IMP_DIR, "final_config.json")
    assert os.path.exists(cfg_path), "Phase 3 must finish and freeze improve/final_config.json BEFORE Phase 4 opens test files!"
    with open(cfg_path) as f:
        cfg = json.load(f)

    # Load frozen models
    vec = joblib.load(os.path.join(MDL_DIR, "vectorizer_v2.joblib"))
    lr_m = joblib.load(os.path.join(MDL_DIR, "best_lr_v2.joblib"))
    svm_m = joblib.load(os.path.join(MDL_DIR, "best_linearsvm_v2.joblib"))
    rf_m = joblib.load(os.path.join(MDL_DIR, "best_randomforest_v2.joblib"))

    with open(os.path.join(MDL_DIR, "vocab_v2.pkl"), "rb") as f:
        vocab = pickle.load(f)
    bilstm_m = BiLSTMClassifier(vocab_size=len(vocab), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3)
    bilstm_m.load_state_dict(torch.load(os.path.join(MDL_DIR, "best_bilstm_v2.pt"), map_location="cpu"))
    bilstm_m.eval()

    db_dir = os.path.join(MDL_DIR, "distilbert_best_v2")
    hf_tok = AutoTokenizer.from_pretrained(db_dir)
    hf_mdl = AutoModelForSequenceClassification.from_pretrained(db_dir)
    hf_mdl.eval()

    md_dir = os.path.join(MDL_DIR, "mdistilbert_v2")
    md_tok = AutoTokenizer.from_pretrained(md_dir)
    md_mdl = AutoModelForSequenceClassification.from_pretrained(md_dir)
    md_mdl.eval()

    meta_m = joblib.load(os.path.join(MDL_DIR, "learned_fusion_meta_v2.joblib"))
    cleaner = TextCleaner(config_path=os.path.join(ROOT, "config.yaml"))
    analyzer = CybersecurityThreatAnalyzer()

    # Load test_v1 & test_tanglish ONCE
    test_v1 = pd.read_csv(os.path.join(DATA_V2, "test_v1.csv"), keep_default_na=False)
    test_tg = pd.read_csv(os.path.join(DATA_V2, "test_tanglish.csv"), keep_default_na=False)

    res_v1 = eval_split("test_v1", test_v1, cleaner, analyzer, vec, lr_m, svm_m, rf_m, bilstm_m, vocab, hf_mdl, hf_tok, md_mdl, md_tok, meta_m, cfg)
    res_tg = eval_split("test_tanglish", test_tg, cleaner, analyzer, vec, lr_m, svm_m, rf_m, bilstm_m, vocab, hf_mdl, hf_tok, md_mdl, md_tok, meta_m, cfg)

    # 4.3 Latency profile on same 100 test_v1 messages on CPU
    bench_texts = test_v1["text"].astype(str).tolist()[:100]
    _ = vec.transform(["warmup test"])
    with torch.no_grad():
        _ = bilstm_m(torch.tensor([vocab.encode("warmup test", max_len=64)], dtype=torch.long))
        _ = hf_mdl(**hf_tok("warmup test", return_tensors="pt", truncation=True, max_length=64))

    lat_prep, lat_lr, lat_dl, lat_tr, lat_rule, lat_total = [], [], [], [], [], []
    tau_h = float(cfg["learned_fusion"]["tau_high"])
    mult_low = float(cfg["learned_fusion"]["mult_low"])
    mult_med = float(cfg["learned_fusion"]["mult_med"])

    for txt in bench_texts:
        t_start = time.perf_counter()
        t0 = time.perf_counter()
        _, norm = normalize_text(txt)
        _ = detect_language(norm)
        cln = cleaner.clean_pipeline(norm) or norm
        lat_prep.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        v = vec.transform([cln])
        p_lr_1 = lr_m.predict_proba(v)
        lat_lr.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        enc_dl = torch.tensor([vocab.encode(cln, max_len=64)], dtype=torch.long)
        with torch.no_grad():
            p_dl_1 = torch.softmax(bilstm_m(enc_dl), dim=-1).numpy()
        lat_dl.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        enc_hf = hf_tok(cln, return_tensors="pt", truncation=True, max_length=64)
        with torch.no_grad():
            p_tr_1 = torch.softmax(hf_mdl(**enc_hf).logits, dim=-1).numpy()
        lat_tr.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        sr, su, dt = compute_rule_and_url_scores([txt], analyzer)
        xm = np.hstack([p_lr_1, p_dl_1, p_tr_1, (sr / 100.0)[:, None], (su / 100.0)[:, None]])
        pm = meta_m.predict_proba(xm)
        _ = float((pm[0] * SEVERITY_WEIGHTS_S).sum())  # scalar risk display
        lat_rule.append((time.perf_counter() - t0) * 1000.0)

        lat_total.append((time.perf_counter() - t_start) * 1000.0)

    explainer = LimeTextExplainer(class_names=SEVERITY_LABELS)

    def lime_predict_fn(str_list):
        cleaned_list = [cleaner.clean_pipeline(normalize_text(s)[1]) or s for s in str_list]
        enc = hf_tok(cleaned_list, padding=True, truncation=True, max_length=64, return_tensors="pt")
        with torch.no_grad():
            return torch.softmax(hf_mdl(**enc).logits, dim=-1).numpy()

    lat_lime = []
    for txt in bench_texts[:20]:
        t0 = time.perf_counter()
        _ = explainer.explain_instance(txt, lime_predict_fn, num_features=6, num_samples=40, top_labels=1)
        lat_lime.append((time.perf_counter() - t0) * 1000.0)

    def stats_ms(arr):
        return {"avg_ms": round(float(np.mean(arr)), 2), "p95_ms": round(float(np.percentile(arr, 95)), 2)}

    latency_profile = {
        "n_messages_api": 100,
        "n_messages_lime": 20,
        "lime_perturbations": 40,
        "preprocessing_lang": stats_ms(lat_prep),
        "tfidf_lr": stats_ms(lat_lr),
        "bilstm": stats_ms(lat_dl),
        "distilbert": stats_ms(lat_tr),
        "rule_url_fusion": stats_ms(lat_rule),
        "total_api_excluding_lime": stats_ms(lat_total),
        "lime_separate": stats_ms(lat_lime),
    }

    # 4.4 Re-measure Tanglish normalization params & coverage on full data_v2
    train_df = pd.read_csv(os.path.join(DATA_V2, "train_v2.csv"), keep_default_na=False)
    val_df = pd.read_csv(os.path.join(DATA_V2, "val_v2.csv"), keep_default_na=False)
    all_v2 = pd.concat([train_df, val_df, test_v1, test_tg], ignore_index=True)

    with open(os.path.join(ROOT, "src/preprocessing/slang_dict.json")) as f:
        slang_dict = json.load(f)

    norm_dict_tokens = set(NORMALIZATION_DICT.keys()) | set(NORMALIZATION_DICT.values()) | set(TANGLISH_MARKERS)
    cm_sub = all_v2[all_v2["language"].isin(["Tanglish", "Mixed"])]
    ta_tot, ta_cov = 0, 0
    for txt in cm_sub["text"].astype(str):
        _, ntxt = normalize_text(txt)
        for tok in re.findall(r"[a-zA-Z]+", ntxt.lower()):
            ta_tot += 1
            if tok in norm_dict_tokens or fuzzy_match_best(tok, list(norm_dict_tokens))[0] is not None:
                ta_cov += 1

    train_vocab = set(vec.vocabulary_.keys())
    eval_clean = preprocess_corpus(pd.concat([val_df, test_v1, test_tg]), cleaner)
    ev_tot, ev_cov = 0, 0
    for cln in eval_clean:
        if vec.analyzer == "char_wb":
            # Measure actual word-token coverage using train_v2 vocabulary of clean words & subwords
            for w in cln.split():
                if len(w) >= 2:
                    ev_tot += 1
                    # check if any char_wb 3-gram of word exists or word in BiLSTM vocab
                    grams = [w[i:i+3] for i in range(max(1, len(w)-2))]
                    if w in vocab.w2i or any(g in train_vocab for g in grams):
                        ev_cov += 1
        else:
            for w in cln.split():
                if len(w) >= 2:
                    ev_tot += 1
                    if w in train_vocab:
                        ev_cov += 1

    en_threats = len(ENGLISH_CREDENTIALS) + len(ENGLISH_FINANCIAL) + len(ENGLISH_URGENCY) + len(ENGLISH_PHISHING) + len(ENGLISH_MALWARE)
    ta_threats = len(TANGLISH_CREDENTIALS) + len(TANGLISH_FINANCIAL) + len(TANGLISH_PHISHING)

    tanglish_facts = {
        "leet_map_size": len(LEET_MAP),
        "normalization_dict_size": len(NORMALIZATION_DICT),
        "slang_dict_size": len(slang_dict),
        "tanglish_markers_size": len(TANGLISH_MARKERS),
        "english_threat_lexicon_size": en_threats,
        "tanglish_threat_lexicon_size": ta_threats,
        "safe_exemptions_size": len(SAFE_EXEMPTIONS),
        "default_rules_size": len(DEFAULT_RULES),
        "ambiguous_short_tokens_size": len(AMBIGUOUS_SHORT_TOKENS),
        "shorteners_size": len(SHORTENERS),
        "suspicious_tlds_size": len(SUSPICIOUS_TLDS),
        "similarity_threshold": 0.75,
        "max_edit_distance": 2,
        "min_token_length": 4,
        "tanglish_lexicon_token_coverage_pct": round(ta_cov / max(1, ta_tot) * 100.0, 2),
        "tanglish_tokens_covered": ta_cov,
        "tanglish_tokens_total": ta_tot,
        "eval_vocab_coverage_pct": round(ev_cov / max(1, ev_tot) * 100.0, 2),
        "eval_tokens_covered": ev_cov,
        "eval_tokens_total": ev_tot,
        "bilstm_vocab_size": len(vocab),
        "tfidf_vocab_size": len(train_vocab),
        "module_usage_note": {
            "normalization.py": "Deterministic LEET_MAP (9), NORMALIZATION_DICT (47), repetition collapse; no Levenshtein fuzzy matching.",
            "clean_text.py": "slang_dict.json (40) and negation-preserving stopword filtering; no Levenshtein fuzzy matching.",
            "fuzzy_url.py": "Defines levenshtein_similarity >= 0.75, max_distance=2, min_length=4, fuzzy_match_best tie-breaker, 14-token guard, and deterministic analyze_urls.",
            "analyzer.py": "Calls fuzzy_match_token (sim>=0.75, D_lev<=2, len>=4) for ENGLISH_CREDENTIALS only; uses exact substring checks for Tanglish threat phrases.",
            "evaluation_scripts": "Calls fuzzy_match_best strictly to compute Tanglish lexicon token coverage.",
        },
    }

    # Generate new Fig. 2 (model comparison across test_v1 and test_tanglish)
    plot_keys = ["Logistic Regression", "Linear SVM", "Random Forest", "BiLSTM", "DistilBERT (standalone)", "Old Scalar Hybrid", "Final Learned Fusion"]
    short_names = ["LR", "SVM", "RF", "BiLSTM", "DistilBERT", "OldScalar", "FinalFusion"]
    v1_accs = [res_v1["models"][m]["accuracy"] for m in plot_keys]
    v1_f1s = [res_v1["models"][m]["f1_macro"] for m in plot_keys]
    tg_accs = [res_tg["models"][m]["accuracy"] for m in plot_keys]
    tg_f1s = [res_tg["models"][m]["f1_macro"] for m in plot_keys]

    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6), sharey=True)
    x_pos = np.arange(len(short_names))
    wb = 0.36
    for ax, acc_l, f1_l, title in [
        (axes[0], v1_accs, v1_f1s, "Original Held-Out Test (N=600)"),
        (axes[1], tg_accs, tg_f1s, "Code-Mixed Tanglish Test (N=300)"),
    ]:
        b1 = ax.bar(x_pos - wb / 2, acc_l, width=wb, label="Accuracy", color="#3B6EA5", edgecolor="black", linewidth=0.6)
        b2 = ax.bar(x_pos + wb / 2, f1_l, width=wb, label="Macro-F1", color="#E07A38", edgecolor="black", linewidth=0.6)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(short_names, rotation=25, ha="right", fontsize=8)
        ax.set_ylim(0.35, 0.85)
        ax.set_title(title, fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for rect in list(b1) + list(b2):
            h = rect.get_height()
            ax.text(rect.get_x() + rect.get_width() / 2, h + 0.01, f"{h:.2f}", ha="center", va="bottom", fontsize=6.5, rotation=90)
    axes[0].set_ylabel("Score", fontsize=9)
    axes[0].legend(fontsize=8, loc="upper left")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "model_comparison_v2.png"), dpi=300)
    plt.close()

    # Check 4.5 invariants
    comp_sum = (
        latency_profile["preprocessing_lang"]["avg_ms"]
        + latency_profile["tfidf_lr"]["avg_ms"]
        + latency_profile["bilstm"]["avg_ms"]
        + latency_profile["distilbert"]["avg_ms"]
        + latency_profile["rule_url_fusion"]["avg_ms"]
    )
    with open(os.path.join(DATA_V2, "stats.json")) as f:
        dstats = json.load(f)

    assert sum(dstats["split_sizes"].values()) == dstats["total_messages"]
    assert sum(dstats["source_counts"].values()) == dstats["total_messages"]

    final_metrics = {
        "environment": {
            "os": platform.platform(),
            "cpu": platform.processor(),
            "logical_cores": os.cpu_count(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "transformers": transformers.__version__,
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
        "dataset_stats_source": "data_v2/stats.json",
        "dataset_stats": dstats,
        "phase3_config_source": "improve/final_config.json",
        "phase3_config": cfg,
        "test_v1": res_v1,
        "test_tanglish": res_tg,
        "latency_profile": latency_profile,
        "latency_component_sum_ms": round(comp_sum, 2),
        "tanglish_facts": tanglish_facts,
    }
    out_json = os.path.join(IMP_DIR, "final_metrics.json")
    with open(out_json, "w") as f:
        json.dump(final_metrics, f, indent=2)
    print("Saved Phase 4 final_metrics.json and model_comparison_v2.png cleanly!", flush=True)


if __name__ == "__main__":
    main()
