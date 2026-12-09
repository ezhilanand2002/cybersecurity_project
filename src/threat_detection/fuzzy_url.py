"""Fuzzy matching and URL threat analyzer module."""

import re
from urllib.parse import urlparse
from typing import Dict, Any, List, Tuple, Optional

# URL Shorteners list
SHORTENERS = {'bit.ly', 'tinyurl.com', 't.co', 'is.gd', 'cutt.ly', 'rb.gy', 'goo.gl', 'ow.ly', 'tiny.cc'}

# Suspicious TLDs
SUSPICIOUS_TLDS = {'.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work', '.click', '.zip', '.mov'}


def levenshtein_distance(s1: str, s2: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row

    return previous_row[-1]


def levenshtein_similarity(s1: str, s2: str) -> float:
    """Compute normalized Levenshtein similarity: 1 - D_lev(s1, s2) / max(|s1|, |s2|)."""
    if not s1 and not s2:
        return 1.0
    max_len = max(len(s1), len(s2))
    if max_len == 0:
        return 1.0
    return 1.0 - (levenshtein_distance(s1, s2) / max_len)


AMBIGUOUS_SHORT_TOKENS = {'en', 'un', 'la', 'pa', 'da', 'di', 'pin', 'or', 'id', 'us', 'in', 'bro', 'win', 'mail'}


def fuzzy_match_token(
    token: str,
    target: str,
    max_distance: int = 2,
    min_similarity: float = 0.75,
    min_length: int = 4,
) -> bool:
    """Check if token fuzzy-matches target using normalized similarity (>=0.75) and min_length (>=4)."""
    clean_tok = re.sub(r'[^\w]', '', token.lower())
    clean_target = re.sub(r'[^\w]', '', target.lower())

    if clean_tok == clean_target:
        return True

    if len(clean_tok) < min_length or len(clean_target) < min_length:
        return False

    if clean_tok in AMBIGUOUS_SHORT_TOKENS:
        return False

    dist = levenshtein_distance(clean_tok, clean_target)
    sim = levenshtein_similarity(clean_tok, clean_target)
    return (sim >= min_similarity) and (dist <= max_distance)


def fuzzy_match_best(
    token: str,
    candidates: List[str],
    min_similarity: float = 0.75,
    min_length: int = 4,
) -> Tuple[Optional[str], float]:
    """Return highest-similarity match, breaking ties by min length delta then alphabetical order."""
    clean_tok = re.sub(r'[^\w]', '', token.lower())
    if len(clean_tok) < min_length or clean_tok in AMBIGUOUS_SHORT_TOKENS:
        return None, 0.0

    best_cand = None
    best_key = None
    for cand in candidates:
        clean_c = re.sub(r'[^\w]', '', cand.lower())
        if len(clean_c) < min_length:
            continue
        if clean_tok == clean_c:
            return cand, 1.0
        sim = levenshtein_similarity(clean_tok, clean_c)
        if sim >= min_similarity:
            rank_key = (-round(sim, 6), abs(len(clean_tok) - len(clean_c)), clean_c)
            if best_key is None or rank_key < best_key:
                best_key = rank_key
                best_cand = (cand, sim)
    return best_cand if best_cand is not None else (None, 0.0)


def analyze_urls(text: str) -> Tuple[str, List[Dict[str, Any]]]:
    """Extract and analyze URLs for cybersecurity risk signals.

    Args:
        text: Input message text string.

    Returns:
        Tuple[str, List[Dict]]: (highest_url_risk, list_of_url_analysis_details)
    """
    url_pattern = r'https?://[^\s]+|www\.[^\s]+'
    urls = re.findall(url_pattern, text)

    if not urls:
        return "NONE", []

    highest_risk = "LOW"
    analysis_results = []

    for raw_url in urls:
        risk_score = 0
        reasons = []

        formatted_url = raw_url if raw_url.startswith(('http://', 'https://')) else f'http://{raw_url}'
        parsed = urlparse(formatted_url)
        domain = parsed.netloc.lower()

        # 1. Check HTTP vs HTTPS
        if parsed.scheme == 'http':
            risk_score += 20
            reasons.append("Unencrypted HTTP protocol")

        # 2. Check IP-based URLs (e.g., http://192.168.1.1/login)
        if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', domain.split(':')[0]):
            risk_score += 50
            reasons.append("IP address host instead of domain name")

        # 3. Check URL Shorteners
        if domain in SHORTENERS or any(domain.endswith('.' + s) for s in SHORTENERS):
            risk_score += 30
            reasons.append("URL shortening service masks destination")

        # 4. Check Suspicious TLDs
        if any(domain.endswith(tld) for tld in SUSPICIOUS_TLDS):
            risk_score += 35
            reasons.append("Suspicious domain TLD")

        # 5. Check Punycode (IDN Homograph attack)
        if 'xn--' in domain:
            risk_score += 45
            reasons.append("Punycode domain (potential homograph spoofing)")

        # 6. Check look-alike / credential harvesting domain keywords
        phishing_keywords = ['login', 'verify', 'account', 'secure', 'update', 'banking', 'paypa1', 'g00gle']
        if any(kw in domain for kw in phishing_keywords):
            risk_score += 40
            reasons.append("Suspicious security/login keyword in domain name")

        # Determine URL Risk level
        if risk_score >= 70:
            risk_level = "CRITICAL"
        elif risk_score >= 45:
            risk_level = "HIGH"
        elif risk_score >= 25:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        if risk_score > 0 and highest_risk != "CRITICAL":
            if risk_level == "CRITICAL":
                highest_risk = "CRITICAL"
            elif risk_level == "HIGH" and highest_risk in ["LOW", "MEDIUM"]:
                highest_risk = "HIGH"
            elif risk_level == "MEDIUM" and highest_risk == "LOW":
                highest_risk = "MEDIUM"

        analysis_results.append({
            "url": raw_url,
            "domain": domain,
            "riskLevel": risk_level,
            "riskScore": risk_score,
            "reasons": reasons
        })

    return highest_risk, analysis_results
