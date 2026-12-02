"""Draws the league table of the project's methods: report/figures/fig_league.png.

The figures are the measured ones recorded in TESTS.md (rounds 12 to 52). The "promise" column is a judgment, not a measurement.

  python tools/league_table.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import _paths

GOOD, MID, WEAK, NONE = "#cfe3f7", "#eef1f4", "#e4e1d8", "#ffffff"
COLS = ["Method", "Gives", "Speed", "Biggest so far", "Richness", "Sizes", "Candidates", "Promise"]
ROWS = [
    (("Proven shape, squared\nlike a spiral", NONE), ("Proven (the test\nis the proof)", GOOD), ("8.6 a second at 26,500;\n0.54 at 101,000 (1.4 x PRST)", GOOD), ("26,645 digits", MID), ("Ordinary", WEAK),
     ("Any size from\n10,000 digits", GOOD), ("Endless", GOOD), ("●●●●●", NONE)),
    (("Spiral formula (tuned)", NONE), ("Proven", GOOD), ("9.4 tests a second\nat 24,000 digits", GOOD), ("44,589 digits", GOOD), ("High (not\nmeasured at size)", MID),
     ("Fixed bands only", WEAK), ("Limited; the list\nruns out", WEAK), ("●●●●○", NONE)),
    (("Two-slot spiral", NONE), ("Proven", GOOD), ("8.0 a second at 24,700\ndigits (0.82 of the tuned)", GOOD), ("35,061 digits", GOOD), ("As the spiral", MID),
     ("Any size from\n15,000 digits", GOOD), ("Endless", GOOD), ("●●●●●", NONE)),
    (("Step-changing spiral", NONE), ("Proven", GOOD), ("10.6 a second at 8,200\ndigits (new arithmetic)", MID), ("21,032 digits", GOOD), ("6 to 9, grows\nwith the steps", MID),
     ("Any size", GOOD), ("Endless", GOOD), ("●●●○○", NONE)),
    (("Space Spiral", NONE), ("Probable only; no proof\nfound (small ones by ECPP)", WEAK), ("3.2 a second at 35,200\ndigits (as the two-slot)", GOOD), ("35,176 digits\n(probable)", MID), ("7.4, same as\nthe spiral", MID),
     ("Any size from\n15,000 digits", GOOD), ("Endless", GOOD), ("●●●○○", NONE)),
    (("Proven shape\n(old program)", NONE), ("Proven (an easy,\nwell-known shape)", MID), ("0.22 a second at 101,000\ndigits; 0.6 of PRST's rate", WEAK), ("30,209 digits", MID), ("Ordinary", WEAK),
     ("Any size", GOOD), ("Endless", GOOD), ("●●○○○", NONE)),
    (("Roof formula", NONE), ("Probable only", WEAK), ("4.2 a second at 24,000\ndigits; fastest when small", MID), ("30,209 digits\n(probable)", MID), ("About 7", MID),
     ("Any size", GOOD), ("Endless", GOOD), ("●●○○○", NONE)),
    (("2D formula", NONE), ("Probable (provable\nup to about 2,000 digits)", MID), ("585,000 a second\nat 327 digits", GOOD), ("327 digits", WEAK),
     ("11.7 (above the published\nrecord, if an assumption holds)", GOOD), ("Up to 327 digits", WEAK), ("Endless", GOOD), ("●●○○○", NONE)),
    (("Woven formula", NONE), ("Richness only; no\nprime-finding program", WEAK), ("-", NONE), ("111-digit numbers", WEAK), ("15.77, our richest\n(independently confirmed)", GOOD),
     ("-", NONE), ("-", NONE), ("●●○○○", NONE)),
    (("Prime maker", NONE), ("Every prime up\nto a limit", MID), ("28.8 billion numbers\na second", GOOD), ("Lists up to 10¹⁸", MID), ("-", NONE), ("Small primes only", WEAK),
     ("-", NONE), ("●○○○○", NONE)),
    (("Riemann's waves", NONE), ("A true pattern,\nbut dearer than testing", WEAK), ("About 800 answers\na second", WEAK), ("-", NONE), ("-", NONE), ("Fades as\nnumbers grow", WEAK),
     ("-", NONE), ("●○○○○", NONE)),
]

fig, ax = plt.subplots(figsize=(15.5, 9.0))
ax.axis("off")
widths = [0.135, 0.15, 0.15, 0.1, 0.175, 0.105, 0.135, 0.07]
table = ax.table(cellText=[[c[0] for c in row] for row in ROWS], colLabels=COLS, cellColours=[[c[1] for c in row] for row in ROWS],
                 colWidths=widths, loc="center", cellLoc="left")
table.auto_set_font_size(False)
table.set_fontsize(7.9)
table.scale(1, 3.1)
for (r, c), cell in table.get_celld().items():
    cell.set_edgecolor("#b9b6ab")
    cell.set_linewidth(0.6)
    if r == 0:
        cell.set_facecolor("#333333")
        cell.set_text_props(color="white", fontweight="bold")
    elif c == 0:
        cell.set_text_props(fontweight="bold")
    elif c == 7:
        cell.set_text_props(fontsize=12, color="#2a78d6")
ax.set_title("League table of our methods (blue = strong, grey = weak; the Promise column is a judgment, not a measurement)\n"
             "Against established software on this PC (rounds 50 to 52): the roof squared like a spiral is level with PRST to 27,000 digits\nand about 1.4 times its rate from 100,000 to 400,000; the tuned spiral is level; the old proven-shape program runs at about half", fontsize=10.5, pad=4)
out = os.path.join(_paths.ROOT, "report", "figures", "fig_league.png")
fig.savefig(out, dpi=170, bbox_inches="tight")
print("wrote", out)
