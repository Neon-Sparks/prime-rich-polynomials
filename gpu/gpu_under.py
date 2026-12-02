"""Round 12: the roof formula, N(n) = 2^b - (n^2 + n + A), on the GPU.

b = 32*NL, so N is NL limbs of all-ones with c = n^2 + n + A (below 2^63) taken off the bottom.
Arithmetic mod N: numbers are kept below R = 2^b; a product is folded with R = c (mod N), which
costs two multiplications per limb. Squaring works out each cross product once.
Test: base-3 Fermat. Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_under.py selftest
  python gpu/gpu_under.py bench [SECONDS]
  python gpu/gpu_under.py titanic [SECONDS]    round 15: 1,002 digits, with proofs of 50 sample primes (about 25 minutes)
  python gpu/gpu_under.py find DIGITS [COUNT]
"""
import json
import math
import os
import random
import sys
import time
import warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore", message="CUDA path could not be detected")
import cupy as cp  # noqa: E402

import _paths  # noqa: E402
import primetool as pt  # noqa: E402

OUT = pt.OUT
N_MAX = 1 << 31            # n stays below this so that c = n^2 + n + A stays below 2^63
A_BITS = 61

KERNEL = r'''
typedef unsigned int u32;
typedef unsigned long long u64;

// x += v * c, where v < 2^64 and c < 2^63; any carry out of the top wraps round as another +c
__device__ void add_small(u32* x, u64 v, u64 c) {
    while (v) {
        u64 lo = v * c, hi = __umul64hi(v, c);
        u32 w[4] = {(u32)lo, (u32)(lo >> 32), (u32)hi, (u32)(hi >> 32)};
        u64 carry = 0;
        for (int j = 0; j < NL; j++) {
            u64 s = (u64)x[j] + (j < 4 ? w[j] : 0u) + carry;
            x[j] = (u32)s;
            carry = s >> 32;
        }
        v = carry;                                   // 2^b = c (mod N)
    }
}

#if defined(COMBA)
// Squaring shortcut, column by column: each cross product once, each limb of the product written once.
__device__ void usqr(u32* x, u32 c0, u32 c1, u64 c) {
    u32 T[2 * NL];
    u64 lo = 0; u32 hi = 0;                                         // 96-bit running column sum
    for (int k = 0; k < 2 * NL - 1; k++) {
        int i0 = k < NL ? 0 : k - NL + 1;
        u64 clo = 0; u32 chi = 0;
        for (int i = i0; 2 * i < k; i++) { u64 p = (u64)x[i] * x[k - i]; clo += p; chi += (clo < p); }
        chi = (chi << 1) | (u32)(clo >> 63); clo <<= 1;             // cross products count twice
        if (!(k & 1)) { u64 p = (u64)x[k / 2] * x[k / 2]; clo += p; chi += (clo < p); }
        lo += clo; hi += chi + (lo < clo);
        T[k] = (u32)lo;
        lo = (lo >> 32) | ((u64)hi << 32); hi = 0;
    }
    T[2 * NL - 1] = (u32)lo;
    u64 k0 = 0, k1 = 0; u32 prev = 0;                               // fold: low half + high half * c
    for (int j = 0; j < NL; j++) {
        u32 h = T[NL + j];
        u64 t = (u64)h * c0 + T[j] + k0; k0 = t >> 32;
        u64 t2 = (u64)prev * c1 + (u32)t + k1; k1 = t2 >> 32;
        x[j] = (u32)t2;
        prev = h;
    }
    add_small(x, (u64)prev * c1 + k0 + k1, c);
}
#elif NL > 16
// Large sizes: multiply one row at a time from the top and fold the overflow straight away, so the
// working array is NL + 2 limbs. (The product-then-fold version below is much slower on the GPU here.)
__device__ void usqr(u32* x, u32 c0, u32 c1, u64 c) {
    u32 t[NL + 2];
    for (int j = 0; j < NL + 2; j++) t[j] = 0;
    for (int i = NL - 1; i >= 0; i--) {
        for (int j = NL + 1; j > 0; j--) t[j] = t[j - 1];           // times 2^32
        t[0] = 0;
        u64 cy = 0; u32 xi = x[i];
        for (int j = 0; j < NL; j++) { u64 s = (u64)x[j] * xi + t[j] + cy; t[j] = (u32)s; cy = s >> 32; }
        u64 s = (u64)t[NL] + cy; t[NL] = (u32)s; t[NL + 1] += (u32)(s >> 32);
        u64 over = ((u64)t[NL + 1] << 32) | t[NL];                  // the part above 2^b; 2^b = c (mod N)
        t[NL] = 0; t[NL + 1] = 0;
        u64 lo = over * c, hi = __umul64hi(over, c);
        u32 w[4] = {(u32)lo, (u32)(lo >> 32), (u32)hi, (u32)(hi >> 32)};
        cy = 0;
        for (int j = 0; j < 4; j++) { s = (u64)t[j] + w[j] + cy; t[j] = (u32)s; cy = s >> 32; }
        for (int j = 4; cy && j < NL; j++) { s = (u64)t[j] + cy; t[j] = (u32)s; cy = s >> 32; }   // carries rarely run far
        t[NL] = (u32)cy;
    }
    for (int j = 0; j < NL; j++) x[j] = t[j];
    add_small(x, (u64)t[NL], c);
}
#else
// x = x*x mod N, kept below 2^b
__device__ void usqr(u32* x, u32 c0, u32 c1, u64 c) {
    u32 T[2 * NL];
    for (int j = 0; j < 2 * NL; j++) T[j] = 0;
    for (int i = 0; i < NL; i++) {                   // cross products, once each
        u64 cy = 0; u32 xi = x[i];
        for (int j = i + 1; j < NL; j++) { u64 s = (u64)x[j] * xi + T[i + j] + cy; T[i + j] = (u32)s; cy = s >> 32; }
        T[i + NL] = (u32)cy;
    }
    u32 top = 0;                                     // double them
    for (int j = 0; j < 2 * NL; j++) { u32 v = T[j]; T[j] = (v << 1) | top; top = v >> 31; }
    u64 cy = 0;                                      // add the squares
    for (int i = 0; i < NL; i++) {
        u64 s = (u64)x[i] * x[i] + T[2 * i] + cy; T[2 * i] = (u32)s;
        u64 s2 = (s >> 32) + T[2 * i + 1]; T[2 * i + 1] = (u32)s2; cy = s2 >> 32;
    }
    // fold: low half + high half * c, in one pass
    u64 k0 = 0, k1 = 0; u32 prev = 0;
    for (int j = 0; j < NL; j++) {
        u32 h = T[NL + j];
        u64 t = (u64)h * c0 + T[j] + k0; k0 = t >> 32;
        u64 t2 = (u64)prev * c1 + (u32)t + k1; k1 = t2 >> 32;
        x[j] = (u32)t2;
        prev = h;
    }
    u64 over = (u64)prev * c1 + k0 + k1;             // what spilled past 2^b
    add_small(x, over, c);
}
#endif

// 1 if 3^(N-1) = 1 (mod N) for N = 2^(32*NL) - (n^2 + n + A)
extern "C" __global__ void ufermat(const u64* ns, u64 A, int n, unsigned char* pass) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    u64 m = ns[s];
    u64 c = m * m + m + A;
    u32 c0 = (u32)c, c1 = (u32)(c >> 32);
    u64 elow = 0ULL - c - 1ULL;                      // low 64 bits of N - 1; every higher bit is 1
    u32 x[NL];
    for (int j = 0; j < NL; j++) x[j] = 0;
    x[0] = 3;
    for (int b = 32 * NL - 2; b >= 0; b--) {
        usqr(x, c0, c1, c);
        u32 bit = (b >= 64) ? 1u : (u32)((elow >> b) & 1ULL);
        if (bit) {                                   // times 3
            u64 cy = 0;
            for (int j = 0; j < NL; j++) { u64 t = (u64)x[j] * 3u + cy; x[j] = (u32)t; cy = t >> 32; }
            add_small(x, cy, c);
        }
    }
    // x = 1 (mod N) with x < 2^b means x is 1 or N + 1
    u64 n1 = 0ULL - c + 1ULL;                        // low 64 bits of N + 1
    int is_one = (x[0] == 1u && x[1] == 0u), is_n1 = (x[0] == (u32)n1 && x[1] == (u32)(n1 >> 32));
    for (int j = 2; j < NL; j++) { if (x[j] != 0u) is_one = 0; if (x[j] != 0xFFFFFFFFu) is_n1 = 0; }
    pass[s] = (unsigned char)(is_one | is_n1);
}

extern "C" __global__ void usieve(const u32* ps, const u32* n0p, const u32* r1, const u32* r2,
        int nsp, int n, unsigned char* alive) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    for (int k = 0; k < nsp; k++) {
        u32 a = (n0p[k] + (u32)s) % ps[k];
        if (a == r1[k] || a == r2[k]) { alive[s] = 0; return; }
    }
    alive[s] = 1;
}
'''
_mods = {}


COMBA_FROM = 72                                               # limbs (about 690 digits)


def kernels(nl, comba=False):
    if (nl, comba) not in _mods:
        mod = cp.RawModule(code=KERNEL, options=(f"-DNL={nl}",) + (("-DCOMBA",) if comba else ()))
        _mods[(nl, comba)] = (mod.get_function("ufermat"), mod.get_function("usieve"))
    return _mods[(nl, comba)]


def grid(total, block=128):
    return ((int(total) + block - 1) // block,), (block,)


def pick_a(b, rng):
    """A below 2^61 such that 2^b - (n^2+n+A) is never divisible by any prime up to 47."""
    a0, mod, last = 0, 1, 2
    for p in pt.PRIMES.tolist():
        if mod * p >= 1 << (A_BITS - 3):
            break
        shift = pow(2, b, p)
        ok = [a for a in range(p) if all((n * n + n + a - shift) % p for n in range(p))]
        r = rng.choice(ok)
        a0 += mod * ((r - a0) * pow(mod, -1, p) % p)
        mod *= p
        last = p
    return a0 + mod * rng.randrange(1, 8), last


class Under:
    def __init__(self, nl, bound=10 ** 4, seed=0, comba=None):
        # comba=None picks the squaring method by size: measured in round 15, the column-wise shortcut is
        # slower than the row method up to 64 limbs (0.56x to 0.99x) and faster from 80 limbs (1.18x; 3.0x at 104).
        comba = nl >= COMBA_FROM if comba is None else comba
        self.nl, self.b, self.bound, self.comba = nl, 32 * nl, bound, comba
        self.launch = 0.75 if nl >= COMBA_FROM else 0.3       # seconds per GPU launch; big numbers need bigger launches
        self.k_fermat, self.k_sieve = kernels(nl, comba)
        self.rng = random.Random(seed)
        self.chunk = 4096
        self.limit = 1 << 62                                  # run(pace=...) lowers this to keep steps short
        self.pr = pt.PRIMES[(pt.PRIMES > 2) & (pt.PRIMES < bound)] if bound else np.zeros(0, np.int64)
        self.new_a()

    def new_a(self):
        self.a, self.dodges_to = pick_a(self.b, self.rng)
        ps, r1, r2 = [], [], []
        for p in self.pr.tolist():
            am = (self.a - pow(2, self.b, p)) % p             # n^2 + n + (A - 2^b) = 0 (mod p)
            r = pt.sqrt_mod(1 - 4 * am, p)
            if r is not None:
                half = (p + 1) // 2
                ps.append(p)
                r1.append((-1 + r) * half % p)
                r2.append((-1 - r) * half % p)
        self.ps = np.array(ps, np.uint64)
        self.d_ps = cp.asarray(self.ps.astype(np.uint32))
        self.d_r1, self.d_r2 = cp.asarray(np.array(r1, np.uint32)), cp.asarray(np.array(r2, np.uint32))
        self.cap = int(min(1 << 24, max(1 << 14, 8e9 / max(len(ps), 1))))
        self.batch = min(self.cap, self.limit)
        self.n0 = 1

    def value(self, n, a=None):
        a = self.a if a is None else a
        return (1 << self.b) - (n * n + n + a)

    def fermat(self, ns):
        out = cp.zeros(len(ns), cp.uint8)
        lo = 0
        while lo < len(ns):
            part = ns[lo:lo + self.chunk]
            t0 = time.perf_counter()
            self.k_fermat(*grid(len(part)), (part, np.uint64(self.a), np.int32(len(part)), out[lo:lo + len(part)]))
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            lo += len(part)
            if len(part) == self.chunk:
                self.chunk = int(min(1 << 22, max(1024, self.chunk * self.launch / max(dt, 1e-4))))
        return out

    def candidates(self, s):
        """The values of n in [n0, n0 + s) that survive the sieve (all of them when there is no sieve)."""
        if len(self.ps):
            alive = cp.empty(s, cp.uint8)
            n0p = cp.asarray((np.uint64(self.n0) % self.ps).astype(np.uint32))
            self.k_sieve(*grid(s), (self.d_ps, n0p, self.d_r1, self.d_r2, np.int32(len(self.ps)), np.int32(s), alive))
            return cp.nonzero(alive)[0].astype(cp.uint64) + np.uint64(self.n0)
        return cp.arange(self.n0, self.n0 + s, dtype=cp.uint64)

    def step(self):
        s = self.batch
        if self.n0 + s >= N_MAX:
            self.new_a()
            s = self.batch
        ns = self.candidates(s)
        a = self.a
        self.n0 += s
        flags = self.fermat(ns)
        return [self.value(int(x), a) for x in cp.asnumpy(ns[flags == 1][:400]).tolist()], int((flags == 1).sum()), len(ns)

    def run(self, seconds, pace=None):
        """Run for about `seconds`. With pace, batches are sized so one step takes about `pace` seconds
        (needed at large sizes, where a full batch would take minutes)."""
        if pace:
            self.limit = self.batch = min(self.batch, 1 << 14)
        t0 = time.perf_counter()
        primes = tests = 0
        sample = []
        while time.perf_counter() - t0 < seconds:
            t1 = time.perf_counter()
            hits, count, n = self.step()
            if pace:
                grow = min(4.0, pace / max(time.perf_counter() - t1, 1e-3))
                self.limit = int(min(1 << 24, max(1 << 12, self.batch * grow)))
                self.batch = min(self.cap, self.limit)
            primes += count
            tests += n
            if len(sample) < 300:
                sample += hits[:300 - len(sample)]
        secs = time.perf_counter() - t0
        return {"primes": primes, "tests": tests, "seconds": secs, "primes_per_second": primes / secs,
                "tests_per_second": tests / secs, "bound": self.bound, "digits": len(str(self.value(1))),
                "sample": sample}


def py_fermat3(v):
    return pow(3, v - 1, v) == 1


def pari_proof(v):
    from cypari import pari
    pari.allocatemem(10 ** 9, silent=True)
    return bool(pari(f"isprime({v})"))


def selftest(samples=20000):
    ok = True
    for nl in (8, 12, 32):
        f = Under(nl, bound=0)
        got = cp.asnumpy(f.fermat(cp.arange(1, samples + 1, dtype=cp.uint64))).astype(bool)
        with Pool() as pool:
            ref = np.array(pool.map(py_fermat3, [f.value(n) for n in range(1, samples + 1)], chunksize=200))
        bad = int((got != ref).sum())
        h = Under(nl, bound=10 ** 4, seed=0)                  # same seed, so the same A as f
        h.batch = 20000
        sieved, _, _ = h.step()
        plain = [f.value(i + 1) for i, v in enumerate(ref.tolist()) if v]
        same = h.a == f.a and sieved == plain[:400]
        good = bad == 0 and same
        ok &= good
        print(f"{len(str(f.value(1)))} digits ({32 * nl}-bit): {samples - bad:,} of {samples:,} verdicts agree with "
              f"Python ({int(ref.sum()):,} passed); formula dodges primes to {f.dodges_to}; sieved = unsieved: {same} "
              f"-> {'ok' if good else 'MISMATCH'}", flush=True)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def bench(seconds=8.0):
    from gpu_factory import Factory, bpsw, tuned
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for nl in (8, 11, 19, 32):
        best = None
        for bound in (0, 10 ** 3, 10 ** 4, 10 ** 5):
            r = Under(nl, bound).run(2.5)
            if best is None or r["primes_per_second"] > best["primes_per_second"]:
                best = r
        r = Under(nl, best["bound"]).run(seconds)
        bad = bpsw(r["sample"])
        a, _ = pt.quick_quadratic(r["digits"])
        q = tuned(lambda b: Factory(a, b), (0, 10 ** 3, 10 ** 4, 10 ** 5), seconds)
        row = {"digits": r["digits"], "roof_primes_per_second": r["primes_per_second"],
               "roof_tests_per_second": r["tests_per_second"], "roof_sieve_to": r["bound"],
               "gpu_2d_primes_per_second": q["primes_per_second"], "gpu_2d_tests_per_second": q["tests_per_second"],
               "gpu_2d_sieve_to": q["bound"], "ratio": r["primes_per_second"] / q["primes_per_second"],
               "tests_ratio": r["tests_per_second"] / q["tests_per_second"],
               "bpsw_checked": len(r["sample"]), "bpsw_failed": bad + q["bpsw_failed"]}
        rows.append(row)
        print(f"{r['digits']:>3} digits: roof {r['primes_per_second']:>12,.0f} primes/s (sieve to {r['bound']:,}, "
              f"{r['tests_per_second']:,.0f} tests/s) | 2D on GPU {q['primes_per_second']:>12,.0f} primes/s "
              f"({q['tests_per_second']:,.0f} tests/s) | {row['ratio']:.2f}x | sample check failures "
              f"{row['bpsw_failed']} of {len(r['sample']) + 300}", flush=True)
    ok = all(r["ratio"] >= 1.5 for r in rows if r["digits"] >= 100) and all(r["bpsw_failed"] == 0 for r in rows)
    with open(os.path.join(OUT, "gpu_under.json"), "w") as fh:
        json.dump({"rows": rows, "18B": bool(ok)}, fh, indent=2)
    print(f"18B  roof formula at least 1.5 times 2D on the GPU at every size from 100 digits up  -> "
          f"{'PASS' if ok else 'FAIL'}")


def titanic(seconds=10.0):
    """Round 15, test 22: the roof formula at 1,002 digits, and the squaring shortcut."""
    from cypari import pari
    out = {}
    nl = 104                                                  # 3,328 bits = 1,002 digits
    f = Under(nl, bound=0)
    n = 2000
    got = cp.asnumpy(f.fermat(cp.arange(1, n + 1, dtype=cp.uint64))).astype(bool)
    with Pool() as pool:
        ref = np.array(pool.map(py_fermat3, [f.value(i) for i in range(1, n + 1)], chunksize=20))
    bad = int((got != ref).sum())
    print(f"22A  {len(str(f.value(1)))} digits: {n - bad:,} of {n:,} verdicts agree with Python "
          f"({int(ref.sum())} passed) -> {'ok' if bad == 0 else 'MISMATCH'}", flush=True)
    out["22A"] = {"digits": len(str(f.value(1))), "checked": n, "mismatches": bad, "passed": int(ref.sum())}
    g = Under(nl, 10 ** 5)                                    # added check: sieved candidates, so more of them are prime
    ns = g.candidates(1 << 15)[:3000]
    got = cp.asnumpy(g.fermat(ns)).astype(bool)
    with Pool() as pool:
        ref = np.array(pool.map(py_fermat3, [g.value(int(i)) for i in cp.asnumpy(ns).tolist()], chunksize=20))
    bad2 = int((got != ref).sum())
    print(f"22A  extra: {len(ref) - bad2:,} of {len(ref):,} sieved candidates agree with Python ({int(ref.sum())} passed) "
          f"-> {'ok' if bad2 == 0 else 'MISMATCH'}", flush=True)
    out["22A"].update({"sieved_checked": len(ref), "sieved_mismatches": bad2, "sieved_passed": int(ref.sum())})
    best = None
    for bound in (10 ** 4, 10 ** 5, 10 ** 6):
        r = Under(nl, bound).run(seconds, pace=2.0)
        print(f"     sieve to {bound:>9,}: {r['primes_per_second']:8.1f} primes/s, {r['tests_per_second']:,.0f} tests/s, "
              f"{r['primes']:,} primes found", flush=True)
        if best is None or r["primes_per_second"] > best["primes_per_second"]:
            best = r
    print(f"22B  best: {best['primes_per_second']:.1f} primes/s at {best['digits']} digits (sieve to {best['bound']:,}; "
          f"squaring shortcut {'on' if f.comba else 'off'})", flush=True)
    out["22B"] = {k: best[k] for k in ("primes_per_second", "tests_per_second", "bound", "digits", "primes")}
    out["22B"]["first_run_row_method"] = {"primes_per_second": 30.3, "tests_per_second": 2935, "bound": 10 ** 6}
    rows = []
    for size in (19, 32, 64, 80, 104):                        # the squaring shortcut against the row method
        a = Under(size, 10 ** 4, comba=False).run(8, pace=2.0)
        b = Under(size, 10 ** 4, comba=True).run(8, pace=2.0)
        h = Under(size, 0, comba=True)
        chk = cp.asnumpy(h.fermat(cp.arange(1, 501, dtype=cp.uint64))).astype(bool)
        with Pool() as pool:
            ref2 = np.array(pool.map(py_fermat3, [h.value(i) for i in range(1, 501)], chunksize=20))
        rows.append({"digits": a["digits"], "row_tests_per_second": a["tests_per_second"],
                     "shortcut_tests_per_second": b["tests_per_second"],
                     "ratio": b["tests_per_second"] / a["tests_per_second"], "mismatches": int((chk != ref2).sum())})
        print(f"22C  {a['digits']:>4} digits: row method {a['tests_per_second']:>12,.0f} tests/s, squaring shortcut "
              f"{b['tests_per_second']:>12,.0f} ({rows[-1]['ratio']:.2f}x), verdict mismatches {rows[-1]['mismatches']}",
              flush=True)
    out["22C"] = rows
    sample = best["sample"][:50]                              # last, with the GPU idle: full proofs on the CPU
    t0 = time.perf_counter()
    with Pool(10) as pool:
        proofs = pool.map(pari_proof, sample, chunksize=1)
    strong = sum(bool(pari(f"ispseudoprime({v})")) for v in sample)
    print(f"22A  proofs: {sum(proofs)} of {len(sample)} proved prime by PARI in {time.perf_counter() - t0:.0f}s "
          f"(10 processes); {strong} of {len(sample)} pass BPSW", flush=True)
    out["22A"].update({"proved": int(sum(proofs)), "proof_attempts": len(sample), "bpsw_passed": strong})
    out["a"] = str(Under(nl, 0).a)
    out["sample_n2_plus_n_plus_a"] = [str((1 << (32 * nl)) - v) for v in sample]
    out["largest_example"] = str(max(sample))
    with open(os.path.join(OUT, "gpu_under_titanic.json"), "w") as fh:
        json.dump(out, fh, indent=2)


def find(digits, count=5):
    from cypari import pari
    nl = max(6, round(digits * math.log2(10) / 32))
    f = Under(nl, 10 ** 4)
    t0, out, total = time.perf_counter(), [], 0
    while len(out) < count:
        hits, n, _ = f.step()
        out += hits
        total += n
    secs = time.perf_counter() - t0
    for v in out[:count]:
        assert bool(pari(f"ispseudoprime({v})"))
        print(f"2^{f.b} - {(1 << f.b) - v}   ({len(str(v))} digits)")
    print(f"{total:,} probable primes in {secs:.2f}s (showing {count})")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["selftest"]:
        sys.exit(0 if selftest() else 1)
    elif args[:1] == ["bench"]:
        bench(float(args[1]) if len(args) > 1 else 8.0)
    elif args[:1] == ["titanic"]:
        titanic(float(args[1]) if len(args) > 1 else 10.0)
    elif args[:1] == ["find"] and len(args) >= 2:
        find(int(args[1]), int(args[2]) if len(args) > 2 else 5)
    else:
        print(__doc__)
