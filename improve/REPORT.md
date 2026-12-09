# Experimental Improvement & Final Evaluation Report (`improve/REPORT.md`)

**Environment & Hardware:** Windows 10 (`AMD64 Family 23 Model 24 Stepping 1`, AMD Ryzen 3 3250U CPU, 4 logical cores / 2 physical cores, `5.9 GB` usable RAM, no GPU / `cuda_available=False`), Python `3.14.0`, PyTorch `2.13.0+cpu`, Transformers `5.14.1`, scikit-learn `1.8.0`, pandas `2.3.3`, numpy `2.3.4`.

**Sources:** `data_v2/stats.json`, `improve/experiments.csv`, `improve/models_v2/distilbert_stats.json`, `improve/final_config.json`, `improve/label_audit.md`, `improve/final_metrics.json`.

---

## 1. Corpus Expansion & Verification (`data_v2/`)

- **Combined Pool:** Added verified publicly licensed Dravidian/Tamil-English code-mixed corpora — `OffensEval_Dravidian_TA` (`1,622` samples, YouTube, `CC BY 4.0`) and `MACD_Tamil` (`683` samples, ShareChat, `CC BY-NC-SA 4.0`) — alongside existing `Davidson_HS_Off` (`1,561`, `MIT`), `TweetEval_HatEval` (`846`, `CC BY-NC 4.0`), `Tamil_Hate_Speech` (`823`, `Apache-2.0`), `TweetEval_OLID` (`696`), and `Project-Curated` (`69`).
- **Total Verified Corpus:** **`6,300`** unique messages (`1,622 + 1,561 + 846 + 823 + 696 + 683 + 69 = 6,300`):
  - `train_v2.csv`: **`4,400`** (`None=1,688`, `Low=1,061`, `Medium=961`, `High=690`)
  - `val_v2.csv`: **`1,000`** (`None=380`, `Low=240`, `Medium=220`, `High=160`)
  - `test_v1.csv` (frozen original benchmark): **`600`** (`None=250`, `Low=150`, `Medium=120`, `High=80`)
  - `test_tanglish.csv` (new held-out code-mixed test): **`300`** (`None=100`, `Low=75`, `Medium=75`, `High=50`; `299 Mixed + 1 Tanglish`)
- **Language Distribution Across `6,300` Messages:** `English = 3,565 (56.59%)`, `Mixed = 1,756 (27.87%)`, `Tamil-Script = 974 (15.46%)`, `Tanglish (marker-only) = 5 (0.08%)`. Combined code-mixed/Tamil share rose from **`10.42%`** (`4,000`-message benchmark) to **`43.41%`** (`2,735 / 6,300`).
- **Leakage & Privacy:** `@handles` and HTTP/WWW URLs were stripped from stored `data_v2/` splits (`test_v1` kept untouched; `5` post-strip normalized collisions removed from `train_v1`), with `0` normalized overlap asserted across `(train_v2 ∪ val_v2)`, `test_v1`, and `test_tanglish`.

---

## 2. Phase 3 Validation-Only Experiments (`val_v2`, `N = 1,000`)

### 2.1 Classical Baselines & Character-Subword Representations
| Model | Vectorizer | Imbalance Method | Val Acc | Val Macro-F1 | High Prec | High Rec | Train Time (s) |
|---|---|---|---:|---:|---:|---:|---:|
| Logistic Regression | `word_5k` (1–2g) | `class_weights` | 0.5520 | 0.5249 | 0.6111 | 0.4813 | 0.59 |
| Logistic Regression | `word_10k` (1–2g) | `class_weights` | 0.5560 | 0.5310 | 0.6077 | 0.4938 | 1.03 |
| Logistic Regression | `word_char_12k` (`char_wb` 1–3) | `class_weights` | 0.6400 | 0.6332 | 0.7568 | 0.7000 | 1.96 |
| Logistic Regression | `word_char_12k` (`char_wb` 1–3) | `oversampling` | 0.6400 | 0.6303 | 0.7303 | 0.6937 | 3.29 |
| **Linear SVM** | `word_char_12k` (`char_wb` 1–3) | `class_weights` | **0.6580** | **0.6505** | 0.7868 | 0.6687 | 136.99 |
| Random Forest | `word_char_12k` (`char_wb` 1–3) | `class_weights` | 0.6180 | 0.5913 | 0.8033 | 0.6125 | 8.42 |

Switching from word n-grams (`word_10k`) to character-word-boundary subwords (`char_wb`, `(1,3)`, `12,000` features) improved Logistic Regression validation Macro-F1 by **+0.1022** (`0.5310 -> 0.6332`).

### 2.2 BiLSTM Imbalance Comparison (`vocab=5,365`, `embed=100`, `hidden=128x2`, `len=64`, `dropout=0.3`, `lr=1e-3`)
| Imbalance Method | Best Epoch | Val Acc | Val Macro-F1 | High Prec | High Rec | Train Time (s) |
|---|---:|---:|---:|---:|---:|---:|
| `class_weights` | 4 | 0.5970 | 0.5661 | 0.7280 | 0.5687 | 373.72 |
| `focal_loss` (`gamma=2.0`) | 9 | 0.5800 | 0.5856 | 0.8980 | 0.5500 | 1,177.57 |
| **`oversampling`** | **15** | **0.6020** | **0.5913** | 0.7928 | 0.5500 | 1,995.28 |

### 2.3 Transformers (CPU-Adapted Benchmarking & Comparisons)
- **CPU Adaptation Note:** On this 2-core/4-thread CPU without GPU, full 6-layer `distilbert-base-uncased` required `~19–22 min/epoch` (`3,735.3 s` for 3 epochs at `lr=2e-5`), and `xlm-roberta-base` (`31.90 s/step`, estimated `~74.4 min/epoch`, MIT) was infeasible within budget. Therefore, after completing **3 epochs** of full 6-layer `distilbert-base-uncased` (`val_acc=0.5830`, `val_macro_f1=0.5730`), multi-LR, 3-seed, imbalance, and `distilbert-base-multilingual-cased` (`Apache-2.0`) sweeps were run by freezing embeddings + bottom 4 layers (`freeze4`, updating top 2 layers + classification head: `14.77M` trainable params = `22.1%` of DistilBERT, `10.9%` of mDistilBERT) via cached frozen representations (`286.73 s` extraction).
- **DistilBERT Summary (`val_v2`):**
  - **Full 6-layer (`lr=2e-5`, Ep 3, `seed=42`, `class_weights`):** **`val_acc=0.5830`**, **`val_macro_f1=0.5730`**, `High_rec=0.6062` (`3,735.3 s`) — **promoted to `distilbert_best_v2`**.
  - Top-2-layer LR sweep (`seed=42`, `class_weights`): `2e-5` (`ep 6`, `0.5590 / 0.5382`, `1,528.8 s`), `3e-5` (`ep 4`, `0.5460 / 0.5158`, `850.5 s`), `5e-5` (`ep 3`, `0.5630 / 0.5280`, `848.8 s`).
  - Top-2-layer 3-seed (`lr=2e-5`, `class_weights`): `seed=42` (`0.5382`), `seed=43` (`0.4691`, ep 3), `seed=44` (`0.4702`, ep 3) -> **mean ± std:** Acc `0.5187 ± 0.0349`, Macro-F1 `0.4925 ± 0.0396`, High-Rec `0.4417 ± 0.0315`.
  - Top-2-layer Imbalance (`lr=2e-5`, `seed=42`): `class_weights` (`0.5382`) > `focal_loss` (`0.4803`, ep 3, `659.5 s`) > `oversampling` (`0.4197`, Ep 2 checkpoint evaluated after Ep 3 server stop, `698.7 s`).
  - **Multilingual `distilbert-base-multilingual-cased` (`Apache-2.0`, top-2 layers, `lr=5e-5`, `ep=2`, `seed=42`):** `val_acc=0.5130`, `val_macro_f1=0.5053`, `High_prec=0.5055`, `High_rec=0.5750` (`1,095.04 s` total incl. `478.5 s` feature extraction).

---

## 3. Learned Stacking Fusion, Threshold Tuning, Ablation & Label Audit (`val_v2`)

- **5-Fold OOF Meta-Learner (`LogisticRegression(class_weight='balanced', C=1.0)` inside `train_v2`):**
  Trained on `14` features: `LR_probs(4)`, `BiLSTM_probs(4)`, `DistilBERT_probs(4)`, `rule_score/100(1)`, `url_score/100(1)`.
  - Learned `High` class coefficients show `LR` char-subword probabilities dominate (`+4.100`), followed by `Rule_s` (`+1.752`), `BiLSTM` (`+1.017`), and `DistilBERT` (`+0.935`). Because URLs were stripped cleanly from stored `data_v2/` splits per privacy policy, `URL_s` received `0.000` weight in the trained meta-learner (while runtime URL heuristics remain active on unstripped user inputs).
- **Threshold Tuning (`experiments.csv` rows 22–147):** Searched `126` post-processing trials under `High_recall >= 0.72`; `108` passed and `18` failed (`tau_h = 0.50`). Optimal frozen configuration (`improve/final_config.json`): **`tau_high = 0.30`, `mult_low = 1.15`, `mult_med = 1.00`, `use_override = False`** (tied on `val_v2` with `use_override = True`).

### 3.1 Validation Ablation Study (`val_v2`, `N = 1,000`)
| Configuration Step | Val Acc | Val Macro-F1 | F1 None | F1 Low | F1 Med | F1 High | High Prec | High Rec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DistilBERT only (standalone) | 0.5830 | 0.5730 | 0.6802 | 0.4771 | 0.5028 | 0.6319 | 0.6599 | 0.6062 |
| + TF-IDF LR (`char_wb` learned stacking) | 0.6580 | 0.6504 | 0.7534 | 0.5272 | 0.5702 | 0.7508 | 0.7394 | 0.7625 |
| + BiLSTM (`learned fusion`) | 0.6790 | 0.6773 | 0.7537 | 0.5565 | 0.6053 | 0.7937 | 0.8065 | 0.7812 |
| + rules (`S_rules`) | 0.6820 | 0.6795 | 0.7550 | 0.5708 | 0.6062 | 0.7859 | 0.8039 | 0.7688 |
| + URL (`S_URL`, full 14-feature stacker) | 0.6820 | 0.6795 | 0.7550 | 0.5708 | 0.6062 | 0.7859 | 0.8039 | 0.7688 |
| **+ threshold tuning (`no override`, frozen final)** | **0.6840** | **0.6816** | 0.7574 | 0.5788 | 0.6087 | 0.7812 | 0.7812 | 0.7812 |
| + direct-threat override | 0.6840 | 0.6816 | 0.7574 | 0.5788 | 0.6087 | 0.7812 | 0.7812 | 0.7812 |
| mDistilBERT (standalone) | 0.5130 | 0.5053 | 0.6233 | 0.4238 | 0.4361 | 0.5380 | 0.5055 | 0.5750 |
| Old Scalar Hybrid (Eq. 4–5 baseline) | 0.5230 | 0.5428 | 0.5744 | 0.4178 | 0.5122 | 0.6667 | 0.7931 | 0.5750 |

- **Validation Label Audit (`improve/label_audit.md`):** Out of `460` `Low + Medium` items in `val_v2`, `182` were misclassified. Inspecting the **50** highest-confidence errors showed **`28` (`56%`)** arise from coarse source-label or mapping ambiguity (e.g., `Tamil_Hate_Speech` / `TweetEval_OLID` non-abusive or political posts mapped to `Low`/`Medium`), while **`22` (`44%`)** reflect genuine model errors. Zero labels were altered.

---

## 4. Frozen One-Shot Test Evaluation (`test_v1` and `test_tanglish`)

### 4.1 Original Held-Out Test Set (`test_v1`, `N = 600`)
| Model | Acc (95% CI) | Macro-F1 (95% CI) | Weighted-F1 | High Prec | High Rec | High F1 |
|---|---|---|---:|---:|---:|---:|
| Logistic Regression (`word_char_12k`) | 0.5783 | 0.5675 | 0.5812 | 0.6923 | 0.6750 | 0.6835 |
| Linear SVM (`word_char_12k`) | 0.6067 | 0.5781 | 0.5991 | 0.6923 | 0.6750 | 0.6835 |
| Random Forest (`word_char_12k`) | 0.6300 | 0.5836 | 0.6077 | 0.8103 | 0.5875 | 0.6812 |
| BiLSTM (`oversampling`) | 0.6017 | 0.5993 | 0.6041 | 0.7500 | 0.7125 | 0.7308 |
| DistilBERT (standalone) | 0.6167 `[0.5783, 0.6567]` | 0.6068 `[0.5668, 0.6476]` | 0.6241 | 0.6512 | 0.7000 | 0.6747 |
| mDistilBERT (standalone) | 0.4767 | 0.4894 | 0.4859 | 0.5904 | 0.6125 | 0.6012 |
| Old Scalar Hybrid | 0.5467 `[0.5083, 0.5867]` | 0.5632 `[0.5242, 0.6000]` | 0.5606 | 0.7534 | 0.6875 | 0.7190 |
| **Final Learned Fusion (frozen)** | **0.6350** `[0.5950, 0.6700]` | **0.6234** `[0.5840, 0.6592]` | **0.6374** | **0.6932** | **0.7625** | **0.7262** |

*(Note: `Learned Fusion (no override)` and `Learned Fusion (with override)` produced identical `0.6350 / 0.6234` on `test_v1` because the 1 direct-threat-matched message was already classified as `High`; raw untuned OOF fusion scored `0.6400 / 0.6287` with `High_rec=0.7500`.)*

**`Final Learned Fusion` Per-Class Breakdown & Confusion Matrix (`test_v1`):**
- `None` (`n=250`): P `0.7706`, R `0.7120`, F1 `0.7401` | Row: `[178, 32, 35, 5]`
- `Low` (`n=150`): P `0.5369`, R `0.5333`, F1 `0.5351` | Row: `[33, 80, 28, 9]`
- `Medium` (`n=120`): P `0.4697`, R `0.5167`, F1 `0.4921` | Row: `[15, 30, 62, 13]`
- `High` (`n=80`): P `0.6932`, R `0.7625`, F1 `0.7262` | Row: `[5, 7, 7, 61]`

### 4.2 Code-Mixed Tanglish Test Set (`test_tanglish`, `N = 300`)
| Model | Acc (95% CI) | Macro-F1 (95% CI) | Weighted-F1 | High Prec | High Rec | High F1 |
|---|---|---|---:|---:|---:|---:|
| Logistic Regression (`word_char_12k`) | 0.4967 | 0.4882 | 0.4830 | 0.6087 | 0.8400 | 0.7059 |
| Linear SVM (`word_char_12k`) | 0.5100 | 0.4912 | 0.4854 | 0.7037 | 0.7600 | 0.7308 |
| Random Forest (`word_char_12k`) | 0.5033 | 0.4683 | 0.4518 | 0.8478 | 0.7800 | 0.8125 |
| BiLSTM (`oversampling`) | 0.4900 | 0.4724 | 0.4747 | 0.6585 | 0.5400 | 0.5934 |
| DistilBERT (standalone) | 0.4400 `[0.3833, 0.4967]` | 0.4468 `[0.3907, 0.5012]` | 0.4470 | 0.6000 | 0.5400 | 0.5684 |
| mDistilBERT (standalone) | 0.4067 | 0.4023 | 0.3984 | 0.4853 | 0.6600 | 0.5593 |
| Old Scalar Hybrid | 0.4333 `[0.3767, 0.4867]` | 0.4499 `[0.3867, 0.5040]` | 0.4466 | 0.7000 | 0.4200 | 0.5250 |
| **Final Learned Fusion (frozen)** | **0.5533** `[0.4966, 0.6067]` | **0.5514** `[0.4985, 0.6035]` | **0.5386** | **0.7121** | **0.9400** | **0.8103** |

**`Final Learned Fusion` Per-Class Breakdown & Confusion Matrix (`test_tanglish`):**
- `None` (`n=100`): P `0.6633`, R `0.6500`, F1 `0.6566` | Row: `[65, 21, 10, 4]`
- `Low` (`n=75`): P `0.3763`, R `0.4667`, F1 `0.4167` | Row: `[22, 35, 12, 6]`
- `Medium` (`n=75`): P `0.4419`, R `0.2533`, F1 `0.3220` | Row: `[11, 36, 19, 9]`
- `High` (`n=50`): P `0.7121`, R `0.9400`, F1 `0.8103` | Row: `[0, 1, 2, 47]`

---

## 5. CPU Latency Profile (`100` API messages, `20` LIME explanations)

| Stage | Mean (ms) | 95th Percentile (ms) | Notes |
|---|---:|---:|---|
| Text normalisation & language ID | 0.40 | 0.95 | Deterministic normalisation + script/marker ID |
| TF-IDF + Logistic Regression (`char_wb` 12k) | 1.58 | 2.62 | `< 5 ms` on both mean and p95 |
| BiLSTM (`vocab=5,365`) | 8.22 | 13.76 | CPU sequence inference |
| DistilBERT (`6 layers`) | 121.10 | 211.41 | Dominant latency component |
| Rule engine, URL heuristics & learned fusion | 8.55 | 20.29 | Meta-LR + display score |
| **Total API Response (excluding LIME)** | **139.85** | **231.48** | **Exact component sum = `139.85 ms`** |
| LIME explanation (`40` perturbations, separate) | 1,830.20 | 3,838.13 | Post-prediction only when requested |

---

## 6. Tanglish Normalisation & Vocabulary Measurements (`data_v2`)

- `LEET_MAP`: **9** mappings | `NORMALIZATION_DICT`: **47** canonical terms | `slang_dict.json`: **40** entries | `TANGLISH_MARKERS`: **97** tokens.
- Threat lexicons: **59** English phrases (`ENGLISH_CREDENTIALS/FINANCIAL/URGENCY/PHISHING/MALWARE`), **20** Tanglish phrases, **11** `SAFE_EXEMPTIONS`, **4** `DEFAULT_RULES`, **9** `SHORTENERS`, **11** `SUSPICIOUS_TLDS`.
- Fuzzy matching (`sim >= 0.75`, `D_lev <= 2`, `len >= 4`, **14** ambiguous short-token guards, tie-breaker `(-sim, |Δlen|, alpha)`): called during runtime analysis strictly on `ENGLISH_CREDENTIALS` (`analyzer.py`) and during evaluation for lexicon coverage measurement (`19.03%` = `3,535 / 18,579` code-mixed tokens covered).
- Character-subword + BiLSTM vocabulary coverage across validation and both test sets (`N = 1,900`): **`99.55%`** (`21,669 / 21,767` word tokens), vs `5,365`-word BiLSTM vocabulary and `12,000`-feature `char_wb` TF-IDF vocabulary.
