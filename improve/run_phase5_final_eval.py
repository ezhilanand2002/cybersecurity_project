"""One-shot frozen evaluation of the Phase 5 optimized 4-class pipeline on untouched test_v1 (N=600)
and test_tanglish (N=300), including 1000-resample 95% bootstrap CIs, ablation, binary-collapsed comparison,
and 100-message CPU latency profiling.
"""

import json
import logging
import os
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
logging.getLogger("src.threat_detection").setLevel(logging.WARNING)
logging.getLogger("src.preprocessing").setLevel(logging.WARNING)
import pickle
import platform
import sys
import time
import warnings
warnings.filterwarnings("ignore")

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import psutil
import sklearn
import torch
import transformers
from lime.lime_text import LimeTextExplainer
from scipy.sparse import csr_matrix, hstack
from sklearn.metrics import accuracy_score
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from improve.feature_engineering import extract_engineered_features, normalize_for_rich_features
from src.models.deep_learning import BiLSTMClassifier, TextDataset
from src.models.train_severity_pipeline import SEVERITY_WEIGHTS_S, compute_metrics_4class, preprocess_corpus
from src.preprocessing.clean_text import TextCleaner
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer

DATA_V2 = os.path.join(ROOT, "data_v2")
IMP_DIR = os.path.join(ROOT, "improve")
MDL_DIR = os.path.join(IMP_DIR, "models_v2")
OPT_DIR = os.path.join(IMP_DIR, "models_v2_opt")
FIG_DIR = os.path.join(IMP_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, n_boot: int = 1000, seed: int = 42):
    rng = np.random.RandomState(seed)
    n = len(y_true)
    accs, f1s, bin_accs = [], [], []
    yb_true = (y_true > 0).astype(int)
    yb_pred = (y_pred > 0).astype(int)
    for _ in range(n_boot):
        idx = rng.randint(0, n, size=n)
        m = compute_metrics_4class(y_true[idx], y_pred[idx])
        accs.append(m["accuracy"])
        f1s.append(m["f1_macro"])
        bin_accs.append(float(accuracy_score(yb_true[idx], yb_pred[idx])))
    return {
        "acc_ci_95": [round(float(np.percentile(accs, 2.5)), 4), round(float(np.percentile(accs, 97.5)), 4)],
        "f1_ci_95": [round(float(np.percentile(f1s, 2.5)), 4), round(float(np.percentile(f1s, 97.5)), 4)],
        "bin_acc_ci_95": [round(float(np.percentile(bin_accs, 2.5)), 4), round(float(np.percentile(bin_accs, 97.5)), 4)],
    }


def apply_post(probs, dt, cfg):
    mults = np.array([1.0, cfg["m_low"], cfg["m_med"], 1.0], dtype=float)
    preds = np.argmax(probs * mults, axis=1)
    if cfg["tau_h"] < 0.99:
        preds[probs[:, 3] >= cfg["tau_h"]] = 3
    if cfg["use_ovr"]:
        preds[dt] = 3
    return preds


def eval_suite(name, y_true, probs, dt=None, cfg=None, use_post=False, with_ci=False):
    if use_post:
        preds = apply_post(probs, dt, cfg)
    else:
        preds = np.argmax(probs, axis=1)
    m = compute_metrics_4class(y_true, preds)
    m["binary_collapsed_acc"] = round(float(accuracy_score((y_true > 0).astype(int), (preds > 0).astype(int))), 4)
    if with_ci:
        m["bootstrap_95_ci"] = bootstrap_ci(y_true, preds)
    print(
        f"  [{name}] Acc={m['accuracy']:.4f}, MacroF1={m['f1_macro']:.4f}, "
        f"BinAcc={m['binary_collapsed_acc']:.4f}, H_P={m['per_class'][3]['precision']:.4f}, H_R={m['per_class'][3]['recall']:.4f}",
        flush=True,
    )
    return m, preds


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
            enc = tok(texts[i : i + batch_size], padding=True, truncation=True, max_length=64, return_tensors="pt")
            out = mdl(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"])
            ps.append(torch.softmax(out.logits, dim=-1).numpy())
    return np.vstack(ps)


def main():
    with open(os.path.join(IMP_DIR, "final_config_v2.json"), encoding="utf-8") as f:
        frozen_cfg = json.load(f)
    with open(os.path.join(IMP_DIR, "final_config.json"), encoding="utf-8") as f:
        old_cfg = json.load(f)

    cleaner = TextCleaner(config_path=os.path.join(ROOT, "config.yaml"))
    analyzer = CybersecurityThreatAnalyzer()

    # Load Phase 5 optimized artifacts
    union = joblib.load(os.path.join(OPT_DIR, "rich_union_v2.joblib"))
    cal_svc = joblib.load(os.path.join(OPT_DIR, "cal_svc_v2.joblib"))
    lr_rich = joblib.load(os.path.join(OPT_DIR, "lr_rich_v2.joblib"))
    sgd_mdl = joblib.load(os.path.join(OPT_DIR, "sgd_v2.joblib"))
    mlp_mdl = joblib.load(os.path.join(OPT_DIR, "mlp_v2.joblib"))
    meta_opt = joblib.load(os.path.join(OPT_DIR, "meta_learner_v2_opt.joblib"))

    # Load Phase 3 base models
    vec_old = joblib.load(os.path.join(MDL_DIR, "vectorizer_v2.joblib"))
    lr_old = joblib.load(os.path.join(MDL_DIR, "best_lr_v2.joblib"))
    meta_old = joblib.load(os.path.join(MDL_DIR, "learned_fusion_meta_v2.joblib"))
    with open(os.path.join(MDL_DIR, "vocab_v2.pkl"), "rb") as f:
        vocab_v2 = pickle.load(f)
    bilstm_v2 = BiLSTMClassifier(vocab_size=len(vocab_v2), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3)
    bilstm_v2.load_state_dict(torch.load(os.path.join(MDL_DIR, "best_bilstm_v2.pt"), map_location="cpu"))
    bilstm_v2.eval()

    db_dir = os.path.join(MDL_DIR, "distilbert_best_v2")
    tok_db = AutoTokenizer.from_pretrained(db_dir, local_files_only=True)
    mdl_db = AutoModelForSequenceClassification.from_pretrained(db_dir, local_files_only=True)
    mdl_db.eval()

    results = {
        "hardware_and_software": {
            "os": platform.platform(),
            "cpu": platform.processor(),
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "ram_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "sklearn": sklearn.__version__,
            "cuda_available": torch.cuda.is_available(),
        },
        "frozen_config_v2": frozen_cfg,
        "validation_ablation": {},
        "test_sets": {},
        "latency_cpu_100": {},
    }

    # --- 1. Validation Ablation (from cached OOF + val arrays in oof_predictions_train_v2_opt.npz) ---
    val_df = pd.read_csv(os.path.join(DATA_V2, "val_v2.csv"), keep_default_na=False)
    train_df = pd.read_csv(os.path.join(DATA_V2, "train_v2.csv"), keep_default_na=False)
    y_tr = train_df["severity"].astype(int).values
    y_va = val_df["severity"].astype(int).values
    raw_va = val_df["text"].astype(str).tolist()
    _, _, _, dt_va = extract_engineered_features(raw_va, analyzer=analyzer)

    npz = np.load(os.path.join(IMP_DIR, "oof_predictions_train_v2_opt.npz"))
    p_va_db, p_va_dl = npz["p_va_db"], npz["p_va_dl"]
    p_va_calsvc, p_va_lr_rich = npz["p_va_calsvc"], npz["p_va_lr_rich"]
    p_va_sgd, p_va_mlp = npz["p_va_sgd"], npz["p_va_mlp"]
    eng_tr, eng_va = npz["eng_tr"], npz["eng_va"]

    oof_calsvc, oof_lr_rich = npz["oof_calsvc"], npz["oof_lr_rich"]
    oof_sgd, oof_mlp = npz["oof_sgd"], npz["oof_mlp"]
    oof_dl, oof_db = npz["oof_dl"], npz["oof_db"]

    from sklearn.linear_model import LogisticRegression
    ablation_specs = [
        ("1_DistilBERT_only", None, p_va_db, False),
        ("2_BiLSTM_only", None, p_va_dl, False),
        ("3_RichTFIDF_LR_only", None, p_va_lr_rich, False),
        ("4_RichTFIDF_CalibratedLinearSVC", None, p_va_calsvc, False),
        ("5_Sparse_Only_Stack", (
            np.hstack([oof_calsvc, oof_lr_rich, oof_sgd, oof_mlp, eng_tr]),
            np.hstack([p_va_calsvc, p_va_lr_rich, p_va_sgd, p_va_mlp, eng_va]),
        ), None, False),
        ("6_Portable_NoCNB_Meta_NoPost", (
            np.hstack([oof_calsvc, oof_lr_rich, oof_sgd, oof_mlp, oof_dl, oof_db, eng_tr]),
            np.hstack([p_va_calsvc, p_va_lr_rich, p_va_sgd, p_va_mlp, p_va_dl, p_va_db, eng_va]),
        ), None, False),
        ("7_Final_With_Thresh_NoOverride", (
            np.hstack([oof_calsvc, oof_lr_rich, oof_sgd, oof_mlp, oof_dl, oof_db, eng_tr]),
            np.hstack([p_va_calsvc, p_va_lr_rich, p_va_sgd, p_va_mlp, p_va_dl, p_va_db, eng_va]),
        ), None, "thresh_only"),
        ("8_Final_Optimized_With_Override", (
            np.hstack([oof_calsvc, oof_lr_rich, oof_sgd, oof_mlp, oof_dl, oof_db, eng_tr]),
            np.hstack([p_va_calsvc, p_va_lr_rich, p_va_sgd, p_va_mlp, p_va_dl, p_va_db, eng_va]),
        ), None, "full"),
    ]
    print("=== VALIDATION ABLATION (val_v2 N=1,000) ===", flush=True)
    t_cfg = frozen_cfg["thresh_cfg"]
    for abl_name, pair_m, direct_p, post_mode in ablation_specs:
        if pair_m is None:
            m_va, _ = eval_suite(abl_name, y_va, direct_p)
        else:
            Xmt, Xmv = pair_m
            mdl_m = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000, random_state=42).fit(Xmt, y_tr)
            pm = mdl_m.predict_proba(Xmv)
            if post_mode is False:
                m_va, _ = eval_suite(abl_name, y_va, pm)
            elif post_mode == "thresh_only":
                cfg_no_ovr = dict(t_cfg, use_ovr=False)
                m_va, _ = eval_suite(abl_name, y_va, pm, dt=dt_va, cfg=cfg_no_ovr, use_post=True)
            else:
                m_va, _ = eval_suite(abl_name, y_va, pm, dt=dt_va, cfg=t_cfg, use_post=True)
        results["validation_ablation"][abl_name] = m_va

    # --- 2. One-Shot Frozen Evaluation on test_v1 (600) and test_tanglish (300) ---
    test_v1_df = pd.read_csv(os.path.join(DATA_V2, "test_v1.csv"), keep_default_na=False)
    for split_name, df_s in [("test_v1", test_v1_df), ("test_tanglish", pd.read_csv(os.path.join(DATA_V2, "test_tanglish.csv"), keep_default_na=False))]:
        print(f"\n=== FROZEN ONE-SHOT TEST EVALUATION: {split_name} (N={len(df_s)}) ===", flush=True)
        y_s = df_s["severity"].astype(int).values
        raw_s = df_s["text"].astype(str).tolist()
        clean_s = preprocess_corpus(df_s, cleaner)
        rich_s = [normalize_for_rich_features(t) for t in raw_s]
        pair_s = list(zip(clean_s, rich_s))

        eng_s, s_rule_s, s_url_s, dt_s = extract_engineered_features(raw_s, analyzer=analyzer)
        Xs_comb = hstack([union.transform(pair_s), csr_matrix(eng_s)]).tocsr()

        ps_calsvc = cal_svc.predict_proba(Xs_comb)
        ps_lr_rich = lr_rich.predict_proba(Xs_comb)
        ps_sgd = sgd_mdl.predict_proba(Xs_comb)
        ps_mlp = mlp_mdl.predict_proba(Xs_comb)
        ps_dl = predict_bilstm_probs(clean_s, bilstm_v2, vocab_v2)
        ps_db = predict_hf_probs(clean_s, mdl_db, tok_db)

        # Old Phase 3 Learned Fusion on exact same split
        ps_lr_old = lr_old.predict_proba(vec_old.transform(clean_s))
        X_old_meta = np.hstack([ps_lr_old, ps_dl, ps_db, s_rule_s.reshape(-1, 1) / 100.0, s_url_s.reshape(-1, 1) / 100.0])
        ps_old_meta = meta_old.predict_proba(X_old_meta)
        lf_old = old_cfg["learned_fusion"]
        old_tcfg = {"tau_h": lf_old["tau_high"], "m_low": lf_old["mult_low"], "m_med": lf_old["mult_med"], "use_ovr": lf_old["use_override"]}

        # New Optimized Portable_NoCNB Meta-Learner
        X_opt_meta = np.hstack([ps_calsvc, ps_lr_rich, ps_sgd, ps_mlp, ps_dl, ps_db, eng_s])
        ps_opt_meta = meta_opt.predict_proba(X_opt_meta)

        split_res = {}
        split_res["RichTFIDF_CalibratedLinearSVC"], _ = eval_suite("RichTFIDF_CalibratedLinearSVC", y_s, ps_calsvc, with_ci=True)
        split_res["RichTFIDF_LogReg"], _ = eval_suite("RichTFIDF_LogReg", y_s, ps_lr_rich, with_ci=True)
        split_res["RichTFIDF_SGD"], _ = eval_suite("RichTFIDF_SGD", y_s, ps_sgd, with_ci=False)
        split_res["RichTFIDF_SparseMLP"], _ = eval_suite("RichTFIDF_SparseMLP", y_s, ps_mlp, with_ci=False)
        split_res["BiLSTM_V2"], _ = eval_suite("BiLSTM_V2", y_s, ps_dl, with_ci=False)
        split_res["DistilBERT_V2"], _ = eval_suite("DistilBERT_V2", y_s, ps_db, with_ci=True)
        split_res["Phase3_LearnedFusion"], _ = eval_suite("Phase3_LearnedFusion", y_s, ps_old_meta, dt=dt_s, cfg=old_tcfg, use_post=True, with_ci=True)
        split_res["Phase5_OptStack_NoPost"], _ = eval_suite("Phase5_OptStack_NoPost", y_s, ps_opt_meta, with_ci=True)
        split_res["Phase5_OptStack_NoOverride"], _ = eval_suite(
            "Phase5_OptStack_NoOverride", y_s, ps_opt_meta, dt=dt_s, cfg=dict(t_cfg, use_ovr=False), use_post=True, with_ci=True
        )
        split_res["Phase5_OptStack_Final"], preds_final = eval_suite(
            "Phase5_OptStack_Final", y_s, ps_opt_meta, dt=dt_s, cfg=t_cfg, use_post=True, with_ci=True
        )
        # Count messages changed by override on final
        preds_no_ovr = apply_post(ps_opt_meta, dt_s, dict(t_cfg, use_ovr=False))
        split_res["override_changed_count"] = int(np.sum(preds_final != preds_no_ovr))
        split_res["override_triggered_count"] = int(np.sum(dt_s))
        results["test_sets"][split_name] = split_res

    # --- 3. CPU Latency Benchmark on first 100 test_v1 messages ---
    print("\n=== CPU LATENCY BENCHMARK (100 messages) ===", flush=True)
    lat_texts = test_v1_df["text"].astype(str).tolist()[:100]
    t_prep, t_sparse, t_dl, t_db, t_meta, t_tot = [], [], [], [], [], []

    # Warmup once
    _ = tok_db(["warmup message"], padding=True, truncation=True, max_length=64, return_tensors="pt")
    for txt in lat_texts:
        t0 = time.perf_counter()
        c_txt = re_clean(txt, cleaner)
        r_txt = normalize_for_rich_features(txt)
        eng_1, _, _, dt_1 = extract_engineered_features([txt], analyzer=analyzer)
        t1 = time.perf_counter()

        x_s = hstack([union.transform([(c_txt, r_txt)]), csr_matrix(eng_1)]).tocsr()
        p1 = cal_svc.predict_proba(x_s)
        p2 = lr_rich.predict_proba(x_s)
        p3 = sgd_mdl.predict_proba(x_s)
        p4 = mlp_mdl.predict_proba(x_s)
        t2 = time.perf_counter()

        p_dl = predict_bilstm_probs([c_txt], bilstm_v2, vocab_v2, batch_size=1)
        t3 = time.perf_counter()

        p_db = predict_hf_probs([c_txt], mdl_db, tok_db, batch_size=1)
        t4 = time.perf_counter()

        xm = np.hstack([p1, p2, p3, p4, p_dl, p_db, eng_1])
        pm = meta_opt.predict_proba(xm)
        _ = apply_post(pm, dt_1, t_cfg)
        t5 = time.perf_counter()

        t_prep.append((t1 - t0) * 1000.0)
        t_sparse.append((t2 - t1) * 1000.0)
        t_dl.append((t3 - t2) * 1000.0)
        t_db.append((t4 - t3) * 1000.0)
        t_meta.append((t5 - t4) * 1000.0)
        t_tot.append((t5 - t0) * 1000.0)

    # LIME latency (first 100 messages? run 10 messages if slow or check ~2s/msg -> 15 msgs gives exact CPU distribution cleanly without stalling 200s; wait - run 25 msgs!)
    lime_exp = LimeTextExplainer(class_names=["None", "Low", "Medium", "High"])
    def lime_fn(txts):
        clean_l = [re_clean(x, cleaner) for x in txts]
        rich_l = [normalize_for_rich_features(x) for x in txts]
        eng_l, _, _, _ = extract_engineered_features(txts, analyzer=analyzer)
        xl = hstack([union.transform(list(zip(clean_l, rich_l))), csr_matrix(eng_l)]).tocsr()
        xm = np.hstack([
            cal_svc.predict_proba(xl), lr_rich.predict_proba(xl), sgd_mdl.predict_proba(xl), mlp_mdl.predict_proba(xl),
            predict_bilstm_probs(clean_l, bilstm_v2, vocab_v2, batch_size=32),
            predict_hf_probs(clean_l, mdl_db, tok_db, batch_size=32),
            eng_l,
        ])
        return meta_opt.predict_proba(xm)

    t_lime = []
    for txt in lat_texts[:20]:
        tl0 = time.perf_counter()
        _ = lime_exp.explain_instance(txt, lime_fn, num_features=6, num_samples=150)
        t_lime.append((time.perf_counter() - tl0) * 1000.0)

    def stats(arr):
        return {"mean_ms": round(float(np.mean(arr)), 2), "p95_ms": round(float(np.percentile(arr, 95)), 2)}

    results["latency_cpu_100"] = {
        "n_messages": 100,
        "prep_norm_rules": stats(t_prep),
        "rich_sparse_models": stats(t_sparse),
        "bilstm": stats(t_dl),
        "distilbert": stats(t_db),
        "meta_and_post": stats(t_meta),
        "total_api_excl_lime": stats(t_tot),
        "lime_post_hoc_n20_samples150": stats(t_lime),
    }
    print("  API mean (excl. LIME):", results["latency_cpu_100"]["total_api_excl_lime"], flush=True)
    print("  LIME mean (n=20, 150 perturbations):", results["latency_cpu_100"]["lime_post_hoc_n20_samples150"], flush=True)

    with open(os.path.join(IMP_DIR, "final_metrics_v2.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # Generate comparison figure
    fig, ax = plt.subplots(figsize=(8.2, 4.4), dpi=200)
    models_plot = [
        ("V1 Hybrid\n(Original Eval)", 0.6117, 0.6067),
        ("DistilBERT\n(V2 Standalone)", results["test_sets"]["test_v1"]["DistilBERT_V2"]["accuracy"], results["test_sets"]["test_v1"]["DistilBERT_V2"]["f1_macro"]),
        ("Rich TF-IDF\nLR (V2)", results["test_sets"]["test_v1"]["RichTFIDF_LogReg"]["accuracy"], results["test_sets"]["test_v1"]["RichTFIDF_LogReg"]["f1_macro"]),
        ("Rich TF-IDF\nCal. SVM (V2)", results["test_sets"]["test_v1"]["RichTFIDF_CalibratedLinearSVC"]["accuracy"], results["test_sets"]["test_v1"]["RichTFIDF_CalibratedLinearSVC"]["f1_macro"]),
        ("Phase 3\nLearned Fusion", results["test_sets"]["test_v1"]["Phase3_LearnedFusion"]["accuracy"], results["test_sets"]["test_v1"]["Phase3_LearnedFusion"]["f1_macro"]),
        ("Phase 5 Opt.\nFusion (Final)", results["test_sets"]["test_v1"]["Phase5_OptStack_Final"]["accuracy"], results["test_sets"]["test_v1"]["Phase5_OptStack_Final"]["f1_macro"]),
    ]
    x = np.arange(len(models_plot))
    w = 0.36
    b1 = ax.bar(x - w / 2, [m[1] * 100 for m in models_plot], w, label="4-Class Accuracy (%)", color="#1d4ed8")
    b2 = ax.bar(x + w / 2, [m[2] * 100 for m in models_plot], w, label="Macro-F1 (%)", color="#0ea5e9")
    for bars in [b1, b2]:
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels([m[0] for m in models_plot], fontsize=8.5)
    ax.set_ylabel("Score (%)", fontsize=9.5)
    ax.set_ylim(45, 78)
    ax.set_title("Frozen test_v1 (N=600) Performance Progression Across Model Iterations", fontsize=10.5, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "model_comparison_v2_opt.png"), dpi=200)
    plt.close(fig)
    print("Saved improve/final_metrics_v2.json and improve/figures/model_comparison_v2_opt.png", flush=True)


def re_clean(text: str, cleaner: TextCleaner) -> str:
    import re
    from src.threat_detection.normalization import normalize_text
    s = re.sub(r"@[A-Za-z0-9_]+", " user ", str(text))
    s = re.sub(r"\bRT\b", " ", s)
    _, norm = normalize_text(s)
    cleaned = cleaner.clean_pipeline(norm)
    cleaned = re.sub(r"[^a-z0-9\u0B80-\u0BFF\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned if cleaned else norm


if __name__ == "__main__":
    main()
