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


def plan(D):
    """The chosen arithmetic, length and size of z for D digits."""
    good = [r for r in options(D) if r["feasible"]]
    if not good:
        raise ValueError(f"no arithmetic and length found for {D:,} digits")
    best = min(good, key=lambda r: (r["cost"], r["L"]))
    best = dict(best, digits=D, nmax=nmax_of(best["kind"], best["L"]), z_size=math.sqrt(best["nlo"]))
    return best


def sample_z(p):
    """The first admissible z = a + bi with b = 1 and a^2 + b^2 >= nlo (a odd)."""
    a = math.isqrt(max(0, p["nlo"] - 2)) + 1
    while a * a + 1 < p["nlo"] or a % 2 == 0:
        a += 1
    return a, 1
