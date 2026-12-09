"""Backend service powering 10-vector NLP threat intelligence, multilingual analytics,
URL inspection, batch scoring, explainability, and real DB + model-benchmark metrics."""

import datetime
import json
import os
import re
import time
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from src.db.models import (
    AuditAssessmentRecord,
    ModerationAuditLog,
    PredictionRecord,
    ThreatDetectionRecord,
    ThreatRule,
)
from src.explainability.explain import TextExplainer, render_explanation_html
from src.models.severity_inference import get_severity_predictor
from src.models.train_severity_pipeline import DIRECT_THREAT_REGEX, SEVERITY_LABELS, TARGETED_INSULT_TERMS
from src.preprocessing.clean_text import TextCleaner
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer
from src.threat_detection.fuzzy_url import SHORTENERS, SUSPICIOUS_TLDS, analyze_urls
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

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
METRICS_PATH = os.path.join(ROOT_DIR, "improve", "final_metrics_v2.json")
DATA_STATS_PATH = os.path.join(ROOT_DIR, "data_v2", "stats.json")
DATA_V2_DIR = os.path.join(ROOT_DIR, "data_v2")

PII_PATTERNS = {
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "phone": re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{4}|\b\d{10}\b)"),
    "card_or_digits": re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"),
    "otp_pin": re.compile(r"\b(otp|pin|cvv|aadhaar|pan|ssn|password)\b", re.I),
}

IMPERSONATION_TERMS = {
    "official", "support", "helpdesk", "admin", "security team", "bank manager",
    "rbi", "sbi", "hdfc", "icici", "paytm", "gpay", "amazon", "paypal", "paypa1",
    "g00gle", "customer care", "verify team", "moderator",
}


def redact_pii_preview(text: str, max_len: int = 160) -> str:
    masked = PII_PATTERNS["email"].sub("[REDACTED_EMAIL]", str(text))
    masked = PII_PATTERNS["card_or_digits"].sub("[REDACTED_CARD]", masked)
    masked = PII_PATTERNS["phone"].sub("[REDACTED_PHONE]", masked)
    masked = re.sub(r"\s+", " ", masked).strip()
    return masked[:max_len] + ("..." if len(masked) > max_len else "")


def inspect_urls_detailed(urls_list: List[str], combined_text: str) -> List[Dict[str, Any]]:
    raw_candidates = list(urls_list or [])
    extracted = re.findall(r"https?://[^\s,;]+|www\.[^\s,;]+", combined_text or "")
    seen = set()
    all_urls: List[str] = []
    for u in raw_candidates + extracted:
        u_clean = u.strip()
        if u_clean and u_clean not in seen:
            seen.add(u_clean)
            all_urls.append(u_clean)

    if not all_urls:
        return []

    details: List[Dict[str, Any]] = []
    for u in all_urls:
        _, parsed_list = analyze_urls(u if u.startswith(("http://", "https://", "www.")) else f"http://{u}")
        item = parsed_list[0] if parsed_list else {
            "url": u, "domain": "", "riskLevel": "LOW", "riskScore": 0, "reasons": []
        }
        formatted = u if u.startswith(("http://", "https://")) else f"http://{u}"
        p = urlparse(formatted)
        domain = item.get("domain") or p.netloc.lower()
        host_only = domain.split(":")[0]
        is_ip = bool(re.match(r"^\d{1,3}(?:\.\d{1,3}){3}$", host_only))
        is_shortener = host_only in SHORTENERS or any(host_only.endswith("." + s) for s in SHORTENERS)
        is_susp_tld = any(host_only.endswith(tld) for tld in SUSPICIOUS_TLDS)
        is_https = p.scheme.lower() == "https"
        long_random = len(p.path + p.query) > 60 or bool(re.search(r"[a-z0-9]{18,}", (p.path + p.query).lower()))

        reasons = list(item.get("reasons", []))
        if long_random and "Long obfuscated URL path/query string" not in reasons:
            reasons.append("Long obfuscated URL path/query string")
            item["riskScore"] = min(100, int(item.get("riskScore", 0)) + 15)

        risk_score = int(item.get("riskScore", 0))
        risk_cls = (
            "CRITICAL" if risk_score >= 70
            else "HIGH" if risk_score >= 45
            else "MEDIUM" if risk_score >= 25
            else "LOW"
        )
        details.append({
            "originalUrl": u,
            "domain": domain or "unknown",
            "scheme": p.scheme.upper() or "UNKNOWN",
            "httpsStatus": "HTTPS (Encrypted)" if is_https else "Unencrypted HTTP / Unspecified",
            "isIpBased": is_ip,
            "isShortener": is_shortener,
            "isSuspiciousTld": is_susp_tld,
            "structure": f"host={host_only or 'none'}, path_len={len(p.path)}, query_len={len(p.query)}",
            "suspiciousPattern": ", ".join(reasons) if reasons else "No explicit URL signature flagged",
            "domainReputation": "Not queried (offline privacy mode; heuristic check only)",
            "riskClassification": risk_cls,
            "riskScore": risk_score,
            "reason": "; ".join(reasons) if reasons else "Standard web link without heuristic flags.",
        })
    return details


def analyze_language_profile(text: str, language_pref: str = "Automatic Detection", enable_norm: bool = True) -> Dict[str, Any]:
    raw = str(text or "")
    _, norm_txt = normalize_text(raw) if enable_norm else (raw, raw.lower())
    detected = detect_language(norm_txt)
    has_tamil_script = bool(re.search(r"[\u0B80-\u0BFF]", raw))
    tamil_chars = len(re.findall(r"[\u0B80-\u0BFF]", raw))

    tokens = [re.sub(r"[^\w\u0B80-\u0BFF]", "", w.lower()) for w in norm_txt.split()]
    tokens = [t for t in tokens if t]
    n_tok = max(1, len(tokens))

    tanglish_words = [t for t in tokens if t in TANGLISH_MARKERS or any(t.startswith(m) and len(t) >= 4 for m in ("pann", "anup", "soll", "iruk", "aagum"))]
    tamil_script_words = [t for t in tokens if re.search(r"[\u0B80-\u0BFF]", t)]
    english_words = [t for t in tokens if t not in tanglish_words and t not in tamil_script_words]

    if has_tamil_script and (english_words or tanglish_words):
        final_lang = "Mixed (English+Tamil)"
    elif has_tamil_script:
        final_lang = "Tamil"
    elif detected == "Mixed (English+Tanglish)":
        final_lang = "Mixed (English+Tanglish)"
    elif detected == "Tanglish":
        final_lang = "Tanglish"
    else:
        final_lang = "English"

    if language_pref and language_pref != "Automatic Detection":
        selected_hint = language_pref
    else:
        selected_hint = final_lang

    raw_words = re.findall(r"\S+", raw.lower())
    repeat_tokens = [w for w in raw_words if re.search(r"(.)\1{2,}", w)]
    leet_tokens = [
        w for w in raw_words
        if re.search(r"[a-z]", w) and any(ch in LEET_MAP for ch in w)
    ]
    slang_found = []
    cleaner = TextCleaner()
    merged_dict = {**NORMALIZATION_DICT, **cleaner.slang_dict}
    for w in raw_words:
        cw = re.sub(r"[^\w]", "", w)
        if cw in merged_dict and merged_dict[cw] != cw:
            slang_found.append(f"{cw} -> {merged_dict[cw]}")

    tanglish_pct = round(100.0 * (len(tanglish_words) + len(tamil_script_words)) / n_tok, 1)
    english_pct = round(100.0 - tanglish_pct, 1)
    code_mix_pct = round(min(100.0, 2.0 * min(tanglish_pct, english_pct)), 1) if tanglish_pct > 0 and english_pct > 0 else 0.0
    lang_conf = round(0.95 if (has_tamil_script or len(tanglish_words) >= 2) else (0.88 if len(tokens) >= 4 else 0.74), 4)

    return {
        "detectedLanguage": final_lang,
        "selectedLanguageHint": selected_hint,
        "languageConfidence": lang_conf,
        "englishWordCount": len(english_words),
        "tanglishWordCount": len(tanglish_words),
        "tamilScriptWordCount": len(tamil_script_words),
        "tamilScriptCharCount": tamil_chars,
        "englishWordPct": english_pct,
        "tanglishOrTamilPct": tanglish_pct,
        "codeMixingPct": code_mix_pct,
        "tanglishIdentified": len(tanglish_words) > 0,
        "normalizedMessage": norm_txt,
        "repeatedCharTokens": repeat_tokens[:10],
        "leetspeakTokens": leet_tokens[:10],
        "detectedSlangAndAbbrev": list(dict.fromkeys(slang_found))[:12],
    }


def compute_10_nlp_vectors(
    raw_text: str,
    norm_text: str,
    lang_info: Dict[str, Any],
    url_details: List[Dict[str, Any]],
    ml_res: Dict[str, Any],
    threat_res: Dict[str, Any],
    sender_info: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    low = norm_text.lower()
    raw_low = raw_text.lower()
    scores_map = ml_res.get("all_scores", {})
    high_p = float(scores_map.get("High", 0.0))
    med_p = float(scores_map.get("Medium", 0.0))
    low_p = float(scores_map.get("Low", 0.0))
    bully_p = round(1.0 - float(scores_map.get("None", 1.0 - float(ml_res.get("confidence", 0.5)))), 4)

    def match_terms(term_list):
        return [t for t in term_list if t in low or t in raw_low]

    cred_hits = match_terms(list(ENGLISH_CREDENTIALS) + list(TANGLISH_CREDENTIALS))
    urg_hits = match_terms(list(ENGLISH_URGENCY) + ["urgent ah", "ippo", "immediately", "asap", "suspend", "block", "lock"])
    fin_hits = match_terms(list(ENGLISH_FINANCIAL) + list(TANGLISH_FINANCIAL))
    phish_hits = match_terms(list(ENGLISH_PHISHING) + list(TANGLISH_PHISHING))
    dt_hits = [p.pattern for p in DIRECT_THREAT_REGEX if p.search(raw_text) or p.search(norm_text)]
    insult_hits = match_terms(TARGETED_INSULT_TERMS)
    imp_hits = match_terms(IMPERSONATION_TERMS)
    pii_hits = []
    for k, pat in PII_PATTERNS.items():
        if pat.search(raw_text):
            pii_hits.append(k)

    url_max = max((u["riskScore"] for u in url_details), default=0)
    sender_risk_bonus = 15 if (sender_info and sender_info.get("verifiedStatus") == "Unverified" and sender_info.get("contactStatus") == "Unknown") else 0

    def level_from_score(sc: int) -> str:
        if sc >= 70:
            return "HIGH"
        if sc >= 40:
            return "MEDIUM"
        if sc >= 15:
            return "LOW"
        return "SAFE"

    raw_vectors = [
        (
            "Credential Theft",
            min(100, len(cred_hits) * 32 + (20 if "CREDENTIAL_THEFT" in threat_res.get("classification", []) else 0)),
            cred_hits,
            "Detects explicit or obfuscated requests for OTPs, PINs, passwords, or login credentials.",
        ),
        (
            "Urgency Manipulation",
            min(100, len(urg_hits) * 28 + (15 if raw_text.count("!") >= 2 else 0)),
            urg_hits,
            "Detects artificial time pressure, account-lock warnings, and coercive compliance triggers.",
        ),
        (
            "Financial Fraud",
            min(100, len(fin_hits) * 30 + (15 if "FINANCIAL_FRAUD" in threat_res.get("classification", []) else 0)),
            fin_hits,
            "Detects deceptive lottery prizes, refunds, UPI coercion, and unverified payment demands.",
        ),
        (
            "Phishing Patterns",
            min(100, len(phish_hits) * 26 + int(url_max * 0.45)),
            phish_hits,
            "Captures fake security alerts, verification lures, and credential harvesting phrasing.",
        ),
        (
            "Malicious URL Indicators",
            min(100, url_max),
            [u["suspiciousPattern"] for u in url_details if u["riskScore"] > 0],
            "Evaluates IP hosts, URL shorteners, unencrypted HTTP, Punycode, and suspicious TLDs.",
        ),
        (
            "Code-Mixed Language Density",
            int(round(min(100.0, lang_info.get("codeMixingPct", 0.0) if lang_info.get("codeMixingPct", 0) > 0 else lang_info.get("tanglishOrTamilPct", 0.0)))),
            [f"{lang_info['detectedLanguage']} ({lang_info['tanglishOrTamilPct']}% TA/Tanglish)"],
            "Measures cross-script/Tanglish token proportion requiring normalized subword inspection.",
        ),
        (
            "Direct Threat Indicators",
            min(100, (95 if dt_hits else 0) + int(high_p * 75)),
            ["Direct-threat pattern match" for _ in dt_hits] + ([f"High ML prob {high_p:.2f}"] if high_p >= 0.35 else []),
            "Flags explicit violent threats, self-harm incitement, and physical intimidation cues.",
        ),
        (
            "Harassment and Abuse",
            min(100, int(round(bully_p * 70 + len(insult_hits) * 18 + med_p * 20 + low_p * 10))),
            insult_hits + ([f"Model P(Bullying)={bully_p:.2f}"] if bully_p >= 0.4 else []),
            "Combines Phase 5 4-class harassment probability with targeted English and Tanglish insult lexicons.",
        ),
        (
            "Identity Impersonation",
            min(100, len(imp_hits) * 28 + (25 if any("look-alike" in u["reason"].lower() or "keyword" in u["reason"].lower() for u in url_details) else 0) + (sender_risk_bonus if imp_hits else 0)),
            imp_hits,
            "Identifies institutional/support spoofing, look-alike domains, and unverified unknown senders.",
        ),
        (
            "Personal Information Exposure",
            min(100, len(pii_hits) * 35),
            pii_hits,
            "Flags exposed email addresses, phone numbers, payment cards, or sensitive ID tokens in text.",
        ),
    ]

    output = []
    for name, sc, hits, expl in raw_vectors:
        sc_int = int(max(0, min(100, sc)))
        conf = round(min(0.99, 0.55 + (sc_int / 220.0) + (0.08 * min(3, len(hits)))), 4)
        output.append({
            "category": name,
            "score": sc_int,
            "riskClassification": level_from_score(sc_int),
            "indicatorCount": len(hits),
            "exampleIndicators": [str(x) for x in hits[:6]],
            "explanation": expl,
            "confidence": conf,
        })
    return output


def extract_tfidf_top_tokens(raw_text: str) -> List[Dict[str, Any]]:
    """Inspect top n-gram / class contributions for text if Phase 5 LR model is loaded."""
    try:
        pred = get_severity_predictor()
        if not pred._loaded:
            pred.load()
        union = pred.union
        lr = pred.lr_rich
        from improve.feature_engineering import extract_engineered_features, normalize_for_rich_features
        from scipy.sparse import csr_matrix, hstack
        rich = normalize_for_rich_features(raw_text)
        eng, _, _, _ = extract_engineered_features([raw_text], analyzer=pred.analyzer)
        x_txt = union.transform([("", rich)])
        # Build feature names lazily
        if not hasattr(pred, "_feature_names"):
            names = []
            for tname, trans in union.transformer_list:
                tfidf = trans.named_steps.get("tfidf")
                if tfidf is not None and hasattr(tfidf, "get_feature_names_out"):
                    names.extend([f"{tname}:{f}" for f in tfidf.get_feature_names_out()])
            pred._feature_names = names
        fnames = pred._feature_names
        # LR coef_ shape (4, n_features)
        row = x_txt.tocoo()
        coefs_bully = lr.coef_[2] + lr.coef_[3] - lr.coef_[0]
        contribs = []
        for col, val in zip(row.col, row.data):
            if col < len(fnames):
                weight = float(val * coefs_bully[col])
                contribs.append({"feature": fnames[col], "weight": round(weight, 4)})
        contribs.sort(key=lambda d: abs(d["weight"]), reverse=True)
        return contribs[:12]
    except Exception:
        return []


def run_full_intelligence_analysis(payload: Dict[str, Any], db: Session) -> Dict[str, Any]:
    t0 = time.perf_counter()
    raw_text = str(payload["text"]).strip()
    urls_in = payload.get("urls") or []
    enable_url = payload.get("enableUrlAnalysis", True)
    enable_norm = payload.get("enableTanglishNorm", True)
    enable_override = payload.get("enableDirectThreatOverride", True)
    enable_explain = payload.get("enableExplainability", True)
    sensitivity = payload.get("sensitivity", "Medium")
    conf_thresh = float(payload.get("confidenceThreshold", 50.0)) / 100.0
    mode = payload.get("analysisMode", "Full Threat Intelligence Analysis")

    combined_for_url = raw_text + (" " + " ".join(urls_in) if urls_in else "")
    url_details = inspect_urls_detailed(urls_in, combined_for_url) if enable_url else []
    highest_url_risk = "NONE"
    if url_details:
        ranks = {"NONE": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
        highest_url_risk = max((u["riskClassification"] for u in url_details), key=lambda r: ranks.get(r, 0))

    lang_info = analyze_language_profile(raw_text, payload.get("languagePref", "Automatic Detection"), enable_norm=enable_norm)

    # Active DB Threat Rules
    db_rules = []
    try:
        db_rules = [r.to_dict() for r in db.query(ThreatRule).filter(ThreatRule.is_active == True).all()]
    except Exception:
        db_rules = []

    analyzer = CybersecurityThreatAnalyzer()
    threat_res = analyzer.analyze(raw_text, db_rules=db_rules)

    # NLP / ML Prediction using Phase 5 stack
    predictor = get_severity_predictor()
    ml_res = predictor.predict(raw_text)

    # Sensitivity & Direct-Threat Override adjustment without mutating raw model scores
    probs_dict = dict(ml_res["all_scores"])
    bully_prob = round(1.0 - float(probs_dict.get("None", 0.0)), 4)
    label_idx = int(ml_res["label"])
    if not enable_override and ml_res.get("direct_threat_override"):
        # Use argmax of meta probs when override disabled
        p_arr = [probs_dict.get(k, 0.0) for k in SEVERITY_LABELS]
        label_idx = int(np.argmax(p_arr))

    # URL / Cyber threat elevation in Full Threat Intelligence Mode
    url_max_score = max((u["riskScore"] for u in url_details), default=0)
    threat_risk_score = int(threat_res.get("riskScore", 0))
    ml_risk_score = float(ml_res.get("risk_score", 0.0))
    if not enable_url:
        threat_risk_score = max(0, threat_risk_score - (45 if threat_res.get("urlRisk") == "CRITICAL" else 35 if threat_res.get("urlRisk") == "HIGH" else 0))

    if mode == "Full Threat Intelligence Analysis":
        overall_risk = round(min(100.0, max(ml_risk_score, float(threat_risk_score), float(url_max_score))), 2)
    elif mode == "Standard NLP Analysis":
        overall_risk = round(ml_risk_score, 2)
    elif mode == "Transformer-Based Analysis":
        overall_risk = round(max(ml_risk_score, float(probs_dict.get("High", 0.0)) * 100.0), 2)
    else:
        overall_risk = round(max(ml_risk_score, 0.5 * threat_risk_score), 2)

    # Sensitivity mapping onto final 4-tier severity
    high_cut, med_cut, low_cut = (58, 36, 18) if sensitivity == "High" else (72, 48, 25) if sensitivity == "Low" else (65, 42, 22)
    final_sev = SEVERITY_LABELS[label_idx].upper()
    if mode == "Full Threat Intelligence Analysis":
        if overall_risk >= high_cut:
            final_sev = "HIGH"
        elif overall_risk >= med_cut and final_sev in ("NONE", "LOW"):
            final_sev = "MEDIUM"
        elif overall_risk >= low_cut and final_sev == "NONE":
            final_sev = "LOW"

    model_used_label = {
        "Standard NLP Analysis": "Phase 5 Multi-Channel TF-IDF + Logistic Regression",
        "Hybrid ML Analysis": "Phase 5 OOF Stacked Hybrid Ensemble (6 Base Models + 17 Cues)",
        "Transformer-Based Analysis": "Fine-Tuned DistilBERT + Phase 5 Stacker",
        "Full Threat Intelligence Analysis": "Phase 5 Stacked Hybrid + Tanglish Rules + URL Inspector",
    }.get(mode, "Phase 5 Stacked Hybrid Framework")

    sender_dict = payload.get("senderInfo") or {}
    vectors = compute_10_nlp_vectors(raw_text, lang_info["normalizedMessage"], lang_info, url_details, ml_res, threat_res, sender_dict)

    # Token Explainability (4-color tiering: Green / Yellow / Orange / Red)
    token_explanations: List[Dict[str, Any]] = []
    explanation_html = ""
    if enable_explain:
        explainer = TextExplainer()
        tok_weights = explainer.explain_tokens_lime(raw_text)
        explanation_html = render_explanation_html(tok_weights, text=raw_text)
        susp_words = set(list(ENGLISH_URGENCY) + list(ENGLISH_PHISHING) + list(ENGLISH_FINANCIAL) + list(TANGLISH_PHISHING))
        high_words = set(list(ENGLISH_CREDENTIALS) + list(TANGLISH_CREDENTIALS) + list(TARGETED_INSULT_TERMS))
        for tok, w in tok_weights:
            cl = re.sub(r"[^\w]", "", tok.lower())
            if w >= 0.04 or any(h in cl for h in high_words if len(h) >= 3) or any(p.search(tok) for p in DIRECT_THREAT_REGEX):
                tier = "red"
            elif w >= 0.015 or any(s in cl for s in susp_words if len(s) >= 4):
                tier = "orange"
            elif w > 0.0 or cl in lang_info.get("leetspeakTokens", []):
                tier = "yellow"
            else:
                tier = "green"
            token_explanations.append({"token": tok, "weight": round(float(w), 4), "tier": tier})

    tfidf_top = extract_tfidf_top_tokens(raw_text)

    # Category details breakdown
    detected_cats = []
    for vec in vectors:
        is_hit = vec["score"] >= 20 or vec["indicatorCount"] > 0
        if is_hit:
            detected_cats.append({
                "category": vec["category"],
                "status": "DETECTED" if vec["score"] >= 35 else "WATCHLIST",
                "confidence": vec["confidence"],
                "matchingIndicators": vec["exampleIndicators"],
                "supportingFragments": vec["exampleIndicators"][:3],
                "riskContribution": vec["score"],
                "explanation": vec["explanation"],
            })

    # Recommended human-controlled moderator action
    conf_val = float(ml_res["confidence"])
    needs_review = final_sev in ("LOW", "MEDIUM", "HIGH") or conf_val < conf_thresh or highest_url_risk in ("HIGH", "CRITICAL")
    if final_sev == "HIGH":
        suggested_action = "Escalate Immediately for Priority Human Review"
        sev_just = "High risk score or direct threat/severe slur/phishing indicators exceed alert ceiling."
    elif final_sev == "MEDIUM":
        suggested_action = "Hold in Priority Moderator Queue for Human Verification"
        sev_just = "Targeted harassment, urgency coercion, or suspicious phishing signals identified."
    elif final_sev == "LOW":
        suggested_action = "Log to Standard Review Queue (No Auto-Block)"
        sev_just = "Mild insult or low-confidence anomaly signals without overt critical indicators."
    else:
        suggested_action = "No Enforcement Action Required (Allow)"
        sev_just = "Safe or informational wording confirmed across NLP and rule layers."

    duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    now_iso = datetime.datetime.utcnow().isoformat()

    # Persist sanitized audit record + prediction record
    preview = redact_pii_preview(raw_text)
    susp_url_cnt = sum(1 for u in url_details if u["riskClassification"] in ("MEDIUM", "HIGH", "CRITICAL"))
    vector_score_dict = {v["category"]: v["score"] for v in vectors}

    audit_rec = AuditAssessmentRecord(
        message_preview=preview,
        source=payload.get("source", "Other"),
        category=payload.get("category", "General Conversation"),
        language=lang_info["detectedLanguage"],
        severity=final_sev,
        risk_score=overall_risk,
        confidence=conf_val,
        threat_probability=bully_prob,
        is_bullying=(final_sev != "NONE"),
        urls_count=len(url_details),
        suspicious_urls_count=susp_url_cnt,
        duration_ms=duration_ms,
        model_used=model_used_label,
        detected_categories=[c["category"] for c in detected_cats if c["status"] == "DETECTED"],
        vector_scores=vector_score_dict,
        url_findings=url_details,
        created_at=datetime.datetime.utcnow(),
    )
    db.add(audit_rec)

    pred_rec = PredictionRecord(
        input_text=raw_text if payload.get("storeContent", False) else preview,
        clean_text=lang_info["normalizedMessage"][:220],
        predicted_label=SEVERITY_LABELS.index(final_sev.capitalize()) if final_sev.capitalize() in SEVERITY_LABELS else label_idx,
        confidence=conf_val,
        is_bullying=(final_sev != "NONE"),
        all_scores=probs_dict,
        created_at=datetime.datetime.utcnow(),
    )
    db.add(pred_rec)

    threat_rec = ThreatDetectionRecord(
        original_text=raw_text if payload.get("storeContent", False) else preview,
        normalized_text=lang_info["normalizedMessage"][:240],
        language=lang_info["detectedLanguage"],
        risk_score=int(round(overall_risk)),
        severity=threat_res["severity"] if threat_res["severity"] != "SAFE" else ("SAFE" if final_sev == "NONE" else final_sev),
        categories=threat_res["classification"],
        detected_indicators=threat_res["detectedIndicators"],
        url_risk=highest_url_risk,
        confidence=conf_val,
        recommendation=suggested_action,
        created_at=datetime.datetime.utcnow(),
    )
    db.add(threat_rec)
    db.commit()
    db.refresh(audit_rec)
    db.refresh(pred_rec)

    return {
        "assessmentId": audit_rec.id,
        "predictionId": pred_rec.id,
        "overall": {
            "predictedClassification": "Bullying / Cyber Threat" if final_sev != "NONE" else "Safe / Neutral",
            "threatSeverity": final_sev,
            "threatProbability": bully_prob,
            "confidenceScore": round(conf_val, 4),
            "overallRiskScore": overall_risk,
            "detectionTimestamp": now_iso,
            "processingDurationMs": duration_ms,
            "modelUsed": model_used_label,
            "allSeverityScores": probs_dict,
            "aboveConfidenceThreshold": bool(conf_val >= conf_thresh),
        },
        "threatVectors": vectors,
        "classificationDetails": detected_cats,
        "explainability": {
            "tokens": token_explanations,
            "tfidfTopFeatures": tfidf_top,
            "explanationHtml": explanation_html,
            "decisionSummary": (
                f"Classified as {final_sev} (risk {overall_risk}/100, ML confidence {conf_val*100:.1f}%) "
                f"with {len(detected_cats)} active threat vectors and {len(url_details)} inspected URLs."
            ),
            "safeExemptionApplied": any(se in lang_info["normalizedMessage"] for se in SAFE_EXEMPTIONS),
        },
        "languageAnalysis": lang_info,
        "urlSecurity": url_details,
        "moderationRecommendation": {
            "suggestedAction": suggested_action,
            "reason": threat_res.get("recommendation", sev_just),
            "severityJustification": sev_just,
            "supportingEvidence": threat_res.get("detectedIndicators", [])[:8],
            "humanReviewRequired": needs_review,
            "autoBlocked": False,
        },
        "metadataEcho": {
            "source": payload.get("source", "Other"),
            "category": payload.get("category", "General Conversation"),
            "additionalContextProvided": bool(str(payload.get("additionalContext", "")).strip()),
            "senderVerified": sender_dict.get("verifiedStatus", "Unverified"),
        },
    }


def run_batch_intelligence(payload: Dict[str, Any]) -> Dict[str, Any]:
    t0 = time.perf_counter()
    records = payload.get("records", [])
    texts = [str(r.get("text", "")).strip() for r in records]
    valid_pairs = [(i, records[i].get("id") or f"row-{i+1}", txt) for i, txt in enumerate(texts) if txt]
    failed_count = len(records) - len(valid_pairs)

    if not valid_pairs:
        return {
            "summary": {
                "totalProcessed": 0, "successful": 0, "failed": failed_count,
                "safeCount": 0, "lowCount": 0, "mediumCount": 0, "highCount": 0,
                "averageConfidence": 0.0, "processingDurationMs": 0.0,
            },
            "results": [],
        }

    predictor = get_severity_predictor()
    analyzer = CybersecurityThreatAnalyzer()
    ml_outputs = predictor.predict_batch([p[2] for p in valid_pairs])

    results = []
    sev_counts = Counter()
    confs = []
    for (orig_idx, rec_id, txt), ml_res in zip(valid_pairs, ml_outputs):
        lang = analyze_language_profile(txt)["detectedLanguage"]
        t_res = analyzer.analyze(txt)
        u_risk, u_det = analyze_urls(txt)
        sev = ml_res["severity"].upper()
        sev_counts[sev] += 1
        confs.append(float(ml_res["confidence"]))
        results.append({
            "rowId": rec_id,
            "textPreview": redact_pii_preview(txt, 140),
            "language": lang,
            "severity": sev,
            "riskScore": round(max(float(ml_res["risk_score"]), float(t_res["riskScore"])), 2),
            "confidence": round(float(ml_res["confidence"]), 4),
            "urlRisk": u_risk,
            "urlCount": len(u_det),
            "categories": t_res.get("classification", []),
            "isBullying": bool(ml_res["is_bullying"]),
        })

    dur_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "summary": {
            "totalProcessed": len(valid_pairs),
            "successful": len(valid_pairs),
            "failed": failed_count,
            "safeCount": sev_counts.get("NONE", 0),
            "lowCount": sev_counts.get("LOW", 0),
            "mediumCount": sev_counts.get("MEDIUM", 0),
            "highCount": sev_counts.get("HIGH", 0),
            "averageConfidence": round(float(np.mean(confs)) if confs else 0.0, 4),
            "processingDurationMs": dur_ms,
        },
        "results": results,
    }


def _pct_delta(curr: float, prev: float) -> Optional[float]:
    if prev == 0:
        return None
    return round(((curr - prev) / prev) * 100.0, 1)


def build_dashboard_analytics(
    db: Session,
    days: Optional[int] = 30,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Dict[str, Any]:
    now = datetime.datetime.utcnow()
    if start_date and end_date:
        try:
            dt_start = datetime.datetime.fromisoformat(start_date)
            dt_end = datetime.datetime.fromisoformat(end_date) + datetime.timedelta(days=1)
        except Exception:
            dt_start = now - datetime.timedelta(days=days or 30)
            dt_end = now
    else:
        dt_start = now - datetime.timedelta(days=days or 30)
        dt_end = now

    span = dt_end - dt_start
    prev_start = dt_start - span

    audits_all = db.query(AuditAssessmentRecord).order_by(AuditAssessmentRecord.created_at.desc()).all()
    preds_all = db.query(PredictionRecord).order_by(PredictionRecord.created_at.desc()).all()
    threats_all = db.query(ThreatDetectionRecord).order_by(ThreatDetectionRecord.created_at.desc()).all()
    mod_logs = db.query(ModerationAuditLog).order_by(ModerationAuditLog.created_at.desc()).limit(100).all()

    # Load offline verified benchmark stats & corpus distribution
    model_benchmarks = {}
    corpus_stats = {}
    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH, encoding="utf-8") as f:
            model_benchmarks = json.load(f)
    if os.path.exists(DATA_STATS_PATH):
        with open(DATA_STATS_PATH, encoding="utf-8") as f:
            corpus_stats = json.load(f)

    # Combine unified normalized event view from DB tables (prefer audits, backfill preds+threats created via V1/V2 API)
    events: List[Dict[str, Any]] = []
    for a in audits_all:
        events.append({
            "id": f"A-{a.id}",
            "ts": a.created_at,
            "preview": a.message_preview,
            "language": a.language,
            "severity": a.severity.upper(),
            "riskScore": float(a.risk_score),
            "confidence": float(a.confidence),
            "suspiciousUrls": int(a.suspicious_urls_count),
            "durationMs": float(a.duration_ms),
            "categories": a.detected_categories or [],
            "vectorScores": a.vector_scores or {},
            "source": a.source,
        })
    # Include ThreatDetectionRecords when AuditAssessmentRecord hasn't logged equivalent legacy items
    if len(events) == 0 and len(threats_all) > 0:
        for t in threats_all:
            sev_map = {"SAFE": "NONE", "LOW": "LOW", "MEDIUM": "MEDIUM", "HIGH": "HIGH", "CRITICAL": "HIGH"}
            events.append({
                "id": f"T-{t.id}",
                "ts": t.created_at,
                "preview": redact_pii_preview(t.original_text),
                "language": t.language,
                "severity": sev_map.get(t.severity.upper(), "MEDIUM"),
                "riskScore": float(t.risk_score),
                "confidence": float(t.confidence),
                "suspiciousUrls": 1 if t.url_risk in ("MEDIUM", "HIGH", "CRITICAL") else 0,
                "durationMs": None,
                "categories": t.categories or [],
                "vectorScores": {},
                "source": "Threat API V2",
            })

    in_range = [e for e in events if e["ts"] and dt_start <= e["ts"] <= dt_end]
    in_prev = [e for e in events if e["ts"] and prev_start <= e["ts"] < dt_start]

    total_analyzed = len(in_range)
    sev_counts = Counter(e["severity"] for e in in_range)
    safe_cnt = sev_counts.get("NONE", 0)
    low_cnt = sev_counts.get("LOW", 0)
    med_cnt = sev_counts.get("MEDIUM", 0)
    high_cnt = sev_counts.get("HIGH", 0)
    total_threats = low_cnt + med_cnt + high_cnt

    avg_score = round(float(np.mean([e["riskScore"] for e in in_range])), 2) if in_range else 0.0
    durations = [e["durationMs"] for e in in_range if e["durationMs"] is not None]
    avg_api_ms = round(float(np.mean(durations)), 2) if durations else model_benchmarks.get("latency_cpu_100", {}).get("total_api_excl_lime", {}).get("mean_ms", 0.0)
    susp_urls_total = sum(e["suspiciousUrls"] for e in in_range)
    code_mixed_cnt = sum(1 for e in in_range if "Tanglish" in e["language"] or "Mixed" in e["language"] or "Tamil" in e["language"])
    threat_rate = round((100.0 * total_threats / total_analyzed), 2) if total_analyzed > 0 else 0.0

    # Live moderation accuracy from human-reviewed PredictionRecords (only if reviewed records exist)
    reviewed_preds = [p for p in preds_all if p.moderator_action in ("confirmed", "overturned")]
    confirmed_cnt = sum(1 for p in reviewed_preds if p.moderator_action == "confirmed")
    overturned_cnt = sum(1 for p in reviewed_preds if p.moderator_action == "overturned")
    live_accuracy = round(100.0 * confirmed_cnt / len(reviewed_preds), 2) if reviewed_preds else None
    offline_acc = round(float(model_benchmarks.get("test_sets", {}).get("test_v1", {}).get("Phase5_OptStack_Final", {}).get("accuracy", 0.0)) * 100.0, 2)

    has_prev = len(in_prev) > 0
    prev_threats = sum(1 for e in in_prev if e["severity"] != "NONE")

    kpis = [
        {"key": "total_analyzed", "title": "Total Messages Analyzed", "value": total_analyzed, "unit": "", "desc": "Total scans within selected window", "deltaPct": _pct_delta(total_analyzed, len(in_prev)) if has_prev else None, "tooltip": "Count of live DB-recorded scans inside the active timeframe."},
        {"key": "total_threats", "title": "Total Threats Detected", "value": total_threats, "unit": "", "desc": "Low + Medium + High detections", "deltaPct": _pct_delta(total_threats, prev_threats) if has_prev else None, "tooltip": "Combined actionable threat detections above NONE severity."},
        {"key": "safe_messages", "title": "Safe Messages", "value": safe_cnt, "unit": "", "desc": "Verified NONE-severity scans", "deltaPct": _pct_delta(safe_cnt, sum(1 for e in in_prev if e["severity"] == "NONE")) if has_prev else None, "tooltip": "Messages classified as safe or informative without threat escalation."},
        {"key": "low_severity", "title": "Low-Severity Threats", "value": low_cnt, "unit": "", "desc": "Mild insults / watch triggers", "deltaPct": _pct_delta(low_cnt, sum(1 for e in in_prev if e["severity"] == "LOW")) if has_prev else None, "tooltip": "LOW tier detections queued for standard review."},
        {"key": "medium_severity", "title": "Medium-Severity Threats", "value": med_cnt, "unit": "", "desc": "Targeted abuse / manipulative cues", "deltaPct": _pct_delta(med_cnt, sum(1 for e in in_prev if e["severity"] == "MEDIUM")) if has_prev else None, "tooltip": "MEDIUM tier detections requiring priority verification."},
        {"key": "high_severity", "title": "High-Severity Threats", "value": high_cnt, "unit": "", "desc": "Explicit threats / severe phishing", "deltaPct": _pct_delta(high_cnt, sum(1 for e in in_prev if e["severity"] == "HIGH")) if has_prev else None, "tooltip": "HIGH tier alerts escalated immediately for human moderation."},
        {"key": "avg_score", "title": "Average Threat Score", "value": avg_score, "unit": "/100", "desc": "Mean weighted scan risk", "deltaPct": None, "tooltip": "Mean risk score (0-100) across scans in active timeframe."},
        {"key": "detection_accuracy", "title": "Model Test Accuracy", "value": live_accuracy if live_accuracy is not None else offline_acc, "unit": "%", "desc": "Live human-verified accuracy" if live_accuracy is not None else "Frozen test_v1 4-class benchmark (N=600)", "deltaPct": None, "tooltip": "Uses verified moderator agreement when available, otherwise frozen Phase 5 test benchmark accuracy."},
        {"key": "avg_latency", "title": "Avg API Response Time", "value": avg_api_ms, "unit": " ms", "desc": "CPU inference latency (excl. LIME)", "deltaPct": None, "tooltip": "Live measured endpoint duration when available, otherwise Phase 5 100-msg CPU profile."},
        {"key": "suspicious_urls", "title": "Suspicious URLs Flagged", "value": susp_urls_total, "unit": "", "desc": "IP/shortener/phish-domain links", "deltaPct": None, "tooltip": "Total URLs flagged MEDIUM, HIGH, or CRITICAL across inspected messages."},
        {"key": "code_mixed", "title": "Code-Mixed Messages", "value": code_mixed_cnt, "unit": "", "desc": "Tanglish / Tamil / Mixed scans", "deltaPct": None, "tooltip": "Count of scans containing Tanglish or Tamil-English code-mixing."},
        {"key": "threat_rate", "title": "Threat Detection Rate", "value": threat_rate, "unit": "%", "desc": "Actionable threat share of traffic", "deltaPct": None, "tooltip": "Percentage of analyzed messages graded LOW, MEDIUM, or HIGH."},
    ]

    # Language Breakdown
    lang_groups = defaultdict(list)
    for e in in_range:
        lang_groups[e["language"]].append(e)
    lang_stats = []
    for lang_name in ["English", "Tamil", "Tanglish", "Mixed (English+Tanglish)", "Mixed (English+Tamil)"]:
        items = lang_groups.get(lang_name, [])
        cnt = len(items)
        t_cnt = sum(1 for x in items if x["severity"] != "NONE")
        lang_stats.append({
            "language": lang_name,
            "count": cnt,
            "pct": round(100.0 * cnt / total_analyzed, 1) if total_analyzed else 0.0,
            "avgConfidence": round(float(np.mean([x["confidence"] for x in items])), 4) if items else 0.0,
            "threatRate": round(100.0 * t_cnt / cnt, 1) if cnt else 0.0,
            "NONE": sum(1 for x in items if x["severity"] == "NONE"),
            "LOW": sum(1 for x in items if x["severity"] == "LOW"),
            "MEDIUM": sum(1 for x in items if x["severity"] == "MEDIUM"),
            "HIGH": sum(1 for x in items if x["severity"] == "HIGH"),
        })

    # Severity Breakdown Cards
    severity_defs = {
        "NONE": ("No significant threat detected.", "No action required; log safe scan."),
        "LOW": ("Mild harassment, suspicious wording, or potentially harmful language.", "Queue for routine human review."),
        "MEDIUM": ("Targeted harassment, manipulative language, or suspicious requests.", "Priority human verification required."),
        "HIGH": ("Explicit threats, serious abuse, direct intimidation, or credible high-risk indicators.", "Immediate escalation for human moderation."),
    }
    sev_cards = []
    for sev_key, (s_desc, s_act) in severity_defs.items():
        items = [e for e in in_range if e["severity"] == sev_key]
        cat_ctr = Counter(c for x in items for c in x["categories"])
        sev_cards.append({
            "severity": sev_key,
            "description": s_desc,
            "count": len(items),
            "pct": round(100.0 * len(items) / total_analyzed, 1) if total_analyzed else 0.0,
            "avgConfidence": round(float(np.mean([x["confidence"] for x in items])), 4) if items else 0.0,
            "topCategory": cat_ctr.most_common(1)[0][0] if cat_ctr else "N/A",
            "examplePatterns": [x["preview"][:90] for x in items[:3]],
            "recommendedAction": s_act,
        })

    # Trends (Daily & Hourly buckets from real DB timestamps)
    daily_map = defaultdict(lambda: {"date": "", "total": 0, "NONE": 0, "LOW": 0, "MEDIUM": 0, "HIGH": 0, "urls": 0, "riskSum": 0.0})
    hourly_map = defaultdict(lambda: {"hour": "", "total": 0, "HIGH": 0, "avgRisk": 0.0, "riskSum": 0.0})
    for e in in_range:
        d_str = e["ts"].strftime("%Y-%m-%d")
        h_str = e["ts"].strftime("%m-%d %H:00")
        daily_map[d_str]["date"] = d_str
        daily_map[d_str]["total"] += 1
        daily_map[d_str][e["severity"]] += 1
        daily_map[d_str]["urls"] += e["suspiciousUrls"]
        daily_map[d_str]["riskSum"] += e["riskScore"]

        hourly_map[h_str]["hour"] = h_str
        hourly_map[h_str]["total"] += 1
        if e["severity"] == "HIGH":
            hourly_map[h_str]["HIGH"] += 1
        hourly_map[h_str]["riskSum"] += e["riskScore"]

    daily_trends = [
        {**v, "avgRisk": round(v["riskSum"] / max(1, v["total"]), 1)}
        for k, v in sorted(daily_map.items())
    ]
    hourly_trends = [
        {**v, "avgRisk": round(v["riskSum"] / max(1, v["total"]), 1)}
        for k, v in sorted(hourly_map.items())[-24:]
    ]

    # Threat Category horizontal bars + Confidence Histogram + Language x Severity Heatmap
    cat_counts = Counter(c for e in in_range for c in e["categories"] if c != "SAFE")
    cat_bars = [{"category": k, "count": v} for k, v in cat_counts.most_common(12)]

    hist_bins = [(0, 0.25, "0–25%"), (0.25, 0.5, "25–50%"), (0.5, 0.75, "50–75%"), (0.75, 1.01, "75–100%")]
    conf_histogram = [
        {"range": lbl, "count": sum(1 for e in in_range if lo <= e["confidence"] < hi)}
        for lo, hi, lbl in hist_bins
    ]

    heatmap = []
    for l_obj in lang_stats:
        heatmap.append({
            "language": l_obj["language"],
            "NONE": l_obj["NONE"],
            "LOW": l_obj["LOW"],
            "MEDIUM": l_obj["MEDIUM"],
            "HIGH": l_obj["HIGH"],
        })

    # Recent Security Alerts
    alerts = [
        {
            "id": e["id"],
            "timestamp": e["ts"].isoformat() if e["ts"] else None,
            "severity": e["severity"],
            "language": e["language"],
            "riskScore": e["riskScore"],
            "suspiciousUrls": e["suspiciousUrls"],
            "categories": e["categories"],
            "preview": e["preview"],
        }
        for e in in_range if e["severity"] in ("MEDIUM", "HIGH") or e["suspiciousUrls"] > 0
    ][:30]

    return {
        "hasHistoricalComparison": has_prev,
        "timeframeDays": days or 30,
        "totalDbEvents": len(events),
        "kpis": kpis,
        "languageStats": lang_stats,
        "severityBreakdown": sev_cards,
        "dailyTrends": daily_trends,
        "hourlyTrends": hourly_trends,
        "categoryDistribution": cat_bars,
        "confidenceHistogram": conf_histogram,
        "languageSeverityHeatmap": heatmap,
        "securityAlerts": alerts,
        "liveModerationStats": {
            "reviewedCount": len(reviewed_preds),
            "confirmedCount": confirmed_cnt,
            "overturnedCount": overturned_cnt,
            "liveAgreementPct": live_accuracy,
        },
        "moderationAuditLogs": [m.to_dict() for m in mod_logs],
        "modelBenchmarks": model_benchmarks,
        "corpusStats": corpus_stats,
    }


def list_builtin_datasets() -> List[Dict[str, Any]]:
    datasets = []
    for fname, desc in [
        ("test_v1.csv", "Frozen 4-Class Benchmark Test Split (600 messages)"),
        ("test_tanglish.csv", "Held-Out Code-Mixed Tanglish Test Split (300 messages)"),
        ("val_v2.csv", "Validation Split (1,000 messages)"),
    ]:
        fpath = os.path.join(DATA_V2_DIR, fname)
        if os.path.exists(fpath):
            df = pd.read_csv(fpath, keep_default_na=False)
            datasets.append({
                "id": fname,
                "name": desc,
                "rows": int(len(df)),
                "columns": list(df.columns),
                "sample": df.head(50).to_dict(orient="records"),
            })
    return datasets
