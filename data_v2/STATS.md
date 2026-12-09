# Dataset Statistics (`data_v2/`)

Generated deterministically by `src/preprocessing/build_data_v2.py` with `seed = 42`. Exact verification in `data_v2/stats.json`.

## 1. Corpus & Split Summary (`Total = 6,300`)

| Split | Total | None | Low | Medium | High | Purpose |
|---|---:|---:|---:|---:|---:|---|
| `train_v2.csv` | **4,400** | 1,688 | 1,061 | 961 | 690 | Model training |
| `val_v2.csv` | **1,000** | 380 | 240 | 220 | 160 | Validation, stacking, thresholds |
| `test_v1.csv` (frozen) | **600** | 250 | 150 | 120 | 80 | Original benchmark test (unchanged) |
| `test_tanglish.csv` (new) | **300** | 100 | 75 | 75 | 50 | Held-out code-mixed Tanglish/Mixed test |
| **Total (`data_v2`)** | **6,300** | **2,418** | **1,526** | **1,376** | **980** | `4,400 + 1,000 + 600 + 300 = 6,300` |

## 2. Source & Platform Distribution (`Total = 6,300`)

| Source | Platform | Samples | Share (%) | Licence |
|---|---|---:|---:|---|
| `OffensEval_Dravidian_TA` | YouTube | 1,622 | 25.75% | CC BY 4.0 |
| `Davidson_HS_Off` | Twitter/X | 1,561 | 24.78% | MIT |
| `TweetEval_HatEval` | Twitter/X | 846 | 13.43% | CC BY-NC 4.0 |
| `Tamil_Hate_Speech` | YouTube/Social | 823 | 13.06% | Apache-2.0 |
| `TweetEval_OLID` | Twitter/X | 696 | 11.05% | Academic research |
| `MACD_Tamil` | ShareChat | 683 | 10.84% | CC BY-NC-SA 4.0 |
| `Project-Curated` | Project-Curated | 69 | 1.10% | Author-created |
| **Total** | All platforms | **6,300** | **100.0%** | **Verified** |

## 3. Language Distribution

- **Full `data_v2` (`6,300` messages):**
  - `English`: **3,565** (`56.59%`)
  - `Mixed` (code-mixed English+Tanglish / Tamil+English): **1,756** (`27.87%`)
  - `Tamil-Script`: **974** (`15.46%`)
  - `Tanglish` (marker-only Latin Tanglish): **5** (`0.08%`)
  - **Combined Code-Mixed / Tamil (`Mixed + Tamil-Script + Tanglish`):** **2,735 (`43.41%`)**, up from `10.42%` in the 4,000-message Phase-0 corpus.
- **Held-Out `test_tanglish.csv` (`300` messages):**
  - `Mixed`: **299**, `Tanglish`: **1** (`100%` code-mixed Latin Tanglish/Mixed).

## 4. Deduplication & Overlap Checks
- Deduplicated new candidates (`67,502` unique rows from OffensEval Dravidian Tamil + MACD Tamil) against all `89,963` keys (`56,973` Phase-0 pool + `test_v1`), stripped `@handles` and URLs in `data_v2/`, removed `5` post-strip normalized collisions from `train_v1`, and asserted `0` normalized overlap across `(train_v2 ∪ val_v2) ∩ test_v1`, `(train_v2 ∪ val_v2) ∩ test_tanglish`, and `test_v1 ∩ test_tanglish`.
