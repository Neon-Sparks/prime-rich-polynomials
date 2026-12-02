"""Confirm a woven formula's richness through class numbers (round 15, test 21).

The formula's root field K is the multiquadratic field Q(sqrt(D_1), ..., sqrt(D_k)), D_i = 1 - 4*A_i.
Its nontrivial characters are the quadratic characters chi_d, d = fundamental discriminant of the
product of the D_i over each non-empty subset. Then

    C(F) = prod_d 1/L(1, chi_d)  x  prod_p [ (1 - w(p)/p)/(1 - 1/p) ] / prod_d (1 - chi_d(p)/p)

where w(p) is the exact number of roots of F mod p. The second product converges like sum 1/p^2.
L(1, chi_d) = pi*h/sqrt|d| for d < 0 and 2*h*R/sqrt(d) for d > 0 (h class number, R regulator),
from PARI's quadclassunit, which assumes GRH.

  python checks/certify_woven.py            the four formulas of test 21
"""
import itertools
import json
import math
import os
import time

import _paths
import woven as w
import woven2 as w2

LIMIT = 10 ** 6
CASES = [
    ("two shapes, 14-18 digits", [247757, 9928954], [1, 1], 11.312),
    ("two shapes, 27 digits", [247757, 25753675366636], [1, 1], None),          # added after test 21
    ("three shapes, 57 digits", [247757, 9928954, 25953312847774], [1, 1, 2], 13.962),
    ("three shapes, 68 digits", [247757, 9928954, 20077299627544233], [1, 1, 2], None),
    ("four shapes, 111 digits", [247757, 9928954, 25953312847774, 10225837932040], [1, 1, 2, 2], None),
]


def certify(consts, mults, log=print):
    from cypari import pari
    poly = w2.build(consts, mults)
    px = "+".join(f"({c})*x^{len(poly) - 1 - i}" for i, c in enumerate(poly))
    ds, log_l, fields = [], 0.0, []
    for r in range(1, len(consts) + 1):
        for sub in itertools.combinations(consts, r):
            d = int(pari(f"quaddisc({math.prod(1 - 4 * a for a in sub)})"))
            t0 = time.perf_counter()
            cl = pari(f"quadclassunit({d})")
            h = int(cl[0])
            if d < 0:
                l1 = float(pari(f"Pi*{h}/sqrt({-d})"))
                reg = None
            else:
                reg = float(cl[3])
                l1 = float(pari(f"2*{h}*{cl[3]}/sqrt({d})"))
            ds.append(d)
            log_l += math.log(l1)
            fields.append({"d": d, "h": h, "regulator": reg, "L1": l1})
            log(f"    d = {d} ({len(str(abs(d)))} digits): h = {h}"
                + (f", R = {reg:.6f}" if reg else "") + f", L(1) = {l1:.8f}  ({time.perf_counter() - t0:.1f}s)")
    corr = float(pari(
        f"my(f={px}, ds={ds}, s=0.); forprime(p=2, {LIMIT}, my(k=#polrootsmod(f,p), t=log((1-k/p)/(1-1/p))); "
        f"for(i=1, #ds, t -= log(1 - kronecker(ds[i],p)/p)); s += t); s"))
    return math.exp(corr - log_l), math.exp(corr), fields, poly


def main():
    from cypari import pari
    pari.allocatemem(2 * 10 ** 9, silent=True)
    out = []
    for label, consts, mults, known in CASES:
        print(f"{label}: constants {consts}, multipliers {mults}", flush=True)
        t0 = time.perf_counter()
        c, corr, fields, poly = certify(consts, mults, lambda s: print(s, flush=True))
        product = w2.pari_score(poly)
        row = {"label": label, "constants": consts, "multipliers": mults, "C_class_number": c,
               "C_product_1e6": product, "correction": corr, "fields": fields, "known": known,
               "seconds": time.perf_counter() - t0}
        out.append(row)
        print(f"  richness from class numbers {c:.4f}; product to 1e6 {product:.4f}"
              + (f"; previously confirmed {known}" if known else "")
              + f"  ({row['seconds']:.0f}s)", flush=True)
        with open(os.path.join(w.OUT, "certify_woven.json"), "w") as f:
            json.dump({"rows": out}, f, indent=2)


if __name__ == "__main__":
    main()
