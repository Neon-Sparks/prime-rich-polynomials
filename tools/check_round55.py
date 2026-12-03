"""Round 55 (TESTS.md, 65C): the hunts run with the new choices, checked from their result files.

  python tools/check_round55.py smoke              a few seconds of the card: the mirror window against plain arithmetic
  python tools/check_round55.py hunts DIR          65C (i) to (v) from the result files in DIR (and spiral_out for 64D)
  python tools/check_round55.py old-candidates P   the candidates the package chose before round 55 (P = a copy of it)
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def smoke():
    from spiral import plan as planner
    from spiral.numbers import ap_primes, spiral
    from spiral.sieve import Sieves
    p = planner.plan(12000)
    L, nlo, nhi = p["L"], p["nlo"], p["nhi"]
    sv = Sieves(L)
    import math
    A0, W = 1, 40
    bmin = math.isqrt(nlo - (A0 + W - 1) ** 2)
    H = math.isqrt(nhi - A0 * A0) - bmin + 1
    a, b, fac, _, secs = sv.first(A0, W, bmin, H, nlo, nhi, 4 * 10 ** 9)
    n = a * a + b * b
    print(f"mirror window: columns {A0} to {A0 + W - 1}, rows {bmin} to {bmin + H - 1}: {len(a):,} points, {int((fac == 0).sum()):,} left, {secs:.1f}s")
    print("  all with a < b:", bool((a < b).all()), "| a = b mod 2:", bool(((a - b) % 2 == 0).all()), "| in the ring:", bool(((n >= nlo) & (n <= nhi)).all()))
    wrong = 0
    struck = np.nonzero(fac)[0][:300]
    for i in struck:
        if spiral(int(a[i]), int(b[i]), L) % int(fac[i]):
            wrong += 1
    print(f"  {len(struck)} strikes checked by whole-number arithmetic: {wrong} wrong")
    small = [int(q) for arr in ap_primes(4 * L, 0, 3 * 10 ** 7) for q in arr.tolist()]
    missed = 0
    left = np.nonzero(fac == 0)[0][:300]
    for i in left:
        N = spiral(int(a[i]), int(b[i]), L)
        if any(N % q == 0 for q in small):
            missed += 1
    print(f"  {len(left)} of those left, tried against the {len(small):,} primes p = 1 (mod {4 * L}) below 3 x 10^7: {missed} have such a factor")
    return wrong == 0 and missed == 0


def old_candidates(old_parent):
    """The 2,048 candidates the package of before round 55 chooses for `hunt --digits 12000 --batch 2048`."""
    sys.path.insert(0, old_parent)
    for k in [k for k in sys.modules if k == "spiral" or k.startswith("spiral.")]:
        del sys.modules[k]
    import spiral
    assert os.path.dirname(os.path.abspath(spiral.__file__)).startswith(os.path.abspath(old_parent)), spiral.__file__
    from spiral import plan as planner
    from spiral.arith import KINDS
    from spiral.sieve import Sieves, gather
    p = planner.plan(12000)
    f = KINDS[p["kind"]](p["L"])
    size = f.batch_size(int(p["L"] * np.log2(p["nhi"])) + 2, 2048)
    za, zb, info = gather(Sieves(p["L"]), p["nlo"], p["nhi"], size, 10 ** 12, log=lambda *_: None)
    out = os.path.join(HERE, "spiral_out", "round55", "old_candidates.json")
    json.dump({"a": [int(x) for x in za], "b": [int(x) for x in zb], "package": os.path.abspath(old_parent), "sieves": info}, open(out, "w"))
    print(f"{len(za):,} candidates from the package as it was before round 55 -> {out}")


def _fermat(args):
    import gmpy2
    from spiral.numbers import spiral
    a, b, L = args
    N = spiral(a, b, L)
    return bool(gmpy2.powmod(3, N - 1, N) == 1)


def load(d, name):
    return json.load(open(os.path.join(d, name)))


def all_good(r):
    return all(p["gmp_fermat_base_3"] and p["proof"] == "PROVEN" and p["checker"] == "ACCEPTED" for p in r["primes"]) and len(r["primes"]) == r["found_by_card"]


def hunts(d):
    from spiral.numbers import digits_of_norm
    res, ok = {}, True
    std = load(os.path.join(HERE, "spiral_out"), "hunt_12000digits_L2048_one.json")                 # 64D
    mir = load(os.path.join(d, "mirror"), "hunt_12000digits_L2048_one_minus_i.json")
    frm = load(os.path.join(d, "start301"), "hunt_12000digits_L2048_one_from301.json")
    lng = load(os.path.join(d, "length1024"), "hunt_12000digits_L1024_two.json")
    dfl = load(os.path.join(d, "default"), "hunt_12000digits_L2048_one.json")
    old = load(d, "old_candidates.json")

    # (i) every mirror verdict against GMP
    za, zb, L = mir["candidates_a"], mir["candidates_b"], mir["plan"]["L"]
    with Pool(6) as pool:
        gmp = pool.map(_fermat, [(a, b, L) for a, b in zip(za, zb)], chunksize=16)
    card = {tuple(z) for z in mir["found"]}
    differ = sum(1 for a, b, g in zip(za, zb, gmp) if g != ((a, b) in card))
    i_ok = differ == 0 and len(za) == mir["tested"] and mir["unsettled_carries"] == 0
    print(f"(i) mirror hunt: {len(za):,} candidates, GMP finds {sum(gmp)} probable primes, the card {len(card)}; verdicts that differ: {differ}: {'pass' if i_ok else 'FAIL'}")
    res["i"] = {"pass": i_ok, "candidates": len(za), "gmp_primes": sum(gmp), "card_primes": len(card), "differ": differ}

    # (ii) the mirror hunt end to end
    std_set = set(zip(dfl["candidates_a"], dfl["candidates_b"]))
    below = all(a < b for a, b in zip(za, zb))
    shared = len(std_set & set(zip(za, zb)))                # different z in the quarter plane give different numbers (65A (iii))
    ii_ok = (mir["plan"]["kind"], L) == ("one", 2048) and below and shared == 0 and mir["found_by_card"] >= 1 and all_good(mir)
    print(f"(ii) plan {mir['plan']['kind']} word, L = {L}; every candidate a < b: {below}; in common with the standard hunt: {shared}; "
          f"passed {mir['found_by_card']}, proven and accepted {mir['proven_and_checked']}: {mir['found']}: {'pass' if ii_ok else 'FAIL'}")
    res["ii"] = {"pass": ii_ok, "found": mir["found"], "proven_and_checked": mir["proven_and_checked"], "minutes": round(mir["total_seconds"] / 60, 1)}

    # (iii) --start 301
    rows = all(b >= 301 for b in frm["candidates_b"])
    iii_ok = rows and all_good(frm) and frm["tested"] == len(frm["candidates_a"])
    print(f"(iii) --start 301: {frm['tested']:,} candidates, rows b from {min(frm['candidates_b'])} to {max(frm['candidates_b'])}; passed {frm['found_by_card']}, "
          f"proven and accepted {frm['proven_and_checked']}: {frm['found']}: {'pass' if iii_ok else 'FAIL'}")
    res["iii"] = {"pass": iii_ok, "found": frm["found"], "rows": [min(frm["candidates_b"]), max(frm["candidates_b"])], "proven_and_checked": frm["proven_and_checked"]}

    # (iv) --length 1024
    ds = [digits_of_norm(1024, a * a + b * b) for a, b in zip(lng["candidates_a"], lng["candidates_b"])]
    iv_ok = (lng["plan"]["kind"], lng["plan"]["L"]) == ("two", 1024) and min(ds) >= 12000 and max(ds) <= 12120 and all_good(lng)
    print(f"(iv) --length 1024: plan {lng['plan']['kind']} words, L = {lng['plan']['L']}; {lng['tested']:,} candidates of {min(ds):,} to {max(ds):,} digits; "
          f"passed {lng['found_by_card']}, proven and accepted {lng['proven_and_checked']}: {lng['found']}: {'pass' if iv_ok else 'FAIL'}")
    res["iv"] = {"pass": iv_ok, "found": lng["found"], "digits": [min(ds), max(ds)], "proven_and_checked": lng["proven_and_checked"]}

    # (v) back to default
    same_c = dfl["candidates_a"] == old["a"] and dfl["candidates_b"] == old["b"] and dfl["tested"] == std["tested"] == 2048
    same_p = dfl["found"] == std["found"] == [[852, 90], [864, 102], [865, 137], [870, 144]]
    v_ok = same_c and same_p and dfl["choices"] == {"length": None, "target": "i", "start": 1}
    print(f"(v) --default with the three choices also given: the same {dfl['tested']:,} candidates as the package of before round 55: {same_c}; "
          f"the same four primes as 64D: {same_p}: {'pass' if v_ok else 'FAIL'}")
    res["v"] = {"pass": v_ok, "same_candidates": same_c, "same_primes": same_p}

    res["pass"] = all(res[k]["pass"] for k in ("i", "ii", "iii", "iv", "v"))
    path = os.path.join(d, "tests.json")
    t = json.load(open(path)) if os.path.exists(path) else {}
    t["65C"] = res
    json.dump(t, open(path, "w"), indent=2)
    print("65C:", "PASS" if res["pass"] else "FAIL")
    return res["pass"]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "smoke":
        sys.exit(0 if smoke() else 1)
    if cmd == "hunts":
        sys.exit(0 if hunts(os.path.abspath(sys.argv[2])) else 1)
    if cmd == "old-candidates":
        old_candidates(os.path.abspath(sys.argv[2]))
        sys.exit(0)
    print(__doc__)
