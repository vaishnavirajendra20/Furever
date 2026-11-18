from pathlib import Path
import json
import subprocess
import shutil

import pdfplumber
from PIL import Image, ImageDraw
from pypdf import PdfReader

ROOT=Path(r'E:\Furever')
TMP=ROOT/'tmp/pdfs'
PDF=ROOT/'output/pdf/Furever_Complete_Project_Reference.pdf'
pngs=TMP/'rendered'
pngs.mkdir(exist_ok=True)
reader=PdfReader(PDF)
assert 1 <= len(reader.pages) <= 200
issues=[]
with pdfplumber.open(PDF) as doc:
    for i,p in enumerate(doc.pages,1):
        # Text should stay inside the sheet and above the footer separator.
        bad=[c for c in p.chars if c['x0'] < 35 or c['x1'] > p.width-35 or c['top'] < 15 or c['bottom'] > p.height-14]
        if bad: issues.append({'page':i,'out_of_bounds_chars':len(bad),'sample':''.join(x['text'] for x in bad)[:100]})
assert not issues, issues
renderer=shutil.which('pdftoppm')
assert renderer
process=subprocess.run([renderer,'-scale-to','650','-png',str(PDF),str(pngs/'page')],capture_output=True,text=True)
assert process.returncode==0, process.stderr
paths=sorted(pngs.glob('page-*.png'))
assert len(paths)==len(reader.pages)
for start in range(0,len(paths),25):
    subset=paths[start:start+25]
    sheet=Image.new('RGB',(1200,1780),'#e9e9ee')
    draw=ImageDraw.Draw(sheet)
    for j,p in enumerate(subset):
        im=Image.open(p).convert('RGB'); im.thumbnail((224,323))
        x=8+(j%5)*240; y=8+(j//5)*356
        sheet.paste(im,(x,y)); draw.text((x,y+326),'Page '+str(start+j+1),fill='black')
    sheet.save(TMP/f'contact-{start+1:03d}.png')
report={'pages':len(reader.pages),'rendered_pages':len(paths),'bounds_check':'passed','bookmarked_chapters':len(reader.outline),'pdf_bytes':PDF.stat().st_size}
(TMP/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
