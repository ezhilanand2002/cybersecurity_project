"""Deep learning PyTorch models (BiLSTM and CNN-BiLSTM) for cyberbullying classification."""

import argparse
import logging
import os
import pickle
from collections import Counter
from typing import Dict, Any, List, Tuple, Optional

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import yaml

from src.utils.metrics import calculate_metrics, print_metrics_summary

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


class Vocabulary:
    """Vocabulary mapping words to unique integer indices."""

    PAD_TOKEN = "<PAD>"
    UNK_TOKEN = "<UNK>"

    def __init__(self, min_freq: int = 1):
        self.min_freq = min_freq
        self.w2i: Dict[str, int] = {self.PAD_TOKEN: 0, self.UNK_TOKEN: 1}
        self.i2w: Dict[int, str] = {0: self.PAD_TOKEN, 1: self.UNK_TOKEN}

    def build_vocab(self, texts: List[str]) -> None:
        """Build vocabulary from a list of text strings."""
        counter: Counter = Counter()
        for text in texts:
            tokens = text.lower().split()
            counter.update(tokens)

        for word, count in counter.items():
            if count >= self.min_freq and word not in self.w2i:
                idx = len(self.w2i)
                self.w2i[word] = idx
                self.i2w[idx] = word

        logger.info(f"Built vocabulary of size {len(self.w2i)} words.")

    def encode(self, text: str, max_len: int = 128) -> List[int]:
        """Convert a text string to a padded list of integer token indices."""
        tokens = text.lower().split()
        indices = [self.w2i.get(token, self.w2i[self.UNK_TOKEN]) for token in tokens[:max_len]]
        # Pad sequence
        if len(indices) < max_len:
            indices += [self.w2i[self.PAD_TOKEN]] * (max_len - len(indices))
        return indices

    def __len__(self) -> int:
        return len(self.w2i)


class TextDataset(Dataset):
    """PyTorch Dataset for cyberbullying text data."""

    def __init__(self, texts: List[str], labels: List[int], vocab: Vocabulary, max_len: int = 128):
        self.texts = texts
        self.labels = labels
        self.vocab = vocab
        self.max_len = max_len

    def __len__(self) -> int:
        return len(self.texts)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        encoded = self.vocab.encode(self.texts[idx], max_len=self.max_len)
        return torch.tensor(encoded, dtype=torch.long), torch.tensor(self.labels[idx], dtype=torch.long)


class BiLSTMClassifier(nn.Module):
    """Bidirectional LSTM Classifier."""

    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 100,
        hidden_dim: int = 128,
        num_layers: int = 2,
        num_classes: int = 2,
        dropout: float = 0.3,
        padding_idx: int = 0
    ):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=padding_idx)
        self.lstm = nn.LSTM(
            embed_dim,
            hidden_dim,
            num_layers=num_layers,
            bidirectional=True,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0
        )
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(hidden_dim * 2, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x shape: (batch_size, max_len)
        embedded = self.dropout(self.embedding(x))
        # out shape: (batch_size, max_len, hidden_dim * 2)
        out, (hn, cn) = self.lstm(embedded)
        # Global max pooling across time dimension
        pooled, _ = torch.max(out, dim=1)
        logits = self.fc(self.dropout(pooled))
        return logits


class CNNBiLSTMClassifier(nn.Module):
    """Hybrid Conv1D + BiLSTM Classifier."""

    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 100,
        hidden_dim: int = 128,
        num_classes: int = 2,
        dropout: float = 0.3,
        padding_idx: int = 0
    ):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=padding_idx)
        self.conv = nn.Conv1d(in_channels=embed_dim, out_channels=128, kernel_size=3, padding=1)
        self.relu = nn.ReLU()
        self.lstm = nn.LSTM(128, hidden_dim, bidirectional=True, batch_first=True)
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(hidden_dim * 2, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x shape: (batch_size, max_len)
        embedded = self.embedding(x).permute(0, 2, 1) # (batch_size, embed_dim, max_len)
        conv_out = self.relu(self.conv(embedded)).permute(0, 2, 1) # (batch_size, max_len, 128)
        lstm_out, _ = self.lstm(conv_out)
        pooled, _ = torch.max(lstm_out, dim=1)
        logits = self.fc(self.dropout(pooled))
        return logits


class PyTorchTrainer:
    """Trainer class supporting class-weighted loss, early stopping, and evaluation."""

    def __init__(
        self,
        model: nn.Module,
        device: torch.device,
        class_weights: Optional[torch.Tensor] = None,
        learning_rate: float = 1e-3,
        patience: int = 3
    ):
        self.model = model.to(device)
        self.device = device
        self.criterion = nn.CrossEntropyLoss(weight=class_weights.to(device) if class_weights is not None else None)
        self.optimizer = optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=1e-4)
        self.patience = patience

    def train_epoch(self, dataloader: DataLoader) -> float:
        self.model.train()
        total_loss = 0.0
        for x_batch, y_batch in dataloader:
            x_batch, y_batch = x_batch.to(self.device), y_batch.to(self.device)
            self.optimizer.zero_grad()
            logits = self.model(x_batch)
            loss = self.criterion(logits, y_batch)
            loss.backward()
            nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            self.optimizer.step()
            total_loss += loss.item()
        return total_loss / max(1, len(dataloader))

    def evaluate(self, dataloader: DataLoader) -> Tuple[float, np.ndarray, np.ndarray]:
        self.model.eval()
        total_loss = 0.0
        all_preds = []
        all_targets = []
        with torch.no_grad():
            for x_batch, y_batch in dataloader:
                x_batch, y_batch = x_batch.to(self.device), y_batch.to(self.device)
                logits = self.model(x_batch)
                loss = self.criterion(logits, y_batch)
                total_loss += loss.item()
                preds = torch.argmax(logits, dim=-1).cpu().numpy()
                all_preds.extend(preds)
                all_targets.extend(y_batch.cpu().numpy())
        return total_loss / max(1, len(dataloader)), np.array(all_targets), np.array(all_preds)

    def fit(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs: int = 15,
        save_path: str = "models_saved/deep_learning/best_model.pt"
    ) -> Dict[str, Any]:
        best_val_loss = float("inf")
        best_metrics: Dict[str, Any] = {}
        patience_counter = 0

        for epoch in range(1, epochs + 1):
            train_loss = self.train_epoch(train_loader)
            val_loss, val_targets, val_preds = self.evaluate(val_loader)
            metrics = calculate_metrics(val_targets, val_preds, labels=["Non-Bullying", "Bullying"])

            logger.info(
                f"Epoch {epoch:02d}/{epochs:02d} - Train Loss: {train_loss:.4f} | "
                f"Val Loss: {val_loss:.4f} | Val F1 (Macro): {metrics['f1_macro']:.4f}"
            )

            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_metrics = metrics
                patience_counter = 0
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                torch.save(self.model.state_dict(), save_path)
                logger.info(f"Saved checkpoint to {save_path}")
            else:
                patience_counter += 1
                if patience_counter >= self.patience:
                    logger.info(f"Early stopping triggered after {epoch} epochs.")
                    break

        return best_metrics


def run_deep_learning_training(
    model_type: str = "bilstm",
    epochs: int = 15,
    debug: bool = False,
    config_path: str = "config.yaml"
) -> Dict[str, Any]:
    """Execute training pipeline for PyTorch deep learning models."""
    config: Dict[str, Any] = {}
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

    dl_cfg = config.get("models", {}).get("deep_learning", {})
    data_path = config.get("paths", {}).get("data_processed", "data/processed/clean.csv")
    if not os.path.exists(data_path):
        data_path = "data/raw/sample.csv"

    df = pd.read_csv(data_path)
    if debug:
        logger.info(f"Debug mode active: limiting dataset to subset.")
        df = df.sample(n=min(len(df), dl_cfg.get("debug_samples", 50)), random_state=42).reset_index(drop=True)

    text_col = "clean_text" if "clean_text" in df.columns else "text"
    texts = df[text_col].astype(str).tolist()
    labels = df["label"].astype(int).tolist()

    # Train / Val split
    split_idx = int(len(texts) * 0.8)
    train_texts, val_texts = texts[:split_idx], texts[split_idx:]
    train_labels, val_labels = labels[:split_idx], labels[split_idx:]

    # Build vocab
    vocab = Vocabulary()
    vocab.build_vocab(train_texts)

    # Calculate class weights for loss function
    class_counts = Counter(train_labels)
    total_samples = len(train_labels)
    w0 = total_samples / (2.0 * max(1, class_counts[0]))
    w1 = total_samples / (2.0 * max(1, class_counts[1]))
    class_weights = torch.tensor([w0, w1], dtype=torch.float)

    # Datasets and Loaders
    max_len = dl_cfg.get("max_text_length", 128)
    batch_size = dl_cfg.get("batch_size", 16 if debug else 32)
    
    train_ds = TextDataset(train_texts, train_labels, vocab, max_len=max_len)
    val_ds = TextDataset(val_texts if val_texts else train_texts, val_labels if val_labels else train_labels, vocab, max_len=max_len)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Using compute device: {device}")

    vocab_size = len(vocab)
    embed_dim = dl_cfg.get("embedding_dim", 100)
    hidden_dim = dl_cfg.get("hidden_dim", 128)

    if model_type.lower() == "cnn_bilstm":
        model = CNNBiLSTMClassifier(vocab_size=vocab_size, embed_dim=embed_dim, hidden_dim=hidden_dim)
    else:
        model = BiLSTMClassifier(vocab_size=vocab_size, embed_dim=embed_dim, hidden_dim=hidden_dim)

    save_dir = config.get("paths", {}).get("models_deep_learning", "models_saved/deep_learning")
    os.makedirs(save_dir, exist_ok=True)
    save_path = os.path.join(save_dir, f"best_{model_type}.pt")
    vocab_path = os.path.join(save_dir, "vocab.pkl")

    with open(vocab_path, "wb") as f:
        pickle.dump(vocab, f)

    trainer = PyTorchTrainer(
        model=model,
        device=device,
        class_weights=class_weights,
        learning_rate=dl_cfg.get("learning_rate", 0.001),
        patience=dl_cfg.get("patience", 3)
    )

    metrics = trainer.fit(train_loader, val_loader, epochs=epochs, save_path=save_path)
    print_metrics_summary(metrics, model_name=f"PyTorch {model_type.upper()}")
    return metrics


def main() -> None:
    """CLI entry point for PyTorch deep learning training."""
    parser = argparse.ArgumentParser(description="Train PyTorch Deep Learning Cyberbullying Classifier.")
    parser.add_argument("--model", type=str, default="bilstm", choices=["bilstm", "cnn_bilstm"], help="Model type")
    parser.add_argument("--epochs", type=int, default=15, help="Number of training epochs")
    parser.add_argument("--debug", action="store_true", help="Run quick debug training on a small subset")
    parser.add_argument("--config", type=str, default="config.yaml", help="Path to config YAML")
    args = parser.parse_args()

    run_deep_learning_training(
        model_type=args.model,
        epochs=args.epochs,
        debug=args.debug,
        config_path=args.config
    )


if __name__ == "__main__":
    main()
