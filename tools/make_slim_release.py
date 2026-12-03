"""Build the SHORT public repository in github_slim/: the results worth keeping, the programs and data needed to check them, nothing else.

The full project (every round, every side path, the long paper, the control panel) stays in this folder on the PC and in the tagged
version of the repository named below. Decided by the author on 3 December 2026: "focus on the main things ... so that people are not
going to get lost".

What goes in:
  README.md, VERIFY.md, RECORD.md   written by this script from the result files and TEST_TALLY.md
  paper/                            the short paper and the plain summary (report/slim/), Word and PDF
  formulas/ gpu/ checks/            the programs behind the four results, and whatever they import (found automatically)
  results/                          the result files those programs wrote and the paper reads
  figures/                          the figures the paper uses

  python tools/make_slim_release.py
"""
import json
import os
import re
import shutil

import _paths

HERE = _paths.ROOT
OUT = os.path.join(HERE, "github_slim")
TAG = "full-record-2026-12-03"
REPO = "https://github.com/Neon-Sparks/prime-rich-polynomials"
FOLDERS = ("formulas", "gpu", "checks", "tools")
ENTRY = [
    "gpu/gpu_roof_slot.py", "formulas/roof_slot.py", "checks/bench_established.py",                                   # 1. the proven roof
    "formulas/spiral_lab.py", "formulas/spiral_proof.py", "gpu/gpu_spiral.py", "gpu/gpu_spiral2.py", "gpu/gpu_spiral_wide.py",   # 2. the spiral formula
    "checks/sieve_compare.py",                                                                                       # 3. sieving and richness
    "checks/bach_bound.py", "checks/certify.py", "checks/check_constant.py", "gpu/gpu_quadratics.py",                # 4. the 69-digit quadratic
    "formulas/woven.py", "checks/certify_woven.py",                                                                  #    and the woven polynomials
]
EXTRA = ["checks/verify_bach.gp"]
RESULTS = ["gpu_roof_slot.json", "roof_slot.json", "bench_established.json", "gpu_spiral4096.json", "gpu_spiral8192.json", "gpu_spiral_wide.json",
           "gpu_spiral2.json", "spiral_proof.json", "spiral_lab.json", "sieve_compare.json", "bach_bound.json", "certify_woven.json"]
KEPT_TESTS = {"1B", "20"} | {"x"}                                 # exact ids; whole rounds are matched by number below
KEPT_ROUNDS = {2, 3, 4, 28, 15, 16, 19, 21, 20, 36, 38, 39, 40, 41, 53, 60, 61, 62}
TEXT = (".py", ".gp", ".md", ".js", ".json", ".txt")
PRIVATE = re.compile(r"[A-Za-z]:\\+Users\\+[^\s`\"')]+")


def closure(entries):
    """The entry programs and every project program they import, directly or not."""
    where = {}
    for folder in FOLDERS:
        for name in os.listdir(os.path.join(HERE, folder)):
            if name.endswith(".py"):
                where.setdefault(name[:-3], f"{folder}/{name}")
    seen, todo = set(), list(entries)
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        text = open(os.path.join(HERE, rel), encoding="utf-8").read()
        for mod in re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][A-Za-z_0-9]*)", text, re.M):
            if mod in where and where[mod] not in seen:
                todo.append(where[mod])
    return sorted(seen)


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if src.endswith(TEXT):
        text = open(src, encoding="utf-8").read()
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(PRIVATE.sub("(a temporary folder, not kept)", text))
    else:
        shutil.copy2(src, dst)


def record():
    """RECORD.md: the tests behind the kept results, from TEST_TALLY.md, failures included."""
    rows = []
    for line in open(os.path.join(HERE, "TEST_TALLY.md"), encoding="utf-8"):
        m = re.match(r"\| (\d+)([A-Z]?[′']?) \|", line)
        if m and (int(m.group(1)) in KEPT_ROUNDS or m.group(1) + m.group(2) in KEPT_TESTS):
            rows.append(line.rstrip())
    passed = sum("| Pass |" in r for r in rows)
    head = ["# Record of the tests behind these results", "",
            "Every experiment in this project had a pass mark and a prediction written down before it was run, by the same person and AI assistant who then ran it "
            "(nobody independent registered or witnessed them). This page lists the tests behind the four results kept here, with their verdicts, the failures included. "
            f"The whole project ran more tests than these; the full laboratory record, in the order things happened, is `TESTS.md` in the version of this repository tagged `{TAG}`.", "",
            f"**{len(rows)} tests listed here: {passed} passed, {len(rows) - passed} failed.**", "",
            "Test numbers: 2 to 4 and 28, the quadratic with a 69-digit constant; 15 to 21, the woven polynomials and what a sieve does to richness; 36 to 41 and 53, the spiral formula; "
            "60, the comparison with established software; 61 and 62, the proven roof squared like a spiral.", "",
            "| Test | Question | Verdict | Outcome |", "|---|---|---|---|"]
    return "\n".join(head + rows) + "\n"


def readme():
    g = json.load(open(os.path.join(HERE, "results", "gpu_roof_slot.json")))
    sz = g["sizes"]
    primes = [p for key in ("hunt_26k", "hunt_26k_best", "hunt_60k") if key in g for p in g[key]["primes"]]
    big = sorted(primes, key=lambda p: -p["digits"])[:2]
    table = "\n".join(f"| {r['digits']:,} | {r['now_tests_per_second']:.4g} | {r['prst_tests_per_second']:.4g} | {r['now_over_prst']:.2f} |"
                      + (f" {r['before_over_prst']:.2f} |" if r.get("before_over_prst") else " not timed |") for r in sz)
    longest = " and ".join(f"2^{2 * p['m']} − ({p['k']})·2^{p['m']} + 1 ({p['digits']:,} digits)" for p in big)
    tests = len(re.findall(r"^\| \d", record(), re.M))
    return f"""# Four results from a prime-hunting project

By Malcolm Christopher, December 2026, working with an AI assistant (Claude, Anthropic). One desktop PC, one consumer graphics card. Not peer reviewed; no new mathematics is claimed. If you can check any part of it, please do: `VERIFY.md` says how, and a report that something is wrong is as useful as a confirmation.

## Read this first

| File | For whom |
|---|---|
| `paper/Prime_methods_plain_summary.pdf` | Anyone. Three pages, no mathematics needed. |
| `paper/Prime_methods_paper.pdf` | Mathematicians and programmers. Eleven pages. |
| `RECORD.md` | The {tests} tests behind these results, each with the verdict it got, failures included. |
| `VERIFY.md` | How to check each result yourself. |

## The results

**1. A fast way to find proven primes on a graphics card** (`gpu/gpu_roof_slot.py`, `formulas/roof_slot.py`). The numbers are N = 2^(2m) − k·2^m + 1 with a small k. N is the norm of 2^m − t, where t is a root of t² − kt + 1, so it can be squared the way our spiral formula is: four transforms of half the number's length and no separate remainder step. The test is its own proof (Proth's theorem; one extra step when k is negative). Tests a second on the same PC, the same day, ours on an RTX 4070 against the established program PRST 14.0 on a six-core i5-11400F, PRST given its own kind of number and twelve copies at once:

| Digits | Ours | PRST | Ours ÷ PRST | Our program before this work ÷ PRST |
|---|---|---|---|---|
{table}

{len(primes)} proven primes found with it, each one also proved by PRST; the longest are {longest}.

**2. The spiral formula** N(z) = |z^L − i|², z a point of the square grid, L a power of two (`formulas/spiral_lab.py`, `formulas/spiral_proof.py`, `gpu/gpu_spiral*.py`). Our own family of numbers. Its prime factors obey a simple law, which makes it rich in primes, and every prime it gives can be proven with the one curve y² = x³ − x (the proof method is published: Abatzoglou, Silverberg, Sutherland and Wong, 2016). Proven primes of 44,589 digits, |(526 + 24i)^8192 − i|², and 35,061 digits, |(19046 + 22i)^4096 − i|².

**3. Sieving and richness are one resource** (`checks/sieve_compare.py`). The honest negative result of the project: after a sieve to 100,000, every formula we tried, rich or plain, gives candidates of the same richness (19.2 to 21.3; theory says 20.5). A prime-rich formula gives no more primes per test once any sieve is used. That is why result 1 looks for speed in the test and not in the formula.

**4. Prime-rich formulas** (`checks/bach_bound.py`, `checks/verify_bach.gp`, `checks/certify_woven.py`). A quadratic n² + n + A with a 69-digit A whose Hardy–Littlewood constant lies between 5.8325 and 5.8515, above the largest published value 5.65726388, by a bound that assumes the Riemann hypothesis for one Dirichlet L-function (the paper states this with its cautions). And "woven" polynomials of degree 4, 8 and 16 with Bateman–Horn constants 12.27, 14.15 and 15.77, confirmed through class numbers.

## What is not claimed

- Nothing here is new mathematics: the proof theorems, the transforms and the bounds are other people's, named in the paper. What is ours is the choice of shapes, the programs and the measurements.
- The speed comparison is one graphics card against one processor in one PC. It says nothing about cost or other hardware, the established program is given its best case, and graphics-card programs written by other people were not tried.
- Above 60,500 digits the speeds are rates measured over a minute, not finished batches.
- The record claim in result 4 rests on literature searches and on the hypothesis named there.
- No part of the work has been reviewed by a mathematician.

## Layout

| Folder | What is in it |
|---|---|
| `paper/` | The short paper and the plain summary, as PDF and Word. |
| `formulas/`, `gpu/`, `checks/` | The programs behind the four results and the files they import. `gpu/` needs an NVIDIA card and CuPy; `formulas/` and most of `checks/` run on any PC. |
| `results/` | The result files the programs wrote and the paper quotes. |
| `figures/` | The figures used in the paper. |

Run programs from the top folder, for example `python formulas/roof_slot.py scaled` (no graphics card needed) or `python gpu/gpu_roof_slot.py selftest`. `requirements.txt` lists the Python packages.

## The full record

This repository was cut down on 3 December 2026 to the results worth keeping. Everything else the project tried (over 220 registered tests, the paths that were set aside, the long version of the paper, a control panel) is in the version tagged `{TAG}`: {REPO}/tree/{TAG}

## Licence

Programs: GPL-3.0-or-later (see `LICENSE`).
"""


VERIFY = f"""# How to check these results

This work was done outside any institution and has not been refereed. If you can check any part of it, please do, and report what you find by opening an issue at {REPO}/issues. A report that something is wrong is as useful as a confirmation.

## 1. The proven roof

- **A prime, in one line, no graphics card.** In PARI/GP: `N = 2^200580 - 111*2^100290 + 1; Mod(3, N)^((N-1)/2) == -1` returns 1. That is Proth's test with base 3, and for this shape it is a proof: it forces every prime factor of N to be 1 modulo 2^m, which leaves no room for a factorisation (the paper, Section 2, gives the argument, including the extra step for negative k). The other primes are listed in `results/gpu_roof_slot.json` under `hunt_26k`, `hunt_26k_best` and `hunt_60k`. Any Proth-prime program checks them too: written as (2^m − k)·2^m + 1 they are Proth numbers when k is positive.
- **The arithmetic, no graphics card.** `python formulas/roof_slot.py test` and `python formulas/roof_slot.py scaled` repeat tests 61A and 61A′ in plain Python against GMP.
- **The card program.** `python gpu/gpu_roof_slot.py selftest`, `selftest merged` and `selftest five_merged` compare every step and every verdict with GMP and the sieve with a plain processor sieve (tests 61B, 61I, 62E).
- **The speeds.** `python gpu/gpu_roof_slot.py rate L M 8192 5 128 merged` with the environment variable `ROOF_SORT_K=1`, in a fresh process, for (L, M) = (1024, 16640), (2048, 44100), (8192, 167936), (16384, 326700), (32768, 654400). The established program was timed with `python gpu/gpu_roof_slot.py prst M COPIES_EACH`; it is not included here (PRST 14.0, github.com/patnashev/prst).

## 2. The spiral formula

- `python formulas/spiral_lab.py all` repeats the small-number tests of the factor law (needs PARI through `cypari`).
- `python formulas/spiral_proof.py small` proves 300 small primes of the family with the curve y² = x³ − x; `python formulas/spiral_proof.py six` proves the six primes of about 24,000 digits again on a processor.
- The prime of 44,589 digits: `python -c "import sys; sys.path.insert(0, 'formulas'); import spiral_proof as sp; print(sp.prove_fixed(526, 24, 8192))"` (about half an hour on one core). The prime of 35,061 digits: the same with `prove_fixed(19046, 22, 4096)`.
- Two questions we cannot settle ourselves: is this family, with L fixed and z running over the grid, already in print? And is the proof proposition in the paper stated correctly?

## 3. Sieving and richness

`python checks/sieve_compare.py` repeats the comparison (it needs the graphics card); `results/sieve_compare.json` holds our figures.

## 4. Prime-rich formulas

- **The 69-digit quadratic, about a minute, no graphics card:** `gp -q checks/verify_bach.gp` (PARI/GP) reproduces the published table the bound is checked against and prints the interval for A = 103475563514804804043134778389755166858052043658154740914966895410781 with a smaller cut-off (expected about 5.7587 to 5.9271; the paper's 5.8325 to 5.8515 uses primes to a billion, `python checks/bach_bound.py`).
- **Decisive:** the class number h(D) for D = 1 − 4A. We tried PARI's general routine (`python checks/certify.py A`) and stopped it after 46 processor-hours; specialised software should do much better. A value of C outside our interval would show a mistake.
- **A reference to any polynomial n² + n + A with a larger established constant** would settle the record claim the other way.
- **Woven polynomials:** `python checks/certify_woven.py` recomputes the constants from class numbers.
"""


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    progs = closure(ENTRY) + EXTRA
    for rel in progs:
        copy(os.path.join(HERE, rel), os.path.join(OUT, rel))
    for folder in {os.path.dirname(p) for p in progs}:
        copy(os.path.join(HERE, folder, "_paths.py"), os.path.join(OUT, folder, "_paths.py"))
    for name in RESULTS:
        src = os.path.join(HERE, "results", name)
        if os.path.exists(src):
            copy(src, os.path.join(OUT, "results", name))
    build = open(os.path.join(HERE, "report", "slim", "build_slim.js"), encoding="utf-8").read()
    figs = sorted(set(re.findall(r"(fig_[A-Za-z0-9_]+)(?:\.png)?", build)))
    figs = [f for f in figs if os.path.exists(os.path.join(HERE, "report", "figures", f + ".png"))]
    for f in figs:
        copy(os.path.join(HERE, "report", "figures", f + ".png"), os.path.join(OUT, "figures", f + ".png"))
    for name in os.listdir(os.path.join(HERE, "report", "slim")):
        if name.endswith((".docx", ".pdf")):
            copy(os.path.join(HERE, "report", "slim", name), os.path.join(OUT, "paper", name))
    for name in ("requirements.txt", ".gitignore"):
        src = os.path.join(HERE, "release_files", name)
        if os.path.exists(src):
            copy(src, os.path.join(OUT, name))
    for name, text in (("README.md", readme()), ("VERIFY.md", VERIFY), ("RECORD.md", record())):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as f:
            f.write(text)
    files = [os.path.join(d, f) for d, _, fs in os.walk(OUT) for f in fs]
    size = sum(os.path.getsize(f) for f in files)
    left = [os.path.relpath(f, OUT) for f in files if f.endswith(TEXT) and re.search(r"Users[\\/]|@gmail|@outlook|@hotmail|AppData", open(f, encoding="utf-8").read())]
    print(f"{len(files)} files, {size / 1e6:.1f} MB -> {OUT}")
    print("programs:", len(progs), "| figures:", figs)
    print("personal details still present in:", left or "none found")


if __name__ == "__main__":
    main()
