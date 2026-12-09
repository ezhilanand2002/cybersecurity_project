"""Text cleaning module implementing TextCleaner class with chainable preprocessing methods."""

import json
import logging
import os
import re
from typing import List, Dict, Optional, Set
import emoji
import yaml

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

# Lazy spaCy loading with regex fallback
_nlp = None

def get_spacy_nlp():
    """Lazily load spaCy model or fallback to basic tokenizer."""
    global _nlp
    if _nlp is None:
        try:
            import spacy
            try:
                _nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])
            except OSError:
                logger.warning("spaCy 'en_core_web_sm' model not found. Installing or falling back...")
                _nlp = None
        except ImportError:
            _nlp = None
    return _nlp


class TextCleaner:
    """Chainable text cleaner designed for cyberbullying text preprocessing."""

    def __init__(self, config_path: Optional[str] = None):
        """Initialize cleaner with configuration settings and slang dictionary.

        Args:
            config_path: Path to config.yaml file.
        """
        self.config: Dict = {}
        if config_path and os.path.exists(config_path):
            with open(config_path, "r") as f:
                self.config = yaml.safe_load(f).get("preprocessing", {})

        slang_path = self.config.get("slang_dict", "src/preprocessing/slang_dict.json")
        self.slang_dict: Dict[str, str] = {}
        if os.path.exists(slang_path):
            try:
                with open(slang_path, "r") as f:
                    self.slang_dict = json.load(f)
                logger.info(f"Loaded {len(self.slang_dict)} slang terms from {slang_path}")
            except Exception as e:
                logger.warning(f"Could not load slang dictionary: {e}")

        # Stopwords definition preserving negations
        preserved_negations: Set[str] = set(
            self.config.get(
                "stopwords_to_keep",
                ["not", "no", "never", "n't", "nor", "neither", "against", "cannot"]
            )
        )
        
        # Standard English stopwords
        default_stopwords = {
            "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your", "yours",
            "yourself", "yourselves", "he", "him", "his", "himself", "she", "her", "hers",
            "herself", "it", "its", "itself", "they", "them", "their", "theirs", "themselves",
            "what", "which", "who", "whom", "this", "that", "these", "those", "am", "is", "are",
            "was", "were", "be", "been", "being", "have", "has", "had", "having", "do", "does",
            "did", "doing", "a", "an", "the", "and", "but", "if", "or", "because", "as", "until",
            "while", "of", "at", "by", "for", "with", "about", "against", "between", "into",
            "through", "during", "before", "after", "above", "below", "to", "from", "up", "down",
            "in", "out", "on", "off", "over", "under", "again", "further", "then", "once", "here",
            "there", "when", "where", "why", "how", "all", "any", "both", "each", "few", "more",
            "most", "other", "some", "such", "only", "own", "same", "so", "than", "too", "very",
            "s", "t", "can", "will", "just", "don", "should", "now"
        }

        self.stopwords: Set[str] = {
            word for word in default_stopwords
            if word not in preserved_negations and not any(word.endswith(neg) for neg in ["n't"])
        }

    def lowercase(self, text: str) -> str:
        """Convert text to lower case."""
        return text.lower()

    def remove_urls(self, text: str) -> str:
        """Remove http/https URLs and www domains."""
        pattern = r"https?://\S+|www\.\S+"
        return re.sub(pattern, "", text)

    def remove_html(self, text: str) -> str:
        """Remove HTML tags and entities."""
        pattern = r"<.*?>|&[a-z0-9]+;"
        return re.sub(pattern, "", text)

    def handle_emojis(self, text: str) -> str:
        """Convert emojis into readable text tags (e.g., :enraged_face:)."""
        demojized = emoji.demojize(text, delimiters=(" :", ": "))
        # Format emoji text tags cleanly
        return demojized

    def normalize_slang(self, text: str) -> str:
        """Expand internet slang and abbreviations using slang dictionary."""
        if not self.slang_dict:
            return text

        words = text.split()
        normalized_words = [
            self.slang_dict.get(word.lower(), word) for word in words
        ]
        return " ".join(normalized_words)

    def remove_stopwords(self, text: str) -> str:
        """Remove standard stopwords while strictly preserving negation terms."""
        words = text.split()
        filtered = []
        for word in words:
            clean_word = word.strip(".,!?:;\"'()[]{}")
            if clean_word.lower() not in self.stopwords:
                filtered.append(word)
        return " ".join(filtered)

    def tokenize(self, text: str) -> List[str]:
        """Tokenize text using spaCy if available, or fallback regex tokenizer."""
        nlp = get_spacy_nlp()
        if nlp is not None:
            doc = nlp(text)
            return [token.text for token in doc if not token.is_space]
        else:
            # Fallback simple regex word tokenization
            return re.findall(r"\b\w+\b|[^\w\s]", text)

    def clean_pipeline(self, text: str) -> str:
        """Apply complete preprocessing pipeline in sequence.

        Sequence:
            1. Lowercase
            2. Remove URLs
            3. Remove HTML
            4. Convert Emojis to text
            5. Normalize Slang
            6. Preserve Negations & Remove Stopwords
            7. Clean extra spaces

        Args:
            text: Raw input string.

        Returns:
            Processed and cleaned text string.
        """
        if not isinstance(text, str) or not text.strip():
            return ""

        text = self.lowercase(text)
        text = self.remove_urls(text)
        text = self.remove_html(text)
        text = self.handle_emojis(text)
        text = self.normalize_slang(text)
        text = self.remove_stopwords(text)
        
        # Clean up whitespace and punctuation spacing
        text = re.sub(r"\s+", " ", text).strip()
        return text
