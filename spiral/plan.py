"""The planner: "this many digits" -> which arithmetic, which length L, and how large z should be.

N(z) has about L * log10(a^2 + b^2) digits, so for D digits a^2 + b^2 is near 10^(D/L). Among the (arithmetic, L) that
are feasible, the one with the least cost is chosen:
  cost  = L for one word a digit, 2.44 * L for two words a digit (measured: two words at L cost 1.22 times one word at 2L);
  feasible = a^2 + b^2 within that arithmetic's limit, and at least 20,000 admissible grid points (a = b mod 2, b > 0,
             a != b) whose numbers have D to 1.01 D digits.
"""
import math

from .arith import nmax_of

COST = {"one": 1.0, "two": 2.44}
NEED = 20000
LENGTHS = [1 << k for k in range(4, 27)]                       # 16 up to 2^26


def norm_range(D, L, kind):
    """(nlo, nhi): a^2 + b^2 from nlo to nhi gives numbers of D to 1.01 D digits, within the arithmetic's limit.
    None if impossible."""
    lo_exp, hi_exp = (D - 1) / L, 1.01 * D / L
    if lo_exp > 19:
        return None
    nlo = math.ceil(10 ** lo_exp)
    while L * math.log10(nlo) < D - 1:
        nlo += 1
    nhi = min(nmax_of(kind, L), int(10 ** min(hi_exp, 19)))
    while nhi > nlo and L * math.log10(nhi) >= 1.01 * D:
        nhi -= 1
    return (nlo, nhi) if nhi > nlo else None


def count_points(nlo, nhi, enough=NEED):
    """Admissible grid points (a >= 1, b >= 1, a = b mod 2, a != b) with nlo <= a^2 + b^2 <= nhi: exact when the
    answer is small, otherwise a quarter of the ring's area, halved for the parity (far above `enough`)."""
    approx = math.pi / 8 * (nhi - nlo)
    if approx > 50 * enough:
        return int(approx)
    count = 0
    for b in range(1, math.isqrt(nhi) + 1):
        top = math.isqrt(nhi - b * b)
        rest = nlo - b * b
        low = 1 if rest <= 1 else math.isqrt(rest - 1) + 1
        if top < low:
            continue
        first = low if (low - b) % 2 == 0 else low + 1             # a = b (mod 2)
        if first > top:
            continue
        k = (top - first) // 2 + 1
        if first <= b <= top and (b - first) % 2 == 0:
            k -= 1                                              # a = b: z^L is a whole number; left out
        count += k
    return count


def options(D):
    rows = []
    for kind in ("one", "two"):
        for L in LENGTHS:
            r = norm_range(D, L, kind)
            if r is None:
                continue
            pts = count_points(*r)
            rows.append({"kind": kind, "L": L, "nlo": r[0], "nhi": r[1], "points": pts, "feasible": pts >= NEED, "cost": COST[kind] * L})
    return rows


def plan(D, L=None):
    """The chosen arithmetic, length and size of z for D digits. With L given, that length is used (with the cheaper
    arithmetic that allows it) even if it leaves fewer than 20,000 points; the caller is told how many there are."""
    if L is not None:
        if L not in LENGTHS:
            raise ValueError(f"the length must be a power of two from {LENGTHS[0]} to {LENGTHS[-1]:,}; {L:,} is not")
        good = [r for r in options(D) if r["L"] == L and r["points"] > 0]
        if not good:
            raise ValueError(f"L = {L:,} cannot give {D:,} digits with this program: z would be too large or too small for its arithmetic")
    else:
        good = [r for r in options(D) if r["feasible"]]
    if not good:
        raise ValueError(f"no arithmetic and length found for {D:,} digits")
    best = min(good, key=lambda r: (r["cost"], r["L"]))
    best = dict(best, digits=D, nmax=nmax_of(best["kind"], best["L"]), z_size=math.sqrt(best["nlo"]))
    return best


def sample_z(p, start=1, mirror=False):
    """The first admissible z = a + bi on line `start` with a^2 + b^2 >= nlo: b = start for the standard target, and
    a = start for the mirror half (target -i). Off the diagonal. None if that line has no point of the right size."""
    s = int(start)
    t = math.isqrt(max(0, p["nlo"] - s * s - 1)) + 1
    while t * t + s * s < p["nlo"] or (t - s) % 2 or t == s:
        t += 1
    if t * t + s * s > p["nhi"]:
        return None                                            # no point of the right size on that line
    return (s, t) if mirror else (t, s)


def choices(length=None, target="i", start=1, default=False):
    """The user's choices, checked and put in one form: {"length": L or None, "target": "i" or "-i", "start": S}.
    With default=True whatever was given is ignored."""
    if default:
        return dict(DEFAULTS)
    target = {"i": "i", "+i": "i", "minus-i": "-i", "-i": "-i"}.get(str(target).strip().lower())
    if target is None:
        raise ValueError("the target is i or minus-i; no other number keeps both the proof and a chance of a prime")
    if int(start) < 1:
        raise ValueError("the starting line must be 1 or more")
    return {"length": None if length is None else int(length), "target": target, "start": int(start)}


DEFAULTS = {"length": None, "target": "i", "start": 1}


def describe(ch):
    """One line saying which choices are in force."""
    if ch == DEFAULTS:
        return "settings: default (target i, lines from 1, length chosen by the planner)"
    parts = []
    if ch["target"] == "-i":
        parts.append("target -i (the mirror half: columns a = start, start + 1, ... with b large)")
    if ch["start"] != 1:
        parts.append(f"lines from {ch['start']:,}")
    if ch["length"] is not None:
        parts.append(f"length L = {ch['length']:,} by choice")
    return "settings: changed: " + "; ".join(parts) + ". Leave these options out, or add --default, for the standard hunt"
