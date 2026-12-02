"""Draws the space spiral: two spirals rising through a stack of grids, and the distance between them at level L.

  python formulas/space_spiral_picture.py      writes report/figures/fig_space_spiral.png
"""
import cmath
import os

import gmpy2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import _paths
import space_spiral as ss

BLUE, ORANGE, INK, GRID = "#2a78d6", "#c7631d", "#333333", "#b9b6ab"
L = 4

# the smallest example at L = 4 that is prime and has a second spiral that is not a single point
best = None
for a in range(1, 6):
    for b in range(0, 6):
        for c in range(1, 4):
            for d in range(0, 4):
                z, w = (a, b), (c, d)
                if 2 <= ss.norm(w) < ss.norm(z) and ss.admissible(z, w) and gmpy2.is_prime(ss.number(z, w, L)):
                    if best is None or ss.norm(z) < ss.norm(best[0]):
                        best = (z, w)
z, w = best
zc, wc = complex(*z), complex(*w)
N = ss.number(z, w, L)
tip1, tip2 = zc ** L, 1j * wc ** L


def curve(base, turn, steps=400):
    """The smooth spiral through base^0, base^1, ..., base^L (times `turn`)."""
    r, th = abs(base), cmath.phase(base)
    ts = [L * k / steps for k in range(steps + 1)]
    pts = [turn * (r ** t) * cmath.exp(1j * th * t) for t in ts]
    return [p.real for p in pts], [p.imag for p in pts], ts


fig = plt.figure(figsize=(9.6, 4.6))
ax = fig.add_subplot(1, 2, 1, projection="3d")
R = max(abs(tip1), abs(tip2)) * 1.05
for k in range(L + 1):                                         # one flat grid of whole points per level
    ax.plot([-R, R, R, -R, -R], [-R, -R, R, R, -R], [k] * 5, color=GRID, lw=0.6)
x, y, t = curve(zc, 1)
ax.plot(x, y, t, color=BLUE, lw=1.8)
x, y, t = curve(wc, 1j)
ax.plot(x, y, t, color=ORANGE, lw=1.8)
for k in range(L + 1):
    p, q = zc ** k, 1j * wc ** k
    ax.scatter([p.real], [p.imag], [k], color=BLUE, s=22, depthshade=False)
    ax.scatter([q.real], [q.imag], [k], color=ORANGE, s=22, depthshade=False)
ax.plot([tip1.real, tip2.real], [tip1.imag, tip2.imag], [L, L], color=INK, lw=1.2, ls="--")
ax.set_zticks(range(L + 1))
ax.set_zlabel("level k")
ax.set_xticks([])
ax.set_yticks([])
ax.view_init(elev=22, azim=-58)
ax.set_title("Two spirals rising through a stack of grids", fontsize=10)

ax2 = fig.add_subplot(1, 2, 2)
lim = int(R) + 2
for g in range(-lim, lim + 1, max(1, lim // 12)):
    ax2.axhline(g, color=GRID, lw=0.3)
    ax2.axvline(g, color=GRID, lw=0.3)
ax2.plot([tip1.real, tip2.real], [tip1.imag, tip2.imag], color=INK, lw=1.2, ls="--")
ax2.scatter([tip1.real], [tip1.imag], color=BLUE, s=45, zorder=3, label=f"first spiral: z^{L},  z = {z[0]} + {z[1]}i")
ax2.scatter([tip2.real], [tip2.imag], color=ORANGE, s=45, zorder=3, label=f"second spiral: i·w^{L},  w = {w[0]} + {w[1]}i")
ax2.set_aspect("equal")
ax2.set_xlim(-lim, lim)
ax2.set_ylim(-lim, lim)
ax2.set_title(f"Level {L} from above: distance² = {N:,}, a prime", fontsize=10)
ax2.legend(loc="lower center", bbox_to_anchor=(0.5, -0.3), fontsize=8.5, frameon=False)
fig.tight_layout()
out = os.path.join(_paths.ROOT, "report", "figures", "fig_space_spiral.png")
fig.savefig(out, dpi=170, bbox_inches="tight")
print("wrote", out, "| z =", z, "w =", w, "N =", N, "N mod 16 =", N % 16)
