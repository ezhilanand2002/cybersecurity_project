"""Baseline machine learning classifiers module using TF-IDF and Scikit-Learn."""

import argparse
import logging
import os
import joblib
from typing import Dict, Any, Tuple, Optional
import pandas as pd
import numpy as np
import yaml

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier, VotingClassifier

from src.utils.metrics import calculate_metrics, print_metrics_summary

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


class BaselinePipeline:
    """Manager pipeline for training, evaluating, and persisting baseline ML classifiers."""

    def __init__(self, config_path: str = "config.yaml"):
        """Initialize pipeline with configuration parameters.

        Args:
            config_path: Path to YAML configuration file.
        """
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                self.config = yaml.safe_load(f)

        base_cfg = self.config.get("models", {}).get("baseline", {})
        self.test_size: float = base_cfg.get("test_size", 0.2)
        self.random_state: int = base_cfg.get("random_state", 42)
        self.use_smote: bool = base_cfg.get("use_smote", False)
        
        tfidf_cfg = base_cfg.get("tfidf_max_features", 5000)
        self.max_features: int = tfidf_cfg if isinstance(tfidf_cfg, int) else 5000
        ngram_range = base_cfg.get("tfidf_ngram_range", [1, 2])
        self.ngram_range: Tuple[int, int] = (ngram_range[0], ngram_range[1])

        self.vectorizer: Optional[TfidfVectorizer] = None
        self.best_model: Optional[Any] = None
        self.save_dir: str = self.config.get("paths", {}).get("models_baseline", "models_saved/baseline")

    def build_vectorizer(self) -> TfidfVectorizer:
        """Create TF-IDF vectorizer instance."""
        return TfidfVectorizer(
            max_features=self.max_features,
            ngram_range=self.ngram_range,
            sublinear_tf=True
        )

    def get_classifiers(self) -> Dict[str, Any]:
        """Instantiate classifiers with balanced class weights."""

        lr = LogisticRegression(class_weight="balanced", random_state=42, max_iter=1000)
        svm = SVC(class_weight="balanced", probability=True, random_state=42, kernel="linear")
        rf = RandomForestClassifier(class_weight="balanced", random_state=42, n_estimators=100, max_depth=20)
        
        voting = VotingClassifier(
            estimators=[("lr", lr), ("svm", svm), ("rf", rf)],
            voting="soft"
        )

        return {
            "Logistic Regression": lr,
            "SVM (Linear)": svm,
            "Random Forest": rf,
            "Voting Classifier": voting
        }

    def train_and_evaluate(self, data_path: str = "data/processed/clean.csv") -> Dict[str, Dict[str, Any]]:
        """Train all baseline models and evaluate performance.

        Args:
            data_path: Path to preprocessed clean CSV file.

        Returns:
            Dictionary mapping model names to evaluation metric dictionaries.
        """
        if not os.path.exists(data_path):
            data_path = "data/raw/sample.csv"

        df = pd.read_csv(data_path)
        text_col = "clean_text" if "clean_text" in df.columns else "text"
        
        X_raw = df[text_col].astype(str).values
        y_raw = df["label"].values

        # Vectorize
        self.vectorizer = self.build_vectorizer()
        X_vec = self.vectorizer.fit_transform(X_raw)

        # Split
        X_train, X_test, y_train, y_test = train_test_split(
            X_vec, y_raw, test_size=self.test_size, random_state=self.random_state, stratify=y_raw if len(np.unique(y_raw)) > 1 else None
        )

        # Optional SMOTE
        if self.use_smote:
            try:
                from imblearn.over_sampling import SMOTE
                smote = SMOTE(random_state=self.random_state)
                X_train, y_train = smote.fit_resample(X_train, y_train)
                logger.info("Applied SMOTE oversampling to training set.")
            except Exception as e:
                logger.warning(f"Could not apply SMOTE: {e}")

        models = self.get_classifiers()
        results: Dict[str, Dict[str, Any]] = {}
        best_score = -1.0

        print("\n=================== BASELINE MODELS COMPARISON TABLE ===================")
        print(f"{'Model Name':<22} | {'Accuracy':<8} | {'Precision':<9} | {'Recall':<8} | {'F1-Macro':<8}")
        print("-" * 65)

        for name, model in models.items():
            model.fit(X_train, y_train)
            preds = model.predict(X_test)
            metrics = calculate_metrics(y_test, preds, labels=["Non-Bullying", "Bullying"])
            results[name] = metrics

            print(
                f"{name:<22} | {metrics['accuracy']:<8.4f} | "
                f"{metrics['precision_macro']:<9.4f} | {metrics['recall_macro']:<8.4f} | "
                f"{metrics['f1_macro']:<8.4f}"
            )

            if metrics["f1_macro"] > best_score:
                best_score = metrics["f1_macro"]
                self.best_model = model
                best_model_name = name

        print("========================================================================\n")
        logger.info(f"Best baseline model selected: '{best_model_name}' with F1-Macro = {best_score:.4f}")

        self.save_artifacts()
        return results

    def save_artifacts(self) -> None:
        """Save best model and vectorizer to models_saved/baseline/."""
        os.makedirs(self.save_dir, exist_ok=True)
        if self.best_model and self.vectorizer:
            model_path = os.path.join(self.save_dir, "best_model.joblib")
            vec_path = os.path.join(self.save_dir, "vectorizer.joblib")
            joblib.dump(self.best_model, model_path)
            joblib.dump(self.vectorizer, vec_path)
            logger.info(f"Saved baseline artifacts to {self.save_dir}")

    def predict(self, text: str) -> Dict[str, Any]:
        """Predict cyberbullying label for a single input text string.

        Args:
            text: Raw input string.

        Returns:
            Dict with predicted label (int), label string, and confidence score.
        """
        model_path = os.path.join(self.save_dir, "best_model.joblib")
        vec_path = os.path.join(self.save_dir, "vectorizer.joblib")

        if not os.path.exists(model_path) or not os.path.exists(vec_path):
            raise FileNotFoundError("Trained baseline artifacts not found. Train the model first.")

        model = joblib.load(model_path)
        vectorizer = joblib.load(vec_path)

        X_vec = vectorizer.transform([text])
        pred_label = int(model.predict(X_vec)[0])
        
        confidence = 0.5
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X_vec)[0]
            confidence = float(probs[pred_label])

        return {
            "text": text,
            "label": pred_label,
            "is_bullying": bool(pred_label == 1),
            "confidence": round(confidence, 4)
        }


def main() -> None:
    """CLI entry point for training baseline ML models."""
    parser = argparse.ArgumentParser(description="Train baseline ML classifiers for cyberbullying detection.")
    parser.add_argument("--train", action="store_true", help="Execute baseline model training")
    parser.add_argument("--data", type=str, default="data/processed/clean.csv", help="Input dataset path")
    parser.add_argument("--config", type=str, default="config.yaml", help="Path to config YAML")
    args = parser.parse_args()

    pipeline = BaselinePipeline(config_path=args.config)

    if args.train or True:
        logger.info("Starting baseline model training pipeline...")
        pipeline.train_and_evaluate(data_path=args.data)

        # Reload-and-predict sanity check on 3 example strings
        logger.info("\n=== RELOAD-AND-PREDICT SANITY CHECK (3 EXAMPLES) ===")
        test_samples = [
            "Hey you are so stupid and nobody likes you, kill yourself!",
            "I am having a wonderful day with my friends at school.",
            "You are a terrible human being, shut the fuck up!"
        ]

        for sample in test_samples:
            res = pipeline.predict(sample)
            print(f"\nText       : {res['text']}")
            print(f"Prediction : {'Bullying' if res['is_bullying'] else 'Non-Bullying'} (Label: {res['label']})")
            print(f"Confidence : {res['confidence']:.4f}")


if __name__ == "__main__":
    main()
