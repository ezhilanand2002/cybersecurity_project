"""Shared text normalization and domain/structural feature extraction for 4-class severity."""

import re
import emoji
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

from src.models.train_severity_pipeline import (
    DIRECT_THREAT_REGEX,
    PLAYFUL_OR_QUOTE_CUES,
    TARGETED_INSULT_TERMS,
)
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer
from src.threat_detection.language_detector import TANGLISH_MARKERS
from src.threat_detection.lexicon_rules import SAFE_EXEMPTIONS
from src.threat_detection.normalization import normalize_text
from src.threat_detection.fuzzy_url import analyze_urls


def normalize_for_rich_features(text: str) -> str:
    """Normalize text while preserving pronouns, negations, casing cues via demoji/slang, and punctuation."""
    if not isinstance(text, str) or not text.strip():
        return ""
    s = re.sub(r"@[A-Za-z0-9_]+", " usermention ", text)
    s = re.sub(r"https?://\S+|www\.\S+", " urllink ", s)
    s = re.sub(r"<.*?>|&[a-z0-9]+;", " ", s)
    s = re.sub(r"\bRT\b", " ", s)
    _, norm_s = normalize_text(s)
    norm_s = emoji.demojize(norm_s, delimiters=(" :", ": "))
    norm_s = re.sub(r"\s+", " ", norm_s.lower()).strip()
    return norm_s if norm_s else text.lower().strip()


def extract_engineered_features(texts, analyzer: CybersecurityThreatAnalyzer = None, cleaner=None):
    """Extract deterministic structural, lexical, and rule-based numeric features for each text.

    Returns:
        feats: np.ndarray of shape (N, 17)
        s_rules: np.ndarray of shape (N,) in [0, 100]
        s_urls: np.ndarray of shape (N,) in [0, 100]
        direct_threats: np.ndarray of shape (N,) bool
    """
    if analyzer is None:
        analyzer = CybersecurityThreatAnalyzer()

    n = len(texts)
    feats = np.zeros((n, 17), dtype=np.float32)
    s_rules = np.zeros(n, dtype=np.float64)
    s_urls = np.zeros(n, dtype=np.float64)
    direct_threats = np.zeros(n, dtype=bool)

    for idx, txt in enumerate(texts):
        txt = str(txt)
        _, norm_txt = normalize_text(txt)
        low_txt = norm_txt.lower()
        is_dt = any(p.search(txt) or p.search(norm_txt) for p in DIRECT_THREAT_REGEX)
        direct_threats[idx] = is_dt

        _, url_details = analyze_urls(txt)
        u_score = min(100.0, float(max((d["riskScore"] for d in url_details), default=0.0)))
        s_urls[idx] = u_score

        res = analyzer.analyze(txt)
        url_pen = (
            45.0 if res["urlRisk"] == "CRITICAL"
            else 35.0 if res["urlRisk"] == "HIGH"
            else 20.0 if res["urlRisk"] == "MEDIUM"
            else 0.0
        )
        r_score = float(res["riskScore"]) - url_pen
        if is_dt:
            r_score += 90.0
        insult_hits = sum(1 for t in TARGETED_INSULT_TERMS if t in low_txt)
        if insult_hits > 0:
            r_score += 35.0
        quote_hits = sum(1 for c in PLAYFUL_OR_QUOTE_CUES if c in low_txt)
        if quote_hits > 0 and not is_dt:
            r_score -= 25.0
        safe_hits = sum(1 for se in SAFE_EXEMPTIONS if se in low_txt)
        if safe_hits > 0:
            r_score = min(r_score, 5.0)
        r_score = float(np.clip(r_score, 0.0, 100.0))
        s_rules[idx] = r_score

        char_len = max(1, len(txt))
        words = txt.split()
        w_cnt = max(1, len(words))
        upper_cnt = sum(1 for c in txt if c.isupper())
        digit_cnt = sum(1 for c in txt if c.isdigit())
        excl_cnt = txt.count("!")
        quest_cnt = txt.count("?")
        mention_cnt = len(re.findall(r"@[A-Za-z0-9_]+", txt))
        url_cnt = len(re.findall(r"https?://\S+|www\.\S+", txt))
        repeat_hits = len(re.findall(r"(.)\1{2,}", txt.lower()))
        censored_hits = len(re.findall(r"[a-zA-Z]+[*@$0-9]+[a-zA-Z]*", txt))
        toks_set = set(re.findall(r"[a-z]+", low_txt))
        tanglish_hits = len(toks_set.intersection(TANGLISH_MARKERS))
        has_tamil = 1.0 if re.search(r"[\u0B80-\u0BFF]", txt) else 0.0

        feats[idx] = [
            r_score / 100.0,
            u_score / 100.0,
            float(is_dt),
            min(char_len, 400) / 400.0,
            min(w_cnt, 80) / 80.0,
            upper_cnt / char_len,
            digit_cnt / char_len,
            min(excl_cnt, 10) / 10.0,
            min(quest_cnt, 10) / 10.0,
            min(mention_cnt, 5) / 5.0,
            min(url_cnt, 3) / 3.0,
            min(repeat_hits, 5) / 5.0,
            min(censored_hits, 5) / 5.0,
            min(tanglish_hits, 8) / 8.0,
            min(insult_hits, 5) / 5.0,
            float(quote_hits > 0),
            has_tamil,
        ]
        # Track tamil/safe indicator cleanly inside slot 16 or extra
        if safe_hits > 0:
            feats[idx, 15] = -1.0  # Distinguishes safe awareness exemption from simple playful cue
        if has_tamil > 0:
            feats[idx, 16] = 1.0

    return feats, s_rules, s_urls, direct_threats


class ColumnTextExtractor(BaseEstimator, TransformerMixin):
    """Selects column index 0 (clean) or 1 (rich) from paired text list for sklearn FeatureUnion."""

    def __init__(self, col_idx: int = 0):
        self.col_idx = col_idx

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return [x[self.col_idx] for x in X]
