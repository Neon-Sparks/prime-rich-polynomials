"""GPU search for prime-rich formulas in 3D, 4D and 5D (cyclic cubic, quartic, quintic families).

Reuses the two-sided engine in gpu_quadratics.py. Only two things change per family:
the dodge/score tables (root counts mod p), and the refine step, which counts roots mod a
large prime p as deg gcd(x^p - x, f) instead of using a Legendre symbol.
Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_families.py selftest
  python gpu/gpu_families.py run 3 [MINUTES] [PAIRINGS]     Shanks cubic sweep
  python gpu/gpu_families.py run 4 [MINUTES] [PAIRINGS]     Washington quartic sweep
  python gpu/gpu_families.py run 5 [MINUTES] [PAIRINGS]     Lehmer quintic sweep
  (PAIRINGS is the largest sweep size allowed, default 6e13; MINUTES stops a sweep early)
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

import _paths
import gpu_quadratics as gq
from families import FAMILIES, count
from gpu_quadratics import Search, big_mod, brute, cp, grid, primes_upto, small_primes

OUT = gq.OUT
NAMES = {2: "2D quadratic", 3: "3D Shanks cubic", 4: "4D Washington quartic", 5: "5D Lehmer quintic"}

KERNEL = r'''
#define MAXD 5
typedef unsigned long long u64;

__device__ u64 powmod(u64 b, u64 e, u64 p) {
    u64 r = 1;
    while (e) { if (e & 1) r = r * b % p; b = b * b % p; e >>= 1; }
    return r;
}

// f = x^d + c[d-1] x^(d-1) + ... + c[0], coefficients reduced mod p, from the parameter a mod p.
__device__ int coeffs(int fam, u64 a, u64 p, u64* c) {
    u64 a2 = a * a % p, a3 = a2 * a % p, a4 = a3 * a % p;
    if (fam == 2) { c[0] = a; c[1] = 1 % p; return 2; }
    if (fam == 3) { c[0] = p - 1; c[1] = (2 * p - a - 3 % p) % p; c[2] = (p - a) % p; return 3; }
    if (fam == 4) {
        c[0] = 1 % p; c[1] = (p - a2) % p;
        c[2] = (p - (a3 + 2 * a2 + 4 * a + 2) % p) % p; c[3] = (p - a2) % p; return 4;
    }
    c[0] = 1 % p; c[1] = (a3 + 4 * a2 + 10 * a + 10) % p;
    c[2] = (a4 + 5 * a3 + 11 * a2 + 15 * a + 5) % p;
    c[3] = (p - (2 * a3 + 6 * a2 + 10 * a + 10) % p) % p; c[4] = a2; return 5;
}

// r = r * s mod (f, p); nf[j] = p - c[j]
__device__ void polymul(u64* r, const u64* s, const u64* nf, int d, u64 p) {
    u64 t[2 * MAXD];
    for (int k = 0; k < 2 * d - 1; k++) t[k] = 0;
    for (int i = 0; i < d; i++) { if (!r[i]) continue; for (int j = 0; j < d; j++) t[i + j] += r[i] * s[j]; }
    for (int k = 0; k < 2 * d - 1; k++) t[k] %= p;
    for (int k = 2 * d - 2; k >= d; k--) {
        u64 c = t[k];
        if (!c) continue;
        for (int j = 0; j < d; j++) t[k - d + j] = (t[k - d + j] + c * nf[j]) % p;
    }
    for (int i = 0; i < d; i++) r[i] = t[i];
}

// number of distinct roots of f mod p = deg gcd(x^p - x, f)
__device__ int roots(int fam, u64 a, u64 p) {
    u64 c[MAXD], nf[MAXD], r[MAXD], tmp[MAXD];
    int d = coeffs(fam, a, p, c);
    for (int j = 0; j < d; j++) { nf[j] = (p - c[j]) % p; r[j] = 0; }
    r[1] = 1 % p;                                   // r = x
    int top = 63;
    while (top > 0 && !((p >> top) & 1)) top--;
    for (int b = top - 1; b >= 0; b--) {
        for (int j = 0; j < d; j++) tmp[j] = r[j];
        polymul(r, tmp, nf, d, p);                  // square
        if ((p >> b) & 1) {                         // times x
            u64 hi = r[d - 1];
            for (int j = d - 1; j > 0; j--) r[j] = (r[j - 1] + hi * nf[j]) % p;
            r[0] = hi * nf[0] % p;
        }
    }
    r[1] = (r[1] + p - 1 % p) % p;                  // h = x^p - x
    int dh = d - 1;
    while (dh >= 0 && !r[dh]) dh--;
    if (dh < 0) return d;                           // x^p = x: f splits completely
    // Euclid: A = f (degree da), B = h (degree dh)
    u64 A[MAXD + 1], B[MAXD + 1];
    int da = d;
    for (int j = 0; j < d; j++) { A[j] = c[j]; B[j] = r[j]; }
    A[d] = 1 % p; B[d] = 0;
    int db = dh;
    while (db >= 0) {
        u64 inv = powmod(B[db], p - 2, p);
        for (int k = da; k >= db; k--) {
            u64 q = A[k] * inv % p;
            if (!q) continue;
            for (int j = 0; j <= db; j++) A[k - db + j] = (A[k - db + j] + (p - q) * B[j]) % p;
        }
        int dr = db - 1;
        while (dr >= 0 && !A[dr]) dr--;
        for (int j = 0; j <= db; j++) { u64 x = A[j]; A[j] = B[j]; B[j] = x; }   // swap: A = old B, B = remainder
        da = db; db = dr;
    }
    return da;
}

extern "C" __global__ void omegasum(const long long* u1, const long long* u2, const unsigned char* wrap,
        const unsigned int* ps, const unsigned int* m1p, const unsigned int* m2p,
        const unsigned int* Mp, const unsigned int* A0p, const unsigned int* Lp,
        int fam, int ncand, int nchunk, int chunk, int nprimes, double* out) {
    long long t = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= (long long)ncand * nchunk) return;
    int cnd = (int)(t / nchunk), ch = (int)(t % nchunk);
    u64 U1 = (u64)u1[cnd], U2 = (u64)u2[cnd];
    int wr = wrap[cnd];
    double acc = 0.0;
    int end = (ch + 1) * chunk;
    if (end > nprimes) end = nprimes;
    for (int k = ch * chunk; k < end; k++) {
        u64 p = ps[k];
        u64 tm = ((U1 % p) * m2p[k] + (U2 % p) * m1p[k] + (wr ? p - Mp[k] : 0ULL)) % p;
        u64 a = (A0p[k] + (u64)Lp[k] * tm) % p;
        int w = roots(fam, a, p);
        acc += log1p(-(double)w / (double)p) - log1p(-1.0 / (double)p);
    }
    out[t] = acc;
}
'''
_mod = cp.RawModule(code=KERNEL)
_fn = {}


def k_omegasum(*args):
    if "f" not in _fn:
        _fn["f"] = _mod.get_function("omegasum")
    return _fn["f"](*args)


_W = {}


def root_counts(fam, p):
    """w[a mod p] = number of roots of f_a mod p, by brute force over the p x p grid on the GPU."""
    if (fam, p) not in _W:
        coeffs = FAMILIES[NAMES[fam]][1]
        a = cp.arange(p, dtype=cp.int64)[:, None]
        n = cp.arange(p, dtype=cp.int64)[None, :]
        acc = cp.zeros((p, p), cp.int64)
        for c in coeffs(a):
            acc = (acc * n + c % p) % p
        _W[(fam, p)] = cp.asnumpy((acc == 0).sum(axis=1))
    return _W[(fam, p)]


def log_local(w, p):
    with np.errstate(divide="ignore"):
        return np.log((1 - w / p) / (1 - 1 / p))


class FamilySearch(Search):
    def __init__(self, fam, g1, g2, masks, **kw):
        self.fam = fam
        super().__init__(g1, g2, masks, **kw)

    def dodge_a(self, p):
        return root_counts(self.fam, p) == 0

    def logtab_a(self, p):
        return log_local(root_counts(self.fam, p), p).astype(np.float32)

    def omega_logsum(self, u1, u2, wrap, primes, chunk=64):
        """Sum over `primes` (uint32, < 2^27) of the log local factor, roots counted on the GPU."""
        ncand = len(u1)
        d_ps = cp.asarray(primes.astype(np.uint32))
        m1, m2 = big_mod(self.M1, primes), big_mod(self.M2, primes)
        mm = (m1.astype(np.uint64) * m2.astype(np.uint64) % primes.astype(np.uint64)).astype(np.uint32)
        args = [cp.asarray(x) for x in (m1, m2, mm, big_mod(self.A0, primes), big_mod(self.L, primes))]
        nchunk = (len(primes) + chunk - 1) // chunk
        u1, u2, wrap = np.asarray(u1, np.int64), np.asarray(u2, np.int64), np.asarray(wrap, np.uint8)
        step = max(1, int(6e6) // max(1, len(primes)))    # keep each GPU launch short
        res = np.empty(ncand)
        for lo in range(0, ncand, step):
            n = min(step, ncand - lo)
            out = cp.zeros(n * nchunk, cp.float64)
            k_omegasum(*grid(n * nchunk, 128), (
                cp.asarray(u1[lo:lo + n]), cp.asarray(u2[lo:lo + n]), cp.asarray(wrap[lo:lo + n]),
                d_ps, *args, np.int32(self.fam),
                np.int32(n), np.int32(nchunk), np.int32(chunk), np.int32(len(primes)), out))
            res[lo:lo + n] = cp.asnumpy(out.reshape(n, nchunk).sum(axis=1))
        return res

    def low_logsum(self, a):
        """Exact (float64) log richness from every prime below the refine start, for one parameter."""
        return self.base + sum(float(log_local(root_counts(self.fam, p), p)[a % p]) for p in self.sp)


def auto_search(fam, total=6e13, n2_max=4e6, n1_max=3e7, survive=3e-6, mask_bytes=3.0e9):
    """Pick the prime groups so the sweep has about `total` pairings."""
    ps = small_primes(4000)
    cnt = {p: int((root_counts(fam, p) == 0).sum()) for p in ps[:80]}
    crt, n = [], 1
    for p in ps:
        if cnt[p] == 0:
            raise ValueError(f"this family never dodges {p}")
        if n * cnt[p] > total:
            break
        crt.append(p)
        n *= cnt[p]
    g2, n2 = [], 1
    while crt and n2 * cnt[crt[0]] <= n2_max:
        n2 *= cnt[crt[0]]
        g2.append(crt.pop(0))
    g1, n1 = [], 1
    while crt and n1 * cnt[crt[0]] <= n1_max:
        n1 *= cnt[crt[0]]
        g1.append(crt.pop(0))
    outer = crt
    top = (g2 + g1 + outer)[-1]
    words = (n2 + 63) // 64
    masks, frac, rows = [], 1.0, 0
    for p in ps:
        if p <= top:
            continue
        if (frac <= survive and len(masks) >= 12) or (rows + p) * words * 8 > mask_bytes:
            break
        masks.append(p)
        rows += p
        frac *= int((root_counts(fam, p) == 0).sum()) / p
    return FamilySearch(fam, g1, g2, masks, g1_outer=outer, label=f"family{fam}")


def selftest():
    ok = True
    cases = [(3, [11, 13], [2, 3, 5, 7], [17, 19], []), (4, [7, 11], [2, 3, 5], [17, 19], [13]),
             (5, [11], [2, 3, 7], [17, 19, 23], [13]), (2, [11, 13], [2, 3, 5, 7], [17, 19, 23], [])]
    for fam, g1, g2, masks, outer in cases:
        s = FamilySearch(fam, g1, g2, masks, g1_outer=outer)
        u1, u2, wrap, sc = s.run(keep_all=True, progress=False)
        got = sorted(s.value(a, b, w) for a, b, w in zip(u1, u2, wrap))
        ref = brute(s)
        same = got == ref
        ok &= same
        print(f"[{NAMES[fam]}] {s.pairings:,} pairings: GPU {len(got):,} survivors, brute force "
              f"{len(ref):,} -> {'identical' if same else 'MISMATCH'}")
        # root counting kernel vs brute-force tables, prime by prime, including awkward small parameters
        pr = primes_upto(3000)
        rng = np.random.default_rng(fam)
        params = list(range(1, 12)) + [int(x) for x in rng.integers(1, s.M, 12)]
        bad = 0
        for a in params:
            parts = s.split(a)
            for p in pr:
                gpu = float(s.omega_logsum([parts[0]], [parts[1]], [parts[2]], np.array([p], np.uint32))[0])
                exact = float(log_local(root_counts(fam, int(p)), int(p))[a % int(p)])
                if not (gpu == exact or abs(gpu - exact) < 1e-9):
                    bad += 1
        ok &= bad == 0
        print(f"[{NAMES[fam]}] GPU root counts vs brute force, {len(params)} parameters x {len(pr)} primes: "
              f"{bad} mismatches -> {'ok' if bad == 0 else 'MISMATCH'}")
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def run(fam, minutes=None, total=6e13, refine_top=20000, final_top=40):
    os.makedirs(OUT, exist_ok=True)
    t_all = time.perf_counter()
    s = auto_search(fam, total=total)
    name = NAMES[fam]
    print(f"{name}: parameter below {s.M:.3e} ({len(str(s.M))} digits)\n  groups {s.g2} x {s.g1} x outer "
          f"{s.g1_outer}; bit patterns for {s.qs[0]}..{s.qs[-1]} ({len(s.qs)} primes)\n  "
          f"{s.n1:,} x {s.n2:,} = {s.pairings:.3e} pairings; setup {s.setup_s:.0f}s", flush=True)
    u1, u2, wrap, sc = s.run(minutes=minutes)
    print(f"sieve+score: {s.sieve_s:.0f}s, {s.done_pairs:.3e} pairings ({s.done_pairs / s.sieve_s:.2e}/s), "
          f"{s.survivors:,} survivors dodge every prime up to {s.qs[-1]}"
          + ("" if s.complete else "  [time budget reached: partial sweep]"), flush=True)
    order = np.argsort(sc)[::-1][:refine_top]
    u1, u2, wrap, sc = u1[order], u2[order], wrap[order], sc[order]

    t1 = time.perf_counter()
    pr = primes_upto(10 ** 8)
    lo = int(np.searchsorted(pr, s.sp[-1] + 1))
    i6, i7 = int(np.searchsorted(pr, 10 ** 6)), int(np.searchsorted(pr, 10 ** 7))
    log6 = sc.astype(np.float64) + s.omega_logsum(u1, u2, wrap, pr[lo:i6])
    top = np.argsort(log6)[::-1][:400]
    log7 = log6[top] + s.omega_logsum(u1[top], u2[top], wrap[top], pr[i6:i7])
    top2 = np.argsort(log7)[::-1][:final_top]
    sel = top[top2]
    log8 = log7[top2] + s.omega_logsum(u1[sel], u2[sel], wrap[sel], pr[i7:])
    print(f"refine: {time.perf_counter() - t1:.0f}s", flush=True)

    cands = []
    for k, idx in enumerate(sel):
        a = s.value(u1[idx], u2[idx], wrap[idx])
        fix = s.low_logsum(a) - float(sc[idx])          # replace the float32 first pass by exact float64
        missed = [int(p) for p in pr[:400] if root_counts(fam, int(p))[a % int(p)] != 0][:6]
        cands.append({"a": a, "digits": len(str(a)), "richness_1e6": math.exp(log6[idx] + fix),
                      "richness_1e7": math.exp(log7[top2[k]] + fix), "richness_1e8": math.exp(log8[k] + fix),
                      "first_primes_not_dodged": missed})
    cands.sort(key=lambda c: -c["richness_1e8"])
    with Pool() as pool:
        got = {a: (h, r) for _, a, h, r, _ in pool.imap_unordered(count, [(name, c["a"]) for c in cands[:10]])}
    for c in cands:
        if c["a"] in got:
            c["primes_in_first_30000"], c["richness_from_count"] = got[c["a"]]
    seconds = time.perf_counter() - t_all
    with open(os.path.join(OUT, f"gpu_family{fam}.json"), "w") as f:
        json.dump({"family": name, "parameter_below": s.M, "pairings": s.pairings,
                   "pairings_done": s.done_pairs, "complete": s.complete, "survivors": s.survivors,
                   "sieve_seconds": s.sieve_s, "total_seconds": seconds, "candidates": cands}, f, indent=2)
    print(f"\n  {'parameter':>24}  rich(1e6)  rich(1e7)  rich(1e8)  primes/30000  from count  first primes not dodged")
    for c in cands[:15]:
        cnt = (f"{c['primes_in_first_30000']:>8,}     {c['richness_from_count']:7.3f}"
               if "richness_from_count" in c else " " * 20)
        print(f"  {c['a']:>24,}  {c['richness_1e6']:8.4f}   {c['richness_1e7']:8.4f}   "
              f"{c['richness_1e8']:8.4f}  {cnt}    {c['first_primes_not_dodged']}")
    print(f"total {seconds:.0f}s")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["selftest"]:
        sys.exit(0 if selftest() else 1)
    elif args[:1] == ["run"] and len(args) >= 2:
        run(int(args[1]), float(args[2]) if len(args) > 2 else None,
            float(args[3]) if len(args) > 3 else 6e13)
    else:
        print(__doc__)
