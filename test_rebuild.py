import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Pt

TEMPLATE_PATH = r"C:/Users/MY-PC/.gemini/antigravity/brain/fcd9fa2c-637f-4033-8d7c-f2515a109155/.user_uploaded/media_1793026622063_2352b209.docx"
doc = docx.Document(TEMPLATE_PATH)

# 1. Find p_lot
p_lot = None
p_toc_subhdr = None
for i, p in enumerate(doc.paragraphs):
    if "CHAPTER" in p.text and "PAGE NO" in p.text:
        p_toc_subhdr = p
        idx_subhdr = i
    elif p.style.name == "KSRCT_TFE_Abb_Head" and "LIST OF TABLES" in p.text:
        p_lot = p
        idx_lot = i
        break

print(f"Found TOC subheader at index {idx_subhdr}: {repr(p_toc_subhdr.text)}")
print(f"Found LIST OF TABLES at index {idx_lot}: {repr(p_lot.text)}")
print(f"Paragraphs between them: {idx_lot - idx_subhdr - 1}")

# 2. Find sectPr paragraphs
sect_paras = []
for i, p in enumerate(doc.paragraphs):
    if p._p.xpath('.//w:sectPr'):
        sect_paras.append((i, p))
print(f"Paragraphs with sectPr: {[idx for idx, _ in sect_paras]}")
