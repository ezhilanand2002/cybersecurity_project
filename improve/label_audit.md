# Validation Label Audit (Top 50 Most Confident Wrong `Low` & `Medium` Errors)

Generated from frozen `LearnedFusion` predictions on `val_v2.csv` (`N = 1,000`). **Zero labels were altered.**
Total `Low`/`Medium` errors on `val_v2`: **182** out of **460** (`Low + Medium` samples).
- **Summary across Top 50:** **28** (`56%`) look like label/mapping ambiguity or coarse source-label artefacts; **22** (`44%`) look like genuine model errors.


## Audit Classification Criteria
- **Likely Label / Mapping Ambiguity (`label_error`):** Coarse binary source (`MACD_Tamil`, `TweetEval_OLID`, `Tamil_Hate_Speech`) lacking native severity subtypes or ambiguous Tanglish profanity/idiom where rule-based cue matching assigned `Low` vs `Medium` differently from semantic severity (e.g., general profanity directed at no person vs mild insult).
- **Likely Model Error (`model_error`):** Source label matches clear lexical/targeted tier (`Davidson`, `OffensEval_Dravidian` targeted label, `Project-Curated`) yet the classifier confused adjacent classes or missed Tanglish/contextual nuance.

| # | Source (Lang) | Original Label | Rule Label | Pred (Conf) | Audit Category | Message Excerpt |
|---|---|---|---|---|---|---|
| 1 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.961) | Likely label/mapping ambiguity | Good work! thabliq jamath. ❤️❤️ |
| 2 | `TweetEval_OLID` (English) | `offensive (1)+mild` | **Low** | **None** (0.957) | Likely label/mapping ambiguity | And how is the investigation against your son the antifa Terrorist going |
| 3 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.948) | Likely label/mapping ambiguity | Such a matured speech👏👏👏 |
| 4 | `TweetEval_OLID` (English) | `offensive (1)+mild` | **Low** | **None** (0.941) | Likely label/mapping ambiguity | California? How? Gun control laws should of prevented this |
| 5 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Targeted_Insult_Other` | **Medium** | **High** (0.925) | Likely model error | Epadiya jathi padam. Ponnu padama edungada. India vallarasu agidun. Pogada nigalun unga jathi padam. Anda para |
| 6 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Untargetede` | **Low** | **None** (0.915) | Likely model error | R U Verjin...? Semma Mass Question |
| 7 | `TweetEval_OLID` (English) | `offensive (1)+mild` | **Low** | **None** (0.915) | Likely label/mapping ambiguity | she is not a Republican... by any means.... |
| 8 | `TweetEval_OLID` (English) | `offensive (1)+targeted` | **Medium** | **None** (0.910) | Likely label/mapping ambiguity | Far left Antifa just a bunch of bullies who get brave when in a mob confronting a few seems everyone is a nazi |
| 9 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote>=1` | **Medium** | **High** (0.907) | Likely model error | u call me dumb but u speak on shit u don't know nothing about yea look who's fucking talking retard |
| 10 | `TweetEval_OLID` (English) | `offensive (1)+mild` | **Low** | **None** (0.900) | Likely label/mapping ambiguity | The one where democrats have controlled major cities for so long they’ve bankrupted them and left the minority |
| 11 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote>=1` | **Medium** | **Low** (0.895) | Likely model error | This is EXACTLY why I don't tell this bitch SHIT ! |
| 12 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.889) | Likely label/mapping ambiguity | A burning issue at the moment 😂… |
| 13 | `TweetEval_OLID` (English) | `offensive (1)+mild` | **Low** | **None** (0.883) | Likely label/mapping ambiguity | wow Jr. you are not very bright are you. |
| 14 | `TweetEval_OLID` (English) | `offensive (1)+targeted` | **Medium** | **None** (0.883) | Likely label/mapping ambiguity | Using that thought/conspiracy then it would be safe to argue that the liberals have concocted this and are sta |
| 15 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.865) | Likely label/mapping ambiguity | Evryone watch Kashmir files movie excellent it is |
| 16 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.855) | Likely label/mapping ambiguity | Thanks for support Sri Lanka but don<sq>t come Sri Lanka there is nothing !!! |
| 17 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Targeted_Insult_Individual` | **Medium** | **Low** (0.850) | Likely model error | Enaku mattum than lingaa maari ithu agidumo nu thonutha |
| 18 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.846) | Likely label/mapping ambiguity | Great speech super |
| 19 | `MACD_Tamil` (Mixed) | `abusive (0)` | **Low** | **High** (0.828) | Likely model error | 1vs1அம்பளழைன வாடா புண்ஞட |
| 20 | `TweetEval_OLID` (English) | `offensive (1)+mild` | **Low** | **None** (0.820) | Likely label/mapping ambiguity | How about your outrage over this? Do something so you can be credible instead of being perceived as demagogues |
| 21 | `TweetEval_OLID` (English) | `offensive (1)+mild` | **Low** | **None** (0.820) | Likely label/mapping ambiguity | Why don't you say he knew those emails were approved to be released. He knew he could release them. His grand  |
| 22 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.817) | Likely label/mapping ambiguity | Antha Cute voice ku na adime…😊😊😊 |
| 23 | `TweetEval_HatEval` (English) | `hate (1)` | **Medium** | **Low** (0.814) | Likely label/mapping ambiguity | Control, I own your ass now bitch |
| 24 | `TweetEval_HatEval` (English) | `hate (1)` | **Medium** | **None** (0.810) | Likely label/mapping ambiguity | I can't believe just what a poor state those roads in the pictures are in and why council has allowed so much  |
| 25 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Untargetede` | **Low** | **None** (0.805) | Likely model error | Vj sethupathi Anna mass .bgm kola massssssss |
| 26 | `TweetEval_HatEval` (English) | `hate (1)` | **Medium** | **Low** (0.803) | Likely label/mapping ambiguity | YES YOU DO GO TO BED HOE |
| 27 | `TweetEval_HatEval` (English) | `hate (1)` | **Medium** | **None** (0.802) | Likely label/mapping ambiguity | Germany now worried that the surge of African migrants (aka invaders) welcomed to Spain by new Socialist gover |
| 28 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Untargetede` | **Low** | **None** (0.797) | Likely model error | Dheventhiran history Tamil Nadu la people nalla parunga nanga kashtapattatha |
| 29 | `Tamil_Hate_Speech` (Mixed) | `hate/abusive (1)` | **Low** | **High** (0.794) | Likely model error | Podi thavideya punda |
| 30 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Untargetede` | **Low** | **None** (0.784) | Likely model error | Are you virgin Thala!!!!! |
| 31 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Targeted_Insult_Individual` | **Medium** | **None** (0.782) | Likely model error | Vijay ah pathu sirikaraiyaaaaaaa...Avoid that bro plzzzzzz... |
| 32 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Targeted_Insult_Group` | **Medium** | **Low** (0.782) | Likely model error | Enna da trailer sollittu 4nimisam poduringa |
| 33 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote==0` | **Low** | **High** (0.779) | Likely model error | whatchu doin today nig? |
| 34 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote>=1` | **Medium** | **Low** (0.767) | Likely model error | Nikko a gay bitch |
| 35 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.754) | Likely label/mapping ambiguity | Spot kadharals pen puluthi 🥱🥱😂😂😂 |
| 36 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.750) | Likely label/mapping ambiguity | i think you Ltte? |
| 37 | `Tamil_Hate_Speech` (Mixed) | `hate/abusive (1)` | **Low** | **None** (0.747) | Likely label/mapping ambiguity | ஓரினச்சேர்க்கை இயற்கை க்கு விரோதமானது, அருவருப்பானது.; 🌟 Yes னு சொல்ற ஆள் LIKE ஐ அழுத்துங்க பார்ப்போம். |
| 38 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Untargetede` | **Low** | **High** (0.734) | Likely model error | Aday telugu paiyangala unga bahubali record ah thookitu odunga 2.o comming....... |
| 39 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote>=1` | **Medium** | **Low** (0.733) | Likely model error | I already know Wilson gone hoe later on let me gone get my ammo |
| 40 | `Tamil_Hate_Speech` (Tamil-Script) | `hate/abusive (1)` | **Low** | **None** (0.733) | Likely label/mapping ambiguity | முறை தவறிய பாலுணர்வு இன்பம் காதலா..? இவர்களுடைய பெற்றோர்கள் இந்த வழியில் சென்றிருந்தால் இவர்கள் பிறந்திருக்க ம |
| 41 | `OffensEval_Dravidian_TA` (Tamil-Script) | `Offensive_Targeted_Insult_Group` | **Medium** | **None** (0.727) | Likely model error | மகிழ்ச்சி. . வாழ்த்துக்கள் படம் மிகப் பெரிய அளவில் வெற்றி பெறும். கடைசி வசனம் அருமை. இன்னும் 16 வருடம் போனாலும |
| 42 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote==0` | **Low** | **Medium** (0.727) | Likely model error | I'm sorry ya woman shouldn't be helping you out financially unless that's ya wife these hoes dumb |
| 43 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote==0` | **Low** | **Medium** (0.726) | Likely model error | Or get they nails done Same hoes brag about niggas they fw got money but can't even get him to fill their tank |
| 44 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.725) | Likely label/mapping ambiguity | All are good actors no one doing proper job basterds |
| 45 | `Tamil_Hate_Speech` (Mixed) | `hate/abusive (1)` | **Low** | **None** (0.724) | Likely label/mapping ambiguity | Vijay Kumar நான் ஆம்பள அதனால தான் அவர்கள் இயற்கைக்கு மாறானவர்கள் |
| 46 | `Tamil_Hate_Speech` (English) | `hate/abusive (1)` | **Low** | **None** (0.716) | Likely label/mapping ambiguity | well said ,same month. |
| 47 | `MACD_Tamil` (Tamil-Script) | `abusive (0)` | **Low** | **None** (0.714) | Likely label/mapping ambiguity | ஒரு ப்பூலும் இல்ல தம்பி |
| 48 | `OffensEval_Dravidian_TA` (Mixed) | `Offensive_Untargetede` | **Low** | **None** (0.706) | Likely model error | Namakku thevaiyanatha adichu vanganu,,, semma semma semma |
| 49 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote==0` | **Low** | **High** (0.705) | Likely model error | ill fight you ! Ya big daft cunt . |
| 50 | `Davidson_HS_Off` (English) | `offensive (1)+hate_vote==0` | **Low** | **Medium** (0.702) | Likely model error | That nigga talkin like a hoe Tell that bitch nigga speak up |