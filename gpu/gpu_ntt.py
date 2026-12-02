"""Round 24: squaring huge numbers with an exact transform (a number-theoretic transform), as one GPU routine.

The number is cut into digits of W bits. The digits are transformed modulo the prime
P = 2^64 - 2^32 + 1 (a length-2^LG transform exists because 2^32 divides P - 1), every transformed value is
squared, and the result is transformed back; carrying then gives the square exactly. Nothing is rounded:
every coefficient of the true square is below P.

To keep memory traffic down, several transform stages are done at a time on 2^R values held in registers
(R = 4: sixteen values, four stages). Forward transform: decimation in frequency; inverse: decimation in
time; so no reordering of the data is needed.

Memory layout as in gpu_proven_big.py: value j of candidate s is at [j * count + s].

Pass/fail criteria are fixed in TESTS.md (round 24, test 33).

  python gpu/gpu_ntt.py selftest      test 33A (exactness against Python)
  python gpu/gpu_ntt.py bench         test 33B (time per squaring step against the present program)
"""
import json
import os
import sys
import time

import numpy as np

import _paths
import gpu_under as gu
from gpu_under import cp, pt

OUT = pt.OUT
sys.set_int_max_str_digits(0)
P = (1 << 64) - (1 << 32) + 1
RADIX = 4                    # transform stages per pass

KERNEL = r'''
typedef unsigned int u32;
typedef unsigned long long u64;
#define P 0xFFFFFFFF00000001ULL
#define EPS 0xFFFFFFFFULL
#define NN (1 << LG)

__device__ __forceinline__ u64 gadd(u64 a, u64 b) { u64 s = a + b; if (s < a) s += EPS; if (s >= P) s -= P; return s; }
__device__ __forceinline__ u64 gsub(u64 a, u64 b) { u64 d = a - b; if (a < b) d += P; return d; }
__device__ __forceinline__ u64 gmul(u64 a, u64 b) {            // 2^64 = 2^32 - 1 and 2^96 = -1 (mod P)
    u64 lo = a * b, hi = __umul64hi(a, b);
    u64 hh = hi >> 32, hl = hi & EPS;
    u64 t = lo - hh; if (lo < hh) t -= EPS;
    u64 m = hl * EPS;
    u64 r = t + m; if (r < m) r += EPS;
    if (r >= P) r -= P;
    return r;
}

struct W64 { u64* p; size_t st; __device__ __forceinline__ u64& operator[](size_t j) const { return p[j * st]; } };

// R stages of the forward transform at once: half-lengths h, h/2, ..., h >> (R-1).
template <int R> __device__ __forceinline__ void dif(W64 x, int h, const u64* tw, bool square, u64 ninv) {
    const int G = 1 << R;
    const int q = h >> (R - 1);
    for (int k = 0; k < NN; k += 2 * h)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = G >> (r + 1);
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 u = a[lb + lj], v = a[lb + lj + H];
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gmul(gsub(u, v), tw[(j + lj * q) * step]);
                    }
            }
            if (square) for (int t = 0; t < G; t++) a[t] = gmul(gmul(a[t], a[t]), ninv);
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// R stages of the inverse transform at once: half-lengths q, 2q, ..., q << (R-1).
template <int R> __device__ __forceinline__ void dit(W64 x, int q, const u64* tw) {
    const int G = 1 << R;
    for (int k = 0; k < NN; k += G * q)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = 1 << r;
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 u = a[lb + lj], v = gmul(a[lb + lj + H], tw[(j + lj * q) * step]);
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gsub(u, v);
                    }
            }
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// out (2*NL limbs) = xs (NL limbs) squared. x: NN 64-bit words of work space. All three are strided by `st`.
__device__ void ntt_square(const u32* xs, W64 x, u32* out, size_t st, const u64* tw, const u64* twi, u64 ninv) {
    const u64 mask = (1ULL << WB) - 1ULL;
    for (int d = 0; d < NN; d++) {
        u64 v = 0;
        if (d < ND) {
            int o = d * WB, i = o >> 5, sh = o & 31;
            u64 lo = xs[(size_t)i * st], hi = (i + 1 < NL) ? xs[(size_t)(i + 1) * st] : 0u;
            v = (((hi << 32) | lo) >> sh) & mask;
        }
        x[d] = v;
    }
    FORWARD
    INVERSE
    u64 acc = 0, buf = 0;
    int nb = 0, oi = 0;
    for (int d = 0; d < 2 * ND && oi < 2 * NL; d++) {
        acc += x[d];
        buf |= (acc & mask) << nb; nb += WB; acc >>= WB;
        while (nb >= 32 && oi < 2 * NL) { out[(size_t)oi * st] = (u32)buf; oi++; buf >>= 32; nb -= 32; }
    }
    while (oi < 2 * NL) { out[(size_t)oi * st] = (u32)buf; oi++; buf >>= 32; }
}

extern "C" __global__ void ntt_sqr(const u32* xs, u64* work, u32* out, const u64* tw, const u64* twi, u64 ninv, int count) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    W64 x; x.p = work + s; x.st = (size_t)count;
    ntt_square(xs + s, x, out + s, (size_t)count, tw, twi, ninv);
}
'''


def params(nl):
    """Smallest transform length 2^LG and a digit size W (bits) that fit: twice the digits within the length, coefficients below 2^62."""
    bits = 32 * nl
    for lg in range(8, 27):
        for w in range(8, 33):
            nd = -(-bits // w)
            if 2 * nd <= (1 << lg) and nd * (1 << (2 * w)) < (1 << 62):
                return lg, w, nd
    raise ValueError(nl)


def schedule(lg, radix=None):
    """Stages per pass, e.g. 15 -> [4, 4, 4, 3]."""
    radix = radix or RADIX
    k = -(-lg // radix)                                        # passes; the stages are shared out evenly, 13 -> [4, 3, 3, 3]
    return [lg // k + (1 if i < lg % k else 0) for i in range(k)]


def source(nl, radix=None):
    lg, w, nd = params(nl)
    sched = schedule(lg, radix)
    fwd, h = [], (1 << lg) >> 1
    for i, r in enumerate(sched):
        fwd.append(f"dif<{r}>(x, {h}, tw, {'true' if i == len(sched) - 1 else 'false'}, ninv);")
        h >>= r
    inv, q = [], 1
    for r in reversed(sched):
        inv.append(f"dit<{r}>(x, {q}, twi);")
        q <<= r
    code = KERNEL.replace("FORWARD", " ".join(fwd)).replace("INVERSE", " ".join(inv))
    return code, (f"-DNL={nl}", f"-DLG={lg}", f"-DWB={w}", f"-DND={nd}")


def tables(lg):
    n = 1 << lg
    om = pow(7, (P - 1) // n, P)                               # 7 generates the multiplicative group modulo P
    omi = pow(om, P - 2, P)
    tw, twi, a, b = [], [], 1, 1
    for _ in range(n // 2):
        tw.append(a)
        twi.append(b)
        a, b = a * om % P, b * omi % P
    return cp.asarray(np.array(tw, dtype=np.uint64)), cp.asarray(np.array(twi, dtype=np.uint64)), pow(n, P - 2, P)


class Squarer:
    def __init__(self, nl, radix=None):
        self.nl = nl
        self.lg, self.w, self.nd = params(nl)
        code, opts = source(nl, radix)
        self.k = cp.RawModule(code=code, options=opts).get_function("ntt_sqr")
        self.tw, self.twi, self.ninv = tables(self.lg)

    def square(self, xs, tpb=128):
        """xs: (NL, count) uint32, limb-major. Returns (2*NL, count)."""
        count = xs.shape[1]
        work = cp.empty((1 << self.lg, count), cp.uint64)
        out = cp.empty((2 * self.nl, count), cp.uint32)
        self.k(*gu.grid(count, tpb), (xs, work, out, self.tw, self.twi, np.uint64(self.ninv), np.int32(count)))
        return out


def to_int(col):
    return int.from_bytes(np.ascontiguousarray(col).astype("<u4").tobytes(), "little")


def selftest(count=2000):
    ok = True
    rng = np.random.default_rng(24)
    for nl in (1040, 3136, 10496):
        sq = Squarer(nl)
        xs = rng.integers(0, 1 << 32, size=(nl, count + 1), dtype=np.uint32)
        xs[:, count] = 0xFFFFFFFF                               # the worst case: every bit set
        t0 = time.perf_counter()
        got = cp.asnumpy(sq.square(cp.asarray(xs)))
        secs = time.perf_counter() - t0
        bad = sum(1 for s in range(count + 1) if to_int(got[:, s]) != to_int(xs[:, s]) ** 2)
        good = bad == 0
        ok &= good
        print(f"33A  {nl} limbs ({len(str(1 << (32 * nl))):,} digits): transform length 2^{sq.lg}, digits of {sq.w} bits; {count + 1:,} squares, {bad} differ from Python "
              f"(first launch {secs:.2f}s) -> {'PASS' if good else 'FAIL'}", flush=True)
    print("selftest:", "PASS" if ok else "FAIL")
    return ok


def time_square(nl, count, radix=None, tpb=128, reps=6):
    sq = Squarer(nl, radix)
    xs = cp.random.randint(0, 1 << 32, size=(nl, count), dtype=cp.uint32)
    work = cp.empty((1 << sq.lg, count), cp.uint64)
    out = cp.empty((2 * nl, count), cp.uint32)
    args = (xs, work, out, sq.tw, sq.twi, np.uint64(sq.ninv), np.int32(count))
    sq.k(*gu.grid(count, tpb), args)
    cp.cuda.Stream.null.synchronize()
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        sq.k(*gu.grid(count, tpb), args)
        cp.cuda.Stream.null.synchronize()
        best = min(best, time.perf_counter() - t0)
    del xs, work, out
    cp.get_default_memory_pool().free_all_blocks()
    return best


PRESENT = {1040: (4096, 0.00522), 3136: (8192, 0.0470), 10496: (8192, 0.327)}     # batch, seconds per step of gpu_proven_big.py (round 22)


def bench():
    rows = []
    for nl, (count, present) in PRESENT.items():
        for radix in (4, 3, 5):
            for tpb in (128, 64, 256):
                if radix != 4 and tpb != 128:
                    continue
                try:
                    secs = time_square(nl, count, radix, tpb)
                except Exception as exc:                        # noqa: BLE001
                    print(f"     {nl} limbs, {radix} stages a pass, {tpb} threads a block: refused ({type(exc).__name__})", flush=True)
                    continue
                rows.append({"limbs": nl, "batch": count, "stages_per_pass": radix, "tpb": tpb, "seconds_per_squaring": secs,
                             "present_seconds_per_step": present, "ratio": secs / present})
                print(f"     {nl} limbs, batch {count:,}, {radix} stages a pass, {tpb} threads a block: {secs * 1e3:8.2f} ms per squaring "
                      f"(present whole step {present * 1e3:.2f} ms; ratio {secs / present:.2f})", flush=True)
    best = {nl: min((r for r in rows if r["limbs"] == nl), key=lambda r: r["seconds_per_squaring"]) for nl in PRESENT}
    for nl, r in best.items():
        print(f"33B  {nl} limbs: best {r['seconds_per_squaring'] * 1e3:.2f} ms ({r['stages_per_pass']} stages a pass, {r['tpb']} threads a block) "
              f"against {r['present_seconds_per_step'] * 1e3:.2f} ms: {1 / r['ratio']:.2f} times faster", flush=True)
    good = best[10496]["ratio"] <= 2 / 3
    print(f"33B  pass mark: at most two thirds of the present step at 101,108 digits -> {'PASS' if good else 'FAIL'}", flush=True)
    with open(os.path.join(OUT, "gpu_ntt.json"), "w") as fh:
        json.dump({"rows": rows, "best": {str(k): v for k, v in best.items()}, "33B": bool(good)}, fh, indent=2)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "bench":
        bench()
