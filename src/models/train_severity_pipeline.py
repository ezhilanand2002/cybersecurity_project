"""End-to-end 4-class training, risk-score optimisation, and evaluation pipeline."""

import json
import os
import pickle
import re
import sys
import time
from collections import Counter
from typing import Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from lime.lime_text import LimeTextExplainer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.svm import SVC
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer

torch.set_num_threads(min(4, os.cpu_count() or 4))

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT_DIR)

from src.models.deep_learning import BiLSTMClassifier, PyTorchTrainer, TextDataset, Vocabulary
from src.preprocessing.clean_text import TextCleaner
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer
from src.threat_detection.fuzzy_url import analyze_urls, fuzzy_match_best
from src.threat_detection.language_detector import TANGLISH_MARKERS, detect_language
from src.threat_detection.lexicon_rules import (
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

SEVERITY_LABELS = ["None", "Low", "Medium", "High"]
SEVERITY_WEIGHTS_S = np.array([0.0, 33.33, 66.67, 100.0], dtype=float)

DIRECT_THREAT_REGEX = [
    re.compile(r"\bkill\s+(you|yourself|urself|u|him|her|them)\b", re.I),
    re.compile(r"\bbreak\s+your\s+legs\b", re.I),
    re.compile(r"\bshoot\s+you\b", re.I),
    re.compile(r"\bmurder\s+you\b", re.I),
    re.compile(r"\bbeat\s+you\s+up\b", re.I),
    re.compile(r"\bburn\s+your\s+house\b", re.I),
    re.compile(r"\bcome\s+to\s+your\s+house\b", re.I),
    re.compile(r"\bsethu\s*po\b", re.I),
    re.compile(r"\bmudichiduven\b", re.I),
    re.compile(r"\bthookiduven\b", re.I),
    re.compile(r"\bkys\b", re.I),
]

TARGETED_INSULT_TERMS = {
    "worthless", "pathetic", "loser", "garbage", "trash", "disgrace", "idiot",
    "stupid", "muttal", "loosu", "lusu", "kena", "dubakoor", "poramboku",
    "panni", "naaye", "tharkuri", "morphed", "harass", "stalk",
}

PLAYFUL_OR_QUOTE_CUES = {
    "lol", "haha", "lmao", "rofl", "joke", "kidding", "just joking", "quoted",
    "said that", "reported", "news", "awareness", "educational", "article",
}


def compute_metrics_4class(y_true: np.ndarray, y_pred: np.ndarray) -> Dict:
    acc = float(accuracy_score(y_true, y_pred))
    p_m, r_m, f1_m, _ = precision_recall_fscore_support(y_true, y_pred, average="macro", zero_division=0)
    p_w, r_w, f1_w, _ = precision_recall_fscore_support(y_true, y_pred, average="weighted", zero_division=0)
    p_c, r_c, f1_c, sup_c = precision_recall_fscore_support(y_true, y_pred, labels=[0, 1, 2, 3], zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1, 2, 3])
    return {
        "accuracy": round(acc, 4),
        "precision_macro": round(float(p_m), 4),
        "recall_macro": round(float(r_m), 4),
        "f1_macro": round(float(f1_m), 4),
        "f1_weighted": round(float(f1_w), 4),
        "per_class": [
            {
                "class": SEVERITY_LABELS[i],
                "precision": round(float(p_c[i]), 4),
                "recall": round(float(r_c[i]), 4),
                "f1": round(float(f1_c[i]), 4),
                "support": int(sup_c[i]),
            }
            for i in range(4)
        ],
        "confusion_matrix": cm.tolist(),
    }


def compute_rule_and_url_scores(texts: List[str], analyzer: CybersecurityThreatAnalyzer) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute S_rules in [0,100], S_URL in [0,100], and direct_threat bool flags."""
    s_rules = np.zeros(len(texts), dtype=float)
    s_urls = np.zeros(len(texts), dtype=float)
    direct_threats = np.zeros(len(texts), dtype=bool)

    for idx, txt in enumerate(texts):
        _, norm_txt = normalize_text(txt)
        low_txt = norm_txt.lower()
        is_dt = any(p.search(txt) or p.search(norm_txt) for p in DIRECT_THREAT_REGEX)
        direct_threats[idx] = is_dt

        # URL score [0, 100]
        _, url_details = analyze_urls(txt)
        u_score = min(100.0, float(max((d["riskScore"] for d in url_details), default=0.0)))
        s_urls[idx] = u_score

        # Intent + Rule score [0, 100]
        res = analyzer.analyze(txt)
        r_score = float(res["riskScore"]) - (45.0 if res["urlRisk"] == "CRITICAL" else 35.0 if res["urlRisk"] == "HIGH" else 20.0 if res["urlRisk"] == "MEDIUM" else 0.0)
        if is_dt:
            r_score += 90.0
        if any(t in low_txt for t in TARGETED_INSULT_TERMS):
            r_score += 35.0
        if any(c in low_txt for c in PLAYFUL_OR_QUOTE_CUES) and not is_dt:
            r_score -= 25.0
        if any(se in low_txt for se in SAFE_EXEMPTIONS):
            r_score = min(r_score, 5.0)
        s_rules[idx] = float(np.clip(r_score, 0.0, 100.0))

    return s_rules, s_urls, direct_threats


def preprocess_corpus(df: pd.DataFrame, cleaner: TextCleaner) -> List[str]:
    out = []
    for t in df["text"].astype(str):
        s = re.sub(r"@[A-Za-z0-9_]+", " user ", t)
        s = re.sub(r"\bRT\b", " ", s)
        _, norm = normalize_text(s)
        cleaned = cleaner.clean_pipeline(norm)
        cleaned = re.sub(r"[^a-z0-9\u0B80-\u0BFF\s]", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        out.append(cleaned if cleaned else norm)
    return out


class LengthBucketBatchSampler:
    """Group similar-length texts into batches and shuffle batch order for fast CPU training."""

    def __init__(self, lengths: List[int], batch_size: int, seed: int = 42):
        self.lengths = lengths
        self.batch_size = batch_size
        self.rng = np.random.RandomState(seed)

    def __iter__(self):
        # Add slight noise to lengths so epoch groupings vary slightly while remaining compact
        noisy = [(l + float(self.rng.uniform(0, 3)), idx) for idx, l in enumerate(self.lengths)]
        noisy.sort(key=lambda x: x[0])
        ordered = [idx for _, idx in noisy]
        batches = [ordered[i:i + self.batch_size] for i in range(0, len(ordered), self.batch_size)]
        self.rng.shuffle(batches)
        for b in batches:
            yield b

    def __len__(self):
        return (len(self.lengths) + self.batch_size - 1) // self.batch_size


class HF4ClassDataset(Dataset):
    def __init__(self, texts: List[str], labels: List[int]):
        self.texts = texts
        self.labels = labels

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        return self.texts[idx], self.labels[idx]


def train_distilbert_4class(
    train_texts: List[str],
    train_labels: List[int],
    val_texts: List[str],
    val_labels: List[int],
    test_texts: List[str],
    base_dir: str,
    save_dir: str,
    max_length: int = 64,
    batch_size: int = 32,
    epochs: int = 3,
    lr: float = 2.0e-5,
    weight_decay: float = 0.01,
) -> Tuple[np.ndarray, np.ndarray, AutoTokenizer, AutoModelForSequenceClassification]:
    torch.manual_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(base_dir)
    model = AutoModelForSequenceClassification.from_pretrained(
        base_dir, num_labels=4, ignore_mismatched_sizes=True
    )

    counts = Counter(train_labels)
    total = len(train_labels)
    cw = torch.tensor([total / (4.0 * max(1, counts[k])) for k in range(4)], dtype=torch.float)
    criterion = nn.CrossEntropyLoss(weight=cw)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)

    def collate_fn(batch):
        b_texts = [b[0] for b in batch]
        b_labels = torch.tensor([b[1] for b in batch], dtype=torch.long)
        enc = tokenizer(b_texts, padding=True, truncation=True, max_length=max_length, return_tensors="pt")
        enc["labels"] = b_labels
        return enc

    train_lengths = [len(t.split()) for t in train_texts]
    bucket_sampler = LengthBucketBatchSampler(train_lengths, batch_size=batch_size, seed=42)
    train_loader = DataLoader(HF4ClassDataset(train_texts, train_labels), batch_sampler=bucket_sampler, collate_fn=collate_fn)
    val_loader = DataLoader(HF4ClassDataset(val_texts, val_labels), batch_size=batch_size, shuffle=False, collate_fn=collate_fn)
    test_loader = DataLoader(HF4ClassDataset(test_texts, [0] * len(test_texts)), batch_size=batch_size, shuffle=False, collate_fn=collate_fn)

    def eval_probs(loader):
        model.eval()
        all_p = []
        with torch.no_grad():
            for batch in loader:
                out = model(input_ids=batch["input_ids"], attention_mask=batch["attention_mask"])
                probs = torch.softmax(out.logits, dim=-1).cpu().numpy()
                all_p.append(probs)
        return np.vstack(all_p)

    best_f1 = -1.0
    os.makedirs(save_dir, exist_ok=True)
    for ep in range(1, epochs + 1):
        model.train()
        ep_loss = 0.0
        t0 = time.perf_counter()
        for step, batch in enumerate(train_loader, 1):
            optimizer.zero_grad()
            out = model(input_ids=batch["input_ids"], attention_mask=batch["attention_mask"])
            loss = criterion(out.logits, batch["labels"])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            ep_loss += loss.item()
            if step % 22 == 0 or step == len(train_loader):
                print(f"  [DistilBERT Ep {ep} step {step}/{len(train_loader)}] elapsed={time.perf_counter()-t0:.1f}s", flush=True)
        val_probs = eval_probs(val_loader)
        val_preds = np.argmax(val_probs, axis=1)
        _, _, val_f1, _ = precision_recall_fscore_support(val_labels, val_preds, average="macro", zero_division=0)
        print(f"[DistilBERT Epoch {ep}/{epochs}] loss={ep_loss/len(train_loader):.4f} val_macro_f1={val_f1:.4f} elapsed={time.perf_counter()-t0:.1f}s", flush=True)
        if val_f1 > best_f1:
            best_f1 = val_f1
            model.save_pretrained(save_dir)
            tokenizer.save_pretrained(save_dir)

    best_model = AutoModelForSequenceClassification.from_pretrained(save_dir)
    best_model.eval()

    def infer_probs(loader):
        all_p = []
        with torch.no_grad():
            for batch in loader:
                out = best_model(input_ids=batch["input_ids"], attention_mask=batch["attention_mask"])
                all_p.append(torch.softmax(out.logits, dim=-1).cpu().numpy())
        return np.vstack(all_p)

    return infer_probs(val_loader), infer_probs(test_loader), tokenizer, best_model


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

    # 1. Measure Vocabulary Coverage on val+test and Tanglish/Mixed subsets
    all_raw = X_train_raw + X_val_raw + X_test_raw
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

    # 2. Baseline TF-IDF (fit strictly on train!)
    tfidf = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), sublinear_tf=True)
    X_tr_vec = tfidf.fit_transform(X_train)
    X_va_vec = tfidf.transform(X_val)
    X_te_vec = tfidf.transform(X_test)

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

    # Train 3 baseline models
    lr = LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=42)
    svm = SVC(kernel="linear", C=1.0, class_weight="balanced", probability=True, random_state=42)
    rf = RandomForestClassifier(n_estimators=100, max_depth=20, class_weight="balanced", random_state=42)

    baselines = {"Logistic Regression": lr, "Linear SVM": svm, "Random Forest": rf}
    model_results = {}
    val_probs_map, test_probs_map = {}, {}
    for name, clf in baselines.items():
        clf.fit(X_tr_vec, y_train)
        vp = clf.predict_proba(X_va_vec)
        tp = clf.predict_proba(X_te_vec)
        val_probs_map[name] = vp
        test_probs_map[name] = tp
        preds = np.argmax(tp, axis=1)
        model_results[name] = compute_metrics_4class(y_test, preds)
        print(f"[{name}] Test Acc={model_results[name]['accuracy']:.4f}, Macro-F1={model_results[name]['f1_macro']:.4f}", flush=True)

    base_4cls_dir = os.path.join(ROOT_DIR, "models_saved/baseline")
    joblib.dump(lr, os.path.join(base_4cls_dir, "best_model_4class_lr.joblib"))
    joblib.dump(svm, os.path.join(base_4cls_dir, "best_model_4class_svm.joblib"))
    joblib.dump(rf, os.path.join(base_4cls_dir, "best_model_4class_rf.joblib"))
    joblib.dump(tfidf, os.path.join(base_4cls_dir, "vectorizer_4class.joblib"))

    # 3. Train 4-class BiLSTM
    torch.manual_seed(42)
    dl_vocab = Vocabulary(min_freq=2)
    dl_vocab.build_vocab(X_train)
    max_seq_len = 64
    tr_dl = DataLoader(TextDataset(X_train, y_train.tolist(), dl_vocab, max_len=max_seq_len), batch_size=32, shuffle=True)
    va_dl = DataLoader(TextDataset(X_val, y_val.tolist(), dl_vocab, max_len=max_seq_len), batch_size=32, shuffle=False)
    te_dl = DataLoader(TextDataset(X_test, y_test.tolist(), dl_vocab, max_len=max_seq_len), batch_size=32, shuffle=False)

    cnt_tr = Counter(y_train.tolist())
    cw_dl = torch.tensor([len(y_train) / (4.0 * max(1, cnt_tr[k])) for k in range(4)], dtype=torch.float)
    bilstm = BiLSTMClassifier(vocab_size=len(dl_vocab), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3)
    device = torch.device("cpu")
    criterion_dl = nn.CrossEntropyLoss(weight=cw_dl)
    opt_dl = torch.optim.AdamW(bilstm.parameters(), lr=1e-3, weight_decay=1e-4)

    dl_save_dir = os.path.join(ROOT_DIR, "models_saved/deep_learning")
    bilstm_ckpt = os.path.join(dl_save_dir, "best_bilstm_4class.pt")
    with open(os.path.join(dl_save_dir, "vocab_4class.pkl"), "wb") as f:
        pickle.dump(dl_vocab, f)

    best_vl = float("inf")
    patience_cnt = 0
    for ep in range(1, 16):
        bilstm.train()
        for xb, yb in tr_dl:
            opt_dl.zero_grad()
            loss = criterion_dl(bilstm(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(bilstm.parameters(), 1.0)
            opt_dl.step()
        bilstm.eval()
        v_loss = 0.0
        with torch.no_grad():
            for xb, yb in va_dl:
                v_loss += criterion_dl(bilstm(xb), yb).item()
        v_loss /= max(1, len(va_dl))
        if v_loss < best_vl:
            best_vl = v_loss
            patience_cnt = 0
            torch.save(bilstm.state_dict(), bilstm_ckpt)
        else:
            patience_cnt += 1
            if patience_cnt >= 3:
                print(f"[BiLSTM] Early stopping at epoch {ep}", flush=True)
                break

    bilstm.load_state_dict(torch.load(bilstm_ckpt, map_location="cpu"))
    bilstm.eval()

    def dl_probs(loader):
        ps = []
        with torch.no_grad():
            for xb, _ in loader:
                ps.append(torch.softmax(bilstm(xb), dim=-1).numpy())
        return np.vstack(ps)

    val_probs_map["BiLSTM"] = dl_probs(va_dl)
    test_probs_map["BiLSTM"] = dl_probs(te_dl)
    model_results["BiLSTM"] = compute_metrics_4class(y_test, np.argmax(test_probs_map["BiLSTM"], axis=1))
    print(f"[BiLSTM] Test Acc={model_results['BiLSTM']['accuracy']:.4f}, Macro-F1={model_results['BiLSTM']['f1_macro']:.4f}", flush=True)

    # 4. Train 4-class DistilBERT from pretrained distilbert-base-uncased
    tr_dir_base = "distilbert-base-uncased"
    tr_dir_4cls = os.path.join(ROOT_DIR, "models_saved/transformer_4class")
    va_tr_p, te_tr_p, hf_tok, hf_mdl = train_distilbert_4class(
        X_train, y_train.tolist(), X_val, y_val.tolist(), X_test,
        base_dir=tr_dir_base, save_dir=tr_dir_4cls, max_length=64, batch_size=32, epochs=3, lr=2.0e-5, weight_decay=0.01
    )
    val_probs_map["DistilBERT"] = va_tr_p
    test_probs_map["DistilBERT"] = te_tr_p
    model_results["DistilBERT"] = compute_metrics_4class(y_test, np.argmax(te_tr_p, axis=1))
    print(f"[DistilBERT] Test Acc={model_results['DistilBERT']['accuracy']:.4f}, Macro-F1={model_results['DistilBERT']['f1_macro']:.4f}", flush=True)

    # 5. Compute Eq. (5) severity-weighted probabilities and Eq. (4) optimisation on VALIDATION split
    best_base_name = "Linear SVM" if model_results["Linear SVM"]["f1_macro"] >= model_results["Logistic Regression"]["f1_macro"] else "Logistic Regression"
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
    best_weights = None
    best_thresholds = None

    # Dirichlet random search over simplex (5000 draws) + threshold grid on validation set
    cand_weights = rng.dirichlet([1.0, 1.0, 2.5, 1.0, 0.5], size=5000)
    # Include DistilBERT-heavy priors and uniform priors
    cand_weights = np.vstack([
        cand_weights,
        np.array([[0.15, 0.15, 0.55, 0.10, 0.05], [0.10, 0.15, 0.60, 0.10, 0.05], [0.10, 0.10, 0.65, 0.10, 0.05]])
    ])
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
                    preds[dt_va] = 3  # Direct-threat override
                    _, _, f1_m, _ = precision_recall_fscore_support(y_val, preds, average="macro", zero_division=0)
                    if f1_m > best_val_f1:
                        best_val_f1 = float(f1_m)
                        best_weights = w
                        best_thresholds = (t1, t2, t3)

    # Local fine-tuning of thresholds (step 1.0)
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

    # Evaluate Final System on held-out TEST split (with & without direct-threat override)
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

    # Warmup
    _ = tfidf.transform(["warmup test"]).toarray()
    with torch.no_grad():
        _ = bilstm(torch.tensor([dl_vocab.encode("warmup test", max_len=max_seq_len)], dtype=torch.long))
        w_enc = hf_tok("warmup test", return_tensors="pt", truncation=True, max_length=64)
        _ = hf_mdl(**w_enc)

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
        sr, su, dt = compute_rule_and_url_scores([txt], analyzer)
        _ = w1 * p_ml + w2 * p_dl + w3 * p_tr + w4 * sr[0] + w5 * su[0]
        lat_rule.append((time.perf_counter() - t0) * 1000.0)

        lat_total.append((time.perf_counter() - t_start) * 1000.0)

    # Separate LIME interpretation latency (20 representative samples, num_samples=50)
    explainer = LimeTextExplainer(class_names=SEVERITY_LABELS)

    def lime_predict_fn(str_list: List[str]) -> np.ndarray:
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
    plt.figure(figsize=(7.2, 4.2))
    b1 = plt.bar(x_pos - w_bar / 2, accs, width=w_bar, label="Accuracy", edgecolor="black", color="#4477AA")
    b2 = plt.bar(x_pos + w_bar / 2, f1s, width=w_bar, label="Macro-F1", edgecolor="black", color="#EE8844")
    plt.xticks(x_pos, short_names)
    min_y = max(0.0, min(min(accs), min(f1s)) - 0.08)
    plt.ylim(round(min_y, 2), 1.0)
    plt.ylabel("Score")
    plt.title("Accuracy and Macro-F1 on Held-Out Test Set (N=600)")
    plt.grid(axis="y", linestyle="--", alpha=0.4)
    plt.legend()
    for rect in list(b1) + list(b2):
        h = rect.get_height()
        plt.text(rect.get_x() + rect.get_width() / 2, h + 0.005, f"{h:.3f}", ha="center", va="bottom", fontsize=7.5, rotation=90)
    plt.tight_layout()
    plt.savefig(os.path.join(fig_dir, "model_comparison.png"), dpi=300)
    plt.close()

    # Save full experimental summary JSON
    summary = {
        "vocab_coverage": vocab_cov,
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
    }
    out_json = os.path.join(ROOT_DIR, "data/processed/evaluation_results_4class.json")
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)
    print("Saved complete experimental summary to:", out_json, flush=True)


if __name__ == "__main__":
    main()
