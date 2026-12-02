"""Round 42: can Riemann's waves be had more cheaply? (the adding is done on the graphics card with plain CuPy)

Pass/fail criteria are fixed in TESTS.md (round 42, tests 52A to 52C).

  python formulas/wave_cost.py run        results in results/wave_cost.json
  python formulas/wave_cost.py picture    report/figures/fig_wave_cost.png
"""
import json
import math
import os
import sys
import time
import warnings

import numpy as np

warnings.filterwarnings("ignore", message="CUDA path could not be detected")
import cupy as cp  # noqa: E402

import _paths  # noqa: E402
import pattern_hunt as ph  # noqa: E402

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "wave_cost.json")
T = 10000.0


def heights(n, zeros, weights):
    """For each n, the sum over the waves of -cos(zero * ln n) times each column of `weights` (zeros x k)."""
    z, w = cp.asarray(zeros), cp.asarray(weights)
    logs = cp.asarray(np.log(np.asarray(n, dtype=np.float64)))
    out = cp.empty((len(n), weights.shape[1]))
    step = max(1, (1 << 27) // len(zeros))
    for i in range(0, len(n), step):
        out[i:i + step] = -(cp.cos(cp.outer(logs[i:i + step], z)) @ w)
    return cp.asnumpy(out)


def auc(score, y):
    order = np.argsort(score, kind="stable")
    ranks = np.empty(len(score))
    ranks[order] = np.arange(1, len(score) + 1)
    pos = y.sum()
    return float((ranks[y].sum() - pos * (pos + 1) / 2) / (pos * (len(y) - pos)))


def entropy(p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -(p * np.log2(p) + (1 - p) * np.log2(1 - p))


def information(score, y, groups=30):
    """Bits per survivor that the ranking gives about 'prime or not' (with the small-sample correction)."""
    order = np.argsort(score, kind="stable")
    parts = np.array_split(y[order], groups)
    cond = sum(len(p) / len(y) * entropy(p.mean()) for p in parts)
    return max(0.0, float(entropy(y.mean()) - cond - (groups - 1) / (2 * len(y) * math.log(2))))


def survivors(lo, hi, rng, cap):
    pr, sv = ph.window(lo, hi - lo, 30)
    ix = np.nonzero(sv)[0]
    total = len(ix)
    if total > cap:
        ix = np.sort(rng.choice(ix, cap, replace=False))
    return lo + ix, pr[ix], total


def run():
    rng = np.random.default_rng(5200)
    t0 = time.perf_counter()
    if os.path.exists(ph.ZEROS):
        os.replace(ph.ZEROS, ph.ZEROS + ".bak")                # find them again, to time it
    zeros = ph.zeros_to()
    zero_seconds = time.perf_counter() - t0
    res = {"zeros": int(len(zeros)), "seconds_to_find_them": zero_seconds, "zeros_per_second": len(zeros) / zero_seconds}
    print(f"{len(zeros):,} zeros found in {zero_seconds:.0f}s on the processor ({len(zeros) / zero_seconds:,.0f} a second)", flush=True)
    g = zeros / T
    bands = np.array_split(np.arange(len(zeros)), 20)
    B = np.zeros((len(zeros), 20))
    for k, b in enumerate(bands):
        B[b, k] = 1
    named = {"round 41's (high waves count less)": 1 - g, "all waves equal": np.ones_like(g), "bell-shaped taper": 0.5 * (1 + np.cos(math.pi * g)),
             "high waves count more": g}
    W = np.column_stack(list(named.values()) + [B])

    # 52A
    a = {}
    ok_a = True
    for lo, hi in ((10 ** 5, 10 ** 6), (10 ** 6, 10 ** 7)):
        n, y, _ = survivors(lo, hi, rng, 400000)
        H = heights(n, zeros, W)
        half = len(n) // 2
        row = {name: auc(H[half:, k], y[half:]) for k, name in enumerate(named)}
        X = np.column_stack([H[:, 4:], np.ones(len(n))])
        coef, *_ = np.linalg.lstsq(X[:half], y[:half].astype(float), rcond=None)
        row["fitted by the computer in 20 bands"] = auc(X[half:] @ coef, y[half:])
        base = row["round 41's (high waves count less)"]
        best = max(row, key=row.get)
        row["best"], row["gain"] = best, row[best] - base
        ok_a &= row["gain"] >= 0.02
        a[f"{lo}-{hi}"] = row
        print(f"52A  {lo:,} to {hi:,}: " + "; ".join(f"{k} {v:.3f}" for k, v in row.items() if isinstance(v, float) and k != "gain")
              + f" -> best is '{best}', {row['gain']:+.3f} over round 41's", flush=True)
    a["52A"] = bool(ok_a)
    res["52A"] = a
    print("52A", "PASS" if ok_a else "FAIL", flush=True)

    # 52B, 52C
    decades = [(10 ** 4, 10 ** 5), (10 ** 5, 10 ** 6), (10 ** 6, 10 ** 7), (10 ** 7, 10 ** 8)]
    table = {}
    for label, cut in (("all", T), ("half", 5000.0)):
        zz = zeros[zeros < cut]
        w = (1 - zz / cut)[:, None]
        rows = []
        for lo, hi in decades:
            n, y, total = survivors(lo, hi, rng, 2000000)
            h = heights(n, zz, w)[:, 0]
            bits_each = information(h, y)
            rows.append({"range": [lo, hi], "survivors": int(total), "sampled": int(len(n)), "auc": auc(h, y), "bits_per_survivor": bits_each,
                         "bits_in_range": bits_each * total, "bits_per_wave": bits_each * total / len(zz)})
            print(f"52{'B' if label == 'all' else 'C'}  {len(zz):,} waves, {lo:,} to {hi:,}: {total:,} survivors, AUC {rows[-1]['auc']:.3f}, "
                  f"{bits_each:.5f} bits each, {rows[-1]['bits_in_range']:,.0f} bits in all = {rows[-1]['bits_per_wave']:.2f} per wave", flush=True)
        table[label] = {"waves": int(len(zz)), "rows": rows}
    per = [r["bits_per_wave"] for r in table["all"]["rows"]]
    ok_b = max(per) <= 2 * min(per) and all(0.3 <= v <= 3 for v in per)
    per_half = [r["bits_per_wave"] for r in table["half"]["rows"]]
    ok_c = all(abs(h - f) <= 0.3 * f for h, f in zip(per_half, per))
    res["52B"] = {"bits_per_wave": per, "52B": bool(ok_b)}
    res["52C"] = {"bits_per_wave_with_half": per_half, "52C": bool(ok_c)}
    res["table"] = table
    print("52B", "PASS" if ok_b else "FAIL", "| bits per wave by range:", ", ".join(f"{v:.2f}" for v in per), flush=True)
    print("52C", "PASS" if ok_c else "FAIL", "| with half the waves:", ", ".join(f"{v:.2f}" for v in per_half), flush=True)
    with open(PATH, "w") as fh:
        json.dump(res, fh, indent=2)
    print(f"({time.perf_counter() - t0:.0f}s)")


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    res = json.load(open(PATH))
    blue, orange, grey, ink = "#2a78d6", "#c7631d", "#b9b6ab", "#333333"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 3.9))
    labels = ["10⁴-10⁵", "10⁵-10⁶", "10⁶-10⁷", "10⁷-10⁸"]
    x = np.arange(4)
    full = [r["bits_in_range"] for r in res["table"]["all"]["rows"]]
    half = [r["bits_in_range"] for r in res["table"]["half"]["rows"]]
    ax1.bar(x - 0.2, full, width=0.38, color=blue, label=f"{res['table']['all']['waves']:,} waves")
    ax1.bar(x + 0.2, half, width=0.38, color=orange, label=f"{res['table']['half']['waves']:,} waves")
    ax1.axhline(res["table"]["all"]["waves"], color=blue, lw=1, ls="--")
    ax1.axhline(res["table"]["half"]["waves"], color=orange, lw=1, ls="--")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_xlabel("size of the numbers looked at")
    ax1.set_ylabel("yes/no answers' worth of information")
    ax1.set_title("What the waves tell us in each range (dashed: the number of waves)", fontsize=9.5)
    ax1.legend(frameon=False, fontsize=8.5)
    row = res["52A"]["1000000-10000000"]
    names = [k for k, v in row.items() if isinstance(v, float) and k != "gain"]
    y = list(range(len(names)))[::-1]
    ax2.barh(y, [row[k] - 0.5 for k in names], left=0.5, color=[blue if "round 41" in k else grey for k in names], height=0.6)
    for yy, k in zip(y, names):
        ax2.text(row[k] + 0.002, yy, f"{row[k]:.3f}", va="center", fontsize=8.5)
    ax2.set_yticks(y)
    ax2.set_yticklabels(names, fontsize=8.5)
    ax2.set_xlim(0.5, max(row[k] for k in names) + 0.03)
    ax2.set_xlabel("AUC between a million and ten million (0.5 = blind)")
    ax2.set_title("Different ways of adding the same waves", fontsize=9.5)
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_wave_cost.png")
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print("wrote", out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        run()
    elif cmd == "picture":
        picture()
