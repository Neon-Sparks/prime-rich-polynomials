"""Picture of the woven method: which thread blocks which prime, and what the cloth lets through.

Reads results/gpu_woven3.json (the three-shape champion) and draws results/woven_method.png.
A thread n^2 + n + A blocks an odd prime p when 1 - 4A is a non-residue mod p.
The cloth row is drawn from exact root counts of the multiplied-out formula, not from the threads,
and the script reports any prime where the two disagree.

  python woven_visual.py
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")

BG, INK, SOFT, WARP = "#f4eee4", "#2b2a28", "#6f685d", "#cdbfa8"
THREADS = ["#3d6b73", "#b5793a", "#7a4a5e"]          # muted teal, ochre, plum
FADED = ["#c9d6d6", "#e9d9c2", "#dccdd3"]
HOLE = "#a8392c"
W = 2000
LEFT = 290
P_MAX = 2200
N_DETAIL = 56


def font(size, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)


def odd_primes(limit):
    sieve = bytearray([1]) * (limit + 1)
    out = []
    for p in range(3, limit + 1, 2):
        if sieve[p]:
            out.append(p)
            sieve[p * p::2 * p] = bytearray(len(sieve[p * p::2 * p]))
    return out


def blocks(a, p):
    """True when n^2 + n + a is never divisible by the odd prime p."""
    d = (1 - 4 * a) % p
    return d != 0 and pow(d, (p - 1) // 2, p) == p - 1


def roots(coeffs, p):
    count = 0
    for n in range(p):
        acc = 0
        for c in coeffs:
            acc = (acc * n + c) % p
        count += acc == 0
    return count


def centred(draw, x, y, text, f, fill=INK):
    draw.text((x - draw.textlength(text, font=f) / 2, y), text, font=f, fill=fill)


def main():
    with open(os.path.join(OUT, "gpu_woven3.json")) as fh:
        row = max(json.load(fh)["rows"], key=lambda r: r["score_to_1e6"])
    consts, mults = row["constants"], row["multipliers"]
    coeffs = [int(c) for c in row["coefficients"]]
    primes = odd_primes(P_MAX)
    thread = [[blocks(a, p) for p in primes] for a in consts]
    cloth = [roots(coeffs, p) == 0 for p in primes]
    odd_ones = [p for i, p in enumerate(primes) if cloth[i] != any(t[i] for t in thread)]
    holes = [p for i, p in enumerate(primes) if not cloth[i]]
    first_hole = holes[0]
    below = [i for i, p in enumerate(primes) if p < first_hole]
    left1 = sum(not thread[0][i] for i in below)
    left2 = sum(not (thread[0][i] or thread[1][i]) for i in below)
    left3 = sum(not cloth[i] for i in below)
    print(f"constants {consts}, multipliers {mults}")
    print(f"odd primes below {first_hole}: {len(below)}; get past thread 1: {left1}; past 1 and 2: {left2}; "
          f"past all three (exact root counts): {left3}")
    print(f"holes below {P_MAX}: {holes}")
    print(f"primes where cloth differs from 'any thread blocks': {odd_ones or 'none'}")

    img = Image.new("RGB", (W, 1270), BG)
    d = ImageDraw.Draw(img)
    names = [f"Thread {i + 1}:  n² + n + {a:,}" for i, a in enumerate(consts)]

    d.text((40, 28), "The woven formula: three simple shapes woven into one cloth", font=font(38, True), fill=INK)
    d.text((40, 84), "Each thread is the simple shape n² + n + A. A thread blocks a prime when that prime can never divide "
                     "its values. The cloth blocks a prime if any one thread does.", font=font(21), fill=SOFT)

    # panel 1: the weave, first primes
    top, cw, rh = 190, 30, 58
    d.text((40, 140), f"1. The weave, prime by prime (the first {N_DETAIL} odd primes)", font=font(26, True), fill=INK)
    xs = [LEFT + i * cw + cw // 2 for i in range(N_DETAIL)]
    for i, x in enumerate(xs):
        centred(d, x, top, str(primes[i]), font(13), SOFT)
    y0 = top + 30
    for t in range(3):
        y = y0 + t * rh + rh // 2
        d.text((40, y - 13), names[t] if t < 2 else f"Thread 3:  n² + n + A₃", font=font(17), fill=THREADS[t])
        d.line((LEFT, y, LEFT + N_DETAIL * cw, y), fill=FADED[t], width=6)
    for x in xs:                                         # warp: one line per prime, over the faded threads
        d.line((x, y0 + 4, x, y0 + 3 * rh + 86), fill=WARP, width=3)
    for t in range(3):
        y = y0 + t * rh + rh // 2
        for i, x in enumerate(xs):
            if thread[t][i]:
                d.rounded_rectangle((x - cw // 2 + 1, y - 13, x + cw // 2 - 1, y + 13), 5, fill=THREADS[t])
    yc = y0 + 3 * rh + 50
    d.text((40, yc - 14), "The cloth (all three)", font=font(19, True), fill=INK)
    for i, x in enumerate(xs):
        box = (x - cw // 2 + 1, yc - 20, x + cw // 2 - 1, yc + 20)
        if cloth[i]:
            first = next(t for t in range(3) if thread[t][i])
            d.rectangle(box, fill=THREADS[first])
        else:
            d.rectangle(box, outline=HOLE, width=3)
    ky = yc + 44
    d.text((LEFT, ky), "Solid block = the thread passes over the prime and blocks it.   Pale line = the prime gets past that "
                       "thread.   Cloth colour = the first thread that blocks the prime.", font=font(17), fill=SOFT)
    d.text((LEFT, ky + 26), f"A₃ = {consts[2]:,}.   Thread 2 was chosen to cover the gaps thread 1 leaves, and thread 3 to "
                            "cover what both miss.", font=font(17), fill=SOFT)

    # panel 2: every odd prime below P_MAX
    top2 = ky + 96
    d.text((40, top2), f"2. The same cloth, every odd prime below {P_MAX:,} ({len(primes)} of them)", font=font(26, True), fill=INK)
    sw = (W - LEFT - 40) / len(primes)
    sy = top2 + 56
    for t in range(4):
        y = sy + t * 30 + (14 if t == 3 else 0)
        label = f"Thread {t + 1}" if t < 3 else "The cloth"
        d.text((40, y - 2), label, font=font(17, t == 3), fill=THREADS[t] if t < 3 else INK)
        for i in range(len(primes)):
            x = LEFT + i * sw
            if t < 3:
                d.rectangle((x, y, x + sw - 1, y + 20), fill=THREADS[t] if thread[t][i] else FADED[t])
            elif cloth[i]:
                d.rectangle((x, y, x + sw - 1, y + 28), fill=THREADS[next(k for k in range(3) if thread[k][i])])
            else:
                d.rectangle((x - 1, y - 8, x + sw, y + 36), fill=HOLE)
    yb = sy + 3 * 30 + 14 + 44
    for mark in (3, 500, 1000, 1500, 2000):
        i = min(range(len(primes)), key=lambda k: abs(primes[k] - mark))
        x = LEFT + i * sw + sw / 2
        d.line((x, yb - 6, x, yb), fill=SOFT, width=2)
        centred(d, x, yb + 2, f"{primes[i]:,}", font(15), SOFT)
    d.text((LEFT, yb + 30), f"No prime below {first_hole:,} can ever divide a value of the woven formula.",
           font=font(18), fill=INK)
    d.text((LEFT, yb + 56), f"Red = holes, primes that get past all three threads. Below {P_MAX:,} they are: "
           + ", ".join(f"{h:,}" for h in holes), font=font(18, True), fill=HOLE)

    # panel 3: gaps left, and richness
    top3 = yb + 116
    d.text((40, top3), f"3. How the gaps close (the {len(below)} odd primes below {first_hole:,})", font=font(26, True), fill=INK)
    bx, bw = 470, 420
    for k, (label, left, col) in enumerate([("Past thread 1", left1, THREADS[0]),
                                            ("Past threads 1 and 2", left2, THREADS[1]),
                                            ("Past all three", left3, THREADS[2])]):
        y = top3 + 62 + k * 56
        d.text((40, y + 4), label, font=font(20), fill=INK)
        d.rectangle((bx, y, bx + bw, y + 34), outline=WARP, width=2)
        if left:
            d.rectangle((bx, y, bx + max(4, round(bw * left / len(below))), y + 34), fill=col)
        d.text((bx + bw + 16, y + 3), f"{left} of {len(below)}", font=font(20, True), fill=INK)

    rx = 1080
    d.text((rx, top3), "Richness as threads are added", font=font(26, True), fill=INK)
    scale = 46
    bars = [("1 thread", 8.30, THREADS[0]), ("2 threads", 11.34, THREADS[1]), ("3 threads", 13.96, THREADS[2])]
    for k, (label, val, col) in enumerate(bars):
        y = top3 + 62 + k * 56
        d.text((rx, y + 4), label, font=font(20), fill=INK)
        d.rectangle((rx + 130, y, rx + 130 + val * scale, y + 34), fill=col)
        d.text((rx + 130 + val * scale + 12, y + 3), f"{val:.2f}", font=font(20, True), fill=INK)
    xr = rx + 130 + 11.31 * scale
    for yy in range(top3 + 50, top3 + 62 + 3 * 56, 12):
        d.line((xr, yy, xr, yy + 6), fill=INK, width=2)
    centred(d, xr, top3 + 62 + 3 * 56 + 2, "published 2D record, 11.31", font(16), SOFT)

    d.text((40, 1228), "Richness = how many times likelier a value is to be prime than a random number of the same size. "
                       "The 2D record is for a degree-2 formula; the woven one is degree 8, so it is a different category.",
           font=font(16), fill=SOFT)
    path = os.path.join(OUT, "woven_method.png")
    img.save(path)
    print("saved", path)


if __name__ == "__main__":
    main()
