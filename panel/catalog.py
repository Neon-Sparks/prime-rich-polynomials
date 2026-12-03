"""What the control panel offers: the methods, the sizes each one really supports, and the time estimates.

Standard library only (the server imports this). The speeds come from the measured results in results/*.json;
nothing here runs on the graphics card. Every number the browser sends is checked here before anything starts.
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
TESTED_MB = 12282                      # the RTX 4070 the batch sizes were tuned on
LOG10_2 = math.log10(2)
CHANCE_K = 1.781                       # the programs' own rule: chance = 1.781 * ln(sieve depth) / ln(N)

# Seconds to start a program (load the graphics-card library, build the routines, load the list of primes).
# Measured with the panel's own test runs on 2 December 2026 (the routines were already compiled and cached;
# the very first run on a computer compiles them and takes longer).
STARTUP = {"factory": 2, "deep": 2, "kara": 3, "roof_ntt": 10, "proven_small": 2, "proven_big": 10,
           "spiral": 10, "wheel": 1, "step": 10,
           "wide": 15, "space": 15, "step2": 10,     # the three newer ones: not timed by the panel (start, list of sieve primes)
           "roof_slot": 15,                          # not timed by the panel (start, list of sieve primes, the tables)
           "standard": 2, "proven_cpu": 2}           # processor: start the pool and sieve the first block (not timed)


def load(name):
    try:
        with open(os.path.join(RESULTS, name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def digits_pow2(bits):
    return int(bits * LOG10_2) + 1


def interp(points, x):
    """Straight-line interpolation on log scales through (x, y) points; flat beyond the ends."""
    pts = sorted(points)
    if not pts:
        return None
    if x <= pts[0][0]:
        return pts[0][1]
    if x >= pts[-1][0]:
        return pts[-1][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            t = (math.log(x) - math.log(x0)) / (math.log(x1) - math.log(x0))
            return math.exp(math.log(y0) + t * (math.log(y1) - math.log(y0)))
    return pts[-1][1]


def chance(depth, bits):
    return CHANCE_K * math.log(depth) / (bits * math.log(2))


def pow2_floor(x):
    return 1 << max(0, int(x).bit_length() - 1)


def scaled_batch(batch, scale):
    """Batch sizes were tuned for 12 GB; on a smaller card they shrink in proportion (to a power of two)."""
    if scale >= 0.95:
        return batch
    return max(256, pow2_floor(batch * scale))


# ---------------------------------------------------------------- measured speeds
def rates():
    r = {}
    d = load("gpu_factory.json")
    if d:
        r["factory"] = {"pps": [(x["digits"], x["gpu_primes_per_second"]) for x in d["rows"]],
                        "tps": [(x["digits"], x["gpu_tests_per_second"]) for x in d["rows"]]}
    d = load("gpu_deep.json")
    if d:
        r["deep"] = {"pps": [(x["digits"], x["deep_primes_per_second"]) for x in d["rows"]],
                     "tps": [(x["digits"], x["deep_tests_per_second"]) for x in d["rows"]]}
    d = load("gpu_proven.json")
    if d:
        r["proven_small"] = {"pps": [(x["digits"], x["proven_primes_per_second"]) for x in d["rows"]],
                             "tps": [(x["digits"], x["proven_tests_per_second"]) for x in d["rows"]]}
    k, kf = load("gpu_kara.json"), load("gpu_kara_find1040.json")
    if k and kf:
        # The find command tests 2,048 at a time and sieves as it goes: at 10,019 digits it ran at kf's rate,
        # 0.55 of the bench rate. The same share is assumed at 2,004 and 5,010 digits.
        share = kf["tests_per_second"] / next(x["kara_tests_per_second"] for x in k["rows"] if x["bits"] == 33280)
        r["kara"] = {x["bits"] // 32: x["kara_tests_per_second"] * share for x in k["rows"]}
    d = load("gpu_roof_ntt.json")
    if d and d.get("rate"):
        r["roof_ntt"] = {x["limbs"]: x["tests_per_second"] for x in d["rate"] if x["batch"] == 8192}
    pb, pn = load("gpu_proven_big1040_sieved.json"), load("gpu_proven_ntt_rate.json")
    r["proven_big"] = {}
    if pb:
        r["proven_big"][1040] = pb["tests_per_second"]
    if pn:
        for x in pn["rows"]:
            if x["batch"] == 8192 and x["limbs"] in (3136, 10496):
                r["proven_big"][x["limbs"]] = x["tests_per_second"]
    d = load("gpu_spiral2.json")
    if d:
        a, rt = d.get("again", {}), d.get("rate", {})
        r["spiral"] = {}
        for L, small in ((4096, "L4096"), (8192, "L8192")):
            big = rt.get(f"new_{L}")
            if big and small in a:
                bits = big["bits"]
                r["spiral"][L] = {"bits": bits,
                                  "steps": [(a[small]["candidates"], a[small]["seconds_tuned"] / bits),
                                            (big["batch"], big["seconds_per_squaring_step"])]}
    d = load("gpu_wheel.json")
    if d and "time_new" in d:
        t = d["time_new"]
        r["wheel"] = t["seconds"] / (t["to"] - t["from"])        # seconds per number above 10^9
    return r


# Observed share of the sieved spiral candidates that turned out prime (rounds 30 and 31), and the proof times.
SPIRAL_HIT = {4096: 6 / 8192, 8192: 1 / 8192}
SPIRAL_CPU = {4096: 1100.0, 8192: 2600.0}                 # GMP + PARI checks and the curve proof, per prime, in parallel
SPIRAL_DIGITS = {4096: (23500, 24650), 8192: (44200, 46750)}

WHEEL_SIZES = [10 ** 9, 2 * 10 ** 9, 5 * 10 ** 9, 10 ** 10, 2 * 10 ** 10, 5 * 10 ** 10, 10 ** 11, 2 * 10 ** 11, 5 * 10 ** 11,
               10 ** 12, 2 * 10 ** 12, 5 * 10 ** 12, 10 ** 13]
PI = {10 ** 9: 50847534, 10 ** 10: 455052511, 10 ** 11: 4118054813, 10 ** 12: 37607912018, 10 ** 13: 346065536839}

PROVEN_BIG = {1040: {"batch": 4096, "program": "gpu/gpu_trillion.py (Sieved) with gpu/gpu_proven_big.py", "list": "sieved_1040.npz"},
              3136: {"batch": 8192, "program": "gpu/gpu_proven_ntt.py (Fast)", "list": "sieved_3136.npz"},
              10496: {"batch": 8192, "program": "gpu/gpu_proven_ntt.py (Fast)", "list": "sieved_10496.npz"}}
ROOF_NTT = (2496, 3136)
KARA = (208, 520, 1040)


def fmt_int(n):
    return f"{int(n):,}"


def fmt_big(n):
    """Below a million: the exact number with commas. From a million up: three significant figures and a word
    (27.8 billion, 1.78 million, 10 trillion). The exact values stay in the run's record."""
    n = float(n)
    if abs(n) < 1e6:
        return f"{round(n):,}"
    units = ((1e6, "million"), (1e9, "billion"), (1e12, "trillion"))
    for i, (unit, word) in enumerate(units):
        v = n / unit
        if abs(v) >= 1000 and i + 1 < len(units):
            continue
        if abs(v) >= 1000:
            return f"{v:,.0f} {word}"
        s = f"{v:.{max(0, 2 - int(math.floor(math.log10(abs(v)))))}f}"
        if float(s) >= 1000 and i + 1 < len(units):            # 999.5 billion rounds to 1 trillion
            continue
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return f"{s} {word}"
    return f"{round(n):,}"


def fmt_bytes(b):
    b = float(b)
    for unit, word in ((1e12, "TB"), (1e9, "GB"), (1e6, "MB"), (1e3, "KB")):
        if b >= unit:
            v = b / unit
            return f"{v:,.0f} {word}" if v >= 100 else f"{v:.3g} {word}"
    return f"{int(b)} bytes"


def wheel_label(x):
    return fmt_big(x)


# ---------------------------------------------------------------- the catalogue
METHOD_TEXT = {
    "two_d": ("2D formula", "probable",
              "Tries the numbers n² + n + A for n = 1, 2, 3 and so on. A is a fixed number, picked so that no small prime "
              "divides any of them. You get primes of exactly the size you ask for."),
    "roof": ("Roof formula", "probable",
             "Numbers just below a power of two: 2^b minus a small amount. The fastest method at small sizes. Above about 10,000 digits the "
             "proven shape squared like a spiral is faster, and its primes are proven."),
    "proven": ("Proven shape", "proven",
               "Numbers of the shape 2^b − n·2^a + 1. Their shape lets the test itself be a proof, so every prime it finds "
               "is certainly prime."),
    "spiral": ("Spiral formula", "proven",
               "A newer formula, |z^L − i|², where z = a + bi is a point on a square grid. The graphics card tests a list of "
               "prepared candidates; the processor then proves each prime it finds."),
    "step": ("Step-changing spiral", "proven",
             "A product of m neighbouring grid points, z(z+1)···(z+m−1), minus i, size squared. Every prime it finds is proven, "
             "at any size; it is slower per test than the spiral formula because it needs general-purpose arithmetic."),
    "wheel": ("Prime maker", "proven",
              "Counts every prime up to the number you choose and shows the largest ones. The count is compared with the "
              "known count where one is known."),
    "wide": ("Spiral formula, any size", "proven",
             "The spiral formula |z^L − i|² with roomier arithmetic, so z can be large: any number of digits, not only a few "
             "fixed bands. The candidates come from a patch of the grid sieved on the card; every prime it finds is proven."),
    "space": ("Space spiral", "probable",
              "|z^L − i·w^L|² with z = 3w + 1, w = c + di a grid point. Probable primes only: no proof is known for this shape. "
              "Each one the card passes is checked again on the processor (GMP and PARI)."),
    "step2": ("Step-changing spiral, faster arithmetic", "proven",
              "The same numbers as the step-changing spiral, tested on the card with faster general arithmetic (about 1.5 times "
              "as fast). Every prime it finds is proven the same way."),
    "standard": ("Standard numbers (established program)", "proven",
                 "Ordinary numbers k·2^n + 1 with a small odd k, the kind the established program PRST is built for. Sieved on "
                 "the processor, then tested and proven by PRST (Proth's theorem). The yardstick our own methods are compared with."),
}
# The new card method sits beside the proven shape on the page (the dict's order is the page's order).
METHOD_TEXT = dict(list(METHOD_TEXT.items())[:3] + [
    ("roof_slot", ("Proven shape, squared like a spiral", "proven",
                   "Numbers 2^(2m) − k·2^m + 1 with a small k. The card squares them the way it squares the spiral formula, "
                   "about twice as fast as the proven shape above. Every prime it finds is proven: Proth's test is a proof for this shape. "
                   "About 6,000 to 394,000 digits; graphics card only."))] + list(METHOD_TEXT.items())[3:])


LIMIT_2D = 327                      # gpu_factory.py: `assert self.nl <= 34`, numbers up to 1,088 bits
WHEEL_MIN, WHEEL_MAX = 10, 10 ** 18  # gpu_wheel.py: `hi <= (isqrt(10**18))**2`; its stored primes reach 10^9 = sqrt(10^18)
PI.update({10 ** 14: 3204941750802, 10 ** 15: 29844570422669, 10 ** 16: 279238341033925})
KARA_TO, PROVEN_SMALL_TO = 1999, 32  # engines by size (limbs of 32 bits): the small program, then Karatsuba, then the transform
SPIRAL_LS = [1 << k for k in range(4, 23)]
LIST_MAX = 5000                      # primes listed on the page and in the run's record; the file has them all


def spiral_band(L):
    """Digits of |z^L - i|^2 for the candidates gpu_spiral.Spiral(L) sieves: a^2 + b^2 from nmax/2 to nmax."""
    nmax = (((1 << 31) - (1 << 26)) * 2) // L
    return int(L * math.log10(nmax / 2)) + 1, int(L * math.log10(nmax)) + 1


def spiral_list(L):
    """The prepared candidate list for L: the project's own (results/) if there is one, else the panel's (results/panel/work/)."""
    own = os.path.join(RESULTS, f"spiral_sieved_{L}.npz")
    return own if os.path.exists(own) else os.path.join(RESULTS, "panel", "work", f"spiral_sieved_{L}.npz")


def ntt_lg(nl):
    """gpu_ntt.params: the transform length 2^lg for numbers of nl limbs (copied here: the server has no CuPy)."""
    bits = 32 * nl
    for lg in range(8, 27):
        for w in range(8, 33):
            nd = -(-bits // w)
            if 2 * nd <= (1 << lg) and nd * (1 << (2 * w)) < (1 << 62):
                return lg
    return None


def gpu_bytes(eng, v, batch):
    """None per candidate if the size is beyond the transform of gpu_ntt.py (lengths up to 2^26). Otherwise roughly how much card memory a run needs: the fixed part (the list of primes to a billion and its roots,
    the library) and the part per candidate in a batch."""
    if eng in ("wide", "space", "step2"):
        return new_gpu_bytes(eng, v)
    if eng == "roof_slot":                                     # 2L digits (32-bit) and two transforms of L (64-bit) per candidate
        L = roof_slot_L(v)
        if L is None:
            return 0.4e9, None
        return 0.4e9 + 6 * roof_slot_kcount() * L * 8, float(2 * L * 4 + 2 * L * 8 + 16)
    base = 1.0e9
    if eng in ("roof_ntt", "proven_big", "step"):
        nl0 = v if eng != "step" else int(step_digits(v, step_width(v) - 1, STEP_ROWS) / LOG10_2) // 32 + 2
        if (eng != "proven_big" or v >= 2000) and ntt_lg(nl0) is None:
            return base, None
    if eng == "roof_ntt":
        per = v * 4 + (2 * v + 16) * 4 + (1 << ntt_lg(v)) * 8
    elif eng == "proven_big":
        per = v * 4 + ((3 * v + 16) * 4 + (1 << ntt_lg(v)) * 8 if v >= 2000 else (6 * v + 72) * 4)
    elif eng == "spiral":
        lo, hi = spiral_band(v)
        per = 16 * v + hi * 3.33 / 8 + 64
        base = 0.4e9
    elif eng == "step":                                        # three transform-length arrays of 64-bit words, about 5 of NL limbs
        nl = int(step_digits(v, step_width(v) - 1, STEP_ROWS) / LOG10_2) // 32 + 2
        per = 3 * (1 << ntt_lg(nl)) * 8 + 5 * nl * 4
        base = 0.4e9
    else:
        return base, 0.0
    return base, float(per)


def fit_batch(eng, v, batch, free_bytes, smallest=64):
    """Halve the batch until it fits in 85% of the card's free memory. Returns (batch, need, None) or (None, need, why)."""
    base, per = gpu_bytes(eng, v, batch)
    if per is None:
        return None, None, ("This size is beyond the program's arithmetic: its exact transform (gpu_ntt.py) goes up to "
                            "2^26 words, about 180 million digits.")
    if free_bytes is None or per == 0:
        return batch, base + per * batch, None
    b = batch
    while b > smallest and base + per * b > 0.85 * free_bytes:
        b //= 2
    need = base + per * b
    if need > 0.85 * free_bytes:
        return None, need, (f"This size needs about {fmt_bytes(need)} on the graphics card even with {fmt_int(b)} candidates at a time; "
                            f"the card has {fmt_bytes(free_bytes)} free.")
    return b, need, None


def nl_for(d):
    return max(8, round(d * math.log2(10) / 32))


def make_size(method, v, gpu_ok=True, r=None, device="gpu"):
    """One size of one method, for any value the program can take; None if the program cannot take it.
    device = "cpu": the same size, run on the processor (cpu_size); None if the method has no processor route."""
    r = r if r is not None else rates()
    if device == "cpu" and method != "standard":
        if method not in CPU_ENGINE:
            return None
        base = make_size(method, v, True, r)
        return cpu_size(method, base) if base else None
    primes_amount = {"kind": "primes", "min": 1, "max": 10 ** 9, "default": 10, "text": "How many primes to find"}
    batches = lambda b: {"kind": "batches", "min": 1, "max": 100000, "default": 1, "batch": b,
                         "text": f"How many batches (each batch tests up to {fmt_int(b)} candidates)"}
    s = {"value": v, "available": gpu_ok, "why_not": "" if gpu_ok else "No NVIDIA graphics card", "notes": []}
    if method == "two_d":
        if not (isinstance(v, int) and 20 <= v <= LIMIT_2D):
            return None
        s.update(label=f"{v} digits", digits=v, engine="factory", amount=primes_amount, tested=v <= 300)
    elif method == "roof":
        if not (isinstance(v, int) and v >= 8):
            return None
        dg = digits_pow2(32 * v)
        if v <= 104:
            s.update(engine="deep", amount=primes_amount, tested="deep" in r)
        elif v <= KARA_TO:
            s.update(engine="kara", amount=dict(primes_amount, default=3), tested=v in r.get("kara", {}))
        else:
            s.update(engine="roof_ntt", amount=batches(8192), tested=v in r.get("roof_ntt", {}))
        s.update(label=f"{fmt_int(dg)} digits", digits=dg)
    elif method == "proven":
        if not (isinstance(v, int) and v >= 8):
            return None
        dg = digits_pow2(32 * v)
        s.update(label=f"{fmt_int(dg)} digits", digits=dg)
        if v <= PROVEN_SMALL_TO:
            s.update(engine="proven_small", amount=primes_amount, tested="proven_small" in r)
        else:
            spec = PROVEN_BIG.get(v)
            has_list = bool(spec) and os.path.exists(os.path.join(RESULTS, spec["list"]))
            s.update(engine="proven_big", amount=batches(8192 if v >= 2000 else 4096),
                     tested=has_list and v in r.get("proven_big", {}), sieved_list=has_list)
            if not has_list:
                s["notes"].append("No candidate list sieved to 10 trillion exists for this size, so the program's own sieve "
                                  "(to a billion) is used: it is shallower, so fewer of the candidates are primes.")
    elif method == "spiral":
        if v not in SPIRAL_LS:
            return None
        lo, hi = spiral_band(v)
        have = os.path.exists(spiral_list(v))
        s.update(label=f"L = {fmt_int(v)}: about {fmt_big(round((lo + hi) / 2, -2))} digits ({fmt_int(lo)} to {fmt_int(hi)})",
                 digits=(lo + hi) // 2, engine="spiral", tested=v in r.get("spiral", {}) and spiral_list(v).startswith(RESULTS) and have,
                 amount={"kind": "candidates", "min": 1, "max": 10 ** 7, "default": 64 if v in (4096, 8192) else 256,
                         "text": "How many candidates to test (one batch)"})
        if not have:
            s["notes"].append(f"No candidate list exists yet for L = {fmt_int(v)}: the run first builds it (the sieve with "
                              f"primes of the form 1 mod {fmt_int(4 * v)} below 4 billion) and keeps it in results/panel/work/.")
    elif method == "step":
        if not (isinstance(v, int) and v >= 8):
            return None
        lo, hi = step_digits(v), step_digits(v, step_width(v) - 1, STEP_ROWS)
        s.update(label=f"{fmt_int(v)} steps: {fmt_int(lo)} to {fmt_int(hi)} digits", digits=lo, digits_max=hi, engine="step",
                 tested=v in STEP_TESTED,
                 amount={"kind": "primes", "min": 1, "max": 10 ** 6, "default": 1, "text": "How many proven primes to find"})
        s["notes"].append(f"Candidates: columns 0 to {step_width(v) - 1}, rows 1 to {STEP_ROWS}, sieved on the card to "
                          f"{fmt_big(step_limit(lo))}; then " + ("tested on the processor with GMP (below 2,000 digits the card is "
                                                                   "not worth starting)" if lo < STEP_CARD_FROM else "tested on the card")
                          + ", and every find confirmed (GMP, PARI BPSW) and proven on the processor.")
    elif method == "wheel":
        if not (isinstance(v, int) and WHEEL_MIN <= v <= WHEEL_MAX):
            return None
        s.update(label=f"every prime up to {fmt_big(v)}", digits=len(str(v)), engine="wheel", amount={"kind": "none"},
                 tested="wheel" in r and v <= 10 ** 13)
    elif method in ("wide", "space"):
        if not (isinstance(v, int) and v >= GRID_MIN_DIGITS):
            return None
        L = grid_L(method, v)
        if L is None:
            return None
        row = grid_tested(method, L, v)
        s.update(label=f"about {fmt_int(v)} digits (L = {fmt_int(L)})", digits=v, L=L, engine=method, tested=row is not None,
                 rate_row=row, hit=(row or {}).get("hit"),
                 amount={"kind": "candidates", "min": 1, "max": 10 ** 6, "default": 1024,
                         "text": "How many candidates to test"})
        room = "2^59 / L" if method == "wide" else "2^58 / L"
        s["notes"].append(f"L = {fmt_int(L)}: the smallest power of two for which the grid points needed (norm about "
                          f"10^(digits / L)) fit the program's arithmetic (norm up to {room}); a smaller L is faster.")
        s["notes"].append(f"Candidates: a patch of the grid {GRID_COLS} columns by {GRID_ROWS} rows, sieved on the card with the "
                          f"primes 1 mod {fmt_int(4 * L)} below {fmt_big(grid_limit(L))}; the next patch to the right when it is used up.")
        if method == "space":
            s["notes"].append("Probable primes; no proof is known for this shape. Each one is checked again on the processor "
                              "(GMP Fermat test to base 3 and PARI's BPSW); a candidate the card flags as unsettled is re-tested with GMP.")
        else:
            s["notes"].append("Each prime the card finds is then checked with GMP and PARI and proven on the processor "
                              "(the spiral formula's curve proof, formulas/spiral_proof.py).")
    elif method == "step2":
        if not (isinstance(v, int) and v >= 8):
            return None
        lo, hi = step_digits(v), step_digits(v, step_width(v) - 1, STEP_ROWS)
        s.update(label=f"{fmt_int(v)} steps: {fmt_int(lo)} to {fmt_int(hi)} digits", digits=lo, digits_max=hi, engine="step2",
                 tested=v in STEP2_TESTED,
                 amount={"kind": "primes", "min": 1, "max": 10 ** 6, "default": 1, "text": "How many proven primes to find"})
        s["notes"].append(f"Candidates: columns 0 to {step_width(v) - 1}, rows 1 to {STEP_ROWS}, sieved on the card to "
                          f"{fmt_big(step_limit(lo))}; then " + ("tested on the processor with GMP (below 2,000 digits the card is "
                                                                   "not worth starting, so this is the same as the step-changing spiral)"
                                                                   if lo < STEP_CARD_FROM else "tested on the card with the faster arithmetic (gpu/gpu_step2.py)")
                          + ", and every find confirmed (GMP, PARI BPSW) and proven on the processor.")
    elif method == "roof_slot":
        if not isinstance(v, int):
            return None
        L = roof_slot_L(v)
        if L is None:
            return None
        dg = digits_pow2(2 * v)
        row = roof_slot_tested(L, dg)
        s.update(label=f"about {fmt_int(dg)} digits (m = {fmt_int(v)}, L = {fmt_int(L)})", digits=dg, L=L, engine="roof_slot",
                 tested=row is not None, rate_row=row,
                 amount={"kind": "batches", "min": 1, "max": 100000, "default": 1, "batch": 8192,
                         "text": "How many batches (each batch tests up to 8,192 candidates)"})
        depth = roof_slot_depth(dg)
        s["depth"] = depth
        s["notes"].append(f"Numbers 2^(2m) − k·2^m + 1, m from {fmt_int(v)} upward, every usable k between −509 and 509 (a multiple of 3); "
                          f"one window of exponents per batch, sieved on the card with the primes up to {DEPTH_WORDS[depth]} (to a billion, "
                          f"then carried on, every strike checked on the processor), then tested on the card (gpu/gpu_roof_slot.py, "
                          f"L = {fmt_int(L)}, exponents up to {fmt_int(roof_slot_mmax(L))}).")
        s["notes"].append("Every number that passes Proth's test (base 3) is proven prime, because the test is a proof for this shape; each one is confirmed again with GMP on the processor.")
    elif method == "standard":
        if not (isinstance(v, int) and v >= standard_n(STANDARD_MIN_DIGITS)):
            return None
        dg = standard_digits(v)
        ok = prst_ok()
        s.update(label=f"{fmt_int(dg)} digits (k·2^{v} + 1)", digits=dg, engine="standard", device="cpu", available=ok,
                 why_not="" if ok else STANDARD_MISSING, tested=ok and prst_rate(dg, CPU_THREADS) is not None,
                 amount={"kind": "primes", "min": 1, "max": 10 ** 6, "default": 1, "text": "How many proven primes to find"})
        s["notes"].append(f"Numbers k·2^{v} + 1 with odd k from {fmt_int(STANDARD_K0)} upward, sieved on the processor with the primes up to "
                          f"{fmt_big(CPU_SIEVE)}, then given to PRST 14.0 (one copy per processor thread), which proves each prime by Proth's theorem.")
        s["notes"].append("Always runs on the processor, whichever 'Run on' choice is made.")
    else:
        return None
    return s


def method_sizes(method, gpu_ok=True, info=None):
    """The measured ('tested') sizes of a method, for the hints beside the size box."""
    r = rates()
    vals = {"two_d": [20, 100, 300, LIMIT_2D], "roof": [8, 19, 32, 104] + list(KARA) + list(ROOF_NTT),
            "proven": [8, 32] + list(PROVEN_BIG), "spiral": [2048, 4096, 8192, 16384], "wheel": WHEEL_SIZES,
            "step": [100, 600, 1500, 3300],
            "wide": [3000] + [x["digits"] for x in grid_rows("wide")], "space": [3000] + [x["digits"] for x in grid_rows("space")],
            "step2": [600, 1500, 3300],
            "roof_slot": [roof_slot_m(d) for d in (10019, 26551, 101108, 196693)],
            "standard": [standard_n(d) for d in (10019, 30209, 101108)]}[method]
    return [s for s in (make_size(method, v, gpu_ok, r) for v in vals) if s]


def find_size(method, value):
    return make_size(method, value)


# What the page shows beside the typed size.
SIZE_INPUT = {
    "two_d": {"kind": "digits", "text": f"Any whole number of digits from 20 to {LIMIT_2D}; it is used exactly as typed. "
                                        "Sizes above 300 have not been timed.", "hints": [20, 100, 300, LIMIT_2D]},
    "roof": {"kind": "digits", "text": "Any size from 78 digits up, in steps of about 9.6 digits. Timed sizes:",
             "hints": [184, 1002, 2004, 5010, 10019, 24044, 30209]},
    "proven": {"kind": "digits", "text": "Any size from 78 digits up, in steps of about 9.6 digits. Timed sizes:",
               "hints": [309, 10019, 30209, 101108]},
    "spiral": {"kind": "digits", "text": "L is a power of two; the size is moved to the nearest one. Some sizes:",
               "hints": [spiral_band(L)[0] // 2 + spiral_band(L)[1] // 2 for L in (2048, 4096, 8192, 16384)]},
    "step": {"kind": "digits", "text": "Any size from about 300 digits up; the number of steps m is chosen from the digits. "
                                       "Timed: 1,500 steps (about 8,200 digits) and 3,300 steps (about 20,300 digits).",
             "hints": [600, 3000, 8224, 20354]},
    "wheel": {"kind": "up_to", "text": "Any whole number from 10 up to 10¹⁸ (the limit of the program's arithmetic). "
                                       "Type it in full (1000000000) or as 1e9. Timed up to 10¹³.",
              "hints": [10 ** 9, 10 ** 11, 10 ** 13, 10 ** 15]},
    "wide": {"kind": "digits", "text": "Any whole number of digits from 300 up; it is used as typed, and the panel picks L. "
                                       "Timed: 24,662 digits (L = 2,048) and 35,072 digits (L = 4,096).",
             "hints": [3000, 24662, 35072]},
    "space": {"kind": "digits", "text": "Any whole number of digits from 300 up; it is used as typed, and the panel picks L. "
                                        "Timed: 35,222 digits (L = 4,096).",
              "hints": [3000, 35222]},
    "step2": {"kind": "digits", "text": "Any size from about 300 digits up; the number of steps m is chosen from the digits. "
                                        "Timed: 1,500 steps (about 8,200 digits) and 3,300 steps (about 20,300 digits).",
              "hints": [600, 3000, 8224, 20354]},
    "roof_slot": {"kind": "digits", "text": "Any whole number of digits from 6,000 to about 394,000; the exponent m and the length L are "
                                            "chosen from it. Timed: 10,019, 26,551, 101,108, 196,693 and 393,989 digits.",
                  "hints": [10019, 26551, 101108, 196693]},
    "standard": {"kind": "digits", "text": "Any whole number of digits from 100 up; the exponent n is chosen from it. PRST was timed at "
                                           "10,019 to 101,108 digits on this computer.",
                 "hints": [3000, 10019, 30209, 101108]},
}


def parse_up_to(raw):
    """A whole number written in full, with commas or spaces, or as 1e9, 2.5e10 or 10^9."""
    import re
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, float):
        return int(raw) if raw.is_integer() else None
    if not isinstance(raw, str) or len(raw) > 40:
        return None
    t = raw.strip().replace(",", "").replace(" ", "").replace("_", "").lower()
    if re.fullmatch(r"\d+", t):
        return int(t)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)e\+?(\d{1,2})", t)
    if m:
        mant, e = m.group(1), int(m.group(2))
        whole, _, frac = mant.partition(".")
        if len(frac) > e:
            return None
        return int(whole + frac + "0" * (e - len(frac)))
    m = re.fullmatch(r"10(?:\^|\*\*)(\d{1,2})", t)
    if m:
        return 10 ** int(m.group(1))
    return None


TWO_D_TOO_BIG = ("The 2D formula's program was written for numbers up to about {limit} digits (its arithmetic stops at "
                 "1,088 bits), so it cannot make {d}-digit primes. The roof formula is the same n² + n + A pattern, counted "
                 "down from a power of two, and that is what makes big sizes affordable.")


def resolve(method, body):
    """From what the page sends to one size the program can take. Returns (size dict, note, None) or (None, None, error).
    The typed number is never trusted: it is checked here and moved to the nearest size the method can really do.
    body["device"] ("gpu", the default, or "cpu") says where it runs; the sizes are the same on both."""
    if not isinstance(method, str) or method not in METHOD_TEXT:
        return None, None, "There is no method of that name. Choose one of: " + ", ".join(v[0] for v in METHOD_TEXT.values()) + "."
    device = body.get("device", "gpu")
    if device not in ("gpu", "cpu", "both"):
        return None, None, "Run on must be 'gpu' (the graphics card), 'cpu' (the processor) or 'both'."
    if device == "both":
        if method not in BOTH_METHODS:
            return None, None, BOTH_ONLY
        if not prst_ok():
            return None, None, "Both at once needs PRST on the processor. " + STANDARD_MISSING
    if method == "standard":
        device = "cpu"                                         # PRST: always the processor
    if device == "cpu" and method not in CPU_ENGINE:
        return None, None, GPU_ONLY.get(method, "This method runs on the graphics card only.")
    s, note, err = _resolve(method, body)
    if not err and device == "both":
        return dict(s, device="both"), note, None
    if err or device == "gpu" or method == "standard":
        return s, note, err
    c = cpu_size(method, s)
    return (c, note, None) if c else (None, None, f"{METHOD_TEXT[method][0]} cannot take that size on the processor.")


def _resolve(method, body):
    if method == "wheel":
        raw = body.get("up_to", body.get("size"))
        x = parse_up_to(raw)
        if x is None:
            return None, None, "Type the 'up to' number as a whole number, for example 1000000000 or 1e9."
        if not WHEEL_MIN <= x <= WHEEL_MAX:
            return None, None, (f"The prime maker's arithmetic works from {WHEEL_MIN} up to 10¹⁸ (its stored primes reach "
                                f"10⁹, the square root of 10¹⁸). {fmt_big(x)} is outside that.")
        exact = fmt_int(x)
        return make_size("wheel", x), f"Counts every prime up to {exact}" + ("." if exact == fmt_big(x) else f" ({fmt_big(x)}).") , None
    if "digits" in body:
        d, err = check_int(body.get("digits"), "number of digits")
        if err:
            return None, None, err
        if method == "two_d":
            if d > LIMIT_2D:
                return None, None, TWO_D_TOO_BIG.format(limit=LIMIT_2D, d=fmt_int(d))
            if d < 20:
                return None, None, "The 2D formula starts at 20 digits."
            return make_size("two_d", d), f"Uses exactly {fmt_int(d)} digits.", None
        if method in ("roof", "proven"):
            if d < 78:
                return None, None, f"{METHOD_TEXT[method][0]} starts at 78 digits (the program's smallest size, 8 words of 32 bits)."
            s = make_size(method, nl_for(d))
            note = (f"Uses exactly {fmt_int(d)} digits." if s["digits"] == d else
                    f"This method works in steps: the nearest size it can do is {fmt_int(s['digits'])} digits.")
            return s, note, None
        if method == "step2":
            if d < STEP_MIN_DIGITS:
                return None, None, f"The step-changing spiral starts at about {STEP_MIN_DIGITS} digits (fewer steps give numbers too small to be worth a proof)."
            m = step_m_for(d)
            s = make_size("step2", m)
            return s, (f"{fmt_int(m)} steps: the candidates have {fmt_int(s['digits'])} to {fmt_int(s['digits_max'])} digits "
                       f"(the steps are chosen so that the smallest has at least {fmt_int(d)})."), None
        if method in ("wide", "space"):
            if d < GRID_MIN_DIGITS:
                return None, None, f"{METHOD_TEXT[method][0]} starts at {GRID_MIN_DIGITS} digits here."
            s = make_size(method, d)
            if s is None:
                return None, None, (f"{fmt_int(d)} digits is beyond the sizes this program can take here "
                                    f"(L up to {fmt_int(GRID_LS[-1])}, about {fmt_big(grid_max_digits(method))} digits).")
            return s, f"Uses {fmt_int(d)} digits with L = {fmt_int(s['L'])} (the smallest power of two that fits).", None
        if method == "step":
            if d < STEP_MIN_DIGITS:
                return None, None, f"The step-changing spiral starts at about {STEP_MIN_DIGITS} digits (fewer steps give numbers too small to be worth a proof)."
            m = step_m_for(d)
            s = make_size("step", m)
            return s, (f"{fmt_int(m)} steps: the candidates have {fmt_int(s['digits'])} to {fmt_int(s['digits_max'])} digits "
                       f"(the steps are chosen so that the smallest has at least {fmt_int(d)})."), None
        if method == "spiral":
            L = min(SPIRAL_LS, key=lambda L: abs(sum(spiral_band(L)) / 2 - d))
            lo, hi = spiral_band(L)
            if d < spiral_band(16)[0] // 2 or d > spiral_band(SPIRAL_LS[-1])[1] * 2:
                return None, None, (f"The spiral formula's sizes run from about {fmt_int(spiral_band(16)[0])} to "
                                    f"{fmt_big(spiral_band(SPIRAL_LS[-1])[1])} digits.")
            return make_size("spiral", L), f"L works in powers of two: the nearest is L = {fmt_int(L)}, primes of {fmt_int(lo)} to {fmt_int(hi)} digits.", None
        if method == "roof_slot":
            top = digits_pow2(2 * (roof_slot_mmax(ROOF_SLOT_LS[-1]) - ROOF_SLOT_ROOM))
            if not ROOF_SLOT_MIN_DIGITS <= d <= top:
                return None, None, (f"This method takes {fmt_int(ROOF_SLOT_MIN_DIGITS)} to {fmt_int(top)} digits (the largest exponent its "
                                    f"exact arithmetic carries at L = {fmt_int(ROOF_SLOT_LS[-1])} is {fmt_int(roof_slot_mmax(ROOF_SLOT_LS[-1]))}).")
            m = roof_slot_m(d)
            s = make_size("roof_slot", m)
            return s, f"m = {fmt_int(m)}: the first candidates have {fmt_int(s['digits'])} digits (L = {fmt_int(s['L'])}).", None
        if method == "standard":
            if d < STANDARD_MIN_DIGITS:
                return None, None, f"Standard numbers start at {STANDARD_MIN_DIGITS} digits here."
            n = standard_n(d)
            s = make_size("standard", n)
            return s, f"n = {fmt_int(n)}: k·2^{n} + 1 with k from {fmt_int(STANDARD_K0)} has {fmt_int(s['digits'])} digits.", None
    size, err = check_int(body.get("size"), "size")
    if err:
        return None, None, err
    s = find_size(method, size)
    if s is None:
        return None, None, f"{METHOD_TEXT[method][0]} cannot take that size."
    return s, "", None


def check_int(x, name):
    if isinstance(x, bool) or not isinstance(x, int):
        if isinstance(x, float) and x.is_integer() and abs(x) < 2 ** 53:
            return int(x), None
        return None, f"The {name} must be a whole number."
    return x, None


def validate(method, size, amount, device="gpu"):     # device: "gpu", "cpu" or "both"
    """Returns (size dict, amount, None) or (None, None, polite error text). `size` is an exact size value."""
    s, _, err = resolve(method, {"size": size, "device": device})
    if err:
        return None, None, err
    return check_amount(s, amount)


def check_amount(s, amount):
    spec = s["amount"]
    if spec["kind"] == "none":
        return s, 0, None
    if amount is None:
        amount = spec["default"]
    amount, err = check_int(amount, "amount")
    if err:
        return None, None, err
    if not spec["min"] <= amount <= spec["max"]:
        return None, None, f"The amount must be between {fmt_int(spec['min'])} and {fmt_int(spec['max'])}."
    return s, amount, None


def hours_text(sec):
    sec = max(0, float(sec))
    if sec < 90:
        n = max(1, round(sec))
        return f"about {n} second" + ("" if n == 1 else "s")
    if sec < 5400:
        return f"about {round(sec / 60)} minutes"
    h = sec / 3600
    return f"about {h:.1f} hours" if h < 10 else f"about {round(h)} hours"


def expected_primes(s, amount, batch):
    eng, v = s["engine"], s["value"]
    if eng in ("factory", "deep", "proven_small", "kara", "step"):
        return amount
    if eng == "roof_ntt":
        return amount * batch * chance(10 ** 9, 32 * v)
    if eng == "proven_big":
        return amount * batch * chance(10 ** 13 if s.get("sieved_list") else 10 ** 9, 32 * v)
    if eng == "spiral":
        return amount * SPIRAL_HIT.get(v, 0.0) if v in SPIRAL_HIT else None
    if eng == "wheel":
        return PI.get(v) or v / (math.log(v) - 1.08)
    if eng == "step2":
        return amount
    if eng in ("wide", "space"):
        return amount * s["hit"] if s.get("hit") else None
    if eng == "roof_slot":                                     # the program's own prediction (gpu_roof_slot.hunt)
        return amount * batch * chance(s.get("depth", 10 ** 9), 2 * v)
    return None


def estimate(method, s, amount, start=None, left=None, scale=1.0, batch=None, measured=None, threads=None):
    """Time and expected primes. Tested sizes: from the project's measured speeds. Other sizes: from a speed the panel
    measured on this computer at or near the size, if any; else no time estimate (seconds = None)."""
    eng, v, digits = s["engine"], s["value"], s["digits"]
    if s.get("device") == "cpu":
        return cpu_estimate(s, amount, threads or CPU_THREADS, measured)
    batch = batch or (s["amount"].get("batch") if s["amount"]["kind"] == "batches" else (amount if eng == "spiral" else None))
    primes = expected_primes(s, amount, batch)
    notes = list(s.get("notes", []))
    if not s.get("tested"):
        if measured:
            spt = measured["sec_per_test"] * (digits / measured["digits"]) ** 2.5
            if eng in ("factory", "deep", "proven_small"):
                ppt = measured.get("primes_per_test")
                tests = amount / ppt if ppt else None
            elif eng == "kara":
                p = chance(10 ** 9, 32 * v)
                tests = math.ceil(amount / (2048 * p)) * 2048
            elif eng == "wheel":
                tests = v
            elif eng in ("step", "step2"):
                ppt = measured.get("primes_per_test")
                tests = amount / ppt if ppt else amount / step_chance(digits, step_limit(digits))
            elif eng in ("wide", "space"):
                tests = amount
            else:
                tests = amount * batch
            if tests:
                sec = STARTUP[eng] + tests * spt
                notes.insert(0, f"Untested size. Speed measured on this computer on {measured['date']}"
                                + ("" if measured["digits"] == digits else f" at {fmt_int(measured['digits'])} digits") + ".")
                return {"seconds": sec, "primes": primes, "notes": notes, "batch": batch, "long": sec > 3600,
                        "time_text": hours_text(sec), "untested": True, "measured": measured}
        notes.insert(0, "Untested size: no time estimate. The panel will measure the speed in the first minute and then show the time left.")
        return {"seconds": None, "primes": primes, "notes": notes, "batch": batch, "long": False,
                "time_text": "No time estimate (untested size)", "untested": True}
    r = rates()
    sec = STARTUP[eng]
    if eng in ("factory", "deep", "proven_small"):
        pps = interp(r[eng]["pps"], digits)
        tps = interp(r[eng]["tps"], digits)
        if eng == "deep":
            pps *= 0.9                                    # the find loop paces itself to about one second a step
        sec += max(1.0, amount / pps)
        notes.append(f"Measured speed near this size: about {fmt_big(pps)} primes a second ({fmt_big(tps)} numbers tested a second).")
        if eng == "deep":
            notes.append("The first run on a computer builds a list of the primes up to a billion (about a minute, 200 MB).")
    elif eng == "kara":
        tps = r["kara"][v]
        p = chance(10 ** 9, 32 * v)
        nb = math.ceil(amount / (2048 * p))                   # the find loop tests 2,048 candidates at a time
        sec += nb * 2048 / tps + math.ceil(amount / 10) * {208: 0.5, 520: 1.5, 1040: 6.0}.get(v, 5.0)   # + PARI's checks
        notes.append(f"Tests about {tps:,.1f} candidates a second; about one in {round(1 / p):,} is prime, so one prime every "
                     f"{hours_text(1 / (tps * p))[6:]}. The time is random: it can be half or twice this.")
    elif eng in ("roof_ntt", "proven_big"):
        full = s["amount"]["batch"]
        tps = r[eng][v] * batch / full
        p = chance(10 ** 9 if eng == "roof_ntt" else 10 ** 13, 32 * v)
        per_batch = batch / tps
        sec += amount * per_batch + primes * {2496: 120, 3136: 180, 1040: 5, 10496: 600}.get(v, 60)
        notes.append(f"One batch of {fmt_int(batch)} candidates takes {hours_text(per_batch)}; about one candidate in "
                     f"{round(1 / p):,} is prime.")
    elif eng == "spiral":
        sp = r["spiral"][v]
        (b0, t0), (b1, t1) = sp["steps"]
        step = t0 if batch <= b0 else t0 + (t1 - t0) * (batch - b0) / (b1 - b0)
        gpu = sp["bits"] * step
        sec += gpu + SPIRAL_CPU[v] * (1 - math.exp(-primes))
        notes.append(f"Graphics card part: {hours_text(gpu)}. Each prime found then needs {hours_text(SPIRAL_CPU[v])} "
                     f"on the processor for its proof (several at once).")
        notes.append("Expected primes are based on the 7 found in the first two batches, so they are rough.")
    elif eng == "step":
        t = STEP_TESTED[v]
        p = step_chance(digits, step_limit(digits))
        tps = t["tps"] * (batch or t["batch"]) / t["batch"] if batch and batch < t["batch"] else t["tps"]
        proof = t["proof8"] or step_proof_seconds(digits)
        sec += t["sieve"] + amount / (p * tps) + amount * (proof + 30)
        notes.append(f"Sieve about {hours_text(t['sieve'])[6:]}; the card tests about {tps:.2f} candidates a second and about one in "
                     f"{round(1 / p):,} is prime (from round 39), so the time is partly luck. Each prime then needs about "
                     f"{hours_text(proof)[6:]} to prove on 8 processor threads (longer if the processor is busy).")
    elif eng == "step2":
        t = STEP2_TESTED[v]
        p = step_chance(digits, step_limit(digits))
        tps = t["tps"] * (batch or t["batch"]) / t["batch"] if batch and batch < t["batch"] else t["tps"]
        proof = t["proof8"] or step_proof_seconds(digits)
        sec += t["sieve"] + amount / (p * tps) + amount * (proof + 30)
        notes.append(f"Sieve about {hours_text(t['sieve'])[6:]}; the card tests about {tps:.2f} candidates a second with the faster "
                     f"arithmetic (round 45) and about one in {round(1 / p):,} is prime, so the time is partly luck. Each prime then needs "
                     f"about {hours_text(proof)[6:]} to prove on 8 processor threads (longer if the processor is busy).")
    elif eng in ("wide", "space"):
        row = s["rate_row"]
        tps = row["tps"] * (row["digits"] / digits) ** 2
        full = row["batch"]
        b = min(batch or full, amount)
        gpu, left = 0.0, amount
        while left > 0:                                       # below a full batch the card is not fully used (rounds 31 and 32: 256 took 0.37 of 8,192)
            n = min(b, left)
            gpu += n / tps if n >= full else (full / tps) * (n / full) ** GRID_SMALL_K
            left -= n
        cpu = GRID_CPU[eng](digits)
        sec += gpu + (cpu * (1 - math.exp(-primes)) if primes else 0.0)
        notes.append(f"Graphics card part: {hours_text(gpu)} (measured: {row['tps']:.2f} tests a second at {fmt_int(row['digits'])} digits, "
                     f"{fmt_int(full)} at once; a smaller batch is less efficient).")
        if eng == "wide":
            notes.append(f"Each prime found then needs about {hours_text(cpu)[6:]} on the processor for its proof (several at once).")
        else:
            notes.append(f"Each prime found is then checked on the processor (GMP and PARI), about {hours_text(cpu)[6:]}. "
                         "Probable primes; no proof is known for this shape.")
        if primes:
            notes.append(f"Expected primes are based on {row['hit_text']}, so they are rough.")
        else:
            notes.append("No primes have been counted at this size, so there is no expected number.")
    elif eng == "roof_slot":
        row = s["rate_row"]
        full = s["amount"]["batch"]
        tps = row["tps"] * (batch / full if batch < full else 1.0)    # a smaller batch is assumed to take as long (as roof_ntt above)
        per_batch = batch / tps
        depth = s.get("depth", 10 ** 9)
        sieve_s = DEPTH_SECONDS.get(depth, 0)
        sec += amount * (per_batch + sieve_s)
        notes.append(f"One batch of {fmt_int(batch)} candidates takes {hours_text(per_batch)} on the card (measured in rounds 51 and 52: "
                     f"{row['tps']:.2f} tests a second at {fmt_int(row['digits'])} digits, 8,192 at once), plus about {fmt_int(sieve_s)} seconds "
                     f"to make the primes up to {DEPTH_WORDS[depth]} for its sieve (measured); about one candidate in "
                     f"{round(1 / chance(depth, 2 * v)):,} is prime, so the number found is partly luck.")
        notes.append("Not included: the rest of the sieve (a few seconds) and the GMP confirmation of each find on the processor.")
    elif eng == "wheel":
        above = max(0, v - 10 ** 9)
        sec += above * r["wheel"] * (1 + 0.15 * max(0, math.log10(max(v, 1e11)) - 11))
        notes.append("Primes up to a billion come from the stored list; the graphics card makes the rest.")
        if v > 10 ** 11:
            notes.append("Measured up to 10¹¹; beyond that the time is extrapolated.")
    return {"seconds": sec, "primes": primes, "notes": notes, "batch": batch, "long": sec > 3600,
            "time_text": hours_text(sec), "untested": False}


def primes_text(primes, kind):
    if primes is None:
        return "an unknown number of primes (no measurements at this size)"
    if kind == "primes":
        return f"{fmt_int(primes)} primes (it stops when it has them)"
    if primes >= 100:
        return f"about {fmt_big(round(primes))} primes"
    if primes >= 1.5:
        return f"about {round(primes)} primes"
    if primes >= 0.05:
        return f"a {min(99, round(100 * (1 - math.exp(-primes))))}% chance of at least one prime"
    return "probably none (under a 5% chance)"


# ---------------------------------------------------------------- the primes file
FILE_TICK = 200 * 10 ** 6           # above this the page asks for a tick, as for long runs; refused only if the disk is too small


def free_ram():
    """Free memory of the computer (bytes), or None if it cannot be read."""
    try:
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong), ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return int(m.ullAvailPhys)
    except Exception:
        return None
FIND_ENGINES = ("factory", "deep", "proven_small")


def approx_pi(x):
    """Roughly how many primes there are up to x (exact at the known powers of ten)."""
    if x in PI:
        return PI[x]
    if x < 3:
        return 1 if x >= 2 else 0
    lx = math.log(x)
    return x / lx * (1 + 1 / lx + 2 / lx ** 2)


def check_bool(x, name):
    if isinstance(x, bool):
        return x, None
    return None, f"'{name}' must be true or false."


def output_plan(method, s, amount, body, free_bytes=None):
    """What the run keeps in results/panel/primes_<run id>.txt, and roughly how big that file gets.
    Returns (plan, None) or (None, polite error). Every value is checked here, never taken on trust."""
    eng = s["engine"]
    if eng in ("wheel", "wheel_cpu"):
        x = s["value"]
        keep = body.get("keep", "largest")
        if keep not in ("count", "largest", "range"):
            return None, "For the prime maker, keep must be 'count', 'largest' or 'range'."
        plan = {"keep": keep, "full": False, "n": None, "from": None}
        width = len(str(x)) + 1                                 # digits and the line end
        if keep == "count":
            plan.update(lines=0, bytes=0, text="Only the count is kept; no list of primes is written.")
        elif keep == "largest":
            n = body.get("keep_n", 1000)
            n, err = check_int(n, "number of primes to keep")
            if err:
                return None, err
            if n < 1:
                return None, "Keep at least 1 prime."
            ram = free_ram()
            if ram and 24 * min(n, approx_pi(x)) > 0.5 * ram:          # the list is held in memory until the count ends
                return None, (f"Keeping the largest {fmt_big(n)} primes needs about {fmt_bytes(24 * min(n, approx_pi(x)))} of the "
                              f"computer's memory until the count ends; it has {fmt_bytes(ram)} free. Keep fewer, or keep a range instead.")
            lines = min(n, approx_pi(x))
            plan.update(n=n, lines=lines, bytes=lines * width,
                        text=f"The largest {fmt_int(min(n, round(lines)))} primes up to {fmt_big(x)}, written when the count finishes.")
        else:
            frm = parse_up_to(body.get("keep_from"))
            if frm is None:
                return None, "Type the starting value as a whole number, for example 999000000 or 9.99e8."
            if not 2 <= frm <= x:
                return None, f"The starting value must be between 2 and the limit ({fmt_big(x)})."
            smooth = lambda v: v / math.log(v) * (1 + 1 / math.log(v) + 2 / math.log(v) ** 2) if v > 2 else 0.0
            lines = max(0.0, smooth(x) - smooth(frm - 1)) if frm > 2 else approx_pi(x)   # the same rule at both ends
            plan.update(**{"from": frm, "lines": lines, "bytes": lines * width,
                           "text": f"Every prime from {fmt_int(frm)} up to {fmt_int(x)}: about {fmt_big(round(lines))} primes, "
                                   "one per line, written as the run goes."})
    else:
        keep = body.get("keep", "asked")
        if keep not in ("asked", "all"):
            return None, "Keep must be 'asked' (the number of primes asked for) or 'all' (every prime the run finds)."
        if keep == "all" and eng not in FIND_ENGINES:
            keep = "asked"                                       # the batch methods keep every prime they find anyway
        full = body.get("full", s["digits"] <= 1000)
        full, err = check_bool(full, "write each number in full")
        if err:
            return None, err
        per = 60 + (s["digits"] + 1 if full else 0)
        if eng in FIND_ENGINES:
            lines = amount
            text = (f"The {fmt_int(amount)} primes asked for" if keep == "asked" else
                    f"Every prime the run finds: at least {fmt_int(amount)}, often far more (one step can add hundreds of thousands at the smallest sizes)")
        else:
            lines = None
            text = "Every prime the run finds"
        text += ", one per line: the formula with its numbers, the digits, probable or proven" + (", and the number written out in full." if full else ".")
        plan = {"keep": keep, "full": full, "n": None, "from": None, "lines": lines,
                "bytes": (lines or 0) * per, "per_line": per, "text": text}
        if full and s["digits"] > 1000:
            plan["warning"] = (f"Each number has about {fmt_int(s['digits'])} digits, so every prime adds about "
                               f"{fmt_bytes(s['digits'])} to the file.")
    b = plan["bytes"]
    if free_bytes is not None and b > free_bytes - 10 ** 9:
        return None, (f"That file would be about {fmt_bytes(b)}, but the disk has only {fmt_bytes(free_bytes)} free "
                      "(and 1 GB is left spare). Keep fewer primes or a shorter range.")
    plan["needs_tick"] = b > FILE_TICK
    if plan.get("lines"):
        plan["size_text"] = (f"about {fmt_big(round(plan['lines']))} lines, about {fmt_bytes(b)}"
                             + (f"; the disk has {fmt_bytes(free_bytes)} free" if free_bytes else ""))
    return plan, None


# ---------------------------------------------------------------- proofs of probable primes (PARI's primecert, as checks/ecpp_time.py)
def proof_fit():
    """time = c * digits^k fitted to the proofs measured in round 25 (results/ecpp_time.json), on one processor thread."""
    d = load("ecpp_time.json")
    rows = [r for r in (d or {}).get("rows", []) if r.get("seconds_proof")]
    if len(rows) < 2:
        return None
    xs = [math.log(r["digits"]) for r in rows]
    ys = [math.log(r["seconds_proof"] + r.get("seconds_check", 0)) for r in rows]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    k = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return k, math.exp(my - k * mx), rows


def days_text(sec):
    if sec < 86400 * 2:
        return hours_text(sec)
    d = sec / 86400
    if d < 400:
        return f"about {round(d)} days"
    return f"about {d / 365:.0f} years"


def proof_estimate(digits):
    """Seconds for a proof on this computer, and the verdict: 'button', 'tick' (over an hour) or 'impractical' (over a day)."""
    fit = proof_fit()
    if fit is None:
        return None
    k, c, rows = fit
    sec = 2.0 + c * digits ** k                                 # + starting PARI
    verdict = "button" if sec <= 3600 else ("tick" if sec <= 86400 else "impractical")
    biggest = max(rows, key=lambda r: r["digits"])
    return {"seconds": sec, "verdict": verdict, "time_text": days_text(sec), "exponent": k,
            "basis": (f"From the proofs timed in round 25 (results/ecpp_time.json): {len(rows)} roof primes from "
                      f"{fmt_int(min(r['digits'] for r in rows))} to {fmt_int(biggest['digits'])} digits, the largest taking "
                      f"{hours_text(biggest['seconds_proof'])}; the time grows like digits^{k:.1f}. It can be off by a factor of two or three.")}


# ---------------------------------------------------------------- the step-changing spiral (gpu/gpu_step.py, formulas/step_proof.py)
STEP_ROWS = 40                       # b = 1 .. 40
STEP_MIN_DIGITS = 300
STEP_CARD_FROM = 2000                # below this the processor (GMP, a pool) tests the candidates; the card is not worth starting
STEP_TESTED = {1500: {"tps": 7.05, "batch": 4096, "proof8": 111.0, "sieve": 95.0 * 1500 / 3300},
               3300: {"tps": 4096 / 3300.0, "batch": 4096, "proof8": None, "sieve": 95.0}}
STEP_RICH = 2.4                      # observed: 7 primes in 4,096 sieved candidates at 20,300 digits, 2.4 times the plain rule


def step_width(m):
    return min(400, m)


def step_digits(m, a0=0, b=1):
    """Digits of N(z, m) = |z (z+1) ... (z+m-1) - i|^2 for z = a0 + b i (from logarithms; the server has no big-number library to spare)."""
    if m > 100000:                                             # very large m: Stirling (lgamma) is exact enough and fast
        lo = max(a0, 1)
        return int(2 * (math.lgamma(lo + m) - math.lgamma(lo)) / math.log(10)) + 1
    return int(sum(math.log10((a0 + k) ** 2 + b * b) for k in range(m))) + 1


def step_m_for(d):
    """The fewest steps whose smallest candidate (first column, first row) has at least d digits."""
    lo, hi = 8, 16
    while step_digits(hi) < d:
        hi *= 2
    while lo < hi:
        mid = (lo + hi) // 2
        if step_digits(mid) >= d:
            hi = mid
        else:
            lo = mid + 1
    return lo


def step_limit(digits):
    return 10 ** 7 if digits < 5000 else 10 ** 8


def step_proof_seconds(digits, workers=8):
    """From the measured proofs (round 38: 3,000 digits 7 s and 8,400 digits 111 s on eight processes)."""
    k = math.log(111 / 7) / math.log(8400 / 3000)
    return 7.0 * (digits / 3000) ** k * (8 / max(1, min(8, workers))) ** 0.8


def step_chance(digits, limit):
    return min(1.0, STEP_RICH * chance(limit, digits / LOG10_2))


# ---------------------------------------------------------------- the step-changing spiral with faster arithmetic (gpu/gpu_step2.py)
STEP2_TESTED = {1500: {"tps": 10.58, "batch": 4096, "proof8": 111.0, "sieve": 95.0 * 1500 / 3300},   # results/gpu_step2.json, rate new_1500
                3300: {"tps": 1.94, "batch": 4096, "proof8": None, "sieve": 95.0}}                  # rate new_3300
_P = (1 << 64) - (1 << 32) + 1


def step2_n(bits):
    """formulas/mclaughlin.params: the transform length for numbers of `bits` bits, or None if beyond 2^26 (copied: no gmpy2 here)."""
    for lg in range(4, 27):
        n = 1 << lg
        w = -(-(int(bits) + 2) // n)
        if w <= 31 and 2 * n * ((1 << w) - 1) ** 2 < _P // 2:
            return n
    return None


# ---------------------------------------------------------------- spiral formula, any size (gpu/gpu_spiral_wide.py) and space spiral (gpu/gpu_space.py)
GRID_MIN_DIGITS = 300
GRID_LS = [1 << k for k in range(4, 21)]
GRID_COLS, GRID_ROWS = 400, 120          # the patch of the grid the programs' own hunt commands use
GRID_ROOM = {"wide": 59, "space": 58}    # norm up to 2^59 / L (Wide.nmax), 2^58 / L (Space.nmax)
GRID_SMALL_K = math.log(325.56 / (8192 / 9.365)) / math.log(256 / 8192)   # round 41: 256 candidates took 0.37 of the time of 8,192
GRID_CPU = {"wide": lambda d: interp([(24604, 1100.0), (35061, 1262.0 + 400.0), (46742, 2600.0)], d),   # proof (+ GMP, BPSW)
            "space": lambda d: 424.0 * (d / 35222) ** 2}                                                # GMP and BPSW (round 46)


def grid_nmax(method, L):
    return (1 << GRID_ROOM[method]) // L


def grid_L(method, digits):
    """The smallest power of two L for which grid points of norm 10^(digits / L) fit the program's arithmetic, with room
    (a quarter) for the patches further along the grid."""
    for L in GRID_LS:
        if digits / L <= math.log10(grid_nmax(method, L) / 1.25):
            return L
    return None


def grid_max_digits(method):
    L = GRID_LS[-1]
    return int(L * math.log10(grid_nmax(method, L) / 1.25))


def grid_limit(L):
    """Sieve depth: the programs' own (4 billion) from L = 256 up; 100 million below, where listing the sieve primes takes long."""
    return 4 * 10 ** 9 if L >= 256 else 10 ** 8


def grid_rows(method):
    """The measured speeds (results/gpu_spiral_wide.json, results/gpu_space.json, key "rate"), with any primes counted at that L."""
    d = load("gpu_spiral_wide.json" if method == "wide" else "gpu_space.json") or {}
    hunt = d.get("53E" if method == "wide" else "56G") or {}
    rows = []
    for k, x in sorted((d.get("rate") or {}).items()):
        if k.startswith("tuned") or not all(f in x for f in ("L", "digits", "tests_per_second")):
            continue
        row = {"L": x["L"], "digits": x["digits"], "tps": x["tests_per_second"], "batch": x.get("batch", 8192)}
        if hunt.get("L") == x["L"] and hunt.get("tested"):
            found = hunt.get("proven") if method == "wide" else hunt.get("confirmed")
            if found:
                row["hit"] = found / hunt["tested"]
                row["hit_text"] = (f"the {found} prime{'s' if found != 1 else ''} found among {fmt_int(hunt['tested'])} candidates "
                                   f"in round {'43' if method == 'wide' else '46'}")
        rows.append(row)
    return rows


def grid_tested(method, L, digits):
    """A measured row at the same L within 1% of the digits, else None (an untested size)."""
    for row in grid_rows(method):
        if row["L"] == L and abs(row["digits"] - digits) <= 0.01 * row["digits"]:
            return row
    return None


def new_gpu_bytes(eng, v):
    """Card memory for the three newer methods: the fixed part and the part per candidate."""
    if eng == "step2":
        bits = step_digits(v, step_width(v) - 1, STEP_ROWS) / LOG10_2
        n = step2_n(bits)
        if n is None:
            return 0.4e9, None
        return 0.4e9, float(4 * n * 8 + 4 * n * 4 + bits / 8 + 64)     # 4 strings of 64-bit words, 4 of 32-bit digits, the exponent
    L = grid_L(eng, v)
    if L is None:
        return 0.4e9, None
    return 0.4e9, float(24 * L + v / LOG10_2 / 8 + 64)                 # two digit strings (32-bit), two transforms (64-bit), the exponent


# ---------------------------------------------------------------- proven shape, squared like a spiral (gpu/gpu_roof_slot.py, round 51)
ROOF_SLOT_LS = (1024, 1280, 2048, 2560, 4096, 5120, 8192, 10240, 16384, 20480, 32768)    # 2^a and 5 x 2^a (TESTS.md, 61L and 62E)
ROOF_SLOT_MIN_DIGITS = 6000
ROOF_SLOT_ROOM = 400                     # exponents kept free above the start for the windows a run moves through
ROOF_SLOT_KMAX = 509                     # gpu_roof_slot.KMAX
_KCOUNT = []


DEPTH_SECONDS = {10 ** 10: 3, 10 ** 11: 31, 10 ** 12: 302}       # making the primes from a billion to this depth (any window width)
DEPTH_WORDS = {10 ** 9: "a billion", 10 ** 10: "10 billion", 10 ** 11: "100 billion", 10 ** 12: "a trillion"}


def roof_slot_depth(digits):
    """How deep each batch's window is sieved: worth +19% primes an hour at 26,500 digits (to 10^11), +31% at 101,000 (to 10^12)."""
    return 10 ** 10 if digits < 15000 else 10 ** 11 if digits < 60000 else 10 ** 12


def both_note(s, amount, batch, card_seconds, copies=None):
    """'Both at once': what the processor adds while the card runs (PRST on standard numbers of the same digits)."""
    copies = copies or max(1, CPU_THREADS - 1)
    n = standard_n(s["digits"])
    text = (f"Both at once: while the card works, PRST tests standard numbers k·2^{n} + 1 ({fmt_int(standard_digits(n))} digits) on "
            f"{copies} processor threads (the last thread feeds the card). Measured at 101,108 digits: the two together give 1.91 times "
            "the better one alone, and neither slows the other. PRST stops when the card's batches end; its finished tests are kept.")
    got = prst_rate(standard_digits(n), copies)
    if got and card_seconds:
        rate, basis = got
        extra = card_seconds * rate * chance(CPU_SIEVE, standard_digits(n) / LOG10_2)
        text += f" In that time PRST should find about {extra:.1f} proven primes ({basis})."
    else:
        text += " No measured PRST speed at this size, so no number for the processor's share."
    return text


def roof_slot_mmax(L):
    """RoofSlot.mmax: the largest exponent the length L carries exactly (copied here: the server has no CuPy)."""
    return max(w for w in range(4, 31) if (L * (ROOF_SLOT_KMAX + 2) << (2 * w - 1)) < _P // 2) * L


def roof_slot_L(m):
    """The smallest of the program's lengths that carries exponent m (with room above it); None beyond the largest."""
    for L in ROOF_SLOT_LS:
        if 4 * L < m and m + ROOF_SLOT_ROOM <= roof_slot_mmax(L):
            return L
    return None


def roof_slot_m(digits):
    """The smallest exponent m whose numbers 2^(2m) - k*2^m + 1 have at least `digits` digits."""
    return max(1, math.ceil((digits - 1) / (2 * LOG10_2)))


def roof_slot_kcount():
    """How many multipliers k the program uses (gpu_roof_slot.usable)."""
    if not _KCOUNT:
        _KCOUNT.append(sum(1 for k in range(-ROOF_SLOT_KMAX, ROOF_SLOT_KMAX + 1)
                           if k % 3 == 0 and abs(k) > 2 and pow(k * k - 4, (_P - 1) // 2, _P) == _P - 1))
    return _KCOUNT[0]


def roof_slot_tested(L, digits):
    """A measured speed (results/gpu_roof_slot.json, key "rate", 8,192 at once) at the same L within 1% of the digits, else None."""
    d = load("gpu_roof_slot.json") or {}
    best = None
    for k, x in (d.get("rate") or {}).items():                 # the panel runs the seven-pass build on batches sorted by multiplier (62D')
        if not (k.startswith("seven_") and k.endswith("_sorted")) or x.get("batch") != 8192 or x.get("L") != L:
            continue
        if abs(x["digits"] - digits) <= 0.01 * x["digits"] and (best is None or x["tests_per_second"] > best["tps"]):
            best = {"L": L, "digits": x["digits"], "m": x["m"], "tps": x["tests_per_second"], "batch": 8192}
    return best


# ---------------------------------------------------------------- standard numbers k*2^n + 1 with PRST (checks/bench_established.py)
PRST_EXE = os.path.join(ROOT, "downloads", "prst", "PRST.exe")
STANDARD_K0 = 9001                       # the first multiplier, as checks/bench_established.proth
STANDARD_MIN_DIGITS = 100
STANDARD_MISSING = "PRST is not on this computer (downloads/prst/PRST.exe is missing); it is not part of the public release."


def prst_ok():
    return os.path.isfile(PRST_EXE)


def standard_digits(n):
    return int(math.log10(STANDARD_K0) + n * LOG10_2) + 1


def standard_n(d):
    """The smallest n for which k*2^n + 1 with k = STANDARD_K0 has at least d digits."""
    n = max(1, math.ceil((d - 1 - math.log10(STANDARD_K0)) / LOG10_2) - 1)
    while standard_digits(n) < d:
        n += 1
    return n


def prst_table():
    """PRST's measured speeds on ordinary Proth numbers on this computer, {digits: {copies: tests a second}}, one thread each:
    round 50 (results/bench_established.json: 'whole' and 'single') and round 51 (results/gpu_roof_slot.json, 'prst_same_day',
    the best of 6 and 12 copies, taken as 12)."""
    t = {}
    d = load("bench_established.json") or {}
    for r in (d.get("whole") or {}).get("rows", []):
        if r.get("program") == "prst" and r.get("threads_each") == 1:
            t.setdefault(r["digits"], {})[r["copies"]] = r["tests_per_second"]
    for r in (d.get("single") or {}).get("rows", []):
        if r.get("program") == "prst" and str(r.get("shape", "")).startswith("ordinary"):
            t.setdefault(r["digits"], {}).setdefault(1, r["tests_per_second_one_thread"])
    for x in ((load("gpu_roof_slot.json") or {}).get("prst_same_day") or {}).values():
        t.setdefault(x["digits"], {}).setdefault(12, x["best_tests_per_second"])
    return t


def _copies_rate(row, copies):
    """Tests a second with this many copies: measured, or on the straight line between two measured arrangements; else None."""
    if copies in row:
        return row[copies]
    pts = sorted(row.items())
    for (c0, r0), (c1, r1) in zip(pts, pts[1:]):
        if c0 < copies < c1:
            return r0 + (r1 - r0) * (copies - c0) / (c1 - c0)
    return None


def prst_rate(digits, threads):
    """(tests a second, where it comes from) for ordinary Proth numbers, or None outside the measured sizes and arrangements."""
    t = prst_table()
    pts = sorted((d, _copies_rate(row, threads)) for d, row in t.items())
    pts = [(d, r) for d, r in pts if r]
    if not pts or not pts[0][0] <= digits <= pts[-1][0]:
        return None
    if any(d == digits for d, _ in pts):
        return dict(pts)[digits], "measured at this size"
    lo = max(d for d, _ in pts if d < digits)
    hi = min(d for d, _ in pts if d > digits)
    return interp(pts, digits), f"read between the sizes measured ({fmt_int(lo)} and {fmt_int(hi)} digits)"


def prst_ours_rate(digits, threads):
    """PRST on our proven shape: its one-thread speed measured at this size (round 50, 'single'), times the gain the ordinary
    numbers of the same size showed from one copy to `threads` copies. Only at the measured sizes; else None."""
    d = load("bench_established.json") or {}
    one = {r["digits"]: r["tests_per_second_one_thread"] for r in (d.get("single") or {}).get("rows", [])
           if r.get("program") == "prst" and str(r.get("shape", "")).startswith("our shape")}
    row = prst_table().get(digits, {})
    if digits not in one or 1 not in row or _copies_rate(row, threads) is None:
        return None
    return one[digits] * _copies_rate(row, threads) / row[1], "measured on this shape with one thread, scaled by the gain measured for ordinary numbers"


# ---------------------------------------------------------------- the processor ("Run on: processor")
CPU_THREADS = os.cpu_count() or 1
CPU_SIEVE = 10 ** 6                      # the processor routes sieve (or trial-divide) with the primes up to this
GRID_CPU_TRIAL = 10 ** 5                 # wide and space spirals on the processor: trial division by the primes below this
CPU_ENGINE = {"two_d": "factory_cpu", "roof": "roof_cpu", "proven": "proven_cpu", "spiral": "spiral_cpu", "step": "step_cpu",
              "step2": "step_cpu", "wheel": "wheel_cpu", "wide": "wide_cpu", "space": "space_cpu", "standard": "standard"}
CPU_ENGINES = set(CPU_ENGINE.values())
GPU_ONLY = {"roof_slot": ("This method runs on the graphics card only: its whole point is the card's way of squaring. On the processor, "
                          "use the proven shape, which proves numbers of the same kind (with PRST where it is installed).")}


BOTH_METHODS = ("roof_slot",)
BOTH_ONLY = "Both at once is offered only for the proven shape, squared like a spiral."


def devices(method, gpu_found):
    """Where a method can run here: {"gpu", "cpu", "both": {"ok", "why"}} for the page's 'Run on' choice."""
    gpu = {"ok": bool(gpu_found), "why": "" if gpu_found else "No NVIDIA graphics card"}
    if method in BOTH_METHODS:
        both = ({"ok": False, "why": "No NVIDIA graphics card"} if not gpu_found else
                {"ok": False, "why": "PRST is not installed (downloads/prst/PRST.exe), so the processor has nothing to run"} if not prst_ok() else
                {"ok": True, "why": ""})
    else:
        both = {"ok": False, "why": BOTH_ONLY}
    if method == "standard":                                   # PRST on the processor, whichever is chosen
        ok = prst_ok()
        same = {"ok": ok, "why": "" if ok else STANDARD_MISSING, "always_cpu": True}
        return {"gpu": dict(same), "cpu": dict(same), "both": both}
    if method not in CPU_ENGINE:
        return {"gpu": gpu, "cpu": {"ok": False, "why": GPU_ONLY.get(method, "Graphics card only")}, "both": both}
    return {"gpu": gpu, "cpu": {"ok": True, "why": ""}, "both": both}


def cpu_depth(s):
    eng = s["engine"]
    if eng == "proven_cpu" and s.get("cpu_list"):
        return 10 ** 13
    if eng == "step_cpu":
        return 20000                                           # step_proof.SMALL_PRIMES
    if eng in ("wide_cpu", "space_cpu"):
        return GRID_CPU_TRIAL
    return CPU_SIEVE


def cpu_size(method, s):
    """The same size, run on the processor: its engine, amount and plain notes. None if there is no processor route."""
    if s is None or method not in CPU_ENGINE:
        return None
    if method == "standard":
        return s
    eng = CPU_ENGINE[method]
    v = s["value"]
    c = {k: x for k, x in s.items() if k not in ("rate_row", "hit", "sieved_list", "tested")}
    c.update(engine=eng, device="cpu", available=True, why_not="", tested=False, notes=[])
    primes = lambda d, text="How many primes to find": {"kind": "primes", "min": 1, "max": 10 ** 6, "default": d, "text": text}
    notes = c["notes"]
    if method == "two_d":
        c["amount"] = primes(10)
        notes.append("The same numbers n² + n + A as on the card (the same A). Sieved on the processor with the primes up to a million, "
                     "tested with GMP (Fermat test to base 2); each listed prime is checked again with PARI's BPSW.")
    elif method == "roof":
        c["amount"] = primes(3)
        notes.append(f"Numbers 2^{32 * v} − (n² + n + A). On the processor the constant A is picked by the processor route itself (the card's "
                     "programs pick their own), so the numbers differ from a card run of the same size, but not their size. Sieved with the "
                     "primes up to a million, tested with GMP (Fermat test to base 3); each find is checked with PARI's BPSW.")
    elif method == "proven":
        c["amount"] = primes(1, "How many proven primes to find")
        spec = PROVEN_BIG.get(v)
        has_list = bool(spec) and os.path.exists(os.path.join(RESULTS, spec["list"]))
        c["cpu_list"] = has_list
        notes.append(("Candidates from the list sieved to 10 trillion (results/" + spec["list"] + ")") if has_list else
                     "Candidates sieved on the processor with the primes up to a million")
        notes[-1] += ("; each is tested by PRST (Proth's theorem, one copy per processor thread), and each prime it finds is checked "
                      "again with GMP. Every prime is proven." if prst_ok() else
                      "; PRST is not installed, so GMP does Proth's test with base 3, which is itself a proof for this shape.")
    elif method == "spiral":
        path = spiral_list(v)
        if not os.path.exists(path):
            c.update(available=False, why_not=(f"On the processor the spiral formula needs a prepared candidate list, and none exists for "
                                               f"L = {fmt_int(v)}; building one needs the graphics card. Lists exist for L = 4,096 and 8,192."))
        c["amount"] = dict(s["amount"])
        notes.append("Candidates from the prepared list, tested with GMP on the processor (Fermat test to base 3); then each find is "
                     "checked with PARI's BPSW and proven by the curve proof, as after a card run.")
    elif method in ("step", "step2"):
        c["amount"] = dict(s["amount"])
        notes.append("No sieve on the card: every candidate of the block of columns is trial-divided by the primes below 20,000 and tested "
                     "with GMP on the processor; then each find is confirmed (GMP, PARI BPSW) and proven, as on the card."
                     + (" The faster card arithmetic does not apply on the processor, so this is the same as the step-changing spiral."
                        if method == "step2" else ""))
    elif method in ("wide", "space"):
        c["amount"] = dict(s["amount"], default=256)
        notes.append(f"The same patches of the grid as on the card (L = {fmt_int(s['L'])}), but no card sieve: each point is trial-divided by "
                     f"the primes below {fmt_big(GRID_CPU_TRIAL)} and tested with GMP (Fermat test to base 3)"
                     + ("; each find is then checked with PARI's BPSW and proven by the curve proof." if method == "wide" else
                        "; each find is checked with PARI's BPSW. Probable primes; no proof is known for this shape."))
    elif method == "wheel":
        notes.append("Counted with a sieve on the processor (numpy), in slices of 100 million, on one thread (the thread choice does not "
                     "change it); the primes are kept as asked.")
    return c


def cpu_expected_primes(s, amount):
    eng, v, kind = s["engine"], s["value"], s["amount"]["kind"]
    if kind == "primes":
        return amount
    if eng == "spiral_cpu":
        return amount * SPIRAL_HIT[v] if v in SPIRAL_HIT else None
    if eng == "wheel_cpu":
        return PI.get(v) or v / (math.log(v) - 1.08)
    return None


def cpu_estimate(s, amount, threads, measured):
    """Time on the processor. Only from speeds measured on this computer: PRST's (rounds 50 and 51) for the standard numbers and
    the proven shape at the measured sizes, else a speed the panel measured in an earlier processor run; otherwise no estimate."""
    eng, v, digits, kind = s["engine"], s["value"], s["digits"], s["amount"]["kind"]
    primes = cpu_expected_primes(s, amount)
    first = (f"Runs on the processor: {threads} cop{'ies' if threads != 1 else 'y'} of PRST, one thread each." if eng == "standard" else
             f"Runs on the processor with {threads} thread{'s' if threads != 1 else ''}. Expect it to be much slower than the graphics card; "
             "it is there for computers without an NVIDIA card.")
    notes = [first] + list(s.get("notes", []))
    res = lambda sec, untested, **kw: dict({"seconds": sec, "primes": primes, "notes": notes, "batch": None, "long": bool(sec and sec > 3600),
                                            "time_text": hours_text(sec) if sec is not None else "No time estimate (untested on the processor)",
                                            "untested": untested, "device": "cpu", "threads": threads}, **kw)
    if eng in ("standard", "proven_cpu") and prst_ok():
        got = prst_rate(digits, threads) if eng == "standard" else prst_ours_rate(digits, threads)
        if got:
            rate, basis = got
            p = chance(cpu_depth(s), digits / LOG10_2)
            sec = STARTUP[eng] + amount / p / rate
            notes.append(f"PRST's speed, {basis}, on this computer: about {fmt_big(rate) if rate >= 10 else f'{rate:.2g}'} tests a second "
                         f"with {threads} copies. About one candidate in {round(1 / p):,} is prime, so the time is partly luck: "
                         "it can be half or twice this.")
            return res(sec, False)
    if measured:
        spt = measured["sec_per_test"] * (digits / measured["digits"]) ** 2.5
        if kind == "none":
            tests = v
        elif kind == "candidates":
            tests = amount
        else:
            tests = amount / (measured.get("primes_per_test") or chance(cpu_depth(s), digits / LOG10_2))
        sec = STARTUP.get(eng, 2) + tests * spt
        mt = measured.get("threads")
        notes.insert(0, f"Untested size. Speed measured on the processor of this computer on {measured['date']}"
                        + ("" if measured["digits"] == digits else f" at {fmt_int(measured['digits'])} digits")
                        + (f", with {mt} threads; you chose {threads}, so the time will differ" if mt and mt != threads else "") + ".")
        return res(sec, True, measured=measured)
    notes.insert(0, "Untested on the processor: no time estimate. The panel measures the speed as it runs and shows the time left; "
                    "the next estimate at this size uses that speed.")
    return res(None, True)
