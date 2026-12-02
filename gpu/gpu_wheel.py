"""Round 28: a faster prime maker for the sieve beyond 10^9 (wheel and bit-packing).

The round 23 maker (gpu_trillion.Slices) keeps one byte for every odd number and lets every prime from 3 up strike.
Here:
  * only the numbers with no factor 2, 3 or 5 are kept, 8 of every 30, so one byte holds a block of 30 numbers
    (bit j of byte k stands for 30k + RES[j], RES = 1, 7, 11, 13, 17, 19, 23, 29);
  * 7, 11 and 13 are never struck: their combined pattern repeats every 7*11*13 = 1,001 bytes and is copied in;
  * primes from 17 to SMALL are struck by threads that each own a piece of the slice (no two threads touch the same
    word); larger primes by one thread each, clearing bits with atomic operations;
  * the surviving bits are counted and written out as positions j with p = L + 2j + 1, the form gpu_trillion.sieve
    and gpu_roof_ntt.deepen already take, so nothing downstream changes.

Pass/fail criteria are fixed in TESTS.md (round 28, tests 37A to 37C).

  python gpu/gpu_wheel.py selftest         37A (i) to 10^10 and 37A (ii)
  python gpu/gpu_wheel.py count HI         37A (i): counts at every power of ten up to HI (default 1e12)
  python gpu/gpu_wheel.py time old|new     37B: one maker, in this fresh process, over (10^9, 10^11]
  python gpu/gpu_wheel.py downstream       37C
"""
import json
import math
import os
import sys
import time

import numpy as np

import _paths
import gpu_deep as gd
import gpu_trillion as gt
import gpu_under as gu
from gpu_under import cp, pt

OUT = pt.OUT
NB = 1 << 22                 # bytes per slice: a slice covers 30 * 2^22 = 125,829,120 numbers
CHUNK = 256                  # 32-bit words owned by one thread of the small-prime kernel (30,720 numbers)
SMALL = 4096                 # primes below this are struck piece by piece; larger ones by one thread each
RES = (1, 7, 11, 13, 17, 19, 23, 29)

KERNEL = r'''
typedef unsigned int u32;
typedef unsigned long long u64;

// bit of the residue r = m mod 30 (0 where m has a factor 2, 3 or 5), and the wheel: from a multiplier k = RES[j] (mod 30)
// the next multiplier with no factor 2, 3 or 5 is k + GAP[j].
static const unsigned char BIT[30] = {0,1,0,0,0,0,0,2,0,0,0,4,0,8,0,0,0,16,0,32,0,0,0,64,0,0,0,0,0,128};
static const unsigned char NEXTK[30] = {1,6,5,4,3,2,1,4,3,2,1,2,1,4,3,2,1,2,1,4,3,2,1,6,5,4,3,2,1,2};
static const unsigned char RESV[8] = {1,7,11,13,17,19,23,29};

// Copy the pattern of 7, 11 and 13 into the slice. Word w holds bytes 4w .. 4w+3; byte k stands for B + 30k .. B + 30k + 29.
extern "C" __global__ void fill(const unsigned char* pattern, u64 byte0, int nwords, u32* flags) {
    int w = blockIdx.x * blockDim.x + threadIdx.x;
    if (w >= nwords) return;
    u32 start = (u32)((byte0 + 4ULL * (u64)w) % 1001ULL), v = 0;
    for (int j = 0; j < 4; j++) { v |= (u32)pattern[start] << (8 * j); start++; if (start == 1001u) start = 0; }
    flags[w] = v;
}

// Primes from 17 to SMALL: thread t owns words [t*CHUNK, (t+1)*CHUNK) and strikes every multiple that falls there.
extern "C" __global__ void strike_small(const u32* ps, int count, u64 B, int nwords, u32* flags) {
    u64 w0 = ((u64)blockIdx.x * blockDim.x + threadIdx.x) * CHUNK;
    if (w0 >= (u64)nwords) return;
    u64 w1 = w0 + CHUNK; if (w1 > (u64)nwords) w1 = nwords;
    u64 lo = B + 120ULL * w0, hi = B + 120ULL * w1;            // this piece is the numbers lo <= m < hi
    for (int i = 0; i < count; i++) {
        u64 p = ps[i];
        u64 k = (lo + p - 1) / p;                              // the first multiplier with p*k >= lo
        u32 r = (u32)(k % 30ULL);
        if (!BIT[r]) { k += NEXTK[r]; r = (u32)(k % 30ULL); }
        for (u64 m = p * k; m < hi; ) {
            u64 off = m - B, q = off / 30ULL;
            flags[q >> 2] &= ~((u32)BIT[off - 30ULL * q] << (8 * (q & 3ULL)));
            u32 g = NEXTK[r];
            m += p * g; r += g; if (r >= 30u) r -= 30u;
        }
    }
}

// Primes above SMALL: one thread per prime, over the whole slice. Several threads can meet in one word, so the bits are
// cleared atomically.
extern "C" __global__ void strike_big(const u32* ps, int count, u64 B, int nwords, u32* flags) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u64 p = ps[i], hi = B + 120ULL * (u64)nwords;
    u64 k = (B + p - 1) / p;
    u32 r = (u32)(k % 30ULL);
    if (!BIT[r]) { k += NEXTK[r]; r = (u32)(k % 30ULL); }
    for (u64 m = p * k; m < hi; ) {
        u64 off = m - B, q = off / 30ULL;
        atomicAnd(&flags[q >> 2], ~((u32)BIT[off - 30ULL * q] << (8 * (q & 3ULL))));
        u32 g = NEXTK[r];
        m += p * g; r += g; if (r >= 30u) r -= 30u;
    }
}

// Clear the bits of numbers outside (lo, hi], then count what is left in each word.
extern "C" __global__ void clip_count(u64 B, u64 lo, u64 hi, int nwords, u32* flags, int* counts) {
    int w = blockIdx.x * blockDim.x + threadIdx.x;
    if (w >= nwords) return;
    u64 first = B + 120ULL * (u64)w;
    u32 v = flags[w];
    if (first <= lo || first + 120ULL > hi) {
        for (int t = 0; t < 32; t++) {
            u64 m = first + 30ULL * (u64)(t >> 3) + RESV[t & 7];
            if (m <= lo || m > hi) v &= ~(1u << t);
        }
        flags[w] = v;
    }
    counts[w] = __popc(v);
}

// Write the primes of each word, in increasing order, as positions j with p = B + 2j + 1.
extern "C" __global__ void emit(const u32* flags, const long long* offs, int nwords, long long* out) {
    int w = blockIdx.x * blockDim.x + threadIdx.x;
    if (w >= nwords) return;
    u32 v = flags[w];
    long long o = offs[w];
    while (v) {
        int t = __ffs(v) - 1;
        v &= v - 1u;
        out[o++] = (long long)((120ULL * (u64)w + 30ULL * (u64)(t >> 3) + RESV[t & 7] - 1ULL) >> 1);
    }
}
'''
_mod = None


def kernels():
    global _mod
    if _mod is None:
        mod = cp.RawModule(code=KERNEL, options=(f"-DCHUNK={CHUNK}",))
        _mod = {k: mod.get_function(k) for k in ("fill", "strike_small", "strike_big", "clip_count", "emit")}
    return _mod


def pattern():
    """1,001 bytes: bit j of byte k is set when 30k + RES[j] has no factor 7, 11 or 13."""
    pat = np.zeros(1001, np.uint8)
    for k in range(1001):
        for j, r in enumerate(RES):
            m = 30 * k + r
            if m % 7 and m % 11 and m % 13:
                pat[k] |= 1 << j
    return pat


class WheelSlices:
    """The primes of (lo, hi], one slice at a time, as positions j with p = L + 2j + 1. Same interface as gpu_trillion.Slices."""

    def __init__(self, hi):
        base = gd.primes_upto(10 ** 9)
        base = base[(base >= 17) & (base <= math.isqrt(hi) + 1)]
        self.small, self.big = cp.asarray(base[base < SMALL]), cp.asarray(base[base >= SMALL])
        self.pattern = cp.asarray(pattern())
        self.flags = cp.empty(NB // 4, cp.uint32)
        self.counts = cp.empty(NB // 4, cp.int32)
        self.k = kernels()
        self.t_sieve = self.t_pack = 0.0

    def run(self, lo, hi):
        assert lo % 2 == 0 and hi % 2 == 0 and lo >= 10 ** 9 and hi <= (math.isqrt(10 ** 18)) ** 2 and lo < hi
        B = lo - lo % 120                                      # slices start on a multiple of 120: whole words, and B is even
        k = self.k
        while B < hi:
            nwords = int(min(NB // 4, -(-(hi - B) // 120)))
            t0 = time.perf_counter()
            flags = self.flags[:nwords]
            k["fill"](*gu.grid(nwords, 256), (self.pattern, np.uint64(B // 30), np.int32(nwords), flags))
            if len(self.small):
                k["strike_small"](*gu.grid(-(-nwords // CHUNK), 128), (self.small, np.int32(len(self.small)), np.uint64(B), np.int32(nwords), flags))
            if len(self.big):
                k["strike_big"](*gu.grid(len(self.big), 128), (self.big, np.int32(len(self.big)), np.uint64(B), np.int32(nwords), flags))
            gt.sync()
            t1 = time.perf_counter()
            counts = self.counts[:nwords]
            k["clip_count"](*gu.grid(nwords, 256), (np.uint64(B), np.uint64(lo), np.uint64(hi), np.int32(nwords), flags, counts))
            ends = cp.cumsum(counts, dtype=cp.int64)
            total = int(ends[-1])
            offs = ends - counts
            idx = cp.empty(total, cp.int64)
            k["emit"](*gu.grid(nwords, 256), (flags, offs, np.int32(nwords), idx))
            gt.sync()
            self.t_sieve += t1 - t0
            self.t_pack += time.perf_counter() - t1
            yield B, idx
            B += 120 * nwords


def record(key, value):
    path = os.path.join(OUT, "gpu_wheel.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    with open(path, "w") as fh:
        json.dump(d, fh, indent=2)


def count(hi=10 ** 12):
    edges = [e for e in (10 ** 9, 10 ** 10, 10 ** 11, 10 ** 12, 10 ** 13) if e <= hi]
    sl = WheelSlices(hi)
    rows, ok, t0 = [], True, time.perf_counter()
    for lo, top in zip(edges[:-1], edges[1:]):
        n = sum(len(idx) for _, idx in sl.run(lo, top))
        want = gt.PI[top] - gt.PI[lo]
        ok &= n == want
        rows.append({"from": lo, "to": top, "primes": n, "known_count": want, "equal": n == want, "seconds_so_far": time.perf_counter() - t0,
                     "seconds_sieve": sl.t_sieve, "seconds_pack": sl.t_pack})
        print(f"37A(i)  primes in ({lo:.0e}, {top:.0e}]: {n:,} (known count {want:,}) -> {'equal' if n == want else 'DIFFERENT'}; "
              f"sieve {sl.t_sieve:,.1f}s, pack {sl.t_pack:,.1f}s so far", flush=True)
    record("count", {"rows": rows, "all_equal": bool(ok)})
    return ok


def same_lists():
    old, new = gt.Slices(10 ** 12), WheelSlices(10 ** 12)
    ok, rows = True, []
    for start in (10 ** 9, 10 ** 11, 10 ** 12 - 2 * 10 ** 8):
        stop = start + 10 ** 8
        a = cp.concatenate([cp.uint64(L) + 2 * idx.astype(cp.uint64) + 1 for L, idx in old.run(start, stop)])
        b = cp.concatenate([cp.uint64(L) + 2 * idx.astype(cp.uint64) + 1 for L, idx in new.run(start, stop)])
        same = len(a) == len(b) and bool((a == b).all())
        ok &= same
        rows.append({"from": start, "to": stop, "primes_old": int(len(a)), "primes_new": int(len(b)), "identical": same})
        print(f"37A(ii) primes of ({start:.3e}, {stop:.3e}]: present maker {len(a):,}, new maker {len(b):,}; identical lists: {same}", flush=True)
    record("same_lists", {"rows": rows, "all_identical": bool(ok)})
    return ok


def selftest():
    ok = same_lists()
    ok &= count(10 ** 10)
    print("selftest:", "PASS" if ok else "FAIL")
    return ok


def timing(which, lo=10 ** 9, hi=10 ** 11):
    sl = gt.Slices(hi) if which == "old" else WheelSlices(hi)
    n = sum(len(idx) for _, idx in sl.run(lo, lo + 2 * 10 ** 8))   # warm up: compile
    sl.t_sieve = sl.t_pack = 0.0
    t0 = time.perf_counter()
    n = sum(len(idx) for _, idx in sl.run(lo, hi))
    secs = time.perf_counter() - t0
    res = {"maker": which, "from": lo, "to": hi, "primes": int(n), "correct": n == gt.PI[hi] - gt.PI[lo], "seconds": secs,
           "seconds_sieve": sl.t_sieve, "seconds_pack": sl.t_pack}
    record(f"time_{which}", res)
    print(f"37B  {which} maker, ({lo:.0e}, {hi:.0e}]: {n:,} primes in {secs:.1f}s (sieve {sl.t_sieve:.1f}s, pack {sl.t_pack:.1f}s)", flush=True)
    path = os.path.join(OUT, "gpu_wheel.json")
    d = json.load(open(path))
    if "time_old" in d and "time_new" in d:
        ratio = d["time_old"]["seconds"] / d["time_new"]["seconds"]
        record("37B", {"times_faster": ratio, "pass": ratio >= 1.5})
        print(f"37B  new maker is {ratio:.2f} times faster -> {'PASS' if ratio >= 1.5 else 'FAIL'}", flush=True)
    return res


def downstream():
    import gpu_roof_ntt as gr
    f = gr.RoofNTT(1040)
    ns = cp.asnumpy(f.next_batch(20000))
    n0, W = int(ns[0]), int(ns[-1]) - int(ns[0]) + 1
    a, _, ta = gr.deepen(f, n0, W, 10 ** 9, 10 ** 11)
    b, _, tb = gr.deepen(f, n0, W, 10 ** 9, 10 ** 11, slices=WheelSlices(10 ** 11))
    pos = (ns - np.uint64(n0)).astype(np.int64)
    sa, sb = cp.asnumpy(a)[pos] != 0, cp.asnumpy(b)[pos] != 0
    same = bool((sa == sb).all())
    record("downstream", {"candidates": 20000, "struck_with_present_maker": int(sa.sum()), "struck_with_new_maker": int(sb.sum()),
                          "identical": same, "seconds_present": ta, "seconds_new": tb, "37C": same})
    print(f"37C  20,000 roof candidates of 10,019 digits, sieve 10^9 to 10^11: struck {int(sa.sum()):,} with the present maker ({ta:.0f}s), "
          f"{int(sb.sum()):,} with the new one ({tb:.0f}s); identical: {same} -> {'PASS' if same else 'FAIL'}", flush=True)
    return same


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "count":
        count(int(float(sys.argv[2])) if len(sys.argv) > 2 else 10 ** 12)
    elif cmd == "time":
        timing(sys.argv[2])
    elif cmd == "downstream":
        downstream()
