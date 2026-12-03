"""Round 53 (tests 63C, 63D): a deeper sieve for the spiral formula, and a hunt on what it leaves.

    z = a + b*i,  a = b (mod 2),  L a power of two,  N(z) = |z^L - i|^2.

The first sieve (gpu_spiral.py) walks every root of every prime p = 1 (mod 4L) across the whole grid, up to 4 x 10^9.
This one works the other way round, on the candidates still standing: for each of them and each prime p = 1 (mod 4L)
in a range, with J a square root of -1 modulo p,
    p divides N(z)   exactly when   (a + bJ)^L = J   or   (a - bJ)^L = -J   (mod p).
That is log2(L) squarings of two numbers: 2 log2(L) multiplications modulo p, in Montgomery form. The primes are made
on the processor: they are one number in 4L, so there are few of them (about 2.3 million below 10^12 for L = 8,192).
Primes p = -1 (mod 2L), which can divide N only as p^2, are left alone.

Pass/fail criteria are fixed in TESTS.md (round 53).

  python gpu/gpu_spiral_deep.py selftest          small cases against ordinary arithmetic (not a registered test)
  python gpu/gpu_spiral_deep.py sieve             63C: L = 8,192, candidates of at least 45,429 digits, 4e9 to 1e12
  python gpu/gpu_spiral_deep.py hunt [BATCH]      63D: one batch of the largest left by 63C, then confirmations and proofs
"""
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool

import gmpy2
import numpy as np
from gmpy2 import mpz

import _paths
import gpu_spiral as gs
import gpu_under as gu
import spiral_lab as sl
from gpu_under import cp

OUT = gs.OUT
sys.set_int_max_str_digits(0)
FIRST_TO = gs.SIEVE_TO                                         # where the first sieve stopped

KERNEL = r'''
typedef unsigned long long u64;

__device__ __forceinline__ u64 mmul(u64 a, u64 b, u64 p, u64 ninv) {      // a*b/2^64 mod p, for odd p < 2^63
    u64 lo = a * b, hi = __umul64hi(a, b);
    u64 t = hi + __umul64hi(lo * ninv, p) + (lo != 0ULL);
    return t >= p ? t - p : t;
}

// One thread for each prime; it goes through the candidates c0 .. c1-1 that are still standing.
extern "C" __global__ void sdeep(const u64* ps, int nprimes, const long long* za, const long long* zb, int c0, int c1, int lgL,
        unsigned char* alive, u64* factor) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= nprimes) return;
    u64 p = ps[i];
    u64 inv = p;
    for (int k = 0; k < 5; k++) inv *= 2ULL - p * inv;
    u64 ninv = 0ULL - inv;
    u64 one = (0ULL - p) % p;                                  // 2^64 mod p: the number 1 in Montgomery form
    u64 r2 = one;
    for (int k = 0; k < 64; k++) { r2 += r2; if (r2 >= p) r2 -= p; }       // 2^128 mod p
    u64 mone = p - one, J = 0ULL, ex = (p - 1ULL) >> 2;
    for (u64 x = 2ULL; x < 400ULL && !J; x++) {                // a square root of -1: x^((p-1)/4) for a non-residue x
        u64 xm = mmul(x, r2, p, ninv), t = one;
        for (int k = 63; k >= 0; k--) {
            t = mmul(t, t, p, ninv);
            if ((ex >> k) & 1ULL) t = mmul(t, xm, p, ninv);
        }
        if (mmul(t, t, p, ninv) == mone) J = t;
    }
    if (!J) return;
    u64 nJ = p - J;
    for (int c = c0; c < c1; c++) {
        if (!alive[c]) continue;
        u64 am = mmul((u64)za[c], r2, p, ninv), bm = mmul((u64)zb[c], r2, p, ninv);
        u64 bj = mmul(bm, J, p, ninv);
        u64 s = am + bj; if (s >= p) s -= p;
        u64 d = am >= bj ? am - bj : am + p - bj;
        for (int k = 0; k < lgL; k++) { s = mmul(s, s, p, ninv); d = mmul(d, d, p, ninv); }
        if (s == J || d == nJ) { alive[c] = 0; factor[c] = p; }
    }
}
'''


def small_primes(limit):
    s = np.ones(limit + 1, bool)
    s[:2] = False
    for q in range(2, math.isqrt(limit) + 1):
        if s[q]:
            s[q * q::q] = False
    return np.nonzero(s)[0]


def ap_primes(m, lo, hi, seg=1 << 24):
    """The primes p = 1 (mod m) with lo < p <= hi, in increasing order, as uint64 arrays (m a power of two)."""
    small = [int(q) for q in small_primes(math.isqrt(hi) + 1) if q != 2]
    starts = [(-pow(m, -1, q)) % q for q in small]            # 1 + m k = 0 (mod q)  <=>  k = -1/m
    k_lo, k_hi = max(1, (lo - 1) // m + 1), (hi - 1) // m     # p = 1 + m k > lo  <=>  k > (lo - 1) / m
    for k0 in range(k_lo, k_hi + 1, seg):
        k1 = min(k0 + seg, k_hi + 1)
        ok = np.ones(k1 - k0, bool)
        for q, r in zip(small, starts):
            first = (r - k0) % q
            if 1 + m * (k0 + first) == q:                      # the prime itself
                first += q
            ok[first::q] = False
        ks = np.nonzero(ok)[0].astype(np.uint64) + np.uint64(k0)
        yield ks * np.uint64(m) + np.uint64(1)


class Deep:
    def __init__(self):
        self.k = cp.RawModule(code=KERNEL).get_function("sdeep")
        self.launch, self.take = 0.4, 256

    def run(self, L, za, zb, lo, hi, progress=60.0):
        """Strike every candidate with a prime factor p = 1 (mod 4L), lo < p <= hi.
        Returns (alive, factor, primes used, seconds on the card, seconds making primes)."""
        assert min(za) >= 0 and min(zb) >= 0 and hi < 1 << 62
        n = len(za)
        d_a, d_b = cp.asarray(za, dtype=cp.int64), cp.asarray(zb, dtype=cp.int64)
        alive, factor = cp.ones(n, cp.uint8), cp.zeros(n, cp.uint64)
        lg = L.bit_length() - 1
        used, t_card, t_make, t_say = 0, 0.0, 0.0, time.perf_counter()
        t0 = time.perf_counter()
        for ps in ap_primes(4 * L, lo, hi):
            t_make += time.perf_counter() - t0
            at = 0
            while at < len(ps):
                part = cp.asarray(ps[at:at + self.take])
                t1 = time.perf_counter()
                self.k(*gu.grid(len(part), 128), (part, np.int32(len(part)), d_a, d_b, np.int32(0), np.int32(n), np.int32(lg), alive, factor))
                cp.cuda.Device(0).synchronize()
                dt = time.perf_counter() - t1
                t_card += dt
                at += len(part)
                used += len(part)
                self.take = int(min(1 << 18, max(128, self.take * min(2.0, self.launch / max(dt, 1e-4)))))
                if progress and time.perf_counter() - t_say > progress:
                    t_say = time.perf_counter()
                    print(f"       sieve at {float(ps[min(at, len(ps) - 1)]):.2e}; {int(alive.sum()):,} of {n:,} left", flush=True)
            t0 = time.perf_counter()
        return cp.asnumpy(alive), cp.asnumpy(factor), used, t_card, t_make


def record(key, value):
    path = os.path.join(OUT, "gpu_spiral_deep.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    with open(path, "w") as fh:
        json.dump(d, fh, indent=2)


def digits_of(L, n):
    """Digits of N(z) for a^2 + b^2 = n (N is n^L to within a hair)."""
    return int(math.floor(L * math.log10(n))) + 1


def _divides(args):
    a, b, L, p = args
    return sl.spiral(a, b, L) % p == 0


_PRIMES = None


def _init_primes(L, lo, hi):
    global _PRIMES
    _PRIMES = [int(p) for ps in ap_primes(4 * L, lo, hi) for p in ps]


def _any_factor(args):
    a, b, L = args
    N = sl.spiral(a, b, L)
    return next((p for p in _PRIMES if N % p == 0), 0)


def selftest():
    """Small cases: the card's strikes against ordinary arithmetic, primes up to 2 x 10^6 (so there are many strikes)."""
    rng = random.Random(53)
    ok = True
    for L, top in ((16, 3000), (256, 600)):
        zs = set()
        while len(zs) < 3000:
            a, b = rng.randrange(1, top), rng.randrange(0, top)
            if (a - b) % 2 == 0 and b > 0 and a != b:
                zs.add((a, b))
        zs = sorted(zs)
        za, zb = np.array([z[0] for z in zs], np.int32), np.array([z[1] for z in zs], np.int32)
        alive, factor, used, _, _ = Deep().run(L, za, zb, 0, 2 * 10 ** 6, progress=0)
        plist = [int(p) for ps in ap_primes(4 * L, 0, 2 * 10 ** 6) for p in ps]
        assert used == len(plist) and all(gmpy2.is_prime(p) and p % (4 * L) == 1 for p in plist)
        count = sum(1 for p in range(4 * L + 1, 2 * 10 ** 6 + 1, 4 * L) if gmpy2.is_prime(p))
        wrong = 0
        for (a, b), al, f in zip(zs, alive, factor):
            N = sl.spiral(a, b, L)
            truth = any(N % p == 0 for p in plist)
            wrong += (truth != (al == 0)) or (al == 0 and N % int(f) != 0)
        good = wrong == 0 and count == len(plist)
        ok &= good
        print(f"selftest L = {L}: {len(plist):,} primes (direct count {count:,}); {int((alive == 0).sum()):,} of {len(zs):,} struck; "
              f"wrong verdicts or factors: {wrong} -> {'ok' if good else 'NOT ok'}", flush=True)
    record("selftest", bool(ok))
    return ok


def deep_path(L):
    return os.path.join(OUT, f"spiral_deep_{L}.npz")


def sieve(L=8192, min_digits=45429, lo=FIRST_TO, hi=10 ** 12, rate=2.33):
    z = np.load(gs.sieved_path(L))
    a, b = z["a"].astype(np.int64), z["b"].astype(np.int64)
    order = np.arange(len(a))
    n = a * a + b * b
    keep = np.array([digits_of(L, int(x)) >= min_digits for x in n])
    a, b, n, order = a[keep], b[keep], n[keep], order[keep]
    print(f"L = {L}: {len(a):,} candidates of at least {min_digits:,} digits left by the first sieve; primes = 1 mod {4 * L} from {lo:.0e} to {hi:.0e}", flush=True)
    alive, factor, used, t_card, t_make = Deep().run(L, a, b, lo, hi)
    struck, left = np.nonzero(alive == 0)[0], np.nonzero(alive)[0]
    secs = t_card + t_make
    print(f"       {used:,} primes; {len(struck):,} struck, {len(left):,} left; card {t_card:.0f}s, making primes {t_make:.0f}s", flush=True)
    with Pool(10) as pool:                                     # (i) every strike is a true divisor
        true = pool.map(_divides, [(int(a[i]), int(b[i]), L, int(factor[i])) for i in struck], chunksize=64)
    bad = len(struck) - sum(true)
    sample = random.Random(63).sample(left.tolist(), min(200, len(left)))
    t0 = time.perf_counter()
    with Pool(10, initializer=_init_primes, initargs=(L, lo, hi)) as pool:      # (ii) nothing was missed
        missed = pool.map(_any_factor, [(int(a[i]), int(b[i]), L) for i in sample], chunksize=4)
    missed = [m for m in missed if m]
    share = len(left) / len(a)
    predicted = math.log(lo) / math.log(hi)
    saved = len(struck) / rate
    ok = bad == 0 and not missed and 0.78 <= share <= 0.82 and secs < 0.1 * saved
    res = {"L": L, "candidates": int(len(a)), "min_digits": min_digits, "from": lo, "to": hi, "primes_used": int(used), "seconds_card": t_card,
           "seconds_making_primes": t_make, "struck": int(len(struck)), "left": int(len(left)), "strikes_with_a_wrong_factor": int(bad),
           "sample_left_checked": len(sample), "missed_in_sample": len(missed), "check_seconds": time.perf_counter() - t0, "share_left": share,
           "predicted_share_left": predicted, "tests_per_second_assumed": rate, "test_seconds_saved": saved, "sieve_over_saving": secs / saved,
           "63C": bool(ok)}
    record(f"sieve_{L}", res)
    big_first = left[np.argsort(-n[left], kind="stable")]
    np.savez(deep_path(L), a=a[big_first].astype(np.int32), b=b[big_first].astype(np.int32), place_in_first_list=order[big_first])
    print(f"63C  wrong factors: {bad}; missed among {len(sample)} left standing: {len(missed)}; share left {share:.4f} (predicted {predicted:.4f}); "
          f"sieve {secs:.0f}s against {saved:.0f}s of tests saved ({secs / saved:.1%}) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def _prove_job(args):
    import spiral_cert as sc
    a, b, L = args
    v, x, secs = sc.prove_gauss(a, b, L)
    return a, b, v, x, secs


def confirm(found, L, res, out_path, key):
    """Fermat (GMP), BPSW (PARI) and our curve proof with its certificate, for each number the card passed."""
    with Pool(min(6, max(1, len(found)))) as pool:
        fermat = pool.map(gs.gmp_fermat3, [(a, b, L) for a, b in found])
        bpsw = pool.map(gs.pari_bpsw, [(a, b, L) for a, b in found])
        proofs = pool.map(_prove_job, [(a, b, L) for a, b in found])
    for (a, b), g, p, (_, _, v, x, ps) in zip(found, fermat, bpsw, proofs):
        digits = len(str(sl.spiral(a, b, L)))
        res["primes"].append({"a": a, "b": b, "form": f"|({a} + {b}i)^{L} - i|^2", "digits": digits, "gmp_fermat_base_3": bool(g), "pari_bpsw": bool(p),
                              "curve_proof": v, "witness_x": x, "proof_seconds": ps, "proven": bool(g and p and v == "PROVEN")})
        print(f"CPU: z = {a} + {b}i ({digits:,} digits): GMP Fermat base 3: {bool(g)}; PARI BPSW: {bool(p)}; curve proof: {v} "
              f"(witness x = {x}, {ps:.0f}s)", flush=True)
    res["proven"] = sum(x["proven"] for x in res["primes"])
    res["proof_routine"] = "spiral_cert.prove_gauss (63B)"
    res[key + "_before_the_separate_checker"] = len(found) >= 1 and res["proven"] == len(found)
    with open(out_path, "w") as fh:
        json.dump(res, fh, indent=2)
    return res


def hunt(L=8192, batch=8192, already=8192):
    """63D: the largest candidates left by 63C, leaving out the first `already` of the first sieve's list (round 31)."""
    import gpu_spiral2 as g2
    z = np.load(deep_path(L))
    fresh = z["place_in_first_list"] >= already
    za, zb = z["a"][fresh][:batch], z["b"][fresh][:batch]
    n = za.astype(np.int64) ** 2 + zb.astype(np.int64) ** 2
    print(f"63D  L = {L}: {len(za):,} candidates, {digits_of(L, int(n.min())):,} to {digits_of(L, int(n.max())):,} digits", flush=True)
    f = g2.Spiral2(L)
    t0 = time.perf_counter()
    flags = f.test(za, zb, progress=[time.perf_counter(), 300])
    secs = time.perf_counter() - t0
    found = [(int(a), int(b)) for a, b, fl in zip(za, zb, flags) if fl == 1]
    res = {"L": L, "tested": int(len(za)), "digits": [digits_of(L, int(n.min())), digits_of(L, int(n.max()))], "seconds": secs,
           "tests_per_second": len(za) / secs, "found_by_gpu": len(found), "unsettled_carries": int((flags == 2).sum()), "sieved_to": 10 ** 12, "primes": []}
    for a, b in found:
        print(f"GPU: z = {a} + {b}i passes", flush=True)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    with open(os.path.join(OUT, f"gpu_spiral_deep_hunt{L}_found.json"), "w") as fh:     # kept even if the processor stage is interrupted
        json.dump(dict(res, found=found), fh, indent=2)
    res = confirm(found, L, res, os.path.join(OUT, f"gpu_spiral_deep_hunt{L}.json"), "63D")
    print(f"{len(za):,} candidates in {secs / 60:.1f} minutes ({len(za) / secs:.2f} tests/s): {len(found)} passed on the graphics card, "
          f"{res['proven']} PROVEN by our routine (the separate checker comes next)", flush=True)


def fast_image(ring, dr, di):
    """The value of ring.image(dr, di), reached another way in ordinary arithmetic.

    ring.image sums the digit string modulo N by Horner's rule: L full-size multiplications, 12 seconds at 60,000 digits.
    Here the string is first summed exactly in the Gaussian integers, where z = a + bi is small, by halving, and the
    Gaussian integer X is then sent to Z/N by i -> I: Re(X) + Im(X) I.  Same number; milliseconds."""
    L = ring.L
    pw = [(mpz(ring.a), mpz(ring.b))]
    while (1 << len(pw)) < L:
        r, i = pw[-1]
        pw.append((r * r - i * i, 2 * r * i))

    def go(lo, lg):
        if lg == 0:
            return mpz(int(dr[lo])), mpz(int(di[lo]))
        ar, ai = go(lo, lg - 1)
        br, bi = go(lo + (1 << (lg - 1)), lg - 1)
        zr, zi = pw[lg - 1]
        return ar + br * zr - bi * zi, ai + br * zi + bi * zr

    xr, xi = go(0, L.bit_length() - 1)
    return (xr + xi * ring.I) % ring.N


def widecheck(f, a0, pairs=100, slow=3):
    """The wide arithmetic at this length and size against ordinary arithmetic: squarings, and squarings then times 3."""
    rng = random.Random(6300)
    L = f.L
    zs, rings = [], []
    while len(zs) < pairs:
        a, b = a0 + rng.randrange(0, 400), rng.randrange(1, 130)
        if (a - b) % 2:
            continue
        try:
            rings.append(sl.Ring(a, b, L))
        except AssertionError:
            continue
        zs.append((a, b))
    dr, di, images = np.zeros((L, pairs), np.int32), np.zeros((L, pairs), np.int32), []
    for s, ring in enumerate(rings):
        x = ring.random_element(rng)
        dr[:, s], di[:, s] = x[0], x[1]
        images.append(fast_image(ring, *x))
    wrong = unsettled = routes_differ = 0
    for s in range(min(slow, pairs)):                          # the two routes to the reference value, on the inputs
        routes_differ += rings[s].image(dr[:, s], di[:, s]) != images[s]
    for triple in (False, True):
        outr, outi, flags = f.step_once([z[0] for z in zs], [z[1] for z in zs], dr.copy(), di.copy(), triple)
        wrong += sum(fast_image(ring, outr[:, s], outi[:, s]) != img * img * (3 if triple else 1) % ring.N for s, (ring, img) in enumerate(zip(rings, images)))
        unsettled += int((flags == 2).sum())
        for s in range(min(slow, pairs)):                      # and on the card's outputs
            routes_differ += rings[s].image(outr[:, s], outi[:, s]) != fast_image(rings[s], outr[:, s], outi[:, s])
    print(f"63E  check at L = {L}, columns from {a0:,}: {2 * pairs} steps, {wrong} differ from ordinary arithmetic, {unsettled} unsettled carries "
          f"(reference values summed in the Gaussian integers; {3 * min(slow, pairs)} of them also by Horner's rule modulo N, {routes_differ} differ)", flush=True)
    return wrong == 0 and unsettled == 0 and routes_differ == 0, {"steps": 2 * pairs, "wrong": int(wrong), "unsettled_carries": unsettled,
                                                                 "reference_values_also_by_horner": 3 * min(slow, pairs), "the_two_routes_differ": int(routes_differ)}


def hunt_wide(L=8192, want_digits=60000, cols=400, rows=130, batch=8192, first_to=FIRST_TO, deep_to=10 ** 12, deeper_to=10 ** 13, key="63E"):
    """63E: a window of the wide spiral at a chosen size, both sieves, one batch, confirmations and proofs."""
    import gpu_spiral_wide as gw
    f = gw.Wide(L)
    a0 = math.isqrt(int(10 ** (want_digits / L))) + 1
    good, check = widecheck(f, a0)
    if not good:
        record(key, {"check": check, key: False, "stopped": "the wide arithmetic disagrees with ordinary arithmetic at this length"})
        print(f"{key}  stopped: the check failed", flush=True)
        return
    a, b, fac, ps, s1 = f.sieve(a0, cols, 1, rows, limit=first_to)
    keep = np.nonzero(fac == 0)[0]
    a, b = a[keep], b[keep]
    n_first = len(a)
    deep = Deep()
    alive, _, used, t_card, t_make = deep.run(L, a, b, first_to, deep_to)
    a, b = a[alive == 1], b[alive == 1]
    print(f"{key}  L = {L}, columns from {a0:,}, {cols} wide, rows 1 to {rows}: {n_first:,} left by the first sieve ({s1:.0f}s), "
          f"{len(a):,} by the deeper one to {deep_to:.0e} ({t_card + t_make:.0f}s, {used:,} primes)", flush=True)
    res = {"L": L, "window": [int(a0), cols, 1, rows], "check": check, "left_by_first_sieve": int(n_first), "left_to_1e12": int(len(a)),
           "deep_sieve_seconds": t_card + t_make, "deep_primes": int(used), "primes": []}
    # the further step, only if it pays: timed on its first twentieth
    probe_hi = deep_to + (deeper_to - deep_to) // 20
    al2, _, used2, c2, m2 = deep.run(L, a, b, deep_to, probe_hi, progress=0)
    cost = (c2 + m2) * 20
    f.test(a[:batch], b[:batch], stop_after=20.0)
    timed = f.test(a[:batch], b[:batch], stop_after=60.0)
    if isinstance(timed, tuple):
        done, secs, bits = timed
        per_test = secs / done * bits / min(batch, len(a))
    else:                                                      # the whole test ended inside the minute (small trial runs only)
        per_test = 60.0 / min(batch, len(a))
    saving = min(batch, len(a)) * (1 - math.log(deep_to) / math.log(deeper_to)) * per_test
    res.update({"tests_per_second_measured": 1 / per_test, "further_step_cost_estimate": cost, "further_step_saving_estimate": saving})
    a, b = a[al2 == 1], b[al2 == 1]
    sieved_to = deep_to
    if cost < 0.5 * saving:
        al3, _, used3, c3, m3 = deep.run(L, a, b, probe_hi, deeper_to)
        a, b = a[al3 == 1], b[al3 == 1]
        sieved_to = deeper_to
        res["further_step_seconds"] = c2 + m2 + c3 + m3
    print(f"{key}  {1 / per_test:.3f} tests a second; the step to {deeper_to:.0e} would cost about {cost:.0f}s and save about {saving:.0f}s: "
          f"{'taken' if sieved_to == deeper_to else 'not taken'}; {len(a):,} candidates left", flush=True)
    za, zb = a[:batch], b[:batch]
    n = za.astype(np.int64) ** 2 + zb.astype(np.int64) ** 2
    t0 = time.perf_counter()
    flags = f.test(za, zb, progress=[time.perf_counter(), 600])
    secs = time.perf_counter() - t0
    found = [(int(x), int(y)) for x, y, fl in zip(za, zb, flags) if fl == 1]
    res.update({"sieved_to": sieved_to, "tested": int(len(za)), "digits": [digits_of(L, int(n.min())), digits_of(L, int(n.max()))], "seconds": secs,
                "tests_per_second": len(za) / secs, "found_by_gpu": len(found), "unsettled_carries": int((flags == 2).sum())})
    for x, y in found:
        print(f"GPU: z = {x} + {y}i passes", flush=True)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    with open(os.path.join(OUT, f"gpu_spiral_deep_{key}_found.json"), "w") as fh:
        json.dump(dict(res, found=found), fh, indent=2)
    res = confirm(found, L, res, os.path.join(OUT, f"gpu_spiral_deep_{key}.json"), key)
    print(f"{key}  {len(za):,} candidates in {secs / 60:.1f} minutes ({len(za) / secs:.3f} tests/s): {len(found)} passed on the graphics card, "
          f"{res['proven']} PROVEN by our routine (the separate checker comes next)", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "sieve":
        sieve()
    elif cmd == "hunt":
        hunt(batch=int(sys.argv[2]) if len(sys.argv) > 2 else 8192)
    elif cmd == "wide":
        hunt_wide(want_digits=int(sys.argv[2]) if len(sys.argv) > 2 else 60000)
