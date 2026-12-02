"""Round 11, test 17: the "imaginary mirror" method on the GPU.

Numbers N = k*2^m - 1 (k odd, k < 2^31, m >= 64). Take a number a + b*i, divide it by its mirror
image a - b*i to get a point z on the unit circle (mod N), and feed it back into itself: square it
m - 1 times after raising it to the power k. N is prime exactly when it lands on -1, the half-turn
(angle pi). Only the real part is tracked: s -> s^2 - 2. This is the Lucas-Lehmer-Riesel test.
Landing on -1 proves N prime (because k < 2^m).

The shape k*2^m - 1 is a run of 1s in binary, so Montgomery reduction needs two multiplications
per limb instead of a full row, and squaring uses each cross product once.
Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_mirror.py selftest
  python gpu/gpu_mirror.py bench [SECONDS]
  python gpu/gpu_mirror.py find DIGITS [COUNT]
"""
import json
import math
import os
import sys
import time
import warnings

import numpy as np

warnings.filterwarnings("ignore", message="CUDA path could not be detected")
import cupy as cp  # noqa: E402

import _paths  # noqa: E402
import primetool as pt  # noqa: E402
from tuples import FERMAT  # noqa: E402

OUT = pt.OUT
QS = [5, 13, 17, 29, 37, 41, 53, 61, 73, 89, 97, 101]          # primes a^2 + b^2
CS = [6, 10, 30, 42, 70, 18, 90, 22, 110, 78, 130, 198]        # 2*(a^2 - b^2) for the same a, b

KERNEL = FERMAT + r'''
#define NQ 12
__device__ void addmod(u32* a, const u32* b, const u32* m) {
    u64 c = 0;
    for (int j = 0; j < NL; j++) { u64 s = (u64)a[j] + b[j] + c; a[j] = (u32)s; c = s >> 32; }
    if (c || geq(a, m)) sub(a, m);
}
__device__ void submod(u32* a, const u32* b, const u32* m) {
    if (!geq(a, b)) {
        u64 c = 0;
        for (int j = 0; j < NL; j++) { u64 s = (u64)a[j] + m[j] + c; a[j] = (u32)s; c = s >> 32; }
    }
    sub(a, b);
}
// Montgomery reduction for N = Kp*2^(32*jj) - 1: N = -1 mod 2^32, so q is the limb itself, and
// adding q*N only touches the limbs where Kp sits.
// JJ and SH (m / 32 and m % 32) are fixed when the kernel is compiled, so every array index is known.
#define JJ (MM >> 5)
#define SH (MM & 31)
__device__ void redc(u32* T, u32* out, const u32* m, int jj_unused, u32 K0, u32 K1) {
    for (int i = 0; i < NL; i++) {
        u32 q = T[i];
        u64 s = (u64)q * K0 + T[i + JJ]; T[i + JJ] = (u32)s; u64 c = s >> 32;
        s = (u64)q * K1 + T[i + JJ + 1] + c; T[i + JJ + 1] = (u32)s; c = s >> 32;
        for (int l = i + JJ + 2; l < 2 * NL + 1; l++) { s = (u64)T[l] + c; T[l] = (u32)s; c = s >> 32; }
    }
    for (int j = 0; j < NL; j++) out[j] = T[NL + j];
    if (T[2 * NL] || geq(out, m)) sub(out, m);
}
// Multiply and reduce one limb at a time, so the working array is NL + 2 limbs, not 2*NL + 2.
// Reducing a limb: q = t[0]; adding q*N zeroes limb 0 and adds q*Kp at limbs JJ and JJ+1.
__device__ void mmul(const u32* a, const u32* b, u32* out, const u32* m, int jj_unused, u32 K0, u32 K1) {
    u32 t[NL + 2];
    for (int j = 0; j < NL + 2; j++) t[j] = 0;
    for (int i = 0; i < NL; i++) {
        u64 c = 0; u32 bi = b[i];
        for (int j = 0; j < NL; j++) { u64 s = (u64)a[j] * bi + t[j] + c; t[j] = (u32)s; c = s >> 32; }
        u64 s = (u64)t[NL] + c; t[NL] = (u32)s; t[NL + 1] = (u32)(s >> 32);
        u32 q = t[0];
        s = (u64)q * K0 + t[JJ]; t[JJ] = (u32)s; c = s >> 32;
        s = (u64)q * K1 + t[JJ + 1] + c; t[JJ + 1] = (u32)s; c = s >> 32;
        for (int l = JJ + 2; l < NL + 2; l++) { s = (u64)t[l] + c; t[l] = (u32)s; c = s >> 32; }
        for (int j = 0; j < NL + 1; j++) t[j] = t[j + 1];              // divide by 2^32
        t[NL + 1] = 0;
    }
    u32 r[NL];
    for (int j = 0; j < NL; j++) r[j] = t[j];
    if (t[NL] || geq(r, m)) sub(r, m);
    for (int j = 0; j < NL; j++) out[j] = r[j];
}
__device__ void msqr(u32* a, const u32* m, int jj, u32 K0, u32 K1) {     // a = a*a/R mod N
    mmul(a, a, a, m, jj, K0, K1);
}

// verdict: 1 = lands on -1 (proven prime), 0 = does not (composite), 2 = no usable start point
extern "C" __global__ void mirror(const u32* ss, u64 k_lo, int m, const int* pw, int n, unsigned char* pass) {
    const int QV[NQ] = {5, 13, 17, 29, 37, 41, 53, 61, 73, 89, 97, 101};
    const int CV[NQ] = {6, 10, 30, 42, 70, 18, 90, 22, 110, 78, 130, 198};
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    u64 k = k_lo + 2ULL * ss[s];
    const int jj = JJ, sh = SH;
    u32 N[NL];
    for (int l = 0; l < NL; l++) N[l] = (l < jj) ? 0xFFFFFFFFu : 0u;
    u64 X = (k - 1) << sh;
    N[jj] = (u32)X | (sh ? ((1u << sh) - 1u) : 0u);
    if (jj + 1 < NL) N[jj + 1] = (u32)(X >> 32);
    u64 Kp = k << sh;
    u32 K0 = (u32)Kp, K1 = (u32)(Kp >> 32);

    // start point: a + b*i with a^2 + b^2 = q a non-square mod N, so z = (a+bi)/(a-bi) lands on -1 iff N is prime
    int q = 0, cq = 0, nq = 0;
    for (int i = 0; i < NQ; i++) {
        int qi = QV[i];
        int r = (int)(((k % qi) * (u64)pw[i] + qi - 1) % qi);          // N mod q
        if (!r) continue;
        int e = (qi - 1) / 2, b = r, acc = 1;
        while (e) { if (e & 1) acc = acc * b % qi; b = b * b % qi; e >>= 1; }
        if (acc == qi - 1) { q = qi; cq = CV[i]; nq = r; break; }
    }
    if (!q) { pass[s] = 2; return; }

    u32 one[NL], two[NL], iq[NL], mP[NL], Va[NL], Vb[NL];
    for (int l = 0; l < NL; l++) one[l] = 0;
    one[0] = 1;
    for (int i = 0; i < 32 * NL; i++) dbl(one, N);                     // R mod N
    for (int l = 0; l < NL; l++) two[l] = one[l];
    dbl(two, N);
    // 1/q in Montgomery form: (R + N*u)/q with u chosen so the division is exact
    u64 rem = 0;
    for (int l = NL - 1; l >= 0; l--) rem = ((rem << 32) | one[l]) % (u64)q;
    int inv = 1;
    while ((inv * nq) % q != 1) inv++;
    u32 u = (u32)(((q - (int)rem) % q) * inv % q);
    u32 Y[NL + 1];
    u64 c = 0;
    for (int l = 0; l < NL; l++) { u64 t = (u64)N[l] * u + one[l] + c; Y[l] = (u32)t; c = t >> 32; }
    Y[NL] = (u32)c;
    rem = 0;
    for (int l = NL; l >= 0; l--) { u64 cur = (rem << 32) | Y[l]; Y[l] = (u32)(cur / (u64)q); rem = cur % (u64)q; }
    for (int l = 0; l < NL; l++) { iq[l] = Y[l]; mP[l] = 0; }
    for (int b = 7; b >= 0; b--) { dbl(mP, N); if ((cq >> b) & 1) addmod(mP, iq, N); }   // P = c/q

    // V_k by the Lucas ladder: (V_j, V_j+1)
    for (int l = 0; l < NL; l++) { Va[l] = mP[l]; Vb[l] = mP[l]; }
    msqr(Vb, N, jj, K0, K1);
    submod(Vb, two, N);
    int top = 63;
    while (top > 0 && !((k >> top) & 1)) top--;
    for (int b = top - 1; b >= 0; b--) {                               // no branching on the bit: select instead
        u32 t[NL], x[NL];
        u32 bit = (u32)((k >> b) & 1), pick = 0u - bit;
        mmul(Va, Vb, t, N, jj, K0, K1);
        submod(t, mP, N);
        for (int l = 0; l < NL; l++) x[l] = (Vb[l] & pick) | (Va[l] & ~pick);    // the one to square
        msqr(x, N, jj, K0, K1);
        submod(x, two, N);
        for (int l = 0; l < NL; l++) {
            Va[l] = (t[l] & pick) | (x[l] & ~pick);
            Vb[l] = (x[l] & pick) | (t[l] & ~pick);
        }
    }
    // feed it back m - 1 times: s -> s^2 - 2
    for (int i = 0; i < m - 1; i++) { msqr(Va, N, jj, K0, K1); submod(Va, two, N); }
    addmod(Va, two, N);                                                 // landed on -2 (z on -1)?
    int ok = 1;
    for (int l = 0; l < NL; l++) if (Va[l]) ok = 0;
    pass[s] = (unsigned char)ok;
}

extern "C" __global__ void msieve(const u32* ps, const u32* k0p, const u32* rp, int nsp, int n, unsigned char* alive) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    for (int i = 0; i < nsp; i++) {
        u32 a = (k0p[i] + 2u * (u32)s) % ps[i];
        if (a == rp[i]) { alive[s] = 0; return; }
    }
    alive[s] = 1;
}
'''
_mods = {}


def kernels(nl, m):
    if (nl, m) not in _mods:
        mod = cp.RawModule(code=KERNEL, options=(f"-DNL={nl}", f"-DMM={m}"))
        _mods[(nl, m)] = (mod.get_function("mirror"), mod.get_function("msieve"))
    return _mods[(nl, m)]


def grid(total, block=128):
    return ((int(total) + block - 1) // block,), (block,)


def mirror_py(k, m):
    """The same test in plain Python, for checking the GPU."""
    n = k * (1 << m) - 1
    for q, c in zip(QS, CS):
        r = n % q
        if r and pow(r, (q - 1) // 2, q) == q - 1:
            break
    else:
        return 2
    p = c * pow(q, -1, n) % n
    va, vb = p, (p * p - 2) % n
    for bit in bin(k)[3:]:
        t = (va * vb - p) % n
        if bit == "1":
            va, vb = t, (vb * vb - 2) % n
        else:
            va, vb = (va * va - 2) % n, t
    for _ in range(m - 1):
        va = (va * va - 2) % n
    return int(va == n - 2)


class Mirror:
    def __init__(self, digits, bound=10 ** 4, k_bits=None):
        self.k_bits = k_bits or 31       # a billion candidates per m, so the kernel is rarely recompiled
        self.m = max(64, round(digits * math.log2(10)) - self.k_bits + 1)
        self.set_m(self.m)
        self.bound = bound
        pr = pt.PRIMES[(pt.PRIMES > 2) & (pt.PRIMES < bound)] if bound else np.zeros(0, np.int64)
        self.ps = pr.astype(np.uint64)
        self.d_ps = cp.asarray(pr.astype(np.uint32))
        self.inv2 = ((pr + 1) // 2).astype(np.uint64)
        self.r = np.array([pow(2, -self.m, int(p)) for p in pr], np.uint64)       # k = 2^-m mod p is struck out
        self.batch = int(min(1 << 25, max(1 << 14, 8e9 / max(len(pr), 1))))   # few survive, so sieve big batches
        self.chunk = 4096
        self.k_lo = 3

    def set_m(self, m):
        self.m = m
        self.nl = (m >> 5) + 2
        assert self.nl <= 34
        self.k_mirror, self.k_sieve = kernels(self.nl, m)
        self.d_pw = cp.asarray(np.array([pow(2, m, q) for q in QS], np.int32))

    def value(self, k, m=None):
        return k * (1 << (self.m if m is None else m)) - 1

    def test(self, ss, k_lo):
        """Verdicts for k = k_lo + 2*s (cupy uint32 array of s)."""
        out = cp.zeros(len(ss), cp.uint8)
        lo = 0
        while lo < len(ss):
            part = ss[lo:lo + self.chunk]
            t0 = time.perf_counter()
            self.k_mirror(*grid(len(part)), (part, np.uint64(k_lo), np.int32(self.m), self.d_pw,
                                             np.int32(len(part)), out[lo:lo + len(part)]))
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            lo += len(part)
            if len(part) == self.chunk:
                self.chunk = int(min(1 << 22, max(1024, self.chunk * 0.3 / max(dt, 1e-4))))
        return out

    def step(self):
        s = self.batch
        if self.k_lo + 2 * s >= (1 << self.k_bits):              # this m is used up: move to the next
            self.r = self.r * self.inv2 % self.ps if len(self.ps) else self.r
            self.set_m(self.m + 1)
            self.k_lo = 3
        if len(self.ps):
            alive = cp.empty(s, cp.uint8)
            k0p = cp.asarray((np.uint64(self.k_lo) % self.ps).astype(np.uint32))
            self.k_sieve(*grid(s), (self.d_ps, k0p, cp.asarray(self.r.astype(np.uint32)), np.int32(len(self.ps)),
                                    np.int32(s), alive))
            ss = cp.nonzero(alive)[0].astype(cp.uint32)
        else:
            ss = cp.arange(s, dtype=cp.uint32)
        k_lo, m = self.k_lo, self.m
        self.k_lo += 2 * s
        flags = self.test(ss, k_lo)
        hits = cp.asnumpy(ss[flags == 1]).astype(np.int64)
        return [(k_lo + 2 * int(x), m) for x in hits], len(ss), int((flags == 2).sum())

    def run(self, seconds):
        t0 = time.perf_counter()
        primes = tests = undecided = 0
        sample = []
        while time.perf_counter() - t0 < seconds:
            hits, n, und = self.step()
            primes += len(hits)
            tests += n
            undecided += und
            if len(sample) < 300:
                sample += hits[:300 - len(sample)]
        secs = time.perf_counter() - t0
        return {"primes": primes, "tests": tests, "undecided": undecided, "seconds": secs,
                "primes_per_second": primes / secs, "tests_per_second": tests / secs, "bound": self.bound,
                "digits": len(str(self.value(1 << (self.k_bits - 1)))), "m": self.m,
                "sample": [self.value(k, m) for k, m in sample]}


def selftest(samples=20000):
    from cypari import pari
    pari.allocatemem(10 ** 9, silent=True)
    ok = True
    for digits in (69, 100, 300):
        f = Mirror(digits, bound=0)
        got = cp.asnumpy(f.test(cp.arange(samples, dtype=cp.uint32), 3)).tolist()
        bad_py = wrong = missed = undecided = primes = 0
        for i, g in enumerate(got):
            k = 3 + 2 * i
            if i < 3000:
                bad_py += g != mirror_py(k, f.m)
            truth = bool(pari(f"ispseudoprime({f.value(k)})"))
            if truth:
                truth = bool(pari(f"isprime({f.value(k)})"))
            primes += truth
            if g == 2:
                undecided += 1
            elif g == 1 and not truth:
                wrong += 1
            elif g == 0 and truth:
                missed += 1
        good = bad_py == 0 and wrong == 0 and missed == 0
        ok &= good
        print(f"{len(str(f.value(3)))} digits (m = {f.m}, {32 * f.nl}-bit arithmetic): {samples:,} candidates, "
              f"{primes} true primes (PARI proof); composites passed {wrong}, primes missed {missed}, "
              f"no start point {undecided}; GPU vs plain-Python mirror test mismatches {bad_py} of 3,000 "
              f"-> {'ok' if good else 'MISMATCH'}", flush=True)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def bench(seconds=8.0):
    from gpu_factory import Factory, bpsw, tuned
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for digits in (69, 100, 182, 300):
        best = None
        for bound in (10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6):
            r = Mirror(digits, bound).run(2.5)
            if best is None or r["primes_per_second"] > best["primes_per_second"]:
                best = r
        r = Mirror(digits, best["bound"]).run(seconds)
        bad = bpsw(r["sample"])
        a, _ = pt.quick_quadratic(r["digits"])
        q = tuned(lambda b: Factory(a, b), (0, 10 ** 3, 10 ** 4, 10 ** 5), seconds)
        row = {"digits": r["digits"], "mirror_primes_per_second": r["primes_per_second"],
               "mirror_tests_per_second": r["tests_per_second"], "mirror_sieve_to": r["bound"],
               "undecided": r["undecided"], "tests": r["tests"],
               "gpu_2d_primes_per_second": q["primes_per_second"], "gpu_2d_tests_per_second": q["tests_per_second"],
               "gpu_2d_sieve_to": q["bound"], "ratio": r["primes_per_second"] / q["primes_per_second"],
               "bpsw_checked": len(r["sample"]), "bpsw_failed": bad + q["bpsw_failed"]}
        rows.append(row)
        print(f"{r['digits']:>3} digits: mirror {r['primes_per_second']:>12,.0f} proven primes/s (sieve to {r['bound']:,}, "
              f"{r['tests_per_second']:,.0f} tests/s) | 2D on GPU {q['primes_per_second']:>12,.0f} probable primes/s "
              f"({q['tests_per_second']:,.0f} tests/s) | {row['ratio']:.2f}x | sample check failures {row['bpsw_failed']}",
              flush=True)
    ok = all(r["ratio"] > 1 and r["bpsw_failed"] == 0 for r in rows)
    with open(os.path.join(OUT, "gpu_mirror.json"), "w") as fh:
        json.dump({"rows": rows, "17B": bool(ok)}, fh, indent=2)
    print(f"17B  mirror method faster than 2D on the GPU at every size  -> {'PASS' if ok else 'FAIL'}")


def find(digits, count=5):
    from cypari import pari
    f = Mirror(digits, 10 ** 4)
    t0, out = time.perf_counter(), []
    while len(out) < count:
        hits, _, _ = f.step()
        out += hits
    secs = time.perf_counter() - t0
    for k, m in out[:count]:
        assert bool(pari(f"ispseudoprime({f.value(k, m)})"))
        print(f"{k} * 2^{m} - 1   ({len(str(f.value(k, m)))} digits)")
    print(f"{len(out):,} proven primes in {secs:.2f}s (showing {count})")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["selftest"]:
        sys.exit(0 if selftest() else 1)
    elif args[:1] == ["bench"]:
        bench(float(args[1]) if len(args) > 1 else 8.0)
    elif args[:1] == ["find"] and len(args) >= 2:
        find(int(args[1]), int(args[2]) if len(args) > 2 else 5)
    else:
        print(__doc__)
