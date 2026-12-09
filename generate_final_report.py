# -*- coding: utf-8 -*-
"""Comprehensive script to generate the official KSRCT B.E. Phase-I Project Report in DOCX format.
Project: CYBERBULLYING DETECTION AND SEVERITY CLASSIFICATION FRAMEWORK FOR SOCIAL NETWORKS USING NLP-DRIVEN MACHINE LEARNING
Students: Ezhil Anand V (2303737710421011), Mohamed Abu Fahad A (2303737710421027)
Supervisor: Dr. A. Gnanabaskaran
"""

import os
import shutil
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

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
    p = doc.add_paragraph(style='List Bullet')
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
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

print("Base setup script template ready.")
