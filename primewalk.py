"""Round 6, test 10: the prime walk.

Step forward once per whole number. At each prime turn left if p = 1 (mod 4), right if p = 3 (mod 4).
Controls keep the same primes but choose each turn by a coin flip.
Pass/fail criteria are fixed in TESTS.md. CPU only.
Run:  python primewalk.py
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

N = 10 ** 8
CONTROLS = 200
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PAPER, INK, RUST, TEAL = (244, 239, 230), (31, 42, 51), (181, 83, 47), (47, 110, 117)


def odd_primes(limit):
    s = np.ones(limit // 2, bool)          # s[i] <-> 2i+1
    s[0] = False
    for i in range(1, int(limit ** 0.5) // 2 + 1):
        if s[i]:
            s[2 * i * (i + 1)::2 * i + 1] = False
    return 2 * np.nonzero(s)[0].astype(np.int64) + 1


def path(primes, turns):
    """Corner points of the walk: between primes it goes straight for (gap) steps."""
    heading = np.cumsum(turns) % 4
    gap = np.diff(primes)
    dx = np.array([1, 0, -1, 0])[heading[:-1]] * gap
    dy = np.array([0, 1, 0, -1])[heading[:-1]] * gap
    return np.concatenate([[0], np.cumsum(dx)]), np.concatenate([[0], np.cumsum(dy)])


def draw(panels, name, size=900):
    font = ImageFont.truetype("segoeui.ttf", 20) if os.name == "nt" else ImageFont.load_default(size=20)
    span = max(max(np.ptp(x), np.ptp(y)) for x, y, _ in panels) * 1.05
    img = Image.new("RGB", (size * len(panels), size + 70), PAPER)
    d = ImageDraw.Draw(img)
    for k, (x, y, label) in enumerate(panels):
        cx, cy = (x.max() + x.min()) / 2, (y.max() + y.min()) / 2
        px = ((x - cx) / span + 0.5) * size + k * size
        py = (0.5 - (y - cy) / span) * size
        step = max(1, len(px) // 400_000)
        pts = list(zip(px[::step].tolist(), py[::step].tolist()))
        third = len(pts) // 3
        for part, colour in ((pts[:third + 1], INK), (pts[third:2 * third + 1], TEAL), (pts[2 * third:], RUST)):
            d.line(part, fill=colour, width=1)
        d.text((k * size + 14, size + 8), label, fill=INK, font=font)
        d.text((k * size + 14, size + 36), "dark = first third of the walk, teal = middle, rust = last third",
               fill=INK, font=font)
    img.save(os.path.join(OUT, name))


def main():
    os.makedirs(OUT, exist_ok=True)
    primes = odd_primes(N)
    turns = np.where(primes % 4 == 1, 1, -1).astype(np.int8)
    bal = np.cumsum(turns, dtype=np.int64)
    real_max = int(np.abs(bal).max())
    rng = np.random.default_rng(10)
    ctrl = np.empty(CONTROLS)
    keep = None
    for i in range(CONTROLS):
        t = (rng.integers(0, 2, len(primes), dtype=np.int8) * 2 - 1).astype(np.int8)
        ctrl[i] = np.abs(np.cumsum(t, dtype=np.int64)).max()
        if i == 0:
            keep = t
    lo, hi = np.percentile(ctrl, [0.5, 99.5])
    a_pass = not (lo <= real_max <= hi)
    print(f"{len(primes):,} primes below {N:,}; final imbalance (right minus left) {-int(bal[-1]):,}")
    print(f"largest imbalance: real walk {real_max:,}; coin-flip walks: middle 99% is {lo:,.0f} to {hi:,.0f} "
          f"(median {np.median(ctrl):,.0f})")
    print(f"share of the walk with more right turns than left: {np.mean(bal < 0):.1%}")
    print(f"10A real walk outside the middle 99% of chance  -> {'PASS' if a_pass else 'FAIL'}")

    half = int(np.searchsorted(primes, N // 2))
    prev, nxt = bal[half - 1:-1], turns[half:]
    use = prev != 0
    correct = int(np.sum(nxt[use] == -np.sign(prev[use])))
    n = int(use.sum())
    acc = correct / n
    z = (acc - 0.5) / (0.5 / n ** 0.5)
    b_pass = z > 3
    print(f"10B predict 'the side that is behind' on the held-back half: {acc:.4%} correct over {n:,} primes "
          f"(z = {z:.1f})  -> {'PASS' if b_pass else 'FAIL'}")

    small = primes < 10 ** 7
    x, y = path(primes[small], turns[small])
    cx, cy = path(primes[small], keep[small])
    draw([(x, y, "Real primes below 10,000,000: left at 4k+1, right at 4k+3"),
          (cx, cy, "Same primes, each turn decided by a coin flip")], "prime_walk.png")
    with open(os.path.join(OUT, "primewalk_summary.json"), "w") as f:
        json.dump({"N": N, "primes": int(len(primes)), "real_max_imbalance": real_max,
                   "control_low": float(lo), "control_high": float(hi), "control_median": float(np.median(ctrl)),
                   "final_imbalance_right_minus_left": -int(bal[-1]),
                   "share_right_ahead": float(np.mean(bal < 0)),
                   "10A": bool(a_pass), "10B": {"accuracy": acc, "n": n, "z": z, "pass": bool(b_pass)}},
                  f, indent=2)


if __name__ == "__main__":
    main()
