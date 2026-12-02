"""Rounds 20 and 21: proven primes of 10,000 digits and more. The proven roof, N(m) = 2^b - 3m*2^a + 1,
with the sliced test, the deep sieve and Karatsuba squaring.

b = 32*NL, a = 32*HL, HL = ceil(NL/2), n = 3m < 2^63. N - 1 = 2^a * k with k = 2^(b-a) - n < 2^a, so by
Proth's theorem N is prime if 3^((N-1)/2) = -1 (mod N); and every prime N passes, because N = 2 (mod 3).

Arithmetic: 2^b = n*2^a - 1 (mod N). After squaring (Karatsuba), the half above 2^b is folded back three
times, each fold being  acc += (h*n) << a ;  acc -= h.

Round 21: every working number lives in ordinary GPU memory, 6*NL + 72 limbs per candidate, stored
limb-major, so the size is limited by the card's memory and not by the per-thread stack. The state can be saved to
disk during a long test and picked up again.

The GPU only FINDS the primes. Each one is then re-checked on the CPU with GMP and with PARI
(one modular exponentiation each); that calculation is the proof.

Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_proven_big.py selftest
  python gpu/gpu_proven_big.py rate NL [BATCH] [SECONDS]       measure tests per second without finishing a test
  python gpu/gpu_proven_big.py hunt [NL] [COUNT] [MINUTES] [BATCH]
        default: 1040 limbs (10,019 digits), 3 primes, 30 minutes; 4,096 candidates at a time, or 8,192 from 2,000 limbs up.
        A hunt that is interrupted resumes from results/checkpoint_proven_NL.npz when started again.
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

import _paths
import gpu_deep as gd
import gpu_kara as gk
import gpu_under as gu
from gpu_under import cp, pt

OUT = pt.OUT
sys.set_int_max_str_digits(0)
M_MAX = ((1 << 63) - 1) // 3
KBASE = 200                                                   # Karatsuba stops splitting at this many limbs or fewer
#   (round 22: pieces of 196 beat 98 by 11% at 30,209 digits, and 164 beat 82 by 11% and 328 by 4% at 101,108 digits)
TPB = 128                                                     # GPU threads per block

LOCALN = 1600                                                 # pieces of this many limbs or fewer are squared in private memory
#   (round 22: 1568 beat 784 by 8% at 30,209 digits; at 101,108 digits 1312 beat 656, and 2624 was far slower)
# Round 17's Karatsuba (temporaries in each thread's private memory), under the name KL.
LOCAL_KARA = gk.KARA.split("__device__ void usqr")[0].replace("struct K", "struct KL").replace("K<", "KL<")

KERNEL = r'''
typedef unsigned int u32;
typedef unsigned long long u64;
''' + LOCAL_KARA + r'''

// A number in GPU memory, stored "limb-major": limb j of candidate s is at base[j*count + s]. Threads of a
// warp then touch neighbouring words, as they do with private arrays; a candidate-major layout was 3.7 times slower.
struct V {
    u32* p; size_t st;
    __device__ u32& operator[](int i) const { return p[(size_t)i * st]; }
    __device__ V operator+(int k) const { V r; r.p = p + (size_t)k * st; r.st = st; return r; }
};

// Karatsuba squaring with all temporaries in a caller-supplied scratch area (3*N + 64 limbs is enough).
// Above LOCALN limbs the temporaries would not fit in private memory, so those levels work in shared memory;
// at LOCALN or below the piece is copied into private memory and squared there, which is about twice as fast.
#define LEAF(N) (((N) % 2 != 0) || ((N) <= LOCALN))
template <int N, bool BASE> struct K;

template <int N> struct K<N, true> {
    static __device__ void sqr(V xg, V T, V sc) {             // copy in, square privately, copy out
        u32 x[N];
        u32 t[2 * N];
        for (int i = 0; i < N; i++) x[i] = xg[i];
        KL<N, BASECASE(N)>::sqr(x, t);
        for (int i = 0; i < 2 * N; i++) T[i] = t[i];
    }
};

template <int N> struct K<N, false> {
    static __device__ void sqr(V x, V T, V sc) {
        const int H = N / 2;
        V s = sc;                                             // x0 + x1            (H limbs)
        V m = sc + H;                                         // the middle term    (N + 2 limbs)
        V rest = sc + (H + N + 2);
        K<H, LEAF(H)>::sqr(x, T, rest);                   // x0^2 -> T[0 .. N)
        K<H, LEAF(H)>::sqr(x + H, T + N, rest);           // x1^2 -> T[N .. 2N)
        u64 cy = 0;
        for (int j = 0; j < H; j++) { u64 t = (u64)x[j] + x[H + j] + cy; s[j] = (u32)t; cy = t >> 32; }
        u32 cs = (u32)cy;
        K<H, LEAF(H)>::sqr(s, m, rest);
        m[N] = 0; m[N + 1] = 0;
        if (cs) {                                             // (B^H + s)^2 = s^2 + 2*s*B^H + B^N
            u64 c2 = 0;
            for (int j = 0; j < H; j++) { u64 t = (u64)m[H + j] + 2ULL * s[j] + c2; m[H + j] = (u32)t; c2 = t >> 32; }
            u64 t = (u64)m[N] + 1ULL + c2; m[N] = (u32)t; m[N + 1] += (u32)(t >> 32);
        }
        long long bw = 0;                                     // m -= x0^2 + x1^2; the borrow can reach 2
        for (int j = 0; j < N; j++) {
            long long t = (long long)m[j] - (long long)T[j] - (long long)T[N + j] - bw;
            m[j] = (u32)t; bw = -(t >> 32);
        }
        for (int j = N; bw && j < N + 2; j++) { long long t = (long long)m[j] - bw; m[j] = (u32)t; bw = -(t >> 32); }
        cy = 0;                                               // T += m * B^H
        for (int j = 0; j < N + 2 && H + j < 2 * N; j++) { u64 t = (u64)T[H + j] + m[j] + cy; T[H + j] = (u32)t; cy = t >> 32; }
        for (int j = H + N + 2; cy && j < 2 * N; j++) { u64 t = (u64)T[j] + cy; T[j] = (u32)t; cy = t >> 32; }
    }
};

// t += v * (n*2^a - 1) for a small overflow v. Returns what spills past the top limb (0 or 1).
__device__ u32 fold(V t, u64 v, u64 n) {
    if (!v) return 0u;
    u64 lo = v * n, hi = __umul64hi(v, n);
    u32 w[4] = {(u32)lo, (u32)(lo >> 32), (u32)hi, (u32)(hi >> 32)};
    u64 cy = 0;
    for (int j = 0; j < 4; j++) { u64 s = (u64)t[HL + j] + w[j] + cy; t[HL + j] = (u32)s; cy = s >> 32; }
    for (int j = HL + 4; cy && j < NL; j++) { u64 s = (u64)t[j] + cy; t[j] = (u32)s; cy = s >> 32; }
    u64 d = (u64)t[0] - (u32)v; t[0] = (u32)d; u64 bw = (d >> 32) & 1ULL;
    d = (u64)t[1] - (u32)(v >> 32) - bw; t[1] = (u32)d; bw = (d >> 32) & 1ULL;
    for (int j = 2; bw && j < NL; j++) { d = (u64)t[j] - bw; t[j] = (u32)d; bw = (d >> 32) & 1ULL; }
    return (u32)(cy - bw);
}

// acc += (h * n) << (32*HL);  acc -= h;   all in `width` limbs. The true value is non-negative and fits.
__device__ void fold_wide(V acc, int width, V h, int nh, u64 n) {
    u32 n0 = (u32)n, n1 = (u32)(n >> 32);
    u64 cy = 0;
    for (int j = 0; j < nh; j++) { u64 s = (u64)h[j] * n0 + acc[HL + j] + cy; acc[HL + j] = (u32)s; cy = s >> 32; }
    for (int k = HL + nh; cy && k < width; k++) { u64 s = (u64)acc[k] + cy; acc[k] = (u32)s; cy = s >> 32; }
    if (n1) {
        cy = 0;
        for (int j = 0; j < nh; j++) { u64 s = (u64)h[j] * n1 + acc[HL + 1 + j] + cy; acc[HL + 1 + j] = (u32)s; cy = s >> 32; }
        for (int k = HL + 1 + nh; cy && k < width; k++) { u64 s = (u64)acc[k] + cy; acc[k] = (u32)s; cy = s >> 32; }
    }
    u64 bw = 0;
    for (int j = 0; j < nh; j++) { u64 d = (u64)acc[j] - h[j] - bw; acc[j] = (u32)d; bw = (d >> 32) & 1ULL; }
    for (int k = nh; bw && k < width; k++) { u64 d = (u64)acc[k] - bw; acc[k] = (u32)d; bw = (d >> 32) & 1ULL; }
}

// x = x*x mod N, kept below 2^b. w is this candidate's work block: T (2NL+8), h (NL), Karatsuba scratch.
__device__ void psqr(V x, u64 n, V w) {
    V T = w;
    V h = w + (2 * NL + 8);
    K<NL, LEAF(NL)>::sqr(x, T, h + NL);
    for (int j = 0; j < 8; j++) T[2 * NL + j] = 0;
    for (int j = 0; j < NL; j++) { h[j] = T[NL + j]; T[NL + j] = 0; }
    fold_wide(T, HL + NL + 4, h, NL, n);                       // what is above 2^b is now HL + 4 limbs
    for (int j = 0; j < HL + 4; j++) { h[j] = T[NL + j]; T[NL + j] = 0; }
    fold_wide(T, NL + 8, h, HL + 4, n);                        // now at most 8 limbs
    for (int j = 0; j < 8; j++) { h[j] = T[NL + j]; T[NL + j] = 0; }
    fold_wide(T, NL + 2, h, 8, n);
    for (int j = 0; j < NL; j++) x[j] = T[j];
    u64 v = (u64)T[NL] | ((u64)T[NL + 1] << 32);
    while (v) v = fold(x, v, n);
}

// A slice of the Proth test. The exponent is E = (N-1)/2 = k * 2^(a-1); bits hi-1 down to lo are done here.
extern "C" __global__ void ppart(const u64* ms, int count, u32* state, u32* work, int hi, int lo, unsigned char* pass) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    u64 n = 3ULL * ms[s];
    u64 klow = 0ULL - n;                             // low 64 bits of k = 2^(b-a) - n; every higher bit is 1
    V x; x.p = state + s; x.st = (size_t)count;
    V w; w.p = work + s; w.st = (size_t)count;
    const int zeros = 32 * HL - 1;                   // E ends in a - 1 zero bits
    for (int e = hi - 1; e >= lo; e--) {
        psqr(x, n, w);
        int idx = e - zeros;
        u32 on = idx < 0 ? 0u : (idx >= 64 ? 1u : (u32)((klow >> idx) & 1ULL));
        if (on) {
            u64 cy = 0;
            for (int j = 0; j < NL; j++) { u64 t = (u64)x[j] * 3u + cy; x[j] = (u32)t; cy = t >> 32; }
            while (cy) cy = fold(x, cy, n);
        }
    }
    if (lo == 0) {                                   // prime iff x = N - 1 = 2^b - n*2^a
        int ok = (x[HL] == (u32)klow && x[HL + 1] == (u32)(klow >> 32));
        for (int j = 0; j < HL; j++) if (x[j] != 0u) ok = 0;
        for (int j = HL + 2; j < NL; j++) if (x[j] != 0xFFFFFFFFu) ok = 0;
        pass[s] = (unsigned char)ok;
    }
}

__device__ u64 powmod(u64 a, u64 e, u64 p) {
    u64 r = 1; a %= p;
    while (e) { if (e & 1ULL) r = r * a % p; a = a * a % p; e >>= 1; }
    return r;
}

// For each prime p > 3: the one residue of m at which p divides N(m), m = (2^b + 1) / (3 * 2^a) mod p.
extern "C" __global__ void proots(const u32* ps, int count, u32 b, u32 a, u32* root) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u64 p = ps[i];
    if (p == 3) { root[i] = 0xFFFFFFFFu; return; }
    u64 num = (powmod(2, b, p) + 1) % p;
    u64 den = 3ULL * powmod(2, a, p) % p;
    root[i] = (u32)(num * powmod(den, p - 2, p) % p);
}

extern "C" __global__ void pstrike(const u32* ps, const u32* root, int count, u64 m0, u32 S, unsigned char* alive) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u32 r = root[i];
    if (r == 0xFFFFFFFFu) return;
    u32 p = ps[i], m0p = (u32)(m0 % p);
    for (u64 j = (r >= m0p ? r - m0p : r + p - m0p); j < S; j += p) alive[j] = 0;
}
'''
_mods = {}


def work_size(nl):
    return 6 * nl + 72                                         # T (2NL+8) + h (NL) + Karatsuba scratch (3NL+64)


def kernels(nl):
    key = (nl, KBASE, LOCALN)                                  # the two thresholds are fixed when the kernel is compiled
    if key not in _mods:
        mod = cp.RawModule(code=KERNEL, options=(f"-DNL={nl}", f"-DHL={(nl + 1) // 2}", f"-DKBASE={KBASE}", f"-DLOCALN={LOCALN}", f"-DWS={work_size(nl)}"))
        _mods[key] = tuple(mod.get_function(k) for k in ("ppart", "proots", "pstrike"))
    return _mods[key]


class ProvenBig:
    def __init__(self, nl, depth=10 ** 9, launch=0.4):
        assert nl >= 20
        self.nl, self.hl = nl, (nl + 1) // 2
        self.b, self.a = 32 * nl, 32 * self.hl
        self.k_part, k_roots, self.k_strike = self.make_kernels(nl)
        self.d_primes = cp.asarray(gd.primes_upto(depth))
        n = len(self.d_primes)
        self.d_root = cp.empty(n, cp.uint32)
        k_roots(*gu.grid(n, 256), (self.d_primes, np.int32(n), np.uint32(self.b), np.uint32(self.a), self.d_root))
        self.m0, self.block, self.launch, self.slice, self.tpb = 1, 1 << 20, launch, 1, TPB
        self.checkpoint = os.path.join(OUT, f"checkpoint_proven_{nl}.npz")

    # Three hooks so that another squaring can be swapped in (round 24: gpu_proven_ntt.py).
    def make_kernels(self, nl):
        return kernels(nl)

    def work_limbs(self):
        return work_size(self.nl)

    def extra_args(self, n):
        return ()

    def first_bit(self):
        return self.b - 2                                      # E = (N-1)/2 has b - 1 bits; the leading one is the starting 3

    def value(self, m):
        return (1 << self.b) - 3 * m * (1 << self.a) + 1

    def candidates(self, s):
        alive = cp.ones(s, cp.uint8)
        n = len(self.d_primes)
        self.k_strike(*gu.grid(n, 256), (self.d_primes, self.d_root, np.int32(n), np.uint64(self.m0), np.uint32(s), alive))
        return cp.nonzero(alive)[0].astype(cp.uint64) + np.uint64(self.m0)

    def next_batch(self, want):
        parts, got = [], 0
        while got < want:
            ms = self.candidates(self.block)
            self.m0 += self.block
            assert self.m0 < M_MAX
            parts.append(ms)
            got += len(ms)
        return cp.concatenate(parts)[:want]

    def test(self, ms, progress=None, state=None, hi=None, save_every=None, stop_after=None):
        """Proth test of every m in ms. With save_every (seconds) the state is written to the checkpoint file
        as it goes. With stop_after (seconds) it returns early with (squarings done, seconds) for timing."""
        n = len(ms)
        if state is None:
            state = cp.zeros((self.nl, n), cp.uint32)          # limb-major: state[j, s] is limb j of candidate s
            state[0, :] = 3
            hi = self.first_bit()                              # the leading 1 bit of E is the starting 3
        work = cp.zeros((self.work_limbs(), n), cp.uint32)
        extra = self.extra_args(n)
        out = cp.zeros(n, cp.uint8)
        t_start = last_save = time.perf_counter()
        start_hi = hi
        while hi > 0:
            lo = max(0, hi - self.slice)
            t0 = time.perf_counter()
            self.k_part(*gu.grid(n, self.tpb), (ms, np.int32(n), state, work, np.int32(hi), np.int32(lo), out) + extra)
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            self.slice = int(min(8192, max(1, self.slice * min(2.0, self.launch / max(dt, 1e-4)))))
            hi = lo
            now = time.perf_counter()
            if stop_after and now - t_start > stop_after:
                return start_hi - hi, now - t_start
            if save_every and hi > 0 and now - last_save > save_every:
                tmp = self.checkpoint + ".tmp.npz"
                np.savez(tmp, ms=cp.asnumpy(ms), state=cp.asnumpy(state), hi=hi, m0=self.m0, nl=self.nl)
                os.replace(tmp, self.checkpoint)
                last_save = time.perf_counter()
            if progress and now - progress[0] > progress[1]:
                progress[0] = now
                done = 1 - hi / self.b
                left = (now - t_start) * hi / max(start_hi - hi, 1)
                print(f"       {done:6.2%} of the squarings done; about {left / 3600:.1f} hours left for this batch", flush=True)
        return out


def pari_proth(args):
    b, a, m = args
    from cypari import pari
    pari.allocatemem(10 ** 9, silent=True)
    return bool(pari(f"my(n = 2^{b} - {3 * m}*2^{a} + 1); Mod(3, n)^((n - 1)/2) == -1"))


def gmp_proth(args):
    import gmpy2
    b, a, m = args
    n = (gmpy2.mpz(1) << b) - 3 * m * (gmpy2.mpz(1) << a) + 1
    return gmpy2.powmod(3, (n - 1) // 2, n) == n - 1


def selftest():
    import gpu_proven as gp
    ok = True
    old, new = gp.Proven(32, bound=0), ProvenBig(32, 10 ** 5)
    ms = cp.arange(1, 20001, dtype=cp.uint64)
    a = cp.asnumpy(old.test(ms)).astype(bool)
    b = cp.asnumpy(new.test(ms)).astype(bool)
    bad = int((a != b).sum())
    ok &= bad == 0
    print(f"309 digits: against the round 16 program on 20,000 candidates: {bad} differ ({int(a.sum())} primes)", flush=True)
    f = ProvenBig(208, 10 ** 9)
    ms = f.next_batch(2000)
    got = cp.asnumpy(f.test(ms)).astype(bool)
    with Pool(10) as pool:
        ref = np.array(pool.map(pari_proth, [(f.b, f.a, int(m)) for m in cp.asnumpy(ms).tolist()], chunksize=10))
    bad3 = int((got != ref).sum())
    ok &= bad3 == 0
    print(f"30A  2,004 digits: against PARI on 2,000 sieved candidates: {bad3} differ ({int(ref.sum())} primes)", flush=True)
    f = ProvenBig(1040)
    ms = f.next_batch(4096)
    t0 = time.perf_counter()
    got = cp.asnumpy(f.test(ms)).astype(bool)
    rate = len(ms) / (time.perf_counter() - t0)
    found = sorted(3 * int(m) for m in cp.asnumpy(ms)[got].tolist())
    same = found == [11169, 46473, 129633, 146646]
    ok &= same
    print(f"30A  10,019 digits: 4,096 candidates, {rate:.1f} tests/s; primes at n = {found}; the same four as round 20: {same}", flush=True)
    print("30A", "PASS" if ok else "FAIL")
    return ok


def rate(nl, batch=2048, seconds=120.0):
    f = ProvenBig(nl)
    digits = len(str(f.value(1)))
    ms = f.next_batch(batch)
    f.test(ms, stop_after=20)                                  # warm up: compile, settle the slice length
    done, secs = f.test(ms, stop_after=seconds)
    per = secs / done
    tests = batch / (per * f.b)
    chance = 1.781 * np.log(10 ** 9) / (f.b * np.log(2))       # after a sieve to 10^9
    res = {"limbs": nl, "digits": digits, "batch": batch, "squarings_timed": int(done), "seconds_per_squaring_step": per,
           "tests_per_second": tests, "hours_per_batch": per * f.b / 3600, "chance_per_candidate": float(chance),
           "expected_hours_per_prime": 1 / (chance * tests) / 3600, "chance_of_a_prime_per_batch": float(1 - np.exp(-batch * chance))}
    print(f"30C  {digits:,} digits, {batch:,} candidates at once: {per:.3f}s per squaring step -> {tests:.4f} tests/s; one batch takes "
          f"{res['hours_per_batch']:.1f} hours and has a {res['chance_of_a_prime_per_batch']:.0%} chance of containing a prime; "
          f"expected {res['expected_hours_per_prime']:.1f} hours per prime", flush=True)
    path = os.path.join(OUT, "gpu_proven_big_rate.json")
    rows = json.load(open(path))["rows"] if os.path.exists(path) else []
    rows = [r for r in rows if (r["limbs"], r["batch"]) != (nl, batch)] + [res]
    with open(path, "w") as fh:
        json.dump({"rows": rows}, fh, indent=2)
    return res


def hunt(nl=1040, count=3, minutes=30.0, batch=None, make=None, tag=""):
    """make: another source of candidates (round 23: gpu_trillion.Sieved); tag: added to the result file's name."""
    batch = batch or (8192 if nl >= 2000 else 4096)             # round 22: 8,192 at once is about 1.5 times faster at large sizes
    f = (make or ProvenBig)(nl)
    digits = len(str(f.value(1)))
    out_path = os.path.join(OUT, f"gpu_proven_big{nl}{tag}.json")
    found, tested, t0 = [], 0, time.perf_counter()
    while len(found) < count and time.perf_counter() - t0 < minutes * 60:
        if os.path.exists(f.checkpoint):                       # pick up an interrupted batch
            ck = np.load(f.checkpoint)
            ms, state, hi = cp.asarray(ck["ms"]), cp.asarray(ck["state"]), int(ck["hi"])
            f.m0 = int(ck["m0"])
            print(f"resuming a batch of {len(ms):,} candidates at {1 - hi / f.b:.1%}", flush=True)
            flags = f.test(ms, progress=[time.perf_counter(), 600], state=state, hi=hi, save_every=300)
        else:
            ms = f.next_batch(batch)
            flags = f.test(ms, progress=[time.perf_counter(), 60 if nl < 2000 else 600], save_every=300 if nl >= 2000 else None)
        if os.path.exists(f.checkpoint):
            os.remove(f.checkpoint)
        flags = cp.asnumpy(flags).astype(bool)
        tested += len(ms)
        for m in cp.asnumpy(ms)[flags].tolist():
            found.append(int(m))
            print(f"GPU: 2^{f.b} - {3 * int(m)}*2^{f.a} + 1 passes ({digits:,} digits; {tested:,} tested, {time.perf_counter() - t0:,.0f}s)", flush=True)
        print(f"     batch done: {tested:,} tested so far, {len(found)} found, {(time.perf_counter() - t0) / 60:.1f} minutes", flush=True)
    secs = time.perf_counter() - t0
    res = {"bits": f.b, "a_bits": f.a, "digits": digits, "tested": tested, "seconds": secs, "tests_per_second": tested / secs,
           "found_by_gpu": len(found), "primes": []}
    for m in found:                                            # the proof: Proth's criterion again, on the CPU, twice
        k = (1 << (f.b - f.a)) - 3 * m
        shape = 0 < k < (1 << f.a) and f.value(m) == k * (1 << f.a) + 1
        t1 = time.perf_counter()
        g = bool(gmp_proth((f.b, f.a, m)))
        p = bool(pari_proth((f.b, f.a, m)))
        res["primes"].append({"m": str(m), "n": str(3 * m), "form": f"2^{f.b} - {3 * m}*2^{f.a} + 1", "proth_shape_ok": shape,
                              "gmp_confirms": g, "pari_confirms": p, "proven": shape and g and p})
        print(f"CPU: m = {m}: N = k*2^a + 1 with 0 < k < 2^a: {shape}; GMP confirms 3^((N-1)/2) = -1: {g}; PARI confirms: {p} "
              f"({time.perf_counter() - t1:.0f}s) -> {'PROVEN PRIME' if shape and g and p else 'NOT CONFIRMED'}", flush=True)
    proven = sum(x["proven"] for x in res["primes"])
    res["proven"] = proven
    print(f"{tested:,} candidates of {digits:,} digits in {secs:,.0f}s ({tested / secs:.3f} tests/s): {len(found)} passed on the GPU, "
          f"{proven} proven on the CPU -> {'PASS' if proven >= 1 else 'no prime yet'}", flush=True)
    with open(out_path, "w") as fh:
        json.dump(res, fh, indent=2)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    arg = lambda i, d, t=int: t(sys.argv[i]) if len(sys.argv) > i else d
    if cmd == "selftest":
        selftest()
    elif cmd == "rate":
        rate(arg(2, 10496), arg(3, 2048), arg(4, 120.0, float))
    elif cmd == "hunt":
        hunt(arg(2, 1040), arg(3, 3), arg(4, 30.0, float), arg(5, None))
