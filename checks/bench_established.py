"""Round 50: our graphics-card programs against established software on this PC's processor.

    PRST 14.0 (github.com/patnashev/prst) and OpenPFGW 4.1.9 (sourceforge.net/projects/openpfgw), downloaded on 2 December 2026
    with the user's yes into A:\\primes\\downloads (not part of the public repository). To repeat this, put PRST.exe (with its
    libgmp-gw1.dll) in downloads/prst and pfgw64.exe in downloads/pfgw/distribution.

Pass/fail criteria are fixed in TESTS.md (round 50, tests 60A to 60D).

  python checks/bench_established.py agree      60A
  python checks/bench_established.py single     60B
  python checks/bench_established.py whole      60C and 60D
  python checks/bench_established.py verdict    the verdicts, from the saved timings
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

import _paths

sys.set_int_max_str_digits(0)
ROOT = _paths.ROOT
OUT = os.path.join(ROOT, "results")
PATH = os.path.join(OUT, "bench_established.json")
PRST = os.path.join(ROOT, "downloads", "prst", "PRST.exe")
PFGW = os.path.join(ROOT, "downloads", "pfgw", "distribution", "pfgw64.exe")
WORK = os.path.join(ROOT, "downloads", "bench")
SIZES = {10019: 16640, 30209: 50176, 101108: 167936}           # digits -> m, for the proven roof N = 2^(2m) - k*2^m + 1
SPIRAL = {24604: 81720, 35072: 116494}                          # digits -> n of an ordinary Proth number k*2^n + 1 of that length


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def proth(n, count, first=9001):
    """Ordinary Proth numbers k*2^n + 1 with small odd k: what these programs are built for."""
    return [f"{first + 2 * j}*2^{n}+1" for j in range(count)]


def roof(m, count, first=3723):
    """Our shape, N = 2^(2m) - k*2^m + 1 with k = 3*(odd), written as a Proth number with a multiplier of m bits."""
    out = []
    for j in range(count):
        k = 3 * (first + 2 * j)
        out.append(f"{(1 << m) - k}*2^{m}+1")
    return out


def fresh(name):
    d = os.path.join(WORK, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    return d


def prst_cmd(d, numbers, threads):
    with open(os.path.join(d, "batch.txt"), "w") as fh:
        fh.write("\n".join(numbers) + "\n")
    return [PRST, "-batch", "batch.txt", "-t", str(threads)]


def pfgw_cmd(d, numbers, threads, prove=True):
    with open(os.path.join(d, "batch.txt"), "w") as fh:
        fh.write("\n".join(numbers) + "\n")
    return [PFGW, "-f0", "-N", f"-T{threads}"] + (["-t"] if prove else []) + ["batch.txt"]


def run(program, numbers, threads=1, copies=1, prove=True, tag="x"):
    """`copies` processes at once, each testing its own list. Returns (wall seconds, texts of the outputs)."""
    procs, dirs = [], []
    per = len(numbers) // copies
    for c in range(copies):
        d = fresh(f"{tag}_{c}")
        part = numbers[c * per:(c + 1) * per]
        cmd = prst_cmd(d, part, threads) if program == "prst" else pfgw_cmd(d, part, threads, prove)
        dirs.append(d)
        procs.append((cmd, d))
    t0 = time.perf_counter()
    running = [subprocess.Popen(cmd, cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace") for cmd, d in procs]
    outs = [p.communicate()[0] for p in running]
    wall = time.perf_counter() - t0
    return wall, outs, per * copies


def count_primes(program, text):
    """(proved prime, probable prime) as the program reports them. PRST in batch mode gives one total, "primes: N"."""
    if program == "prst":
        m = re.search(r"primes: (\d+)", text)
        n = int(m.group(1)) if m else 0
        fermat = "Fermat test" in text
        return (0, n) if fermat else (n, 0)
    return len(re.findall(r"is prime!", text)), len(re.findall(r"probable prime|is 3-PRP", text))


def startup(program):
    """Seconds one process needs just to start and do a trivial test; taken off the short timings."""
    best = None
    for _ in range(3):
        wall, _, _ = run(program, ["3*2^20+1"], tag="start")
        best = wall if best is None or wall < best else best
    return best


# ---------- 60A ----------
def agree():
    res, ok = {}, True
    ours = {"2^33280 - 11169*2^16640 + 1": f"{(1 << 16640) - 11169}*2^16640+1", "2^100352 - 126231*2^50176 + 1": f"{(1 << 50176) - 126231}*2^50176+1"}
    for name, expr in ours.items():
        for program in ("prst", "pfgw"):
            wall, outs, _ = run(program, [expr], tag="agree")
            proved, prp = count_primes(program, outs[0])
            ok &= proved == 1
            res[f"{program}: {name}"] = {"says_prime": proved == 1, "seconds": wall, "last_line": outs[0].strip().splitlines()[-1][-120:]}
            print(f"60A  {program.upper():4s} on {name}: {'prime' if proved == 1 else 'NOT confirmed'} ({wall:.1f}s)", flush=True)
    sys.path.insert(0, os.path.join(ROOT, "formulas"))
    import spiral_lab as sl
    spiral = str(int(sl.spiral(19046, 22, 4096)))
    for program in ("prst", "pfgw"):
        wall, outs, _ = run(program, [spiral], prove=False, tag="agree")
        proved, prp = count_primes(program, outs[0])
        good = proved + prp >= 1
        ok &= good
        res[f"{program}: the 35,061-digit spiral prime"] = {"says_probable_prime": good, "seconds": wall, "last_line": outs[0].strip().splitlines()[-1][-120:]}
        print(f"60A  {program.upper():4s} on the 35,061-digit spiral prime, as a plain number: {'probable prime' if good else 'NOT confirmed'} ({wall:.1f}s)", flush=True)
    res["60A"] = bool(ok)
    record("agree", res)
    print("60A", "PASS" if ok else "FAIL", flush=True)


# ---------- 60B ----------
def single():
    res = {"startup_seconds": {p: startup(p) for p in ("prst", "pfgw")}, "rows": []}
    for digits, m in SIZES.items():
        count = {10019: 40, 30209: 8, 101108: 2}[digits]
        for shape, numbers in (("ordinary Proth, small multiplier", proth(2 * m - 14, count)), ("our shape, small k", roof(m, count))):
            for program in ("prst", "pfgw"):
                wall, outs, n = run(program, numbers, tag="single")
                each = max(wall - res["startup_seconds"][program], 1e-3) / n
                res["rows"].append({"digits": digits, "shape": shape, "program": program, "tests": n, "seconds_each": each, "tests_per_second_one_thread": 1 / each})
                print(f"60B  {digits:,} digits, {shape}, {program.upper()}, one thread: {each:.3f} s a test ({1 / each:.2f} a second)", flush=True)
    record("single", res)


# ---------- 60C, 60D ----------
def whole():
    start = {p: startup(p) for p in ("prst", "pfgw")}
    rows = []
    plan = [(10019, 2 * 16640 - 14, 60), (24604, SPIRAL[24604], 16), (30209, 2 * 50176 - 14, 10), (35072, SPIRAL[35072], 8), (101108, 2 * 167936 - 14, 2)]
    for digits, n, per in plan:
        for program in ("prst", "pfgw"):
            for copies, threads in ((6, 1), (12, 1), (1, 6)) if digits != 101108 else ((6, 1), (1, 6), (1, 12)):
                if program == "pfgw" and (copies, threads) != (6, 1):
                    continue                                    # PFGW is timed in its best arrangement only
                numbers = proth(n, per * copies)
                wall, outs, total = run(program, numbers, threads=threads, copies=copies, tag="whole")
                rate = total / max(wall - start[program], 1e-3)
                rows.append({"digits": digits, "program": program, "copies": copies, "threads_each": threads, "tests": total, "wall_seconds": wall, "tests_per_second": rate})
                print(f"60C  {digits:,} digits, {program.upper()}, {copies} at once with {threads} thread(s) each: {total} tests in {wall:.1f}s -> {rate:.2f} tests a second", flush=True)
    record("whole", {"startup_seconds": start, "rows": rows})


def verdict():
    d = json.load(open(PATH))
    rows = d["whole"]["rows"]
    duel = json.load(open(os.path.join(OUT, "gpu_duel.json")))
    ntt = {}
    for r in json.load(open(os.path.join(OUT, "gpu_proven_ntt_rate.json")))["rows"]:      # several batch sizes were timed: take our best at each size
        ntt[r["digits"]] = max(ntt.get(r["digits"], 0.0), r["tests_per_second"])
    wide = json.load(open(os.path.join(OUT, "gpu_spiral_wide.json")))["rate"]
    ours = {10019: ("proven roof", duel["big"]["tests_per_second"]), 30209: ("proven roof", ntt[30209]), 101108: ("proven roof", ntt[101108]),
            24604: ("tuned spiral", wide["tuned_4096_same_day"]["tests_per_second"]), 35072: ("two-word spiral", wide["4096_350000000"]["tests_per_second"])}
    out = []
    for digits, (name, mine) in sorted(ours.items()):
        best = max((r for r in rows if r["digits"] == digits), key=lambda r: r["tests_per_second"])
        ratio = mine / best["tests_per_second"]
        band = "AHEAD" if ratio >= 1.2 else "BEHIND" if ratio < 0.8 else "LEVEL"
        out.append({"digits": digits, "ours": name, "our_tests_per_second": mine, "established_best": best["tests_per_second"], "established_program": best["program"],
                    "arrangement": f"{best['copies']} at once, {best['threads_each']} thread(s) each", "ratio": ratio, "verdict": band})
        print(f"{'60D' if 'spiral' in name else '60C'}  {digits:,} digits: our {name} {mine:.2f} tests a second on the card; best established {best['tests_per_second']:.2f} "
              f"({best['program'].upper()}, {best['copies']} at once x {best['threads_each']} thread) -> ratio {ratio:.2f}: {band}", flush=True)
    record("verdict", out)


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.load(open(PATH))
    v, rows = d["verdict"], d["whole"]["rows"]
    INK, INK2, MUTED, GRID, AXIS, BLUE, NEUTRAL, LIGHT = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6", "#52514e", "#b9b7ae"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": "white",
                         "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
    fig, ax = plt.subplots(figsize=(8.0, 3.9))
    w, nl = 0.26, chr(10)
    names = ("Ours, on the graphics card", "PRST, on the processor (best arrangement)", "PFGW, on the processor")
    for i, row in enumerate(v):
        pf = max((r["tests_per_second"] for r in rows if r["digits"] == row["digits"] and r["program"] == "pfgw"), default=None)
        bars = [(row["our_tests_per_second"], BLUE), (row["established_best"], NEUTRAL), (pf, LIGHT)]
        for j, (val, colour) in enumerate(bars):
            if val is None:
                continue
            x = i + (j - 1) * w
            ax.bar(x, val, width=w - 0.02, color=colour, label=names[j] if i == 0 else None)
            ax.text(x, val * 1.08, f"{val:.2f}" if val < 10 else f"{val:.1f}", ha="center", va="bottom", fontsize=7.5, color=INK2)
    ax.set_yscale("log")
    ax.set_ylim(0.04, 160)
    ax.set_yticks([0.1, 1, 10, 100])
    ax.set_yticklabels(["0.1", "1", "10", "100"])
    ax.set_xticks(range(len(v)))
    ax.set_xticklabels([f"{row['digits']:,} digits" + nl + f"({row['ours']})" + nl + f"{row['verdict'].lower()}: {row['ratio']:.2f} of PRST" for row in v], fontsize=8.5)
    ax.set_ylabel("Tests a second, whole PC")
    ax.set_title("Our programs against established software on the same PC (ordinary Proth numbers of the same length)", fontsize=9.8)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", fontsize=8.2)
    fig.tight_layout()
    out = os.path.join(ROOT, "report", "figures", "fig_established.png")
    fig.savefig(out)
    print("wrote", out)


if __name__ == "__main__":
    {"agree": agree, "single": single, "whole": whole, "verdict": verdict, "picture": picture}[sys.argv[1] if len(sys.argv) > 1 else "agree"]()
