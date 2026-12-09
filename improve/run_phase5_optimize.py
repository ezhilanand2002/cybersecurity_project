"""Phase 5 Systematic Validation-Only Optimization (train_v2 -> val_v2 ONLY).
Tests normalization ablations, rich word+char TF-IDF FeatureUnions, engineered domain/lexicon features,
diverse calibrated linear/nonlinear/dense embedding models, and 5-fold OOF stacking inside train_v2.
Never reads test_v1.csv or test_tanglish.csv during optimization.
"""

import csv
import json
import os
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
import pickle
import sys
import time
import warnings
warnings.filterwarnings("ignore")

import joblib
import numpy as np
import pandas as pd
import torch
from scipy.sparse import hstack, csr_matrix
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, RidgeClassifier, SGDClassifier
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import ComplementNB
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from improve.feature_engineering import (
    ColumnTextExtractor,
    extract_engineered_features,
    normalize_for_rich_features,
)
from src.models.deep_learning import BiLSTMClassifier, TextDataset
from src.models.train_severity_pipeline import (
    SEVERITY_WEIGHTS_S,
    compute_metrics_4class,
    preprocess_corpus,
)
from src.preprocessing.clean_text import TextCleaner
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer

DATA_V2 = os.path.join(ROOT, "data_v2")
IMP_DIR = os.path.join(ROOT, "improve")
MDL_DIR = os.path.join(IMP_DIR, "models_v2")
OPT_DIR = os.path.join(IMP_DIR, "models_v2_opt")
EXP_CSV = os.path.join(IMP_DIR, "experiments_v2_opt.csv")
os.makedirs(OPT_DIR, exist_ok=True)


def log_opt(records, stage, model, config, y_true, y_pred, sec, notes=""):
    m = compute_metrics_4class(y_true, y_pred)
    pc = m["per_class"]
    y_bin_true = (y_true > 0).astype(int)
    y_bin_pred = (y_pred > 0).astype(int)
    bin_acc = float(accuracy_score(y_bin_true, y_bin_pred))
    row = {
        "stage": stage,
        "model": model,
        "config": config,
        "val_acc": m["accuracy"],
        "val_macro_f1": m["f1_macro"],
        "val_weighted_f1": m["f1_weighted"],
        "val_binary_acc": round(bin_acc, 4),
        "val_f1_none": pc[0]["f1"],
        "val_f1_low": pc[1]["f1"],
        "val_f1_med": pc[2]["f1"],
        "val_f1_high": pc[3]["f1"],
        "val_high_prec": pc[3]["precision"],
        "val_high_rec": pc[3]["recall"],
        "train_sec": round(sec, 2),
        "notes": notes,
    }
    records.append(row)
    print(
        f"[{stage}] {model} ({config}): acc={row['val_acc']:.4f}, f1={row['val_macro_f1']:.4f}, "
        f"bin_acc={row['val_binary_acc']:.4f}, H_P={row['val_high_prec']:.4f}, H_R={row['val_high_rec']:.4f} ({sec:.1f}s)",
        flush=True,
    )
    return row


def softmax_scores(raw_scores: np.ndarray) -> np.ndarray:
    e = np.exp(raw_scores - np.max(raw_scores, axis=1, keepdims=True))
    return e / np.sum(e, axis=1, keepdims=True)


def pool_h4_cache(pt_path: str) -> np.ndarray:
    obj = torch.load(pt_path, map_location="cpu", weights_only=False)
    h4_list = obj["h4_list"]
    dim = h4_list[0].shape[-1]
    out = np.zeros((len(h4_list), dim * 2), dtype=np.float32)
    for i, t in enumerate(h4_list):
        t = t.float()
        out[i, :dim] = t.mean(dim=0).numpy()
        out[i, dim:] = t.max(dim=0)[0].numpy()
    return out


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


def build_rich_union(max_w=18000, max_c=22000, use_clean=True, use_rich=True):
    transformers = []
    if use_clean:
        transformers.append((
            "clean_word",
            Pipeline([
                ("sel", ColumnTextExtractor(0)),
                ("tfidf", TfidfVectorizer(analyzer="word", ngram_range=(1, 3), max_features=max_w, min_df=2, sublinear_tf=True)),
            ]),
        ))
    if use_rich:
        transformers.append((
            "rich_word",
            Pipeline([
                ("sel", ColumnTextExtractor(1)),
                ("tfidf", TfidfVectorizer(analyzer="word", ngram_range=(1, 3), max_features=max_w, min_df=2, token_pattern=r"(?u)\b\w+\b|[!?*@#]+", sublinear_tf=True)),
            ]),
        ))
        transformers.append((
            "rich_char_wb",
            Pipeline([
                ("sel", ColumnTextExtractor(1)),
                ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), max_features=max_c, min_df=2, sublinear_tf=True)),
            ]),
        ))
        transformers.append((
            "rich_char",
            Pipeline([
                ("sel", ColumnTextExtractor(1)),
                ("tfidf", TfidfVectorizer(analyzer="char", ngram_range=(3, 5), max_features=max_c // 2, min_df=3, sublinear_tf=True)),
            ]),
        ))
    return FeatureUnion(transformers)


def apply_postprocessing(probs: np.ndarray, direct_threats: np.ndarray, tau_h: float, mults: tuple, use_ovr: bool = True):
    adj = probs * np.array(mults, dtype=float)
    preds = np.argmax(adj, axis=1)
    if tau_h < 0.99:
        preds[probs[:, 3] >= tau_h] = 3
    if use_ovr:
        preds[direct_threats] = 3
    return preds


def main():
    records = []
    train_df = pd.read_csv(os.path.join(DATA_V2, "train_v2.csv"), keep_default_na=False)
    val_df = pd.read_csv(os.path.join(DATA_V2, "val_v2.csv"), keep_default_na=False)

    y_tr = train_df["severity"].astype(int).values
    y_va = val_df["severity"].astype(int).values
    raw_tr = train_df["text"].astype(str).tolist()
    raw_va = val_df["text"].astype(str).tolist()

    cleaner = TextCleaner(config_path=os.path.join(ROOT, "config.yaml"))
    analyzer = CybersecurityThreatAnalyzer()

    t0 = time.perf_counter()
    clean_tr = preprocess_corpus(train_df, cleaner)
    clean_va = preprocess_corpus(val_df, cleaner)
    rich_tr = [normalize_for_rich_features(t) for t in raw_tr]
    rich_va = [normalize_for_rich_features(t) for t in raw_va]
    pair_tr = list(zip(clean_tr, rich_tr))
    pair_va = list(zip(clean_va, rich_va))

    eng_tr, s_rule_tr, s_url_tr, dt_tr = extract_engineered_features(raw_tr, analyzer=analyzer)
    eng_va, s_rule_va, s_url_va, dt_va = extract_engineered_features(raw_va, analyzer=analyzer)
    print(f"Prepared normalized texts and engineered features ({time.perf_counter()-t0:.1f}s).", flush=True)

    # ---- Stage A: Normalization Ablation with fixed LinearSVC + LR ----
    for norm_name, union_fn in [
        ("legacy_clean_only", lambda: build_rich_union(18000, 22000, use_clean=True, use_rich=False)),
        ("rich_norm_only", lambda: build_rich_union(18000, 22000, use_clean=False, use_rich=True)),
        ("dual_clean_plus_rich", lambda: build_rich_union(18000, 22000, use_clean=True, use_rich=True)),
    ]:
        t1 = time.perf_counter()
        u = union_fn()
        Xtr_s = u.fit_transform(pair_tr)
        Xva_s = u.transform(pair_va)
        svm = LinearSVC(C=0.25, class_weight="balanced", random_state=42)
        svm.fit(Xtr_s, y_tr)
        log_opt(records, "A_norm_ablation", "LinearSVC_C0.25", norm_name, y_va, svm.predict(Xva_s), time.perf_counter() - t1)

    # Fit primary winning FeatureUnion (check dual vs rich!)
    best_norm_row = max([r for r in records if r["stage"] == "A_norm_ablation"], key=lambda r: r["val_macro_f1"])
    use_c = "clean" in best_norm_row["config"]
    use_r = "rich" in best_norm_row["config"]
    print(f"Selected normalization mode on val_v2: {best_norm_row['config']}", flush=True)

    t1 = time.perf_counter()
    union_main = build_rich_union(20000, 26000, use_clean=use_c, use_rich=use_r)
    Xtr_txt = union_main.fit_transform(pair_tr)
    Xva_txt = union_main.transform(pair_va)
    scaler_eng = StandardScaler()
    eng_tr_sc = scaler_eng.fit_transform(eng_tr)
    eng_va_sc = scaler_eng.transform(eng_va)
    # Non-negative engineered features for NB vs standardized for linear models
    Xtr_comb = hstack([Xtr_txt, csr_matrix(eng_tr)]).tocsr()
    Xva_comb = hstack([Xva_txt, csr_matrix(eng_va)]).tocsr()
    print(f"Built sparse FeatureUnion matrix: {Xtr_comb.shape} in {time.perf_counter()-t1:.1f}s", flush=True)

    # ---- Stage B: Classifier & Hyperparameter Sweep on val_v2 ----
    base_models_va = {}
    for c_val in [0.1, 0.2, 0.35, 0.5, 1.0]:
        for cw in ["balanced", None]:
            t1 = time.perf_counter()
            mdl = LinearSVC(C=c_val, class_weight=cw, random_state=42)
            mdl.fit(Xtr_comb, y_tr)
            preds = mdl.predict(Xva_comb)
            log_opt(records, "B_svm_sweep", "LinearSVC", f"C={c_val},cw={cw}", y_va, preds, time.perf_counter() - t1)

    for c_val in [0.5, 1.0, 2.0, 4.0]:
        for cw in ["balanced", None]:
            t1 = time.perf_counter()
            mdl = LogisticRegression(C=c_val, class_weight=cw, max_iter=1000, random_state=42)
            mdl.fit(Xtr_comb, y_tr)
            preds = mdl.predict(Xva_comb)
            row = log_opt(records, "B_lr_sweep", "LogReg", f"C={c_val},cw={cw}", y_va, preds, time.perf_counter() - t1)
            base_models_va[f"lr_C{c_val}_cw{cw}"] = (mdl.predict_proba(Xva_comb), row)

    for alpha in [1e-5, 5e-5, 1e-4]:
        t1 = time.perf_counter()
        mdl = SGDClassifier(loss="log_loss", alpha=alpha, class_weight="balanced", max_iter=1000, random_state=42)
        mdl.fit(Xtr_comb, y_tr)
        preds = mdl.predict(Xva_comb)
        row = log_opt(records, "B_sgd_sweep", "SGD_LogLoss", f"alpha={alpha}", y_va, preds, time.perf_counter() - t1)
        base_models_va[f"sgd_{alpha}"] = (mdl.predict_proba(Xva_comb), row)

    for alpha in [0.2, 0.5, 1.0]:
        t1 = time.perf_counter()
        mdl = ComplementNB(alpha=alpha)
        # ComplementNB needs non-negative inputs -> shift col 15 (-1->0)
        eng_nn_tr = np.clip(eng_tr, 0.0, None)
        eng_nn_va = np.clip(eng_va, 0.0, None)
        mdl.fit(hstack([Xtr_txt, csr_matrix(eng_nn_tr)]), y_tr)
        preds = mdl.predict(hstack([Xva_txt, csr_matrix(eng_nn_va)]))
        row = log_opt(records, "B_nb_sweep", "ComplementNB", f"alpha={alpha}", y_va, preds, time.perf_counter() - t1)
        base_models_va[f"cnb_{alpha}"] = (mdl.predict_proba(hstack([Xva_txt, csr_matrix(eng_nn_va)])), row)

    # Calibrated LinearSVC (best C from sweep)
    best_svm_row = max([r for r in records if r["stage"] == "B_svm_sweep"], key=lambda r: r["val_macro_f1"])
    best_svm_cfg = best_svm_row["config"]
    best_svm_c = float(best_svm_cfg.split(",")[0].split("=")[1])
    best_svm_cw_str = best_svm_cfg.split(",")[1].split("=")[1]
    best_svm_cw = None if best_svm_cw_str == "None" else best_svm_cw_str
    t1 = time.perf_counter()
    cal_svc = CalibratedClassifierCV(LinearSVC(C=best_svm_c, class_weight=best_svm_cw, random_state=42), cv=3, method="sigmoid")
    cal_svc.fit(Xtr_comb, y_tr)
    p_va_calsvc = cal_svc.predict_proba(Xva_comb)
    log_opt(records, "B_calibrated", "CalibratedLinearSVC", best_svm_cfg, y_va, np.argmax(p_va_calsvc, axis=1), time.perf_counter() - t1)

    # Sparse MLP on TF-IDF + engineered features
    t1 = time.perf_counter()
    mlp = MLPClassifier(hidden_layer_sizes=(96,), alpha=0.1, max_iter=15, early_stopping=True, validation_fraction=0.1, random_state=42)
    mlp.fit(Xtr_comb, y_tr)
    p_va_mlp = mlp.predict_proba(Xva_comb)
    log_opt(records, "B_mlp", "SparseMLP", "hidden=96,alpha=0.1", y_va, np.argmax(p_va_mlp, axis=1), time.perf_counter() - t1)

    # Dense Frozen Pretrained Layer-4 DistilBERT + mDistilBERT Embeddings (mean+max pooled) + Engineered features
    t1 = time.perf_counter()
    h4_db_tr = pool_h4_cache(os.path.join(MDL_DIR, "cache_h4_db_train.pt"))
    h4_db_va = pool_h4_cache(os.path.join(MDL_DIR, "cache_h4_db_val.pt"))
    h4_md_tr = pool_h4_cache(os.path.join(MDL_DIR, "cache_h4_md_train.pt"))
    h4_md_va = pool_h4_cache(os.path.join(MDL_DIR, "cache_h4_md_val.pt"))
    Xtr_dense = np.hstack([h4_db_tr, h4_md_tr, eng_tr_sc])
    Xva_dense = np.hstack([h4_db_va, h4_md_va, eng_va_sc])
    scaler_dense = StandardScaler()
    Xtr_dense_sc = scaler_dense.fit_transform(Xtr_dense)
    Xva_dense_sc = scaler_dense.transform(Xva_dense)

    for c_d in [0.02, 0.05, 0.2]:
        t2 = time.perf_counter()
        dlr = LogisticRegression(C=c_d, class_weight="balanced", max_iter=500, random_state=42)
        dlr.fit(Xtr_dense_sc, y_tr)
        p_va_dense = dlr.predict_proba(Xva_dense_sc)
        log_opt(records, "B_dense_embed", "DenseEmbed_DB+mDB_LR", f"C={c_d},3089d", y_va, np.argmax(p_va_dense, axis=1), time.perf_counter() - t2)

    best_dense_row = max([r for r in records if r["stage"] == "B_dense_embed"], key=lambda r: r["val_macro_f1"])
    best_dense_c = float(best_dense_row["config"].split(",")[0].split("=")[1])
    dense_lr = LogisticRegression(C=best_dense_c, class_weight="balanced", max_iter=500, random_state=42).fit(Xtr_dense_sc, y_tr)
    p_va_dense = dense_lr.predict_proba(Xva_dense_sc)

    # ExtraTrees on Engineered + Probabilities / Dense features
    t1 = time.perf_counter()
    et_dense = ExtraTreesClassifier(n_estimators=300, class_weight="balanced", max_depth=18, random_state=42, n_jobs=-1)
    et_dense.fit(Xtr_dense_sc, y_tr)
    p_va_et = et_dense.predict_proba(Xva_dense_sc)
    log_opt(records, "B_dense_embed", "DenseEmbed_ExtraTrees", "n=300,d=18", y_va, np.argmax(p_va_et, axis=1), time.perf_counter() - t1)

    # ---- Stage C: 5-Fold Honest OOF inside train_v2 for Stacking ----
    print("Computing 5-fold stratified OOF predictions inside train_v2...", flush=True)
    t_oof0 = time.perf_counter()
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    # Pick best LR and SGD configs from val_v2 sweeps
    best_lr_cfg = max([r for r in records if r["stage"] == "B_lr_sweep"], key=lambda r: r["val_macro_f1"])["config"]
    best_lr_c = float(best_lr_cfg.split(",")[0].split("=")[1])
    best_lr_cw_str = best_lr_cfg.split(",")[1].split("=")[1]
    best_lr_cw = None if best_lr_cw_str == "None" else best_lr_cw_str

    best_sgd_cfg = max([r for r in records if r["stage"] == "B_sgd_sweep"], key=lambda r: r["val_macro_f1"])["config"]
    best_sgd_a = float(best_sgd_cfg.split("=")[1])

    best_nb_cfg = max([r for r in records if r["stage"] == "B_nb_sweep"], key=lambda r: r["val_macro_f1"])["config"]
    best_nb_a = float(best_nb_cfg.split("=")[1])

    # Load Phase 3 BiLSTM and DistilBERT validation probs & OOF caches
    oof_dat = np.load(os.path.join(IMP_DIR, "oof_predictions_train_v2.npz"))
    oof_dl = oof_dat["oof_dl"]
    oof_db = oof_dat["oof_db"]

    with open(os.path.join(MDL_DIR, "vocab_v2.pkl"), "rb") as f:
        vocab_v2 = pickle.load(f)
    bilstm_v2 = BiLSTMClassifier(vocab_size=len(vocab_v2), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3)
    bilstm_v2.load_state_dict(torch.load(os.path.join(MDL_DIR, "best_bilstm_v2.pt"), map_location="cpu"))
    p_va_dl = predict_bilstm_probs(clean_va, bilstm_v2, vocab_v2)

    db_dir = os.path.join(MDL_DIR, "distilbert_best_v2")
    tok_db = AutoTokenizer.from_pretrained(db_dir, local_files_only=True)
    mdl_db = AutoModelForSequenceClassification.from_pretrained(db_dir, local_files_only=True)
    p_va_db = predict_hf_probs(clean_va, mdl_db, tok_db)

    oof_calsvc = np.zeros((len(train_df), 4), dtype=np.float64)
    oof_lr_rich = np.zeros((len(train_df), 4), dtype=np.float64)
    oof_sgd = np.zeros((len(train_df), 4), dtype=np.float64)
    oof_cnb = np.zeros((len(train_df), 4), dtype=np.float64)
    oof_mlp = np.zeros((len(train_df), 4), dtype=np.float64)
    oof_dense = np.zeros((len(train_df), 4), dtype=np.float64)

    for fold, (tr_i, va_i) in enumerate(skf.split(pair_tr, y_tr), 1):
        p_f_tr = [pair_tr[i] for i in tr_i]
        p_f_va = [pair_tr[i] for i in va_i]
        u_f = build_rich_union(20000, 26000, use_clean=use_c, use_rich=use_r)
        X_f_tr_t = u_f.fit_transform(p_f_tr)
        X_f_va_t = u_f.transform(p_f_va)
        X_f_tr = hstack([X_f_tr_t, csr_matrix(eng_tr[tr_i])]).tocsr()
        X_f_va = hstack([X_f_va_t, csr_matrix(eng_tr[va_i])]).tocsr()

        m_svc = CalibratedClassifierCV(LinearSVC(C=best_svm_c, class_weight=best_svm_cw, random_state=42), cv=3, method="sigmoid")
        m_svc.fit(X_f_tr, y_tr[tr_i])
        oof_calsvc[va_i] = m_svc.predict_proba(X_f_va)

        m_lr = LogisticRegression(C=best_lr_c, class_weight=best_lr_cw, max_iter=1000, random_state=42)
        m_lr.fit(X_f_tr, y_tr[tr_i])
        oof_lr_rich[va_i] = m_lr.predict_proba(X_f_va)

        m_sgd = SGDClassifier(loss="log_loss", alpha=best_sgd_a, class_weight="balanced", max_iter=1000, random_state=42)
        m_sgd.fit(X_f_tr, y_tr[tr_i])
        oof_sgd[va_i] = m_sgd.predict_proba(X_f_va)

        m_nb = ComplementNB(alpha=best_nb_a)
        m_nb.fit(hstack([X_f_tr_t, csr_matrix(np.clip(eng_tr[tr_i], 0.0, None))]), y_tr[tr_i])
        oof_cnb[va_i] = m_nb.predict_proba(hstack([X_f_va_t, csr_matrix(np.clip(eng_tr[va_i], 0.0, None))]))

        m_mlp = MLPClassifier(hidden_layer_sizes=(96,), alpha=0.1, max_iter=15, early_stopping=True, validation_fraction=0.1, random_state=42)
        m_mlp.fit(X_f_tr, y_tr[tr_i])
        oof_mlp[va_i] = m_mlp.predict_proba(X_f_va)

        sc_f = StandardScaler()
        Xd_tr = sc_f.fit_transform(Xtr_dense[tr_i])
        Xd_va = sc_f.transform(Xtr_dense[va_i])
        m_dn = LogisticRegression(C=best_dense_c, class_weight="balanced", max_iter=500, random_state=42)
        m_dn.fit(Xd_tr, y_tr[tr_i])
        oof_dense[va_i] = m_dn.predict_proba(Xd_va)

    print(f"5-fold OOF stack features computed in {time.perf_counter()-t_oof0:.1f}s.", flush=True)

    # Full-train_v2 versions of the base models for validation & saving
    full_lr_rich = LogisticRegression(C=best_lr_c, class_weight=best_lr_cw, max_iter=1000, random_state=42).fit(Xtr_comb, y_tr)
    p_va_lr_rich = full_lr_rich.predict_proba(Xva_comb)
    full_sgd = SGDClassifier(loss="log_loss", alpha=best_sgd_a, class_weight="balanced", max_iter=1000, random_state=42).fit(Xtr_comb, y_tr)
    p_va_sgd = full_sgd.predict_proba(Xva_comb)
    full_cnb = ComplementNB(alpha=best_nb_a).fit(hstack([Xtr_txt, csr_matrix(np.clip(eng_tr, 0.0, None))]), y_tr)
    p_va_cnb = full_cnb.predict_proba(hstack([Xva_txt, csr_matrix(np.clip(eng_va, 0.0, None))]))

    # Compare Stacking Feature Subsets strictly on val_v2
    # Set 1: Portable stack (NO frozen base dense transformer cache needed at API time!) -> CalSVC + LR_rich + SGD + CNB + MLP + DL + DB + eng
    # Set 2: Portable Fast Stack without MLP -> CalSVC + LR_rich + SGD + CNB + DL + DB + eng
    # Set 3: Full Stack including DenseEmbed (DB+mDB h4) + CalSVC + LR_rich + SGD + CNB + MLP + DL + DB + eng
    stack_variants = {
        "Portable_Sparse_Plus_Neural": (
            np.hstack([oof_calsvc, oof_lr_rich, oof_sgd, oof_cnb, oof_mlp, oof_dl, oof_db, eng_tr]),
            np.hstack([p_va_calsvc, p_va_lr_rich, p_va_sgd, p_va_cnb, p_va_mlp, p_va_dl, p_va_db, eng_va]),
        ),
        "Portable_NoCNB": (
            np.hstack([oof_calsvc, oof_lr_rich, oof_sgd, oof_mlp, oof_dl, oof_db, eng_tr]),
            np.hstack([p_va_calsvc, p_va_lr_rich, p_va_sgd, p_va_mlp, p_va_dl, p_va_db, eng_va]),
        ),
        "Full_With_DenseEmbed": (
            np.hstack([oof_calsvc, oof_lr_rich, oof_sgd, oof_cnb, oof_mlp, oof_dense, oof_dl, oof_db, eng_tr]),
            np.hstack([p_va_calsvc, p_va_lr_rich, p_va_sgd, p_va_cnb, p_va_mlp, p_va_dense, p_va_dl, p_va_db, eng_va]),
        ),
        "Lightweight_Fast_API": (
            np.hstack([oof_calsvc, oof_lr_rich, oof_sgd, oof_cnb, oof_mlp, eng_tr]),
            np.hstack([p_va_calsvc, p_va_lr_rich, p_va_sgd, p_va_cnb, p_va_mlp, eng_va]),
        ),
    }

    best_meta = None
    best_meta_score = -1.0
    for s_name, (X_m_tr, X_m_va) in stack_variants.items():
        for meta_type in ["LR_balanced_C0.5", "LR_balanced_C1.0", "LR_unweighted_C0.5", "HGB_depth3", "MLP_32"]:
            t1 = time.perf_counter()
            if meta_type == "LR_balanced_C0.5":
                meta = LogisticRegression(C=0.5, class_weight="balanced", max_iter=1000, random_state=42)
            elif meta_type == "LR_balanced_C1.0":
                meta = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000, random_state=42)
            elif meta_type == "LR_unweighted_C0.5":
                meta = LogisticRegression(C=0.5, class_weight=None, max_iter=1000, random_state=42)
            elif meta_type == "HGB_depth3":
                meta = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=120, l2_regularization=1.0, random_state=42)
            else:
                meta = MLPClassifier(hidden_layer_sizes=(32,), alpha=1.0, max_iter=200, early_stopping=True, random_state=42)

            meta.fit(X_m_tr, y_tr)
            p_m_va = meta.predict_proba(X_m_va)
            row = log_opt(records, "C_stacking", f"{s_name}__{meta_type}", s_name, y_va, np.argmax(p_m_va, axis=1), time.perf_counter() - t1)

            # Threshold tuning strictly on val_v2 (High recall >= 0.72)
            best_t_row = None
            for use_ovr in [True, False]:
                for tau_h in [0.25, 0.30, 0.35, 0.40, 0.99]:
                    for m_low in [0.85, 1.0, 1.15]:
                        for m_med in [0.85, 1.0, 1.15]:
                            preds_t = apply_postprocessing(p_m_va, dt_va, tau_h, (1.0, m_low, m_med, 1.0), use_ovr=use_ovr)
                            mt = compute_metrics_4class(y_va, preds_t)
                            if mt["per_class"][3]["recall"] >= 0.72:
                                score = mt["f1_macro"]
                                if best_t_row is None or score > best_t_row[0]:
                                    best_t_row = (score, preds_t, (use_ovr, tau_h, m_low, m_med), mt)
            if best_t_row is not None:
                _, preds_t, cfg_t, _ = best_t_row
                row_t = log_opt(
                    records, "D_thresh_tuned", f"{s_name}__{meta_type}",
                    f"ovr={cfg_t[0]},tau_h={cfg_t[1]},mLow={cfg_t[2]},mMed={cfg_t[3]}",
                    y_va, preds_t, 0.0,
                )
                if row_t["val_macro_f1"] > best_meta_score:
                    best_meta_score = row_t["val_macro_f1"]
                    best_meta = {
                        "stack_name": s_name,
                        "meta_type": meta_type,
                        "meta_obj": meta,
                        "thresh_cfg": {"use_ovr": cfg_t[0], "tau_h": cfg_t[1], "m_low": cfg_t[2], "m_med": cfg_t[3]},
                        "val_metrics": row_t,
                        "p_va_meta": p_m_va,
                    }

    # Save experiment log CSV
    with open(EXP_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    print("\n=== BEST STACK ON VAL_V2 ===", flush=True)
    print(f"Stack: {best_meta['stack_name']} | Meta: {best_meta['meta_type']}", flush=True)
    print(f"Thresh: {best_meta['thresh_cfg']}", flush=True)
    print(f"Metrics: {best_meta['val_metrics']}", flush=True)

    # Save fitted production artifacts into improve/models_v2_opt/
    joblib.dump(union_main, os.path.join(OPT_DIR, "rich_union_v2.joblib"))
    joblib.dump(cal_svc, os.path.join(OPT_DIR, "cal_svc_v2.joblib"))
    joblib.dump(full_lr_rich, os.path.join(OPT_DIR, "lr_rich_v2.joblib"))
    joblib.dump(full_sgd, os.path.join(OPT_DIR, "sgd_v2.joblib"))
    joblib.dump(full_cnb, os.path.join(OPT_DIR, "cnb_v2.joblib"))
    joblib.dump(mlp, os.path.join(OPT_DIR, "mlp_v2.joblib"))
    joblib.dump(scaler_dense, os.path.join(OPT_DIR, "scaler_dense_v2.joblib"))
    joblib.dump(dense_lr, os.path.join(OPT_DIR, "dense_lr_v2.joblib"))
    joblib.dump(best_meta["meta_obj"], os.path.join(OPT_DIR, "meta_learner_v2_opt.joblib"))
    np.savez(
        os.path.join(IMP_DIR, "oof_predictions_train_v2_opt.npz"),
        oof_calsvc=oof_calsvc, oof_lr_rich=oof_lr_rich, oof_sgd=oof_sgd,
        oof_cnb=oof_cnb, oof_mlp=oof_mlp, oof_dense=oof_dense, oof_dl=oof_dl, oof_db=oof_db,
        eng_tr=eng_tr, eng_va=eng_va,
        p_va_calsvc=p_va_calsvc, p_va_lr_rich=p_va_lr_rich, p_va_sgd=p_va_sgd,
        p_va_cnb=p_va_cnb, p_va_mlp=p_va_mlp, p_va_dense=p_va_dense, p_va_dl=p_va_dl, p_va_db=p_va_db,
    )

    frozen_cfg = {
        "selected_norm_mode": best_norm_row["config"],
        "use_clean": use_c,
        "use_rich": use_r,
        "svm_cfg": {"C": best_svm_c, "class_weight": best_svm_cw},
        "lr_cfg": {"C": best_lr_c, "class_weight": best_lr_cw},
        "sgd_cfg": {"alpha": best_sgd_a},
        "cnb_cfg": {"alpha": best_nb_a},
        "dense_cfg": {"C": best_dense_c},
        "winning_stack_name": best_meta["stack_name"],
        "winning_meta_type": best_meta["meta_type"],
        "thresh_cfg": best_meta["thresh_cfg"],
        "val_metrics": best_meta["val_metrics"],
    }
    with open(os.path.join(IMP_DIR, "final_config_v2.json"), "w", encoding="utf-8") as f:
        json.dump(frozen_cfg, f, indent=2)
    print("Saved frozen config -> improve/final_config_v2.json", flush=True)


if __name__ == "__main__":
    main()
