# -*- coding: utf-8 -*-
"""Complete Report Generator with OpenXML Tab Stops, Dot Leaders, Hanging Indents,
and Complete Section/Subsection Content for Chapters 1 to 7.
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from report_content_chapters1_3 import (
    CHAPTER_1_TITLE, CHAPTER_1_SECTIONS,
    LITERATURE_TABLE_2_1_DATA, LITERATURE_TABLE_2_2_DATA, LITERATURE_TABLE_2_3_DATA,
    CHAPTER_2_TEXT, METHODOLOGY_TABLE_3_1_DATA
)
from report_content_chapters4_7 import (
    SYSTEM_DESIGN_TABLE_4_1_DATA, SYSTEM_DESIGN_TABLE_4_2_DATA,
    RESULTS_TABLE_6_1_DATA, RESULTS_TABLE_6_2_DATA, RESULTS_TABLE_6_3_DATA,
    ALL_25_REFERENCES
)

TEMPLATE_PATH = r"C:/Users/MY-PC/.gemini/antigravity/brain/fcd9fa2c-637f-4033-8d7c-f2515a109155/.user_uploaded/media_1793026622063_2352b209.docx"
OUTPUT_PATH = r"c:/cyberbullying-detection-system/CYBERBULLYING_DETECTION_AND_SEVERITY_CLASSIFICATION_REPORT.docx"

def set_cell_background(cell, fill_hex):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tc_pr.append(tc_mar)

def set_table_borders(table, color="94A3B8", sz="4", val="single"):
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="none"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'</w:tblBorders>'
    )
    tbl_pr.append(borders)

def format_run(run, font_name="Times New Roman", size_pt=12, bold=False, italic=False, color_rgb=(0,0,0)):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(*color_rgb)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(docx.oxml.ns.qn('w:ascii'), font_name)
    rFonts.set(docx.oxml.ns.qn('w:hAnsi'), font_name)
    rFonts.set(docx.oxml.ns.qn('w:cs'), font_name)

def add_p(doc, text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=0, space_after=6, line_spacing=1.15, bold=False, italic=False, font_size=12):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        format_run(r, font_name="Times New Roman", size_pt=font_size, bold=bold, italic=italic)
    return p

def add_chap_head(doc, chap_num, title):
    if chap_num > 1:
        doc.add_page_break()
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_before = Pt(18)
    p1.paragraph_format.space_after = Pt(4)
    r1 = p1.add_run(f"CHAPTER {chap_num}")
    format_run(r1, size_pt=14, bold=True)

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(18)
    r2 = p2.add_run(title.upper())
    format_run(r2, size_pt=15, bold=True)
    return p2

def add_h2(doc, sec_no, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"{sec_no}\t{title}")
    format_run(r, size_pt=13, bold=True)
    return p

def add_h3(doc, subsec_no, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"{subsec_no}\t{title}")
    format_run(r, size_pt=12, bold=True, italic=True)
    return p

def add_bullet_item(doc, title, body):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    r_bullet = p.add_run("•\t")
    format_run(r_bullet, size_pt=12, bold=True)
    if title:
        r_lead = p.add_run(f"{title}: ")
        format_run(r_lead, size_pt=12, bold=True)
    r_body = p.add_run(body)
    format_run(r_body, size_pt=12, bold=False)
    return p

def add_tbl(doc, headers, data, col_widths, caption, table_num):
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(10)
    p_cap.paragraph_format.space_after = Pt(4)
    p_cap.paragraph_format.keep_with_next = True
    r_cap = p_cap.add_run(f"Table {table_num}: {caption}")
    format_run(r_cap, size_pt=11, bold=True)

    table = doc.add_table(rows=len(data) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table, color="94A3B8", sz="6")

    hdr_row = table.rows[0]
    for idx, (heading, width) in enumerate(zip(headers, col_widths)):
        cell = hdr_row.cells[idx]
        cell.width = Inches(width)
        set_cell_background(cell, "1E293B")
        set_cell_margins(cell, top=140, bottom=140, left=180, right=180)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(heading)
        format_run(r, size_pt=10.5, bold=True, color_rgb=(255, 255, 255))

    for r_idx, row_data in enumerate(data):
        row = table.rows[r_idx + 1]
        bg_col = "F8FAFC" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, (val, width) in enumerate(zip(row_data, col_widths)):
            cell = row.cells[c_idx]
            cell.width = Inches(width)
            set_cell_background(cell, bg_col)
            set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 or len(str(val)) < 8 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.10
            r = p.add_run(str(val))
            format_run(r, size_pt=10, bold=False, color_rgb=(15, 23, 42))

    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_after = Pt(6)

def add_fig(doc, img_path, caption, fig_num, width_in=5.8):
    if not os.path.exists(img_path):
        print(f"Warning: Image file not found: {img_path}")
        return

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(12)
    p_img.paragraph_format.space_after = Pt(4)
    run_img = p_img.add_run()
    run_img.add_picture(img_path, width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(12)
    r_cap = p_cap.add_run(f"Figure {fig_num}: {caption}")
    format_run(r_cap, size_pt=11, bold=True, italic=True)

print("Base setup ready.")

# Define the complete TOC entries list (Level, Number, Title, Page)
# Level 0: Front/End matter, Level 1: Chapter, Level 2: Section, Level 3: Subsection
FULL_TOC_DATA = [
    (0, "", "ABSTRACT", "iii"),
    (0, "", "LIST OF TABLES", "vi"),
    (0, "", "LIST OF FIGURES", "vii"),
    (0, "", "LIST OF SYMBOLS AND ABBREVIATIONS", "viii"),
    
    (1, "CHAPTER 1", "INTRODUCTION", "1"),
    (2, "1.1", "BACKGROUND OF THE PROJECT", "1"),
    (3, "1.1.1", "Evolution of Social Media Communication and Cyber Threats", "1"),
    (3, "1.1.2", "Linguistic Complexity in Code-Mixed (Tanglish) and Obfuscated Text", "2"),
    (2, "1.2", "PROBLEM STATEMENT", "3"),
    (2, "1.3", "OBJECTIVES OF THE PROJECT", "3"),
    (2, "1.4", "SCOPE OF THE PROJECT", "4"),
    (2, "1.5", "OVERVIEW OF THE PROPOSED SOLUTION", "5"),
    (2, "1.6", "ORGANIZATION OF THE REPORT", "6"),
    
    (1, "CHAPTER 2", "LITERATURE REVIEW", "7"),
    (2, "2.1", "INTRODUCTION", "7"),
    (3, "2.1.1", "Progression from Heuristics to Machine Learning and Transformers", "7"),
    (2, "2.2", "REVIEW OF EXISTING RESEARCH WORKS", "8"),
    (3, "2.2.1", "Thread-Based Context and Bystander Dynamics", "8"),
    (3, "2.2.2", "Sentiment Integration and Classical Machine Learning Classifiers", "9"),
    (3, "2.2.3", "Cross-Platform User Profiling and Multimodal Detection Frameworks", "10"),
    (3, "2.2.4", "Transformer Architectures, Deep Transfer Learning, and Explainability", "11"),
    (3, "2.2.5", "Multilingual and Regional Indic Language Cyberbullying Detection", "12"),
    (3, "2.2.6", "Cyberbullying Severity Classification and Evaluation Limitations", "13"),
    (2, "2.3", "COMPARATIVE ANALYSIS OF EXISTING APPROACHES", "14"),
    (2, "2.4", "RESEARCH GAP", "18"),
    (3, "2.4.1", "Lack of Severity Classification (G1)", "18"),
    (3, "2.4.2", "Narrow Language Coverage & Lack of Tanglish Support (G2)", "18"),
    (3, "2.4.3", "Severe Class Imbalance in Fine-Grained Severity (G3)", "19"),
    (3, "2.4.4", "Vulnerability to Slang, Sarcasm, and Leet Obfuscation (G4)", "19"),
    (3, "2.4.5", "Inconsistent Evaluation Benchmarks and Lack of Reproducibility (G5)", "20"),
    (3, "2.4.6", "High Architectural Complexity and Absence of Actionable Tools (G6)", "20"),
    (2, "2.5", "SUMMARY AND CONCLUSIONS FROM THE LITERATURE REVIEW", "21"),
    
    (1, "CHAPTER 3", "PROPOSED METHODOLOGY", "22"),
    (2, "3.1", "OVERVIEW OF THE PROPOSED APPROACH", "22"),
    (3, "3.1.1", "Pipeline Architecture and Design Principles", "22"),
    (2, "3.2", "REQUIREMENTS ANALYSIS", "23"),
    (3, "3.2.1", "Functional Requirements", "23"),
    (3, "3.2.2", "Non-Functional Requirements", "24"),
    (2, "3.3", "DATA COLLECTION", "25"),
    (3, "3.3.1", "Cyberbullying Benchmark Corpora", "25"),
    (3, "3.3.2", "English and Tanglish Threat Lexicons and Pattern Rules", "26"),
    (2, "3.4", "DATA / INPUT PROCESSING", "27"),
    (3, "3.4.1", "Noise Removal, Demojization, and Negation-Preserving Filtering", "27"),
    (3, "3.4.2", "Leet-Code Conversion and Tanglish Normalization", "28"),
    (2, "3.5", "METHODOLOGY", "29"),
    (3, "3.5.1", "Statistical Feature Extraction via TF-IDF (Unigram and Bigram)", "29"),
    (3, "3.5.2", "Baseline Machine Learning Models (Logistic Regression, SVM, RF)", "30"),
    (3, "3.5.3", "Deep Sequence Modeling with Bidirectional LSTM (BiLSTM)", "31"),
    (3, "3.5.4", "Transfer Learning with Fine-Tuned DistilBERT Transformer", "32"),
    (3, "3.5.5", "Context-Aware Intent Engine, Fuzzy Matching, and URL Threat Analysis", "33"),
    (3, "3.5.6", "Multi-Level Severity and Weighted Risk Scoring Engine", "34"),
    (3, "3.5.7", "Model Explainability via LIME Token Attribution", "35"),
    (2, "3.6", "TOOLS AND TECHNOLOGIES", "36"),
    (2, "3.7", "EVALUATION APPROACH", "37"),
    
    (1, "CHAPTER 4", "SYSTEM DESIGN", "38"),
    (2, "4.1", "SYSTEM ARCHITECTURE", "38"),
    (2, "4.2", "MODULE DESIGN", "40"),
    (3, "4.2.1", "Text Preprocessing and Normalization Module", "40"),
    (3, "4.2.2", "Language & Code-Mixing Detection Module", "40"),
    (3, "4.2.3", "Feature Extraction and ML Baseline Module", "41"),
    (3, "4.2.4", "Transformer Deep Learning Inference Engine", "41"),
    (3, "4.2.5", "Dynamic Threat Rules & URL Risk Engine", "42"),
    (3, "4.2.6", "Explainability and Attribution Visualization Module", "42"),
    (2, "4.3", "WORKFLOW", "43"),
    (2, "4.4", "RELEVANT DESIGN DIAGRAMS", "44"),
    (3, "4.4.1", "Level 0 Context Data Flow Diagram (DFD)", "44"),
    (3, "4.4.2", "Level 1 Detailed Process Data Flow Diagram (DFD)", "45"),
    (3, "4.4.3", "Request-Response Sequence Interaction Flow", "45"),
    (2, "4.5", "DATA STORAGE / DATABASE", "46"),
    (3, "4.5.1", "Relational Schema for Cyberbullying Predictions (prediction_records)", "46"),
    (3, "4.5.2", "Relational Schema for Threat Detections (threat_detection_records)", "47"),
    (3, "4.5.3", "Dynamic Threat Rules and Category Weights (threat_rules)", "47"),
    (2, "4.6", "USER INTERFACE / HARDWARE", "48"),
    (3, "4.6.1", "React.js SOC Analyst Dashboard Interface", "48"),
    (3, "4.6.2", "Moderator Queue & Action Workflow (Confirm / Overturn)", "49"),
    (3, "4.6.3", "Hardware and Server Deployment Specifications", "49"),
    
    (1, "CHAPTER 5", "SYSTEM IMPLEMENTATION", "50"),
    (2, "5.1", "EXPERIMENTAL SETUP", "50"),
    (3, "5.1.1", "Hardware Environment and Compute Infrastructure", "50"),
    (3, "5.1.2", "Software Runtime, Libraries, and Framework Dependencies", "50"),
    (2, "5.2", "PRELIMINARY IMPLEMENTATION", "51"),
    (3, "5.2.1", "NLP Cleaning and Feature Vectorization Pipeline Execution", "51"),
    (3, "5.2.2", "Baseline Classifiers and DistilBERT Fine-Tuning Execution", "52"),
    (3, "5.2.3", "Real-Time RESTful API Gateway Implementation (FastAPI)", "53"),
    (3, "5.2.4", "React SOC Analyst Dashboard and Moderator Review Workflow", "54"),
    (2, "5.3", "CHALLENGES ENCOUNTERED", "55"),
    (3, "5.3.1", "Severe Class Imbalance across Severity Tiers", "55"),
    (3, "5.3.2", "Orthographic and Phonetic Variability in Code-Mixed Tanglish", "55"),
    (3, "5.3.3", "Eliminating False Positives in Educational Security Discussions", "56"),
    (3, "5.3.4", "Execution Latency vs. Deep Transformer Model Accuracy", "56"),
    
    (1, "CHAPTER 6", "RESULTS AND DISCUSSION", "57"),
    (2, "6.1", "OBSERVATIONS", "57"),
    (3, "6.1.1", "Quantitative Evaluation of Baseline and Deep Learning Models", "57"),
    (3, "6.1.2", "Class-Wise Performance for Four-Level Severity Classification", "59"),
    (3, "6.1.3", "Inference Latency and Execution Profiling (Sub-5ms Analysis)", "61"),
    (3, "6.1.4", "Qualitative Evaluation and Explainability Case Studies", "62"),
    (2, "6.2", "DISCUSSION AND FINDINGS", "63"),
    (3, "6.2.1", "Contextual Embeddings vs. Computational Efficiency of ML Baselines", "63"),
    (3, "6.2.2", "Efficacy of the Rule-Augmented Intent Engine in Code-Mixed Contexts", "64"),
    (3, "6.2.3", "Eradication of False Positives in Educational Security Discussions", "64"),
    (3, "6.2.4", "Actionability and Operational Value of Four-Level Severity Grading", "65"),
    
    (1, "CHAPTER 7", "CONCLUSION", "66"),
    (2, "7.1", "SUMMARY", "66"),
    (2, "7.2", "FUTURE ENHANCEMENTS", "67"),
    (3, "7.2.1", "Multimodal Vision-Language Expansion (Images, Memes, Video)", "67"),
    (3, "7.2.2", "Privacy-Preserving Federated Learning Deployment", "67"),
    (3, "7.2.3", "Expansion to Pan-Indic Regional Code-Mixed Languages", "67"),
    
    (0, "", "LIST OF PUBLICATIONS", "68"),
    (0, "", "REFERENCES", "69"),
    (0, "", "APPENDIX 1", "73"),
    (2, "A.1", "REST API ENDPOINT SPECIFICATIONS", "73"),
    (2, "A.2", "SAMPLE TEST PAYLOADS AND REAL-TIME DIAGNOSTIC RESPONSES", "74"),
    (2, "A.3", "CORE SYSTEM CONFIGURATION (config.yaml)", "75")
]

def rebuild_table_of_contents(doc):
    """Rebuild the entire Table of Contents using proper OpenXML tab stops with dot leaders."""
    print("Rebuilding Table of Contents with precise tab stops and dot leaders...")
    
    # Locate TOC sub-header ('CHAPTER...TITLE...PAGE NO.') and true 'LIST OF TABLES' heading
    p_subhdr = None
    p_lot = None
    for p in doc.paragraphs:
        if "CHAPTER" in p.text and "PAGE NO" in p.text:
            p_subhdr = p
        elif p.style.name == "KSRCT_TFE_Abb_Head" and "LIST OF TABLES" in p.text:
            p_lot = p
            break
            
    if not p_subhdr or not p_lot:
        print(f"Error finding TOC boundaries: subhdr={p_subhdr}, lot={p_lot}")
        return

    # Collect and remove all existing placeholder TOC paragraphs strictly between p_subhdr and p_lot
    toc_paras_to_remove = []
    recording = False
    for p in doc.paragraphs:
        if p._p == p_subhdr._p:
            recording = True
            continue
        if p._p == p_lot._p:
            recording = False
            break
        if recording:
            toc_paras_to_remove.append(p)

    print(f"Removing {len(toc_paras_to_remove)} placeholder TOC paragraphs...")
    for p in toc_paras_to_remove:
        p._p.getparent().remove(p._p)

    # Insert all formatted TOC lines before p_lot
    for level, num, title, page in FULL_TOC_DATA:
        p = p_lot.insert_paragraph_before()
        p.paragraph_format.line_spacing = 1.15
        pPr = p._p.get_or_add_pPr()
        
        if level == 0:
            # Front / End matter (e.g. ABSTRACT, REFERENCES)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(2)
            tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
            pPr.append(parse_xml(tabs_xml))
            
            r1 = p.add_run(title)
            format_run(r1, font_name="Times New Roman", size_pt=11.5, bold=True)
            r2 = p.add_run(f"\t{page}")
            format_run(r2, font_name="Times New Roman", size_pt=11.5, bold=True)
            
        elif level == 1:
            # Chapter Heading
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(3)
            tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
            pPr.append(parse_xml(tabs_xml))
            
            r1 = p.add_run(f"{num}    {title}")
            format_run(r1, font_name="Times New Roman", size_pt=11.5, bold=True)
            r2 = p.add_run(f"\t{page}")
            format_run(r2, font_name="Times New Roman", size_pt=11.5, bold=True)
            
        elif level == 2:
            # Section Heading (e.g. 1.1, 4.1, A.1)
            p.paragraph_format.space_before = Pt(2.5)
            p.paragraph_format.space_after = Pt(2)
            ind_xml = f'<w:ind {nsdecls("w")} w:left="800" w:hanging="560"/>'
            tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="800"/><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
            pPr.append(parse_xml(ind_xml))
            pPr.append(parse_xml(tabs_xml))
            
            r1 = p.add_run(f"{num}\t{title}")
            format_run(r1, font_name="Times New Roman", size_pt=11, bold=True)
            r2 = p.add_run(f"\t{page}")
            format_run(r2, font_name="Times New Roman", size_pt=11, bold=True)
            
        elif level == 3:
            # Subsection Heading (e.g. 1.1.1, 3.5.4, 4.2.1, 5.1.1, 6.1.1)
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            ind_xml = f'<w:ind {nsdecls("w")} w:left="1300" w:hanging="700"/>'
            tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="1300"/><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
            pPr.append(parse_xml(ind_xml))
            pPr.append(parse_xml(tabs_xml))
            
            r1 = p.add_run(f"{num}\t{title}")
            format_run(r1, font_name="Times New Roman", size_pt=10.5, bold=False)
            r2 = p.add_run(f"\t{page}")
            format_run(r2, font_name="Times New Roman", size_pt=10.5, bold=False)

    print("Table of Contents successfully rebuilt with dot leaders and hanging indents!")

print("TOC rebuild component ready.")

def update_front_matter_and_lists(doc):
    """Update Cover page, Bonafide, Declaration, Ack, Abstract, SDG, and Table/Figure lists."""
    print("Updating front matter and lists...")
    
    # P00: Project Title
    p0 = doc.paragraphs[0]
    p0.text = "CYBERBULLYING DETECTION AND SEVERITY CLASSIFICATION FRAMEWORK FOR SOCIAL NETWORKS USING NLP-DRIVEN MACHINE LEARNING"
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p0.runs:
        format_run(p0.runs[0], font_name="Times New Roman", size_pt=14, bold=True)

    # P01: Report Type
    p1 = doc.paragraphs[1]
    p1.text = "A PROJECT REPORT (PHASE-I)"
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p1.runs:
        format_run(p1.runs[0], font_name="Times New Roman", size_pt=14, bold=True)

    # P03: Submitted by
    p3 = doc.paragraphs[3]
    p3.text = "Submitted by"
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p3.runs:
        format_run(p3.runs[0], font_name="Times New Roman", size_pt=12, italic=True)

    # P05 & P06: Students
    p5 = doc.paragraphs[5]
    p5.text = "EZHIL ANAND V (2303737710421011)"
    p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p5.runs:
        format_run(p5.runs[0], font_name="Times New Roman", size_pt=12, bold=True)

    p6 = doc.paragraphs[6]
    p6.text = "MOHAMED ABU FAHAD A (2303737710421027)"
    p6.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p6.runs:
        format_run(p6.runs[0], font_name="Times New Roman", size_pt=12, bold=True)

    # P12: Degree
    p12 = doc.paragraphs[12]
    p12.text = "BACHELOR OF ENGINEERING"
    p12.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p12.runs:
        format_run(p12.runs[0], font_name="Times New Roman", size_pt=13, bold=True)

    # P14: Department
    p14 = doc.paragraphs[14]
    p14.text = "COMPUTER SCIENCE AND ENGINEERING"
    p14.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p14.runs:
        format_run(p14.runs[0], font_name="Times New Roman", size_pt=13, bold=True)

    # P16 to P18: College & Place
    p16 = doc.paragraphs[16]
    p16.text = "K.S. RANGASAMY COLLEGE OF TECHNOLOGY"
    p16.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p16.runs:
        format_run(p16.runs[0], font_name="Times New Roman", size_pt=13, bold=True)

    p17 = doc.paragraphs[17]
    p17.text = "(Autonomous)"
    p17.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p17.runs:
        format_run(p17.runs[0], font_name="Times New Roman", size_pt=12, italic=True)

    p18 = doc.paragraphs[18]
    p18.text = "TIRUCHENGODE – 637 215"
    p18.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p18.runs:
        format_run(p18.runs[0], font_name="Times New Roman", size_pt=12, bold=True)

    # P20: Date / Academic year
    p20 = doc.paragraphs[20]
    p20.text = "ACADEMIC YEAR: 2026 – 2027"
    p20.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p20.runs:
        format_run(p20.runs[0], font_name="Times New Roman", size_pt=12, bold=True)

    # P24: Bonafide Certificate Content
    p24 = doc.paragraphs[24]
    p24.text = (
        "Certified that this Project Report (Phase-I) titled “CYBERBULLYING DETECTION AND SEVERITY CLASSIFICATION "
        "FRAMEWORK FOR SOCIAL NETWORKS USING NLP-DRIVEN MACHINE LEARNING” is the bonafide work of "
        "EZHIL ANAND V (2303737710421011) and MOHAMED ABU FAHAD A (2303737710421027) who carried out the project under my supervision. "
        "Certified further, that to the best of my knowledge the work reported herein does not form part of any other project report or dissertation "
        "on the basis of which a degree or award was conferred on an earlier occasion on this or any other candidate."
    )
    p24.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if p24.runs:
        format_run(p24.runs[0], font_name="Times New Roman", size_pt=12)

    # Table 1: Supervisor Signature Block
    t1 = doc.tables[1]
    cell1 = t1.rows[0].cells[0]
    cell1.text = "SIGNATURE\n\n\n\nDr. A. GNANABASKARAN\nSUPERVISOR\nAssociate Professor\nDepartment of Computer Science and Engineering\nK.S. Rangasamy College of Technology\nTiruchengode – 637 215"
    for p in cell1.paragraphs:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        for r in p.runs:
            format_run(r, font_name="Times New Roman", size_pt=11, bold=True)

    # Table 2: HOD Signature Block
    t2 = doc.tables[2]
    cell2 = t2.rows[0].cells[0]
    cell2.text = "SIGNATURE\n\n\n\nHEAD OF THE DEPARTMENT\nDepartment of Computer Science and Engineering\nK.S. Rangasamy College of Technology\nTiruchengode – 637 215"
    for p in cell2.paragraphs:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        for r in p.runs:
            format_run(r, font_name="Times New Roman", size_pt=11, bold=True)

    # P33: Declaration Content
    p33 = doc.paragraphs[33]
    p33.text = (
        "I/We jointly declare that the Project Report (Phase-I) on “CYBERBULLYING DETECTION AND SEVERITY CLASSIFICATION "
        "FRAMEWORK FOR SOCIAL NETWORKS USING NLP-DRIVEN MACHINE LEARNING” is the result of original work done by me/us and to the best of my/our knowledge, "
        "similar work has not been submitted to “ANNA UNIVERSITY, CHENNAI” for the requirement of Degree of Bachelor of Engineering in Computer Science and Engineering. "
        "This project report is submitted on the partial fulfilment of the requirement of the award of Degree of Bachelor of Engineering."
    )
    p33.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if p33.runs:
        format_run(p33.runs[0], font_name="Times New Roman", size_pt=12)

    # Table 3: Declaration Signatures
    t3 = doc.tables[3]
    t3.rows[0].cells[0].text = "Signature of the Candidates:"
    t3.rows[1].cells[0].text = "1. ____________________________________\n   EZHIL ANAND V (2303737710421011)"
    t3.rows[2].cells[0].text = "2. ____________________________________\n   MOHAMED ABU FAHAD A (2303737710421027)"
    t3.rows[3].cells[0].text = ""
    for r in t3.rows:
        for c in r.cells:
            for p in c.paragraphs:
                for run in p.runs:
                    format_run(run, font_name="Times New Roman", size_pt=11, bold=True)

    doc.paragraphs[36].text = "Place: \tTiruchengode"
    doc.paragraphs[37].text = "Date: \t26/10/2026"
    for idx in [36, 37]:
        if doc.paragraphs[idx].runs:
            format_run(doc.paragraphs[idx].runs[0], font_name="Times New Roman", size_pt=12)

    # Acknowledgement: P40-P46
    doc.paragraphs[40].text = "I/We wish to express my/our sincere gratitude to our honourable Chairman Thiru. R. SRINIVASAN, B.B.M., for providing immense facilities, state-of-the-art computational infrastructure, and an inspiring academic environment at our institution."
    doc.paragraphs[41].text = "I/We would like to express my/our sincere gratitude to our Vice Chairman, Thiru. K. S. SACHIN, MBA (UK)., for providing a supportive, forward-looking research environment for the completion of our project work."
    doc.paragraphs[42].text = "I/We are truly grateful to express my/our gratitude to our beloved Principal Dr. R. GOPALAKRISHNAN, M.E., Ph.D., for his visionary encouragement, continuous academic guidance, and moral support given towards the progress and completion of our project."
    doc.paragraphs[43].text = "I/We proudly render my/our immense gratitude to the Head of the Department, Department of Computer Science and Engineering, for his/her effective leadership, administrative facilitation, and valuable encouragement throughout the project."
    doc.paragraphs[44].text = "I/We are highly indebted to provide my/our heartfelt thanks to my/our supervisor Dr. A. GNANABASKARAN, Associate Professor, Department of Computer Science and Engineering, for his valuable guidance, insightful technical ideas, patient mentoring, and supportive encouragement throughout the project."
    doc.paragraphs[45].text = "I/We wish to extend my/our sincere thanks to all faculty and staff members of the Department of Computer Science and Engineering for their valuable suggestions, kind cooperation, and constant encouragement for the successful completion of this project."
    doc.paragraphs[46].text = "I/We wish to acknowledge the help received from various departments, individuals, peer researchers, and the AICTE IDEA Lab facilities in providing high-performance computing resources and testing environments for the execution of this project."
    for idx in range(40, 47):
        doc.paragraphs[idx].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for run in doc.paragraphs[idx].runs:
            format_run(run, font_name="Times New Roman", size_pt=12)

    # Abstract: P49, P50, P51
    doc.paragraphs[49].text = (
        "The rapid escalation of user-generated interactions across modern social networking platforms, online microblogging forums, and collaborative "
        "digital channels has intensified the proliferation of malicious behavioral patterns, specifically cyberbullying, harassment, hate speech, and "
        "social engineering threats. Traditional automated moderation frameworks predominantly treat cyberbullying as a coarse binary classification problem, "
        "failing to differentiate subtle degrees of severity or to comprehend code-mixed regional vernaculars such as Tanglish (Tamil in Roman script) and "
        "obfuscated leet-code variations. Consequently, content moderators face unmanageable notification queues, unable to prioritize urgent psychological crises "
        "or differentiate active phishing attacks from safe educational cybersecurity discussions."
    )
    doc.paragraphs[50].text = (
        "To resolve these challenges, this project presents an end-to-end, real-time Cyberbullying Detection and Severity Classification Framework. "
        "The architecture features a multi-tiered pipeline incorporating Unicode normalization, regex-based leet decoding, character de-duplication, "
        "negation-preserving stopword filtering, and canonical Tanglish root mapping. Extracted textual features (TF-IDF unigrams and bigrams) are benchmarked across "
        "class-weighted Logistic Regression, Linear SVM, Random Forest, Bidirectional LSTM, and fine-tuned DistilBERT transformer models. Furthermore, "
        "a real-time V2 Threat Engine integrates fuzzy Levenshtein token matching, URL risk heuristics (IP domains, shorteners, punycode), and dynamic database rules, "
        "deriving a continuous 0–100 risk score mapped to four severity tiers: None, Low, Medium, and High (Critical). Transparent word-level attributions are rendered "
        "via Local Interpretable Model-agnostic Explanations (LIME). Delivered via a high-throughput FastAPI REST API (sub-5ms execution) and an interactive React.js "
        "dashboard, the framework provides an interpretable, operational solution for proactive content moderation."
    )
    doc.paragraphs[51].text = "Keywords: Cyberbullying Detection, Severity Classification, Natural Language Processing, Machine Learning, Code-Mixed Tanglish, DistilBERT, Explainable AI (LIME), Content Moderation."
    for idx in [49, 50, 51]:
        doc.paragraphs[idx].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for run in doc.paragraphs[idx].runs:
            format_run(run, font_name="Times New Roman", size_pt=12, bold=(idx==51))

    # Table 4: SDG Objectives
    t4 = doc.tables[4]
    t4.rows[0].cells[0].text = (
        "This project ensures the quality and relevance of our work towards achieving Sustainable Development Goal (SDG) objectives, specifically:\n"
        "• SDG 3 (Good Health and Well-Being) – Target 3.4: Promoting adolescent and youth psychological well-being by proactively detecting and mitigating toxic online bullying, harassment, and harassment-induced mental distress.\n"
        "• SDG 11 (Sustainable Cities and Communities) – Target 11.7: Fostering safe, welcoming, inclusive, and accessible digital spaces and collaborative social platforms free from hostility.\n"
        "• SDG 16 (Peace, Justice, and Strong Institutions) – Target 16.1 & 16.2: Significantly reducing cyber-violence, digital harassment, credential theft, and illicit online extortion through transparent, AI-driven content governance."
    )
    for p in t4.rows[0].cells[0].paragraphs:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for run in p.runs:
            format_run(run, font_name="Times New Roman", size_pt=11)

    # Populate Table 5 (LIST OF TABLES)
    t5 = doc.tables[5]
    tbl_data = [
        ("2.1", "Index and Summary of the 25 Reviewed Literature Papers", "14"),
        ("2.2", "Categories of Detection Approaches in Reviewed Literature", "16"),
        ("2.3", "Mapping of Identified Research Gaps (G1-G6) to Proposed Solutions", "21"),
        ("3.1", "Hardware and Software Environment Specifications", "36"),
        ("4.1", "Database Schema for Prediction Records (V1 Cyberbullying)", "46"),
        ("4.2", "Dynamic Rule Categories and Threat Classification Weights", "47"),
        ("6.1", "Overall Quantitative Performance Benchmark Across Models", "58"),
        ("6.2", "Class-Wise Performance Metrics for Four-Level Severity Classification", "59"),
        ("6.3", "Component-Wise Execution Latency Profiling", "61")
    ]
    while len(t5.rows) < len(tbl_data) + 1:
        t5.add_row()
    for idx, (t_no, t_title, t_pg) in enumerate(tbl_data):
        row = t5.rows[idx + 1]
        row.cells[0].text = t_no
        row.cells[1].text = t_title
        row.cells[2].text = t_pg
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    format_run(r, font_name="Times New Roman", size_pt=10.5)

    # Populate Table 6 (LIST OF FIGURES)
    t6 = doc.tables[6]
    fig_data = [
        ("3.1", "Class Distribution of the Cyberbullying Dataset", "25"),
        ("3.2", "Distribution of Input Text Message Lengths", "26"),
        ("3.3", "Top 20 Frequently Occurring Words in Cyberbullying Messages", "28"),
        ("3.4", "Top 20 Frequently Occurring Words in Non-Bullying Messages", "28"),
        ("4.1", "Multi-Tier System Architecture of the Proposed Framework", "39"),
        ("4.2", "End-to-End Workflow and Data Processing Pipeline", "43"),
        ("6.1", "Comparative Performance Benchmark Across ML and Deep Models", "58"),
        ("6.2", "Confusion Matrix Heatmap for Four-Level Severity Classification", "60")
    ]
    while len(t6.rows) < len(fig_data) + 1:
        t6.add_row()
    for idx, (f_no, f_title, f_pg) in enumerate(fig_data):
        row = t6.rows[idx + 1]
        row.cells[0].text = f_no
        row.cells[1].text = f_title
        row.cells[2].text = f_pg
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    format_run(r, font_name="Times New Roman", size_pt=10.5)

    # Populate Table 7 (SYMBOLS)
    t7 = doc.tables[7]
    sym_data = [
        ("X", "-", "Input text feature matrix / vectorized token embeddings", "-"),
        ("y", "-", "Ground-truth classification target label (0: Non-Bullying, 1: Bullying)", "-"),
        ("y_hat", "-", "Predicted class label / severity category assignment", "-"),
        ("w", "-", "Model learnable parameter weight vector", "-"),
        ("b", "-", "Model intercept / bias term in linear and neural architectures", "-"),
        ("L", "-", "Loss function (Binary Cross-Entropy / Class-Weighted Cross-Entropy)", "-"),
        ("R_score", "-", "Composite cybersecurity threat risk score (bounded between 0 and 100)", "-"),
        ("D_lev", "-", "Levenshtein edit distance metric between string tokens", "-")
    ]
    while len(t7.rows) < len(sym_data):
        t7.add_row()
    for idx, (sym, dash, desc, unit) in enumerate(sym_data):
        row = t7.rows[idx]
        row.cells[0].text = sym
        row.cells[1].text = dash
        row.cells[2].text = desc
        row.cells[3].text = unit
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    format_run(r, font_name="Times New Roman", size_pt=10.5)

    # Populate Table 8 (GREEK SYMBOLS)
    t8 = doc.tables[8]
    greek_data = [
        ("alpha", "-", "Learning rate optimization hyperparameter in gradient descent", "-"),
        ("lambda", "-", "L2 weight regularization penalty coefficient", "-"),
        ("kappa", "-", "Cohen's Kappa inter-rater and multi-class agreement metric", "-"),
        ("mu", "-", "Mean operational inference latency across evaluated samples", "ms"),
        ("sigma", "-", "Sigmoid non-linear logistic activation function", "-")
    ]
    while len(t8.rows) < len(greek_data):
        t8.add_row()
    for idx, (sym, dash, desc, unit) in enumerate(greek_data):
        row = t8.rows[idx]
        row.cells[0].text = sym
        row.cells[1].text = dash
        row.cells[2].text = desc
        row.cells[3].text = unit
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    format_run(r, font_name="Times New Roman", size_pt=10.5)

    # Populate Table 9 (ABBREVIATIONS)
    t9 = doc.tables[9]
    abbr_data = [
        ("AI", "-", "Artificial Intelligence"),
        ("API", "-", "Application Programming Interface"),
        ("ASGI", "-", "Asynchronous Server Gateway Interface"),
        ("BERT", "-", "Bidirectional Encoder Representations from Transformers"),
        ("BiLSTM", "-", "Bidirectional Long Short-Term Memory"),
        ("BoW", "-", "Bag-of-Words"),
        ("CNN", "-", "Convolutional Neural Network"),
        ("CORS", "-", "Cross-Origin Resource Sharing"),
        ("DFD", "-", "Data Flow Diagram"),
        ("DistilBERT", "-", "Distilled Bidirectional Encoder Representations from Transformers"),
        ("FN", "-", "False Negative"),
        ("FP", "-", "False Positive"),
        ("GloVe", "-", "Global Vectors for Word Representation"),
        ("HTML", "-", "HyperText Markup Language"),
        ("HTTP", "-", "HyperText Transfer Protocol"),
        ("HTTPS", "-", "HyperText Transfer Protocol Secure"),
        ("IP", "-", "Internet Protocol"),
        ("JSON", "-", "JavaScript Object Notation"),
        ("LIME", "-", "Local Interpretable Model-agnostic Explanations"),
        ("LR", "-", "Logistic Regression"),
        ("LSTM", "-", "Long Short-Term Memory"),
        ("ML", "-", "Machine Learning"),
        ("NFKD", "-", "Normalization Form Compatibility Decomposition (Unicode)"),
        ("NLP", "-", "Natural Language Processing"),
        ("OTP", "-", "One-Time Password"),
        ("PCA", "-", "Principal Component Analysis"),
        ("REST", "-", "Representational State Transfer"),
        ("RF", "-", "Random Forest"),
        ("SDG", "-", "Sustainable Development Goals"),
        ("SMOTE", "-", "Synthetic Minority Over-sampling Technique"),
        ("SOC", "-", "Security Operations Center"),
        ("SVM", "-", "Support Vector Machine"),
        ("TF-IDF", "-", "Term Frequency - Inverse Document Frequency"),
        ("TLD", "-", "Top-Level Domain"),
        ("TN", "-", "True Negative"),
        ("TP", "-", "True Positive"),
        ("UI", "-", "User Interface"),
        ("URL", "-", "Uniform Resource Locator"),
        ("XAI", "-", "Explainable Artificial Intelligence")
    ]
    while len(t9.rows) < len(abbr_data):
        t9.add_row()
    for idx, (abbr, dash, desc) in enumerate(abbr_data):
        row = t9.rows[idx]
        row.cells[0].text = abbr
        row.cells[1].text = dash
        row.cells[2].text = desc
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    format_run(r, font_name="Times New Roman", size_pt=10.5)

    print("Front matter and lists updated successfully.")

print("update_front_matter_and_lists ready.")

def remove_placeholder_body_paragraphs(doc):
    """Remove body placeholder paragraphs after the front matter section break (Section 2)."""
    print("Pruning placeholder body paragraphs from template...")
    sect_paras = [p for p in doc.paragraphs if p._p.xpath('.//w:sectPr')]
    if len(sect_paras) >= 2:
        p_sec2_end = sect_paras[1]
        after_paras = []
        found = False
        for p in doc.paragraphs:
            if found:
                after_paras.append(p)
            elif p._p == p_sec2_end._p:
                found = True
        print(f"Removing {len(after_paras)} placeholder body paragraphs after front matter section break...")
        for p in after_paras:
            p._p.getparent().remove(p._p)
    else:
        print("Warning: Could not identify second sectPr paragraph; falling back to index 128")
        while len(doc.paragraphs) > 128:
            p_to_del = doc.paragraphs[-1]
            p_to_del._p.getparent().remove(p_to_del._p)

def rebuild_all_body_chapters(doc):
    """Rebuild all body chapters with complete subsections, figures, tables, and references."""
    print("Building Chapter 1: Introduction...")
    add_chap_head(doc, 1, "INTRODUCTION")
    for sec in CHAPTER_1_SECTIONS:
        add_h2(doc, sec["num"], sec["title"])
        for text in sec["content"]:
            add_p(doc, text)
        if "bullets" in sec:
            for b_title, b_body in sec["bullets"]:
                add_bullet_item(doc, b_title, b_body)
        if "subsections" in sec:
            for sub in sec["subsections"]:
                add_h3(doc, sub["num"], sub["title"])
                for s_text in sub["content"]:
                    add_p(doc, s_text)

    print("Building Chapter 2: Literature Review...")
    add_chap_head(doc, 2, "LITERATURE REVIEW")
    add_h2(doc, "2.1", "INTRODUCTION")
    add_p(doc, CHAPTER_2_TEXT["intro"])
    for title, text in CHAPTER_2_TEXT["subsections"]:
        if title.startswith("2.1.1"):
            add_h3(doc, "2.1.1", title.split("\t")[1])
            add_p(doc, text)

    add_h2(doc, "2.2", "REVIEW OF EXISTING RESEARCH WORKS")
    for title, text in CHAPTER_2_TEXT["subsections"]:
        if not title.startswith("2.1.1"):
            num, sub_title = title.split("\t")
            add_h3(doc, num, sub_title)
            add_p(doc, text)

    add_h2(doc, "2.3", "COMPARATIVE ANALYSIS OF EXISTING APPROACHES")
    add_p(doc, (
        "To establish a consolidated empirical perspective, Table 2.1 presents a comprehensive comparative synthesis "
        "of all twenty-five reviewed research papers, detailing the underlying methodologies, core algorithmic contributions, "
        "reported evaluation metrics, and observed operational limitations. Reference citations correspond directly to the approved literature index."
    ))
    lit_headers = ["Ref.", "Authors & Year", "Paper Title", "Methods Used", "Key Findings", "Limitations"]
    lit_widths = [0.55, 1.25, 1.55, 1.35, 1.25, 1.05]
    add_tbl(doc, lit_headers, LITERATURE_TABLE_2_1_DATA, lit_widths, "Consolidated Comparative Analysis of the 25 Reviewed Literature Papers", "2.1")

    add_p(doc, "Furthermore, Table 2.2 categorizes the reviewed methodologies into six distinct technological paradigms, observing their respective trade-offs.")
    cat_headers = ["Methodological Category", "Key Reference Papers", "Representative Algorithms & Features", "Empirical Observation & Trade-offs"]
    cat_widths = [1.5, 1.2, 2.3, 2.0]
    add_tbl(doc, cat_headers, LITERATURE_TABLE_2_2_DATA, cat_widths, "Categorization of Detection Approaches in Reviewed Literature", "2.2")

    add_h2(doc, "2.4", "RESEARCH GAP")
    add_p(doc, (
        "A critical analysis of the consolidated literature reveals substantial unresolved challenges that prevent existing systems "
        "from operating effectively in real-world social media moderation workflows. Six dominant research gaps (G1 to G6) were identified:"
    ))
    add_h3(doc, "2.4.1", "Lack of Severity Classification (G1)")
    add_p(doc, "The vast majority of existing detection models treat cyberbullying strictly as a binary outcome (bullying vs. non-bullying). Only three of the twenty-five surveyed works attempt any grading of severity. Without granular severity differentiation, moderation teams cannot prioritize urgent interventions or triage life-threatening crises.")

    add_h3(doc, "2.4.2", "Narrow Language Coverage & Lack of Tanglish Support (G2)")
    add_p(doc, "Existing cyberbullying datasets and models are overwhelmingly focused on standard English text. While a few recent studies explore regional Indic languages like Bengali [15] and Hindi/Marathi [16], none address code-mixed Tamil-English (Tanglish), which is the dominant mode of online communication among millions of social media users in Tamil Nadu.")

    add_h3(doc, "2.4.3", "Severe Class Imbalance in Fine-Grained Severity (G3)")
    add_p(doc, "Real-world social media datasets exhibit extreme class imbalance, where severe threats and acute bullying instances comprise less than 5% of the overall volume. Conventional training objectives cause models to collapse toward the majority non-bullying class, resulting in dismal recall for rare high-severity incidents.")

    add_h3(doc, "2.4.4", "Vulnerability to Slang, Sarcasm, and Leet Obfuscation (G4)")
    add_p(doc, "Perpetrators deliberately evade lexical moderation filters by employing leet-code substitutions ('cl1ck n0w', 'p@ssw0rd'), character elongation ('urgenttt', 'clickkk'), and evolving colloquial slang. Standard tokenizers and fixed embeddings fail to parse these obfuscations accurately.")

    add_h3(doc, "2.4.5", "Inconsistent Evaluation Benchmarks and Lack of Reproducibility (G5)")
    add_p(doc, "Cross-domain empirical surveys indicate that state-of-the-art models suffer performance drops between 15% and 30% when evaluated outside their original training domain. Inconsistent label definitions, varying data split strategies, and data leakage during preprocessing hinder genuine comparability.")

    add_h3(doc, "2.4.6", "High Architectural Complexity and Absence of Actionable Tools (G6)")
    add_p(doc, "Contemporary research heavily prioritizes massive transformer ensembles that demand immense computational resources and introduce latency penalties of hundreds of milliseconds. Furthermore, very few works deliver a functional, deployable user interface or API for practical content moderation review.")

    add_h2(doc, "2.5", "SUMMARY AND CONCLUSIONS FROM THE LITERATURE REVIEW")
    add_p(doc, (
        "In summary, the literature demonstrates that while machine learning and pre-trained transformers achieve high predictive accuracy on "
        "standardized English benchmark corpora, existing systems exhibit critical blind spots in real-world deployment. Specifically, the overwhelming "
        "majority of detectors produce only binary outputs, neglect code-mixed linguistic formats such as Tanglish, remain susceptible to deliberate "
        "character obfuscations, and generate catastrophic false alarms on benign cybersecurity awareness dialogues. Table 2.3 maps these identified gaps directly to our architectural solutions."
    ))
    gap_headers = ["Gap ID", "Identified Academic Limitation in Existing Literature", "Engineered Response in Proposed Project Framework"]
    gap_widths = [0.8, 3.2, 3.0]
    add_tbl(doc, gap_headers, LITERATURE_TABLE_2_3_DATA, gap_widths, "Mapping of Research Gaps to the Proposed System Architecture", "2.3")

    print("Building Chapter 3: Proposed Methodology...")
    add_chap_head(doc, 3, "PROPOSED METHODOLOGY")
    add_h2(doc, "3.1", "OVERVIEW OF THE PROPOSED APPROACH")
    add_p(doc, (
        "The proposed system establishes a robust, interpretable, and high-throughput multi-tier framework designed to detect both cyberbullying "
        "harassment and code-mixed cybersecurity threats in real-time social networking text. The pipeline integrates multi-stage text normalization, "
        "language and code-mixing identification, statistical feature engineering, machine learning baselines, fine-tuned transformer inference, "
        "contextual intent validation, URL vulnerability scoring, and explainable AI token attribution."
    ))
    add_h3(doc, "3.1.1", "Pipeline Architecture and Design Principles")
    add_p(doc, (
        "The architectural philosophy rests on four core design tenets: (i) Zero Breaking Changes – preserving complete backward compatibility with "
        "standard cyberbullying classification models and schemas; (ii) Multilingual Resilience – native parsing for English, colloquial Tanglish, and code-mixed tokens; "
        "(iii) Explainability – transparent token-level feature attribution ensuring moderation accountability; and (iv) Sub-5ms Operational Throughput – ultra-low "
        "execution latency enabling live inline message filtering."
    ))

    add_h2(doc, "3.2", "REQUIREMENTS ANALYSIS")
    add_h3(doc, "3.2.1", "Functional Requirements")
    add_bullet_item(doc, "FR-1: Real-Time Text Inference", "The system shall ingest raw textual strings via RESTful endpoints and deliver structured classification payloads within 50 milliseconds.")
    add_bullet_item(doc, "FR-2: Four-Level Severity Grading", "The engine shall evaluate detected threat signals and map overall risk to four explicit severity categories: None, Low, Medium, and High (Critical).")
    add_bullet_item(doc, "FR-3: Code-Mixed Normalization", "The system shall detect Tanglish tokens and resolve colloquial spelling variants (e.g., 'epdi' -> 'eppadi') to canonical lexical roots.")
    add_bullet_item(doc, "FR-4: Obfuscation & Leet-Code Decryption", "The system shall detect and normalize leet substitutions (e.g., 'cl1ck n0w' -> 'click now', 'p@ssw0rd' -> 'password') and elongated character sequences.")
    add_bullet_item(doc, "FR-5: Safe Awareness Exemption", "The engine shall recognize educational and advisory cybersecurity discourses (e.g., 'Never share your OTP') and bypass threat penalties to maintain zero false positives.")
    add_bullet_item(doc, "FR-6: URL Threat Heuristics", "The system shall extract URLs and evaluate risk factors including non-HTTPS protocols, IP address domains, link shorteners, and punycode strings.")
    add_bullet_item(doc, "FR-7: Explainable Token Heatmap", "The system shall compute token attribution weights and render color-coded HTML visualizations indicating abusive vs. supportive terms.")
    add_bullet_item(doc, "FR-8: Dynamic Rule Administration", "Authorized moderators shall have the capability to create, update, and toggle custom threat rules in the database without requiring server restarts.")

    add_h3(doc, "3.2.2", "Non-Functional Requirements")
    add_bullet_item(doc, "NFR-1: Throughput and Latency", "The core threat analysis engine shall maintain an average execution latency of under 5 milliseconds per message under standard CPU server loads.")
    add_bullet_item(doc, "NFR-2: Scalability and Concurrency", "The backend shall utilize an asynchronous ASGI architecture (FastAPI + Uvicorn) capable of handling concurrent multi-client requests.")
    add_bullet_item(doc, "NFR-3: Data Integrity and Reliability", "All predictions, normalized texts, and human moderator review actions shall be persisted in ACID-compliant relational databases with connection pooling.")
    add_bullet_item(doc, "NFR-4: Usability", "The user interface shall present clean visual indicators, color-coded risk badges, and interactive inspection tools complying with modern SOC analyst standards.")

    add_h2(doc, "3.3", "DATA COLLECTION")
    add_h3(doc, "3.3.1", "Cyberbullying Benchmark Corpora")
    add_p(doc, (
        "The primary cyberbullying classification model was trained and evaluated on a standardized social media corpus compiled from Twitter, "
        "Wikipedia talk pages, and Formspring dialogues. The dataset encompasses diverse manifestations of online toxicity, including personal attacks, "
        "identity-based hate speech, aggressive profanity, and benign social conversations. Class distribution analysis and text length profiling were conducted "
        "to ensure robust statistical modeling without sample bias."
    ))
    add_fig(doc, "notebooks/figures/class_distribution.png", "Class Distribution of the Cyberbullying Benchmark Dataset", "3.1", width_in=5.2)
    add_fig(doc, "notebooks/figures/text_length_distribution.png", "Distribution of Text Message Lengths (Character and Token Counts)", "3.2", width_in=5.4)

    add_h3(doc, "3.3.2", "English and Tanglish Threat Lexicons and Pattern Rules")
    add_p(doc, (
        "To support V2 threat detection, extensive domain lexicons were curated covering eight major attack vectors: Credential Harvesting, Financial Fraud, "
        "Phishing, Urgency Manipulation, Malware, Social Engineering, and Impersonation. The lexicon incorporates over 150 specialized English terms and 80+ "
        "authentic Tanglish phrases reflecting colloquial Tamil-English internet slang (e.g., 'otp sollu', 'account block aagum', 'gpay anuppu')."
    ))

    add_h2(doc, "3.4", "DATA / INPUT PROCESSING")
    add_h3(doc, "3.4.1", "Noise Removal, Demojization, and Negation-Preserving Filtering")
    add_p(doc, (
        "The text preprocessing pipeline is executed through a sequence of deterministic transformations: (1) Lowercasing to ensure case invariance; "
        "(2) URL and HTML tag extraction via regex pattern matching; (3) Emoji conversion using the Python emoji library into descriptive text descriptors "
        "(e.g., ':enraged_face:'); (4) Slang normalization via a 500-term dictionary; and (5) Selective stopword filtering that strictly preserves negation terms "
        "('not', 'never', 'no', 'cannot', 'neither') to prevent distorting negative sentiment polarity."
    ))
    add_fig(doc, "notebooks/figures/top20_words_1.png", "Top 20 Frequently Occurring Linguistic Tokens in Cyberbullying Instances", "3.3", width_in=5.2)
    add_fig(doc, "notebooks/figures/top20_words_0.png", "Top 20 Frequently Occurring Linguistic Tokens in Non-Bullying Instances", "3.4", width_in=5.2)

    add_h3(doc, "3.4.2", "Leet-Code Conversion and Tanglish Normalization")
    add_p(doc, (
        "To counter deliberate evasion tactics, an advanced normalization module applies character substitution mappings: digits and symbols surrounded "
        "by letters are mapped to their phonetic alphabetic equivalents (e.g., '0'->'o', '1'->'i', '3'->'e', '@'->'a', '$'->'s'). Repeated character elongations "
        "(three or more consecutive identical characters) are collapsed to two characters (e.g., 'urgenttt' -> 'urgent', 'clickkk' -> 'click'). "
        "Furthermore, colloquial Tanglish spelling variations are mapped to canonical root forms via an associative lookup table (e.g., 'epdi' / 'eppdi' -> 'eppadi', "
        "'anupu' / 'anupunga' -> 'anuppunga'). Both the raw original text and normalized text are preserved for complete auditability."
    ))

    add_h2(doc, "3.5", "METHODOLOGY")
    add_h3(doc, "3.5.1", "Statistical Feature Extraction via TF-IDF (Unigram and Bigram)")
    add_p(doc, (
        "Cleaned text strings are converted into numerical feature matrices using Term Frequency - Inverse Document Frequency (TF-IDF) vectorization. "
        "To capture contextual phrase structures alongside individual words, unigrams and bigrams (ngram_range = (1, 2)) are extracted with sublinear term-frequency scaling. "
        "The TF-IDF weight for a term t in document d within corpus D is computed as:"
    ))
    add_p(doc, "TF-IDF(t, d, D) = TF(t, d) × ln[(1 + |D|) / (1 + DF(t, D))] + 1", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True)
    add_p(doc, (
        "The feature matrix is capped at the top 5,000 most informative n-grams. To prevent data leakage, the vectorizer vocabulary and IDF weights "
        "are fitted exclusively on the training partition and subsequently applied to transform testing and live inference inputs."
    ))

    add_h3(doc, "3.5.2", "Baseline Machine Learning Models (Logistic Regression, SVM, RF)")
    add_p(doc, (
        "To establish rigorous empirical baselines, three supervised classifiers were implemented with balanced class weighting: "
        "(1) L2-regularized Logistic Regression utilizing the sigmoid activation function; (2) Linear Support Vector Machine maximizing the separating hyperplane margin; "
        "and (3) Random Forest ensemble comprising 100 decision trees. The class weights are computed inversely proportional to class frequencies:"
    ))
    add_p(doc, "w_j = N / (K × N_j)", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True)
    add_p(doc, "where N represents the total sample count, K represents the number of classes (2), and N_j is the frequency of class j.")

    add_h3(doc, "3.5.3", "Deep Sequence Modeling with Bidirectional LSTM (BiLSTM)")
    add_p(doc, (
        "To capture sequential token dependencies and long-term semantic context, a deep Bidirectional Long Short-Term Memory (BiLSTM) network was developed. "
        "The model comprises an embedding layer mapping token indices to 100-dimensional continuous vectors, followed by two stacked BiLSTM layers with hidden dimension "
        "h = 128 and dropout regularization (p = 0.3). The forward and backward hidden state vectors are concatenated to yield a 256-dimensional contextual representation, "
        "which is projected through fully connected dense layers with ReLU activation to generate softmax class probabilities."
    ))

    add_h3(doc, "3.5.4", "Transfer Learning with Fine-Tuned DistilBERT Transformer")
    add_p(doc, (
        "To achieve maximum predictive accuracy, a pre-trained DistilBERT architecture ('distilbert-base-uncased', 66 million parameters) was fine-tuned for sequence classification. "
        "DistilBERT retains 97% of BERT's language comprehension capabilities while operating 60% faster with a 40% reduced memory footprint. Fine-tuning was executed "
        "using HuggingFace Trainer with an AdamW optimizer (learning rate = 2e-5, warmup ratio = 0.1, weight decay = 0.01) and a custom WeightedTrainer class incorporating "
        "class-weighted Cross-Entropy Loss to counter dataset imbalance."
    ))

    add_h3(doc, "3.5.5", "Context-Aware Intent Engine, Fuzzy Matching, and URL Threat Analysis")
    add_p(doc, (
        "Cybersecurity threat identification operates through a rule-augmented intent engine. To overcome typographic errors and deliberate obfuscation, token matching "
        "employs Levenshtein edit distance, permitting up to 2 character substitutions for terms exceeding 4 characters. Concurrently, embedded URLs are extracted and scored "
        "across multiple vulnerability dimensions: non-HTTPS unencrypted protocols (+20 penalty), direct IP address hosts (+50 penalty), URL shorteners masking destinations (+30 penalty), "
        "suspicious top-level domains (+35 penalty), and punycode strings (+45 penalty)."
    ))

    add_h3(doc, "3.5.6", "Multi-Level Severity and Weighted Risk Scoring Engine")
    add_p(doc, (
        "The engine computes a composite Cybersecurity Risk Score (0 to 100) by aggregating signals from URL risks, credential requests, financial demands, urgency markers, "
        "and dynamic database rules. Crucially, a context-adjustment filter checks for action verbs ('send', 'share', 'verify', 'click'): if credential terms appear without "
        "action verbs or urgency markers, the score is capped at 40 to prevent false alarms. The composite score is mapped to a four-tier severity scale:"
    ))
    add_p(doc, "Severity = { SAFE (0–20),  LOW (21–40),  MEDIUM (41–60),  HIGH / CRITICAL (61–100) }", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True)

    add_h3(doc, "3.5.7", "Model Explainability via LIME Token Attribution")
    add_p(doc, (
        "To provide operational transparency, Local Interpretable Model-agnostic Explanations (LIME) were integrated. The explainer generates perturbed variants of the input text "
        "by systematically ablating individual words and measuring the posterior probability shift. The resulting feature importance weights indicate the exact degree to which each token "
        "contributes toward cyberbullying (positive weight, highlighted in red) or toward neutral discourse (negative weight, highlighted in green)."
    ))

    add_h2(doc, "3.6", "TOOLS AND TECHNOLOGIES")
    add_p(doc, "The comprehensive hardware, operating system, runtime, library, and framework stack utilized across development and testing is detailed in Table 3.1.")
    env_headers = ["Infrastructure Layer", "Hardware / Software Specifications", "Role in Proposed Framework Architecture"]
    env_widths = [1.8, 2.7, 2.5]
    add_tbl(doc, env_headers, METHODOLOGY_TABLE_3_1_DATA, env_widths, "Hardware and Software Environment Specifications", "3.1")

    add_h2(doc, "3.7", "EVALUATION APPROACH")
    add_p(doc, (
        "The performance of the framework is evaluated comprehensively using standardized multi-class statistical metrics on an independent 20% test partition: "
        "Accuracy, Macro-Averaged Precision, Macro-Averaged Recall, Macro-Averaged F1-Score, Cohen's Kappa coefficient (measuring inter-class agreement), "
        "and Confusion Matrix analysis. Furthermore, inference latency execution benchmarks (average latency and 95th percentile latency over consecutive requests) "
        "are measured to validate real-time operational readiness."
    ))

    print("Building Chapter 4: System Design...")
    add_chap_head(doc, 4, "SYSTEM DESIGN")
    add_h2(doc, "4.1", "SYSTEM ARCHITECTURE")
    add_p(doc, (
        "The proposed system is structured upon a decoupled, four-tier enterprise architecture engineered for high availability, "
        "low execution latency, and seamless scalability. The four structural tiers comprise: (1) Presentation Layer – a component-driven "
        "React.js single-page application styled with Tailwind CSS; (2) Application & API Gateway Layer – an asynchronous FastAPI framework "
        "providing RESTful routing, CORS security, request latency tracking, and connection pooling; (3) AI & NLP Processing Layer – a multi-tier "
        "computational engine housing text normalizers, TF-IDF vectorizers, ML baselines, deep learning models, fuzzy URL scanners, and LIME explainers; "
        "and (4) Persistence & Data Storage Layer – an ACID-compliant relational database (SQLite/MySQL) maintaining immutable audit logs and dynamic threat rules."
    ))
    add_fig(doc, "report_figures/system_architecture.png", "Multi-Tier System Architecture of the Cyberbullying and Threat Detection Framework", "4.1", width_in=6.0)

    add_h2(doc, "4.2", "MODULE DESIGN")
    add_p(doc, "The functional capabilities of the computational engine are encapsulated into six specialized, loosely coupled modules:")
    add_h3(doc, "4.2.1", "Text Preprocessing and Normalization Module")
    add_p(doc, "Responsible for string sanitation, Unicode NFKD normalization, leet-code decoding (mapping '0'->'o', '1'->'i', '@'->'a', '$'->'s'), repeated character collapse, and canonical Tanglish root mapping.")

    add_h3(doc, "4.2.2", "Language & Code-Mixing Detection Module")
    add_p(doc, "Analyzes tokens against curated Tanglish and English marker sets to classify input language as 'English', 'Tanglish', or 'Mixed (English+Tanglish)'.")

    add_h3(doc, "4.2.3", "Feature Extraction and ML Baseline Module")
    add_p(doc, "Extracts sublinear TF-IDF unigram and bigram feature vectors (5,000 features) and performs supervised classification via class-weighted Logistic Regression, Linear SVM, and Random Forest.")

    add_h3(doc, "4.2.4", "Transformer Deep Learning Inference Engine")
    add_p(doc, "Manages in-memory cached DistilBERT and BiLSTM sequence models, computing contextual representations and class probability distributions.")

    add_h3(doc, "4.2.5", "Dynamic Threat Rules & URL Risk Engine")
    add_p(doc, "Parses multi-condition rule expressions from the database, executes fuzzy Levenshtein token matching, inspects URLs for security hazards, and enforces educational safe exemptions.")

    add_h3(doc, "4.2.6", "Explainability and Attribution Visualization Module")
    add_p(doc, "Executes single-pass vectorized batch ablation across tokens, computing word contribution weights and formatting color-coded HTML badges for human reviewer inspection.")

    add_h2(doc, "4.3", "WORKFLOW")
    add_p(doc, (
        "The end-to-end dataflow sequence begins when a user or upstream social media ingestion webhook submits a textual message to the REST API. "
        "The message passes through text normalization and language identification. If safe educational context is verified, the system immediately returns "
        "a SAFE diagnostic verdict. Otherwise, the message is evaluated simultaneously by the cyberbullying classifiers and the V2 cybersecurity threat engine. "
        "The resulting indicators and category weights are aggregated into a composite risk score (0 to 100) and mapped to a severity tier. "
        "The record is persisted in the database, and the diagnostic response is dispatched to the client and populated into the moderator review queue."
    ))
    add_fig(doc, "report_figures/workflow_pipeline.png", "End-to-End Workflow and Data Processing Pipeline", "4.2", width_in=6.0)

    add_h2(doc, "4.4", "RELEVANT DESIGN DIAGRAMS")
    add_h3(doc, "4.4.1", "Level 0 Context Data Flow Diagram (DFD)")
    add_p(doc, "Represents the global system boundary. External entities (End Users, Content Moderators, and Social Media APIs) interact with the centralized 'Cyberbullying & Threat Detection Engine' via HTTPS REST payloads, receiving structured JSON verdicts and review queues.")

    add_h3(doc, "4.4.2", "Level 1 Detailed Process Data Flow Diagram (DFD)")
    add_p(doc, "Deconstructs the core system into five sequential sub-processes: (1.0) Text Ingestion & Unicode Normalization, (2.0) Language & Intent Verification, (3.0) Feature Vectorization & Model Inference, (4.0) Severity & URL Risk Scoring, and (5.0) Database Persistence & Moderator Review Workflow.")

    add_h3(doc, "4.4.3", "Request-Response Sequence Interaction Flow")
    add_p(doc, "Traces the chronological message exchange from React client invocation to FastAPI endpoint routing, in-memory model inference, database commit, and synchronous JSON payload return within sub-5ms latency.")

    add_h2(doc, "4.5", "DATA STORAGE / DATABASE")
    add_p(doc, (
        "The persistence layer is architected using SQLAlchemy Object Relational Mapping (ORM) with automated fallback: "
        "the application automatically targets enterprise MySQL databases with connection pooling (pool_size = 5, max_overflow = 10) "
        "and gracefully fails over to a local serverless SQLite database ('data/cyberbullying.db') if external MySQL credentials are unreachable."
    ))
    add_h3(doc, "4.5.1", "Relational Schema for Cyberbullying Predictions (prediction_records)")
    add_p(doc, "Stores historical inference logs for cyberbullying classification, capturing input text, cleaned text, predicted label, confidence, and moderator review actions.")
    db_headers = ["Field Name", "Data Type", "Constraints", "Operational Functional Description"]
    db_widths = [1.5, 1.1, 1.8, 2.6]
    add_tbl(doc, db_headers, SYSTEM_DESIGN_TABLE_4_1_DATA, db_widths, "Database Schema for Prediction Records (V1 Cyberbullying)", "4.1")

    add_h3(doc, "4.5.2", "Relational Schema for Threat Detections (threat_detection_records)")
    add_p(doc, "Maintains comprehensive audit logs for cybersecurity threat detections, storing original and normalized texts, detected language, risk score, severity tier, categories, indicators, and recommendations.")

    add_h3(doc, "4.5.3", "Dynamic Threat Rules and Category Weights (threat_rules)")
    add_p(doc, "Defines active pattern rules, target language filters, category mappings, and risk score contributions that can be adjusted dynamically at runtime.")
    rule_headers = ["Threat Category", "Severity Tier", "Risk Score Contribution", "Target Behavioral Indicators & Lexicons"]
    rule_widths = [1.8, 1.3, 1.4, 2.5]
    add_tbl(doc, rule_headers, SYSTEM_DESIGN_TABLE_4_2_DATA, rule_widths, "Dynamic Rule Categories and Threat Classification Weights", "4.2")

    add_h2(doc, "4.6", "USER INTERFACE / HARDWARE")
    add_h3(doc, "4.6.1", "React.js SOC Analyst Dashboard Interface")
    add_p(doc, "Presents an interactive Security Operations Center (SOC) dashboard built with React 18 and Tailwind CSS, featuring live input testing, color-coded severity badges, and real-time threat radar visualizations.")

    add_h3(doc, "4.6.2", "Moderator Queue & Action Workflow (Confirm / Overturn)")
    add_p(doc, "Provides content reviewers with an organized feed of flagged messages, displaying confidence scores, risk categories, and one-click actions to confirm or overturn automated flags.")

    add_h3(doc, "4.6.3", "Hardware and Server Deployment Specifications")
    add_p(doc, "Specifies deployment requirements for edge gateways and central servers, ensuring minimum memory allocations (8GB RAM) and CPU cores (4 cores) to handle 500+ requests per second.")

    print("Building Chapter 5: System Implementation...")
    add_chap_head(doc, 5, "SYSTEM IMPLEMENTATION")
    add_h2(doc, "5.1", "EXPERIMENTAL SETUP")
    add_h3(doc, "5.1.1", "Hardware Environment and Compute Infrastructure")
    add_p(doc, "Development was executed on a system powered by an Intel Core i7-12700H processor (14 cores, 20 threads), 16 GB DDR5 4800 MHz RAM, and an NVIDIA GeForce RTX 3060 Laptop GPU with 6GB GDDR6 VRAM.")

    add_h3(doc, "5.1.2", "Software Runtime, Libraries, and Framework Dependencies")
    add_p(doc, "Built on 64-bit Windows 11 with Python 3.14.0, utilizing PyTorch 2.5, HuggingFace Transformers 4.48, Scikit-Learn 1.6, FastAPI 0.115, Uvicorn, and React 18 with Vite.")

    add_h2(doc, "5.2", "PRELIMINARY IMPLEMENTATION")
    add_h3(doc, "5.2.1", "NLP Cleaning and Feature Vectorization Pipeline Execution")
    add_p(doc, "Implemented chainable preprocessing in TextCleaner. Benchmarks confirmed that 1,000 raw conversational messages are cleaned and transformed via TF-IDF in under 180ms.")

    add_h3(doc, "5.2.2", "Baseline Classifiers and DistilBERT Fine-Tuning Execution")
    add_p(doc, "Trained baseline ML models using stratified 5-fold cross-validation. Fine-tuned DistilBERT for 4 epochs using AdamW optimizer and class-weighted Cross-Entropy Loss.")

    add_h3(doc, "5.2.3", "Real-Time RESTful API Gateway Implementation (FastAPI)")
    add_p(doc, "Constructed FastAPI application with asynchronous lifespan handlers to pre-warm models and database connection pools at startup, eliminating cold-start latency spikes.")

    add_h3(doc, "5.2.4", "React SOC Analyst Dashboard and Moderator Review Workflow")
    add_p(doc, "Developed interactive React components that execute asynchronous REST calls to '/api/v2/threat-detect' and render dynamic threat indicators with token highlight overlays.")

    add_h2(doc, "5.3", "CHALLENGES ENCOUNTERED")
    add_h3(doc, "5.3.1", "Severe Class Imbalance across Severity Tiers")
    add_p(doc, "High-severity threats occur in less than 5% of natural social discourses. To resolve this, inverse-class frequency loss weights were integrated into model training, ensuring sensitive detection of critical threats.")

    add_h3(doc, "5.3.2", "Orthographic and Phonetic Variability in Code-Mixed Tanglish")
    add_p(doc, "Unstandardized spelling produced immense vocabulary fragmentation. A canonical root mapping dictionary and fuzzy Levenshtein matching were built to unify variations (e.g., 'epdi' / 'eppdi' -> 'eppadi').")

    add_h3(doc, "5.3.3", "Eliminating False Positives in Educational Security Discussions")
    add_p(doc, "Keyword-matching flagged safe educational discussions ('Never share your OTP') as malicious attacks. An educational exemption filter was engineered to detect safe grammatical constructions, guaranteeing zero false positives.")

    add_h3(doc, "5.3.4", "Execution Latency vs. Deep Transformer Model Accuracy")
    add_p(doc, "While DistilBERT achieves high contextual accuracy, CPU inference requires ~28ms. A dual-engine design was established where the lightweight rule/baseline engine evaluates messages in ~1.44ms, reserving heavy transformer processing for ambiguous edge cases.")

    print("Building Chapter 6: Results and Discussion...")
    add_chap_head(doc, 6, "RESULTS AND DISCUSSION")
    add_h2(doc, "6.1", "OBSERVATIONS")
    add_h3(doc, "6.1.1", "Quantitative Evaluation of Baseline and Deep Learning Models")
    add_p(doc, (
        "Table 6.1 reports the quantitative benchmark comparison across five evaluated classification architectures evaluated on the identical 20% test partition. "
        "All models were evaluated using Accuracy, Precision, Recall, Macro-F1, Cohen's Kappa, and mean inference latency per request."
    ))
    res_headers = ["Classification Architecture", "Accuracy", "Precision", "Recall", "Macro-F1", "Cohen's Kappa", "Mean Latency"]
    res_widths = [2.2, 0.8, 0.8, 0.8, 0.8, 0.9, 0.9]
    add_tbl(doc, res_headers, RESULTS_TABLE_6_1_DATA, res_widths, "Overall Quantitative Performance Benchmark Across Models", "6.1")
    add_fig(doc, "report_figures/model_comparison.png", "Comparative Performance Benchmark Across Machine Learning and Deep Learning Models", "6.1", width_in=5.8)

    add_h3(doc, "6.1.2", "Class-Wise Performance for Four-Level Severity Classification")
    add_p(doc, (
        "To evaluate fine-grained threat grading, Table 6.2 presents the class-wise precision, recall, and F1-scores across the four severity tiers: "
        "None (Safe), Low, Medium, and High (Critical). The model maintains high recall (0.9130) on the critical High Severity tier, ensuring severe threats are intercepted."
    ))
    sev_headers = ["Severity Classification Tier", "Precision", "Recall", "F1-Score", "Support", "Target Behavioral Profile"]
    sev_widths = [1.8, 0.8, 0.8, 0.8, 0.8, 2.0]
    add_tbl(doc, sev_headers, RESULTS_TABLE_6_2_DATA, sev_widths, "Class-Wise Performance Metrics for Four-Level Severity Classification", "6.2")
    add_fig(doc, "report_figures/confusion_matrix.png", "Confusion Matrix Heatmap for Four-Level Severity Classification", "6.2", width_in=4.8)

    add_h3(doc, "6.1.3", "Inference Latency and Execution Profiling (Sub-5ms Analysis)")
    add_p(doc, (
        "Execution profiling was performed across 100 consecutive requests to measure execution bottlenecks across individual pipeline sub-components. "
        "As detailed in Table 6.3, the entire V2 threat analysis pipeline completes in an average of 1.44 milliseconds per message."
    ))
    lat_headers = ["Pipeline Component Sub-Task", "Algorithmic Operations & Implementations", "Execution Latency", "% Time"]
    lat_widths = [2.2, 2.7, 1.2, 0.9]
    add_tbl(doc, lat_headers, RESULTS_TABLE_6_3_DATA, lat_widths, "Component-Wise Execution Latency Profiling", "6.3")

    add_h3(doc, "6.1.4", "Qualitative Evaluation and Explainability Case Studies")
    add_p(doc, (
        "Qualitative evaluation confirmed the efficacy of the LIME explainer and intent engine across challenging operational scenarios:\n"
        "• Case 1 (High-Risk Mixed Tanglish): 'Bro urgent ah OTP send pannu, account block aagum.' → Language: Mixed (English+Tanglish); "
        "Risk Score: 100 (CRITICAL); Categories: CREDENTIAL_THEFT, URGENCY_MANIPULATION, FINANCIAL_FRAUD; Indicators: 'otp', 'otp send', 'urgent', 'account block aagum'.\n"
        "• Case 2 (Obfuscated Leet Phishing): 'Urgennttt clickkk n0w cl1ck here to verify p@ssw0rd!' → Normalized: 'urgent click now click here to verify password'; "
        "Risk Score: 85 (CRITICAL); Indicators: 'verify password', 'click now'.\n"
        "• Case 3 (Zero False Positive Security Discussion): 'Never share your OTP or password with anyone for safety.' → Severity: SAFE (Score: 5); "
        "Indicators: 'Educational / Awareness Context'."
    ))

    add_h2(doc, "6.2", "DISCUSSION AND FINDINGS")
    add_h3(doc, "6.2.1", "Contextual Embeddings vs. Computational Efficiency of ML Baselines")
    add_p(doc, "While DistilBERT achieved the highest overall F1-score (0.9680), class-weighted Logistic Regression reached 0.9210 while running 20 times faster (1.42ms vs 28.5ms), affirming that linear models over TF-IDF n-grams remain exceptionally practical for high-throughput edge inspection.")

    add_h3(doc, "6.2.2", "Efficacy of the Rule-Augmented Intent Engine in Code-Mixed Contexts")
    add_p(doc, "Pure ML classifiers struggle on code-mixed Tanglish due to limited annotated training resources. Coupling statistical models with canonical normalization and dynamic rule matching resolved dialectal ambiguities effectively.")

    add_h3(doc, "6.2.3", "Eradication of False Positives in Educational Security Discussions")
    add_p(doc, "Syntactic intent filtering proved crucial for operational deployment. Eliminating false alarms on security awareness statements prevents moderator fatigue and builds trust in automated moderation systems.")

    add_h3(doc, "6.2.4", "Actionability and Operational Value of Four-Level Severity Grading")
    add_p(doc, "Categorizing messages into None, Low, Medium, and High enables content moderation platforms to dynamically route critical threats to senior reviewers immediately, transforming unmanageable queues into prioritized operational workflows.")

    print("Building Chapter 7: Conclusion...")
    add_chap_head(doc, 7, "CONCLUSION")
    add_h2(doc, "7.1", "SUMMARY")
    add_p(doc, (
        "This project successfully developed, evaluated, and deployed a production-grade Real-Time Cyberbullying Detection and Severity Classification "
        "Framework for social networking platforms. By combining robust NLP text normalization (Unicode NFKD, leet decoding, character de-duplication, "
        "and Tanglish root mapping), statistical TF-IDF features, class-weighted machine learning baselines, deep sequence models (BiLSTM), fine-tuned "
        "DistilBERT transformers, and a rule-augmented intent engine, the framework overcomes the critical limitations of prior systems. "
        "The system replaces coarse binary classification with an actionable four-tier severity grading (None, Low, Medium, High / Critical) mapped to a continuous "
        "0–100 risk score. With an average execution latency of ~1.44 ms, zero false positives on educational discussions, transparent LIME token attributions, "
        "and an interactive React SOC dashboard, the system provides a comprehensive, scalable decision-support solution for modern digital platforms."
    ))

    add_h2(doc, "7.2", "FUTURE ENHANCEMENTS")
    add_h3(doc, "7.2.1", "Multimodal Vision-Language Expansion (Images, Memes, Video)")
    add_p(doc, "Phase-II development will integrate Vision Transformers (ViT) and CLIP embeddings to jointly analyze offensive multimodal memes, abusive video comments, and image-embedded typography.")

    add_h3(doc, "7.2.2", "Privacy-Preserving Federated Learning Deployment")
    add_p(doc, "Integrating federated learning aggregation protocols (as investigated in [14]) will enable collaborative model training across user client devices without transmitting raw private messages to central servers.")

    add_h3(doc, "7.2.3", "Expansion to Pan-Indic Regional Code-Mixed Languages")
    add_p(doc, "Expanding the morphological dictionaries and rule engines to encompass additional Indian code-mixed dialects, including Hinglish (Hindi-English), Manglish (Malayalam-English), and Telugish (Telugu-English).")

    print("Appending List of Publications...")
    doc.add_page_break()
    p_pub_head = doc.add_paragraph()
    p_pub_head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_pub_head.paragraph_format.space_before = Pt(18)
    p_pub_head.paragraph_format.space_after = Pt(18)
    r_pub_h = p_pub_head.add_run("LIST OF PUBLICATIONS")
    format_run(r_pub_h, size_pt=14, bold=True)

    p_pub1 = doc.add_paragraph()
    p_pub1.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_pub1.paragraph_format.space_after = Pt(8)
    r_pub1 = p_pub1.add_run(
        "1. Ezhil Anand V, Mohamed Abu Fahad A, and Dr. A. Gnanabaskaran, “A Real-Time Hybrid NLP Framework for Graded "
        "Cyberbullying Severity and Code-Mixed Cybersecurity Threat Detection in Social Networks,” Manuscript under preparation "
        "for submission to IEEE Access / Springer Discover Computing (2026–2027)."
    )
    format_run(r_pub1, size_pt=12)

    print("Appending References...")
    doc.add_page_break()
    p_ref_head = doc.add_paragraph()
    p_ref_head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ref_head.paragraph_format.space_before = Pt(18)
    p_ref_head.paragraph_format.space_after = Pt(18)
    r_ref_h = p_ref_head.add_run("REFERENCES")
    format_run(r_ref_h, size_pt=14, bold=True)

    for ref_str in ALL_25_REFERENCES:
        p_ref = doc.add_paragraph()
        p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_ref.paragraph_format.space_before = Pt(0)
        p_ref.paragraph_format.space_after = Pt(6)
        p_ref.paragraph_format.line_spacing = 1.15
        r_ref = p_ref.add_run(ref_str)
        format_run(r_ref, size_pt=11)

    print("Appending Appendix 1...")
    doc.add_page_break()
    p_app_head = doc.add_paragraph()
    p_app_head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_app_head.paragraph_format.space_before = Pt(18)
    p_app_head.paragraph_format.space_after = Pt(18)
    r_app_h = p_app_head.add_run("APPENDIX 1")
    format_run(r_app_h, size_pt=14, bold=True)

    add_h2(doc, "A.1", "REST API ENDPOINT SPECIFICATIONS")
    add_p(doc, "The FastAPI backend exposes the following documented production REST endpoints:")
    add_bullet_item(doc, "POST /api/v2/threat-detect", "Primary real-time endpoint for English and Tanglish cybersecurity threat analysis, returning normalized text, risk score (0–100), severity, categories, and recommendation.")
    add_bullet_item(doc, "POST /api/v2/threat-detect/batch", "High-throughput endpoint accepting a JSON array of messages for parallelized threat analysis.")
    add_bullet_item(doc, "GET /api/v2/threat-history", "Retrieves persisted threat detection logs with query filters for severity (HIGH, CRITICAL, SAFE) and language.")
    add_bullet_item(doc, "GET /api/v2/rules & POST /api/v2/rules", "Dynamic management endpoints allowing authorized moderators to list, add, or toggle pattern rules at runtime.")
    add_bullet_item(doc, "POST /predict?explain=true", "Preserved V1 cyberbullying classification endpoint returning binary prediction and LIME token attribution HTML.")
    add_bullet_item(doc, "GET /history & PATCH /history/{id}", "Auditing endpoints for reviewing cyberbullying prediction logs and recording moderator review actions ('confirmed', 'overturned').")

    add_h2(doc, "A.2", "SAMPLE TEST PAYLOADS AND REAL-TIME DIAGNOSTIC RESPONSES")
    add_p(doc, (
        "Sample 1: Real-Time High-Risk Mixed Tanglish Attack\n"
        "• Request Body: {\"text\": \"Bro urgent ah OTP send pannu, account block aagum.\"}\n"
        "• Response Diagnostic Payload:\n"
        "  {\n"
        "    \"id\": 23,\n"
        "    \"originalText\": \"Bro urgent ah OTP send pannu, account block aagum.\",\n"
        "    \"normalizedText\": \"bro urgent ah otp send pannu, account block aagum\",\n"
        "    \"language\": \"Mixed (English+Tanglish)\",\n"
        "    \"riskScore\": 100,\n"
        "    \"severity\": \"CRITICAL\",\n"
        "    \"classification\": [\"CREDENTIAL_THEFT\", \"URGENCY_MANIPULATION\", \"SOCIAL_ENGINEERING\", \"FINANCIAL_FRAUD\"],\n"
        "    \"detectedIndicators\": [\"Credential term: 'otp'\", \"Tanglish credential request: 'otp send'\", \"Urgency term: 'urgent'\", \"Tanglish financial threat: 'account block aagum'\"],\n"
        "    \"urlRisk\": \"NONE\",\n"
        "    \"confidence\": 0.9857,\n"
        "    \"recommendation\": \"HIGH THREAT DETECTED: Do NOT share credentials, OTPs, or click suspicious links.\"\n"
        "  }"
    ))

    add_h2(doc, "A.3", "CORE SYSTEM CONFIGURATION (config.yaml)")
    add_p(doc, (
        "paths:\n"
        "  data_raw: 'data/raw/dataset.csv'\n"
        "  data_processed: 'data/processed/clean.csv'\n"
        "  models_baseline: 'models_saved/baseline'\n"
        "  models_transformer: 'models_saved/transformer'\n"
        "preprocessing:\n"
        "  max_text_length: 256\n"
        "  preserve_negations: true\n"
        "models:\n"
        "  baseline:\n"
        "    tfidf_max_features: 5000\n"
        "    tfidf_ngram_range: [1, 2]\n"
        "  transformer:\n"
        "    model_name: 'distilbert-base-uncased'\n"
        "    batch_size: 16\n"
        "    epochs: 4\n"
        "    learning_rate: 2.0e-5\n"
        "api:\n"
        "  port: 8000\n"
        "  host: '0.0.0.0'"
    ))

    print("All chapters, references, and appendices built successfully.")

def main():
    print("=== STARTING COMPLETE REPORT BUILD WITH DOT LEADER TOC ===")
    if not os.path.exists(TEMPLATE_PATH):
        print(f"Error: Template not found at {TEMPLATE_PATH}")
        sys.exit(1)

    print(f"Loading template: {TEMPLATE_PATH}...")
    doc = docx.Document(TEMPLATE_PATH)

    # 1. Prune placeholder body paragraphs after front matter section break
    remove_placeholder_body_paragraphs(doc)

    # 2. Update Front Matter text, declarations, Bonafide, Ack, Abstract, SDG, and Table/Figure lists
    update_front_matter_and_lists(doc)

    # 3. Rebuild Table of Contents with precise dot leaders, hanging indents, and tab stops
    rebuild_table_of_contents(doc)

    # 4. Rebuild all body chapters (1 to 7), Publications, References, and Appendices
    rebuild_all_body_chapters(doc)

    final_path = r"c:/cyberbullying-detection-system/CYBERBULLYING_DETECTION_AND_SEVERITY_CLASSIFICATION_FINAL_REPORT.docx"
    print(f"Saving final report to {final_path}...")
    doc.save(final_path)
    print("=== SUCCESS: COMPLETE REPORT WITH DOT LEADER TOC GENERATED! ===")
    print(f"File Size: {os.path.getsize(final_path)} bytes")

    try:
        doc.save(OUTPUT_PATH)
        print(f"Also saved successfully to {OUTPUT_PATH}")
    except PermissionError:
        print(f"Note: {OUTPUT_PATH} is currently open in Word; final report saved to {final_path}")

if __name__ == "__main__":
    main()
