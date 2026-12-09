# Deterministic Severity Mapping Rules (`data_v2/`)

All splits in `data_v2/` map heterogeneous source labels to four severity tiers (`None=0`, `Low=1`, `Medium=2`, `High=3`) via deterministic scripts without manual relabelling (`src/preprocessing/build_data_v2.py` for new code-mixed splits, preserving frozen `test_v1` labels from `build_dataset.py`).

## 1. Consistent Principle Across Sources

1. **`None (0)` — Non-bullying / Non-offensive / Safe:** assigned deterministically to negative/neutral labels in every dataset (`neither`, `not-offensive`, `not-hate`, `Not_offensive`, `non-abusive`, `non-hate`, safe curated items). Rows tagged `not-Tamil` in OffensEval Dravidian are excluded.
2. **`Low (1)` — Untargeted offense or general abuse without targeted harassment or severe threats:** assigned to `Offensive_Untargetede` (OffensEval Dravidian), `Davidson class=1 (hate_vote=0)`, and binary offensive/abusive items (`OLID`, `MACD Tamil`, `Tamil_Hate_Speech`) when neither targeted-harassment cues nor severe-threat/slur patterns appear.
3. **`Medium (2)` — Targeted harassment, group/individual insults, or binary hate without direct threats/severe slurs:** assigned directly when the source dataset explicitly isolates targeted insults (`OffensEval Dravidian`: `Offensive_Targeted_Insult_Individual`, `Offensive_Targeted_Insult_Group`, `Offensive_Targeted_Insult_Other`), or crowd-voted hate votes within offensive tweets (`Davidson class=1, hate_vote>=1`), or binary hate tweets lacking severe-threat/slur cues (`HatEval label=1`), or when `Low` candidates match `TARGETED_HARASSMENT_CUES` (English + Tanglish + Tamil script insult/coercion terms).
4. **`High (3)` — Explicit direct threats, severe slurs/phishing, or tiered `hate_speech` above `offensive`:** assigned when a toxic item matches `DIRECT_THREAT_PATTERNS` or `SEVERE_SLUR_OR_PHISHING` (across English, Latin Tanglish, and Tamil script), OR carries Davidson's explicit top severity tier (`class=0`, explicitly adjudicated above `offensive` by crowd majority).

### Why Davidson `class=0` and HatEval `label=1` Differ
- **Structural taxonomy difference:** Davidson (`0: hate speech`, `1: offensive`, `2: neither`) provides a 3-class hierarchy where `hate speech` strictly supersedes `offensive language`. By contrast, HatEval is binary (`1: hate`, `0: not-hate`) and merges mild/stereotyping political or gender remarks with severe hate.
- **Preserving frozen `test_v1` consistency (Rule 2):** Because `test_v1` (`600` messages) already fixes HatEval `label=1 -> Medium` (unless threat/slur matches -> `High`) and Davidson `class=0 -> High`, keeping this exact tiered distinction in `data_v2` ensures train/val labels remain 100% consistent with frozen `test_v1` without relabelling `test_v1`.

## 2. Per-Dataset Mapping Table

| Dataset | Source Label -> Severity Mapping | Pattern Overlap Note |
|---|---|---|
| `OffensEval_Dravidian_TA` (`CC BY 4.0`) | `Not_offensive` → `None`; `Offensive_Untargetede` → `Low`; `Offensive_Targeted_Insult_{Individual,Group,Other}` → `Medium`; any toxic matching `DIRECT_THREAT_PATTERNS` / `SEVERE_SLUR_OR_PHISHING` → `High`; `not-Tamil` dropped | Target granularity uses native labels; `High` uses threat/slur regex/lexicon |
| `MACD_Tamil` (`CC BY-NC-SA 4.0`) | `non-abusive (1)` → `None`; `abusive (0)` → `Low`, promoted to `Medium` via `TARGETED_HARASSMENT_CUES` or `High` via direct-threat / severe-slur patterns | Binary source lacks native subtype; `Medium`/`High` rely on deterministic patterns |
| `Tamil_Hate_Speech` (`Apache-2.0`) | `0` → `None`; `1` → `Low`, `Medium` (`TARGETED_HARASSMENT_CUES`), or `High` (direct-threat / severe-slur) | Inherits Phase-0 mapping |
| `Davidson_HS_Off` (`MIT`) | `class=2` → `None`; `class=1, hate_vote=0` → `Low`; `class=1, hate_vote>=1` → `Medium`; `class=0` or direct-threat/severe-slur → `High` | Inherits Phase-0 mapping; 5 normalized duplicates removed from `train_v2` |
| `TweetEval_OLID` (Academic) | `0` → `None`; `1` → `Low`, `Medium` (`TARGETED_HARASSMENT_CUES`), or `High` (direct-threat / severe-slur) | Inherits Phase-0 mapping |
| `TweetEval_HatEval` (`CC BY-NC 4.0`) | `0` → `None`; `1` → `Medium`, or `High` (direct-threat / severe-slur) | Inherits Phase-0 mapping (preserves compatibility with frozen `test_v1`) |
| `Project-Curated` | Native 4-tier labels (`None`, `Low`, `Medium`, `High`) | Synthetic/curated English & Tanglish rows |
