"""Unit tests for TextCleaner class in src/preprocessing/clean_text.py."""

import pytest
from src.preprocessing.clean_text import TextCleaner


@pytest.fixture
def cleaner():
    """Fixture initializing TextCleaner instance with default configuration."""
    return TextCleaner(config_path="config.yaml")


def test_handle_emojis(cleaner):
    """Verify emojis are converted to readable text tags rather than stripped."""
    text = "Stop harassing me! 😡 🤬"
    processed = cleaner.handle_emojis(text)
    assert "enraged" in processed.lower() or "face" in processed.lower() or "angry" in processed.lower()
    assert "🤬" not in processed


def test_negation_preservation(cleaner):
    """Verify negation words like 'not', 'no', 'never', 'n't' are preserved during stopword removal."""
    text = "I do not hate you and I am never going to bully anyone."
    processed = cleaner.remove_stopwords(text)
    words = processed.lower().split()
    assert "not" in words
    assert "never" in words


def test_slang_expansion(cleaner):
    """Verify internet slang is expanded using the slang dictionary."""
    text = "u r so annoying stfu kys"
    processed = cleaner.normalize_slang(text)
    assert "you" in processed
    assert "are" in processed
    assert "shut the fuck up" in processed or "stfu" not in processed
    assert "kill yourself" in processed or "kys" not in processed


def test_clean_pipeline_end_to_end(cleaner):
    """Verify full preprocessing pipeline on a complex text sample."""
    sample = "Hey u r stupid! 😡 Check http://test.com <p>kys</p> not good"
    cleaned = cleaner.clean_pipeline(sample)
    
    # Check lowercasing
    assert cleaned == cleaned.lower()
    # Check URL removal
    assert "http" not in cleaned
    # Check HTML removal
    assert "<p>" not in cleaned
    # Check emoji tag presence
    assert "enraged" in cleaned or "angry" in cleaned or "face" in cleaned
    # Check negation preservation
    assert "not" in cleaned
