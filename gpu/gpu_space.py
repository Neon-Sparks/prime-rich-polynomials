"""Round 46: the space spiral on the graphics card, in its locked form.

    N(w) = |z^L - i*w^L|^2  with  z = 3w + 1,  w = c + d*i a grid point,  L a power of two.

A residue modulo N is written as L digits on the mixed powers z^k * w^(L-1-k), that is as a polynomial in t = z/w with t^L = i.
Two strings multiply by the same wrap-around product as the spiral formula's (X^L = i); only the carry differs: a digit is
reduced modulo z and the quotient enters the next place multiplied by w (round 33). Each digit is carried in two transform
words as in gpu_spiral_wide.py, so w can be large. The carry is capped (round 34): three passes, and what is still travelling
is left in the bottom place, which does not change the number; the last carry gets eight passes and the candidate is flagged
(verdict 2) if it has not settled. A flagged candidate is not a verdict; it goes to GMP.
The primes found are PROBABLE primes: no proof is known for this shape (TESTS.md, 42D and 56A).

Pass/fail criteria are fixed in TESTS.md (round 46, tests 56C to 56G).

  python gpu/gpu_space.py selftest            56C and 56D
  python gpu/gpu_space.py sievetest           56E
  python gpu/gpu_space.py rate L DIGITS       56F: tests a second (run in a fresh process)
  python gpu/gpu_space.py hunt L DIGITS KEY   56G: one batch, then GMP and BPSW on what passes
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
from gpu_under import cp

sys.path.insert(0, os.path.join(_paths.ROOT, "formulas"))
import space_spiral as ss  # noqa: E402

OUT = gs.OUT
PATH = os.path.join(OUT, "gpu_space.json")
P = gn.P
sys.set_int_max_str_digits(0)

SPACE = r'''
struct D { int* p; size_t st; __device__ __forceinline__ int& operator[](int k) const { return p[(size_t)k * st]; } };

__device__ __forceinline__ long long centred(u64 x) { return x > (P >> 1) ? (long long)(x - P) : (long long)x; }

// c = q*z + r with q the grid point nearest c / z (found in floating point, the remainder then exact).
__device__ __forceinline__ void reduce(long long cr, long long ci, long long a, long long b, double ia, double ib,
                                       long long& qr, long long& qi, int& rr, int& ri) {
    qr = llrint((double)cr * ia + (double)ci * ib);
    qi = llrint((double)ci * ia - (double)cr * ib);
    rr = (int)(long long)((u64)cr - ((u64)qr * (u64)a - (u64)qi * (u64)b));
    ri = (int)(long long)((u64)ci - ((u64)qr * (u64)b + (u64)qi * (u64)a));
}

// The quotient enters the next place multiplied by w = c + d*i.
__device__ __forceinline__ void times_w(long long qr, long long qi, long long c, long long d, long long& kr, long long& ki) {
    kr = qr * c - qi * d; ki = qr * d + qi * c;
}

// A carry that is still travelling comes back in at the bottom multiplied by i. At most `cap` more passes; what is
// left then stays in the bottom place. Returns 1 if it died out, 0 if something was left, 2 if what was left is too big.
__device__ int settle(D dr, D di, long long a, long long b, double ia, double ib, long long c, long long d,
                      long long kr, long long ki, int cap, long long toobig) {
    for (int pass = 0; pass < cap; pass++) {
        long long t = kr; kr = -ki; ki = t;
        for (int k = 0; k < NN; k++) {
            if (kr == 0 && ki == 0) return 1;
            long long qr, qi; int rr, ri;
            reduce((long long)dr[k] + kr, (long long)di[k] + ki, a, b, ia, ib, qr, qi, rr, ri);
            dr[k] = rr; di[k] = ri;
            times_w(qr, qi, c, d, kr, ki);
        }
    }
    if (kr == 0 && ki == 0) return 1;
    long long t = kr; kr = -ki; ki = t;
    if (kr > toobig || kr < -toobig || ki > toobig || ki < -toobig) return 2;
    dr[0] += (int)kr; di[0] += (int)ki;
    return 0;
}

// x = mult * x * x, mult = 1 or 3. Returns what settle returns.
__device__ int ssqr(D dr, D di, W64 x, W64 y, long long a, long long b, double ia, double ib, long long c, long long d, long long mult,
                    long long toobig, const u64* psi, const u64* psii, const u64* tw, const u64* twi, u64 ninv, u64 I, u64 inv2, u64 inv2I) {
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
    long long kr = 0, ki = 0;
    for (int k = 0; k < NN; k++) {
        u64 U = gmul(x[k], psii[k]), V = gmul(y[k], psi[k]);
        long long cr = centred(gmul(gadd(U, V), inv2)) * mult + kr;
        long long ci = centred(gmul(gsub(U, V), inv2I)) * mult + ki;
        long long qr, qi; int rr, ri;
        reduce(cr, ci, a, b, ia, ib, qr, qi, rr, ri);
        dr[k] = rr; di[k] = ri;
        times_w(qr, qi, c, d, kr, ki);
    }
    return settle(dr, di, a, b, ia, ib, c, d, kr, ki, 2, toobig);
}

// A slice of the Fermat test to base 3: exponent bits hi-1 down to lo. With finish = 1 and lo = 0 the verdict is written:
// 1 = probable prime, 0 = composite, 2 = flagged. left[s] counts the steps that ended with a carry left in the bottom place.
extern "C" __global__ void spart(const long long* wc, const long long* wd, int count, int* dr, int* di, u64* wx, u64* wy,
        const u32* ebits, int hi, int lo, int finish, unsigned char* pass, u32* left, const u64* psi, const u64* psii,
        const u64* tw, const u64* twi, u64 ninv, u64 I, u64 inv2, u64 inv2I) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long c = wc[s], d = wd[s];
    long long a = 3 * c + 1, b = 3 * d;                          // z = 3w + 1
    double n = (double)a * (double)a + (double)b * (double)b;
    double ia = (double)a / n, ib = (double)b / n;
    long long big = (a < 0 ? -a : a) > (b < 0 ? -b : b) ? (a < 0 ? -a : a) : (b < 0 ? -b : b);
    long long toobig = 64 * big;
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = wx + s; x.st = (size_t)count;
    W64 y; y.p = wy + s; y.st = (size_t)count;
    int bad = 0; u32 lefts = 0;
    for (int e = hi - 1; e >= lo; e--) {
        long long mult = ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) ? 3 : 1;
        int st = ssqr(r, m, x, y, a, b, ia, ib, c, d, mult, toobig, psi, psii, tw, twi, ninv, I, inv2, inv2I);
        if (st == 2) bad = 1;
        if (st == 0) lefts++;
    }
    left[s] += lefts;
    if (bad) pass[s] = 2;
    if (finish && lo == 0 && pass[s] != 2) {
        long long qr, qi, kr, ki; int rr, ri;
        reduce((long long)r[0] - 1, (long long)m[0], a, b, ia, ib, qr, qi, rr, ri);
        r[0] = rr; m[0] = ri;
        times_w(qr, qi, c, d, kr, ki);
        for (int k = 1; k < NN && (kr || ki); k++) {
            reduce((long long)r[k] + kr, (long long)m[k] + ki, a, b, ia, ib, qr, qi, rr, ri);
            r[k] = rr; m[k] = ri;
            times_w(qr, qi, c, d, kr, ki);
        }
        int st = (kr == 0 && ki == 0) ? 1 : settle(r, m, a, b, ia, ib, c, d, kr, ki, 7, toobig);
        int zero = 1;
        for (int k = 0; k < NN; k++) if (r[k] | m[k]) zero = 0;
        pass[s] = (unsigned char)(st == 1 ? zero : 2);
    }
}

// The sieve for a window of w = c + d*i: columns C0 .. C0+W-1, rows D0 .. D0+H-1. For the prime p = 1 (mod 4L) and the
// root r = h^(2j+1) of r^(2L) = -1 with J = r^L, p divides N exactly when z/w = r, that is w = 1/(r - 3):  c = s - d*J (mod p).
extern "C" __global__ void sstrike(const u32* ps, const u32* hs, int nprimes, int twoL, int L, long long C0, int W, int D0, int H,
        unsigned char* alive, u32* factor) {
    long long t = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= (long long)nprimes * twoL) return;
    int i = (int)(t / twoL), j = (int)(t % twoL);
    u64 p = ps[i], h = hs[i];
    u64 r = 1, base = h; u32 e = 2u * (u32)j + 1u;
    while (e) { if (e & 1u) r = r * base % p; base = base * base % p; e >>= 1; }
    u64 J = 1; base = r; e = (u32)L;
    while (e) { if (e & 1u) J = J * base % p; base = base * base % p; e >>= 1; }
    u64 v = (r + p - 3ULL) % p;
    if (v == 0) return;
    u64 sv = 1; base = v; e = (u32)(p - 2ULL);
    while (e) { if (e & 1u) sv = sv * base % p; base = base * base % p; e >>= 1; }
    u64 cur = (sv + p - ((u64)D0 % p) * J % p) % p;               // the residue of c for d = D0
    u64 c0 = (u64)(C0 % (long long)p);
    for (int b = 0; b < H; b++) {
        u64 off = cur >= c0 ? cur - c0 : cur + p - c0;
        for (u64 o = off; o < (u64)W; o += p) {
            size_t at = (size_t)b * (size_t)W + (size_t)o;
            if (alive[at]) { alive[at] = 0; factor[at] = (u32)p; }
        }
        cur = cur >= J ? cur - J : cur + p - J;
    }
}
'''


def zw(c, d):
    return (3 * mpz(c) + 1, 3 * mpz(d)), (mpz(c), mpz(d))


def number(c, d, L):
    z, w = zw(c, d)
    return ss.number(z, w, L)


class Space:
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
        code = device + SPACE.replace("FWD_X", fx).replace("INV_X", ix).replace("FWD_Y", fy).replace("INV_Y", iy)
        mod = cp.RawModule(code=code, options=(f"-DLG={self.lg}",))
        self.k_part, self.k_strike = mod.get_function("spart"), mod.get_function("sstrike")
        self.tw, self.twi, self.ninv = gn.tables(self.lg)
        psi = pow(7, (P - 1) // (4 * L), P)
        self.I = pow(psi, L, P)
        psi_inv = pow(psi, P - 2, P)
        self.psi = cp.asarray(np.array([pow(psi, k, P) for k in range(L)], dtype=np.uint64))
        self.psii = cp.asarray(np.array([pow(psi_inv, k, P) for k in range(L)], dtype=np.uint64))
        self.inv2, self.inv2I = (P + 1) // 2, pow(2 * self.I, P - 2, P)
        self.nmax = (1 << 58) // L                             # Norm(z) up to this: half the wide spiral's room, for the carries times w
        self.launch, self.slice, self.tpb = 0.4, 1, 128

    def consts(self):
        return (self.psi, self.psii, self.tw, self.twi, np.uint64(self.ninv), np.uint64(self.I), np.uint64(self.inv2), np.uint64(self.inv2I))

    def number(self, c, d):
        return number(c, d, self.L)

    def step_once(self, wc, wd, dr, di, triple):
        """One squaring (then times 3 if `triple`) of digit strings (numpy int32 [L, count]); for the tests.
        Returns (digits, digits, flags, steps that left a carry in the bottom place)."""
        n = len(wc)
        d_r, d_i = cp.asarray(dr), cp.asarray(di)
        wx, wy = cp.empty((self.L, n), cp.uint64), cp.empty((self.L, n), cp.uint64)
        ebits = cp.full((1, n), 1 if triple else 0, cp.uint32)
        out, left = cp.zeros(n, cp.uint8), cp.zeros(n, cp.uint32)
        self.k_part(*gu.grid(n, self.tpb), (cp.asarray(wc, dtype=cp.int64), cp.asarray(wd, dtype=cp.int64), np.int32(n), d_r, d_i, wx, wy, ebits,
                                            np.int32(1), np.int32(0), np.int32(0), out, left) + self.consts())
        return cp.asnumpy(d_r), cp.asnumpy(d_i), cp.asnumpy(out), cp.asnumpy(left)

    def test(self, wc, wd, stop_after=None, progress=None):
        """Fermat test to base 3 of N(w) for every candidate: 1 probable prime, 0 composite, 2 flagged.
        With stop_after: (squarings done, seconds, bits). self.left holds, for each candidate, the steps that left a carry behind."""
        n = len(wc)
        vals = [int(self.number(int(c), int(d))) - 1 for c, d in zip(wc, wd)]
        bits = max(v.bit_length() for v in vals)
        ew = (bits + 31) // 32
        eb = np.empty((ew, n), np.uint32)
        for s, v in enumerate(vals):
            eb[:, s] = np.frombuffer(v.to_bytes(4 * ew, "little"), dtype=np.uint32)
        ebits = cp.asarray(eb)
        d_c, d_d = cp.asarray(wc, dtype=cp.int64), cp.asarray(wd, dtype=cp.int64)
        dr, di = cp.zeros((self.L, n), cp.int32), cp.zeros((self.L, n), cp.int32)
        dr[0, :] = 1
        wx, wy = cp.empty((self.L, n), cp.uint64), cp.empty((self.L, n), cp.uint64)
        out, left = cp.zeros(n, cp.uint8), cp.zeros(n, cp.uint32)
        hi, t_start = bits, time.perf_counter()
        while hi > 0:
            lo = max(0, hi - self.slice)
            t0 = time.perf_counter()
            self.k_part(*gu.grid(n, self.tpb), (d_c, d_d, np.int32(n), dr, di, wx, wy, ebits, np.int32(hi), np.int32(lo), np.int32(1), out, left) + self.consts())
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
        self.left = cp.asnumpy(left)
        return cp.asnumpy(out)

    def sieve(self, C0, W, D0, H, limit=gs.SIEVE_TO, primes=None):
        """The candidates w = c + d*i in the window C0 <= c < C0 + W, D0 <= d < D0 + H, and for each the prime that struck it
        or 0. Returns (c, d, factor, primes used, seconds)."""
        cc, dd = np.meshgrid(np.arange(C0, C0 + W, dtype=np.int64), np.arange(D0, D0 + H, dtype=np.int64))    # rows are d
        alive0 = ((3 * cc + 1) ** 2 + (3 * dd) ** 2 <= self.nmax).astype(np.uint8)
        alive, factor = cp.asarray(alive0), cp.zeros(alive0.shape, cp.uint32)
        ps, hs = primes if primes is not None else gs.Spiral.sieve_primes(self, limit)
        t0 = time.perf_counter()
        step = 128
        for i in range(0, len(ps), step):
            p_part, h_part = cp.asarray(ps[i:i + step]), cp.asarray(hs[i:i + step])
            self.k_strike(*gu.grid(len(p_part) * 2 * self.L, 256), (p_part, h_part, np.int32(len(p_part)), np.int32(2 * self.L), np.int32(self.L),
                                                                  np.int64(C0), np.int32(W), np.int32(D0), np.int32(H), alive, factor))
        cp.cuda.Device(0).synchronize()
        secs = time.perf_counter() - t0
        idx = np.nonzero(alive0)
        return cc[idx], dd[idx], cp.asnumpy(factor)[idx], ps, secs


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def free():
    cp.get_default_memory_pool().free_all_blocks()


def _gmp(args):
    c, d, L = args
    N = mpz(number(c, d, L))
    return gmpy2.powmod(3, N - 1, N) == 1


def _bpsw(args):
    from cypari import pari
    c, d, L = args
    return bool(pari(int(number(c, d, L))).ispseudoprime())


def window_for(L, want_digits, rows=100, cols=400):
    """A window of w with numbers of about `want_digits` digits: Norm(z) = 10^(digits / L) and |w| is a third of |z|."""
    return int(10 ** (want_digits / (2 * L)) / 3) + 1, cols, 1, rows


class Ref:
    """The processor's view of one candidate: N, and the number a digit string stands for (a polynomial in t = z/w, t^L = i)."""

    def __init__(self, c, d, L):
        z, w = zw(c, d)
        Pp, Qq = ss.pi_of(z, w, L)
        self.N = mpz(Pp * Pp + Qq * Qq)
        if gmpy2.gcd(Qq, self.N) != 1:
            raise ValueError("no map")
        self.J = (-Pp * gmpy2.invert(Qq, self.N)) % self.N
        zi, wi = (z[0] + z[1] * self.J) % self.N, (w[0] + w[1] * self.J) % self.N
        self.t = zi * gmpy2.invert(wi, self.N) % self.N
        assert gmpy2.powmod(self.t, L, self.N) == self.J

    def value(self, dr, di):
        v, t, N, J = mpz(0), self.t, self.N, self.J
        for x, y in zip(dr[::-1].tolist(), di[::-1].tolist()):
            v = (v * t + x + y * J) % N
        return v


# ---------- 56C and 56D ----------
def selftest():
    rng = random.Random(5603)
    res, ok = {}, True
    for L, size, count in ((256, 30000, 200), (4096, None, 50)):
        f = Space(L)
        if size is None:
            size = window_for(L, 35000)[0]
        ws, refs = [], []
        while len(ws) < count:
            c, d = size + rng.randrange(-size // 4, size // 4), rng.randrange(1, size // 2)
            try:
                refs.append(Ref(c, d, L))
            except ValueError:
                continue
            ws.append((c, d))
        dr, di = np.zeros((L, count), np.int32), np.zeros((L, count), np.int32)
        for s, (c, d) in enumerate(ws):
            half = int(1.5 * math.hypot(c, d))                  # digits about as large as reduced ones (|z| / 2 each way)
            dr[:, s] = [rng.randrange(-half, half + 1) for _ in range(L)]
            di[:, s] = [rng.randrange(-half, half + 1) for _ in range(L)]
        before = [ref.value(dr[:, s], di[:, s]) for s, ref in enumerate(refs)]
        row = {"strings": count, "digits_of_N": len(str(refs[0].N))}
        for triple, name in ((False, "square"), (True, "square_then_times_3")):
            outr, outi, flags, left = f.step_once([w[0] for w in ws], [w[1] for w in ws], dr.copy(), di.copy(), triple)
            wrong = sum(ref.value(outr[:, s], outi[:, s]) != v * v * (3 if triple else 1) % ref.N for s, (ref, v) in enumerate(zip(refs, before)))
            ok &= wrong == 0 and not (flags == 2).any()
            row[name] = {"wrong": int(wrong), "flagged": int((flags == 2).sum()), "left_a_carry_in_the_bottom_place": int((left > 0).sum()),
                         "largest_digit": int(max(np.abs(outr).max(), np.abs(outi).max()))}
            print(f"56C  L = {L} ({row['digits_of_N']:,} digits): {count} x ({name.replace('_', ' ')}): {wrong} differ from ordinary arithmetic; "
                  f"{int((left > 0).sum())} left a carry in the bottom place; {int((flags == 2).sum())} flagged", flush=True)
        res[f"exact_L{L}"] = row
        del f
        free()
    res["56C"] = bool(ok)
    print("56C", "PASS" if ok else "FAIL", flush=True)

    ok_d = True
    f = Space(16)
    ws = [(rng.randrange(3, 10 ** 6), rng.randrange(1, 10 ** 6)) for _ in range(20000)]
    got = f.test([w[0] for w in ws], [w[1] for w in ws])
    with Pool(10) as pool:
        ref = np.array(pool.map(_gmp, [(c, d, 16) for c, d in ws], chunksize=200))
    flagged = int((got == 2).sum())
    bad = int(((got != 2) & (got.astype(bool) != ref)).sum())
    ok_d &= bad == 0 and ref.sum() > 0 and flagged < 200
    res["verdicts_L16"] = {"candidates": 20000, "differ": bad, "flagged": flagged, "primes": int(ref.sum()), "digits": len(str(number(*ws[0], 16))),
                           "steps_that_left_a_carry": int(f.left.sum())}
    print(f"56D  L = 16, |w| up to a million: 20,000 candidates: {bad} verdicts differ from GMP, {flagged} flagged ({int(ref.sum())} primes)", flush=True)
    del f
    free()
    f = Space(256)
    C0, W, D0, H = window_for(256, 3000, rows=40, cols=400)
    c, d, fac, ps, _ = f.sieve(C0, W, D0, H, limit=10 ** 8)
    keep = np.nonzero(fac == 0)[0][:1000]
    wc, wd = c[keep], d[keep]
    got = f.test(wc, wd)
    with Pool(10) as pool:
        ref = np.array(pool.map(_gmp, [(int(x), int(y), 256) for x, y in zip(wc, wd)], chunksize=10))
    flagged = int((got == 2).sum())
    bad = int(((got != 2) & (got.astype(bool) != ref)).sum())
    ok_d &= bad == 0 and ref.sum() > 0 and flagged < 10
    res["verdicts_L256"] = {"candidates": int(len(wc)), "differ": bad, "flagged": flagged, "primes": int(ref.sum()),
                            "digits": len(str(number(int(wc[0]), int(wd[0]), 256))), "steps_that_left_a_carry": int(f.left.sum())}
    print(f"56D  L = 256 ({res['verdicts_L256']['digits']:,} digits): {len(wc):,} sieved candidates: {bad} verdicts differ from GMP, {flagged} flagged "
          f"({int(ref.sum())} primes)", flush=True)
    res["56D"] = bool(ok_d)
    print("56D", "PASS" if ok_d else "FAIL", flush=True)
    record("selftest", res)
    return ok and ok_d


# ---------- 56E ----------
def sievetest(L=4096, want_digits=35000):
    f = Space(L)
    C0, W, D0, H = window_for(L, want_digits, rows=100, cols=200)
    c, d, fac, ps, secs = f.sieve(C0, W, D0, H)
    struck, left = np.nonzero(fac)[0], np.nonzero(fac == 0)[0]
    rng = random.Random(5605)
    bad = sum(f.number(int(c[i]), int(d[i])) % int(fac[i]) != 0 for i in struck.tolist())
    sample = rng.sample(left.tolist(), min(1000, len(left)))
    plist = [int(p) for p in ps]
    missed = 0
    for i in sample:
        N = f.number(int(c[i]), int(d[i]))
        missed += any(N % p == 0 for p in plist)
    predicted = 1.0
    for p in plist:
        predicted *= 1 - (2 * L * p - L * L) / (p * p)
    share = len(left) / len(c)
    ok = bad == 0 and missed == 0 and abs(share - predicted) <= 0.1 * predicted
    digits = len(str(f.number(int(c[0]), int(d[0]))))
    record("sievetest", {"L": L, "window": [int(C0), int(W), int(D0), int(H)], "digits": digits, "candidates": int(len(c)), "primes_used": int(len(ps)),
                         "seconds": secs, "struck": int(len(struck)), "strikes_with_a_wrong_factor": int(bad), "left": int(len(left)),
                         "sample_left_checked": len(sample), "missed_in_sample": int(missed), "share_left": share, "predicted_share_left": predicted, "56E": bool(ok)})
    print(f"56E  L = {L}, window of {len(c):,} candidates of about {digits:,} digits; {len(ps):,} primes; {len(struck):,} struck ({bad} with a wrong factor), "
          f"{len(left):,} left ({missed} of {len(sample):,} sampled have a missed factor); share left {share:.4f}, predicted {predicted:.4f} "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 56F ----------
def rate(L, want_digits, batch=8192, seconds=90.0):
    f = Space(L)
    C0, W, D0, H = window_for(L, want_digits, rows=120, cols=400)
    c, d, fac, ps, _ = f.sieve(C0, W, D0, H, limit=10 ** 8)
    keep = np.nonzero(fac == 0)[0][:batch]
    wc, wd = c[keep], d[keep]
    f.test(wc, wd, stop_after=20.0)
    done, secs, bits = f.test(wc, wd, stop_after=seconds)
    per = secs / done
    row = {"L": L, "batch": int(len(wc)), "digits": int(bits * math.log10(2)) + 1, "seconds_per_squaring_step": per, "tests_per_second": len(wc) / (per * bits)}
    dd = json.load(open(PATH)) if os.path.exists(PATH) else {}
    record("rate", dict(dd.get("rate", {}), **{f"{L}_{want_digits}": row}))
    print(f"56F  space spiral, L = {L} ({row['digits']:,} digits), {len(wc):,} at once: {per * 1e3:.2f} ms per squaring step -> {row['tests_per_second']:.3f} tests/s", flush=True)
    return row


# ---------- 56G ----------
def hunt(L, want_digits, key, batch=8192):
    f = Space(L)
    C0, W, D0, H = window_for(L, want_digits, rows=120, cols=400)
    t0 = time.perf_counter()
    c, d, fac, ps, sieve_secs = f.sieve(C0, W, D0, H)
    keep = np.nonzero(fac == 0)[0][:batch]
    wc, wd = c[keep], d[keep]
    print(f"{key}  L = {L}, columns from {C0:,}, rows 1 to {H}: {len(c):,} candidates, {int((fac == 0).sum()):,} left by the sieve ({sieve_secs:.0f}s); "
          f"testing {len(wc):,}", flush=True)
    flags = f.test(wc, wd, progress=[time.perf_counter(), 300])
    secs = time.perf_counter() - t0
    found = [(int(x), int(y)) for x, y, fl in zip(wc, wd, flags) if fl == 1]
    flagged = [(int(x), int(y)) for x, y, fl in zip(wc, wd, flags) if fl == 2]
    res = {"L": L, "window": [int(C0), int(W), int(D0), int(H)], "tested": int(len(wc)), "seconds": secs, "tests_per_second": len(wc) / secs,
           "found_by_gpu": len(found), "flagged": len(flagged), "steps_that_left_a_carry": int(f.left.sum()), "primes": []}
    for x, y in found:
        print(f"GPU: w = {x} + {y}i passes: N = |z^{L} - i w^{L}|^2 with z = 3w + 1, {len(str(f.number(x, y))):,} digits", flush=True)
    record(key + "_found", dict(res, found=found, flagged_list=flagged))
    del f
    free()
    if found or flagged:
        with Pool(min(8, len(found) + len(flagged))) as pool:
            fermat = pool.map(_gmp, [(x, y, L) for x, y in found + flagged])
            bpsw = pool.map(_bpsw, [(x, y, L) for x, y in found])
        res["flagged_that_are_probable_primes_by_gmp"] = int(sum(fermat[len(found):]))
        for (x, y), g, q in zip(found, fermat, bpsw):
            digits = len(str(number(x, y, L)))
            res["primes"].append({"c": x, "d": y, "form": f"|z^{L} - i*w^{L}|^2 with w = {x} + {y}i, z = 3w + 1", "digits": digits,
                                  "gmp_fermat_base_3": bool(g), "pari_bpsw": bool(q), "probable_prime": bool(g and q), "proven": False})
            print(f"CPU: w = {x} + {y}i ({digits:,} digits): GMP {bool(g)}; BPSW {bool(q)}", flush=True)
    res["confirmed"] = sum(x["probable_prime"] for x in res["primes"])
    res[key] = len(found) >= 1 and res["confirmed"] == len(found)
    res["total_seconds"] = time.perf_counter() - t0
    record(key, res)
    print(f"{key}  {len(wc):,} candidates in {secs / 60:.1f} minutes ({len(wc) / secs:.2f} tests/s): {len(found)} passed on the card, {res['confirmed']} confirmed "
          f"as probable primes, {len(flagged)} flagged -> {'PASS' if res[key] else 'FAIL'}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "sievetest":
        sievetest()
    elif cmd == "rate":
        rate(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "hunt":
        hunt(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "hunt")
