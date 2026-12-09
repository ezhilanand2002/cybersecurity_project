"""Resume from Epoch 2 DistilBERT checkpoint for Epoch 3, optimise Eq. (4)-(5), and run full test evaluation & latency profiling."""

import json
import os
import pickle
import re
import sys
import time
from collections import Counter

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from lime.lime_text import LimeTextExplainer
from sklearn.metrics import precision_recall_fscore_support
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer

torch.set_num_threads(min(4, os.cpu_count() or 4))

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT_DIR)

from src.models.deep_learning import BiLSTMClassifier, TextDataset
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
from src.threat_detection.fuzzy_url import fuzzy_match_best
from src.threat_detection.language_detector import TANGLISH_MARKERS, detect_language
from src.threat_detection.normalization import NORMALIZATION_DICT, normalize_text


def main():
    train_df = pd.read_csv(os.path.join(ROOT_DIR, "data/processed/train_4class.csv"))
    val_df = pd.read_csv(os.path.join(ROOT_DIR, "data/processed/val_4class.csv"))
    test_df = pd.read_csv(os.path.join(ROOT_DIR, "data/processed/test_4class.csv"))

    cleaner = TextCleaner(config_path=os.path.join(ROOT_DIR, "config.yaml"))
    analyzer = CybersecurityThreatAnalyzer()

    X_train_raw = train_df["text"].astype(str).tolist()
    X_val_raw = val_df["text"].astype(str).tolist()
    X_test_raw = test_df["text"].astype(str).tolist()

    X_train = preprocess_corpus(train_df, cleaner)
    X_val = preprocess_corpus(val_df, cleaner)
    X_test = preprocess_corpus(test_df, cleaner)

    y_train = train_df["severity"].astype(int).values
    y_val = val_df["severity"].astype(int).values
    y_test = test_df["severity"].astype(int).values

    # 1. Load saved 4-class baselines
    base_dir = os.path.join(ROOT_DIR, "models_saved/baseline")
    tfidf = joblib.load(os.path.join(base_dir, "vectorizer_4class.joblib"))
    lr = joblib.load(os.path.join(base_dir, "best_model_4class_lr.joblib"))
    svm = joblib.load(os.path.join(base_dir, "best_model_4class_svm.joblib"))
    rf = joblib.load(os.path.join(base_dir, "best_model_4class_rf.joblib"))

    X_va_vec = tfidf.transform(X_val)
    X_te_vec = tfidf.transform(X_test)

    # Vocab coverage
    norm_dict_tokens = set(NORMALIZATION_DICT.keys()) | set(NORMALIZATION_DICT.values()) | set(TANGLISH_MARKERS)
    tanglish_subset = pd.concat([train_df, val_df, test_df])
    tanglish_subset = tanglish_subset[tanglish_subset["language"].isin(["Tanglish", "Mixed"])]
    ta_tokens_total, ta_tokens_covered = 0, 0
    for txt in tanglish_subset["text"].astype(str):
        _, ntxt = normalize_text(txt)
        for tok in re.findall(r"[a-zA-Z]+", ntxt.lower()):
            ta_tokens_total += 1
            if tok in norm_dict_tokens or fuzzy_match_best(tok, list(norm_dict_tokens))[0] is not None:
                ta_tokens_covered += 1

    train_vocab = set(tfidf.vocabulary_.keys())
    eval_tokens_total, eval_tokens_covered = 0, 0
    for txt in X_val + X_test:
        for tok in txt.split():
            if len(tok) >= 2:
                eval_tokens_total += 1
                if tok in train_vocab:
                    eval_tokens_covered += 1

    vocab_cov = {
        "tanglish_lexicon_token_coverage_pct": round(ta_tokens_covered / max(1, ta_tokens_total) * 100.0, 2),
        "tanglish_tokens_covered": ta_tokens_covered,
        "tanglish_tokens_total": ta_tokens_total,
        "eval_unigram_tfidf_coverage_pct": round(eval_tokens_covered / max(1, eval_tokens_total) * 100.0, 2),
    }
    print("Vocab coverage:", vocab_cov, flush=True)

    baselines = {"Logistic Regression": lr, "Linear SVM": svm, "Random Forest": rf}
    model_results, val_probs_map, test_probs_map = {}, {}, {}
    for name, clf in baselines.items():
        val_probs_map[name] = clf.predict_proba(X_va_vec)
        test_probs_map[name] = clf.predict_proba(X_te_vec)
        model_results[name] = compute_metrics_4class(y_test, np.argmax(test_probs_map[name], axis=1))
        print(f"[{name}] Acc={model_results[name]['accuracy']:.4f}, Macro-F1={model_results[name]['f1_macro']:.4f}", flush=True)

    # 2. Load saved 4-class BiLSTM
    dl_dir = os.path.join(ROOT_DIR, "models_saved/deep_learning")
    with open(os.path.join(dl_dir, "vocab_4class.pkl"), "rb") as f:
        dl_vocab = pickle.load(f)
    max_seq_len = 64
    bilstm = BiLSTMClassifier(vocab_size=len(dl_vocab), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3)
    bilstm.load_state_dict(torch.load(os.path.join(dl_dir, "best_bilstm_4class.pt"), map_location="cpu"))
    bilstm.eval()

    va_dl = DataLoader(TextDataset(X_val, y_val.tolist(), dl_vocab, max_len=max_seq_len), batch_size=32, shuffle=False)
    te_dl = DataLoader(TextDataset(X_test, y_test.tolist(), dl_vocab, max_len=max_seq_len), batch_size=32, shuffle=False)

    def dl_probs(loader):
        ps = []
        with torch.no_grad():
            for xb, _ in loader:
                ps.append(torch.softmax(bilstm(xb), dim=-1).numpy())
        return np.vstack(ps)

    val_probs_map["BiLSTM"] = dl_probs(va_dl)
    test_probs_map["BiLSTM"] = dl_probs(te_dl)
    model_results["BiLSTM"] = compute_metrics_4class(y_test, np.argmax(test_probs_map["BiLSTM"], axis=1))
    print(f"[BiLSTM] Acc={model_results['BiLSTM']['accuracy']:.4f}, Macro-F1={model_results['BiLSTM']['f1_macro']:.4f}", flush=True)

    # 3. Run Epoch 3 of DistilBERT resuming from saved Epoch 2 checkpoint
    tr_dir_4cls = os.path.join(ROOT_DIR, "models_saved/transformer_4class")
    hf_tok = AutoTokenizer.from_pretrained(tr_dir_4cls)
    hf_mdl = AutoModelForSequenceClassification.from_pretrained(tr_dir_4cls)

    def collate_fn(batch):
        b_texts = [b[0] for b in batch]
        b_labels = torch.tensor([b[1] for b in batch], dtype=torch.long)
        enc = hf_tok(b_texts, padding=True, truncation=True, max_length=64, return_tensors="pt")
        enc["labels"] = b_labels
        return enc

    train_lengths = [len(t.split()) for t in X_train]
    bucket_sampler = LengthBucketBatchSampler(train_lengths, batch_size=32, seed=44)
    train_loader = DataLoader(HF4ClassDataset(X_train, y_train.tolist()), batch_sampler=bucket_sampler, collate_fn=collate_fn)
    val_loader = DataLoader(HF4ClassDataset(X_val, y_val.tolist()), batch_size=32, shuffle=False, collate_fn=collate_fn)
    test_loader = DataLoader(HF4ClassDataset(X_test, [0] * len(X_test)), batch_size=32, shuffle=False, collate_fn=collate_fn)

    def hf_probs(loader, m):
        m.eval()
        all_p = []
        with torch.no_grad():
            for batch in loader:
                out = m(input_ids=batch["input_ids"], attention_mask=batch["attention_mask"])
                all_p.append(torch.softmax(out.logits, dim=-1).cpu().numpy())
        return np.vstack(all_p)

    val_p_ep2 = hf_probs(val_loader, hf_mdl)
    _, _, best_val_f1_hf, _ = precision_recall_fscore_support(y_val, np.argmax(val_p_ep2, axis=1), average="macro", zero_division=0)
    print(f"[DistilBERT Ep2 baseline] val_macro_f1={best_val_f1_hf:.4f}", flush=True)

    counts = Counter(y_train.tolist())
    cw = torch.tensor([len(y_train) / (4.0 * max(1, counts[k])) for k in range(4)], dtype=torch.float)
    criterion = nn.CrossEntropyLoss(weight=cw)
    optimizer = torch.optim.AdamW(hf_mdl.parameters(), lr=2.0e-5, weight_decay=0.01)

    hf_mdl.train()
    ep_loss = 0.0
    t0 = time.perf_counter()
    for step, batch in enumerate(train_loader, 1):
        optimizer.zero_grad()
        out = hf_mdl(input_ids=batch["input_ids"], attention_mask=batch["attention_mask"])
        loss = criterion(out.logits, batch["labels"])
        loss.backward()
        torch.nn.utils.clip_grad_norm_(hf_mdl.parameters(), 1.0)
        optimizer.step()
        ep_loss += loss.item()
        if step % 22 == 0 or step == len(train_loader):
            print(f"  [DistilBERT Ep 3 step {step}/{len(train_loader)}] elapsed={time.perf_counter()-t0:.1f}s", flush=True)

    val_p_ep3 = hf_probs(val_loader, hf_mdl)
    _, _, val_f1_ep3, _ = precision_recall_fscore_support(y_val, np.argmax(val_p_ep3, axis=1), average="macro", zero_division=0)
    print(f"[DistilBERT Epoch 3/3] loss={ep_loss/len(train_loader):.4f} val_macro_f1={val_f1_ep3:.4f}", flush=True)
    if val_f1_ep3 > best_val_f1_hf:
        hf_mdl.save_pretrained(tr_dir_4cls)
        hf_tok.save_pretrained(tr_dir_4cls)
        va_tr_p = val_p_ep3
    else:
        hf_mdl = AutoModelForSequenceClassification.from_pretrained(tr_dir_4cls)
        va_tr_p = val_p_ep2

    te_tr_p = hf_probs(test_loader, hf_mdl)
    val_probs_map["DistilBERT"] = va_tr_p
    test_probs_map["DistilBERT"] = te_tr_p
    model_results["DistilBERT"] = compute_metrics_4class(y_test, np.argmax(te_tr_p, axis=1))
    print(f"[DistilBERT] Test Acc={model_results['DistilBERT']['accuracy']:.4f}, Macro-F1={model_results['DistilBERT']['f1_macro']:.4f}", flush=True)

    # 4. Eq. (4)-(5) Risk Score Optimisation on Validation Split
    p_ml_va = val_probs_map["Logistic Regression"] @ SEVERITY_WEIGHTS_S
    p_dl_va = val_probs_map["BiLSTM"] @ SEVERITY_WEIGHTS_S
    p_tr_va = val_probs_map["DistilBERT"] @ SEVERITY_WEIGHTS_S

    p_ml_te = test_probs_map["Logistic Regression"] @ SEVERITY_WEIGHTS_S
    p_dl_te = test_probs_map["BiLSTM"] @ SEVERITY_WEIGHTS_S
    p_tr_te = test_probs_map["DistilBERT"] @ SEVERITY_WEIGHTS_S

    s_rules_va, s_urls_va, dt_va = compute_rule_and_url_scores(X_val_raw, analyzer)
    s_rules_te, s_urls_te, dt_te = compute_rule_and_url_scores(X_test_raw, analyzer)

    rng = np.random.RandomState(42)
    best_val_f1 = -1.0
    best_weights, best_thresholds = None, None
    cand_weights = rng.dirichlet([1.0, 1.0, 2.5, 1.0, 0.5], size=5000)
    t1_grid = [15.0, 18.0, 20.0, 22.0, 25.0]
    t2_grid = [40.0, 45.0, 50.0, 55.0]
    t3_grid = [72.0, 75.0, 80.0, 85.0]

    X_va_mat = np.column_stack([p_ml_va, p_dl_va, p_tr_va, s_rules_va, s_urls_va])
    for w in cand_weights:
        scores = X_va_mat @ w
        for t1 in t1_grid:
            for t2 in t2_grid:
                if t2 <= t1:
                    continue
                for t3 in t3_grid:
                    if t3 <= t2:
                        continue
                    preds = np.where(scores < t1, 0, np.where(scores < t2, 1, np.where(scores < t3, 2, 3)))
                    preds[dt_va] = 3
                    _, _, f1_m, _ = precision_recall_fscore_support(y_val, preds, average="macro", zero_division=0)
                    if f1_m > best_val_f1:
                        best_val_f1 = float(f1_m)
                        best_weights = w
                        best_thresholds = (t1, t2, t3)

    scores_va = X_va_mat @ best_weights
    t1_0, t2_0, t3_0 = best_thresholds
    for t1 in np.arange(max(5.0, t1_0 - 5.0), t1_0 + 5.5, 1.0):
        for t2 in np.arange(max(t1 + 2.0, t2_0 - 5.0), t2_0 + 5.5, 1.0):
            for t3 in np.arange(max(t2 + 2.0, t3_0 - 5.0), min(98.0, t3_0 + 5.5), 1.0):
                preds = np.where(scores_va < t1, 0, np.where(scores_va < t2, 1, np.where(scores_va < t3, 2, 3)))
                preds[dt_va] = 3
                _, _, f1_m, _ = precision_recall_fscore_support(y_val, preds, average="macro", zero_division=0)
                if f1_m > best_val_f1:
                    best_val_f1 = float(f1_m)
                    best_thresholds = (float(t1), float(t2), float(t3))

    w1, w2, w3, w4, w5 = [round(float(x), 4) for x in best_weights]
    t1, t2, t3 = best_thresholds
    print(f"Optimised weights: w=({w1}, {w2}, {w3}, {w4}, {w5}), T=({t1}, {t2}, {t3}), Val Macro-F1={best_val_f1:.4f}", flush=True)

    # 5. Evaluate held-out TEST set
    X_te_mat = np.column_stack([p_ml_te, p_dl_te, p_tr_te, s_rules_te, s_urls_te])
    scores_te = X_te_mat @ best_weights
    preds_no_override = np.where(scores_te < t1, 0, np.where(scores_te < t2, 1, np.where(scores_te < t3, 2, 3)))
    preds_with_override = preds_no_override.copy()
    preds_with_override[dt_te] = 3

    res_no_override = compute_metrics_4class(y_test, preds_no_override)
    res_final = compute_metrics_4class(y_test, preds_with_override)
    model_results["Final System (without override)"] = res_no_override
    model_results["Final System (hybrid pipeline)"] = res_final
    print(f"[Final System (no override)] Test Acc={res_no_override['accuracy']:.4f}, Macro-F1={res_no_override['f1_macro']:.4f}", flush=True)
    print(f"[Final System (with override)] Test Acc={res_final['accuracy']:.4f}, Macro-F1={res_final['f1_macro']:.4f}", flush=True)

    # 6. Component-wise latency benchmark across 100 test messages on CPU
    bench_texts = X_test_raw[:100]
    lat_prep, lat_lr, lat_dl, lat_tr, lat_rule, lat_total = [], [], [], [], [], []
    _ = tfidf.transform(["warmup test"]).toarray()
    with torch.no_grad():
        _ = bilstm(torch.tensor([dl_vocab.encode("warmup test", max_len=max_seq_len)], dtype=torch.long))
        _ = hf_mdl(**hf_tok("warmup test", return_tensors="pt", truncation=True, max_length=64))

    for txt in bench_texts:
        t_start = time.perf_counter()
        t0 = time.perf_counter()
        _, norm = normalize_text(txt)
        _ = detect_language(norm)
        cln = cleaner.clean_pipeline(norm) or norm
        lat_prep.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        v = tfidf.transform([cln])
        p_ml = lr.predict_proba(v)[0] @ SEVERITY_WEIGHTS_S
        lat_lr.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        enc_dl = torch.tensor([dl_vocab.encode(cln, max_len=max_seq_len)], dtype=torch.long)
        with torch.no_grad():
            p_dl = torch.softmax(bilstm(enc_dl), dim=-1)[0].numpy() @ SEVERITY_WEIGHTS_S
        lat_dl.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        enc_hf = hf_tok(cln, return_tensors="pt", truncation=True, max_length=64)
        with torch.no_grad():
            p_tr = torch.softmax(hf_mdl(**enc_hf).logits, dim=-1)[0].numpy() @ SEVERITY_WEIGHTS_S
        lat_tr.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        sr, su, _ = compute_rule_and_url_scores([txt], analyzer)
        _ = w1 * p_ml + w2 * p_dl + w3 * p_tr + w4 * sr[0] + w5 * su[0]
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
        "preprocessing_lang": stats_ms(lat_prep),
        "tfidf_lr": stats_ms(lat_lr),
        "bilstm": stats_ms(lat_dl),
        "distilbert": stats_ms(lat_tr),
        "rule_and_risk": stats_ms(lat_rule),
        "total_api_excluding_lime": stats_ms(lat_total),
        "lime_separate": stats_ms(lat_lime),
    }
    print("Latency profile:", json.dumps(latency_profile, indent=2), flush=True)

    # 7. Save updated figures
    cm = np.array(res_final["confusion_matrix"])
    fig_dir = os.path.join(ROOT_DIR, "report_figures")
    os.makedirs(fig_dir, exist_ok=True)

    plt.figure(figsize=(6, 5))
    plt.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    plt.title("Severity Classification Confusion Matrix (Test Set, N=600)")
    plt.colorbar()
    tick_marks = np.arange(4)
    plt.xticks(tick_marks, SEVERITY_LABELS)
    plt.yticks(tick_marks, SEVERITY_LABELS)
    thresh = cm.max() / 2.0
    for i in range(4):
        for j in range(4):
            plt.text(j, i, str(cm[i, j]), ha="center", va="center",
                     color="white" if cm[i, j] > thresh else "black", fontweight="bold")
    plt.ylabel("Actual Severity Label")
    plt.xlabel("Predicted Severity Label")
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "confusion_matrix.png"), dpi=300)
    plt.close()

    plot_models = ["Logistic Regression", "Linear SVM", "Random Forest", "BiLSTM", "DistilBERT", "Final System (hybrid pipeline)"]
    short_names = ["LR", "SVM", "RF", "BiLSTM", "DistilBERT", "Final"]
    accs = [model_results[m]["accuracy"] for m in plot_models]
    f1s = [model_results[m]["f1_macro"] for m in plot_models]

    x_pos = np.arange(len(short_names))
    w_bar = 0.35
    plt.figure(figsize=(6.8, 4.0))
    b1 = plt.bar(x_pos - w_bar / 2, accs, width=w_bar, label="Accuracy", edgecolor="black", color="#4477AA")
    b2 = plt.bar(x_pos + w_bar / 2, f1s, width=w_bar, label="Macro-F1", edgecolor="black", color="#EE8844")
    plt.xticks(x_pos, short_names)
    min_y = max(0.0, min(min(accs), min(f1s)) - 0.10)
    plt.ylim(round(min_y, 2), min(1.0, max(max(accs), max(f1s)) + 0.08))
    plt.ylabel("Score")
    plt.title("Accuracy and Macro-F1 of models on the test set")
    plt.grid(axis="y", linestyle="--", alpha=0.4)
    plt.legend()
    for rect in list(b1) + list(b2):
        h = rect.get_height()
        plt.text(rect.get_x() + rect.get_width() / 2, h + 0.008, f"{h:.3f}", ha="center", va="bottom", fontsize=7.5, rotation=90)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "model_comparison.png"), dpi=300)
    plt.close()

    summary = {
        "vocab_coverage": vocab_cov,
        "bilstm_vocab_size": len(dl_vocab),
        "risk_score_params": {
            "severity_weights_s": SEVERITY_WEIGHTS_S.tolist(),
            "optimised_weights_w": {"w1": w1, "w2": w2, "w3": w3, "w4": w4, "w5": w5},
            "thresholds_T": {"T1": t1, "T2": t2, "T3": t3},
            "validation_macro_f1": round(best_val_f1, 4),
            "optimisation_method": "Dirichlet simplex random search (5,000 draws) plus local grid threshold refinement on the 600-message validation split maximising Macro-F1",
        },
        "model_results_test": model_results,
        "latency_profile": latency_profile,
        "dataset_sizes": {"train": len(train_df), "val": len(val_df), "test": len(test_df)},
        "direct_threat_override_count_test": int(dt_te.sum()),
    }
    out_json = os.path.join(ROOT_DIR, "data/processed/evaluation_results_4class.json")
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)
    print("Saved complete experimental summary to:", out_json, flush=True)


if __name__ == "__main__":
    main()
