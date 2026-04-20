from pathlib import Path
from docx import Document

p = Path(r'c:\Users\ASUS\Downloads\23-System-Admin-specs (1)\super_admin_BR.docx')
print('exists=', p.exists())
doc = Document(str(p))
print('PARAGRAPHS')
for i, para in enumerate(doc.paragraphs, 1):
    txt = para.text.strip()
    if txt:
        print(f'P{i}: {txt}')
print('TABLES')
for ti, table in enumerate(doc.tables, 1):
    print(f'--- TABLE {ti} ---')
    for r in table.rows:
        print(' | '.join(cell.text.replace('\n', ' ').strip() for cell in r.cells))
