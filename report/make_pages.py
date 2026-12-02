"""Turn the paper into one picture per page (report/paper_pages/paper_page_NN.png), for posting.

Needs Microsoft Word (to make the PDF) and pymupdf (to draw the pages).  python make_pages.py
"""
import glob
import os
import subprocess
import sys

import pymupdf as fitz

HERE = os.path.dirname(os.path.abspath(__file__))
DOCX = os.path.join(HERE, "Prime_project_paper.docx")
PDF = os.path.join(HERE, "Prime_project_paper.pdf")
PAGES = os.path.join(HERE, "paper_pages")

script = (f"$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
          f"$d = $w.Documents.Open('{DOCX}', $false, $true); $d.SaveAs([ref]'{PDF}', [ref]17); $d.Close($false); $w.Quit()")
subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True)

os.makedirs(PAGES, exist_ok=True)
for old in glob.glob(os.path.join(PAGES, "paper_page_*.png")):
    os.remove(old)
doc = fitz.open(PDF)
zoom = float(sys.argv[1]) if len(sys.argv) > 1 else 200 / 72              # 200 dots per inch
for i, page in enumerate(doc, 1):
    page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(os.path.join(PAGES, f"paper_page_{i:02d}.png"))
print(f"{len(doc)} pages written to {PAGES}")
