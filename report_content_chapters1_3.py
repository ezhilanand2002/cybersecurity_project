# -*- coding: utf-8 -*-
"""Content module containing Chapter 1, Chapter 2, and Chapter 3 for the Final Project Report."""

CHAPTER_1_TITLE = "INTRODUCTION"
CHAPTER_1_SECTIONS = [
    {
        "type": "h2",
        "num": "1.1",
        "title": "BACKGROUND OF THE PROJECT",
        "content": [
            (
                "Over the past two decades, the global communication paradigm has undergone an unprecedented transformation, "
                "driven by the ubiquitous adoption of social networking platforms, online gaming communities, interactive microblogging forums, "
                "and digital instant messaging ecosystems. Platforms such as X (formerly Twitter), Instagram, Facebook, Reddit, and WhatsApp "
                "have democratized information dissemination and facilitated real-time interpersonal interaction across geographical boundaries. "
                "However, this unprecedented digital hyper-connectivity has simultaneously exacerbated pervasive social vulnerabilities, "
                "foremost among which is the alarming escalation of cyberbullying, hate speech, digital harassment, and targeted psychological aggression. "
                "Cyberbullying is formally defined by behavioral sociologists and computational linguists as the willful, repetitive infliction of harm, "
                "intimidation, humiliation, or social alienation targeted at vulnerable individuals using electronic communication channels."
            ),
            (
                "Unlike conventional physical bullying, which is typically constrained by physical presence, temporal boundaries, and local authority oversight, "
                "cyberbullying operates in an environment characterized by pervasive reach, viral dissemination velocity, perceived anonymity, and permanent digital archiving. "
                "Victims of persistent digital abuse frequently suffer severe, enduring psychological trauma, including clinical depression, social withdrawal, "
                "chronic anxiety, low self-esteem, self-harm ideation, and, in tragic instances, suicide. According to recent cross-national empirical surveys "
                "conducted by international adolescent health organizations, over 40% of connected adolescents and young adults have experienced at least one form "
                "of severe online victimization. Furthermore, modern threat actors, malicious trolls, and illicit syndicates increasingly leverage the cover of "
                "social networks to conduct multi-stage social engineering campaigns, credential harvesting, extortion, and targeted financial fraud."
            )
        ],
        "subsections": [
            {
                "num": "1.1.1",
                "title": "Evolution of Social Media Communication and Cyber Threats",
                "content": [
                    (
                        "The nature of online abuse has evolved rapidly from crude profanities to sophisticated, multi-faceted attacks. "
                        "Initial moderation strategies in early digital forums relied heavily on static profanity blocklists and keyword-matching filters. "
                        "These rudimentary mechanisms quickly proved obsolete as perpetrators actively circumvented lexical filters through intentional "
                        "phonetic obfuscations, alphanumeric character substitutions ('leet-code'), whitespace manipulation, and evasive wordplay. "
                        "Concurrently, contemporary cyber threats on social networks have merged traditional cyberbullying with malicious cybersecurity exploits. "
                        "Perpetrators exploit social engineering tactics, fabricating urgent crises ('account block aagum', 'verify your account immediately') "
                        "to coerce victims into divulging sensitive credentials (OTPs, PINs, passwords) or clicking deceptive phishing hyperlinks."
                    ),
                    (
                        "Consequently, modern digital content moderation can no longer afford to operate as a simple binary filter that merely labels text "
                        "as either clean or abusive. Digital safety frameworks require holistic threat perception capabilities capable of contextual intent "
                        "analysis, evaluating message risk severity, detecting embedded URL indicators, and analyzing communication dynamics in real time."
                    )
                ]
            },
            {
                "num": "1.1.2",
                "title": "Linguistic Complexity in Code-Mixed (Tanglish) and Obfuscated Text",
                "content": [
                    (
                        "A critical yet severely under-researched dimension of digital social media communication within linguistic pluralities—particularly "
                        "in the South Asian and Indian subcontinent context—is the pervasive phenomenon of code-mixing and code-switching. In multilingual regions "
                        "such as Tamil Nadu, users seldom communicate purely in standardized formal English or purely in native Tamil script. Instead, conversational "
                        "exchanges predominantly occur in 'Tanglish'—the phonetic transcription of Tamil words using Roman/Latin script, blended seamlessly with English phrases."
                    ),
                    (
                        "Tanglish poses immense computational challenges to conventional Natural Language Processing (NLP) models. Because Tanglish lacks standardized "
                        "lexical grammar and orthographic consensus, a single word exhibits numerous spelling variations based on personal typing habits (e.g., 'eppadi', "
                        "'epdi', 'epdii'; 'anuppu', 'anupu', 'anupunga'). Furthermore, code-mixed sentences combine morphological roots across syntactic boundaries "
                        "(e.g., 'send pannu', 'verify panna OTP sollunga', 'account block aagum'). Standard off-the-shelf NLP tokenizers and monolingual transformer "
                        "models trained solely on formal English corpora fail completely when parsing such code-mixed sequences. Developing automated moderation tools "
                        "that incorporate robust text normalization, slang mapping, and phonetic resilience for code-mixed English and Tanglish is therefore an urgent societal necessity."
                    )
                ]
            }
        ]
    },
    {
        "type": "h2",
        "num": "1.2",
        "title": "PROBLEM STATEMENT",
        "content": [
            (
                "The exponential volume and velocity of user-generated content across social networking platforms render manual human moderation profoundly "
                "ineffective, cost-prohibitive, and mentally exhausting for content review personnel. Existing automated text-classification systems suffer from "
                "several critical architectural deficiencies that impede their practical deployment in production environments:"
            )
        ],
        "bullets": [
            ("Binary Coarseness", "Most contemporary state-of-the-art models classify content strictly into binary categories (Bullying vs. Non-Bullying). They fail to grade the severity of harassment into granular tiers (e.g., None, Low, Medium, High), leaving moderation teams without a prioritized queue to triage imminent threats."),
            ("Monolingual English Limitation", "Existing cyberbullying datasets and deployed classifiers are almost exclusively trained on standard English text. They are incapable of understanding code-mixed vernaculars such as Tanglish (Tamil in Roman script) and fail to handle regional socio-linguistic nuances."),
            ("Vulnerability to Obfuscation", "Conventional text classifiers break down when malicious actors employ leet-code substitutions ('cl1ck n0w', 'p@ssw0rd'), character elongation ('urgenttt', 'clickkk'), and phonetic permutations."),
            ("Severe False Positives in Educational Contexts", "Keyword-centric classifiers frequently misinterpret benign cybersecurity awareness discussions ('Never share your OTP with anyone', 'How does phishing work?') as active malicious attacks because threat keywords are detected in isolation from syntactic intent."),
            ("Computational Heaviness vs. Latency", "Massive pre-trained deep learning ensembles often demand prohibitive compute resources and introduce high inference latencies (hundreds of milliseconds), rendering them unsuitable for real-time edge filtering or rapid microservice architectures.")
        ]
    },
    {
        "type": "h2",
        "num": "1.3",
        "title": "OBJECTIVES OF THE PROJECT",
        "content": [
            (
                "The overarching goal of this project is to conceptualize, design, implement, benchmark, and deploy a robust, interpretable, "
                "and production-ready Real-Time Cyberbullying Detection and Severity Classification Framework tailored for modern social networking platforms. "
                "The primary engineering and research objectives are delineated as follows:"
            )
        ],
        "bullets": [
            ("Comprehensive Data Preparation", "To collect, curate, clean, and validate balanced linguistic corpora comprising social media interactions, including standardized cyberbullying benchmarks and authentic English, Tanglish, and code-mixed threat vocabularies."),
            ("Multi-Stage NLP Text Normalization Pipeline", "To architect an intelligent text preprocessing engine featuring Unicode NFKD normalization, leet-code decryption, character de-duplication, negation-preserving stopword filtering, and canonical Tanglish root mapping."),
            ("Statistical and Contextual Feature Engineering", "To implement and contrast sublinear TF-IDF n-gram vectorization (unigrams and bigrams), dense word embeddings, and contextual transformer token representations."),
            ("Multi-Class Model Development & Benchmarking", "To train and rigorously evaluate a suite of machine learning classifiers (class-weighted Logistic Regression, Linear Support Vector Machines, Random Forest), deep sequence architectures (BiLSTM), and fine-tuned transformer models (DistilBERT)."),
            ("Granular Four-Level Severity Classification", "To formulate and calibrate a mathematical risk-scoring mechanism mapping textual indicators, intent signals, and URL threat parameters to four distinct severity tiers: None, Low, Medium, and High (Critical)."),
            ("Context-Aware Intent & URL Threat Analysis", "To incorporate fuzzy Levenshtein distance token matching, safe-exemption heuristics to eliminate false positives in educational discussions, and multi-factor URL vulnerability scanning (HTTP, IP hosts, shorteners, punycode)."),
            ("Explainable AI (XAI) Integration", "To embed Local Interpretable Model-agnostic Explanations (LIME) providing word-level contribution weights and interactive HTML color-coded attribution for operational transparency."),
            ("Full-Stack Real-Time System Deployment", "To deliver a high-throughput, low-latency RESTful API via FastAPI (sub-5ms response time) paired with an intuitive, responsive React.js + Tailwind CSS Security Operations Center (SOC) dashboard.")
        ]
    },
    {
        "type": "h2",
        "num": "1.4",
        "title": "SCOPE OF THE PROJECT",
        "content": [
            (
                "The scope of this project encompasses the design, experimental evaluation, and operational implementation of an automated NLP-driven text moderation framework. "
                "Specifically, the functional boundaries of the system include:"
            )
        ],
        "bullets": [
            ("Linguistic Scope", "Direct computational support for English, Tanglish (Tamil transcribed into Latin characters), and code-mixed English+Tanglish conversational text."),
            ("Input Modality Scope", "The current phase focuses on textual messages, chat transcripts, social media comments, and embedded hyperlink structures. Computer vision analysis of standalone image and video files is designated for subsequent project phases."),
            ("Classification Scope", "Dual-engine architecture capable of both binary cyberbullying classification with probabilistic confidence scores and multi-category cybersecurity threat tagging (Credential Theft, Financial Fraud, Phishing, Malware, Urgency Manipulation, Social Engineering)."),
            ("Architectural Scope", "A decoupled, microservice-ready system architecture featuring an asynchronous FastAPI RESTful backend, SQLite/MySQL persistence with connection pooling, and a component-driven React 18 single-page application."),
            ("Operational Scope", "Engineered as an intelligent decision-support system to empower and accelerate human content moderators, not to entirely replace human judgment or legal compliance protocols.")
        ]
    },
    {
        "type": "h2",
        "num": "1.5",
        "title": "OVERVIEW OF THE PROPOSED SOLUTION",
        "content": [
            (
                "The proposed framework addresses the highlighted research gaps through a synergistic fusion of statistical machine learning, "
                "contextual deep learning, and rule-augmented threat intelligence. At the entry point, raw textual inputs undergo rigorous normalization "
                "through custom regular expression filters and phonetic dictionary lookup tables that map colloquial Tanglish variations to unified root stems. "
                "Simultaneously, an integrated language detector categorizes the incoming message as English, Tanglish, or Mixed."
            ),
            (
                "For cyberbullying analysis, text is tokenized and transformed into TF-IDF unigram and bigram representations, feeding into a class-weighted "
                "Logistic Regression classifier and fine-tuned DistilBERT transformer. The model predicts the probability of bullying and produces a LIME-based "
                "token attribution heatmap highlighting abusive words in red and neutral/supportive words in green. Concurrently, a V2 Threat Engine inspects "
                "the message for social engineering patterns, urgent credential requests, and suspicious URL indicators (such as raw IP address domains or bit.ly shorteners). "
                "A calibrated weighting algorithm synthesizes these multi-source signals into a composite Risk Score (0 to 100), assigning an actionable severity category "
                "(None, Low, Medium, High). All predictions, clean texts, metadata, and moderator review decisions are permanently archived in a relational database, "
                "enabling continuous model auditing and dynamic rule adaptation without server downtime."
            )
        ]
    },
    {
        "type": "h2",
        "num": "1.6",
        "title": "ORGANIZATION OF THE REPORT",
        "content": [
            (
                "The remainder of this report is systematically structured into seven cohesive chapters and supplementary sections as follows:"
            )
        ],
        "bullets": [
            ("Chapter 2 – Literature Review", "Presents an exhaustive review of 25 contemporary research papers spanning thread dynamics, sentiment integration, multimodal models, transformers, and regional language cyberbullying systems, culminating in a consolidated comparative table, research gap analysis, and justification."),
            ("Chapter 3 – Proposed Methodology", "Elaborates on the theoretical principles, requirements analysis, dataset characteristics, text preprocessing pipeline, feature engineering, classification algorithms, severity scoring formulas, and explainability mechanisms."),
            ("Chapter 4 – System Design", "Details the multi-tier architectural design, module interfaces, dataflow diagrams (DFDs), sequence interactions, relational database schemas, and user interface specifications."),
            ("Chapter 5 – System Implementation", "Outlines the experimental setup, software dependencies, algorithm implementations, API gateway routes, frontend dashboard components, and practical engineering challenges resolved."),
            ("Chapter 6 – Results and Discussion", "Provides quantitative performance benchmarks, class-wise severity metrics, confusion matrices, latency execution profiling, qualitative explainability case studies, and comparative discussions."),
            ("Chapter 7 – Conclusion", "Summarizes the key findings, engineering contributions, and delineates prospective enhancements including multimodal vision-language models and federated moderation."),
            ("Supplementary Sections", "Includes List of Publications, Complete IEEE References [1]–[25], and Appendix 1 detailing REST API schemas and configuration artifacts.")
        ]
    }
]

print("Chapter 1 loaded.")

# =====================================================================
# CHAPTER 2: LITERATURE REVIEW
# =====================================================================

LITERATURE_TABLE_2_1_DATA = [
    ["[1]", "Alfurayj et al. (2026)", "CYBY24 and Step-Wise Model for Thread-Based Detection", "BERT for bystander role, BiLSTM for severity; zero-shot LLMs", "Weighted recall ~92%; bystander roles improve prediction", "Single platform; costly thread annotation"],
    ["[2]", "Almufareh et al. (2025)", "Integrating Sentiment Analysis with Machine Learning", "Sentiment polarity; LR, RF, GB, Extra Trees; SMOTE", "Extra Trees 95.38% accuracy, F1 0.95 (47,692 tweets)", "Sarcasm unaddressed; no conversational context"],
    ["[3]", "Sachin & Kagi (2025)", "Cyberbullying Detection Using Machine Learning", "TF-IDF; SVM, LR, RF, Gradient Boosting; Streamlit app", "Gradient Boosting 94.18% accuracy", "Thin dataset description; binary task only"],
    ["[4]", "Gupta et al. (2025)", "Cross-Platform Cyberbullying User Matching (CPCD-Alg)", "BERT/LSTM text, behavior, network centrality", "LSTM 98% on one platform; 60% across platforms", "Synthetic data; user privacy constraints"],
    ["[5]", "Al-Harigy et al. (2025)", "Fine-Tuned Contrastive SSL for Data Augmentation", "SimCSE, NLI sentence pairs, label propagation, BERT+BiLSTM", "Macro F1 0.9231 on OLID benchmark", "Computationally heavy; needs more languages"],
    ["[6]", "Al-Khasawneh et al. (2024)", "Multi-Modal Cyberbullying Detection (MMCD)", "Hierarchical attention; text, image, temporal cues, LIWC", "92.1% accuracy, 86.40% F-measure on Twitter", "Needs aligned multimodal data; high compute cost"],
    ["[7]", "Alrowais et al. (2024)", "RoBERTaNET with GloVe Features for Cyberbullying", "RoBERTa transformer combined with GloVe embedding vectors", "95% accuracy, 96% F1; 5-fold mean 95.07%", "Complex pipeline; English only; no severity grading"],
    ["[8]", "Obaida et al. (2024)", "Deep Learning Algorithms across Social Platforms", "LSTM with ReLU activation on Twitter, Instagram, Facebook", "Accuracies: 96.64% (TW), 94.49% (IG), 91.26% (FB)", "Class imbalance; hate/offensive speech overlap"],
    ["[9]", "Umer et al. (2024)", "PCA Extracted GloVe Features and RoBERTaNet with LIME", "PCA-reduced GloVe features + RoBERTa; LIME explanations", "0.98 accuracy and recall; 0.97 precision and F1", "English only; high architectural complexity"],
    ["[10]", "Alotaibi & Al-Samawi (2025)", "Machine Learning-Based Hybrid Framework (SVM+LSTM)", "TF-IDF features; hybrid LSTM + SVM on Twitter dataset", "LSTM 99% accuracy, SVM 97% accuracy", "Low minority-class recall; heavy training cost"],
    ["[11]", "Perera & Fernando (2024)", "Supervised Machine Learning with Thematic Categories", "TF-IDF, n-grams, sentiment, profanity; SVM, NB, LR", "SVM 75.5%, LR 74.15%, Naive Bayes 72.81%", "Strict spelling required; small labelled set"],
    ["[12]", "Alfurayj et al. (2024)", "Chained Deep Learning Model with Bystander Dynamics", "Fine-tuned BERT for bystander roles + LSTM classifier chain", "F1 89%; incorporating bystander roles gained 25.35%", "Error propagation across stages; single platform"],
    ["[13]", "Alqahtani & Ilyas (2024)", "Machine Learning Ensemble Model (Stacking)", "Stacking ensemble (DT, RF, LSVC, LR, KNN); Cyber-Troll data", "Stacking classifier reached 94.00% accuracy", "Binary classification only; class imbalance"],
    ["[14]", "Samee et al. (2023)", "Federated Learning Fusion with Emotional Features", "8 emotional features + federated BERT, CNN, DNN, LSTM", "Federated BERT reached ~92% accuracy", "Communication overhead; deployment unvalidated"],
    ["[15]", "Saha et al. (2023)", "Bengali Cyberbullying Detection in Social Media", "TF-IDF with ML; pre-trained Bangla BERT fine-tuning", "SVM 79%; Bangla BERT reached 90% (AUC 0.96)", "Language-specific; code-mixing unaddressed"],
    ["[16]", "Pawar & Raje (2019)", "Multilingual Cyberbullying Detection (Hindi & Marathi)", "TF-IDF; Multinomial NB, Logistic Regression, SGD", "Accuracy up to 97%, F1 up to 96%; LR outperformed others", "Limited dataset coverage; code-mixing unsolved"],
    ["[17]", "Teng & Varathan (2023)", "Comparison between ML and Transfer Learning", "Toxicity, LIWC features; LR vs DistilBERT, ELECTRA", "LR F-score 64.8% vs DistilBERT F-score 72.42%", "Complex feature extraction; domain dependency"],
    ["[18]", "Murshed et al. (2022)", "DEA-RNN: Hybrid DL with Dolphin Echolocation", "Elman RNN tuned via Dolphin Echolocation Algorithm", "Scenario 3: 90.45% accuracy, 89.25% F1-score", "Specific to Twitter; evolving slang unaddressed"],
    ["[19]", "Roy & Mali (2022)", "Image-Based Cyberbullying via Deep Transfer Learning", "2D CNN compared against VGG16 and InceptionV3", "InceptionV3 89%, VGG16 86% accuracy", "Small image dataset; textual content excluded"],
    ["[20]", "Mahmud et al. (2022)", "Deep Analysis of Textual Features Using ML Models", "LightGBM, XGBoost, LR, RF, AdaBoost on 47k tweets", "LightGBM achieved 85.5% accuracy, 84.49% F1", "Text-only; Random Forest exhibited overfitting"],
    ["[21]", "Elsafoury et al. (2021)", "Automated Cyberbullying Survey (Timeline & Pipeline)", "Critical pipeline review; BERT vs slang-based embeddings", "Slang embeddings improved deep learning models", "Identifies dataset scarcity, imbalance, and bias"],
    ["[22]", "Al-Hashedi et al. (2023)", "Cyberbullying Detection Based on Emotion Dynamics", "Emotion Detection Model (Anger, Fear, Guilt) + BERT", "Adding emotion features improved recall by 0.5–0.6", "Emotion lexicons fail to transfer across cultures"],
    ["[23]", "Emmery et al. (2021)", "Limitations on Evaluation, Reproducibility & Scarcity", "Cross-domain evaluation across multiple corpora; BiLSTM, SVM", "Models lose 15–30% F1 when evaluated cross-domain", "Demonstrates lack of benchmark reproducibility"],
    ["[24]", "Ptaszyński et al. (2018)", "Samurai Detection System & Formspring Re-annotation", "Gold-standard re-annotation of Formspring; Samurai system", "Coherent annotation enabled high precision & recall", "Evaluation limited to Formspring QA platform"],
    ["[25]", "Talpur & O'Sullivan (2020)", "Cyberbullying Severity Detection via Machine Learning", "PMI features + embeddings + SMOTE; SVM, RF, Naive Bayes", "Four-level severity: 91.15% accuracy, kappa 0.711", "Tweet text only; severity classes highly imbalanced"]
]

LITERATURE_TABLE_2_2_DATA = [
    ["Classical Machine Learning", "[2], [3], [11], [13], [15], [16], [20], [25]", "TF-IDF, n-grams, sentiment; SVM, LR, RF, GB, NB, Ensembles", "Computationally lightweight and fast; accuracies range from 75% to 95% depending on dataset quality."],
    ["Deep Learning Architectures", "[8], [10], [18]", "LSTM, BiLSTM, Hybrid SVM+LSTM, Elman RNN with Dolphin Echolocation", "Captures non-linear dependencies; requires extensive training corpora; primarily tested on Twitter."],
    ["Transformers & Transfer Learning", "[5], [7], [9], [17], [21], [22]", "BERT, RoBERTa, DistilBERT, SimCSE, GloVe, Emotion Features", "Consistently yields highest classification metrics (F1 > 95%); computationally demanding."],
    ["Context, Roles & Severity", "[1], [12], [25]", "Bystander roles (defenders, instigators), classifier chains, severity tiers", "Essential for operational triage; requires specialized multi-class or multi-stage annotations."],
    ["Multimodal & Privacy-Preserving", "[4], [6], [14], [19]", "Federated learning, computer vision (CNN, VGG16), user network graphs", "Extends detection beyond text; requires heavy infrastructure, data alignment, and privacy guarantees."],
    ["Multilingual & Evaluation Benchmarks", "[5], [15], [16], [21], [23], [24]", "Re-annotation, cross-domain tests, Bengali, Hindi, Marathi, reproducibility", "Reveals severe drop (15–30%) across domains; underscores the critical need for robust preprocessing."]
]

LITERATURE_TABLE_2_3_DATA = [
    ["G1", "Lack of Severity Classification: Only [1], [12], and [25] model severity; vast majority treat detection as a coarse binary problem.", "Implements a calibrated four-level severity framework (None, Low, Medium, High) mapped to a 0–100 risk score, enabling prioritized moderation."],
    ["G2", "Narrow Language Coverage: Research is dominated by English; regional Indian studies cover Bengali [15] and Hindi/Marathi [16]; Tanglish is completely unaddressed.", "Engineers native support for English, Tanglish (Tamil in Roman script), and code-mixed sentences via specialized normalization dictionaries."],
    ["G3", "Severe Class Imbalance: Minority severity classes (Medium, High) suffer poor recall across existing benchmarks [10], [13], [25].", "Integrates class-weighted loss optimization (w0, w1) in both Logistic Regression and DistilBERT, evaluating performance with class-wise F1 and confusion matrices."],
    ["G4", "Vulnerability to Slang, Sarcasm & Obfuscation: Leet-code, character elongation, and informal slang severely degrade classifier reliability [2], [11], [18], [21].", "Architects regex-based leet-code decryption, character de-duplication, and fuzzy Levenshtein distance matching to achieve robust noise immunity."],
    ["G5", "Inconsistent Evaluation & Reproducibility: Severe performance degradation (15–30% F1 drop) in cross-domain settings [21], [23].", "Establishes a fixed, leak-free pipeline where vectorizers and encoders are fitted exclusively on training splits, with standardized multi-metric evaluation."],
    ["G6", "Architectural Complexity & Absence of Tools: Transformer ensembles are computationally heavy and lack practical reviewer interfaces [4], [5], [14], [17].", "Delivers an ultra-fast FastAPI REST API (sub-5ms latency) paired with a responsive React.js SOC dashboard and LIME token attribution."]
]

CHAPTER_2_TEXT = {
    "intro": (
        "Automated cyberbullying detection has emerged as a vital frontier in computational linguistics and social computing. "
        "Over the past decade, research methodologies have transitioned progressively from rudimentary dictionary-based heuristics "
        "and rule-based pattern matching to advanced statistical machine learning, deep neural sequence networks, and pre-trained "
        "contextual transformer architectures. To establish a rigorous theoretical and empirical foundation for the proposed framework, "
        "twenty-five seminal and peer-reviewed research papers published between 2018 and 2026 were critically analyzed. "
        "This chapter synthesizes existing literature across six thematic domains, presents a detailed comparative analysis, "
        "articulates the identified research gaps, and establishes the academic justification for the proposed system."
    ),
    "subsections": [
        (
            "2.1.1\tProgression from Heuristics to Machine Learning and Transformers",
            (
                "Initial academic endeavors in digital harassment detection predominantly utilized lexical matching against pre-compiled lists "
                "of profane, abusive, or threatening terms. While computationally instantaneous, these approaches suffered from crippling false negative rates "
                "caused by simple spelling variations and high false positive rates in conversational or quoted text. The advent of supervised machine learning "
                "introduced statistical representations, notably Bag-of-Words (BoW) and Term Frequency - Inverse Document Frequency (TF-IDF), coupled with "
                "classifiers such as Support Vector Machines, Naive Bayes, and Logistic Regression. In recent years, pre-trained language representations—specifically "
                "BERT, RoBERTa, and DistilBERT—have revolutionized the field by capturing bi-directional semantic context and polysemy. However, existing literature "
                "reveals that higher model complexity often compromises operational throughput, and models trained exclusively on formal text degrade drastically "
                "when confronted with informal, slang-laden, and code-mixed social media discourses."
            )
        ),
        (
            "2.2.1\tThread-Based Context and Bystander Dynamics",
            (
                "A significant breakthrough in understanding social media harassment was demonstrated by Alfurayj et al. [1], [12]. In their 2026 study introducing "
                "the CYBY24 dataset, the authors argued that evaluating isolated messages in vacuum fails to capture the true gravity of an incident. By capturing "
                "full conversation threads and classifying the dynamic roles of bystanders (defenders, instigators, passive onlookers) using a chained BERT + BiLSTM "
                "architecture, the authors demonstrated that annotators modified their severity judgments in over 60% of cases upon seeing conversational context. "
                "Incorporating bystander role features yielded a 25.35% improvement in F1-score. However, thread-level data collection introduces severe privacy concerns, "
                "high annotation latency, and multi-stage error propagation, reinforcing the project's strategy to perform rigorous single-message content screening."
            )
        ),
        (
            "2.2.2\tSentiment Integration and Classical Machine Learning Classifiers",
            (
                "The correlation between emotional sentiment polarity and cyberbullying was investigated by Almufareh et al. [2]. By integrating VADER and TextBlob "
                "sentiment polarities with classical machine learning classifiers on a 47,692-tweet benchmark, the authors showed that Extra Trees (95.38%) and Logistic "
                "Regression (~95%) achieved near-parity with heavy deep learning models. Similar findings were reported by Sachin & Kagi [3] and Alqahtani & Ilyas [13], "
                "where Gradient Boosting (94.18%) and stacking ensembles proved that well-engineered TF-IDF features provide exceptional baselines. Perera & Fernando [11] "
                "further expanded this by categorizing bullying across thematic dimensions (racism, appearance, politics), though their system was constrained by a requirement "
                "for correctly spelled English words. Mahmud et al. [20] analyzed feature importances across 47,000 tweets, cautioning that complex tree ensembles like Random "
                "Forest frequently exhibit high training accuracy (~96.2%) but suffer from test-set overfitting."
            )
        ),
        (
            "2.2.3\tCross-Platform User Profiling and Multimodal Detection Frameworks",
            (
                "Perpetrators frequently migrate across social platforms and alter handles to evade detection. Gupta et al. [4] designed the Cross-Platform Cyberbullying "
                "Detection Algorithm (CPCD-Alg), integrating linguistic text features with user behavioral metrics (posting frequency, sentiment trajectories) and network "
                "centrality graph measures. While single-platform LSTM text detection attained 98% accuracy, cross-platform entity matching dropped to 60%, exposing the extreme "
                "difficulty of cross-network identification. In parallel, Al-Khasawneh et al. [6] and Roy & Mali [19] investigated multimodal cyberbullying involving images and text. "
                "Al-Khasawneh et al. deployed Hierarchical Attention Networks combining LIWC psycholinguistic cues, image embeddings, and temporal session features to achieve 92.1% "
                "accuracy on Twitter. Roy & Mali benchmarked transfer learning architectures (InceptionV3 at 89% and VGG16 at 86%) for image-based abuse. Both studies affirmed that "
                "while multimodal data enriches context, it incurs substantial computational overhead and data alignment barriers, justifying our focused NLP optimization."
            )
        ),
        (
            "2.2.4\tTransformer Architectures, Deep Transfer Learning, and Explainability",
            (
                "Transformer models have established benchmark ceilings across cyberbullying datasets. Alrowais et al. [7] engineered RoBERTaNET, fusing pre-trained RoBERTa with "
                "GloVe embeddings to achieve 95.07% five-fold cross-validated accuracy. Umer et al. [9] advanced this framework by utilizing Principal Component Analysis (PCA) "
                "to compress GloVe features before transformer ingestion, achieving a 0.98 accuracy score and coupling predictions with LIME explanations. Alotaibi & Al-Samawi [10] "
                "combined LSTM sequence memories with linear SVM decision boundaries, reaching 99% accuracy on Twitter data while noting persistent weaknesses on rare minority classes. "
                "Teng & Varathan [17] conducted a comprehensive empirical comparison between feature-based classifiers and transfer learning, finding that DistilBERT (72.42% F1) "
                "substantially outperformed classical Logistic Regression (64.8%), though Logistic Regression trained in a fraction of the time and scaled efficiently across high-dimensional "
                "feature spaces. Murshed et al. [18] tackled hyperparameter instability in RNNs by introducing DEA-RNN, using the Dolphin Echolocation Algorithm to achieve 90.45% accuracy."
            )
        ),
        (
            "2.2.5\tMultilingual and Regional Indic Language Cyberbullying Detection",
            (
                "A pronounced void exists in automated detection for non-English and low-resource languages. Saha et al. [15] developed a cyberbullying detection framework for Bengali "
                "Facebook comments, comparing TF-IDF classifiers with a fine-tuned Bangla-BERT model (90% accuracy, AUC 0.96). Pawar & Raje [16] pioneered multilingual detection for "
                "Hindi and Marathi, establishing that Logistic Regression combined with n-gram features outperformed Naive Bayes and SGD, achieving accuracies up to 97%. Crucially, "
                "both research groups noted that code-mixed text (mixing Latin script phonetics with regional dialects) remained completely unaddressed. Given that millions of users across "
                "Tamil Nadu actively communicate in Tanglish, the absence of Tanglish research in current literature represents a vital gap that this project directly resolves."
            )
        ),
        (
            "2.2.6\tCyberbullying Severity Classification and Evaluation Limitations",
            (
                "The transition from coarse binary detection to multi-level severity classification was pioneered by Talpur & O'Sullivan [25]. Utilizing Pointwise Mutual Information (PMI) "
                "semantic orientation and SMOTE resampling across 24,158 annotated tweets, the authors classified severity into four tiers: Non-cyberbullying, Low, Medium, and High, achieving "
                "91.15% accuracy and a Cohen's kappa of 0.711. Al-Hashedi et al. [22] corroborated that emotional intensity (specifically anger, fear, and guilt) serves as a potent predictor "
                "of severity, improving model recall by up to 0.6. However, critical survey papers by Elsafoury et al. [21] and Emmery et al. [23] issued profound methodological warnings: "
                "evaluating published state-of-the-art models in cross-domain environments causes performance drops of 15% to 30%, largely attributable to inconsistent definitions, class "
                "imbalance, and non-reproducible preprocessing pipelines. Ptaszyński et al. [24] re-annotated the Formspring dataset to prove that rigorous annotation guidelines directly "
                "enhance detector coherence, emphasizing the necessity of transparent, reproducible evaluation."
            )
        )
    ]
}

# =====================================================================
# CHAPTER 3: PROPOSED METHODOLOGY
# =====================================================================

METHODOLOGY_TABLE_3_1_DATA = [
    ["Processor (CPU)", "Intel Core i7 / AMD Ryzen 7 (8 Cores, 16 Threads @ 3.8 GHz)", "Parallel text tokenization, regex normalization, and API concurrency"],
    ["Memory (RAM)", "16 GB DDR4 / DDR5 High-Speed RAM", "In-memory caching of pre-trained DistilBERT and TF-IDF matrix allocations"],
    ["Storage", "512 GB NVMe Solid State Drive (M.2)", "High-throughput I/O for model checkpoint weights and SQLite/MySQL databases"],
    ["Graphics (GPU)", "NVIDIA GeForce RTX 3060 / 4060 (6GB+ VRAM, CUDA Enabled)", "Accelerated PyTorch tensor operations and DistilBERT fine-tuning"],
    ["Operating System", "Microsoft Windows 11 64-bit / Linux Ubuntu 22.04 LTS", "Cross-platform hosting environment with PowerShell & Bash compatibility"],
    ["Python Runtime", "Python 3.14.0 (64-bit)", "Core backend computational runtime and scientific packages"],
    ["Core ML Libraries", "Scikit-Learn 1.6+, PyTorch 2.5+, HuggingFace Transformers 4.48+", "Model definition, class-weighted training, tokenization, and evaluation"],
    ["NLP & Normalization", "Regex, Unicode NFKD, Emoji 2.14+, Custom Slang/Tanglish Dictionaries", "Multi-stage text cleaning, leet-code decoding, and phonetic mapping"],
    ["Web & API Framework", "FastAPI 0.115+, Uvicorn (ASGI), Pydantic V2", "High-throughput asynchronous RESTful API with automated Swagger OpenAPI docs"],
    ["Frontend Dashboard", "React 18, Vite 5, Tailwind CSS 3, Lucide React, Recharts", "Responsive single-page Security Operations Center (SOC) moderator dashboard"],
    ["Database Layer", "SQLite 3 (Serverless local engine) / MySQL 8.0 (Enterprise RDBMS)", "ACID-compliant storage for predictions, threat history, and dynamic rules"]
]

print("Chapters 2 and 3 definitions appended successfully.")
