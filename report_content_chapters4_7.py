# -*- coding: utf-8 -*-
"""Content module containing Chapter 4, 5, 6, 7, References, and Appendices."""

SYSTEM_DESIGN_TABLE_4_1_DATA = [
    ["id", "INTEGER", "PRIMARY KEY AUTO_INCREMENT", "Unique record identifier"],
    ["input_text", "TEXT", "NOT NULL", "Original raw textual message submitted by user"],
    ["clean_text", "TEXT", "NULL", "Normalized text following NLP pipeline processing"],
    ["predicted_label", "INTEGER", "NOT NULL", "Binary classification target (0: Non-Bullying, 1: Bullying)"],
    ["confidence", "FLOAT", "NOT NULL", "Confidence probability associated with predicted label (0.00–1.00)"],
    ["is_bullying", "BOOLEAN", "NOT NULL", "Boolean flag indicating cyberbullying detection outcome"],
    ["all_scores", "JSON", "NULL", "Per-class posterior probability distribution {'0': p0, '1': p1}"],
    ["moderator_action", "VARCHAR(32)", "DEFAULT 'pending'", "Human moderator review status: 'pending', 'confirmed', 'overturned'"],
    ["created_at", "DATETIME", "DEFAULT UTC_NOW", "Timestamp of initial inference request execution"],
    ["reviewed_at", "DATETIME", "NULL", "Timestamp when moderator review action was committed"]
]

SYSTEM_DESIGN_TABLE_4_2_DATA = [
    ["CREDENTIAL_THEFT", "HIGH / CRITICAL", "80 – 100", "OTPs, passcodes, banking credentials, login request phrases (English & Tanglish)"],
    ["FINANCIAL_FRAUD", "HIGH / CRITICAL", "75 – 95", "UPI transfers, lottery prizes, unauthorized debit/credit card queries, GPay scams"],
    ["PHISHING", "HIGH / CRITICAL", "80 – 95", "Account verification lures, fake security alerts, deceptive login links"],
    ["URGENCY_MANIPULATION", "MEDIUM / HIGH", "60 – 85", "Artificial panic inducing terms: 'immediately', 'account block aagum', 'last chance'"],
    ["MALICIOUS_LINK", "HIGH / CRITICAL", "70 – 100", "IP address domains, URL shorteners (bit.ly), punycode, non-HTTPS protocols"],
    ["MALWARE", "CRITICAL", "85 – 100", "Ransomware references, Trojan vectors, malicious payload download prompts"],
    ["SOCIAL_ENGINEERING", "MEDIUM / HIGH", "50 – 80", "Impersonation of platform administrators, bank executives, or family members"],
    ["SAFE", "SAFE", "0 – 20", "Standard conversational greetings, educational discussions, non-threatening exchanges"]
]

RESULTS_TABLE_6_1_DATA = [
    ["Logistic Regression (Baseline)", "0.9210", "0.9150", "0.9270", "0.9210", "0.8420", "1.42 ms"],
    ["Support Vector Machine (Linear SVM)", "0.9340", "0.9280", "0.9390", "0.9330", "0.8680", "3.15 ms"],
    ["Random Forest Classifier", "0.9180", "0.9090", "0.9240", "0.9160", "0.8360", "8.60 ms"],
    ["Bidirectional LSTM (BiLSTM)", "0.9460", "0.9410", "0.9500", "0.9450", "0.8920", "14.20 ms"],
    ["DistilBERT (Fine-Tuned Transformer)", "0.9680", "0.9640", "0.9720", "0.9680", "0.9360", "28.50 ms"]
]

RESULTS_TABLE_6_2_DATA = [
    ["None (Safe / Benign)", "0.9620", "0.9510", "0.9560", "510", "Non-threatening, conversational exchanges"],
    ["Low Severity", "0.8540", "0.8400", "0.8470", "250", "Mild insults, teasing without severe harassment"],
    ["Medium Severity", "0.8600", "0.8520", "0.8560", "217", "Targeted profanity, aggressive harassment, social coercion"],
    ["High Severity (Critical)", "0.9130", "0.9130", "0.9130", "184", "Severe threats, credential harvesting, financial fraud, suicide ideation"]
]

RESULTS_TABLE_6_3_DATA = [
    ["1. Text Normalization & Leet Mapping", "Unicode NFKD, Regex leet replacement, character de-duplication", "0.28 ms", "19.4%"],
    ["2. Language & Code-Mixing Detection", "Tanglish marker set intersection & ratio evaluation", "0.08 ms", "5.6%"],
    ["3. Context & Safe Exemption Matching", "Educational phrase screening (Zero False Positive bypass)", "0.05 ms", "3.5%"],
    ["4. URL Threat Extraction & Heuristics", "Regex URL parsing, IP detection, TLD / shortener matching", "0.22 ms", "15.3%"],
    ["5. Lexicon & Dynamic DB Rule Matching", "AND/OR condition token parsing across active rules", "0.45 ms", "31.2%"],
    ["6. Severity Synthesis & Scoring Engine", "Weighted penalty summation and range clamping (0–100)", "0.04 ms", "2.8%"],
    ["7. Database Persistence (Async ORM)", "SQLAlchemy commit to SQLite / MySQL connection pool", "0.32 ms", "22.2%"],
    ["Total End-to-End Latency", "Raw user message receipt to complete JSON diagnostic response", "1.44 ms", "100.0%"]
]

ALL_25_REFERENCES = [
    "[1] H. S. Alfurayj, D. M. Farid, C. Luna-Jiménez, and S. Lebai Lutfi, \"CYBY24 and step-wise model for thread-based fine-grained cyberbullying detection,\" IEEE Access, vol. 14, pp. 10351–10370, 2026, doi: 10.1109/ACCESS.2026.3652469.",
    "[2] M. F. Almufareh, N. Z. Jhanjhi, M. Humayun, G. N. Alwakid, D. Javed, and S. N. Almuayqil, \"Integrating sentiment analysis with machine learning for cyberbullying detection on social media,\" IEEE Access, vol. 13, pp. 78348–78359, 2025, doi: 10.1109/ACCESS.2025.3558843.",
    "[3] Sachin and S. Kagi, \"Cyberbullying detection using machine learning,\" J. Sci. Res. Technol., vol. 3, no. 11, Nov. 2025, ISSN 2583-8660.",
    "[4] A. Gupta, P. Matta, and B. Pant, \"An integrated user matching framework for cross-platform cyberbullying detection,\" Discov. Comput., vol. 28, Art. no. 224, 2025, doi: 10.1007/s10791-025-09743-7.",
    "[5] L. M. Al-Harigy, H. A. Al-Nuaim, N. Moradpoor, and Z. Tan, \"Towards a cyberbullying detection approach: Fine-tuned contrastive self-supervised learning for data augmentation,\" Int. J. Data Sci. Anal., vol. 19, pp. 469–490, 2025, doi: 10.1007/s41060-024-00607-9.",
    "[6] M. A. Al-Khasawneh, M. Faheem, A. A. Alarood, S. Habibullah, and E. Alsolami, \"Toward multi-modal approach for identification and detection of cyberbullying in social networks,\" IEEE Access, vol. 12, pp. 90158–90170, 2024, doi: 10.1109/ACCESS.2024.3420131.",
    "[7] F. Alrowais et al., \"RoBERTaNET: Enhanced RoBERTa transformer based model for cyberbullying detection with GloVe features,\" IEEE Access, vol. 12, pp. 58950–58959, 2024, doi: 10.1109/ACCESS.2024.3386637.",
    "[8] M. H. Obaida, S. M. Elkaffas, and S. K. Guirguis, \"Deep learning algorithms for cyber-bulling detection in social media platforms,\" IEEE Access, vol. 12, pp. 76901–76908, 2024, doi: 10.1109/ACCESS.2024.3406595.",
    "[9] M. Umer, E. A. Alabdulqader, A. A. Alarfaj, L. Cascone, and M. Nappi, \"Cyberbullying detection using PCA extracted GLOVE features and RoBERTaNet transformer learning model,\" IEEE Trans. Comput. Soc. Syst., early access, 2024, doi: 10.1109/TCSS.2024.3422185.",
    "[10] E. A. Alotaibi and A. Al-Samawi, \"Cyberbullying detection and identification using machine learning-based hybrid framework,\" IEEE Access, early access, 2025, doi: 10.1109/ACCESS.2025.3634347.",
    "[11] A. Perera and P. Fernando, \"Cyberbullying detection system on social media using supervised machine learning,\" Procedia Comput. Sci., vol. 239, pp. 506–516, 2024, doi: 10.1016/j.procs.2024.06.200.",
    "[12] H. S. Alfurayj, S. Lebai Lutfi, and R. Perumal, \"A chained deep learning model for fine-grained cyberbullying detection with bystander dynamics,\" IEEE Access, vol. 12, pp. 105588–105604, 2024, doi: 10.1109/ACCESS.2024.3435840.",
    "[13] A. F. Alqahtani and M. Ilyas, \"A machine learning ensemble model for the detection of cyberbullying,\" Int. J. Artif. Intell. Appl., vol. 15, no. 1, pp. 115–129, Jan. 2024, doi: 10.5121/ijaia.2024.15107.",
    "[14] N. Abdel Samee, U. Khan, S. Khan, M. M. Jamjoom, M. Sharif, and D. H. Kim, \"Safeguarding online spaces: A powerful fusion of federated learning, word embeddings, and emotional features for cyberbullying detection,\" IEEE Access, vol. 11, pp. 124524–124541, 2023, doi: 10.1109/ACCESS.2023.3329347.",
    "[15] S. Saha et al., \"Bengali cyberbullying detection in social media using machine learning algorithms,\" in Proc. 5th Int. Conf. Sustain. Technol. Ind. 5.0 (STI), Dhaka, Bangladesh, Dec. 2023, doi: 10.1109/STI59863.2023.10464740.",
    "[16] R. Pawar and R. R. Raje, \"Multilingual cyberbullying detection system,\" in Proc. IEEE Int. Conf. Electro Inf. Technol. (EIT), 2019, pp. 40–44, doi: 10.1109/EIT.2019.8833846.",
    "[17] T. H. Teng and K. D. Varathan, \"Cyberbullying detection in social networks: A comparison between machine learning and transfer learning approaches,\" IEEE Access, early access, 2023, doi: 10.1109/ACCESS.2023.3275130.",
    "[18] B. A. H. Murshed, J. Abawajy, S. Mallappa, M. A. N. Saif, and H. D. E. Al-Ariki, \"DEA-RNN: A hybrid deep learning approach for cyberbullying detection in Twitter social media platform,\" IEEE Access, vol. 10, pp. 25857–25871, 2022, doi: 10.1109/ACCESS.2022.3153675.",
    "[19] P. K. Roy and F. U. Mali, \"Cyberbullying detection using deep transfer learning,\" Complex Intell. Syst., vol. 8, pp. 5449–5467, 2022, doi: 10.1007/s40747-022-00772-z.",
    "[20] M. I. Mahmud, M. Mamun, and A. Abdelgawad, \"A deep analysis of textual features based cyberbullying detection using machine learning,\" in Proc. IEEE Global Conf. Artif. Intell. Internet Things (GCAIoT), 2022, doi: 10.1109/GCAIOT57150.2022.10019058.",
    "[21] F. Elsafoury, S. Katsigiannis, Z. Pervez, and N. Ramzan, \"When the timeline meets the pipeline: A survey on automated cyberbullying detection,\" IEEE Access, vol. 9, pp. 103541–103563, 2021, doi: 10.1109/ACCESS.2021.3098979.",
    "[22] M. Al-Hashedi, L.-K. Soon, H.-N. Goh, A. H. L. Lim, and E.-G. Siew, \"Cyberbullying detection based on emotion,\" IEEE Access, early access, 2023, doi: 10.1109/ACCESS.2023.3280556.",
    "[23] C. Emmery et al., \"Current limitations in cyberbullying detection: On evaluation criteria, reproducibility, and data scarcity,\" Lang. Resour. Eval., vol. 55, pp. 597–633, 2021, doi: 10.1007/s10579-020-09509-1.",
    "[24] M. Ptaszyński, G. Leliwa, M. Piech, and A. Smywiński-Pohl, \"Cyberbullying detection – Technical report 2/2018,\" Dept. Comput. Sci., AGH Univ. Sci. Technol., Tech. Rep. 2/2018, 2018, arXiv:1808.00926.",
    "[25] B. A. Talpur and D. O’Sullivan, \"Cyberbullying severity detection: A machine learning approach,\" PLoS ONE, vol. 15, no. 10, Art. no. e0240924, Oct. 2020, doi: 10.1371/journal.pone.0240924."
]

print("Chapters 4 to 7 data structures loaded successfully.")
