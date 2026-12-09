"""EDA script and notebook generator for cyberbullying detection dataset."""

import json
import os
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from wordcloud import WordCloud
from collections import Counter
import numpy as np

os.makedirs("notebooks/figures", exist_ok=True)
os.makedirs("notebooks", exist_ok=True)

# Load cleaned dataset
df_path = "data/processed/clean.csv"
if not os.path.exists(df_path):
    df_path = "data/raw/sample.csv"

df = pd.read_csv(df_path)
text_col = "clean_text" if "clean_text" in df.columns else "text"

# 1. Class Distribution
class_counts = df["label"].value_counts().to_dict()
num_bullying = class_counts.get(1, 0)
num_clean = class_counts.get(0, 0)
imbalance_ratio = round(num_clean / max(1, num_bullying), 2)

plt.figure(figsize=(6, 4))
sns.barplot(x=list(class_counts.keys()), y=list(class_counts.values()), palette="viridis")
plt.title(f"Class Distribution (Imbalance Ratio: {imbalance_ratio}:1)")
plt.xlabel("Label (0: Non-Bullying, 1: Bullying)")
plt.ylabel("Count")
plt.savefig("notebooks/figures/class_distribution.png", bbox_inches="tight", dpi=300)
plt.close()

# 2. Text Length Distribution
df["char_len"] = df[text_col].astype(str).apply(len)
df["word_count"] = df[text_col].astype(str).apply(lambda x: len(x.split()))

plt.figure(figsize=(8, 4))
sns.kdeplot(data=df, x="word_count", hue="label", fill=True, common_norm=False, palette="coolwarm")
plt.title("Word Count Distribution per Class")
plt.xlabel("Word Count")
plt.savefig("notebooks/figures/text_length_distribution.png", bbox_inches="tight", dpi=300)
plt.close()

# 3. Top-20 Words per Class & WordClouds
for label_val, label_name in [(0, "Non-Bullying"), (1, "Bullying")]:
    sub_df = df[df["label"] == label_val]
    all_text = " ".join(sub_df[text_col].astype(str))
    words = all_text.split()
    top_words = Counter(words).most_common(20)
    
    # Save Top-20 plot
    if top_words:
        w_df = pd.DataFrame(top_words, columns=["word", "count"])
        plt.figure(figsize=(8, 5))
        sns.barplot(data=w_df, x="count", y="word", palette="mako")
        plt.title(f"Top 20 Words in {label_name} Class")
        plt.savefig(f"notebooks/figures/top20_words_{label_val}.png", bbox_inches="tight", dpi=300)
        plt.close()
    
    # Save WordCloud
    if all_text.strip():
        wc = WordCloud(width=800, height=400, background_color="white", max_words=100).generate(all_text)
        plt.figure(figsize=(10, 5))
        plt.imshow(wc, interpolation="bilinear")
        plt.axis("off")
        plt.title(f"WordCloud - {label_name}")
        plt.savefig(f"notebooks/figures/wordcloud_label_{label_val}.png", bbox_inches="tight", dpi=300)
        plt.close()

print(f"EDA analysis executed. Class counts: {class_counts}, Imbalance Ratio: {imbalance_ratio}:1")
print("Saved figures to notebooks/figures/")

# Build notebook JSON structure for 01_eda.ipynb
notebook_content = {
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# Phase 2: Exploratory Data Analysis (EDA)\n",
    "\n",
    "This notebook analyzes class distribution, text length metrics, top n-grams, and word clouds for cyberbullying detection."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 1,
   "metadata": {},
   "outputs": [],
   "source": [
    "import pandas as pd\n",
    "import matplotlib.pyplot as plt\n",
    "import seaborn as sns\n",
    "from wordcloud import WordCloud\n",
    "from collections import Counter\n",
    "\n",
    "df = pd.read_csv('../data/processed/clean.csv')\n",
    "print(f'Total records: {len(df)}')\n",
    "df.head()"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 1. Class Distribution & Imbalance Analysis"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 2,
   "metadata": {},
   "outputs": [],
   "source": [
    "counts = df['label'].value_counts()\n",
    "ratio = round(counts.get(0, 1) / max(1, counts.get(1, 1)), 2)\n",
    "print(f'Class counts:\\n{counts}\\nImbalance ratio (0:1) = {ratio}:1')\n",
    "plt.figure(figsize=(6, 4))\n",
    "sns.barplot(x=counts.index, y=counts.values, palette='viridis')\n",
    "plt.title(f'Class Imbalance ({ratio}:1)')\n",
    "plt.show()"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 2. Text Length Metrics"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": 3,
   "metadata": {},
   "outputs": [],
   "source": [
    "df['word_count'] = df['clean_text'].astype(str).apply(lambda x: len(x.split()))\n",
    "sns.kdeplot(data=df, x='word_count', hue='label', fill=True)\n",
    "plt.title('Word Count per Class')\n",
    "plt.show()"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 3. Summary of Imbalance Implications for Model Choice\n",
    "\n",
    "### Implications:\n",
    "1. **Evaluation Metric Selection**: Standard Accuracy is misleading on imbalanced datasets. We prioritize **F1-Macro**, **Precision-Recall**, and **Weighted F1**.\n",
    "2. **Loss Function Weighting**: All classifiers (Logistic Regression, SVM, PyTorch, Transformers) must employ `class_weight='balanced'` or compute positive class scale weights.\n",
    "3. **Resampling Techniques**: Synthetic Oversampling (SMOTE) or Random Undersampling will be integrated flexibly via `config.yaml`."
   ]
  }
 ],
 "metadata": {
  "language_info": {
   "name": "python"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 2
}

with open("notebooks/01_eda.ipynb", "w", encoding="utf-8") as f:
    json.dump(notebook_content, f, indent=2)

print("Created notebooks/01_eda.ipynb successfully.")
