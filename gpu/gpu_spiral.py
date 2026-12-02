"""Round 30: the spiral formula on the graphics card.

    z = a + b*i,  a = b (mod 2),  L a power of two,  N(z) = |z^L - i|^2.

A residue modulo N is a string of L complex digits in base z (the ring Z[i]/(z^L - i), which is Z/N). Squaring is ONE
transform of length L modulo P = 2^64 - 2^32 + 1: digit k is packed into one word as re + im*I (I a square root of -1
modulo P), multiplied by psi^k (psi^L = I, so the wrap-around is X^L = i), transformed, squared, transformed back,
multiplied by psi^-k, and unpacked by rounding to the nearest point of the lattice {(u, v): u + v*I = 0 mod P}.
Coefficients are then carried in base z; a carry out of the top comes back in at the bottom multiplied by i.
The test is Fermat's to base 3; the verdict is "every digit of x - 1 is zero after carrying".

Pass/fail criteria are fixed in TESTS.md (round 30, tests 39A to 39E).

  python gpu/gpu_spiral.py selftest            39A
  python gpu/gpu_spiral.py prooftest           39E (processor only)
  python gpu/gpu_spiral.py rate [L] [BATCH]    39B: tests per second, without finishing a test
  python gpu/gpu_spiral.py sieve [L]           39C; saves the sieved candidates in results/spiral_sieved_L.npz
  python gpu/gpu_spiral.py hunt [L] [BATCH]    39D: one batch, then the confirmations and proofs on the processor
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
import gpu_under as gu
import spiral_lab as sl
import spiral_proof as sp
from gpu_under import cp, pt

OUT = pt.OUT
P = gn.P
sys.set_int_max_str_digits(0)
RADIX = 5
SIEVE_TO = 4 * 10 ** 9                                        # below 2^32, so the sieve's arithmetic fits in 64 bits

SPIRAL = r'''
struct D { int* p; size_t st; __device__ __forceinline__ int& operator[](int k) const { return p[(size_t)k * st]; } };

// Bring every coefficient back to a digit: the Gaussian integer nearest 0 modulo z = a + bi. A carry out of the top
// comes back in at the bottom multiplied by i (X^L = i). Returns 0 if a carry was still going round after 6 passes.
__device__ int carry(D dr, D di, long long a, long long b, double invn) {
    long long qr = 0, qi = 0;
    for (int pass = 0; pass < 6; pass++) {
        for (int k = 0; k < NN; k++) {
            if (pass > 0 && qr == 0 && qi == 0) return 1;
            long long cr = (long long)dr[k] + qr, ci = (long long)di[k] + qi;
            qr = llrint((double)(cr * a + ci * b) * invn);    // the nearest Gaussian integer to c / z
            qi = llrint((double)(ci * a - cr * b) * invn);
            dr[k] = (int)(cr - (qr * a - qi * b));
            di[k] = (int)(ci - (qr * b + qi * a));
        }
        long long t = qr; qr = -qi; qi = t;
    }
    return (qr == 0 && qi == 0);
}

// x = x*x in Z[i]/(z^L - i).
__device__ int ssqr(D dr, D di, W64 x, long long a, long long b, double invn, const u64* psi, const u64* psii,
                    const u64* tw, const u64* twi, u64 ninv, u64 I, long long x1, long long y1, long long x2, long long y2,
                    double S1, double S2) {
    for (int k = 0; k < NN; k++) {
        long long re = dr[k], im = di[k];
        u64 r = re < 0 ? P + (u64)re : (u64)re;
        u64 m = im < 0 ? P + (u64)im : (u64)im;
        x[k] = gmul(gadd(r, gmul(m, I)), psi[k]);
    }
    FORWARD
    INVERSE
    for (int k = 0; k < NN; k++) {
        u64 c = gmul(x[k], psii[k]);
        long long m1 = llrint((double)c * S1), m2 = llrint((double)c * S2);
        dr[k] = (int)(long long)(c - (u64)m1 * (u64)x1 - (u64)m2 * (u64)x2);
        di[k] = (int)(-(long long)((u64)m1 * (u64)y1 + (u64)m2 * (u64)y2));
    }
    return carry(dr, di, a, b, invn);
}

// A slice of the Fermat test to base 3: exponent bits hi-1 down to lo (ebits holds N - 1, limb-major).
// With finish = 1 and lo = 0 the verdict is written: 1 = probable prime, 0 = composite, 2 = a carry did not settle.
extern "C" __global__ void spart(const int* za, const int* zb, int count, int* dr, int* di, u64* work, const u32* ebits,
        int hi, int lo, int finish, unsigned char* pass, const u64* psi, const u64* psii, const u64* tw, const u64* twi,
        u64 ninv, u64 I, long long x1, long long y1, long long x2, long long y2, double S1, double S2) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long a = za[s], b = zb[s];
    double invn = 1.0 / (double)(a * a + b * b);
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = work + s; x.st = (size_t)count;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        ok &= ssqr(r, m, x, a, b, invn, psi, psii, tw, twi, ninv, I, x1, y1, x2, y2, S1, S2);
        if ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) {
            for (int k = 0; k < NN; k++) { r[k] *= 3; m[k] *= 3; }
            ok &= carry(r, m, a, b, invn);
        }
    }
    if (!ok) pass[s] = 2;
    if (finish && lo == 0 && pass[s] != 2) {
        r[0] -= 1;
        ok = carry(r, m, a, b, invn);
        int zero = 1;
        for (int k = 0; k < NN; k++) if (r[k] | m[k]) zero = 0;
        pass[s] = (unsigned char)(ok ? zero : 2);
    }
}

// The sieve. For the prime p = 1 (mod 4L), h has order 4L. Thread (prime, j) takes the root r = h^(2j+1) of
// r^(2L) = -1 and J = r^L (a square root of -1): p divides N(a + bi) exactly when a + b*J = r (mod p) for some such r.
extern "C" __global__ void sstrike(const u32* ps, const u32* hs, int nprimes, int twoL, int L, int amax, int bmax,
        unsigned char* alive, u32* factor) {
    long long t = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= (long long)nprimes * twoL) return;
    int i = (int)(t / twoL), j = (int)(t % twoL);
    u64 p = ps[i], h = hs[i];
    u64 r = 1, base = h; u32 e = 2u * (u32)j + 1u;
    while (e) { if (e & 1u) r = r * base % p; base = base * base % p; e >>= 1; }
    u64 J = 1; base = r; e = (u32)L;
    while (e) { if (e & 1u) J = J * base % p; base = base * base % p; e >>= 1; }
    u64 cur = r;                                              // the residue of a for b = 0, then b = 1, ...
    for (int b = 0; b <= bmax; b++) {
        if (cur >= 1 && cur <= (u64)amax) {
            size_t at = (size_t)b * (size_t)(amax + 1) + (size_t)cur;
            if (alive[at]) { alive[at] = 0; factor[at] = (u32)p; }
        }
        cur = cur >= J ? cur - J : cur + p - J;
    }
}
'''


def lattice(I):
    """A reduced basis of {(u, v): u + v*I = 0 mod P} (Lagrange reduction), and the two rounding factors."""
    b1, b2 = (P, 0), (P - I, 1)
    while True:
        if b1[0] ** 2 + b1[1] ** 2 > b2[0] ** 2 + b2[1] ** 2:
            b1, b2 = b2, b1
        m = round((b1[0] * b2[0] + b1[1] * b2[1]) / (b1[0] ** 2 + b1[1] ** 2))
        if m == 0:
            break
        b2 = (b2[0] - m * b1[0], b2[1] - m * b1[1])
    det = b1[0] * b2[1] - b2[0] * b1[1]
    assert abs(det) == P and (b1[0] + b1[1] * I) % P == 0 and (b2[0] + b2[1] * I) % P == 0
    return b1, b2, b2[1] / det, -b1[1] / det                   # (c, 0) = alpha*b1 + beta*b2 with alpha = c*y2/det, beta = -c*y1/det


class Spiral:
    def __init__(self, L, radix=RADIX):
        self.L, self.lg = L, L.bit_length() - 1
        assert 1 << self.lg == L and L >= 16
        sched = gn.schedule(self.lg, radix)
        fwd, h = [], L >> 1
        for i, r in enumerate(sched):
            fwd.append(f"dif<{r}>(x, {h}, tw, {'true' if i == len(sched) - 1 else 'false'}, ninv);")
            h >>= r
        inv, q = [], 1
        for r in reversed(sched):
            inv.append(f"dit<{r}>(x, {q}, twi);")
            q <<= r
        device = gn.KERNEL.split("// out (2*NL limbs)")[0]
        code = device + SPIRAL.replace("FORWARD", " ".join(fwd)).replace("INVERSE", " ".join(inv))
        mod = cp.RawModule(code=code, options=(f"-DLG={self.lg}",))
        self.k_part, self.k_strike = mod.get_function("spart"), mod.get_function("sstrike")
        self.tw, self.twi, self.ninv = gn.tables(self.lg)
        psi = pow(7, (P - 1) // (4 * L), P)
        self.I = pow(psi, L, P)
        assert self.I * self.I % P == P - 1
        psi_inv = pow(psi, P - 2, P)
        self.psi = cp.asarray(np.array([pow(psi, k, P) for k in range(L)], dtype=np.uint64))
        self.psii = cp.asarray(np.array([pow(psi_inv, k, P) for k in range(L)], dtype=np.uint64))
        self.b1, self.b2, self.S1, self.S2 = lattice(self.I)
        self.nmax = (((1 << 31) - (1 << 26)) * 2) // L        # a^2 + b^2 up to this keeps every coefficient well below 2^31
        self.launch, self.slice, self.tpb = 0.4, 1, 128

    def consts(self):
        return (self.psi, self.psii, self.tw, self.twi, np.uint64(self.ninv), np.uint64(self.I), np.int64(self.b1[0]), np.int64(self.b1[1]),
                np.int64(self.b2[0]), np.int64(self.b2[1]), np.float64(self.S1), np.float64(self.S2))

    def number(self, a, b):
        return sl.spiral(a, b, self.L)

    def square_once(self, za, zb, dr, di):
        """One squaring of the given digit strings (numpy int32 [L, count]); for the tests."""
        n = len(za)
        d_r, d_i = cp.asarray(dr), cp.asarray(di)
        work = cp.empty((self.L, n), cp.uint64)
        ebits = cp.zeros((1, n), cp.uint32)
        out = cp.zeros(n, cp.uint8)
        self.k_part(*gu.grid(n, self.tpb), (cp.asarray(za, dtype=cp.int32), cp.asarray(zb, dtype=cp.int32), np.int32(n), d_r, d_i, work, ebits,
                                            np.int32(1), np.int32(0), np.int32(0), out) + self.consts())
        return cp.asnumpy(d_r), cp.asnumpy(d_i), cp.asnumpy(out)

    def exponents(self, za, zb):
        """N - 1 for every candidate as 32-bit words, limb-major, and the largest bit length."""
        vals = [int(self.number(int(a), int(b))) - 1 for a, b in zip(za, zb)]
        bits = max(v.bit_length() for v in vals)
        ew = (bits + 31) // 32
        arr = np.empty((ew, len(vals)), np.uint32)
        for s, v in enumerate(vals):
            arr[:, s] = np.frombuffer(v.to_bytes(4 * ew, "little"), dtype=np.uint32)
        return arr, bits

    def test(self, za, zb, stop_after=None, progress=None):
        """Fermat test to base 3 of N(a + bi) for every candidate. With stop_after (seconds) it returns early with
        (squarings done, seconds, bits) for timing."""
        n = len(za)
        ebits_host, bits = self.exponents(za, zb)
        ebits = cp.asarray(ebits_host)
        d_a, d_b = cp.asarray(za, dtype=cp.int32), cp.asarray(zb, dtype=cp.int32)
        dr, di = cp.zeros((self.L, n), cp.int32), cp.zeros((self.L, n), cp.int32)
        dr[0, :] = 1
        work = cp.empty((self.L, n), cp.uint64)
        out = cp.zeros(n, cp.uint8)
        hi, t_start = bits, time.perf_counter()
        while hi > 0:
            lo = max(0, hi - self.slice)
            t0 = time.perf_counter()
            self.k_part(*gu.grid(n, self.tpb), (d_a, d_b, np.int32(n), dr, di, work, ebits, np.int32(hi), np.int32(lo), np.int32(1), out) + self.consts())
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

    # ---------- the sieve ----------
    def sieve_primes(self, limit=SIEVE_TO):
        """The primes p = 1 (mod 4L) up to the limit, each with an element h of order 4L."""
        m = 4 * self.L
        ps, hs = [], []
        for p in range(m + 1, limit, m):
            if not gmpy2.is_prime(p):
                continue
            x = 2
            while True:
                h = pow(x, (p - 1) // m, p)
                if pow(h, m // 2, p) == p - 1:
                    break
                x += 1
            ps.append(p)
            hs.append(h)
        return np.array(ps, np.uint32), np.array(hs, np.uint32)

    def sieve(self, nlo, nhi, limit=SIEVE_TO):
        """All admissible z = a + bi (a >= 1, b >= 0, a = b mod 2) with nlo <= a^2 + b^2 <= nhi, and for each the
        prime that struck it or 0. Returns (a, b, factor, primes used, seconds)."""
        amax = bmax = math.isqrt(nhi)
        aa, bb = np.meshgrid(np.arange(amax + 1), np.arange(bmax + 1))           # rows are b
        nn = aa * aa + bb * bb
        alive0 = ((aa >= 1) & ((aa - bb) % 2 == 0) & (nn >= nlo) & (nn <= nhi)).astype(np.uint8)
        alive, factor = cp.asarray(alive0), cp.zeros(alive0.shape, cp.uint32)
        ps, hs = self.sieve_primes(limit)
        t0 = time.perf_counter()
        step = 128
        for i in range(0, len(ps), step):
            p_part, h_part = cp.asarray(ps[i:i + step]), cp.asarray(hs[i:i + step])
            self.k_strike(*gu.grid(len(p_part) * 2 * self.L, 256), (p_part, h_part, np.int32(len(p_part)), np.int32(2 * self.L), np.int32(self.L),
                                                                  np.int32(amax), np.int32(bmax), alive, factor))
        cp.cuda.Device(0).synchronize()
        secs = time.perf_counter() - t0
        idx = np.nonzero(alive0)
        return aa[idx].astype(np.int32), bb[idx].astype(np.int32), cp.asnumpy(factor)[idx], ps, secs


def record(key, value):
    path = os.path.join(OUT, "gpu_spiral.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    with open(path, "w") as fh:
        json.dump(d, fh, indent=2)


def gmp_fermat3(args):
    a, b, L = args
    N = sl.spiral(a, b, L)
    return gmpy2.powmod(3, N - 1, N) == 1


def pari_bpsw(args):
    a, b, L = args
    from cypari import pari
    pari.allocatemem(2 * 10 ** 9, silent=True)
    return bool(pari(f"ispseudoprime({sl.spiral(a, b, L)})"))


# ---------- the proof at full size: no divisions ----------
def jac_double(X, Y, Z, A, N):
    if Z == 0:
        return X, Y, Z
    YY = Y * Y % N
    S = 4 * X * YY % N
    ZZ = Z * Z % N
    M = (3 * X * X + A * ZZ % N * ZZ) % N
    X3 = (M * M - 2 * S) % N
    return X3, (M * (S - X3) - 8 * YY * YY) % N, 2 * Y * Z % N


def jac_add(X, Y, Z, x2, y2, A, N):
    """(X, Y, Z) + the affine point (x2, y2), no checks. If something exceptional happens modulo a factor of N the
    result has Z = 0 modulo that factor from then on, which the caller's final test rejects."""
    ZZ = Z * Z % N
    H = (x2 * ZZ - X) % N
    R = (y2 * ZZ % N * Z - Y) % N
    HH = H * H % N
    HHH = HH * H % N
    V = X * HH % N
    X3 = (R * R - HHH - 2 * V) % N
    return X3, (R * (V - X3) - Y * HHH) % N, Z * H % N


def jac_mul(m, x, y, A, N):
    """[m](x, y) from an affine point, fast and unchecked."""
    X, Y, Z = x, y, mpz(1)
    for bit in bin(int(m))[3:]:
        X, Y, Z = jac_double(X, Y, Z, A, N)
        if bit == "1":
            X, Y, Z = jac_add(X, Y, Z, x, y, A, N)
    return X, Y, Z


def careful_mul(q, X, Y, Z, A, N):
    """[q] of a projective point with gcd(Z, N) = 1, for a small q, with every exceptional case detected:
    returns "O", "point" or "composite". Done in affine coordinates with a gcd at every step."""
    zi = gmpy2.invert(Z, N)
    x, y = X * zi * zi % N, Y * zi * zi % N * zi % N
    k = (-A) % N
    try:
        return "O" if sl.ec_mul(q, (x, y), k, N) is None else "point"
    except sl.Composite:
        return "composite"


def prove_big(a, b, L, N=None, tries=400, rng=None, log=None):
    """The curve proof of round 27 (third revision) at full size. Returns (verdict, curves tried, seconds)."""
    t0 = time.perf_counter()
    rng = rng or random.Random(a * 100003 + b)
    N = sl.spiral(a, b, L) if N is None else N
    u, v = sl.zpow(a, b, L)
    n2 = a * a + b * b
    if v == 0:                                                 # on the axis or the diagonal: N - 1 = u^2 is completely factored
        return sl.prove3(a, b, L, N, tries, rng)[0], 0, time.perf_counter() - t0
    e = (u * u + v * v) // gmpy2.gcd(u, v)
    if e <= (gmpy2.iroot(N, 4)[0] + 2) ** 2:
        return "too small", 0, time.perf_counter() - t0
    qs = [q for q in sl.prime_factors(n2) if e % q == 0]
    rad = 1
    for q in qs:
        rad *= q
    bulk = e // rad
    for t in range(1, tries + 1):
        x0, y0 = mpz(rng.randrange(2, int(N) - 1)), mpz(rng.randrange(2, int(N) - 1))
        if gmpy2.gcd(x0 * y0, N) != 1:
            return "COMPOSITE", t, time.perf_counter() - t0
        k = (x0 * x0 * x0 - y0 * y0) * gmpy2.invert(x0, N) % N     # the curve y^2 = x^3 - kx through the point
        if gmpy2.gcd(2 * k, N) != 1:
            continue
        A = (-k) % N
        X, Y, Z = jac_mul(bulk, x0, y0, A, N)                   # R0 = [e / (q1 q2 ...)] P
        g = gmpy2.gcd(Z, N)
        if g == N:
            continue                                           # this point's order is too small; another one
        if g != 1:
            return "COMPOSITE", t, time.perf_counter() - t0
        zi = gmpy2.invert(Z, N)
        rx, ry = X * zi * zi % N, Y * zi * zi % N * zi % N      # R0 in affine form
        good, wrong_twist = True, False
        for q in qs:
            Xq, Yq, Zq = jac_mul(rad // q, rx, ry, A, N) if rad // q > 1 else (rx, ry, mpz(1))
            gq = gmpy2.gcd(Zq, N)
            if gq == N:                                         # [e/q]P is the point at infinity: this point will not do
                good = False
                break
            if gq != 1:
                return "COMPOSITE", t, time.perf_counter() - t0
            verdict = careful_mul(q, Xq, Yq, Zq, A, N)          # and [e]P = [q][e/q]P must be the point at infinity
            if verdict == "composite":
                return "COMPOSITE", t, time.perf_counter() - t0
            if verdict != "O":
                wrong_twist = True
                break
        if log:
            log(t, good and not wrong_twist)
        if good and not wrong_twist:
            return "PROVEN", t, time.perf_counter() - t0
    return "not proven", tries, time.perf_counter() - t0


def _prove_job(args):
    a, b, L = args
    v, t, secs = sp.prove_fixed(a, b, L)                       # since 39F: the plain curve, no search (prove_big is kept for 39E)
    return a, b, v, t, secs


# ---------- the tests ----------
def selftest():
    rng = random.Random(30)
    ok, res = True, {}
    # (i) squarings against ordinary arithmetic
    for L, top in ((256, 1500), (4096, 700)):
        f = Spiral(L)
        zs, ring_list = [], []
        while len(zs) < 200:
            a, b = rng.randrange(3, top), rng.randrange(1, top)
            if sl.admissible(a, b) and a * a + b * b <= f.nmax and a != b:
                try:
                    ring_list.append(sl.Ring(a, b, L))         # the map to Z/N needs Im(z^L) - 1 coprime to N; skip the rare z without it
                except AssertionError:
                    continue
                zs.append((a, b))
        rings, dr, di = [], np.zeros((L, 200), np.int32), np.zeros((L, 200), np.int32)
        for s, ring in enumerate(ring_list):
            x = ring.random_element(rng)
            dr[:, s], di[:, s] = x[0], x[1]
            rings.append((ring, ring.image(*x)))
        outr, outi, flags = f.square_once([z[0] for z in zs], [z[1] for z in zs], dr.copy(), di.copy())
        wrong = sum(ring.image(outr[:, s], outi[:, s]) != img * img % ring.N for s, (ring, img) in enumerate(rings))
        big = int(max(np.abs(outr).max(), np.abs(outi).max()))
        ok &= wrong == 0 and not flags.any()
        res[f"squarings_L{L}"] = {"pairs": 200, "wrong": int(wrong), "unsettled_carries": int((flags == 2).sum()), "largest_digit": big}
        print(f"39A(i)   L = {L}: 200 squarings on the graphics card; {wrong} differ from ordinary arithmetic modulo N "
              f"(numbers of up to {len(str(rings[0][0].N)):,} digits; largest digit {big})", flush=True)
        del f
        cp.get_default_memory_pool().free_all_blocks()
    # (ii) verdicts at L = 16 against GMP
    f = Spiral(16)
    zs = []
    while len(zs) < 20000:
        a, b = rng.randrange(3, 2000), rng.randrange(0, 2000)
        if sl.admissible(a, b) and a * a + b * b <= f.nmax:
            zs.append((a, b))
    got = f.test([z[0] for z in zs], [z[1] for z in zs])
    ref = np.array([gmp_fermat3((a, b, 16)) for a, b in zs])
    bad = int((got.astype(bool) != ref).sum()) + int((got == 2).sum())
    ok &= bad == 0 and ref.sum() > 0
    res["verdicts_L16"] = {"candidates": 20000, "differ": bad, "primes": int(ref.sum())}
    print(f"39A(ii)  L = 16: 20,000 candidates of up to {len(str(sl.spiral(1999, 1999, 16)))} digits: {bad} verdicts differ from GMP ({int(ref.sum())} primes)", flush=True)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    # (iii) verdicts at L = 256 on sieved candidates
    f = Spiral(256)
    a, b, fac, ps, _ = f.sieve(f.nmax // 2, f.nmax, limit=10 ** 8)
    keep = np.nonzero(fac == 0)[0][:2000]
    za, zb = a[keep], b[keep]
    got = f.test(za, zb)
    with Pool(10) as pool:
        ref = np.array(pool.map(gmp_fermat3, [(int(x), int(y), 256) for x, y in zip(za, zb)], chunksize=20))
    bad = int((got.astype(bool) != ref).sum()) + int((got == 2).sum())
    ok &= bad == 0 and ref.sum() > 0
    res["verdicts_L256"] = {"candidates": int(len(za)), "differ": bad, "primes": int(ref.sum()), "digits": len(str(sl.spiral(int(za[0]), int(zb[0]), 256)))}
    print(f"39A(iii) L = 256: {len(za):,} sieved candidates of about {res['verdicts_L256']['digits']:,} digits: {bad} verdicts differ from GMP "
          f"({int(ref.sum())} primes)", flush=True)
    res["39A"] = bool(ok)
    record("selftest", res)
    print("39A", "PASS" if ok else "FAIL")
    return ok


def prooftest():
    rng = random.Random(36)                                   # the same sample as round 27's test 36D
    primes, composites = [], []
    while len(primes) < 300 or len(composites) < 300:
        L = rng.choice((16, 32))
        a, b = rng.randrange(1000, 20000), rng.randrange(0, 20000)
        if not sl.admissible(a, b):
            continue
        N = sl.spiral(a, b, L)
        if not 100 <= len(str(N)) <= 300:
            continue
        if gmpy2.is_prime(N, 25):
            if len(primes) < 300:
                primes.append((a, b, L, N))
        elif len(composites) < 300:
            composites.append((a, b, L, N))
    t0 = time.perf_counter()
    r2 = random.Random(7)
    out = [prove_big(a, b, L, N, 400, r2) for a, b, L, N in primes]
    proven = sum(v == "PROVEN" for v, _, _ in out)
    false_proofs = sum(prove_big(a, b, L, N, 10, r2)[0] == "PROVEN" for a, b, L, N in composites)
    ok = proven == 300 and false_proofs == 0
    record("prooftest", {"primes": 300, "proven": proven, "average_curves": sum(t for _, t, _ in out) / 300, "most_curves": max(t for _, t, _ in out),
                         "composites": 300, "composites_proven": false_proofs, "seconds": time.perf_counter() - t0, "39E": bool(ok)})
    print(f"39E  fast proof routine: {proven} of 300 probable primes PROVEN ({sum(t for _, t, _ in out) / 300:.1f} curves on average, at most "
          f"{max(t for _, t, _ in out)}); composites PROVEN: {false_proofs} ({time.perf_counter() - t0:.0f}s) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def sieved_path(L):
    return os.path.join(OUT, f"spiral_sieved_{L}.npz")


def sieve(L=4096):
    f = Spiral(L)
    nlo, nhi = f.nmax // 2, f.nmax
    a, b, fac, ps, secs = f.sieve(nlo, nhi)
    struck = np.nonzero(fac)[0]
    left = np.nonzero(fac == 0)[0]
    digits = [len(str(f.number(int(a[i]), int(b[i])))) for i in (left[0], left[-1])]
    print(f"L = {L}: {len(a):,} candidates with {nlo:,} <= a^2 + b^2 <= {nhi:,} ({min(digits):,} to {max(digits):,} digits); {len(ps):,} primes "
          f"= 1 mod {4 * L} below {SIEVE_TO:.0e}; {len(struck):,} struck in {secs:.0f}s, {len(left):,} left", flush=True)
    rng = random.Random(39)
    bad = 0
    for i in struck.tolist():                                  # (i) every strike is a true divisor
        bad += f.number(int(a[i]), int(b[i])) % int(fac[i]) != 0
    sample = rng.sample(left.tolist(), min(2000, len(left)))   # (ii) nothing was missed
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
    res = {"L": L, "candidates": int(len(a)), "norm_range": [int(nlo), int(nhi)], "digits": [min(digits), max(digits)], "primes_used": int(len(ps)),
           "sieve_to": SIEVE_TO, "seconds": secs, "struck": int(len(struck)), "strikes_with_a_wrong_factor": int(bad), "left": int(len(left)),
           "sample_left_checked": len(sample), "missed_in_sample": int(missed), "share_left": share, "predicted_share_left": predicted, "39C": bool(ok)}
    record(f"sieve_{L}", res)
    np.savez(sieved_path(L), a=a[left], b=b[left])
    print(f"39C  wrong factors: {bad}; missed among {len(sample):,} left standing: {missed}; share left {share:.4f} (predicted {predicted:.4f}) "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def rate(L=4096, batch=8192, seconds=90.0):
    f = Spiral(L)
    z = np.load(sieved_path(L))
    za, zb = z["a"][:batch], z["b"][:batch]
    f.test(za, zb, stop_after=20.0)
    done, secs, bits = f.test(za, zb, stop_after=seconds)
    per = secs / done
    tests = len(za) / (per * bits)
    digits = int(bits * math.log10(2)) + 1
    row = {"L": L, "batch": int(len(za)), "digits": digits, "bits": int(bits), "seconds_per_squaring_step": per, "tests_per_second": tests}
    print(f"39B  L = {L} ({digits:,} digits), {len(za):,} at once: {per * 1e3:.1f} ms per squaring step -> {tests:.3f} tests/s", flush=True)
    path = os.path.join(OUT, "gpu_spiral.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    record("rate", [r for r in d.get("rate", []) if (r["L"], r["batch"]) != (L, row["batch"])] + [row])
    return row


def hunt(L=4096, batch=8192, make=None, skip=0, tag=""):
    """One batch of sieved candidates, then confirmations and proofs. The defaults repeat rounds 30 and 31 exactly;
    `make` chooses another arithmetic (gpu_spiral2.Spiral2), `skip` starts further down the sieved list, and `tag`
    is added to the names of the result files so that an earlier hunt's record is not overwritten."""
    f = (make or Spiral)(L)
    z = np.load(sieved_path(L))
    za, zb = z["a"][skip:skip + batch], z["b"][skip:skip + batch]
    t0 = time.perf_counter()
    flags = f.test(za, zb, progress=[time.perf_counter(), 300])
    secs = time.perf_counter() - t0
    found = [(int(a), int(b)) for a, b, fl in zip(za, zb, flags) if fl == 1]
    res = {"L": L, "skipped": int(skip), "tested": int(len(za)), "seconds": secs, "tests_per_second": len(za) / secs, "found_by_gpu": len(found),
           "unsettled_carries": int((flags == 2).sum()), "primes": []}
    for a, b in found:
        print(f"GPU: z = {a} + {b}i passes: N = |z^{L} - i|^2, {len(str(f.number(a, b))):,} digits", flush=True)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    out_path = os.path.join(OUT, f"gpu_spiral{L}{tag}.json")
    with open(os.path.join(OUT, f"gpu_spiral{L}{tag}_found.json"), "w") as fh:      # kept even if the processor stage is interrupted
        json.dump(dict(res, found=found), fh, indent=2)
    key = "hunt" if tag else {4096: "39D", 8192: "40B"}.get(L, "hunt")
    with Pool(min(10, max(1, len(found)))) as pool:
        fermat = pool.map(gmp_fermat3, [(a, b, L) for a, b in found])
        bpsw = pool.map(pari_bpsw, [(a, b, L) for a, b in found])
        proofs = pool.map(_prove_job, [(a, b, L) for a, b in found])
    for (a, b), g, p, (_, _, v, t, ps) in zip(found, fermat, bpsw, proofs):
        digits = len(str(sl.spiral(a, b, L)))
        res["primes"].append({"a": a, "b": b, "form": f"|({a} + {b}i)^{L} - i|^2", "digits": digits, "gmp_fermat_base_3": bool(g), "pari_bpsw": bool(p),
                              "curve_proof": v, "curves_tried": t, "proof_seconds": ps, "proven": bool(g and p and v == "PROVEN")})
        print(f"CPU: z = {a} + {b}i ({digits:,} digits): GMP Fermat base 3: {bool(g)}; PARI BPSW: {bool(p)}; curve proof: {v} "
              f"({t} curves, {ps:.0f}s)", flush=True)
    res["proven"] = sum(x["proven"] for x in res["primes"])
    res["proof_routine"] = "spiral_proof.prove_fixed (39F)"
    res[key] = len(found) >= 1 and res["proven"] == len(found)
    with open(out_path, "w") as fh:
        json.dump(res, fh, indent=2)
    print(f"{len(za):,} candidates in {secs / 60:.1f} minutes ({len(za) / secs:.2f} tests/s): {len(found)} passed on the graphics card, "
          f"{res['proven']} PROVEN -> {key} {'PASS' if res[key] else 'FAIL'}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    arg = lambda i, d, t=int: t(sys.argv[i]) if len(sys.argv) > i else d
    if cmd == "selftest":
        selftest()
    elif cmd == "prooftest":
        prooftest()
    elif cmd == "sieve":
        sieve(arg(2, 4096))
    elif cmd == "rate":
        rate(arg(2, 4096), arg(3, 8192), arg(4, 90.0, float))
    elif cmd == "hunt":
        hunt(arg(2, 4096), arg(3, 8192))
