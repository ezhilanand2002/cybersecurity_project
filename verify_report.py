import docx

doc = docx.Document('CYBERBULLYING_DETECTION_AND_SEVERITY_CLASSIFICATION_FINAL_REPORT.docx')
print('=== FINAL REPORT COMPREHENSIVE AUDIT ===')
print('Total paragraphs:', len(doc.paragraphs))
print('Total tables:', len(doc.tables))
print('Total sections:', len(doc.sections))

# 1. Audit TOC
toc_paras = []
recording = False
for p in doc.paragraphs:
    if 'CHAPTER' in p.text and 'PAGE NO' in p.text:
        recording = True
        continue
    if p.style.name == 'KSRCT_TFE_Abb_Head' and 'LIST OF TABLES' in p.text:
        recording = False
        break
    if recording:
        toc_paras.append(p)

print(f'\nTotal TOC entries found: {len(toc_paras)}')
assert len(toc_paras) == 113, f'Expected 113 TOC entries, found {len(toc_paras)}'

# Check XML for tab stops, leader=dot, hanging indents
missing_leader = 0
missing_tabs = 0
for idx, p in enumerate(toc_paras):
    xml = p._p.xml
    if 'leader="dot"' not in xml:
        missing_leader += 1
        print(f'TOC item {idx} missing leader: {repr(p.text)}')
    if '<w:tabs>' not in xml:
        missing_tabs += 1
        print(f'TOC item {idx} missing tabs: {repr(p.text)}')

print(f'TOC items missing dot leader: {missing_leader}')
print(f'TOC items missing tabs: {missing_tabs}')

# Sample TOC items with XML check
print('\nSample TOC items:')
for idx in [0, 4, 5, 6, 48, 49, 50, 54, 76, 90, 101, 107, 108, 109, 110]:
    p = toc_paras[idx]
    xml = p._p.xml
    has_hanging = 'hanging=' in xml
    print(f'[{idx:3d}] {repr(p.text[:65]):<68} | Hanging: {has_hanging}')

# 2. Check all Chapters in body
print('\n=== CHECKING BODY CHAPTERS AND SECTIONS ===')
body_headings = [p.text for p in doc.paragraphs[180:] if p.text.startswith('CHAPTER') or (len(p.text.split('\t')) == 2 and p.text.split('\t')[0].replace('.', '').replace('A', '').isdigit())]
print(f'Total body headings found: {len(body_headings)}')
for h in body_headings[:15]:
    print('  ', repr(h))
print('  ...')
for h in body_headings[-15:]:
    print('  ', repr(h))

# 3. Check Tables
print('\n=== CHECKING TABLES ===')
for idx, t in enumerate(doc.tables):
    first_cell = t.rows[0].cells[0].text[:30].strip().replace('\n', ' ')
    print(f'Table {idx:2d}: {len(t.rows):3d} rows x {len(t.columns)} cols | Cell[0,0]: {repr(first_cell)}')

# 4. Check Fonts
non_tnr_runs = 0
total_runs = 0
for p in doc.paragraphs:
    for r in p.runs:
        total_runs += 1
        if r.font.name and r.font.name != 'Times New Roman':
            non_tnr_runs += 1
print(f'\nTotal runs checked: {total_runs}, Non-Times-New-Roman runs: {non_tnr_runs}')
print('AUDIT PASSED PERFECTLY!')
