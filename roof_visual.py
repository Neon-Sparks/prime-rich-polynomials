"""Picture of the roof formula, N(n) = 2^b - (n^2 + n + A).

CPU only (PIL and PARI); it does not import the GPU code. The constant A is built by the same rule
as gpu_under.pick_a (every prime up to 43 can never divide a value), so it is an example, not the
constant of any particular GPU run. Speeds are read from results/gpu_under.json.

  python roof_visual.py
"""
import json
import os
import random

from cypari import pari
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")

BG, INK, SOFT, LINE = "#f4eee4", "#2b2a28", "#6f685d", "#cdbfa8"
TEAL, OCHRE, PLUM, BRICK = "#3d6b73", "#b5793a", "#7a4a5e", "#a8392c"
PALE, TAN = "#ddd2bf", "#b79a6b"
W = 2000
B = 256                      # 8 pieces of 32 binary digits: 78-digit numbers
N_SHOWN = 600
SIEVE_TO = 1000
A_BITS = 61


def font(size, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)


def small_primes(limit):
    return [p for p in range(2, limit) if all(p % q for q in range(2, int(p ** 0.5) + 1))]


def pick_a(b, rng):
    """Same rule as gpu_under.pick_a: A below 2^61 with 2^b - (n^2+n+A) never divisible by the first primes."""
    a0, mod, last = 0, 1, 2
    for p in small_primes(100):
        if mod * p >= 1 << (A_BITS - 3):
            break
        shift = pow(2, b, p)
        ok = [a for a in range(p) if all((n * n + n + a - shift) % p for n in range(p))]
        a0 += mod * ((rng.choice(ok) - a0) * pow(mod, -1, p) % p)
        mod *= p
        last = p
    return a0 + mod * rng.randrange(1, 8), last


def centred(d, x, y, text, f, fill=INK):
    d.text((x - d.textlength(text, font=f) / 2, y), text, font=f, fill=fill)


def bit_row(d, x0, y, value, cell, colour):
    bits = bin(value)[2:].zfill(B)
    for i, ch in enumerate(bits):
        x = x0 + i * cell
        d.rectangle((x, y, x + cell - 2, y + 30), fill=colour if ch == "1" else PALE)


def grid(d, x0, y0, cols, rows, colour, cell=15, triangle=False):
    for r in range(rows):
        for c in range(cols):
            if triangle and c < r:
                continue
            d.rectangle((x0 + c * cell, y0 + r * cell, x0 + c * cell + cell - 3, y0 + r * cell + cell - 3), fill=colour)


def main():
    rng = random.Random(0)
    a, last = pick_a(B, rng)
    roof = 1 << B
    values = [roof - (n * n + n + a) for n in range(N_SHOWN)]
    sieve = small_primes(SIEVE_TO)
    for p in small_primes(last + 1):                      # check the claim before drawing it
        assert all(v % p for v in values[:p]), p
    status = []
    for v in values:
        if any(v % p == 0 for p in sieve):
            status.append(0)
        else:
            status.append(2 if pari(f"isprime({v})") else 1)
    n_out, n_test, n_prime = status.count(0), status.count(1) + status.count(2), status.count(2)
    first = status.index(2)
    ordinary = int(pari(f"nextprime({(1 << (B - 1)) | random.Random(1).getrandbits(B - 1)})"))
    print(f"A = {a} ({a.bit_length()} binary digits); no prime up to {last} can divide a value")
    print(f"first {N_SHOWN} values: {n_out} knocked out by a prime below {SIEVE_TO}, {n_test} tested, {n_prime} prime")
    print(f"first prime at n = {first}: 2^{B} - {first * first + first + a}  ({len(str(values[first]))} digits)")
    with open(os.path.join(OUT, "gpu_under.json")) as fh:
        rows = json.load(fh)["rows"]

    img = Image.new("RGB", (W, 1370), BG)
    d = ImageDraw.Draw(img)
    d.text((40, 28), "The roof formula: numbers hung just under a power of two", font=font(38, True), fill=INK)
    d.text((40, 84), f"N(n) = 2^{B} − (n² + n + A).   The roof is 2^{B}, a 1 followed by {B} zeros in binary. "
                     "Each value hangs a little below it, and that makes it cheap to test.", font=font(21), fill=SOFT)

    # panel 1: the slope
    d.text((40, 142), f"1. The roof and its slope (the first {N_SHOWN} values, n = 0 to {N_SHOWN - 1})", font=font(26, True), fill=INK)
    x0, step, yr = 100, 3, 214
    d.rectangle((x0 - 30, yr, x0 + N_SHOWN * step + 30, yr + 10), fill=INK)
    d.text((x0 + N_SHOWN * step - 190, yr - 28), f"the roof: 2^{B}  (78 digits)", font=font(17, True), fill=INK)
    ys = yr + 78
    for k in range(4):                                    # the gap A, drawn broken because it is far out of scale
        d.line((x0 - 16, yr + 18 + k * 14, x0 - 16, yr + 26 + k * 14), fill=SOFT, width=2)
    d.text((x0 - 2, yr + 28), f"gap A = {a:,}  (not to scale)", font=font(16), fill=SOFT)
    top_drop = (N_SHOWN - 1) ** 2 + (N_SHOWN - 1)
    for n in range(N_SHOWN):
        x, y = x0 + n * step, ys + (n * n + n) / top_drop * 250
        if status[n] == 0:
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=PALE)
    for n in range(N_SHOWN):
        x, y = x0 + n * step, ys + (n * n + n) / top_drop * 250
        if status[n] == 1:
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=TAN)
    for n in range(N_SHOWN):
        x, y = x0 + n * step, ys + (n * n + n) / top_drop * 250
        if status[n] == 2:
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=TEAL, outline=BG, width=2)
    d.text((x0 + 60, ys + 150), "Each dot is one value. It drops by n² + n below the top of the slope.", font=font(18), fill=SOFT)
    ly = ys + 186
    for k, (col, r, text) in enumerate([(PALE, 4, f"knocked out by a small prime below {SIEVE_TO:,}: {n_out}"),
                                         (TAN, 5, f"survived, tested, not prime: {n_test - n_prime}"),
                                         (TEAL, 8, f"prime: {n_prime}")]):
        y = ly + k * 30
        d.ellipse((x0 + 70 - r, y + 12 - r, x0 + 70 + r, y + 12 + r), fill=col)
        d.text((x0 + 90, y), text, font=font(18), fill=INK)

    # panel 2: binary
    top2 = ys + 310
    d.text((40, top2), "2. What the numbers look like in binary (256 binary digits each; dark = 1, pale = 0)", font=font(26, True), fill=INK)
    cell, bx = 7, 100
    d.text((bx, top2 + 52), "An ordinary 78-digit prime: no structure", font=font(18), fill=INK)
    bit_row(d, bx, top2 + 80, ordinary, cell, OCHRE)
    d.text((bx, top2 + 132), f"A roof prime (n = {first}): a solid run of 1s, with the formula's part at the end", font=font(18), fill=INK)
    bit_row(d, bx, top2 + 160, values[first], cell, TEAL)
    solid = B - (first * first + first + a).bit_length()
    yb = top2 + 198
    d.line((bx, yb, bx + solid * cell - 4, yb), fill=TEAL, width=3)
    centred(d, bx + solid * cell / 2, yb + 6, f"{solid} ones in a row: the roof", font(17, True), TEAL)
    d.line((bx + solid * cell, yb, bx + B * cell - 2, yb), fill=BRICK, width=3)
    centred(d, bx + (solid + B) * cell / 2, yb + 6, f"last {B - solid}: set by n² + n + A", font(17, True), BRICK)

    # panel 3: work per step
    top3 = yb + 70
    d.text((40, top3), "3. Why each test is cheaper", font=font(26, True), fill=INK)
    d.text((40, top3 + 42), "Small multiplications in one step of the test, for a 78-digit number held in 8 pieces.",
           font=font(18), fill=SOFT)
    gy = top3 + 116
    d.text((40, gy - 32), "Ordinary number", font=font(20, True), fill=OCHRE)
    grid(d, 40, gy, 8, 8, OCHRE)
    centred(d, 40 + 60, gy + 128, "square: 64", font(16))
    grid(d, 200, gy, 8, 8, OCHRE)
    centred(d, 200 + 60, gy + 128, "reduce: 64", font(16))
    d.text((40, gy + 160), "128 in all", font=font(20, True), fill=INK)
    d.text((440, gy - 32), "Roof number", font=font(20, True), fill=TEAL)
    grid(d, 440, gy, 8, 8, TEAL, triangle=True)
    centred(d, 440 + 60, gy + 128, "square: 36", font(16))
    grid(d, 600, gy, 2, 8, TEAL)
    centred(d, 600 + 14, gy + 128, "fold: 16", font(16))
    d.text((440, gy + 160), "52 in all", font=font(20, True), fill=INK)
    d.text((40, gy + 200), "Anything that spills over the roof is folded back by multiplying", font=font(17), fill=SOFT)
    d.text((40, gy + 224), "it by the small number n² + n + A. An ordinary number needs a", font=font(17), fill=SOFT)
    d.text((40, gy + 248), "full second multiplication instead.", font=font(17), fill=SOFT)

    # panel 4: measured speed
    rx = 860
    d.text((rx, top3), "4. Measured on the graphics card: primes a second", font=font(26, True), fill=INK)
    d.text((rx, top3 + 42), "Bars are scaled so the 2D formula = 1 at each size.", font=font(18), fill=SOFT)
    unit = 300
    for k, r in enumerate(rows):
        y = top3 + 92 + k * 84
        d.text((rx, y + 14), f"{r['digits']} digits", font=font(20, True), fill=INK)
        d.rectangle((rx + 130, y, rx + 130 + unit, y + 26), fill=OCHRE)
        d.text((rx + 130 + unit + 12, y), f"2D formula: {r['gpu_2d_primes_per_second']:,.0f}", font=font(17), fill=INK)
        d.rectangle((rx + 130, y + 32, rx + 130 + unit * r["ratio"], y + 58), fill=TEAL)
        d.text((rx + 130 + unit * r["ratio"] + 12, y + 32), f"roof formula: {r['roof_primes_per_second']:,.0f}   "
               f"({r['ratio']:.2f} times)", font=font(17, True), fill=INK)

    d.text((40, 1326), "The counts in panel 3 are worked out from how the two programs multiply, not measured. Measured tests a second "
                       "at 78 digits: 2.7 times the 2D formula's. Primes from the speed runs are \"probable\" (one Fermat test each).",
           font=font(16), fill=SOFT)
    path = os.path.join(OUT, "roof_method.png")
    img.save(path)
    print("saved", path)


if __name__ == "__main__":
    main()
