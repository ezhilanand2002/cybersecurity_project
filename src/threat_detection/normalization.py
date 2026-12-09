"""Text normalization module handling leet code, repeated characters, and Tanglish variations."""

import re
import unicodedata
from typing import Dict, Any, Tuple


# Leet code character mapping
LEET_MAP: Dict[str, str] = {
    '0': 'o',
    '1': 'i',
    '3': 'e',
    '4': 'a',
    '5': 's',
    '7': 't',
    '@': 'a',
    '$': 's',
    '!': 'i'
}

# Chat & Tanglish abbreviation / variation mapping
NORMALIZATION_DICT: Dict[str, str] = {
    # English chat abbreviations
    'ur': 'your',
    'u': 'you',
    'r': 'are',
    'pls': 'please',
    'plz': 'please',
    'thx': 'thanks',
    'ty': 'thank you',
    'nvm': 'never mind',
    'brb': 'be right back',
    'txt': 'text',
    'msg': 'message',
    'pwd': 'password',
    'passwd': 'password',
    'passwrd': 'password',
    'pasword': 'password',
    'passw0rd': 'password',
    'verfy': 'verify',
    'verifiy': 'verify',
    'vrfy': 'verify',
    'acc': 'account',
    'acct': 'account',
    'info': 'information',
    'detials': 'details',

    # Tanglish variations mapping to standard canonical roots
    'epdi': 'eppadi',
    'eppdi': 'eppadi',
    'epdii': 'eppadi',
    'epdinu': 'eppadi',
    'enga': 'engaye',
    'inge': 'ingaye',
    'ange': 'angaye',
    'yen': 'yen',
    'en': 'yen',
    'un': 'ungaloda',
    'unga': 'ungaloda',
    'ungalukku': 'ungaloda',
    'enakku': 'enakkum',
    'sollu': 'sollunga',
    'sollungaa': 'sollunga',
    'anupu': 'anuppu',
    'anuppu': 'anuppunga',
    'anupunga': 'anuppunga',
    'anuppunga': 'anuppunga',
    'iruka': 'irukku',
    'venum': 'vendiyathu',
    'venam': 'vendaam',
    'vendaam': 'vendaam',
    'aagum': 'aagum',
}


def normalize_text(text: str) -> Tuple[str, str]:
    """Normalize input text while preserving original text.

    Args:
        text: Raw input message string.

    Returns:
        Tuple[str, str]: (original_text, normalized_text)
    """
    if not text or not isinstance(text, str):
        return "", ""

    original_text = text.strip()

    # 1. Unicode normalization
    norm_txt = unicodedata.normalize('NFKD', original_text)

    # 2. Lowercase
    norm_txt = norm_txt.lower()

    # 3. Leet code substitution (only replace digits/symbols surrounded by letters or in leet patterns)
    # E.g. "cl1ck n0w" -> "click now"
    words = norm_txt.split()
    leet_converted_words = []
    for word in words:
        # Don't convert pure numbers (e.g. 100 or 2026)
        if word.isdigit():
            leet_converted_words.append(word)
            continue
        
        # Replace leet characters inside mixed words
        clean_word = ""
        for char in word:
            clean_word += LEET_MAP.get(char, char)
        leet_converted_words.append(clean_word)

    norm_txt = " ".join(leet_converted_words)

    # 4. Collapse repeated characters (3 or more repeats e.g. "urgenttt" -> "urgent", "clickkk" -> "click")
    norm_txt = re.sub(r'(.)\1{2,}', r'\1\1', norm_txt)

    # 5. Expand chat abbreviations and Tanglish spelling variations
    tokens = norm_txt.split()
    normalized_tokens = [NORMALIZATION_DICT.get(re.sub(r'[^\w]', '', token), token) for token in tokens]
    norm_txt = " ".join(normalized_tokens)

    # 6. Clean extra spaces
    norm_txt = re.sub(r'\s+', ' ', norm_txt).strip()

    return original_text, norm_txt
