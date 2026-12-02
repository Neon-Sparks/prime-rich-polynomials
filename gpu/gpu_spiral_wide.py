"""Round 43: the wide spiral. The spiral formula with two transform words for each digit.

    z = a + b*i,  a = b (mod 2),  L a power of two,  N(z) = |z^L - i|^2.

gpu_spiral.py packs each complex digit into ONE word, re + im*I (I a square root of -1 modulo P = 2^64 - 2^32 + 1),
which leaves about 32 bits for each coordinate of a product, so a^2 + b^2 cannot exceed about 2^32 / L.
Here each digit is carried TWICE, as re + im*I and as re - im*I (the other square root), and both are transformed:
    x_k = (re + im*I) * psi^k        in  F_P[X] / (X^L - I),   psi^L = I
    y_k = (re - im*I) * psi^-k       in  F_P[X] / (X^L + I),   (psi^-1)^L = -I
After squaring and transforming back, with U and V the two results at place k,
    re = (U + V) / 2,    im = (U - V) / (2 I)       (mod P, taken between -P/2 and P/2),
each coordinate known to 63 bits. So a^2 + b^2 may go up to 2^59 / L: z can be far larger, which gives an endless
supply of candidates and every size between the old bands. The carry is done as the coefficients are unpacked.
The proof is the old one (spiral_proof.prove_fixed); nothing in it depends on the size of z.

Pass/fail criteria are fixed in TESTS.md (round 43, tests 53A to 53E).

  python gpu/gpu_spiral_wide.py selftest          53A and 53B
  python gpu/gpu_spiral_wide.py sievetest         53C
  python gpu/gpu_spiral_wide.py rate L NORM       tests a second with a^2 + b^2 near NORM (53D)
  python gpu/gpu_spiral_wide.py hunt L DIGITS KEY one batch, then confirmations and proofs (53E)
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
import gpu_ntt as gn
import gpu_spiral as gs
import gpu_under as gu
import spiral_lab as sl
import spiral_proof as sp
from gpu_under import cp

OUT = gs.OUT
PATH = os.path.join(OUT, "gpu_spiral_wide.json")
P = gn.P
sys.set_int_max_str_digits(0)

WIDE = r'''
struct D { int* p; size_t st; __device__ __forceinline__ int& operator[](int k) const { return p[(size_t)k * st]; } };

__device__ __forceinline__ long long centred(u64 x) { return x > (P >> 1) ? (long long)(x - P) : (long long)x; }

// c = q*z + r with q the grid point nearest c / z. ia = a / n and ib = b / n (n = a^2 + b^2). The quotient is found
// in floating point (it may be off by one near a tie, which only leaves a slightly larger digit); the remainder is
// then exact, in whole numbers modulo 2^64.
__device__ __forceinline__ void reduce(long long cr, long long ci, long long a, long long b, double ia, double ib,
                                       long long& qr, long long& qi, int& rr, int& ri) {
    qr = llrint((double)cr * ia + (double)ci * ib);
    qi = llrint((double)ci * ia - (double)cr * ib);
    rr = (int)(long long)((u64)cr - ((u64)qr * (u64)a - (u64)qi * (u64)b));
    ri = (int)(long long)((u64)ci - ((u64)qr * (u64)b + (u64)qi * (u64)a));
}

// A carry that is still travelling: it comes back in at the bottom multiplied by i (X^L = i). Returns 1 when it has died out.
__device__ int settle(D dr, D di, long long a, long long b, double ia, double ib, long long qr, long long qi) {
    for (int pass = 0; pass < 6; pass++) {
        long long t = qr; qr = -qi; qi = t;
        for (int k = 0; k < NN; k++) {
            if (qr == 0 && qi == 0) return 1;
            int rr, ri;
            reduce((long long)dr[k] + qr, (long long)di[k] + qi, a, b, ia, ib, qr, qi, rr, ri);
            dr[k] = rr; di[k] = ri;
        }
    }
    return (qr == 0 && qi == 0);
}

// x = mult * x * x in Z[i]/(z^L - i), mult = 1 or 3.
__device__ int wsqr(D dr, D di, W64 x, W64 y, long long a, long long b, double ia, double ib, long long mult,
                    const u64* psi, const u64* psii, const u64* tw, const u64* twi, u64 ninv, u64 I, u64 inv2, u64 inv2I) {
    for (int k = 0; k < NN; k++) {
        long long re = dr[k], im = di[k];
        u64 r = re < 0 ? P + (u64)re : (u64)re;
        u64 m = gmul(im < 0 ? P + (u64)im : (u64)im, I);
        x[k] = gmul(gadd(r, m), psi[k]);
        y[k] = gmul(gsub(r, m), psii[k]);
    }
    FWD_X
    INV_X
    FWD_Y
    INV_Y
    long long qr = 0, qi = 0;
    for (int k = 0; k < NN; k++) {
        u64 U = gmul(x[k], psii[k]), V = gmul(y[k], psi[k]);
        long long cr = centred(gmul(gadd(U, V), inv2)) * mult + qr;
        long long ci = centred(gmul(gsub(U, V), inv2I)) * mult + qi;
        int rr, ri;
        reduce(cr, ci, a, b, ia, ib, qr, qi, rr, ri);
        dr[k] = rr; di[k] = ri;
    }
    return settle(dr, di, a, b, ia, ib, qr, qi);
}

// A slice of the Fermat test to base 3: exponent bits hi-1 down to lo. With finish = 1 and lo = 0 the verdict is
// written: 1 = probable prime, 0 = composite, 2 = a carry did not settle.
extern "C" __global__ void wpart(const long long* za, const long long* zb, int count, int* dr, int* di, u64* wx, u64* wy,
        const u32* ebits, int hi, int lo, int finish, unsigned char* pass, const u64* psi, const u64* psii,
        const u64* tw, const u64* twi, u64 ninv, u64 I, u64 inv2, u64 inv2I) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long a = za[s], b = zb[s];
    double n = (double)a * (double)a + (double)b * (double)b;
    double ia = (double)a / n, ib = (double)b / n;
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = wx + s; x.st = (size_t)count;
    W64 y; y.p = wy + s; y.st = (size_t)count;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        long long mult = ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) ? 3 : 1;
        ok &= wsqr(r, m, x, y, a, b, ia, ib, mult, psi, psii, tw, twi, ninv, I, inv2, inv2I);
    }
    if (!ok) pass[s] = 2;
    if (finish && lo == 0 && pass[s] != 2) {
        long long qr, qi; int rr, ri;
        reduce((long long)r[0] - 1, (long long)m[0], a, b, ia, ib, qr, qi, rr, ri);
        r[0] = rr; m[0] = ri;
        long long cr = qr, ci = qi;                               // carry on from place 1, then round the ring
        for (int k = 1; k < NN && (cr || ci); k++) {
            reduce((long long)r[k] + cr, (long long)m[k] + ci, a, b, ia, ib, cr, ci, rr, ri);
            r[k] = rr; m[k] = ri;
        }
        ok = (cr == 0 && ci == 0) ? 1 : settle(r, m, a, b, ia, ib, cr, ci);
        int zero = 1;
        for (int k = 0; k < NN; k++) if (r[k] | m[k]) zero = 0;
        pass[s] = (unsigned char)(ok ? zero : 2);
    }
}

// The sieve for a window: columns A0 .. A0+W-1, rows B0 .. B0+H-1. For the prime p = 1 (mod 4L) and the root
// r = h^(2j+1) of r^(2L) = -1 with J = r^L, p divides N(a + bi) exactly when a = r - b*J (mod p).
extern "C" __global__ void wstrike(const u32* ps, const u32* hs, int nprimes, int twoL, int L, long long A0, int W, int B0, int H,
        unsigned char* alive, u32* factor) {
    long long t = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= (long long)nprimes * twoL) return;
    int i = (int)(t / twoL), j = (int)(t % twoL);
    u64 p = ps[i], h = hs[i];
    u64 r = 1, base = h; u32 e = 2u * (u32)j + 1u;
    while (e) { if (e & 1u) r = r * base % p; base = base * base % p; e >>= 1; }
    u64 J = 1; base = r; e = (u32)L;
    while (e) { if (e & 1u) J = J * base % p; base = base * base % p; e >>= 1; }
    u64 cur = (r + p - ((u64)B0 % p) * J % p) % p;                // the residue of a for b = B0
    u64 a0 = (u64)(A0 % (long long)p);
    for (int b = 0; b < H; b++) {
        u64 off = cur >= a0 ? cur - a0 : cur + p - a0;
        for (u64 o = off; o < (u64)W; o += p) {
            size_t at = (size_t)b * (size_t)W + (size_t)o;
            if (alive[at]) { alive[at] = 0; factor[at] = (u32)p; }
        }
        cur = cur >= J ? cur - J : cur + p - J;
    }
}
'''


class Wide:
    def __init__(self, L, radix=gs.RADIX):
        self.L, self.lg = L, L.bit_length() - 1
        assert 1 << self.lg == L and L >= 16
        sched = gn.schedule(self.lg, radix)

        def passes(name):
            fwd, h = [], L >> 1
            for i, r in enumerate(sched):
                fwd.append(f"dif<{r}>({name}, {h}, tw, {'true' if i == len(sched) - 1 else 'false'}, ninv);")
                h >>= r
            inv, q = [], 1
            for r in reversed(sched):
                inv.append(f"dit<{r}>({name}, {q}, twi);")
                q <<= r
            return " ".join(fwd), " ".join(inv)
        fx, ix = passes("x")
        fy, iy = passes("y")
        device = gn.KERNEL.split("// out (2*NL limbs)")[0]
        code = device + WIDE.replace("FWD_X", fx).replace("INV_X", ix).replace("FWD_Y", fy).replace("INV_Y", iy)
        mod = cp.RawModule(code=code, options=(f"-DLG={self.lg}",))
        self.k_part, self.k_strike = mod.get_function("wpart"), mod.get_function("wstrike")
        self.tw, self.twi, self.ninv = gn.tables(self.lg)
        psi = pow(7, (P - 1) // (4 * L), P)
        self.I = pow(psi, L, P)
        assert self.I * self.I % P == P - 1
        psi_inv = pow(psi, P - 2, P)
        self.psi = cp.asarray(np.array([pow(psi, k, P) for k in range(L)], dtype=np.uint64))
        self.psii = cp.asarray(np.array([pow(psi_inv, k, P) for k in range(L)], dtype=np.uint64))
        self.inv2, self.inv2I = (P + 1) // 2, pow(2 * self.I, P - 2, P)
        self.nmax = (1 << 59) // L                             # a^2 + b^2 up to this keeps 3 x every coefficient below 2^62
        self.launch, self.slice, self.tpb = 0.4, 1, 128

    def consts(self):
        return (self.psi, self.psii, self.tw, self.twi, np.uint64(self.ninv), np.uint64(self.I), np.uint64(self.inv2), np.uint64(self.inv2I))

    def number(self, a, b):
        return sl.spiral(a, b, self.L)

    def step_once(self, za, zb, dr, di, triple):
        """One squaring (then times 3 if `triple`) of digit strings (numpy int32 [L, count]); for the tests."""
        n = len(za)
        d_r, d_i = cp.asarray(dr), cp.asarray(di)
        wx, wy = cp.empty((self.L, n), cp.uint64), cp.empty((self.L, n), cp.uint64)
        ebits = cp.full((1, n), 1 if triple else 0, cp.uint32)
        out = cp.zeros(n, cp.uint8)
        self.k_part(*gu.grid(n, self.tpb), (cp.asarray(za, dtype=cp.int64), cp.asarray(zb, dtype=cp.int64), np.int32(n), d_r, d_i, wx, wy, ebits,
                                            np.int32(1), np.int32(0), np.int32(0), out) + self.consts())
        return cp.asnumpy(d_r), cp.asnumpy(d_i), cp.asnumpy(out)

    def test(self, za, zb, stop_after=None, progress=None):
        """Fermat test to base 3 of N(a + bi) for every candidate. With stop_after: (squarings done, seconds, bits)."""
        n = len(za)
        vals = [int(self.number(int(a), int(b))) - 1 for a, b in zip(za, zb)]
        bits = max(v.bit_length() for v in vals)
        ew = (bits + 31) // 32
        eb = np.empty((ew, n), np.uint32)
        for s, v in enumerate(vals):
            eb[:, s] = np.frombuffer(v.to_bytes(4 * ew, "little"), dtype=np.uint32)
        ebits = cp.asarray(eb)
        d_a, d_b = cp.asarray(za, dtype=cp.int64), cp.asarray(zb, dtype=cp.int64)
        dr, di = cp.zeros((self.L, n), cp.int32), cp.zeros((self.L, n), cp.int32)
        dr[0, :] = 1
        wx, wy = cp.empty((self.L, n), cp.uint64), cp.empty((self.L, n), cp.uint64)
        out = cp.zeros(n, cp.uint8)
        hi, t_start = bits, time.perf_counter()
        while hi > 0:
            lo = max(0, hi - self.slice)
            t0 = time.perf_counter()
            self.k_part(*gu.grid(n, self.tpb), (d_a, d_b, np.int32(n), dr, di, wx, wy, ebits, np.int32(hi), np.int32(lo), np.int32(1), out) + self.consts())
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            self.slice = int(min(8192, max(1, self.slice * min(2.0, self.launch / max(dt, 1e-4)))))
            hi = lo
            now = time.perf_counter()
            if stop_after and now - t_start > stop_after:
                return bits - hi, now - t_start, bits
            if progress and now - progress[0] > progress[1]:
                progress[0] = now
                print(f"       {1 - hi / bits:6.2%} of the squarings done; about {(now - t_start) * hi / max(bits - hi, 1) / 60:.0f} minutes left", flush=True)
        return cp.asnumpy(out)

    def sieve(self, A0, W, B0, H, limit=gs.SIEVE_TO, primes=None):
        """Admissible z = a + bi in the window A0 <= a < A0 + W, B0 <= b < B0 + H, and for each the prime that struck
        it or 0. Returns (a, b, factor, primes used, seconds)."""
        aa, bb = np.meshgrid(np.arange(A0, A0 + W, dtype=np.int64), np.arange(B0, B0 + H, dtype=np.int64))    # rows are b
        alive0 = (((aa - bb) % 2 == 0) & (aa * aa + bb * bb <= self.nmax)).astype(np.uint8)
        alive, factor = cp.asarray(alive0), cp.zeros(alive0.shape, cp.uint32)
        ps, hs = primes if primes is not None else gs.Spiral.sieve_primes(self, limit)
        t0 = time.perf_counter()
        step = 128
        for i in range(0, len(ps), step):
            p_part, h_part = cp.asarray(ps[i:i + step]), cp.asarray(hs[i:i + step])
            self.k_strike(*gu.grid(len(p_part) * 2 * self.L, 256), (p_part, h_part, np.int32(len(p_part)), np.int32(2 * self.L), np.int32(self.L),
                                                                  np.int64(A0), np.int32(W), np.int32(B0), np.int32(H), alive, factor))
        cp.cuda.Device(0).synchronize()
        secs = time.perf_counter() - t0
        idx = np.nonzero(alive0)
        return aa[idx], bb[idx], cp.asnumpy(factor)[idx], ps, secs


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def _gmp(args):
    a, b, L = args
    N = mpz(sl.spiral(a, b, L))
    return gmpy2.powmod(3, N - 1, N) == 1


def window_for(L, norm, rows=100, cols=400):
    """A window of grid points with a^2 + b^2 near `norm`: columns from about sqrt(norm), rows 1 upward."""
    return math.isqrt(norm), cols, 1, rows


# ---------- 53A, 53B ----------
def selftest():
    rng = random.Random(5300)
    res, ok = {}, True
    for L, bits in ((256, 40), (4096, 47)):
        f = Wide(L)
        centre = math.isqrt(1 << bits)
        zs, ring_list = [], []
        while len(zs) < 200:
            a, b = centre + rng.randrange(-centre // 4, centre // 4), rng.randrange(1, centre // 2)
            if (a - b) % 2 or a * a + b * b > f.nmax:
                continue
            try:
                ring_list.append(sl.Ring(a, b, L))
            except AssertionError:
                continue
            zs.append((a, b))
        rings, dr, di = [], np.zeros((L, 200), np.int32), np.zeros((L, 200), np.int32)
        for s, ring in enumerate(ring_list):
            x = ring.random_element(rng)
            dr[:, s], di[:, s] = x[0], x[1]
            rings.append((ring, ring.image(*x)))
        row = {"pairs": 200, "norm_bits": bits, "digits_of_N": len(str(rings[0][0].N))}
        for triple, name in ((False, "square"), (True, "square_then_times_3")):
            outr, outi, flags = f.step_once([z[0] for z in zs], [z[1] for z in zs], dr.copy(), di.copy(), triple)
            wrong = sum(ring.image(outr[:, s], outi[:, s]) != img * img * (3 if triple else 1) % ring.N for s, (ring, img) in enumerate(rings))
            big = int(max(np.abs(outr).max(), np.abs(outi).max()))
            ok &= wrong == 0 and not flags.any()
            row[name] = {"wrong": int(wrong), "unsettled_carries": int((flags == 2).sum()), "largest_digit": big}
            print(f"53A  L = {L}, a^2 + b^2 near 2^{bits} ({row['digits_of_N']:,} digits): 200 x ({name.replace('_', ' ')}): {wrong} differ from ordinary "
                  f"arithmetic; largest digit {big:,}", flush=True)
        res[f"exact_L{L}"] = row
        del f
        cp.get_default_memory_pool().free_all_blocks()
    res["53A"] = bool(ok)
    print("53A", "PASS" if ok else "FAIL", flush=True)
    ok_b = True
    f = Wide(16)
    zs = []
    while len(zs) < 20000:
        a, b = rng.randrange(3, 10 ** 6), rng.randrange(1, 10 ** 6)
        if (a - b) % 2 == 0:
            zs.append((a, b))
    got = f.test([z[0] for z in zs], [z[1] for z in zs])
    with Pool(10) as pool:
        ref = np.array(pool.map(_gmp, [(a, b, 16) for a, b in zs], chunksize=200))
    bad = int((got.astype(bool) != ref).sum()) + int((got == 2).sum())
    ok_b &= bad == 0 and ref.sum() > 0
    res["verdicts_L16"] = {"candidates": 20000, "differ": bad, "primes": int(ref.sum()), "digits": len(str(sl.spiral(zs[0][0], zs[0][1], 16)))}
    print(f"53B  L = 16, coordinates up to a million: 20,000 candidates: {bad} verdicts differ from GMP ({int(ref.sum())} primes)", flush=True)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    f = Wide(256)
    A0, W, B0, H = window_for(256, 1 << 40, rows=40, cols=400)
    a, b, fac, ps, _ = f.sieve(A0, W, B0, H, limit=10 ** 8)
    keep = np.nonzero(fac == 0)[0][:1000]
    za, zb = a[keep], b[keep]
    got = f.test(za, zb)
    with Pool(10) as pool:
        ref = np.array(pool.map(_gmp, [(int(x), int(y), 256) for x, y in zip(za, zb)], chunksize=10))
    bad = int((got.astype(bool) != ref).sum()) + int((got == 2).sum())
    ok_b &= bad == 0 and ref.sum() > 0
    res["verdicts_L256"] = {"candidates": int(len(za)), "differ": bad, "primes": int(ref.sum()), "digits": len(str(sl.spiral(int(za[0]), int(zb[0]), 256)))}
    print(f"53B  L = 256, a^2 + b^2 near 2^40 ({res['verdicts_L256']['digits']:,} digits): {len(za):,} sieved candidates: {bad} verdicts differ from GMP "
          f"({int(ref.sum())} primes)", flush=True)
    res["53B"] = bool(ok_b)
    print("53B", "PASS" if ok_b else "FAIL", flush=True)
    record("selftest", res)
    return ok and ok_b


# ---------- 53C ----------
def sievetest(L=4096, norm=350000000):
    f = Wide(L)
    A0, W, B0, H = window_for(L, norm)
    a, b, fac, ps, secs = f.sieve(A0, W, B0, H)
    struck, left = np.nonzero(fac)[0], np.nonzero(fac == 0)[0]
    rng = random.Random(5303)
    bad = sum(f.number(int(a[i]), int(b[i])) % int(fac[i]) != 0 for i in struck.tolist())
    sample = rng.sample(left.tolist(), min(1000, len(left)))
    plist = [int(p) for p in ps]
    missed = 0
    for i in sample:
        N = f.number(int(a[i]), int(b[i]))
        missed += any(N % p == 0 for p in plist)
    predicted = 1.0
    for p in plist:
        predicted *= 1 - (2 * L * p - L * L) / (p * p)
    share = len(left) / len(a)
    ok = bad == 0 and missed == 0 and abs(share - predicted) <= 0.1 * predicted
    digits = len(str(f.number(int(a[0]), int(b[0]))))
    record("sievetest", {"L": L, "window": [int(A0), int(W), int(B0), int(H)], "digits": digits, "candidates": int(len(a)), "primes_used": int(len(ps)),
                         "seconds": secs, "struck": int(len(struck)), "strikes_with_a_wrong_factor": int(bad), "left": int(len(left)),
                         "sample_left_checked": len(sample), "missed_in_sample": int(missed), "share_left": share, "predicted_share_left": predicted, "53C": bool(ok)})
    print(f"53C  L = {L}, window of {len(a):,} candidates of about {digits:,} digits; {len(ps):,} primes; {len(struck):,} struck ({bad} with a wrong factor), "
          f"{len(left):,} left ({missed} of {len(sample):,} sampled have a missed factor); share left {share:.4f}, predicted {predicted:.4f} "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 53D ----------
def rate(L, norm, batch=8192, seconds=90.0):
    f = Wide(L)
    A0, W, B0, H = window_for(L, norm, rows=120, cols=400)
    a, b, fac, ps, _ = f.sieve(A0, W, B0, H, limit=10 ** 8)
    keep = np.nonzero(fac == 0)[0][:batch]
    za, zb = a[keep], b[keep]
    f.test(za, zb, stop_after=20.0)
    done, secs, bits = f.test(za, zb, stop_after=seconds)
    per = secs / done
    tests = len(za) / (per * bits)
    digits = int(bits * math.log10(2)) + 1
    row = {"L": L, "norm": norm, "batch": int(len(za)), "digits": digits, "seconds_per_squaring_step": per, "tests_per_second": tests}
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    record("rate", dict(d.get("rate", {}), **{f"{L}_{norm}": row}))
    print(f"53D  wide spiral, L = {L}, a^2 + b^2 near {norm:,} ({digits:,} digits), {len(za):,} at once: {per * 1e3:.2f} ms per squaring step -> {tests:.3f} tests/s", flush=True)
    return row


def tuned(L=4096, batch=8192, seconds=90.0):
    """53D's other half: the tuned one-word spiral of round 32, timed the same way. Recorded here, so that round 32's own record is left alone."""
    import gpu_spiral2 as g2
    f = g2.Spiral2(L)
    z = np.load(gs.sieved_path(L))
    za, zb = z["a"][:batch], z["b"][:batch]
    f.test(za, zb, stop_after=20.0)
    done, secs, bits = f.test(za, zb, stop_after=seconds)
    per = secs / done
    row = {"L": L, "batch": int(len(za)), "digits": int(bits * math.log10(2)) + 1, "seconds_per_squaring_step": per, "tests_per_second": len(za) / (per * bits),
           "program": "gpu_spiral2.Spiral2"}
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rates = dict(d.get("rate", {}), **{f"tuned_{L}_same_day": row})
    record("rate", rates)
    print(f"53D  tuned spiral, L = {L} ({row['digits']:,} digits), {len(za):,} at once: {per * 1e3:.2f} ms per squaring step -> {row['tests_per_second']:.3f} tests/s", flush=True)
    w = rates.get("2048_1099511627776")
    if w and L == 4096:
        ratio = w["tests_per_second"] / row["tests_per_second"]
        record("53D", {"wide_tests_per_second": w["tests_per_second"], "tuned_tests_per_second": row["tests_per_second"], "ratio": ratio, "asked": 0.8, "53D": bool(ratio >= 0.8)})
        print(f"53D  ratio {ratio:.2f} (asked 0.8) -> {'PASS' if ratio >= 0.8 else 'FAIL'}", flush=True)
    return row


# ---------- 53E ----------
def _prove(args):
    a, b, L = args
    v, t, secs = sp.prove_fixed(a, b, L)
    return a, b, v, t, secs


def _bpsw(args):
    from cypari import pari
    a, b, L = args
    return bool(pari(int(sl.spiral(a, b, L))).ispseudoprime())


def hunt(L, want_digits, key, batch=8192):
    f = Wide(L)
    norm = int(10 ** (want_digits / L)) + 1
    A0, W, B0, H = window_for(L, norm, rows=120, cols=400)
    t0 = time.perf_counter()
    a, b, fac, ps, sieve_secs = f.sieve(A0, W, B0, H)
    keep = np.nonzero(fac == 0)[0][:batch]
    za, zb = a[keep], b[keep]
    print(f"{key}  L = {L}, columns from {A0:,}, rows 1 to {H}: {len(a):,} candidates, {int((fac == 0).sum()):,} left by the sieve ({sieve_secs:.0f}s); "
          f"testing {len(za):,}", flush=True)
    flags = f.test(za, zb, progress=[time.perf_counter(), 300])
    secs = time.perf_counter() - t0
    found = [(int(x), int(y)) for x, y, fl in zip(za, zb, flags) if fl == 1]
    res = {"L": L, "window": [int(A0), int(W), int(B0), int(H)], "tested": int(len(za)), "seconds": secs, "tests_per_second": len(za) / secs,
           "found_by_gpu": len(found), "unsettled_carries": int((flags == 2).sum()), "primes": []}
    for x, y in found:
        print(f"GPU: z = {x} + {y}i passes: N = |z^{L} - i|^2, {len(str(f.number(x, y))):,} digits", flush=True)
    record(key + "_found", dict(res, found=found))
    del f
    cp.get_default_memory_pool().free_all_blocks()
    if found:
        with Pool(min(8, len(found))) as pool:
            fermat = pool.map(_gmp, [(x, y, L) for x, y in found])
            bpsw = pool.map(_bpsw, [(x, y, L) for x, y in found])
            proofs = pool.map(_prove, [(x, y, L) for x, y in found])
        for (x, y), g, q, (_, _, v, t, ps_) in zip(found, fermat, bpsw, proofs):
            digits = len(str(sl.spiral(x, y, L)))
            res["primes"].append({"a": x, "b": y, "form": f"|({x} + {y}i)^{L} - i|^2", "digits": digits, "gmp_fermat_base_3": bool(g), "pari_bpsw": bool(q),
                                  "curve_proof": v, "curves_tried": t, "proof_seconds": ps_, "proven": bool(g and q and v == "PROVEN")})
            print(f"CPU: z = {x} + {y}i ({digits:,} digits): GMP {bool(g)}; BPSW {bool(q)}; curve proof {v} ({ps_:.0f}s)", flush=True)
    res["proven"] = sum(x["proven"] for x in res["primes"])
    res[key] = len(found) >= 1 and res["proven"] == len(found) and all(x["digits"] >= want_digits - 200 for x in res["primes"])
    res["total_seconds"] = time.perf_counter() - t0
    record(key, res)
    print(f"{key}  {len(za):,} candidates in {secs / 60:.1f} minutes ({len(za) / secs:.2f} tests/s): {len(found)} passed on the card, {res['proven']} PROVEN "
          f"-> {'PASS' if res[key] else 'FAIL'}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "sievetest":
        sievetest()
    elif cmd == "rate":
        rate(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "tuned":
        tuned(int(sys.argv[2]) if len(sys.argv) > 2 else 4096)
    elif cmd == "hunt":
        hunt(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "hunt")
