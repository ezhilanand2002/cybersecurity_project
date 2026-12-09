"""Threat vocabulary dataset lexicons and dynamic rule evaluation engine."""

import logging
from typing import Dict, Any, List, Set, Tuple

logger = logging.getLogger(__name__)

# Pre-defined Lexicons
ENGLISH_CREDENTIALS: Set[str] = {
    'password', 'passcode', 'otp', 'verification code', 'pin', 'login details',
    'username', 'account details', 'security code', 'reset password', 'verify account'
}

ENGLISH_FINANCIAL: Set[str] = {
    'bank account', 'card details', 'credit card', 'debit card', 'upi', 'payment',
    'transaction', 'refund', 'cashback', 'prize', 'lottery', 'money transfer',
    'send money', 'payment pending'
}

ENGLISH_URGENCY: Set[str] = {
    'urgent', 'immediately', 'act now', 'last chance', 'account will be blocked',
    'account suspended', 'verify now', 'respond immediately', 'deadline',
    'emergency', 'dont ignore', 'final warning'
}

ENGLISH_PHISHING: Set[str] = {
    'click here', 'verify your account', 'confirm your identity', 'login here',
    'update your account', 'security verification', 'claim reward', 'claim prize',
    'unusual activity', 'suspicious login', 'account verification'
}

ENGLISH_MALWARE: Set[str] = {
    'malware', 'ransomware', 'spyware', 'trojan', 'virus', 'malicious attachment',
    'suspicious file', 'exploit', 'backdoor', 'credential theft', 'data theft'
}

TANGLISH_CREDENTIALS: Set[str] = {
    'otp sollu', 'otp anuppu', 'password sollu', 'password share pannunga',
    'pin sollu', 'code anuppu', 'otp send'
}

TANGLISH_FINANCIAL: Set[str] = {
    'account lock aagum', 'account block aagum', 'cashback claim panna',
    'prize win pannirukeenga', 'bank la irundhu', 'send pannu', 'send panunga'
}

TANGLISH_PHISHING: Set[str] = {
    'link open pannu', 'link click pannu', 'click panni login', 'verify pannunga',
    'check pannunga', 'open pannunga'
}

# Safe educational & warning phrases to prevent false positives
SAFE_EXEMPTIONS: Set[str] = {
    'never share your otp', 'do not share your otp', 'how do i protect',
    'how does ransomware work', 'what is phishing', 'how to secure my account',
    'never click suspicious links', 'is it safe to', 'how to prevent',
    'educational purpose', 'cybersecurity awareness'
}


# Default Rule Definitions (Used if DB rules are empty)
DEFAULT_RULES: List[Dict[str, Any]] = [
    {
        "id": 1,
        "name": "Urgent OTP / Credential Request",
        "patternCondition": "OTP + (send/share/sollu/anuppu) + urgency",
        "category": "CREDENTIAL_THEFT",
        "severity": "HIGH",
        "riskScore": 85,
        "isActive": True
    },
    {
        "id": 2,
        "name": "Account Suspension Phishing Link",
        "patternCondition": "(account block/suspended/lock) + (link/click/login)",
        "category": "PHISHING",
        "severity": "CRITICAL",
        "riskScore": 90,
        "isActive": True
    },
    {
        "id": 3,
        "name": "Financial Prize / Cashback Scam",
        "patternCondition": "(prize/lottery/cashback/win) + (claim/link/click/open)",
        "category": "SCAM",
        "severity": "HIGH",
        "riskScore": 80,
        "isActive": True
    },
    {
        "id": 4,
        "name": "Password Sharing Request",
        "patternCondition": "password + (share/send/sollu)",
        "category": "CREDENTIAL_THEFT",
        "severity": "HIGH",
        "riskScore": 80,
        "isActive": True
    }
]


def check_safe_exemptions(text: str) -> bool:
    """Check if message contains safe educational / non-attack context phrases."""
    clean_txt = text.lower()
    for safe_phrase in SAFE_EXEMPTIONS:
        if safe_phrase in clean_txt:
            return True
    return False
