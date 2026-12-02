"""Collect everything that belongs in the public repository into the folder github_release/.

Copies a fixed list of files, so nothing private or copyrighted goes along by accident:
no downloaded papers, no caches, no node_modules. Run again whenever results or the write-up change.

  python tools/make_release.py
"""
import glob
import os
import re
import shutil
import _paths

HERE = _paths.ROOT
OUT = os.path.join(HERE, "github_release")

ROOT_FILES = ["README.md", "VERIFY.md", "requirements.txt", ".gitignore", "TESTS.md", "BOARD.md"]
PATTERNS = [
    "formulas/*.py", "gpu/*.py", "checks/*.py", "checks/*.gp", "tools/*.py",    # the programs, in their folders
    "panel/**",                                                                  # everything in panel/, once it exists
    "Start control panel.bat",                                                   # double-click to start the panel
    "FILES.md",
    "results/*.json", "results/*.png", "results/dashboard/*.json",
    "research/*.md",
    "report/*.py", "report/*.js", "report/package.json", "report/package-lock.json", "report/data.json", "report/file_map.json",
    "report/figures/*.png", "report/*.docx",
]
SKIP = set()                                   # nothing: the release carries this script too, since FILES.md and BOARD.md name it
OWN = os.path.join("tools", "make_release.py")  # its own search patterns look like personal details to the final scan, so the scan passes over it
TEXT = (".py", ".gp", ".md", ".js", ".json", ".txt", ".html")
PRIVATE = re.compile(r"[A-Za-z]:\\+Users\\+[^\s`\"')]+")             # any path inside a personal folder


def copy(src, dst):
    """Copy a file; in text files, replace paths into a personal folder with a neutral phrase."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if src.endswith(TEXT):
        text = open(src, encoding="utf-8").read()
        clean = PRIVATE.sub("(a temporary folder, not kept)", text)
        if clean != text:
            print("  removed a personal path from", os.path.relpath(src, HERE))
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(clean)
    else:
        shutil.copy2(src, dst)


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    files = [f for f in ROOT_FILES if os.path.exists(os.path.join(HERE, "release_files", f))]
    for f in files:                                           # README and friends are kept in release_files/
        copy(os.path.join(HERE, "release_files", f), os.path.join(OUT, f))
    kept = [f for f in ("TESTS.md", "BOARD.md", "TEST_TALLY.md", "LEDGER.md") if os.path.exists(os.path.join(HERE, f))]
    for f in kept:
        copy(os.path.join(HERE, f), os.path.join(OUT, f))
    count, size = len(files) + len(kept), 0
    for pat in PATTERNS:
        for src in sorted(glob.glob(os.path.join(HERE, pat), recursive=True)):
            rel = os.path.relpath(src, HERE)
            if os.path.basename(src) in SKIP or not os.path.isfile(src) or "__pycache__" in rel:
                continue
            copy(src, os.path.join(OUT, rel))
            count += 1
            size += os.path.getsize(src)
    left = [os.path.join(d, f) for d, _, fs in os.walk(OUT) for f in fs if f.endswith(TEXT)
            and os.path.relpath(os.path.join(d, f), OUT) != OWN
            and re.search(r"Users[\\/]|@gmail|@outlook|@hotmail", open(os.path.join(d, f), encoding="utf-8").read())]
    print(f"{count} files, {size / 1e6:.1f} MB -> {OUT}")
    print("personal details still present in:", [os.path.relpath(x, OUT) for x in left] or "none found")


if __name__ == "__main__":
    main()
