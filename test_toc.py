import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Pt

doc = docx.Document()
p = doc.add_paragraph()
pPr = p._p.get_or_add_pPr()

ind_xml = f'<w:ind {nsdecls("w")} w:left="720" w:hanging="720"/>'
pPr.append(parse_xml(ind_xml))

tabs_xml = f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="720"/><w:tab w:val="right" w:leader="dot" w:pos="8780"/></w:tabs>'
pPr.append(parse_xml(tabs_xml))

r1 = p.add_run("3.5.4\tDistilBERT Transformer")
r1.font.name = "Times New Roman"
r1.font.size = Pt(11)

r2 = p.add_run("\t32")
r2.font.name = "Times New Roman"
r2.font.size = Pt(11)

doc.save("test_toc.docx")
print("test_toc.docx generated successfully!")
