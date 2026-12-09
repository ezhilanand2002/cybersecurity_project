"""Unified 4-class severity inference pipeline powered by the frozen Phase 5 stacked hybrid ensemble."""

import json
import logging
import os
import pickle
import re
import sys
from typing import Any, Dict, List, Optional

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import joblib
import numpy as np
import torch
from scipy.sparse import csr_matrix, hstack
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from improve.feature_engineering import extract_engineered_features, normalize_for_rich_features
from src.models.deep_learning import BiLSTMClassifier, TextDataset
from src.models.train_severity_pipeline import SEVERITY_LABELS, SEVERITY_WEIGHTS_S
from src.preprocessing.clean_text import TextCleaner
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer
from src.threat_detection.normalization import normalize_text

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


def _clean_legacy_text(text: str, cleaner: TextCleaner) -> str:
    s = re.sub(r"@[A-Za-z0-9_]+", " user ", str(text))
    s = re.sub(r"\bRT\b", " ", s)
    _, norm = normalize_text(s)
    cleaned = cleaner.clean_pipeline(norm)
    cleaned = re.sub(r"[^a-z0-9\u0B80-\u0BFF\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned if cleaned else norm


class Phase5SeverityPredictor:
    """Loads and executes the validated Phase 5 4-class stacked hybrid cyberbullying model."""

    def __init__(self, root_dir: str = ROOT_DIR):
        self.root_dir = root_dir
        self.imp_dir = os.path.join(root_dir, "improve")
        self.mdl_dir = os.path.join(self.imp_dir, "models_v2")
        self.opt_dir = os.path.join(self.imp_dir, "models_v2_opt")
        self._loaded = False

        self.cfg: Dict[str, Any] = {}
        self.cleaner: Optional[TextCleaner] = None
        self.analyzer: Optional[CybersecurityThreatAnalyzer] = None
        self.union = None
        self.cal_svc = None
        self.lr_rich = None
        self.sgd_mdl = None
        self.mlp_mdl = None
        self.meta_opt = None
        self.vocab_v2 = None
        self.bilstm_v2 = None
        self.tok_db = None
        self.mdl_db = None

    def load(self) -> None:
        if self._loaded:
            return
        torch.set_num_threads(2)

        with open(os.path.join(self.imp_dir, "final_config_v2.json"), encoding="utf-8") as f:
            self.cfg = json.load(f)

        cfg_yaml = os.path.join(self.root_dir, "config.yaml")
        self.cleaner = TextCleaner(config_path=cfg_yaml if os.path.exists(cfg_yaml) else None)
        self.analyzer = CybersecurityThreatAnalyzer()

        self.union = joblib.load(os.path.join(self.opt_dir, "rich_union_v2.joblib"))
        self.cal_svc = joblib.load(os.path.join(self.opt_dir, "cal_svc_v2.joblib"))
        self.lr_rich = joblib.load(os.path.join(self.opt_dir, "lr_rich_v2.joblib"))
        self.sgd_mdl = joblib.load(os.path.join(self.opt_dir, "sgd_v2.joblib"))
        self.mlp_mdl = joblib.load(os.path.join(self.opt_dir, "mlp_v2.joblib"))
        self.meta_opt = joblib.load(os.path.join(self.opt_dir, "meta_learner_v2_opt.joblib"))

        with open(os.path.join(self.mdl_dir, "vocab_v2.pkl"), "rb") as f:
            self.vocab_v2 = pickle.load(f)
        self.bilstm_v2 = BiLSTMClassifier(
            vocab_size=len(self.vocab_v2), embed_dim=100, hidden_dim=128, num_layers=2, num_classes=4, dropout=0.3
        )
        self.bilstm_v2.load_state_dict(torch.load(os.path.join(self.mdl_dir, "best_bilstm_v2.pt"), map_location="cpu"))
        self.bilstm_v2.eval()

        db_dir = os.path.join(self.mdl_dir, "distilbert_best_v2")
        self.tok_db = AutoTokenizer.from_pretrained(db_dir, local_files_only=True)
        self.mdl_db = AutoModelForSequenceClassification.from_pretrained(db_dir, local_files_only=True)
        self.mdl_db.eval()

        self._loaded = True
        logger.info("Loaded frozen Phase 5 4-class stacked severity predictor.")

    def _predict_bilstm(self, clean_texts: List[str], batch_size: int = 32) -> np.ndarray:
        ds = TextDataset(clean_texts, [0] * len(clean_texts), self.vocab_v2, max_len=64)
        dl = DataLoader(ds, batch_size=batch_size, shuffle=False)
        ps = []
        with torch.no_grad():
            for xb, _ in dl:
                ps.append(torch.softmax(self.bilstm_v2(xb), dim=-1).numpy())
        return np.vstack(ps)

    def _predict_distilbert(self, clean_texts: List[str], batch_size: int = 32) -> np.ndarray:
        ps = []
        with torch.no_grad():
            for i in range(0, len(clean_texts), batch_size):
                enc = self.tok_db(clean_texts[i : i + batch_size], padding=True, truncation=True, max_length=64, return_tensors="pt")
                logits = self.mdl_db(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]).logits
                ps.append(torch.softmax(logits, dim=-1).numpy())
        return np.vstack(ps)

    def predict_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        if not self._loaded:
            self.load()
        if not texts:
            return []

        raw_texts = [str(t) for t in texts]
        clean_texts = [_clean_legacy_text(t, self.cleaner) for t in raw_texts]
        rich_texts = [normalize_for_rich_features(t) for t in raw_texts]
        pair_texts = list(zip(clean_texts, rich_texts))

        eng, _, _, dt_flags = extract_engineered_features(raw_texts, analyzer=self.analyzer)
        xs_comb = hstack([self.union.transform(pair_texts), csr_matrix(eng)]).tocsr()

        p_calsvc = self.cal_svc.predict_proba(xs_comb)
        p_lr = self.lr_rich.predict_proba(xs_comb)
        p_sgd = self.sgd_mdl.predict_proba(xs_comb)
        p_mlp = self.mlp_mdl.predict_proba(xs_comb)
        p_dl = self._predict_bilstm(clean_texts)
        p_db = self._predict_distilbert(clean_texts)

        xm = np.hstack([p_calsvc, p_lr, p_sgd, p_mlp, p_dl, p_db, eng])
        probs = self.meta_opt.predict_proba(xm)

        t_cfg = self.cfg["thresh_cfg"]
        mults = np.array([1.0, t_cfg["m_low"], t_cfg["m_med"], 1.0], dtype=float)
        preds = np.argmax(probs * mults, axis=1)
        if t_cfg["tau_h"] < 0.99:
            preds[probs[:, 3] >= t_cfg["tau_h"]] = 3
        if t_cfg.get("use_ovr", True):
            preds[dt_flags] = 3

        results = []
        for idx, raw_t in enumerate(raw_texts):
            p_vec = probs[idx]
            label = int(preds[idx])
            severity = SEVERITY_LABELS[label]
            is_dt = bool(dt_flags[idx])
            risk_score = 100.0 if is_dt else round(float(p_vec @ SEVERITY_WEIGHTS_S), 2)
            # Confidence corresponds to predicted severity class probability (or 0.99 on rule override)
            conf = float(max(p_vec[label], 0.95) if is_dt else p_vec[label])
            scores_dict = {SEVERITY_LABELS[k]: round(float(p_vec[k]), 4) for k in range(4)}
            results.append({
                "text": raw_t,
                "clean_text": clean_texts[idx],
                "label": label,
                "severity": severity,
                "is_bullying": bool(label > 0),
                "confidence": round(conf, 4),
                "risk_score": risk_score,
                "direct_threat_override": is_dt,
                "all_scores": scores_dict,
                "probs": p_vec.tolist(),
            })
        return results

    def predict(self, text: str) -> Dict[str, Any]:
        return self.predict_batch([text])[0]


_predictor_singleton: Optional[Phase5SeverityPredictor] = None


def get_severity_predictor() -> Phase5SeverityPredictor:
    global _predictor_singleton
    if _predictor_singleton is None:
        _predictor_singleton = Phase5SeverityPredictor()
        _predictor_singleton.load()
    return _predictor_singleton
