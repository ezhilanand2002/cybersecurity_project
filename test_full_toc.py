import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Pt, Inches

doc = docx.Document()
s = doc.sections[0]
s.page_width = Inches(8.27)
s.left_margin = Inches(1.38)
s.right_margin = Inches(0.79)

test_entries = [
    (0, "", "ABSTRACT", "iii"),
    (0, "", "LIST OF TABLES", "vi"),
    (1, "CHAPTER 1", "INTRODUCTION", "1"),
    (2, "1.1", "BACKGROUND OF THE PROJECT", "1"),
    (3, "1.1.1", "Evolution of Social Media Communication and Cyber Threats", "1"),
    (3, "1.1.2", "Linguistic Complexity in Code-Mixed (Tanglish) and Obfuscated Text", "2"),
    (2, "1.2", "PROBLEM STATEMENT", "3"),
    (1, "CHAPTER 3", "PROPOSED METHODOLOGY", "22"),
    (2, "3.5", "METHODOLOGY", "29"),
    (3, "3.5.4", "Transfer Learning with Fine-Tuned DistilBERT Transformer Architecture", "32"),
    (3, "3.5.5", "Context-Aware Intent Engine, Fuzzy Matching, and URL Threat Analysis", "33"),
    (3, "3.5.6", "Multi-Level Severity and Weighted Risk Scoring Engine", "34"),
    (2, "3.6", "TOOLS AND TECHNOLOGIES", "36"),
    (2, "3.7", "EVALUATION APPROACH", "37"),
]

for level, num, title, page in test_entries:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    pPr = p._p.get_or_add_pPr()
    
    if level == 0:
        tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
        pPr.append(parse_xml(tabs_xml))
        r1 = p.add_run(title)
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(11.5)
        r1.bold = True
        r2 = p.add_run(f"\t{page}")
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(11.5)
        r2.bold = True
    elif level == 1:
        tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
        pPr.append(parse_xml(tabs_xml))
        p.paragraph_format.space_before = Pt(6)
        r1 = p.add_run(f"{num}    {title}")
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(11.5)
        r1.bold = True
        r2 = p.add_run(f"\t{page}")
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(11.5)
        r2.bold = True
    elif level == 2:
        ind_xml = f'<w:ind {nsdecls("w")} w:left="800" w:hanging="560"/>'
        tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="800"/><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
        pPr.append(parse_xml(ind_xml))
        pPr.append(parse_xml(tabs_xml))
        r1 = p.add_run(f"{num}\t{title}")
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(11)
        r1.bold = True
        r2 = p.add_run(f"\t{page}")
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(11)
        r2.bold = True
    elif level == 3:
        ind_xml = f'<w:ind {nsdecls("w")} w:left="1300" w:hanging="700"/>'
        tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="1300"/><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
        pPr.append(parse_xml(ind_xml))
        pPr.append(parse_xml(tabs_xml))
        r1 = p.add_run(f"{num}\t{title}")
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(10.5)
        r1.bold = False
        r2 = p.add_run(f"\t{page}")
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(10.5)
        r2.bold = False

doc.save("test_full_toc.docx")
print("test_full_toc.docx created successfully!")
