# Experimental Improvement, Forensic Audit & Final Evaluation Report (`improve/REPORT.md`)

**Environment & Hardware:** Windows 10 (`AMD64 Family 23 Model 24 Stepping 1`, AMD Ryzen 3 3250U CPU, `2` physical / `4` logical cores, `5.92 GB` RAM, `cuda_available=False`), Python `3.14.0`, PyTorch `2.13.0+cpu`, Transformers `5.14.1`, scikit-learn `1.8.0`.

**Sources:** `improve/forensic_audit.json`, `improve/experiments.csv`, `improve/experiments_v2_opt.csv`, `improve/final_config_v2.json`, `improve/final_metrics_v2.json`, `improve/label_audit.md`, `data_v2/stats.json`.

---

## 1. Forensic Root-Cause Audit of Original `97.5%` Claim (`improve/forensic_audit.json`)

1. **Legacy Saved Checkpoints Were Binary (`2`-Class) Toy/Prototype Artifacts:**
   - `models_saved/baseline/vectorizer.joblib` contains only **`119` vocabulary terms** fit on the **`15`-row synthetic placeholder `data/raw/sample.csv`** (`angry_face`, `bad day`, `complete garbage`). On `sample.csv`, `models_saved/baseline/best_model.joblib` achieves **`1.0000` (`100%`)**, dropping to **`0.4767`** (`Macro-F1 = 0.4344`) on real `test_v1` binary (`None` vs. `Bullying`, `N = 600`).
   - `models_saved/transformer/` (`DistilBertForSequenceClassification`, saved `8/4/2026`) is a **binary (`2`-label)** classifier achieving **`0.4667`** on `sample.csv` and **`0.5783`** (`Macro-F1 = 0.4122`) on `test_v1` binary.
2. **Pre-Split TF-IDF Data Leakage in `src/models/baseline.py` (Lines 99–106):**
   - `BaselinePipeline.train()` ran `self.vectorizer.fit_transform(X_raw)` on the full text array prior to `train_test_split`, leaking IDF statistics and test tokens into the vocabulary. On `4,000`-row `data/raw/dataset.csv` (seed `42`, `85:15` split): binary `None vs. Bullying` LR gets `0.8679` train / `0.7950` leaky test (`0.7900` leak-free); 4-class `severity` LR gets `0.8650` train / `0.6317` leaky test (`0.6250` leak-free).
3. **Hardcoded Report Generator Tables (`report_content_chapters4_7.py`, `build_full_report.py`, `complete_report_generator.py`):**
   - Static arrays (`RESULTS_TABLE_6_1_DATA` = `0.9210` LR, `0.9340` SVM, `0.9180` RF, `0.9460` BiLSTM, `0.9680` DistilBERT; `RESULTS_TABLE_6_2_DATA` = `1,161` support rows) were embedded verbatim without any executable training/evaluation script producing `97.5%`, `0.974`, `48 ms`, or `85 ms`.
4. **Re-Evaluated Saved 4-Class V1 Models (`models_saved/transformer_4class`, `*_4class*.joblib`) on Frozen `test_v1` (`N=600`):**
   - `best_model_4class_lr.joblib`: `0.6383` 4-class Acc (`0.6127` F1, `0.7633` binary-collapsed)
   - `best_model_4class_svm.joblib`: `0.6200` 4-class Acc (`0.5866` F1, `0.7450` binary-collapsed)
   - `best_model_4class_rf.joblib`: `0.6450` 4-class Acc (`0.6164` F1, `0.7417` binary-collapsed)
   - `models_saved/transformer_4class`: `0.6250` 4-class Acc (`0.6058` F1, `0.8000` binary-collapsed)
5. **Cross-Source Label Noise Ceiling (`improve/label_audit.md`):**
   - Inspecting the `50` highest-confidence `Low`/`Medium` errors on `val_v2` revealed **`28/50` (`56%`)** arise from ambiguous binary-to-4-tier heuristic mappings across heterogeneous datasets (`Tamil_Hate_Speech`, `TweetEval_OLID`), capping leak-free 4-class accuracy well below binary synthetic benchmarks.

---

## 2. Corpus (`data_v2/`) & Phase 5 Validation-Only Optimization (`val_v2`, `N = 1,000`)

- **Corpus Splits (`6,300` messages, zero overlap):** `train_v2 = 4,400`, `val_v2 = 1,000`, `test_v1 = 600` (frozen), `test_tanglish = 300` (`43.41%` code-mixed/Tamil across corpus).
- **Root Normalization Discovery (Stage A, `LinearSVC C=0.25`):**
  - `legacy_clean_only` (stopword/punctuation-stripped): `0.5570` Val Acc / `0.5306` Macro-F1 / `0.7290` Binary Acc
  - **`rich_norm_only`** (preserving pronouns, negations, demojised tags, punctuation + leetspeak/Tanglish normalization, multi-channel `word(1,3)` + `char_wb(2,5)` + `char(3,5)`): **`0.6600` Val Acc / `0.6513` Macro-F1 / `0.7870` Binary Acc** (**+10.30% Acc, +12.07% F1**).
- **Single-Model Sweeps on `val_v2` (`rich_norm_only` + 17 Engineered Lexical/Rule/URL Features):**
  - `LinearSVC (C=0.35, cw=None)`: `0.6690` Acc / `0.6594` Macro-F1
  - `CalibratedLinearSVC (C=0.35, 3-fold sigmoid)`: `0.6630` Acc / `0.6469` Macro-F1
  - `SGD_LogLoss (alpha=5e-5, balanced)`: `0.6580` Acc / `0.6486` Macro-F1
  - `LogReg (C=4.0, balanced)`: `0.6570` Acc / `0.6528` Macro-F1
  - `SparseMLP (96 hidden, alpha=0.1)`: `0.6310` Acc / `0.6131` Macro-F1
  - `DenseEmbed_DB+mDB_LR (C=0.02, 3089d frozen layer-4)`: `0.5500` Acc / `0.5362` Macro-F1
- **Phase 5 Validation Ablation Progression (`val_v2`, `N = 1,000`):**
  1. `DistilBERT only`: `0.5830` Acc / `0.5730` F1 (`0.7630` BinAcc)
  2. `BiLSTM only (oversampling)`: `0.6020` Acc / `0.5913` F1 (`0.7510` BinAcc)
  3. `Rich TF-IDF LR`: `0.6570` Acc / `0.6528` F1 (`0.7890` BinAcc)
  4. `Rich TF-IDF CalibratedLinearSVC`: `0.6630` Acc / `0.6469` F1 (`0.7830` BinAcc)
  5. `Sparse-Only Stack (4 sparse + 17 cues)`: `0.6610` Acc / `0.6563` F1 (`0.8010` BinAcc)
  6. `Portable NoCNB Meta (+BiLSTM + DistilBERT OOF)`: `0.6910` Acc / `0.6865` F1 (`0.8210` BinAcc)
  7. **`Final Phase 5 Tuned Stack (ovr=True, tau_h=0.40, m_low=1.15, m_med=1.00)`**: **`0.6940` Acc / `0.6911` F1 / `0.6955` Weighted-F1 / `0.8230` BinAcc** (`High P=0.8219`, `High R=0.7500`, `High F1=0.7843`).

---

## 3. One-Shot Frozen Test Results (`improve/final_metrics_v2.json`)

### 3.1 Original Held-Out Test Set (`test_v1`, `N = 600`)
| Model | 4-Class Acc (95% CI) | Macro-F1 (95% CI) | Binary Acc | High P / R / F1 |
|---|---|---|---:|---|
| Rich TF-IDF LogReg | 0.6283 `[0.5883, 0.6667]` | 0.6081 `[0.5679, 0.6458]` | 0.7750 | 0.7536 / 0.6500 / 0.6980 |
| Rich TF-IDF SGD | 0.6267 | 0.5998 | 0.7733 | 0.7105 / 0.6750 / 0.6923 |
| Rich TF-IDF SparseMLP | 0.6283 | 0.5908 | 0.7500 | 0.7344 / 0.5875 / 0.6528 |
| Rich CalibratedLinearSVC | 0.6483 `[0.6100, 0.6883]` | 0.6152 `[0.5736, 0.6531]` | 0.7683 | 0.7761 / 0.6500 / 0.7075 |
| BiLSTM (`oversampling`) | 0.6017 | 0.5993 | 0.7433 | 0.7500 / 0.7125 / 0.7308 |
| DistilBERT (`full 6-layer`) | 0.6167 `[0.5783, 0.6567]` | 0.6068 `[0.5668, 0.6476]` | 0.7850 | 0.6512 / 0.7000 / 0.6747 |
| Phase 3 Learned Fusion | 0.6350 `[0.5950, 0.6700]` | 0.6234 `[0.5840, 0.6592]` | 0.7917 | 0.6932 / 0.7625 / 0.7262 |
| Phase 5 OptStack (NoPost) | 0.6567 `[0.6183, 0.6933]` | 0.6380 `[0.5983, 0.6754]` | 0.8050 | 0.7000 / 0.7000 / 0.7000 |
| **Phase 5 OptStack (Final)** | **0.6650** `[0.6283, 0.7017]` | **0.6472** `[0.6069, 0.6848]` | **0.8083** | 0.7000 / 0.7000 / 0.7000 |

- **Confusion Matrix (`Phase 5 Final`, `test_v1`):** `None [191, 16, 38, 5]`, `Low [31, 81, 32, 6]`, `Medium [18, 18, 71, 13]`, `High [7, 5, 12, 56]`.
- **Per-Class F1 (`test_v1`):** `None = 0.7686`, `Low = 0.6000`, `Medium = 0.5201`, `High = 0.7000`.
- **Direct-Threat Override Scope:** `1` message triggered, `0` changed beyond thresholded meta-prediction (`NoOverride` == `Final`).

### 3.2 Held-Out Tanglish Test Set (`test_tanglish`, `N = 300`)
| Model | 4-Class Acc (95% CI) | Macro-F1 (95% CI) | Binary Acc | High P / R / F1 |
|---|---|---|---:|---|
| Rich TF-IDF LogReg | 0.5733 `[0.5167, 0.6267]` | 0.5777 `[0.5189, 0.6257]` | 0.7567 | 0.8723 / 0.8200 / 0.8454 |
| Rich TF-IDF SGD | 0.5933 | 0.5861 | 0.7600 | 0.8235 / 0.8400 / 0.8317 |
| Rich CalibratedLinearSVC | 0.5900 `[0.5333, 0.6433]` | 0.5775 `[0.5244, 0.6285]` | 0.7533 | 0.8776 / 0.8600 / 0.8687 |
| BiLSTM (`oversampling`) | 0.4900 | 0.4724 | 0.7033 | 0.6585 / 0.5400 / 0.5934 |
| DistilBERT (`full 6-layer`) | 0.4400 `[0.3833, 0.4967]` | 0.4468 `[0.3907, 0.5012]` | 0.7300 | 0.6000 / 0.5400 / 0.5684 |
| Phase 3 Learned Fusion | 0.5533 `[0.4966, 0.6067]` | 0.5514 `[0.4985, 0.6034]` | 0.7733 | 0.7121 / 0.9400 / 0.8103 |
| **Phase 5 OptStack (Final)** | **0.5933** `[0.5333, 0.6500]` | **0.5970** `[0.5412, 0.6471]` | **0.7900** | **0.8214 / 0.9200 / 0.8679** |

- **Confusion Matrix (`Phase 5 Final`, `test_tanglish`):** `None [71, 15, 11, 3]`, `Low [19, 39, 14, 3]`, `Medium [15, 34, 22, 4]`, `High [0, 2, 2, 46]`.

---

## 4. CPU Latency Breakdown (`100` messages)

| Component | Mean (ms) | 95th Pct. (ms) |
|---|---:|---:|
| Normalization, Rule & 17 Engineered Cues | 11.19 | 28.81 |
| Rich Sparse Ensemble (4 models) | 18.11 | 27.85 |
| BiLSTM | 15.24 | 19.01 |
| DistilBERT (6 layers) | 104.89 | 181.90 |
| Meta-Learner & Postprocessing | 0.61 | 0.83 |
| **Total API Response (excl. LIME)** | **150.05** | **223.31** |
| LIME Explanation (20 msgs, 150 pert.) | 6878.20 | 12173.70 |

---

## 5. Complete Modified & Added Files Inventory

- **Backups Created (`backups/pre_integration/`):** Original `main.py`, `schemas.py`, `models.py`, `session.py`, `explain.py`, `App.jsx`.
- **Forensic & Phase 5 Scripts/Artifacts:**
  - `improve/forensic_975_audit.py`, `improve/forensic_audit.json`
  - `improve/__init__.py`, `improve/feature_engineering.py`
  - `improve/run_phase5_optimize.py`, `improve/experiments_v2_opt.csv`, `improve/final_config_v2.json`, `improve/oof_predictions_train_v2_opt.npz`, `improve/models_v2_opt/*`
  - `improve/run_phase5_final_eval.py`, `improve/final_metrics_v2.json`, `improve/figures/model_comparison_v2_opt.png`
- **Live Application Integration:**
  - `src/models/severity_inference.py` (new Phase 5 stacked predictor)
  - `src/api/main.py` (`/predict`, `/predict/batch`, `lifespan` warmup wired to Phase 5)
  - `src/api/schemas.py` (`severity` and `risk_score` fields on `PredictionResponse`)
  - `src/db/session.py` (safe SQLite `ALTER TABLE threat_rules` auto-migration in `init_db()`)
  - `src/explainability/explain.py` (integrated vectorized batch ablation on Phase 5 model)
  - `frontend/src/App.jsx` (`Cyberbullying Monitor` 4-class severity badge + risk score + LIME HTML; threat radar & analytics vertical layout)
  - `frontend/src/components/AmbientBackground.jsx` (clamped canvas click-ripple elapsed time & radius)
- **Paper & Reviewer Deliverables (`paper_final/`):**
  - `paper_final/Final_Paper.docx`, `paper_final/Final_Paper.pdf` (`8` pages, IEEE format)
  - `paper_final/Response_to_Reviewers.docx`
  - `paper_final/Change_Log.md`, `paper_final/OPEN_ITEMS.md`, `paper_final/IEEE_Checklist.md`, `improve/REPORT.md`
