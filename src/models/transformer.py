"""HuggingFace Transformer fine-tuning module (DistilBERT / BERT) with class-weighted loss."""

import argparse
import logging
import os
import shutil
from typing import Dict, Any, List, Optional

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import yaml

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments,
    EvalPrediction
)
from datasets import Dataset

from src.utils.metrics import calculate_metrics, print_metrics_summary

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


class WeightedTrainer(Trainer):
    """Custom HuggingFace Trainer subclass implementing class-weighted CrossEntropyLoss."""

    def __init__(self, class_weights: Optional[torch.Tensor] = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.class_weights = class_weights

    def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
        labels = inputs.get("labels")
        outputs = model(**inputs)
        logits = outputs.get("logits")
        
        if self.class_weights is not None:
            weights = self.class_weights.to(logits.device)
            loss_fct = nn.CrossEntropyLoss(weight=weights)
        else:
            loss_fct = nn.CrossEntropyLoss()

        loss = loss_fct(logits.view(-1, self.model.config.num_labels), labels.view(-1))
        return (loss, outputs) if return_outputs else loss


def compute_transformer_metrics(eval_pred: EvalPrediction) -> Dict[str, float]:
    """Compute evaluation metrics for HuggingFace Trainer."""
    logits, labels = eval_pred.predictions, eval_pred.label_ids
    preds = np.argmax(logits, axis=-1)
    res = calculate_metrics(labels, preds)
    return {
        "accuracy": res["accuracy"],
        "precision": res["precision_macro"],
        "recall": res["recall_macro"],
        "f1": res["f1_macro"]
    }


class TransformerPipeline:
    """Manager pipeline for Transformer model training and inference."""

    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                self.config = yaml.safe_load(f)

        t_cfg = self.config.get("models", {}).get("transformer", {})
        self.model_name: str = t_cfg.get("model_name", "distilbert-base-uncased")
        self.max_length: int = t_cfg.get("max_length", 128)
        self.batch_size: int = t_cfg.get("batch_size", 16)
        self.learning_rate: float = float(t_cfg.get("learning_rate", 2e-5))
        self.epochs: int = t_cfg.get("epochs", 4)
        
        self.save_dir: str = self.config.get("paths", {}).get("models_transformer", "models_saved/transformer")

    def train(self, data_path: str = "data/processed/clean.csv", epochs: Optional[int] = None, debug: bool = False) -> Dict[str, Any]:
        """Fine-tune transformer model on dataset."""
        num_epochs = epochs if epochs is not None else self.epochs
        if not os.path.exists(data_path):
            data_path = "data/raw/sample.csv"

        df = pd.read_csv(data_path)
        if debug:
            logger.info("Debug flag set: running fine-tuning on a small data sample.")
            df = df.sample(n=min(len(df), 30), random_state=42).reset_index(drop=True)

        text_col = "clean_text" if "clean_text" in df.columns else "text"
        df = df[[text_col, "label"]].rename(columns={text_col: "text", "label": "labels"})
        df["text"] = df["text"].astype(str)
        df["labels"] = df["labels"].astype(int)

        # Calculate class weights
        label_counts = df["labels"].value_counts().to_dict()
        total_samples = len(df)
        w0 = total_samples / (2.0 * max(1, label_counts.get(0, 1)))
        w1 = total_samples / (2.0 * max(1, label_counts.get(1, 1)))
        class_weights = torch.tensor([w0, w1], dtype=torch.float)

        # Train / Val Split
        split_idx = int(len(df) * 0.8)
        train_df = df.iloc[:split_idx]
        val_df = df.iloc[split_idx:] if len(df) > split_idx else train_df

        tokenizer = AutoTokenizer.from_pretrained(self.model_name)

        def tokenize_func(examples):
            return tokenizer(examples["text"], padding="max_length", truncation=True, max_length=self.max_length)

        train_ds = Dataset.from_pandas(train_df).map(tokenize_func, batched=True)
        val_ds = Dataset.from_pandas(val_df).map(tokenize_func, batched=True)

        model = AutoModelForSequenceClassification.from_pretrained(self.model_name, num_labels=2)

        output_temp_dir = os.path.join(self.save_dir, "checkpoints")
        training_args = TrainingArguments(
            output_dir=output_temp_dir,
            num_train_epochs=num_epochs,
            per_device_train_batch_size=self.batch_size,
            per_device_eval_batch_size=self.batch_size,
            learning_rate=self.learning_rate,
            eval_strategy="epoch",
            save_strategy="epoch",
            load_best_model_at_end=True,
            metric_for_best_model="f1",
            greater_is_better=True,
            logging_steps=10,
            report_to="none"
        )

        trainer = WeightedTrainer(
            class_weights=class_weights,
            model=model,
            args=training_args,
            train_dataset=train_ds,
            eval_dataset=val_ds,
            compute_metrics=compute_transformer_metrics
        )

        logger.info(f"Starting HuggingFace transformer fine-tuning for {num_epochs} epochs...")
        trainer.train()

        # Save model and tokenizer in HF format
        os.makedirs(self.save_dir, exist_ok=True)
        model.save_pretrained(self.save_dir)
        tokenizer.save_pretrained(self.save_dir)
        logger.info(f"Saved fine-tuned HuggingFace Transformer to {self.save_dir}")

        # Final Evaluation
        eval_res = trainer.evaluate()
        logger.info(f"Final Transformer Eval Results: {eval_res}")

        # Clean up temporary checkpoint dir if exists
        if os.path.exists(output_temp_dir):
            try:
                shutil.rmtree(output_temp_dir)
            except Exception:
                pass

        return eval_res


_model_cache = {}
_tokenizer_cache = {}

def predict(text: str, model_dir: str = "models_saved/transformer") -> Dict[str, Any]:
    """Inference function returning dictionary with predicted label, confidence, and all scores.

    Args:
        text: Input text string.
        model_dir: Path to directory containing saved HuggingFace model & tokenizer.

    Returns:
        Dict: {
            "label": int,
            "is_bullying": bool,
            "confidence": float,
            "all_scores": {"0": float, "1": float}
        }
    """
    if not os.path.exists(model_dir):
        # Fallback if model not trained yet
        logger.warning(f"Transformer model directory '{model_dir}' not found. Returning dummy placeholder.")
        return {
            "text": text,
            "label": 0,
            "is_bullying": False,
            "confidence": 0.5,
            "all_scores": {"0": 0.5, "1": 0.5}
        }

    global _model_cache, _tokenizer_cache
    if model_dir not in _model_cache:
        logger.info(f"Loading transformer model into memory cache from '{model_dir}'...")
        _tokenizer_cache[model_dir] = AutoTokenizer.from_pretrained(model_dir)
        _model_cache[model_dir] = AutoModelForSequenceClassification.from_pretrained(model_dir)
        _model_cache[model_dir].eval()

    tokenizer = _tokenizer_cache[model_dir]
    model = _model_cache[model_dir]

    inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=128)
    with torch.no_grad():
        outputs = model(**inputs)
        probs = torch.softmax(outputs.logits, dim=-1)[0].cpu().numpy()

    pred_label = int(np.argmax(probs))
    confidence = float(probs[pred_label])

    return {
        "text": text,
        "label": pred_label,
        "is_bullying": bool(pred_label == 1),
        "confidence": round(confidence, 4),
        "all_scores": {
            "0": round(float(probs[0]), 4),
            "1": round(float(probs[1]), 4)
        }
    }



def main() -> None:
    """CLI entry point for Transformer fine-tuning and inference check."""
    parser = argparse.ArgumentParser(description="Fine-tune and test Transformer cyberbullying classifier.")
    parser.add_argument("--train", action="store_true", help="Execute fine-tuning")
    parser.add_argument("--epochs", type=int, default=4, help="Number of training epochs")
    parser.add_argument("--debug", action="store_true", help="Run quick debug fine-tuning")
    parser.add_argument("--config", type=str, default="config.yaml", help="Path to config YAML")
    args = parser.parse_args()

    pipeline = TransformerPipeline(config_path=args.config)

    if args.train or True:
        pipeline.train(epochs=args.epochs, debug=args.debug)

    # Reload & Predict sanity check on 3 examples
    logger.info("\n=== TRANSFORMER PREDICT SANITY CHECK (3 EXAMPLES) ===")
    examples = [
        "You are so ugly and worthless, kill yourself!",
        "Thank you so much for your help today!",
        "Shut up you complete idiot nobody asked for your opinion."
    ]

    for ex in examples:
        res = predict(ex, model_dir=pipeline.save_dir)
        print(f"\nText       : {res['text']}")
        print(f"Prediction : {'Bullying' if res['is_bullying'] else 'Non-Bullying'} (Label: {res['label']})")
        print(f"Confidence : {res['confidence']:.4f}")
        print(f"All Scores : {res['all_scores']}")


if __name__ == "__main__":
    main()
