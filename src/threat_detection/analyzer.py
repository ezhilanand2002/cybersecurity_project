"""Main Real-Time English + Tanglish Cybersecurity Threat Detection Analyzer Engine."""

import logging
import re
import time
from typing import Dict, Any, List, Optional

from src.threat_detection.normalization import normalize_text
from src.threat_detection.language_detector import detect_language
from src.threat_detection.fuzzy_url import analyze_urls, fuzzy_match_token
from src.threat_detection.lexicon_rules import (
    ENGLISH_CREDENTIALS,
    ENGLISH_FINANCIAL,
    ENGLISH_URGENCY,
    ENGLISH_PHISHING,
    ENGLISH_MALWARE,
    TANGLISH_CREDENTIALS,
    TANGLISH_FINANCIAL,
    TANGLISH_PHISHING,
    check_safe_exemptions,
    DEFAULT_RULES
)

logger = logging.getLogger(__name__)


class CybersecurityThreatAnalyzer:
    """Real-Time English & Tanglish NLP Threat Detector."""

    def analyze(self, message: str, db_rules: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Analyze message in real time and return structured cybersecurity threat assessment payload.

        Args:
            message: Raw user input text message string.
            db_rules: Optional list of dynamic database threat rules.

        Returns:
            Dict matching specification schema:
            {
                "originalText": str,
                "normalizedText": str,
                "language": str,
                "riskScore": int,
                "severity": str,
                "classification": List[str],
                "detectedIndicators": List[str],
                "urlRisk": str,
                "confidence": float,
                "recommendation": str
            }
        """
        t0 = time.perf_counter()

        if not message or not isinstance(message, str) or not message.strip():
            return {
                "originalText": message or "",
                "normalizedText": "",
                "language": "English",
                "riskScore": 0,
                "severity": "SAFE",
                "classification": ["SAFE"],
                "detectedIndicators": [],
                "urlRisk": "NONE",
                "confidence": 1.0,
                "recommendation": "Message is empty."
            }

        # 1. Text Normalization
        original_text, normalized_text = normalize_text(message)

        # 2. Language / Code-Mixing Detection
        language = detect_language(normalized_text)

        # 3. Context & Educational Exemption Check (Zero False Positives for Security Discussions)
        if check_safe_exemptions(original_text):
            duration_ms = (time.perf_counter() - t0) * 1000
            logger.info(f"Safe educational/exemption match in {duration_ms:.2f}ms")
            return {
                "originalText": original_text,
                "normalizedText": normalized_text,
                "language": language,
                "riskScore": 5,
                "severity": "SAFE",
                "classification": ["SAFE"],
                "detectedIndicators": ["Educational / Awareness Context"],
                "urlRisk": "NONE",
                "confidence": 0.95,
                "recommendation": "Message appears to be an educational or safe security discussion."
            }

        # 4. URL Threat Analysis
        url_risk, url_details = analyze_urls(original_text)

        # 5. Signal Detection & Indicator Collection
        indicators: List[str] = []
        categories: List[str] = []
        risk_score = 0

        # Add URL Risk contribution
        if url_risk == "CRITICAL":
            risk_score += 45
            categories.append("MALICIOUS_LINK")
            indicators.append("Critical suspicious URL pattern / IP host")
        elif url_risk == "HIGH":
            risk_score += 35
            categories.append("MALICIOUS_LINK")
            indicators.append("High risk URL pattern detected")
        elif url_risk == "MEDIUM":
            risk_score += 20
            indicators.append("Shortened or unencrypted URL detected")

        # Check English Credential Requests
        for term in ENGLISH_CREDENTIALS:
            if term in normalized_text or any(fuzzy_match_token(w, term) for w in normalized_text.split()):
                indicators.append(f"Credential term: '{term}'")
                categories.append("CREDENTIAL_THEFT")
                risk_score += 25
                break

        # Check Tanglish Credential Requests
        for term in TANGLISH_CREDENTIALS:
            if term in normalized_text:
                indicators.append(f"Tanglish credential request: '{term}'")
                categories.append("CREDENTIAL_THEFT")
                risk_score += 30
                break

        # Check Urgency & Social Engineering
        for term in ENGLISH_URGENCY:
            if term in normalized_text:
                indicators.append(f"Urgency term: '{term}'")
                categories.append("URGENCY_MANIPULATION")
                categories.append("SOCIAL_ENGINEERING")
                risk_score += 25
                break

        # Check Financial Requests
        for term in ENGLISH_FINANCIAL:
            if term in normalized_text:
                indicators.append(f"Financial request: '{term}'")
                categories.append("FINANCIAL_FRAUD")
                risk_score += 25
                break

        # Check Tanglish Financial Requests
        for term in TANGLISH_FINANCIAL:
            if term in normalized_text:
                indicators.append(f"Tanglish financial threat: '{term}'")
                categories.append("FINANCIAL_FRAUD")
                risk_score += 30
                break

        # Check Phishing Language
        for term in ENGLISH_PHISHING:
            if term in normalized_text:
                indicators.append(f"Phishing phrase: '{term}'")
                categories.append("PHISHING")
                risk_score += 30
                break

        # Check Tanglish Phishing
        for term in TANGLISH_PHISHING:
            if term in normalized_text:
                indicators.append(f"Tanglish phishing phrase: '{term}'")
                categories.append("PHISHING")
                risk_score += 30
                break

        # Check Malware Language
        for term in ENGLISH_MALWARE:
            if term in normalized_text:
                indicators.append(f"Malware reference: '{term}'")
                categories.append("MALWARE")
                risk_score += 35
                break

        # Evaluate Dynamic Rules (from DB or default rules)
        active_rules = db_rules if db_rules else DEFAULT_RULES
        for rule in active_rules:
            if not rule.get("isActive", True):
                continue
            
            # Check Language constraint
            target_lang = rule.get("language", "All")
            if target_lang != "All" and target_lang.lower() not in language.lower():
                continue

            rule_cat = rule.get("category", "SUSPICIOUS")
            rule_score = rule.get("riskScore", 30)
            rule_rec = rule.get("recommendation", "")
            cond_str = rule.get("patternCondition", "").lower()

            # Parse pattern conditions e.g. "UPI + (refund/anuppu)"
            # Split by '+' for AND groups
            and_blocks = [b.strip() for b in cond_str.split('+') if b.strip()]
            rule_matched = True

            for block in and_blocks:
                # Handle OR groups in parentheses e.g. "(refund/anuppu)" or "send/share"
                clean_block = block.strip('()')
                or_terms = [w.strip() for w in re.split(r'[/,]', clean_block) if w.strip()]
                
                # Check if at least one OR term exists in normalized text
                if not any(term in normalized_text for term in or_terms):
                    rule_matched = False
                    break

            if rule_matched and and_blocks:
                indicators.append(f"Rule Match: '{rule.get('name')}'")
                categories.append(rule_cat)
                risk_score += rule_score
                if rule_rec:
                    recommendation = rule_rec


        # Deduplicate categories & indicators
        categories = list(dict.fromkeys(categories))
        indicators = list(dict.fromkeys(indicators))

        # Context Adjustment: If credential terms exist WITHOUT urgency or action verbs, lower score to avoid FP
        action_verbs = ['send', 'share', 'sollu', 'anuppu', 'verify', 'click', 'open', 'enter', 'login']
        has_action = any(v in normalized_text for v in action_verbs)
        
        if "CREDENTIAL_THEFT" in categories and not has_action and url_risk == "NONE":
            risk_score = min(40, risk_score)
            if "CREDENTIAL_THEFT" in categories and risk_score < 41:
                categories.remove("CREDENTIAL_THEFT")
                categories.append("SUSPICIOUS")

        # Cap Risk Score between 0 and 100
        risk_score = min(100, max(0, risk_score))

        # Severity Mapping
        if risk_score >= 81:
            severity = "CRITICAL"
        elif risk_score >= 61:
            severity = "HIGH"
        elif risk_score >= 41:
            severity = "MEDIUM"
        elif risk_score >= 21:
            severity = "LOW"
        else:
            severity = "SAFE"
            categories = ["SAFE"]

        # Recommendation Generation
        if severity in ["CRITICAL", "HIGH"]:
            recommendation = "HIGH THREAT DETECTED: Do NOT share credentials, OTPs, or click suspicious links."
        elif severity == "MEDIUM":
            recommendation = "SUSPICIOUS MESSAGE: Exercise caution. Verify the sender identity before taking any action."
        elif severity == "LOW":
            recommendation = "LOW RISK: Standard message with minor indicators. Proceed with general awareness."
        else:
            recommendation = "SAFE: No malicious cybersecurity threats detected."

        duration_ms = (time.perf_counter() - t0) * 1000
        logger.info(f"Threat analysis executed in {duration_ms:.2f}ms - Risk Score: {risk_score} ({severity})")

        return {
            "originalText": original_text,
            "normalizedText": normalized_text,
            "language": language,
            "riskScore": risk_score,
            "severity": severity,
            "classification": categories if categories else ["SAFE"],
            "detectedIndicators": indicators,
            "urlRisk": url_risk,
            "confidence": round(min(0.99, 0.70 + (risk_score / 350.0)), 4),
            "recommendation": recommendation
        }
