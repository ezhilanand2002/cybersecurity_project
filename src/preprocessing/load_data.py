"""Data loading and normalization module for cyberbullying detection datasets."""

import argparse
import logging
import os
from typing import Optional
import pandas as pd
import yaml

from src.preprocessing.clean_text import TextCleaner

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


def load_dataset(path: str, dataset_type: str = "auto") -> pd.DataFrame:
    """Load and normalize raw CSV datasets into a standardized ['text', 'label'] schema.

    Args:
        path: Path to input CSV file.
        dataset_type: Format hint ('auto', 'kaggle', 'davidson', 'generic').

    Returns:
        pd.DataFrame containing 'text' (str) and 'label' (int: 0 for non-bullying/neutral, 1 for bullying/hate).

    Raises:
        FileNotFoundError: If file at path does not exist.
        ValueError: If dataset schema is unsupported or empty.
    """
    if not os.path.exists(path):
        logger.error(f"Dataset file not found at path: {path}")
        raise FileNotFoundError(f"File not found: {path}")

    # Read CSV with encoding fallback
    df: Optional[pd.DataFrame] = None
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
    for enc in encodings:
        try:
            # Skip comment lines if present
            df = pd.read_csv(path, encoding=enc, comment="#")
            logger.info(f"Successfully loaded dataset '{path}' using {enc} encoding.")
            break
        except Exception as e:
            logger.debug(f"Failed loading with {enc}: {e}")

    if df is None or df.empty:
        raise ValueError(f"Could not read non-empty DataFrame from {path}")

    columns = [col.strip().lower() for col in df.columns]
    df.columns = [col.strip() for col in df.columns]

    # Auto-detect dataset format if requested
    if dataset_type == "auto":
        if "cyberbullying_type" in columns or "tweet_text" in columns:
            dataset_type = "kaggle"
        elif "class" in columns and "tweet" in columns:
            dataset_type = "davidson"
        else:
            dataset_type = "generic"

    logger.info(f"Normalizing dataset using format type: {dataset_type}")

    if dataset_type == "kaggle":
        text_col = "tweet_text" if "tweet_text" in df.columns else df.columns[0]
        label_col = "cyberbullying_type" if "cyberbullying_type" in df.columns else df.columns[1]
        df = df.rename(columns={text_col: "text", label_col: "label"})
        # Map cyberbullying types (not_cyberbullying -> 0, others -> 1)
        df["label"] = df["label"].astype(str).apply(
            lambda x: 0 if x.strip().lower() in ["not_cyberbullying", "0", "false", "clean", "none"] else 1
        )

    elif dataset_type == "davidson":
        df = df.rename(columns={"tweet": "text", "class": "label"})
        # Davidson dataset: 0 = hate speech, 1 = offensive language, 2 = neither
        # Map 0 and 1 -> 1 (bullying/hate), 2 -> 0 (clean)
        df["label"] = df["label"].astype(int).apply(lambda x: 0 if x == 2 else 1)

    else: # generic schema
        text_cols = [c for c in df.columns if c.lower() in ["text", "tweet", "comment", "message", "content"]]
        label_cols = [c for c in df.columns if c.lower() in ["label", "target", "class", "sentiment", "is_bullying"]]
        
        text_col = text_cols[0] if text_cols else df.columns[0]
        label_col = label_cols[0] if label_cols else df.columns[1]
        
        df = df.rename(columns={text_col: "text", label_col: "label"})
        df["label"] = df["label"].astype(str).apply(
            lambda x: 0 if x.strip().lower() in ["0", "false", "clean", "none", "not_bullying", "neutral", "2"] else 1
        )

    # Clean DataFrame: handle missing values & drop duplicates
    df = df[["text", "label"]].dropna(subset=["text", "label"])
    df["text"] = df["text"].astype(str)
    df["label"] = df["label"].astype(int)
    
    initial_count = len(df)
    df = df.drop_duplicates(subset=["text"]).reset_index(drop=True)
    dedup_count = len(df)
    
    logger.info(f"Dataset normalized. Rows: {initial_count} -> {dedup_count} (after removing {initial_count - dedup_count} duplicates).")
    return df


import sys
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main() -> None:
    """CLI entry point for loading and preprocessing raw dataset files."""
    parser = argparse.ArgumentParser(description="Load and preprocess cyberbullying dataset.")
    parser.add_argument("--input", type=str, default="data/raw/sample.csv", help="Input raw CSV path")
    parser.add_argument("--output", type=str, default="data/processed/clean.csv", help="Output cleaned CSV path")
    parser.add_argument("--config", type=str, default="config.yaml", help="Path to config YAML")
    args = parser.parse_args()

    # Read config if exists
    config = {}
    if os.path.exists(args.config):
        with open(args.config, "r") as f:
            config = yaml.safe_load(f)

    logger.info(f"Running data preprocessing CLI on {args.input} -> {args.output}")
    raw_df = load_dataset(args.input)

    # Initialize TextCleaner
    cleaner = TextCleaner(config_path=args.config if os.path.exists(args.config) else None)
    
    # Process text using pipeline
    raw_df["clean_text"] = raw_df["text"].apply(cleaner.clean_pipeline)
    
    # Save output
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    raw_df.to_csv(args.output, index=False)
    logger.info(f"Cleaned dataset saved successfully to {args.output}")

    # Print 3 before/after examples for verification
    logger.info("=== PREPROCESSING VERIFICATION EXAMPLES (3 SAMPLES) ===")
    sample_df = raw_df.head(3)
    for idx, row in sample_df.iterrows():
        sample_info = (
            f"\n--- Example {idx + 1} (Label: {row['label']}) ---\n"
            f"RAW   : {row['text']}\n"
            f"CLEAN : {row['clean_text']}"
        )
        logger.info(sample_info)


if __name__ == "__main__":
    main()

