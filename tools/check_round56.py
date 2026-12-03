"""Round 56 (TESTS.md): N = |c z^L - i|^2.

  python tools/check_round56.py 66A      the proof with c, and the separate checker, on small cases (processor)
  python tools/check_round56.py 66B      which c keep the speed (processor)
"""
import json
import os
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "spiral_out", "round56")


def record(key, value):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "tests.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    json.dump(d, open(path, "w"), indent=2)


def _prime_job(args):
    from spiral import multiplier as M
    a, b, L, c = args
    verdict, x, _ = M.prove(a, b, L, c)
    return [a, b, L, list(c), verdict, x, (M.run_checker(a, b, L, c, x) if verdict == "PROVEN" else None)]


def _comp_job(args):
    from spiral import multiplier as M
    a, b, L, c = args
    ours = sum(1 for x in range(2, 12) if M.prove(a, b, L, c, x=x)[0] == "PROVEN")
    chk = [M.run_checker(a, b, L, c, x) for x in range(2, 12)]
    return ours, sum(1 for r in chk if r is True), any(r is None for r in chk)


def t66A():
    import gmpy2
    from cypari import pari
    from spiral import multiplier as M
    from spiral.numbers import zpow
    pari.allocatemem(10 ** 9, silent=True)
    cs = sorted((c for c in ((c1, c2) for c1 in range(-6, 7) for c2 in range(-6, 7))
                 if c != (0, 0) and int(gmpy2.isqrt(c[0] ** 2 + c[1] ** 2)) ** 2 != c[0] ** 2 + c[1] ** 2),
                key=lambda c: (c[0] ** 2 + c[1] ** 2, c))
    zs = [(a, b) for a in range(2, 41) for b in range(1, a) if (a - b) % 2 == 0]
    primes, comps, dig = [], [], {}
    for L in (4, 8, 16, 32):
        p_here, c_here = [], []
        for c in cs:
            for a, b in zs:
                if len(p_here) >= 60 and len(c_here) >= 60:
                    break
                N = M.number(a, b, L, c)
                if gmpy2.is_prime(N, 5) and bool(pari.isprime(int(N))):
                    if len(p_here) < 60:
                        p_here.append((a, b, L, c))
                elif len(c_here) < 60:
                    c_here.append((a, b, L, c))
        dig[L] = [len(str(M.number(*p_here[0]))), len(str(M.number(*p_here[-1])))]
        primes += p_here
        comps += c_here
    os.makedirs(OUT, exist_ok=True)
    json.dump({"primes": [list(p[:3]) + [list(p[3])] for p in primes], "comps": [list(p[:3]) + [list(p[3])] for p in comps]},
              open(os.path.join(OUT, "cases_66A.json"), "w"))
    with Pool(6) as pool:
        proved = pool.map(_prime_job, primes)
        wrong = pool.map(_comp_job, comps)
    n_proven = sum(1 for r in proved if r[4] == "PROVEN")
    n_acc = sum(1 for r in proved if r[6] is True)
    no_checker = any(r[6] is None for r in proved if r[4] == "PROVEN") or any(w[2] for w in wrong)
    ours_wrong, chk_wrong = sum(1 for w in wrong if w[0]), sum(1 for w in wrong if w[1])
    # (iv) c = i e^2 always splits
    bad_split = cases = 0
    for e1 in range(-3, 4):
        for e2 in range(-3, 4):
            if (e1, e2) == (0, 0):
                continue
            e = (e1, e2)
            c = (-(2 * e1 * e2), e1 * e1 - e2 * e2)             # i * e^2
            assert M.splits(c), (e, c)
            for L in (4, 8, 16, 32):
                for a, b in zs[::7]:
                    cases += 1
                    s, t = zpow(a, b, L // 2)
                    w = (e1 * s - e2 * t, e1 * t + e2 * s)      # e * z^(L/2)
                    f1, f2 = (1 - w[0]) ** 2 + w[1] ** 2, (1 + w[0]) ** 2 + w[1] ** 2
                    if M.number(a, b, L, c) != f1 * f2 or min(f1, f2) <= 1:
                        bad_split += 1
    not_flagged = sum(1 for c in cs if M.splits(c))            # non-square norms must never be flagged
    ok = (len(primes) == 240 and len(comps) == 240 and n_proven == 240 and n_acc == 240 and ours_wrong == 0 and chk_wrong == 0
          and bad_split == 0 and not_flagged == 0 and not no_checker)
    used_c = sorted({tuple(r[3]) for r in proved})
    print(f"66A: {len(primes)} primes ({len(used_c)} different c, digits by L: {dig}): {n_proven} PROVEN, {n_acc} accepted by the separate checker "
          f"(checker available: {not no_checker}); largest witness {max(r[5] for r in proved if r[5])}")
    print(f"     {len(comps)} composites: proven by ours with x = 2..11: {ours_wrong}; accepted by the checker: {chk_wrong}")
    print(f"     c = i e^2: {cases:,} cases, not split as stated: {bad_split}; c of non-square norm wrongly flagged as splitting: {not_flagged}")
    print("66A:", "PASS" if ok else "FAIL")
    record("66A", {"pass": bool(ok), "primes": len(primes), "proven": n_proven, "accepted": n_acc, "composites": len(comps), "ours_wrong": ours_wrong,
                   "checker_wrong": chk_wrong, "split_cases": cases, "split_wrong": bad_split, "different_c": len(used_c), "digits_by_L": dig,
                   "not_proven": [r for r in proved if r[4] != "PROVEN"][:10], "not_accepted": [r for r in proved if r[4] == "PROVEN" and r[6] is not True][:10],
                   "first": proved[:8]})
    return ok


def t66B():
    from spiral import multiplier as M
    rows, all_ok = {}, True
    for lg in range(4, 26):
        L = 1 << lg
        one, two = M.qualifies((1, 1), L, "one"), M.qualifies((1, 1), L, "two")
        rows[L] = [one, two]
        all_ok &= one and two
        if one:
            r = M.root(pow(M.image_of((1, 1)), M.P - 2, M.P), L)
            assert pow(r, L, M.P) * M.image_of((1, 1)) % M.P == 1
    print(f"66B (i): c = 1 + i qualifies for one word and for two words at every L from 16 to 2^25: {all_ok}")
    print("         at 2^26:", M.qualifies((1, 1), 1 << 26, "one"), M.qualifies((1, 1), 1 << 26, "two"))
    t0 = time.perf_counter()
    one = M.qualifying(2048, "one", 60)
    two = M.qualifying(2048, "two", 60)
    beyond = [c for c in one if c[0] ** 2 + c[1] ** 2 != 2]
    print(f"66B (ii): L = 2,048, |c1|, |c2| <= 60: {len(one)} c qualify for one word, {len(two)} for two words ({time.perf_counter() - t0:.1f}s)")
    print("          one word, by norm:", [M.show(c) for c in one[:40]])
    print("          two words:", [M.show(c) for c in two[:40]])
    for L in (256, 4096, 8192, 65536):
        print(f"          L = {L:,}: one word {[M.show(c) for c in M.qualifying(L, 'one', 40)[:16]]}; two words {[M.show(c) for c in M.qualifying(L, 'two', 40)[:16]]}")
    ok = all_ok and len(beyond) > 0
    print("66B:", "PASS" if ok else "FAIL")
    record("66B", {"pass": bool(ok), "one_plus_i_all_lengths": bool(all_ok), "L2048_one": [list(c) for c in one], "L2048_two": [list(c) for c in two]})
    return ok


def _both_job(args):
    from spiral import multiplier as M
    a, b, L, c = args
    verdict, x, _, said, _, tried = M.prove_and_check(a, b, L, c)
    again = M.prove(a, b, L, c, x=x)[0] if verdict == "PROVEN" else None
    return [a, b, L, list(c), verdict, x, said, tried, again]


def t66G():
    d = json.load(open(os.path.join(OUT, "cases_66A.json")))
    primes, comps = [tuple(p[:3]) + (tuple(p[3]),) for p in d["primes"]], [tuple(p[:3]) + (tuple(p[3]),) for p in d["comps"]]
    with Pool(6) as pool:
        got = pool.map(_both_job, primes)
        wrong = pool.map(_comp_job, comps)
    both = sum(1 for r in got if r[4] == "PROVEN" and r[6] == "ACCEPTED" and r[8] == "PROVEN")
    later = [r for r in got if r[7] > 1]
    ours_wrong, chk_wrong = sum(1 for w in wrong if w[0]), sum(1 for w in wrong if w[1])
    ok = len(primes) == 240 and both == 240 and ours_wrong == 0 and chk_wrong == 0
    print(f"66G: {len(primes)} primes: {both} with a certificate both accept; {len(later)} needed a later witness (most tried: {max(r[7] for r in got)}); "
          f"{len(comps)} composites: {ours_wrong} proven by ours, {chk_wrong} accepted by the checker")
    print("66G:", "PASS" if ok else "FAIL")
    record("66G", {"pass": bool(ok), "both": both, "needed_later_witness": len(later), "examples": later[:9], "ours_wrong": ours_wrong, "checker_wrong": chk_wrong})
    return ok


def _divides(args):
    from spiral import multiplier as M
    a, b, L, c, p = args
    return M.number(a, b, L, c) % p == 0


def _clean(args):
    """True if N has no prime factor p = 1 (mod 4) below 2 x 10^6 and no prime factor q = 3 (mod 4) below 200."""
    import gmpy2
    from spiral import multiplier as M
    from spiral.numbers import ap_primes, product, small_primes
    a, b, L, c = args
    N = M.number(a, b, L, c)
    ps = [int(q) for arr in ap_primes(4, 0, 2 * 10 ** 6) for q in arr.tolist()] + [int(q) for q in small_primes(200) if q % 4 == 3]
    return gmpy2.gcd(product(ps) % N, N) == 1


def t66C(c=(1, 1), L=2048, D=12000, hi=10 ** 9):
    import math
    import numpy as np
    from spiral import multiplier as M
    p = M.plan(D, c, L)
    a, b, n = [], [], 0
    for ra, rb in M.rows(p["nlo"], p["nhi"]):
        a.append(ra)
        b.append(rb)
        n += len(ra)
        if n >= 24000:
            break
    a, b = np.concatenate(a), np.concatenate(b)
    keep = M.inert_alive(a, b, L, c)
    sv = M.SieveC(L, c)
    alive = keep.astype(np.uint8)
    factor = np.zeros(len(a), np.uint64)
    shares, lo, secs, primes = {}, 0, 0.0, 0
    for top in (10 ** 4, 10 ** 6, 10 ** 8, hi):
        idx = np.nonzero(alive)[0]
        al, fac, used, s = sv.run(a[idx], b[idx], lo, top, log=print)
        factor[idx] = fac
        alive[idx] = al
        shares[top] = float(alive.sum()) / len(a)
        lo, secs, primes = top, secs + s, primes + used
    struck = np.nonzero(factor)[0][:2000]
    left = np.nonzero(alive)[0][:200]
    with Pool(6) as pool:
        true_div = pool.map(_divides, [(int(a[i]), int(b[i]), L, c, int(factor[i])) for i in struck], chunksize=50)
        clean = pool.map(_clean, [(int(a[i]), int(b[i]), L, c) for i in left], chunksize=10)
    predicted = shares[10 ** 4] * math.log(10 ** 4) / math.log(hi)
    ratio = shares[hi] / predicted
    ok = len(a) >= 20000 and all(true_div) and len(struck) == 2000 and all(clean) and len(left) == 200 and 1 / 1.5 <= ratio <= 1.5
    print(f"66C: c = {M.show(c)}, L = {L:,}, {len(a):,} points of about {D:,} digits; {primes:,} primes p = 1 (mod 4) to {hi:.0e} in {secs:.0f}s on the card")
    print(f"     share left: after the small q {keep.mean():.4f}; " + "; ".join(f"to {k:.0e}: {v:.4f}" for k, v in shares.items()))
    print(f"     (i) {len(struck)} strikes checked, not true divisors: {len(struck) - sum(true_div)}; (ii) {len(left)} left standing checked, with a small factor: "
          f"{len(left) - sum(clean)}; (iii) share left {shares[hi]:.4f}, predicted {predicted:.4f}, ratio {ratio:.2f}")
    print("66C:", "PASS" if ok else "FAIL")
    record("66C", {"pass": bool(ok), "c": list(c), "L": L, "points": int(len(a)), "primes": int(primes), "seconds": round(secs, 1), "share_after_small_q": float(keep.mean()),
                   "shares": {str(k): v for k, v in shares.items()}, "strikes_checked": int(len(struck)), "strikes_wrong": int(len(struck) - sum(true_div)),
                   "left_checked": int(len(left)), "left_with_small_factor": int(len(left) - sum(clean)), "predicted_share": predicted, "ratio": ratio})
    return ok


def _sample(M, rng, kind, L, c, count, bits=None):
    """Random admissible z within this arithmetic's limit for c, for which the map to Z/N exists."""
    import math
    top = M.nmax_of(kind, L, c)
    zs = []
    while len(zs) < count:
        if kind == "one":
            r = math.isqrt(top)
            a, b = rng.randrange(3, r), rng.randrange(1, r)
        else:
            centre = math.isqrt(1 << bits)
            a, b = centre + rng.randrange(-centre // 4, centre // 4), rng.randrange(1, centre // 2)
        if (a - b) % 2 or a == b or a * a + b * b > top:
            continue
        try:
            M.RingC(a, b, L, c)
        except AssertionError:
            continue
        zs.append((a, b))
    return zs


def _f3(args):
    from spiral import multiplier as M
    return M.gmp_fermat3(args)


def t66D(parts="i,ii"):
    import random
    import numpy as np
    from spiral import multiplier as M
    from spiral.arith import cp
    from spiral.numbers import digits
    ok, res = True, {}
    if "i" in parts.split(","):
        for c in ((1, 1), (0, 2), (2, 2), (-1, 1)):
            for kind, L, bits in (("one", 256, None), ("one", 4096, None), ("two", 256, 38), ("two", 4096, 44)):
                rng = random.Random(56 + L + (1 if kind == "two" else 0))
                f = M.arithmetic(kind, L, c)
                zs = _sample(M, rng, kind, L, c, 200, bits)
                rings = [M.RingC(a, b, L, c) for a, b in zs]
                dr, di, imgs = np.zeros((L, 200), np.int32), np.zeros((L, 200), np.int32), []
                for s, ring in enumerate(rings):
                    x = ring.random_element(rng)
                    dr[:, s], di[:, s] = x[0], x[1]
                    imgs.append(ring.image(*x))
                row = {"digits_of_N": int(digits(rings[0].N))}
                for triple in (False, True):
                    outr, outi, flags = f.step_once([z[0] for z in zs], [z[1] for z in zs], dr.copy(), di.copy(), triple)
                    wrong = sum(ring.image(outr[:, s], outi[:, s]) != ring.cN * img * img * (3 if triple else 1) % ring.N
                                for s, (ring, img) in enumerate(zip(rings, imgs)))
                    row["square_then_times_3" if triple else "square"] = {"wrong": int(wrong), "unsettled": int((flags == 2).sum())}
                    ok &= wrong == 0 and int((flags == 2).sum()) == 0
                print(f"66D (i)  c = {M.show(c)}, {kind} word, L = {L:,} ({row['digits_of_N']:,} digits): 200 squarings {row['square']['wrong']} wrong, "
                      f"200 squarings-then-x3 {row['square_then_times_3']['wrong']} wrong; unsettled carries "
                      f"{row['square']['unsettled'] + row['square_then_times_3']['unsettled']}")
                res[f"i_c{c[0]}_{c[1]}_{kind}_L{L}"] = row
                del f
                cp.get_default_memory_pool().free_all_blocks()
    if "ii" in parts.split(","):
        with Pool(6) as pool:
            for c in ((1, 1), (0, 2)):
                for kind, D, depth in (("one", 1700, 10 ** 7), ("two", 3000, 10 ** 8)):
                    L = 256
                    f = M.arithmetic(kind, L, c)
                    top = M.nmax_of(kind, L, c)
                    nlo = int(10 ** ((D - 1) / L)) + 1
                    nhi = min(top, int(nlo * 1.3))
                    za, zb, info = M.gather(L, c, nlo, nhi, 2000, depth, log=lambda *_: None)
                    got = f.test(za, zb)
                    ref = np.array(pool.map(_f3, [(int(a), int(b), L, c) for a, b in zip(za, zb)], chunksize=50))
                    bad = int((got.astype(bool) != ref).sum()) + int((got == 2).sum())
                    good = bad == 0 and len(za) == 2000 and int(ref.sum()) >= 5
                    ok &= good
                    print(f"66D (ii) c = {M.show(c)}, {kind} word, L = 256, {len(za):,} sieved candidates of about {M.digits_estimate(L, nlo, c):,} digits: "
                          f"verdicts that differ from GMP {bad}; primes {int(ref.sum())}: {'pass' if good else 'FAIL'}")
                    res[f"ii_c{c[0]}_{c[1]}_{kind}"] = {"candidates": int(len(za)), "differ": bad, "primes": int(ref.sum()), "sieve": info}
                    del f
                    cp.get_default_memory_pool().free_all_blocks()
    print("66D (" + parts + "):", "PASS" if ok else "FAIL")
    path = os.path.join(OUT, "tests.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    cur = d.get("66D", {})
    cur.update(res)
    cur["pass_" + parts.replace(",", "_")] = bool(ok)
    record("66D", cur)
    return ok


def speed(which, L=4096, batch=8192, seconds=90.0):
    """66D (iii): tests a second, one word, L = 4,096, the same 8,192 points for both; run each in a fresh process."""
    import math
    import numpy as np
    from spiral import multiplier as M
    pts = [(a, b) for b in range(1, 151) for a in range(580, 691) if (a - b) % 2 == 0 and a != b][:batch]
    za, zb = np.array([q[0] for q in pts], np.int64), np.array([q[1] for q in pts], np.int64)
    if which == "std":
        from spiral.arith import OneWord
        f = OneWord(L)
    else:
        f = M.arithmetic("one", L, (1, 1))
    assert int((za * za + zb * zb).max()) <= f.nmax
    f.test(za, zb, stop_after=20.0)
    done, secs, bits = f.test(za, zb, stop_after=seconds)
    tests = len(za) / (secs / done * bits)
    record("speed_" + which, {"L": L, "batch": int(len(za)), "bits": int(bits), "digits": int(bits * math.log10(2)) + 1, "squarings_timed": int(done),
                              "seconds": secs, "tests_per_second": tests})
    print(f"66D (iii) {which}: L = {L:,}, {int(bits * math.log10(2)) + 1:,} digits, {len(za):,} at once: {tests:.3f} tests/s", flush=True)
    d = json.load(open(os.path.join(OUT, "tests.json")))
    if "speed_std" in d and "speed_c" in d:
        r = d["speed_c"]["tests_per_second"] / d["speed_std"]["tests_per_second"]
        record("66D_iii", {"ratio_c_over_standard": r, "pass_mark": 0.97, "pass": bool(r >= 0.97)})
        print(f"66D (iii): with c = 1 + i {d['speed_c']['tests_per_second']:.3f} tests/s against {d['speed_std']['tests_per_second']:.3f} standard: "
              f"ratio {r:.3f} -> {'PASS' if r >= 0.97 else 'FAIL'}")
    return True


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "speed":
        speed(sys.argv[2])
        sys.exit(0)
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"66A": t66A, "66B": t66B, "66G": t66G, "66C": t66C, "66D": t66D}.get(cmd)
    if fn is None:
        print(__doc__)
        sys.exit(2)
    sys.exit(0 if fn() else 1)
