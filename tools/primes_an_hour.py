"""Proven primes an hour at about 26,000 digits on this PC, for each way we have of finding them: report/figures/fig_primes_an_hour.png.

Dark bars are whole runs that were timed. Light bars are worked out from a measured test rate and the usual chance that a sieved candidate is
prime, 1.781 * ln(sieve depth) / ln(N); they are arithmetic, not runs, and the picture says so. Figures from results/gpu_roof_slot.json
and results/gpu_spiral4096.json (rounds 30 to 52).

  python tools/primes_an_hour.py
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import _paths

OUT = os.path.join(_paths.ROOT, "results")
g = json.load(open(os.path.join(OUT, "gpu_roof_slot.json")))
sp = json.load(open(os.path.join(OUT, "gpu_spiral4096.json")))


def chance(depth, bits):
    return 1.781 * math.log(depth) / (bits * math.log(2))


bits = 2 * 44100
old = g["present_same_day"]["2756_16384"]["tests_per_second"] * 3600 * chance(10 ** 13, bits)
prst = g["prst_same_day"]["44100"]["best_tests_per_second"] * 3600 * chance(10 ** 11, bits)
h1, h2 = g["hunt_26k"], g["hunt_26k_best"]
fair = h2["predicted_primes"] / h2["total_seconds"] * 3600
tog = g["together"]
both = fair + prst * tog["processor_tests_per_second"] / tog["processor_alone"]
spiral = sp["proven"] / ((sp["tested"] / 9.76 + 20 * 60) / 3600)           # the batch at the tuned program's rate, then about 20 minutes of proofs
rows = [
    ("Old proven-roof program\n(its rate, sieve to ten trillion)", old, False),
    ("Spiral formula, tuned\n(6 primes a batch, then 20 min of proofs)", spiral, False),
    ("New roof, first batch\n(5 primes, sieve to a billion)", h1["proven_primes_an_hour_all_counted"], True),
    ("New roof with every improvement\n(expected; the batch itself gave 40 by luck)", fair, False),
    ("Established program alone, on the processor\n(its rate, same sieve depth)", prst, False),
    ("New roof on the card and the established\nprogram on the processor, at once", both, False),
]
json.dump({"digits": 26000, "rows": [{"what": a.replace("\n", " "), "primes_an_hour": b, "a_timed_run": c} for a, b, c in rows]},
          open(os.path.join(OUT, "primes_an_hour.json"), "w"), indent=2)

INK, INK2, MUTED, GRID, AXIS, BLUE, LIGHT = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6", "#a9c8ec"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
                     "ytick.labelcolor": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": "white",
                     "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
fig, ax = plt.subplots(figsize=(8.4, 4.0))
ys = list(range(len(rows)))[::-1]
for y, (name, val, timed) in zip(ys, rows):
    ax.barh(y, val, height=0.62, color=BLUE if timed else LIGHT)
    ax.text(val + 0.6, y, f"{val:.0f}", va="center", ha="left", fontsize=9.5, color=INK)
ax.barh([-5], [0], color=BLUE, label="A whole run, timed")
ax.barh([-5], [0], color=LIGHT, label="Worked out from a measured rate (arithmetic, not a run)")
ax.set_ylim(-0.6, len(rows) - 0.4)
ax.set_yticks(ys)
ax.set_yticklabels([r[0] for r in rows], fontsize=8.6)
ax.set_xlim(0, max(r[1] for r in rows) * 1.15)
ax.set_xlabel("Proven primes an hour at about 26,000 digits, this PC")
ax.set_title("How fast each way finds proven primes of about 26,000 digits", fontsize=10.5)
ax.grid(axis="y", visible=False)
ax.legend(loc="upper right", fontsize=8.2)
fig.tight_layout()
out = os.path.join(_paths.ROOT, "report", "figures", "fig_primes_an_hour.png")
fig.savefig(out)
for name, val, timed in rows:
    print(f"{val:6.1f}  {'timed ' if timed else 'worked'}  {name.replace(chr(10), ' ')}")
print("wrote", out)
