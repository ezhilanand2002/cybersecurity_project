"""Language and code-mixing detector identifying English, Tanglish, and Mixed English+Tanglish."""

import re
from typing import Set

TANGLISH_MARKERS: Set[str] = {
    'enna', 'epdi', 'eppadi', 'enga', 'inge', 'ange', 'yen', 'un', 'unga',
    'ungalukku', 'enakku', 'enna panra', 'sollu', 'sollunga', 'paaru', 'paathiya',
    'iruka', 'irukku', 'illa', 'illai', 'venum', 'vendaam', 'venam', 'kudunga',
    'anuppu', 'anupunga', 'anupu', 'send pannu', 'click pannu', 'open pannu',
    'login pannu', 'verify pannu', 'check pannu', 'aagum', 'vandhuruku',
    'irundhu', 'panni', 'panna', 'vendiyathu', 'win pannirukeenga',
    'kudunge', 'vanga', 'ponga', 'da', 'di', 'bro', 'dei', 'poda', 'podi',
    'loosu', 'lusu', 'muttal', 'kena', 'panni', 'naaye', 'saavu', 'sethupo',
    'pona', 'ponnu', 'yenga', 'parunga', 'machan', 'machi', 'thala', 'nanba',
    'romba', 'semma', 'nalla', 'konjam', 'ippo', 'eppo', 'naalaiku', 'veetuku',
    'ivan', 'avan', 'aval', 'unna', 'unaku', 'enaku', 'nee', 'naan', 'thollai',
    'dubakoor', 'wasteu', 'badava', 'poramboku', 'somberi', 'vanakkam', 'thambi',
    'akka', 'anna', 'amma', 'appa', 'pesu', 'pesalaam', 'yosi', 'yosichu', 'padam'
}


def detect_language(text: str) -> str:
    """Detect whether a message is English, Tanglish, or Mixed (English+Tanglish).

    Args:
        text: Input message string (raw or normalized).

    Returns:
        str: 'English', 'Tanglish', or 'Mixed (English+Tanglish)'
    """
    if not text or not isinstance(text, str):
        return "English"

    words = [re.sub(r'[^\w]', '', w.lower()) for w in text.split()]
    words = [w for w in words if w]

    if not words:
        return "English"

    tanglish_count = 0
    english_count = 0

    for word in words:
        if word in TANGLISH_MARKERS:
            tanglish_count += 1
        else:
            english_count += 1

    if tanglish_count > 0 and english_count > 0:
        return "Mixed (English+Tanglish)"
    elif tanglish_count > 0:
        return "Tanglish"
    else:
        return "English"
