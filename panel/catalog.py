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
           "spiral": 10, "wheel": 1}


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


def wheel_label(x):
    e = len(str(x)) - 1
    m = x // 10 ** e
    return ("10" if m == 1 else f"{m} × 10") + "".join("⁰¹²³⁴⁵⁶⁷⁸⁹"[int(c)] for c in str(e))


# ---------------------------------------------------------------- the catalogue
METHOD_TEXT = {
    "two_d": ("2D formula", "probable",
              "Tries the numbers n² + n + A for n = 1, 2, 3 and so on. A is a fixed number, picked so that no small prime "
              "divides any of them. You get primes of exactly the size you ask for."),
    "roof": ("Roof formula", "probable",
             "Numbers just below a power of two: 2^b minus a small amount. The fastest method here, and the one that "
             "reaches the biggest sizes."),
    "proven": ("Proven shape", "proven",
               "Numbers of the shape 2^b − n·2^a + 1. Their shape lets the test itself be a proof, so every prime it finds "
               "is certainly prime."),
    "spiral": ("Spiral formula", "proven",
               "A newer formula, |z^L − i|², where z = a + bi is a point on a square grid. The graphics card tests a list of "
               "prepared candidates; the processor then proves each prime it finds."),
    "wheel": ("Prime maker", "proven",
              "Counts every prime up to the number you choose and shows the largest ones. The count is compared with the "
              "known count where one is known."),
}


def method_sizes(method, gpu_ok=True, info=None):
    """The sizes on offer: list of dicts with value, label, digits, engine, amount spec, available, why_not."""
    info = info or {}
    r = rates()
    out = []

    def add(value, label, digits, engine, amount, available=True, why=""):
        out.append({"value": value, "label": label, "digits": digits, "engine": engine, "amount": amount,
                    "available": bool(available and gpu_ok), "why_not": why if available else why})

    primes_amount = {"kind": "primes", "min": 1, "max": 5000, "default": 10,
                     "text": "How many primes to find"}
    if method == "two_d":
        ok = "factory" in r
        for d in range(20, 301):
            add(d, f"{d} digits", d, "factory", primes_amount, ok, "" if ok else "No measured speed in results/gpu_factory.json")
    elif method == "roof":
        ok = "deep" in r
        for nl in range(8, 105):
            dg = digits_pow2(32 * nl)
            add(nl, f"{fmt_int(dg)} digits", dg, "deep", primes_amount, ok, "" if ok else "No measured speed in results/gpu_deep.json")
        for nl in KARA:
            dg = digits_pow2(32 * nl)
            ok = nl in r.get("kara", {})
            add(nl, f"{fmt_int(dg)} digits", dg, "kara",
                {"kind": "primes", "min": 1, "max": 100, "default": 3, "text": "How many primes to find"},
                ok, "" if ok else "No measured speed in results/gpu_kara.json")
        for nl in ROOF_NTT:
            dg = digits_pow2(32 * nl)
            ok = nl in r.get("roof_ntt", {})
            add(nl, f"{fmt_int(dg)} digits", dg, "roof_ntt",
                {"kind": "batches", "min": 1, "max": 10, "default": 1, "batch": 8192,
                 "text": "How many batches (each batch tests 8,192 candidates)"},
                ok, "" if ok else "No measured speed in results/gpu_roof_ntt.json")
    elif method == "proven":
        ok = "proven_small" in r
        for nl in range(8, 33):
            dg = digits_pow2(32 * nl)
            add(nl, f"{fmt_int(dg)} digits", dg, "proven_small", primes_amount, ok, "" if ok else "No measured speed in results/gpu_proven.json")
        for nl, spec in PROVEN_BIG.items():
            dg = digits_pow2(32 * nl)
            have_rate = nl in r.get("proven_big", {})
            have_list = os.path.exists(os.path.join(RESULTS, spec["list"]))
            why = "" if have_rate and have_list else (
                f"The prepared list results/{spec['list']} is missing (make it with gpu/gpu_trillion.py run)" if not have_list
                else "No measured speed for this size")
            maxb = {1040: 10, 3136: 5, 10496: 2}[nl]
            add(nl, f"{fmt_int(dg)} digits", dg, "proven_big",
                {"kind": "batches", "min": 1, "max": maxb, "default": 1, "batch": spec["batch"],
                 "text": f"How many batches (each batch tests {fmt_int(spec['batch'])} candidates)"},
                have_rate and have_list, why)
    elif method == "spiral":
        for L in (4096, 8192):
            lo, hi = SPIRAL_DIGITS[L]
            have_list = os.path.exists(os.path.join(RESULTS, f"spiral_sieved_{L}.npz"))
            ok = have_list and L in r.get("spiral", {})
            add(L, f"L = {fmt_int(L)}: about {fmt_int(round((lo + hi) / 2, -3))} digits ({fmt_int(lo)} to {fmt_int(hi)})",
                (lo + hi) // 2, "spiral",
                {"kind": "candidates", "choices": [64, 128, 256, 512, 1024, 2048, 4096, 8192], "default": 64,
                 "text": "How many candidates to test (one batch)"},
                ok, "" if ok else f"The prepared list results/spiral_sieved_{L}.npz or its measured speed is missing")
    elif method == "wheel":
        for x in WHEEL_SIZES:
            out.append(wheel_size(x, gpu_ok, r))
    return out


WHEEL_MIN, WHEEL_MAX = 1000, 10 ** 13


def wheel_size(x, gpu_ok=True, r=None):
    """The prime maker takes any whole number from 1,000 to 10^13 as its 'up to'."""
    ok = "wheel" in (r if r is not None else rates())
    lab = wheel_label(x) if x in WHEEL_SIZES else fmt_int(x)
    return {"value": x, "label": f"every prime up to {lab}" + ("" if lab == fmt_int(x) else f" ({fmt_int(x)})"),
            "digits": len(str(x)), "engine": "wheel", "amount": {"kind": "none"}, "available": bool(ok and gpu_ok),
            "why_not": "" if ok else "No measured speed in results/gpu_wheel.json"}


def find_size(method, value):
    if method == "wheel":
        return wheel_size(value) if isinstance(value, int) and WHEEL_MIN <= value <= WHEEL_MAX else None
    for s in method_sizes(method):
        if s["value"] == value:
            return s
    return None


# What the page shows beside the typed size: the range, and the few fixed sizes as clickable hints.
SIZE_INPUT = {
    "two_d": {"kind": "digits", "text": "Any whole number of digits from 20 to 300; it is used exactly as typed.", "hints": [20, 100, 300]},
    "roof": {"kind": "digits", "text": "From 78 to 1,002 digits in steps of about 9.6 digits; above that only these sizes:",
             "hints": [2004, 5010, 10019, 24044, 30209]},
    "proven": {"kind": "digits", "text": "From 78 to 309 digits in steps of about 9.6 digits; above that only these sizes:",
               "hints": [10019, 30209, 101108]},
    "spiral": {"kind": "digits", "text": "Two sizes only (L = 4,096 and L = 8,192); the digits vary a little from prime to prime:",
               "hints": [24075, 45475]},
    "wheel": {"kind": "up_to", "text": "Any whole number from 1,000 to 10¹³. You can type it in full (1000000000) or as 1e9.",
              "hints": [10 ** 9, 10 ** 10, 10 ** 11, 10 ** 12, 10 ** 13]},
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


def resolve(method, body):
    """From what the page sends to one supported size. Returns (size dict, note, None) or (None, None, error).
    The typed number is never trusted: it is checked here and moved to the nearest size the method can really do."""
    if not isinstance(method, str) or method not in METHOD_TEXT:
        return None, None, "There is no method of that name. Choose one of: " + ", ".join(v[0] for v in METHOD_TEXT.values()) + "."
    name = METHOD_TEXT[method][0]
    if method == "wheel":
        raw = body.get("up_to", body.get("size"))
        x = parse_up_to(raw)
        if x is None:
            return None, None, "Type the 'up to' number as a whole number, for example 1000000000 or 1e9."
        if not WHEEL_MIN <= x <= WHEEL_MAX:
            return None, None, f"The prime maker works from {fmt_int(WHEEL_MIN)} up to 10¹³ ({fmt_int(WHEEL_MAX)}). {fmt_int(x)} is outside that."
        return wheel_size(x), f"Counts every prime up to {fmt_int(x)}.", None
    if "digits" in body:
        d, err = check_int(body.get("digits"), "number of digits")
        if err:
            return None, None, err
        sizes = method_sizes(method)
        lo, hi = min(s["digits"] for s in sizes), max(s["digits"] for s in sizes)
        if method == "spiral":
            lo, hi = SPIRAL_DIGITS[4096][0], SPIRAL_DIGITS[8192][1]
        if not lo <= d <= hi:
            return None, None, f"{name} works from {fmt_int(lo)} to {fmt_int(hi)} digits. {fmt_int(d)} is outside that."
        s = min(sizes, key=lambda s: (abs(s["digits"] - d), s["digits"]))
        if method == "spiral":
            note = f"Only two sizes: the nearest is {s['label']}."
        elif s["digits"] == d:
            note = f"Uses exactly {fmt_int(d)} digits."
        else:
            note = f"This method works in steps: the nearest size it can do is {fmt_int(s['digits'])} digits."
        return s, note, None
    size, err = check_int(body.get("size"), "size")
    if err:
        return None, None, err
    s = find_size(method, size)
    if s is None:
        return None, None, f"{name} does not offer that size."
    return s, "", None


def check_int(x, name):
    if isinstance(x, bool) or not isinstance(x, int):
        if isinstance(x, float) and x.is_integer() and abs(x) < 2 ** 53:
            return int(x), None
        return None, f"The {name} must be a whole number."
    return x, None


def validate(method, size, amount):
    """Returns (size dict, amount, None) or (None, None, polite error text). `size` is an exact supported size."""
    s, _, err = resolve(method, {"size": size})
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
    if "choices" in spec:
        if amount not in spec["choices"]:
            return None, None, "Choose one of these amounts: " + ", ".join(fmt_int(c) for c in spec["choices"]) + "."
    elif not spec["min"] <= amount <= spec["max"]:
        return None, None, f"The amount must be between {fmt_int(spec['min'])} and {fmt_int(spec['max'])} for this size."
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


def estimate(method, s, amount, start=None, left=None, scale=1.0):
    """Time and expected primes for a run, from the measured speeds. All values are estimates."""
    r = rates()
    eng, v = s["engine"], s["value"]
    sec, primes, notes, batch = STARTUP[eng], 0.0, [], None
    digits = s["digits"]
    if eng in ("factory", "deep", "proven_small"):
        pps = interp(r[eng]["pps"], digits)
        tps = interp(r[eng]["tps"], digits)
        if eng == "deep":
            pps *= 0.9                                    # the find loop paces itself to about one second a step
        sec += max(1.0, amount / pps)
        primes = amount
        notes.append(f"Measured speed near this size: about {fmt_int(pps)} primes a second ({fmt_int(tps)} numbers tested a second).")
        if eng == "deep":
            notes.append("The first run on a computer builds a list of the primes up to a billion (about a minute, 200 MB).")
    elif eng == "kara":
        tps = r["kara"][v]
        p = chance(10 ** 9, 32 * v)
        nb = math.ceil(amount / (2048 * p))                   # the find loop tests 2,048 candidates at a time
        sec += nb * 2048 / tps + math.ceil(amount / 10) * {208: 0.5, 520: 1.5, 1040: 6.0}.get(v, 5.0)   # + PARI's checks
        primes = amount
        notes.append(f"Tests about {tps:,.1f} candidates a second; about one in {round(1 / p):,} is prime, so one prime every "
                     f"{hours_text(1 / (tps * p))[6:]}. The time is random: it can be half or twice this.")
    elif eng in ("roof_ntt", "proven_big"):
        batch = scaled_batch(s["amount"]["batch"], scale)
        tps = r[eng][v] * batch / s["amount"]["batch"]
        depth = 10 ** 9 if eng == "roof_ntt" else 10 ** 13
        p = chance(depth, 32 * v)
        per_batch = batch / tps
        sec += amount * per_batch
        primes = amount * batch * p
        cpu = {2496: 120, 3136: 180, 1040: 5, 10496: 600}.get(v, 60)   # the checks on the processor, per prime
        sec += primes * cpu
        notes.append(f"One batch of {fmt_int(batch)} candidates takes {hours_text(per_batch)}; about one candidate in "
                     f"{round(1 / p):,} is prime.")
        if batch != s["amount"]["batch"]:
            notes.append(f"Batch made smaller for your card's memory ({fmt_int(s['amount']['batch'])} → {fmt_int(batch)}).")
        if eng == "proven_big" and left is not None and left < amount * batch:
            notes.append(f"Only {fmt_int(left)} prepared candidates are left at this size.")
    elif eng == "spiral":
        sp = r["spiral"][v]
        batch = amount
        (b0, t0), (b1, t1) = sp["steps"]
        step = t0 if batch <= b0 else t0 + (t1 - t0) * (batch - b0) / (b1 - b0)
        gpu = sp["bits"] * step
        primes = batch * SPIRAL_HIT[v]
        sec += gpu + SPIRAL_CPU[v] * (1 - math.exp(-primes))
        notes.append(f"Graphics card part: {hours_text(gpu)}. Each prime found then needs {hours_text(SPIRAL_CPU[v])} "
                     f"on the processor for its proof (several at once).")
        notes.append("Expected primes are based on the 7 found in the first two batches, so they are rough.")
    elif eng == "wheel":
        above = max(0, v - 10 ** 9)
        sec += above * r["wheel"] * (1 + 0.15 * max(0, math.log10(max(v, 1e11)) - 11))
        primes = PI.get(v) or v / (math.log(v) - 1.08)
        notes.append("Primes up to a billion come from the stored list; the graphics card makes the rest.")
        if v > 10 ** 11:
            notes.append("Measured up to 10¹¹; beyond that the time is extrapolated.")
    return {"seconds": sec, "primes": primes, "notes": notes, "batch": batch, "long": sec > 3600,
            "time_text": hours_text(sec)}


def primes_text(primes, kind):
    if kind == "primes":
        return f"{fmt_int(primes)} primes (it stops when it has them)"
    if primes >= 100:
        return f"about {fmt_int(round(primes))} primes"
    if primes >= 1.5:
        return f"about {round(primes)} primes"
    if primes >= 0.05:
        return f"a {min(99, round(100 * (1 - math.exp(-primes))))}% chance of at least one prime"
    return "probably none (under a 5% chance)"
