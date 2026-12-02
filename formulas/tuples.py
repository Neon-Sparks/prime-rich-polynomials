"""Round 7: prime constellations (k-tuplets) with the two-sided GPU engine.

A cluster n + d for d in a fixed offset pattern, all prime. n = A0 + L*t as in the forced mode:
small primes are dodged by construction, the GPU pairs up residue classes of t, bit patterns and
a second GPU sieve strike more primes, and the CPU tests the survivors.
Pass/fail criteria are fixed in TESTS.md.

  python formulas/tuples.py selftest
  python formulas/tuples.py race [SECONDS]           sextuplets of ~31 digits: GPU pipeline vs CPU sieve
  python formulas/tuples.py hunt K DIGITS MINUTES    look for k-tuplets of about DIGITS digits
  python formulas/tuples.py estimate K DIGITS        predicted hit rate only, no search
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
import gpu_quadratics as gq
from gpu_quadratics import Search, cp, grid, small_primes

OUT = gq.OUT
PATTERNS = {
    6: [0, 4, 6, 10, 12, 16],
    10: [0, 2, 6, 8, 12, 18, 20, 26, 30, 32],
    12: [0, 2, 6, 8, 12, 18, 20, 26, 30, 32, 36, 42],
    14: [0, 2, 6, 8, 12, 18, 20, 26, 30, 32, 36, 42, 48, 50],
    15: [0, 2, 6, 12, 14, 20, 26, 30, 32, 36, 42, 44, 50, 54, 56],
    16: [0, 2, 6, 12, 14, 20, 26, 30, 32, 36, 42, 44, 50, 54, 56, 60],
}

KERNEL = r'''
// Second sieve: one thread per survivor of the bit patterns; stops at the first prime that hits.
extern "C" __global__ void tsieve(const int* out_i, const int* out_j, const long long* u1,
        const long long* u2, const int* thr, const int* sp, const int* c32, const int* m1p,
        const int* m2p, const int* Mp, const int* toff, const unsigned char* ok, int nsp, int n,
        unsigned char* alive) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    int i = out_i[s], j = out_j[s];
    unsigned long long U1 = (unsigned long long)u1[i], U2 = (unsigned long long)u2[j];
    unsigned int l1 = (unsigned int)U1, h1 = (unsigned int)(U1 >> 32);
    unsigned int l2 = (unsigned int)U2, h2 = (unsigned int)(U2 >> 32);
    int wrap = j >= thr[i];
    for (int k = 0; k < nsp; k++) {
        unsigned int p = (unsigned int)sp[k];
        unsigned int r1 = (l1 % p + (h1 % p) * (unsigned int)c32[k]) % p;
        unsigned int r2 = (l2 % p + (h2 % p) * (unsigned int)c32[k]) % p;
        unsigned int a = (r1 * (unsigned int)m2p[k] + r2 * (unsigned int)m1p[k]
                          + (wrap ? p - (unsigned int)Mp[k] : 0u)) % p;
        if (!ok[toff[k] + a]) { alive[s] = 0; return; }
    }
    alive[s] = 1;
}
'''
FERMAT = r'''
// Base-2 Fermat test for numbers of up to 32*NL bits, in Montgomery form on 32-bit limbs.
typedef unsigned int u32;
typedef unsigned long long u64;

__device__ void addmul64(u32* acc, const u32* a, u64 b) {          // acc += a * b
    u32 b0 = (u32)b, b1 = (u32)(b >> 32);
    u64 c = 0;
    for (int j = 0; j < NL; j++) { u64 s = (u64)a[j] * b0 + acc[j] + c; acc[j] = (u32)s; c = s >> 32; }
    c = 0;
    for (int j = 0; j + 1 < NL; j++) { u64 s = (u64)a[j] * b1 + acc[j + 1] + c; acc[j + 1] = (u32)s; c = s >> 32; }
}
__device__ int geq(const u32* a, const u32* b) {
    for (int j = NL - 1; j >= 0; j--) { if (a[j] != b[j]) return a[j] > b[j]; }
    return 1;
}
__device__ void sub(u32* a, const u32* b) {
    u64 br = 0;
    for (int j = 0; j < NL; j++) { u64 d = (u64)a[j] - b[j] - br; a[j] = (u32)d; br = (d >> 32) & 1; }
}
__device__ void dbl(u32* x, const u32* m) {                         // x = 2x mod m
    u32 carry = 0;
    for (int j = 0; j < NL; j++) { u32 v = x[j]; x[j] = (v << 1) | carry; carry = v >> 31; }
    if (carry || geq(x, m)) sub(x, m);
}
__device__ void montsqr(u32* x, const u32* m, u32 ninv) {           // x = x*x/R mod m
    u32 t[NL + 2];
    for (int j = 0; j < NL + 2; j++) t[j] = 0;
    for (int i = 0; i < NL; i++) {
        u64 c = 0; u32 bi = x[i];
        for (int j = 0; j < NL; j++) { u64 s = (u64)x[j] * bi + t[j] + c; t[j] = (u32)s; c = s >> 32; }
        u64 s = (u64)t[NL] + c; t[NL] = (u32)s; t[NL + 1] = (u32)(s >> 32);
        u32 q = t[0] * ninv;
        c = ((u64)q * m[0] + t[0]) >> 32;
        for (int j = 1; j < NL; j++) { s = (u64)q * m[j] + t[j] + c; t[j - 1] = (u32)s; c = s >> 32; }
        s = (u64)t[NL] + c; t[NL - 1] = (u32)s; t[NL] = t[NL + 1] + (u32)(s >> 32);
    }
    if (t[NL] || geq(t, m)) sub(t, m);
    for (int j = 0; j < NL; j++) x[j] = t[j];
}
__device__ int fermat2(const u32* m) {                               // 2^(m-1) = 1 (mod m)?  m odd, m > 2
    u32 inv = m[0];
    for (int i = 0; i < 5; i++) inv *= 2 - m[0] * inv;
    u32 ninv = 0u - inv;
    u32 one[NL], x[NL];
    for (int j = 0; j < NL; j++) one[j] = 0;
    one[0] = 1;
    for (int i = 0; i < 32 * NL; i++) dbl(one, m);                  // R mod m
    for (int j = 0; j < NL; j++) x[j] = one[j];
    dbl(x, m);                                                       // 2 in Montgomery form
    int top = 32 * NL - 1;
    while (top > 0 && !((m[top >> 5] >> (top & 31)) & 1)) top--;
    for (int b = top - 1; b >= 0; b--) {                             // exponent m-1: bits of m, bit 0 cleared
        montsqr(x, m, ninv);
        if (b > 0 && ((m[b >> 5] >> (b & 31)) & 1)) dbl(x, m);
    }
    for (int j = 0; j < NL; j++) if (x[j] != one[j]) return 0;
    return 1;
}

// One thread per candidate: build n = A0 + L*(M2*u1 + M1*u2 - wrap*M), test n + each offset in turn.
extern "C" __global__ void tfermat(const int* sel_i, const int* sel_j, const long long* u1,
        const long long* u2, const int* thr, const u32* cA0, const u32* cLM2, const u32* cLM1,
        const u32* cLM, const int* offs, int K, int n, unsigned char* pass) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    int i = sel_i[s], j = sel_j[s];
    u32 v[NL];
    for (int l = 0; l < NL; l++) v[l] = cA0[l];
    addmul64(v, cLM2, (u64)u1[i]);
    addmul64(v, cLM1, (u64)u2[j]);
    if (j >= thr[i]) sub(v, cLM);
    int prev = 0;
    for (int k = 0; k < K; k++) {
        u64 c = (u64)(offs[k] - prev);
        prev = offs[k];
        for (int l = 0; l < NL && c; l++) { u64 t = (u64)v[l] + c; v[l] = (u32)t; c = t >> 32; }
        if (!fermat2(v)) { pass[s] = 0; return; }
    }
    pass[s] = 1;
}
'''
_mod = cp.RawModule(code=KERNEL)
_fn = {}


def k_tsieve(*args):
    if "f" not in _fn:
        _fn["f"] = _mod.get_function("tsieve")
    return _fn["f"](*args)


def k_fermat(nl):
    if nl not in _fn:
        _fn[nl] = cp.RawModule(code=FERMAT, options=(f"-DNL={nl}",)).get_function("tfermat")
    return _fn[nl]


def limbs(x, nl):
    return np.array([(x >> (32 * i)) & 0xFFFFFFFF for i in range(nl)], np.uint32)


def pattern_ok(offsets, p):
    ok = np.ones(p, bool)
    for h in offsets:
        ok[(-h) % p] = False
    return ok


def test_batch(job):
    """CPU worker: rebuild each n and test the cluster members one by one (base-2 Fermat)."""
    u1, u2, wrap, a0, big_l, m1, m2, offsets = job
    m = m1 * m2
    found, tests = [], 0
    for x, y, w in zip(u1.tolist(), u2.tolist(), wrap.tolist()):
        n = a0 + big_l * (m2 * x + m1 * y - (m if w else 0))
        for h in offsets:
            v = n + h
            tests += 1
            if pow(2, v - 1, v) != 1:
                break
        else:
            found.append(n)
    return found, tests


class TupleSearch(Search):
    def __init__(self, offsets, g1, g2, masks, sieve_to=20000, **kw):
        self.H = list(offsets)
        old, gq.SCORE_P = gq.SCORE_P, sieve_to
        try:
            super().__init__(g1, g2, masks, **kw)
        finally:
            gq.SCORE_P = old
        assert self.sp[-1] < 30000
        self.d_ok = cp.asarray(np.concatenate([self.ok(p) for p in self.sp]).astype(np.uint8))
        self.mask_keep = math.prod(float(self.ok(q).mean()) for q in self.qs)
        bits = (2 * self.L * self.M + self.A0 + 1000).bit_length() + 1
        self.nl = max(2, -(-bits // 32))
        assert self.nl <= 8
        self.d_lim = [cp.asarray(limbs(x, self.nl)) for x in
                      (self.A0, self.L * self.M2, self.L * self.M1, self.L * self.M)]
        self.d_offs = cp.asarray(np.array(self.H, np.int32))

    def gpu_fermat(self, ii, jj, u1b, thrb, k=None):
        """1 where n + offset passes a base-2 Fermat test for each of the first k offsets."""
        n = len(ii)
        out = cp.zeros(n, cp.uint8)
        k_fermat(self.nl)(*grid(n, 128), (ii, jj, u1b, self.d_u2, thrb, *self.d_lim, self.d_offs,
                                         np.int32(len(self.H) if k is None else k), np.int32(n), out))
        return out

    def dodge_a(self, p):
        return pattern_ok(self.H, p)

    def logtab_a(self, p):
        return np.zeros(p, np.float32)

    def chance(self, limit=10 ** 6):
        """Estimated chance that a candidate surviving both GPU sieves is a full cluster (Hardy-Littlewood)."""
        k = len(self.H)
        done = set(self.forced + self.g1 + self.g1_outer + self.g2 + self.qs + self.sp)
        log_n = math.log(self.A0 + self.L * self.M)
        s = -k * math.log(log_n)
        for p in small_primes(limit):
            nu = len({h % p for h in self.H})
            s -= k * math.log(1 - 1 / p)
            if p not in done:
                s += math.log(1 - nu / p)
        return math.exp(s)

    def hunt(self, seconds, workers=10, cap=1 << 23, progress=True, gpu_test=False):
        K, W = len(self.qs), self.W
        batch = max(1, min(self.n_in, int(cap / 2 / (self.n2 * self.mask_keep)), (1 << 30) // W))
        counter = cp.zeros(1, cp.uint32)
        out_i, out_j = cp.empty(cap, cp.int32), cp.empty(cap, cp.int32)
        alive = cp.empty(cap, cp.uint8)
        consts = (self.A0, self.L, self.M1, self.M2, self.H)
        found, pending = [], []
        stats = {"pairings": 0, "after_patterns": 0, "to_cpu": 0, "tests": 0}

        def collect(block):
            while pending and (block or pending[0].ready()):
                f, t = pending.pop(0).get()
                found.extend(f)
                stats["tests"] += t
                block = block and len(pending) > 2 * workers

        t0 = last = time.perf_counter()
        stop = False
        pool = None if gpu_test else Pool(workers)
        try:
            for c in self.outer:
                for start in range(0, self.n_in, batch):
                    if time.perf_counter() - t0 > seconds:
                        stop = True
                        break
                    u1b = (self.d_base[start:start + batch] + int(c)) % self.M1
                    thrb = self.thresholds(u1b)
                    n = len(u1b)
                    a1 = ((u1b[:, None] % self.d_q64[None, :]) * self.m2q[None, :]
                          % self.d_q64[None, :]).astype(cp.uint16)
                    counter[0] = 0
                    gq.K_SIEVE(*grid(n * W), (self.masks, self.d_rowoff, self.d_qs, self.d_Mq, a1, thrb,
                                              np.int32(K), np.int32(W), np.int64(n * W), counter,
                                              np.uint32(cap), out_i, out_j))
                    ns = int(counter[0])
                    if ns > cap:
                        raise RuntimeError(f"survivor buffer too small: {ns} > {cap}")
                    stats["pairings"] += n * self.n2
                    stats["after_patterns"] += ns
                    if ns:
                        k_tsieve(*grid(ns), (out_i, out_j, u1b, self.d_u2, thrb, self.d_sp, self.d_c32,
                                             self.d_m1p, self.d_m2p, self.d_Mp, self.d_toff, self.d_ok,
                                             np.int32(len(self.sp)), np.int32(ns), alive))
                        sel = cp.nonzero(alive[:ns])[0]
                        if len(sel) and gpu_test:
                            ii, jj = out_i[sel], out_j[sel]
                            stats["to_cpu"] += len(sel)
                            hit = cp.nonzero(self.gpu_fermat(ii, jj, u1b, thrb))[0]
                            if len(hit):
                                ii, jj = ii[hit], jj[hit]
                                for x, y, w in zip(cp.asnumpy(u1b[ii]).tolist(), cp.asnumpy(self.d_u2[jj]).tolist(),
                                                   cp.asnumpy(jj >= thrb[ii]).tolist()):
                                    found.append(self.value(x, y, w))
                        elif len(sel):
                            ii, jj = out_i[sel], out_j[sel]
                            x, y = cp.asnumpy(u1b[ii]), cp.asnumpy(self.d_u2[jj])
                            w = cp.asnumpy(jj >= thrb[ii])
                            stats["to_cpu"] += len(x)
                            for lo in range(0, len(x), 20000):
                                pending.append(pool.apply_async(
                                    test_batch, ((x[lo:lo + 20000], y[lo:lo + 20000], w[lo:lo + 20000]) + consts,)))
                    collect(len(pending) > 4 * workers)
                    now = time.perf_counter()
                    if progress and now - last > 20:
                        last = now
                        print(f"  {now - t0:5.0f}s  {stats['pairings']:.3e} pairings, {stats['to_cpu']:,} to CPU, "
                              f"{len(found):,} clusters", flush=True)
                if stop:
                    break
            while pending:
                collect(True)
        finally:
            if pool is not None:
                pool.close()
                pool.join()
        stats["seconds"] = time.perf_counter() - t0
        return found, stats

    def fermat_matches_python(self, samples=20000, seed=5):
        """Compare the GPU Fermat verdict with Python's pow on random candidates of this search."""
        rng = np.random.default_rng(seed)
        take = min(self.n_in, 4096)
        u1b = (self.d_base[:take] + int(self.outer[0])) % self.M1
        thrb = self.thresholds(u1b)
        ii = cp.asarray(rng.integers(0, take, samples).astype(np.int32))
        jj = cp.asarray(rng.integers(0, self.n2, samples).astype(np.int32))
        got = cp.asnumpy(self.gpu_fermat(ii, jj, u1b, thrb, k=1))
        xs, ys = cp.asnumpy(u1b[ii]).tolist(), cp.asnumpy(self.d_u2[jj]).tolist()
        ws = cp.asnumpy(jj >= thrb[ii]).tolist()
        bad = passed = 0
        for g, x, y, w in zip(got.tolist(), xs, ys, ws):
            n = self.value(x, y, w)
            ref = pow(2, n - 1, n) == 1
            passed += ref
            bad += bool(g) != ref
        return samples, passed, bad


def make_search(k, digits, sieve_to=20000, seed=0, n2_max=3e6, n1_max=2e7, mask_bytes=3.0e9):
    """Pick forced primes and CRT groups so that n has about `digits` digits."""
    H = PATTERNS[k]
    ps = small_primes(5000)
    cnt = {p: int(pattern_ok(H, p).sum()) for p in ps}
    assert all(cnt[p] > 0 for p in ps), "pattern is not admissible"
    best = None
    for nf in range(3, 40):                      # how many primes to force
        rest = ps[nf:]
        g2, n2 = [], 1
        while n2 * cnt[rest[len(g2)]] <= n2_max:
            n2 *= cnt[rest[len(g2)]]
            g2.append(rest[len(g2)])
        r1 = rest[len(g2):]
        g1, n1 = [], 1
        while n1 * cnt[r1[len(g1)]] <= n1_max:
            n1 *= cnt[r1[len(g1)]]
            g1.append(r1[len(g1)])
        outer = r1[len(g1):len(g1) + 2]
        size = math.prod(ps[:nf]) * math.prod(g2 + g1 + outer)
        if len(str(size)) >= digits:
            best = (ps[:nf], g1, g2, outer)
            break
    forced, g1, g2, outer = best
    top = outer[-1]
    words = (math.prod(cnt[p] for p in g2) + 63) // 64
    masks, rows = [], 0
    for p in ps:
        if p > top:
            if (rows + p) * words * 8 > mask_bytes or len(masks) >= 60:
                break
            masks.append(p)
            rows += p
    return TupleSearch(H, g1, g2, masks, sieve_to=sieve_to, forced=forced, g1_outer=outer, seed=seed,
                       label=f"tuple{k}_{digits}")


def verify(found, offsets, limit=400):
    from cypari import pari
    bad = 0
    for n in found[:limit]:
        bad += not all(bool(pari(f"isprime({n + h})")) for h in offsets)
    return min(len(found), limit), bad


# ------------------------------------------------------------------ CPU baseline
def cpu_sieve_worker(job):
    """Standard wheel sieve for the same pattern in numpy, then the same Fermat tests."""
    offsets, digits, bound, seconds, seed = job
    rng = random.Random(seed)
    wheel = 2310
    res = [r for r in range(wheel) if all((r + h) % p for h in offsets for p in (2, 3, 5, 7, 11))]
    pr = np.array([p for p in small_primes(bound) if p > 11], np.int64)
    inv = np.array([pow(wheel, -1, int(p)) for p in pr], np.int64)
    width = 1 << 18
    small = pr < width
    n0 = rng.randrange(10 ** (digits - 1), 9 * 10 ** (digits - 1)) // wheel * wheel
    found, tests, covered = [], 0, 0
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < seconds:
        n0p = gq.big_mod(n0, pr.astype(np.uint32)).astype(np.int64)
        for r in res:
            arr = np.ones(width, bool)
            for h in offsets:
                off = (-(n0p + r + h) * inv) % pr
                hit = off[~small]
                arr[hit[hit < width]] = False
                for p, o in zip(pr[small].tolist(), off[small].tolist()):
                    arr[o::p] = False
            for i in np.nonzero(arr)[0].tolist():
                n = n0 + wheel * i + r
                for h in offsets:
                    v = n + h
                    tests += 1
                    if pow(2, v - 1, v) != 1:
                        break
                else:
                    found.append(n)
        covered += wheel * width
        n0 += wheel * width
    return found, tests, covered, time.perf_counter() - t0


def selftest():
    H = PATTERNS[6]
    s = TupleSearch(H, [17, 19], [11, 13], [29, 31, 37], sieve_to=3000, forced=[2, 3, 5, 7], g1_outer=[23], seed=3)
    found, stats = s.hunt(60, workers=4, progress=False)
    from families import is_prime
    ref = [n for n in range(s.A0, s.A0 + s.L * s.M, s.L) if n > 3100 and all(is_prime(n + h) for h in H)]
    got = sorted(n for n in found if n > 3100)
    same = got == ref
    print(f"sextuplets below {s.L * s.M:,} on this progression: GPU pipeline {len(got)}, one-by-one {len(ref)} "
          f"-> {'identical' if same else 'MISMATCH'}")
    found2, _ = s.hunt(60, progress=False, gpu_test=True)
    got2 = sorted(n for n in found2 if n > 3100)
    same2 = got2 == ref
    print(f"same search with the primality test on the GPU: {len(got2)} -> {'identical' if same2 else 'MISMATCH'}")
    ok = same and same2
    for k, digits in ((6, 31), (16, 36), (14, 51)):
        t = make_search(k, digits, sieve_to=3000)
        n, passed, bad = t.fermat_matches_python()
        ok &= bad == 0
        print(f"GPU Fermat test vs Python, {len(str(t.A0 + t.L * t.M))}-digit numbers ({32 * t.nl}-bit arithmetic): "
              f"{n - bad:,} of {n:,} verdicts agree ({passed:,} passed) -> {'ok' if bad == 0 else 'MISMATCH'}")
        del t
        cp.get_default_memory_pool().free_all_blocks()
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def race2(seconds=60.0, sieve_to=4000):
    """Same target as `race`, with the primality test on the GPU."""
    H = PATTERNS[6]
    s = make_search(6, 31, sieve_to=sieve_to)
    digits = len(str(s.A0 + s.L * s.M))
    found, st = s.hunt(seconds, gpu_test=True)
    checked, bad = verify(found, H)
    rate = len(found) / st["seconds"]
    print(f"GPU pipeline with GPU test, second sieve to {s.sp[-1]:,}: {len(found):,} sextuplets of {digits} digits in "
          f"{st['seconds']:.0f}s = {rate:.1f}/s  ({st['pairings']:.2e} pairings, {st['to_cpu']:,} candidates "
          f"tested on the GPU); PARI proved {checked - bad} of {checked} checked", flush=True)
    with open(os.path.join(OUT, "tuples_race.json")) as f:
        prev = json.load(f)
    cpu = prev["cpu"]["rate"]
    ratio = rate / cpu
    ok = ratio >= 10 and bad == 0
    print(f"12B  {rate:.1f}/s vs best CPU sieve {cpu:.2f}/s (measured in the first race) = {ratio:.0f}x  -> "
          f"{'PASS' if ok else 'FAIL'}")
    prev["gpu_test"] = {"found": len(found), **st, "rate": rate, "sieve_to": s.sp[-1], "proved": checked - bad,
                        "checked": checked, "ratio": ratio, "12B": bool(ok)}
    with open(os.path.join(OUT, "tuples_race.json"), "w") as f:
        json.dump(prev, f, indent=2)


def race(seconds=60.0, workers=10):
    os.makedirs(OUT, exist_ok=True)
    H = PATTERNS[6]
    s = make_search(6, 31)
    digits = len(str(s.A0 + s.L * s.M))
    print(f"sextuplets of about {digits} digits; forced primes up to {s.forced[-1]}, groups {s.g2} x {s.g1} x "
          f"{s.g1_outer}, bit patterns {s.qs[0]}..{s.qs[-1]}, second sieve to {s.sp[-1]:,}", flush=True)
    found, st = s.hunt(seconds, workers=workers)
    checked, bad = verify(found, H)
    gpu_rate = len(found) / st["seconds"]
    print(f"GPU pipeline: {len(found):,} sextuplets in {st['seconds']:.0f}s = {gpu_rate:.1f}/s  "
          f"({st['pairings']:.2e} pairings, {st['to_cpu']:,} sent to CPU, {st['tests']:,} tests); "
          f"PARI proved {checked - bad} of {checked} checked", flush=True)
    best = None
    for bound in (10 ** 4, 10 ** 5, 10 ** 6):
        with Pool(workers) as pool:
            out = pool.map(cpu_sieve_worker, [(H, digits, bound, min(seconds, 40.0), 100 + w) for w in range(workers)])
        n_found = sum(len(o[0]) for o in out)
        secs = max(o[3] for o in out)
        rate = n_found / secs
        cov = sum(o[2] for o in out) / secs
        print(f"CPU sieve to {bound:>9,}: {n_found:,} sextuplets in {secs:.0f}s = {rate:.2f}/s "
              f"({cov:.2e} numbers covered per second)", flush=True)
        if best is None or rate > best["rate"]:
            best = {"bound": bound, "rate": rate, "found": n_found, "seconds": secs,
                    "sample": [o[0] for o in out if o[0]][:1]}
    c2, b2 = verify([n for part in best["sample"] for n in part], H)
    ratio = gpu_rate / max(best["rate"], 1e-9)
    ok = ratio >= 10 and bad == 0
    print(f"11B  GPU pipeline {gpu_rate:.1f}/s vs best CPU sieve {best['rate']:.2f}/s = {ratio:.0f}x  -> "
          f"{'PASS' if ok else 'FAIL'}")
    with open(os.path.join(OUT, "tuples_race.json"), "w") as f:
        json.dump({"digits": digits, "gpu": {"found": len(found), **st, "rate": gpu_rate, "proved": checked - bad,
                                             "checked": checked, "largest": max(found) if found else None},
                   "cpu": {k: v for k, v in best.items() if k != "sample"}, "ratio": ratio, "11B": bool(ok)}, f, indent=2)


def hunt(k, digits, minutes, sieve_to=4000):
    os.makedirs(OUT, exist_ok=True)
    H = PATTERNS[k]
    s = make_search(k, digits, sieve_to=sieve_to)
    s.hunt_gpu = True
    d = len(str(s.A0 + s.L * s.M))
    p = s.chance()
    print(f"{k}-tuplets of about {d} digits; forced to {s.forced[-1]}, groups {s.g2} x {s.g1} x {s.g1_outer}, "
          f"bit patterns {s.qs[0]}..{s.qs[-1]}, second sieve to {s.sp[-1]:,}\n"
          f"  estimated chance per candidate reaching the CPU: {p:.2e}", flush=True)
    found, st = s.hunt(minutes * 60, gpu_test=True)
    checked, bad = verify(found, H)
    print(f"{len(found)} clusters in {st['seconds']:.0f}s; {st['pairings']:.3e} pairings, {st['to_cpu']:,} tested "
          f"(expected clusters from the estimate: {st['to_cpu'] * p:.2f}); PARI proved {checked - bad} of {checked}")
    for n in sorted(found)[-5:]:
        print(" ", n, f"({len(str(n))} digits)")
    with open(os.path.join(OUT, f"tuples_{k}_{digits}.json"), "w") as f:
        json.dump({"k": k, "offsets": H, "digits": d, "found": sorted(found), "stats": st, "chance": p,
                   "proved": checked - bad}, f, indent=2)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        sys.exit(0 if selftest() else 1)
    elif a[:1] == ["race"]:
        race(float(a[1]) if len(a) > 1 else 60.0)
    elif a[:1] == ["race2"]:
        race2(float(a[1]) if len(a) > 1 else 60.0, int(a[2]) if len(a) > 2 else 4000)
    elif a[:1] == ["hunt"] and len(a) >= 4:
        hunt(int(a[1]), int(a[2]), float(a[3]), int(a[4]) if len(a) > 4 else 4000)
    elif a[:1] == ["estimate"] and len(a) >= 3:
        s = make_search(int(a[1]), int(a[2]))
        print(f"{a[1]}-tuplets, {len(str(s.A0 + s.L * s.M))} digits: chance per CPU candidate {s.chance():.3e}; "
              f"{s.pairings:.3e} pairings available; bit patterns keep {s.mask_keep:.3f}")
    else:
        print(__doc__)
