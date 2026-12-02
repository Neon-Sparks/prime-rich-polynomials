"""Check that the built paper is in order. Run after every rebuild:  python check_paper.py

Converts Prime_project_paper.docx to PDF with Word, then checks that
  * the numbered sections and subsections appear in increasing order, with none skipped;
  * figure captions run 1, 2, 3, ... and every figure has its "How to read" note;
  * table captions run 1, 2, 3, ... (a caption repeated at a page break is allowed);
  * no reference is left to a section that does not exist, and no "not yet run" placeholder remains.
Prints the outline and a verdict; exits with status 1 if something is out of order.
"""
import os
import re
import subprocess
import sys
import tempfile

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
DOCX = os.path.join(HERE, "Prime_project_paper.docx")


def to_pdf(docx):
    pdf = os.path.join(tempfile.gettempdir(), "prime_paper_check.pdf")
    ps = ("$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
          f"try {{ $d = $w.Documents.Open('{docx}', $false, $true); $d.SaveAs([ref]'{pdf}', [ref]17); $d.Close($false) }} finally {{ $w.Quit() }}")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True)
    return pdf


def main():
    doc = pymupdf.open(to_pdf(DOCX))
    pages = [p.get_text() for p in doc]
    full = "\n".join(pages)
    problems = []
    secs, subs = [], {}
    print(f"{len(doc)} pages")
    for i, text in enumerate(pages):
        for line in text.splitlines():
            s = line.strip()
            m = re.match(r"^(\d{1,2})\. [A-Z]", s)
            m2 = re.match(r"^(\d{1,2})\.(\d{1,2})\. [A-Z]", s)
            if len(s) > 90 or s.startswith("Appendix"):
                continue
            if m2:
                a, b = int(m2.group(1)), int(m2.group(2))
                subs.setdefault(a, []).append(b)
                print(f"{i + 1:>4}    {s}")
            elif m:
                secs.append(int(m.group(1)))
                print(f"{i + 1:>4}  {s}")
    if secs != list(range(1, len(secs) + 1)):
        problems.append(f"sections out of order: {secs}")
    for a, bs in subs.items():
        if bs != list(range(1, len(bs) + 1)):
            problems.append(f"subsections of {a} out of order: {bs}")
    figs = [int(x) for x in re.findall(r"\nFigure (\d+)\. ", full)]
    if figs != list(range(1, len(figs) + 1)):
        problems.append(f"figures out of order: {figs}")
    notes = len(re.findall(r"How to read Figure", full))
    if notes != len(figs):
        problems.append(f"{len(figs)} figures but {notes} 'How to read' notes")
    tabs, seen = [], set()
    for x in re.findall(r"\nTable (\d+)\. ", full):
        if int(x) not in seen:                                 # a caption can be repeated where a table breaks across pages
            seen.add(int(x))
            tabs.append(int(x))
    if tabs != list(range(1, len(tabs) + 1)):
        problems.append(f"tables out of order: {tabs}")
    for ref in set(re.findall(r"Sections? (\d{1,2}\.\d{1,2})", full)):
        a, b = (int(v) for v in ref.split("."))
        if b not in subs.get(a, []):
            problems.append(f"reference to Section {ref}, which does not exist")
    for bad in ("Not yet run", "F.3"):
        if bad in full:
            problems.append(f"'{bad}' appears {full.count(bad)} times")
    waiting = full.count("had not finished")
    print(f"{len(secs)} sections, {sum(len(v) for v in subs.values())} subsections, {len(figs)} figures, {len(tabs)} tables; "
          f"{full.count('In plain terms')} plain-language boxes, {full.count('Worked calculation')} worked calculations; "
          f"{waiting} place(s) still waiting for a run to finish")
    if problems:
        print("OUT OF ORDER:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("in order")


if __name__ == "__main__":
    main()
