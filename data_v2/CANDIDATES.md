# Dataset Candidates & Licence Audit (`data_v2/`)

Every public Tamil-English, Dravidian code-mixed, and English offensive/hate-speech dataset inspected for `data_v2/` is recorded below with URL, licence, citation, label scheme, and selection status (Rule 4).

## 1. Selected & Verified Datasets

| Dataset | Repository / URL | Verified Licence | Primary Citation | Languages | Original Label Scheme | Samples in `data_v2` |
|---|---|---|---|---|---|---|
| **DravidianCodeMix / OffensEval-Dravidian (Tamil)** | `community-datasets/offenseval_dravidian` (`tamil`), https://huggingface.co/datasets/community-datasets/offenseval_dravidian & https://zenodo.org/record/4750858 | **CC BY 4.0** (verified on HF card & Zenodo 4750858) | Chakravarthi *et al.*, *Lang. Resour. Eval.*, vol. 56, pp. 765–806, 2022, doi: `10.1007/s10579-022-09583-7` | Code-mixed Tanglish, Mixed Ta+En, Tamil script | 6 classes: `Not_offensive`, `Offensive_Untargetede`, `Offensive_Targeted_Insult_Individual`, `Offensive_Targeted_Insult_Group`, `Offensive_Targeted_Insult_Other`, `not-Tamil` (excluded) | **1,622** |
| **ShareChatAI MACD (Tamil)** | https://github.com/ShareChatAI/MACD & https://openreview.net/forum?id=YQ5jXW0gQj | **CC BY-NC-SA 4.0** (NeurIPS 2022 OpenReview dataset statement; academic research permitted) | Gupta *et al.*, *Adv. Neural Inf. Process. Syst. (NeurIPS)*, vol. 35, pp. 26176–26191, 2022, doi: `10.52202/068431-1898` | Tamil script, Mixed Ta+En | 2 classes: `0` (abusive), `1` (non-abusive) | **683** |
| **Davidson HS & Offensive** | `tdavidson/hate_speech_offensive`, https://github.com/t-davidson/hate-speech-and-offensive-language | **MIT** (verified via GitHub `/license`) | Davidson *et al.*, *Proc. ICWSM*, vol. 11, no. 1, pp. 512–515, 2017, doi: `10.1609/icwsm.v11i1.14955` | English | 3 classes: `0` hate speech, `1` offensive language, `2` neither (+ vote counts) | **1,561** (5 handle-collisions removed from train vs `test_v1`) |
| **Tamil Hate Speech** | `krishan-CSE/Tamil_Hate_Speech`, https://huggingface.co/datasets/krishan-CSE/Tamil_Hate_Speech | **Apache-2.0** (verified in `README.md`) | K. Chavinda, Hugging Face Datasets, 2024, doi: `10.57967/hf/3761` | Tamil script, Tanglish, Mixed | 2 classes: `0` (non-hate), `1` (hate/abusive) | **823** |
| **TweetEval HatEval (Twitter)** | `cardiffnlp/tweet_eval` (`hate`), https://aclanthology.org/S19-2007/ | **CC BY-NC 4.0** (SemEval-2019 Task 5) | Basile *et al.*, *Proc. SemEval*, pp. 54–63, 2019, doi: `10.18653/v1/S19-2007`; Barbieri *et al.*, *Findings EMNLP*, pp. 1644–1650, 2020 | English | 2 classes: `0` (not-hate), `1` (hate) | **846** |
| **TweetEval OLID (Twitter)** | `cardiffnlp/tweet_eval` (`offensive`), https://aclanthology.org/N19-1144/ | Academic research use (NAACL-HLT 2019 ACL Anthology; `cardiffnlp/tweet_eval` defers to upstream terms) | Zampieri *et al.*, *Proc. NAACL-HLT*, pp. 1415–1420, 2019, doi: `10.18653/v1/N19-1144`; Barbieri *et al.*, *Findings EMNLP*, 2020 | English | 2 classes: `0` (not-offensive), `1` (offensive) | **696** |
| **Project-Curated (Author Set)** | Internal `CURATED_TANGLISH_AND_THREAT_SAMPLES` (`build_dataset.py`) | Author-created research samples | This work | English, Tanglish, Mixed | 4 explicit tiers: `None`, `Low`, `Medium`, `High` | **69** |

## 2. Rejected Candidates

| Candidate | URL | Reason Rejected |
|---|---|---|
| `Roy008/xstest-tanglish` | https://huggingface.co/datasets/Roy008/xstest-tanglish | Gated Hub access requiring authentication + affiliation check; focuses on LLM safety refusal rather than cyberbullying severity (`CC BY 4.0`). |
| `dravidianlangtech/hope_edi` | https://huggingface.co/datasets/dravidianlangtech/hope_edi | Uses deprecated `hope_edi.py` dataset script unsupported by current `datasets` loader AND annotates Hope vs. Non-Hope speech rather than cyberbullying/offense (`CC BY 4.0`). |
| `community-datasets/tamilmixsentiment` | https://huggingface.co/datasets/community-datasets/tamilmixsentiment | Hugging Face card lists `license:unknown` and labels sentiment polarity (`Positive/Negative`) rather than abusive/offensive severity. |
| `Tngarg/Codemix_tamil_english` | https://huggingface.co/datasets/Tngarg/Codemix_tamil_english | `license:other` / unclear licensing terms; excluded per Rule 4. |

## 3. Privacy & Compliance Note
All stored messages in `data_v2/` (`train_v2.csv`, `val_v2.csv`, `test_tanglish.csv`) have Twitter/social `@handles` and HTTP/WWW URLs stripped via regex (`build_data_v2.py`). Frozen `test_v1.csv` (`test_4class.csv`, 600 messages) is retained completely unmodified per Rule 2; the 5 colliding normalized messages in `train_v1` were removed prior to merging.
