"""Round 26: the roof formula itself, N(n) = 2^b - (n^2 + n + A), at 30,000 digits and more.

The framework is that of gpu_proven_big.py (every working number in ordinary GPU memory, the test run in slices,
checkpoints). What is different here:

  * the fold: 2^b = c (mod N) with c = n^2 + n + A < 2^63, so the half of a square above 2^b is multiplied by c
    and added to the half below;
  * the test: Fermat to base 3, 3^(N-1) = 1 (mod N). These are PROBABLE primes: the shape gives a proof nothing to use;
  * the squaring: the exact transform of gpu_ntt.py;
  * the sieve: round 17's to 10^9, then a new stage to 10^12. For each prime p the two n (mod p) at which p divides
    N(n) are the roots of n^2 + n + (A - 2^b); beyond 10^9 the square root needs 64-bit arithmetic (Montgomery form,
    Tonelli-Shanks).

Pass/fail criteria are fixed in TESTS.md (round 26, tests 35A to 35D).

  python gpu/gpu_roof_ntt.py selftest                 35A
  python gpu/gpu_roof_ntt.py rate NL [BATCH] [SECS]   35B: tests per second, without finishing a test
  python gpu/gpu_roof_ntt.py sievetest                35C (i) and, at 10,019 digits, (ii) to (iv)
  python gpu/gpu_roof_ntt.py prepare NL [DEPTH] [WANT]   sieve a window of candidates beyond 10^9; saved in results/roof_sieved_NL.npz
  python gpu/gpu_roof_ntt.py hunt NL [BATCHES] [BATCH]   35D: test batches of the prepared candidates; results/gpu_roof_nttNL.json
"""
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool

import numpy as np

import _paths
import gpu_deep as gd
import gpu_ntt as gn
import gpu_proven_big as pb
import gpu_proven_ntt as gpn
import gpu_trillion as gt
import gpu_under as gu
from gpu_under import cp, pt

OUT = pt.OUT
sys.set_int_max_str_digits(0)
N_LIMIT = 1 << 31                                              # n below this keeps c = n^2 + n + A under 2^63

ROOF = r'''
// A number in GPU memory, stored "limb-major": limb j of candidate s is at base[j*count + s].
struct V {
    u32* p; size_t st;
    __device__ u32& operator[](int i) const { return p[(size_t)i * st]; }
};

// x += v * c for a small overflow v. Returns what spills past the top limb (0 or 1).
__device__ u64 rfold(V x, u64 v, u64 c) {
    if (!v) return 0ULL;
    u64 lo = v * c, hi = __umul64hi(v, c);
    u32 w[4] = {(u32)lo, (u32)(lo >> 32), (u32)hi, (u32)(hi >> 32)};
    u64 cy = 0;
    for (int j = 0; j < 4; j++) { u64 s = (u64)x[j] + w[j] + cy; x[j] = (u32)s; cy = s >> 32; }
    for (int j = 4; cy && j < NL; j++) { u64 s = (u64)x[j] + cy; x[j] = (u32)s; cy = s >> 32; }
    return cy;
}

// x = x*x mod N, kept below 2^b. T: 2*NL limbs of work space. Since 2^b = c (mod N): x = low half + c * high half.
__device__ void rsqr(V x, u64 c, V T, W64 xw, const u64* tw, const u64* twi, u64 ninv) {
    ntt_square(x.p, xw, T.p, x.st, tw, twi, ninv);
    u32 c0 = (u32)c, c1 = (u32)(c >> 32);
    u64 cy = 0;
    for (int j = 0; j < NL; j++) { u64 s = (u64)T[NL + j] * c0 + T[j] + cy; x[j] = (u32)s; cy = s >> 32; }
    u64 top = cy;                                              // belongs at limb NL
    cy = 0;
    for (int j = 0; j < NL - 1; j++) { u64 s = (u64)T[NL + j] * c1 + x[j + 1] + cy; x[j + 1] = (u32)s; cy = s >> 32; }
    u64 v = (u64)T[2 * NL - 1] * c1 + top + cy;                // everything that landed at limb NL and above (fits in 64 bits)
    while (v) v = rfold(x, v, c);
}

// A slice of the Fermat test to base 3. The exponent is E = N - 1 = 2^b - c - 1: its low 64 bits are ~c and every
// higher bit is 1. Bits hi-1 down to lo are done here.
extern "C" __global__ void rpart(const u64* ns, int count, u32* state, u32* work, int hi, int lo, unsigned char* pass,
                                 u64* work64, const u64* tw, const u64* twi, u64 ninv, u64 A) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    u64 n = ns[s];
    u64 c = n * n + n + A;
    u64 elow = ~c;
    V x; x.p = state + s; x.st = (size_t)count;
    V T; T.p = work + s; T.st = (size_t)count;
    W64 xw; xw.p = work64 + s; xw.st = (size_t)count;
    for (int e = hi - 1; e >= lo; e--) {
        rsqr(x, c, T, xw, tw, twi, ninv);
        u32 on = e >= 64 ? 1u : (u32)((elow >> e) & 1ULL);
        if (on) {
            u64 cy = 0;
            for (int j = 0; j < NL; j++) { u64 t = (u64)x[j] * 3u + cy; x[j] = (u32)t; cy = t >> 32; }
            while (cy) cy = rfold(x, cy, c);
        }
    }
    if (lo == 0) {                                             // x is below 2^b; it is 1 (mod N) iff x = 1 or x = N + 1 = 2^b - (c - 1)
        int one = (x[0] == 1u);
        for (int j = 1; j < NL; j++) if (x[j] != 0u) one = 0;
        u64 low = 1ULL - c;                                    // the low 64 bits of 2^b - (c - 1)
        int big = (x[0] == (u32)low && x[1] == (u32)(low >> 32));
        for (int j = 2; j < NL; j++) if (x[j] != 0xFFFFFFFFu) big = 0;
        pass[s] = (unsigned char)(one | big);
    }
}
'''

# The sieve stage beyond 10^9: square roots modulo primes of up to 63 bits.
QSIEVE = r'''
typedef unsigned int u32;
typedef unsigned long long u64;

__device__ __forceinline__ u64 mmul(u64 a, u64 b, u64 p, u64 ninv) {      // a*b/2^64 mod p, for odd p < 2^63
    u64 lo = a * b, hi = __umul64hi(a, b);
    u64 t = hi + __umul64hi(lo * ninv, p) + (lo != 0ULL);
    return t >= p ? t - p : t;
}
__device__ __forceinline__ u64 madd(u64 a, u64 b, u64 p) { u64 s = a + b; return s >= p ? s - p : s; }
__device__ __forceinline__ u64 msub(u64 a, u64 b, u64 p) { return a >= b ? a - b : a + p - b; }
__device__ u64 mpow(u64 a, u64 e, u64 p, u64 ninv, u64 one) {
    u64 r = one;
    while (e) { if (e & 1ULL) r = mmul(r, a, p, ninv); a = mmul(a, a, p, ninv); e >>= 1; }
    return r;
}
__device__ __forceinline__ u64 mhalf(u64 v, u64 p) { return (v & 1ULL) ? (v >> 1) + (p >> 1) + 1ULL : v >> 1; }

// The roots of n^2 + n + (A - 2^b) modulo the odd prime p, as plain numbers in r[0], r[1]. Returns 0 if there are none.
__device__ int qroots(u64 p, u32 b, u64 A, u64* r) {
    u64 inv = p;                                               // p*p = 1 (mod 8); each step doubles the correct bits
    for (int k = 0; k < 5; k++) inv *= 2ULL - p * inv;
    u64 ninv = 0ULL - inv;
    u64 one = (0ULL - p) % p;                                  // 2^64 mod p: the number 1 in Montgomery form
    u64 r2 = one;
    for (int k = 0; k < 64; k++) r2 = madd(r2, r2, p);         // 2^128 mod p: turns a plain number into Montgomery form
    u64 t = one;
    int k = 31; while (!((b >> k) & 1U)) k--;
    for (; k >= 0; k--) { t = mmul(t, t, p, ninv); if ((b >> k) & 1U) t = madd(t, t, p); }     // 2^b
    u64 am = mmul(A % p, r2, p, ninv);
    u64 d = msub(t, am, p);                                    // the discriminant 1 - 4(A - 2^b)
    d = madd(d, d, p); d = madd(d, d, p); d = madd(d, one, p);
    u64 s;
    if (d == 0ULL) s = 0ULL;
    else {
        u64 minus = p - one;
        if (mpow(d, (p - 1ULL) >> 1, p, ninv, one) != one) return 0;
        if ((p & 3ULL) == 3ULL) s = mpow(d, (p + 1ULL) >> 2, p, ninv, one);
        else {                                                 // Tonelli-Shanks
            u64 q = p - 1ULL; int e = 0;
            while (!(q & 1ULL)) { q >>= 1; e++; }
            u64 z = madd(one, one, p);
            while (mpow(z, (p - 1ULL) >> 1, p, ninv, one) != minus) z = madd(z, one, p);
            u64 c = mpow(z, q, p, ninv, one), x = mpow(d, (q + 1ULL) >> 1, p, ninv, one), tt = mpow(d, q, p, ninv, one);
            int m = e;
            while (tt != one) {
                int kk = 0; u64 w = tt;
                while (w != one) { w = mmul(w, w, p, ninv); kk++; }
                u64 bb = c;
                for (int j = 0; j < m - kk - 1; j++) bb = mmul(bb, bb, p, ninv);
                x = mmul(x, bb, p, ninv); c = mmul(bb, bb, p, ninv); tt = mmul(tt, c, p, ninv); m = kk;
            }
            s = x;
        }
    }
    u64 neg = s ? p - s : 0ULL;                                // n = (-1 +- s) / 2
    r[0] = mmul(mhalf(msub(s, one, p), p), 1ULL, p, ninv);
    r[1] = mmul(mhalf(msub(neg, one, p), p), 1ULL, p, ninv);
    return 2;
}

extern "C" __global__ void qroots_raw(const u64* ps, int count, u32 b, u64 A, u64* r1, u64* r2) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u64 r[2];
    if (qroots(ps[i], b, A, r)) { r1[i] = r[0]; r2[i] = r[1]; } else { r1[i] = ~0ULL; r2[i] = ~0ULL; }
}

// idx: positions of the primes in the slice (p = L + 2*idx + 1). factor[j] = p records that p divides N(n0 + j).
extern "C" __global__ void qstrike(const long long* idx, int count, u64 L, u32 b, u64 A, u64 n0, u64 W, u64* factor) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u64 p = L + 2ULL * (u64)idx[i] + 1ULL;
    u64 r[2];
    if (!qroots(p, b, A, r)) return;
    u64 j0 = n0 % p;
    for (int t = 0; t < 2; t++) {
        if (t == 1 && r[1] == r[0]) break;
        u64 j = r[t] >= j0 ? r[t] - j0 : r[t] + p - j0;
        for (; j < W; j += p) factor[j] = p;
    }
}
'''
_q = None


def qkernels():
    global _q
    if _q is None:
        mod = cp.RawModule(code=QSIEVE)
        _q = {k: mod.get_function(k) for k in ("qroots_raw", "qstrike")}
    return _q


def source(nl, radix):
    code, opts = gn.source(nl, radix)
    device = code.split('extern "C"')[0]                       # the transform's device functions (they define the types)
    return device + ROOF, opts


class RoofNTT(gpn.ProvenNTT):
    """The roof formula with transform squaring. sieved=True draws candidates from the list `prepare` saved."""

    def __init__(self, nl, depth=10 ** 9, seed=0, radix=None, launch=0.4, sieved=False):
        assert nl >= 20
        self.radix = radix or gpn.RADIX
        self.nl, self.b = nl, 32 * nl
        self.A, self.dodges_to = gu.pick_a(self.b, random.Random(seed))    # the same rule and the same A as gpu_under.py
        self.k_part = self.make_kernels(nl)
        k_roots, self.k_strike = gd.kernels()
        self.d_primes = cp.asarray(gd.primes_upto(depth))
        n = len(self.d_primes)
        self.d_q1, self.d_q2 = cp.empty(n, cp.uint32), cp.empty(n, cp.uint32)
        k_roots(*gu.grid(n, 256), (self.d_primes, np.int32(n), np.uint64(self.A), np.uint32(self.b), self.d_q1, self.d_q2))
        self.m0, self.block, self.launch, self.slice, self.tpb = 1, 1 << 20, launch, 1, pb.TPB
        self.checkpoint = os.path.join(OUT, f"checkpoint_roof_{nl}.npz")
        self.deep, self.depth = None, depth
        if sieved:
            z = np.load(sieved_path(nl))
            assert int(z["A"]) == self.A
            self.deep, self.depth = z["ns"], int(z["depth"])

    def make_kernels(self, nl):
        code, opts = source(nl, self.radix)
        self.lg = gn.params(nl)[0]
        self.tw, self.twi, self.ninv = gn.tables(self.lg)
        return cp.RawModule(code=code, options=opts).get_function("rpart")

    def work_limbs(self):
        return 2 * self.nl + 16                                # the double-length square

    def extra_args(self, n):
        return super().extra_args(n) + (np.uint64(self.A),)

    def first_bit(self):
        return self.b - 1                                      # E = N - 1 has b bits; the leading one is the starting 3

    def c(self, n):
        return n * n + n + self.A

    def value(self, n):
        return (1 << self.b) - self.c(n)

    def candidates(self, s):
        assert self.m0 + s < N_LIMIT
        alive = cp.ones(s, cp.uint8)
        n = len(self.d_primes)
        self.k_strike(*gu.grid(n, 256), (self.d_primes, self.d_q1, self.d_q2, np.int32(n), np.uint64(self.m0), np.uint32(s), alive))
        return cp.nonzero(alive)[0].astype(cp.uint64) + np.uint64(self.m0)

    def next_batch(self, want):
        if self.deep is None:
            return super().next_batch(want)
        pos = int(np.searchsorted(self.deep, np.uint64(self.m0)))      # m0 is saved in checkpoints, so a resumed hunt carries on
        assert pos + want <= len(self.deep), "the sieved list is used up: run `prepare` with a larger window"
        ns = cp.asarray(self.deep[pos:pos + want])
        self.m0 = int(ns[-1]) + 1
        return ns


def sieved_path(nl):
    return os.path.join(OUT, f"roof_sieved_{nl}.npz")


def deepen(f, n0, W, lo, hi, progress=None, slices=None):
    """For every n in [n0, n0 + W): a prime of (lo, hi] that divides N(n), or 0. Returns (factor array, primes used, seconds).
    slices: another prime maker with the interface of gpu_trillion.Slices (round 28: gpu_wheel.WheelSlices)."""
    factor = cp.zeros(W, cp.uint64)
    k = qkernels()["qstrike"]
    sl = slices or gt.Slices(hi)
    count, t0 = 0, time.perf_counter()
    for L, idx in sl.run(lo, hi):
        m = len(idx)
        count += m
        k(*gu.grid(m, 128), (idx, np.int32(m), np.uint64(L), np.uint32(f.b), np.uint64(f.A), np.uint64(n0), np.uint64(W), factor))
        gt.sync()
        if progress and time.perf_counter() - progress[0] > progress[1]:
            progress[0] = time.perf_counter()
            print(f"      at {L:.4e}  ({(L - lo) / (hi - lo):.1%}, {time.perf_counter() - t0:,.0f}s)", flush=True)
    return factor, count, time.perf_counter() - t0


def prepare(nl, depth=10 ** 12, want=20000):
    """Sieve the first `want` survivors of the sieve to 10^9 on to `depth`; check every strike; save the survivors."""
    f = RoofNTT(nl)
    digits = len(str(f.value(1)))
    ns = cp.asnumpy(f.next_batch(want))
    n0, W = int(ns[0]), int(ns[-1]) - int(ns[0]) + 1
    print(f"{digits:,} digits: {want:,} candidates sieved to 10^9 (n from {n0:,} to {int(ns[-1]):,}); sieving on to {depth:.0e}", flush=True)
    factor, primes, secs = deepen(f, n0, W, 10 ** 9, depth, progress=[time.perf_counter(), 60])
    hit = cp.asnumpy(factor)[(ns - np.uint64(n0)).astype(np.int64)]
    struck = np.nonzero(hit)[0]
    bad = 0
    for i in struck.tolist():                                  # every strike must be a true divisor
        p, n = int(hit[i]), int(ns[i])
        bad += (pow(2, f.b, p) - f.c(n)) % p != 0
    share = len(struck) / want
    predicted = 1 - math.log(10 ** 9) / math.log(depth)
    keep = ns[hit == 0]
    np.savez(sieved_path(nl), ns=keep, depth=depth, A=np.uint64(f.A), struck=len(struck), window=want)
    res = {"limbs": nl, "digits": digits, "depth": depth, "window": want, "primes_used": int(primes), "seconds": secs, "struck": int(len(struck)),
           "strikes_with_a_wrong_factor": int(bad), "share_removed": share, "predicted_share": predicted, "left": int(len(keep))}
    print(f"   {primes:,} primes in {secs:,.0f}s; {len(struck):,} candidates struck ({share:.2%}; predicted {predicted:.2%}); "
          f"wrong factors: {bad}; {len(keep):,} candidates left", flush=True)
    return res, ns, hit, f


def gmp_fermat3(args):
    import gmpy2
    b, c = args
    n = (gmpy2.mpz(1) << b) - c
    return gmpy2.powmod(3, n - 1, n) == 1


def pari_fermat3(args):
    b, c = args
    from cypari import pari
    pari.allocatemem(10 ** 9, silent=True)
    return bool(pari(f"my(n = 2^{b} - {c}); Mod(3, n)^(n - 1) == 1"))


def pari_bpsw(args):
    b, c = args
    from cypari import pari
    pari.allocatemem(2 * 10 ** 9, silent=True)
    return bool(pari(f"ispseudoprime(2^{b} - {c})"))


def record(key, value):
    path = os.path.join(OUT, "gpu_roof_ntt.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    with open(path, "w") as fh:
        json.dump(d, fh, indent=2)


def selftest():
    ok, res = True, {}
    # (i) 309 digits: the same verdicts as the round 12 program on unsieved n
    old, new = gu.Under(32, bound=0), RoofNTT(32, depth=10 ** 5)
    assert old.a == new.A
    ns = cp.arange(1, 20001, dtype=cp.uint64)
    a = cp.asnumpy(old.fermat(ns)).astype(bool)
    b = cp.asnumpy(new.test(ns)).astype(bool)
    bad = int((a != b).sum())
    ok &= bad == 0 and a.sum() > 0
    res["309_digits"] = {"candidates": 20000, "differ": bad, "primes": int(a.sum())}
    print(f"35A(i)   309 digits: against the round 12 program on 20,000 values of n: {bad} differ ({int(a.sum())} primes)", flush=True)
    del old, new
    cp.get_default_memory_pool().free_all_blocks()
    # (ii) 2,004 digits: PARI's Fermat test on 2,000 sieved candidates
    f = RoofNTT(208)
    ns = f.next_batch(2000)
    got = cp.asnumpy(f.test(ns)).astype(bool)
    with Pool(10) as pool:
        ref = np.array(pool.map(pari_fermat3, [(f.b, f.c(int(n))) for n in cp.asnumpy(ns).tolist()], chunksize=10))
    bad = int((got != ref).sum())
    ok &= bad == 0 and ref.sum() > 0
    res["2004_digits"] = {"candidates": 2000, "differ": bad, "primes": int(ref.sum())}
    print(f"35A(ii)  2,004 digits: against PARI on 2,000 sieved candidates: {bad} differ ({int(ref.sum())} primes)", flush=True)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    # (iii) 10,019 digits: the nine probable primes of round 17
    known = json.load(open(os.path.join(OUT, "gpu_kara_find1040.json")))
    f = RoofNTT(1040)
    assert f.A == int(known["a"])
    ns = f.next_batch(4096)
    t0 = time.perf_counter()
    got = cp.asnumpy(f.test(ns)).astype(bool)
    secs = time.perf_counter() - t0
    found = sorted(f.c(int(n)) for n in cp.asnumpy(ns)[got].tolist())
    want = sorted(int(c) for c in known["c_values"])
    same = found == want
    ok &= same
    res["10019_digits"] = {"candidates": 4096, "seconds": secs, "tests_per_second": 4096 / secs, "found": len(found), "same_as_round_17": same}
    print(f"35A(iii) 10,019 digits: 4,096 candidates in {secs:.0f}s ({4096 / secs:.1f} tests/s): {len(found)} probable primes; "
          f"the same nine as round 17: {same}", flush=True)
    res["35A"] = bool(ok)
    record("selftest", res)
    print("35A", "PASS" if ok else "FAIL")
    return ok


def crosscheck():
    """35A(iii'): at 10,019 digits, the same verdicts as the round 17 Karatsuba program on the same candidates."""
    import gpu_kara as gk
    known = json.load(open(os.path.join(OUT, "gpu_kara_find1040.json")))
    f = RoofNTT(1040)
    ns = f.next_batch(4096)
    new = cp.asnumpy(f.test(ns)).astype(bool)
    kn = []
    for c in known["c_values"]:
        n = (math.isqrt(1 + 4 * (int(c) - f.A)) - 1) // 2
        assert f.c(n) == int(c)
        kn.append(n)
    nine = cp.asnumpy(f.test(cp.asarray(np.array(kn, np.uint64)))).astype(bool)
    b, cs = f.b, [f.c(int(n)) for n in cp.asnumpy(ns)[new].tolist()]
    ns_host = cp.asnumpy(ns)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    old = gk.make(gk.DeepBig, 1040, 10 ** 9)
    ref = cp.asnumpy(old.fermat(cp.asarray(ns_host))).astype(bool)
    differ = int((new != ref).sum())
    with Pool(8) as pool:
        pari = pool.map(pari_fermat3, [(b, c) for c in cs])
    ok = differ == 0 and bool(nine.all()) and all(pari)
    res = {"candidates": 4096, "verdicts_differ_from_round_17_program": differ, "primes_new": int(new.sum()), "primes_round_17_program": int(ref.sum()),
           "round_17_primes_passing": int(nine.sum()), "found_confirmed_by_pari": int(sum(pari)), "found": [str(c) for c in cs], "35A_iii_prime": bool(ok)}
    record("crosscheck", res)
    print(f"35A(iii') 10,019 digits, the same 4,096 candidates: verdicts differ on {differ}; primes {int(new.sum())} (new) and {int(ref.sum())} (round 17 program); "
          f"round 17's nine pass: {int(nine.sum())} of 9; PARI confirms {sum(pari)} of {len(cs)} found -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def rate(nl, batch=8192, seconds=90.0):
    f = RoofNTT(nl)
    ns = f.next_batch(batch)
    f.test(ns, stop_after=20.0)                                # warm up: compile, settle the slice length
    done, secs = f.test(ns, stop_after=seconds)
    per = secs / done
    tests = batch / (per * f.b)
    digits = len(str(f.value(1)))
    row = {"limbs": nl, "digits": digits, "batch": batch, "seconds_per_squaring_step": per, "tests_per_second": tests, "hours_per_batch": batch / tests / 3600}
    for depth in (10 ** 9, 10 ** 12):
        chance = 1.781 * math.log(depth) / (f.b * math.log(2))
        row[f"expected_minutes_per_prime_sieved_to_1e{len(str(depth)) - 1}"] = 1 / (chance * tests) / 60
    print(f"35B  {digits:,} digits, {batch:,} at once: {per * 1e3:.1f} ms per squaring step -> {tests:.4f} tests/s; a batch takes "
          f"{row['hours_per_batch'] * 60:.0f} minutes; expected minutes per prime {row['expected_minutes_per_prime_sieved_to_1e9']:.1f} "
          f"(sieve to 10^9), {row['expected_minutes_per_prime_sieved_to_1e12']:.1f} (to 10^12)", flush=True)
    path = os.path.join(OUT, "gpu_roof_ntt.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    rows = [r for r in d.get("rate", []) if (r["limbs"], r["batch"]) != (nl, batch)] + [row]
    record("rate", rows)
    return row


def sievetest():
    ok, res = True, {}
    # (i) a short stretch of primes just above 10^9, a window of 2^24 values of n: the same strikes as Python
    f = RoofNTT(1040, depth=10 ** 5)
    lo, hi, W = 10 ** 9, 10 ** 9 + 4 * 10 ** 6, 1 << 24
    factor, count, _ = deepen(f, 1, W, lo, hi)
    gpu = set(np.nonzero(cp.asnumpy(factor))[0].tolist())
    mark = np.ones((hi - lo) // 2, bool)                       # the odd numbers lo + 1, lo + 3, ...
    for p in gd.primes_upto(10 ** 5).tolist():
        start = (-(lo + 1) * pow(2, -1, p)) % p                # the first j with lo + 1 + 2j divisible by p
        mark[start::p] = False
    primes = (lo + 1 + 2 * np.nonzero(mark)[0]).tolist()
    cpu, shift = set(), None
    for p in primes:
        am = (f.A - pow(2, f.b, p)) % p
        r = pt.sqrt_mod((1 - 4 * am) % p, p)
        if r is None:
            continue
        half = (p + 1) // 2
        for root in {(-1 + r) * half % p, (-1 - r) * half % p}:
            j = (root - 1) % p                                 # the window starts at n = 1
            while j < W:
                cpu.add(j)
                j += p
    same = gpu == cpu and count == len(primes)
    ok &= same
    res["stretch"] = {"primes": len(primes), "primes_made_by_gpu": int(count), "struck_by_gpu": len(gpu), "struck_by_python": len(cpu), "identical": same}
    print(f"35C(i)   {len(primes):,} primes just above 10^9 (the GPU made {count:,}), 2^24 values of n: GPU struck {len(gpu):,}, "
          f"Python {len(cpu):,}; identical: {same}", flush=True)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    # (ii) to (iv) at 10,019 digits
    r, ns, hit, f = prepare(1040)
    known = json.load(open(os.path.join(OUT, "gpu_kara_find1040.json")))
    lost = [c for c in known["c_values"] if any(f.c(int(n)) == int(c) and h for n, h in zip(ns.tolist(), hit.tolist()))]
    seen = sum(any(f.c(int(n)) == int(c) for n in ns.tolist()) for c in known["c_values"])
    good = r["strikes_with_a_wrong_factor"] == 0 and abs(r["share_removed"] - r["predicted_share"]) <= 0.02 and not lost and seen == 9
    ok &= good
    r.update({"known_primes_in_window": seen, "known_primes_lost": lost})
    res["10019_digits"] = r
    print(f"35C(ii-iv) 10,019 digits: wrong factors {r['strikes_with_a_wrong_factor']}; removed {r['share_removed']:.2%} (predicted "
          f"{r['predicted_share']:.2%}); known primes in the window {seen}, lost {len(lost)}", flush=True)
    res["35C_so_far"] = bool(ok)
    record("sievetest", res)
    print("35C (parts i to iv at 10,019 digits)", "PASS" if ok else "FAIL")
    return ok


def hunt(nl, batches=1, batch=8192):
    f = RoofNTT(nl, sieved=True)
    digits = len(str(f.value(1)))
    out_path = os.path.join(OUT, f"gpu_roof_ntt{nl}.json")
    found, tested, t0 = [], 0, time.perf_counter()
    for _ in range(batches):
        if os.path.exists(f.checkpoint):                       # pick up an interrupted batch
            ck = np.load(f.checkpoint)
            ns, state, hi = cp.asarray(ck["ms"]), cp.asarray(ck["state"]), int(ck["hi"])
            f.m0 = int(ck["m0"])
            print(f"resuming a batch of {len(ns):,} candidates at {1 - hi / f.b:.1%}", flush=True)
            flags = f.test(ns, progress=[time.perf_counter(), 300], state=state, hi=hi, save_every=300)
        else:
            ns = f.next_batch(batch)
            flags = f.test(ns, progress=[time.perf_counter(), 300], save_every=300)
        if os.path.exists(f.checkpoint):
            os.remove(f.checkpoint)
        flags = cp.asnumpy(flags).astype(bool)
        tested += len(ns)
        for n in cp.asnumpy(ns)[flags].tolist():
            found.append(int(n))
            print(f"GPU: 2^{f.b} - {f.c(int(n))} passes ({digits:,} digits; n = {int(n)})", flush=True)
        print(f"     batch done: {tested:,} tested, {len(found)} found, {(time.perf_counter() - t0) / 60:.1f} minutes", flush=True)
    secs = time.perf_counter() - t0
    res = {"bits": f.b, "digits": digits, "A": str(f.A), "sieved_to": f.depth, "tested": tested, "seconds": secs, "tests_per_second": tested / secs,
           "found_by_gpu": len(found), "primes": []}
    del f
    cp.get_default_memory_pool().free_all_blocks()
    b, A = res["bits"], int(res["A"])
    for n in found:                                            # confirmed twice on the CPU; these remain PROBABLE primes
        c = n * n + n + A
        t1 = time.perf_counter()
        g = bool(gmp_fermat3((b, c)))
        p = bool(pari_bpsw((b, c)))
        res["primes"].append({"n": str(n), "c": str(c), "form": f"2^{b} - {c}", "gmp_fermat_base_3": g, "pari_bpsw": p, "confirmed": g and p})
        print(f"CPU: 2^{b} - {c}: GMP Fermat base 3: {g}; PARI BPSW: {p} ({time.perf_counter() - t1:.0f}s)", flush=True)
        with open(out_path, "w") as fh:
            json.dump(res, fh, indent=2)
    res["confirmed"] = sum(x["confirmed"] for x in res["primes"])
    res["35D"] = res["confirmed"] >= 1
    with open(out_path, "w") as fh:
        json.dump(res, fh, indent=2)
    print(f"{tested:,} candidates of {digits:,} digits in {secs / 60:.1f} minutes ({tested / secs:.3f} tests/s): {len(found)} passed on the GPU, "
          f"{res['confirmed']} confirmed on the CPU -> 35D {'PASS' if res['35D'] else 'FAIL'}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    arg = lambda i, d, t=int: t(sys.argv[i]) if len(sys.argv) > i else d
    if cmd == "selftest":
        selftest()
    elif cmd == "crosscheck":
        crosscheck()
    elif cmd == "rate":
        rate(arg(2, 3136), arg(3, 8192), arg(4, 90.0, float))
    elif cmd == "sievetest":
        sievetest()
    elif cmd == "prepare":
        r = prepare(arg(2, 3136), int(arg(3, 1e12, float)), arg(4, 20000))[0]
        record(f"prepare_{r['limbs']}", r)
    elif cmd == "hunt":
        hunt(arg(2, 3136), arg(3, 1), arg(4, 8192))
