"""Pictures for the two tests. Needs numpy + Pillow.

Run:  python visuals.py            (all pictures; the plane picture needs results/riesel_plane.npz)
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from quadratics import is_prime

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PAPER = (244, 239, 230)
INK = (31, 42, 51)
TERRACOTTA = (181, 83, 47)
TERRACOTTA_PALE = (226, 190, 172)
TEAL = (47, 110, 117)
TEAL_PALE = (176, 205, 205)
# knocked out by 3, 5, 7, 11 or 13, any other prime below 2000
CLASS = [PAPER, (212, 186, 138), (158, 188, 150), (140, 172, 200), (206, 158, 140), (226, 221, 211)]


def caption(img, lines, pad=14, size=20):
    try:
        font = ImageFont.truetype("segoeui.ttf", size)
    except OSError:
        font = ImageFont.load_default(size=size)
    h = pad * 2 + len(lines) * (size + 6)
    out = Image.new("RGB", (img.width, img.height + h), PAPER)
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    for i, (text, colour) in enumerate(lines):
        d.text((pad, img.height + pad + i * (size + 6)), text, fill=colour, font=font)
    return out


def sieve_bool(limit):
    s = np.ones(limit + 1, bool)
    s[:2] = False
    for i in range(2, int(limit ** 0.5) + 1):
        if s[i]:
            s[i * i::i] = False
    return s


def ulam(cells=701, scale=2):
    total = cells * cells
    prime = sieve_bool(total)
    pos = {}
    grid = np.zeros((cells, cells), np.int64)
    x = y = cells // 2
    dx, dy = 1, 0
    v, run, turns = 1, 1, 0
    while v <= total:
        for _ in range(run):
            if v > total:
                break
            grid[y, x] = v
            pos[v] = (x, y)
            x, y = x + dx, y + dy
            v += 1
        dx, dy = dy, -dx          # turn left (screen y points down)
        turns += 1
        if turns % 2 == 0:
            run += 1
    rgb = np.empty((cells, cells, 3), np.uint8)
    rgb[:] = PAPER
    rgb[prime[grid]] = INK
    img = Image.fromarray(rgb).resize((cells * scale, cells * scale), Image.NEAREST)
    d = ImageDraw.Draw(img)
    for a, strong, pale in ((17, TEAL, TEAL_PALE), (41, TERRACOTTA, TERRACOTTA_PALE)):
        n = 0
        while n * n + n + a <= total:
            val = n * n + n + a
            px, py = pos[val]
            cx, cy = px * scale, py * scale
            d.rectangle([cx - 2, cy - 2, cx + scale + 1, cy + scale + 1],
                        fill=strong if prime[val] else pale)
            n += 1
    img = caption(img, [
        (f"Ulam spiral of 1 to {total:,}. Dark dots are primes.", INK),
        ("Rust: n² + n + 41 (Euler). Solid = prime, pale = not prime.", TERRACOTTA),
        ("Teal: n² + n + 17. Each formula is a straight line in the spiral.", TEAL),
    ])
    img.save(os.path.join(OUT, "ulam_spiral.png"))


def plane_zoom(k_max=240, n_max=96, cell=10):
    ks = list(range(1, k_max, 2))
    img = Image.new("RGB", (len(ks) * cell, n_max * cell), PAPER)
    d = ImageDraw.Draw(img)
    small = [p for p in range(3, 2000) if is_prime(p)]
    for i, k in enumerate(ks):
        for n in range(1, n_max + 1):
            v = (k << n) - 1
            x0, y0 = i * cell, (n - 1) * cell
            if is_prime(v):
                d.rectangle([x0, y0, x0 + cell - 2, y0 + cell - 2], fill=INK)
                continue
            c = 0
            for p in small:
                if v % p == 0:
                    c = 1 if p == 3 else 2 if p == 5 else 3 if p == 7 else 4 if p <= 13 else 5
                    break
            d.rectangle([x0, y0, x0 + cell - 1, y0 + cell - 1], fill=CLASS[c])
    img = caption(img, [
        (f"k × 2^n − 1 for odd k = 1..{k_max - 1} (across) and n = 1..{n_max} (down). Dark squares are primes.", INK),
        ("Tinted cells are knocked out by a small prime: sand = 3, sage = 5, blue = 7, clay = 11 or 13, grey = larger.", INK),
        ("Columns where the stripes line up are nearly empty. Columns that dodge them are full of primes.", INK),
    ], size=18)
    img.save(os.path.join(OUT, "riesel_plane_zoom.png"))


def plane_full():
    path = os.path.join(OUT, "riesel_plane.npz")
    if not os.path.exists(path):
        print("skipping full plane picture: run riesel_plane.py first")
        return
    z = np.load(path)
    order = np.argsort(z["weight"], kind="stable")
    surv, prime = z["surv"][order], z["is_prime"][order]
    rgb = np.empty(surv.shape + (3,), np.uint8)     # rows = k, cols = n
    rgb[:] = PAPER
    rgb[surv] = (203, 190, 166)
    # thicken primes to 3x3 so they survive downscaling in a viewer
    fat = prime.copy()
    for dk in (-1, 0, 1):
        for dn in (-1, 0, 1):
            fat |= np.roll(np.roll(prime, dk, axis=0), dn, axis=1)
    rgb[fat] = INK
    rgb = rgb.transpose(1, 0, 2)                    # k across, n down
    img = Image.fromarray(np.ascontiguousarray(rgb))
    img = caption(img, [
        (f"All {len(order):,} odd k below {int(z['ks'].max()) + 1}, sorted left to right from fewest to most surviving cells. "
         f"n = {int(z['n_lo'])} at the top to {int(z['n_hi']) - 1} at the bottom.", INK),
        ("Pale = knocked out by a small prime. Tan = survived, so it needed a full test. Dark dots = primes. "
         "The dots thicken to the right only as fast as the tan does.", INK),
    ], size=22)
    img.save(os.path.join(OUT, "riesel_plane_sorted.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ulam()
    plane_zoom()
    plane_full()
    print("pictures written to", OUT)
