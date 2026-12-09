import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Pt, Inches

doc = docx.Document()
s = doc.sections[0]
s.page_width = Inches(8.27)
s.left_margin = Inches(1.38)
s.right_margin = Inches(0.79)

p = doc.add_paragraph()
pPr = p._p.get_or_add_pPr()

ind_xml = f'<w:ind {nsdecls("w")} w:left="1300" w:hanging="580"/>'
pPr.append(parse_xml(ind_xml))

tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="1300"/><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
pPr.append(parse_xml(tabs_xml))

r1 = p.add_run("3.5.5\tContext-Aware Intent Engine, Fuzzy Matching, Advanced Token Verification, and Uniform Resource Locator Threat Analysis")
r1.font.name = "Times New Roman"
r1.font.size = Pt(10.5)

r2 = p.add_run("\t33")
r2.font.name = "Times New Roman"
r2.font.size = Pt(10.5)

doc.save("test_wrap.docx")
print("test_wrap.docx generated successfully!")
