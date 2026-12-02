"""Round 48: the proven shape with a plain counter against the same shape with a quadratic multiplier, head to head.

    Both:       N = 2^b - 3m * 2^a + 1,  a = b/2.  Proth's theorem with base 3: a pass is a proof (gpu_proven.py, gpu_proven_big.py).
    Counter:    m = B + j,              j = 0, 1, 2, ...
    Quadratic:  m = B + 3t^2 + 3t,      t = 0, 1, 2, ...   (k = 3m = n^2 + n + A with n = 3t + 1, A = 3B - 2: always a multiple of 3)
    B is built so that no prime from 5 to 47 ever divides a quadratic candidate. The same B starts both.

One sieve for both, on the card: for each prime p up to the depth, the place(s) where p strikes, then the strikes on a window.
    p divides N exactly when m = r_p = (2^b + 1) / (3 * 2^a)  (mod p).
    Counter:   j = r_p - B.                       Quadratic:  3t^2 + 3t + (B - r_p) = 0, two places or none (a square root mod p).
Time is counted in full: working out the strikes, striking, testing every survivor.

Pass/fail criteria are fixed in TESTS.md (round 48, tests 58A to 58D).

  python gpu/gpu_duel.py check             58A
  python gpu/gpu_duel.py run 32            58B and 58C at 309 digits
  python gpu/gpu_duel.py run 104           58B and 58C at 1,002 digits
  python gpu/gpu_duel.py big               58D: 10,019 digits
  python gpu/gpu_duel.py rerun             58B' and 58C': 1,002 digits again, fresh candidates, both shapes tested in one batch
  python gpu/gpu_duel.py shares            the share each sieve leaves at 10,019 digits, on a large window (for 58D')
  python gpu/gpu_duel.py three 32|104      58E: linear (A), quadratic with a constant drawn at random (B, three draws), CRT quadratic (C)
  python gpu/gpu_duel.py verdict3          58E's verdicts and its picture (report/figures/fig_duel_three.png)
  python gpu/gpu_duel.py exactcheck        58F: the sieve for the exact coefficients, against GMP
  python gpu/gpu_duel.py exact 32|104      58F: k = 3(2n+1), 3(n^2+n+A) with A drawn at random (three draws), 3(n^2+n+A_CRT)
  python gpu/gpu_duel.py verdict4          58F's verdicts and its picture (report/figures/fig_duel_exact.png)
  python gpu/gpu_duel.py wheel 32|104      59D: the linear CRT wheel k = 3(Wn + r) against methods A and C
  python gpu/gpu_duel.py verdict5          59D's verdicts and its picture (report/figures/fig_duel_wheel.png)
  python gpu/gpu_duel.py times3            59E: what the multiplications by 3 cost at 10,019 digits
  python gpu/gpu_duel.py verdict           the verdicts, from the saved runs
  python gpu/gpu_duel.py picture           report/figures/fig_duel.png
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
import gpu_deep as gd
import gpu_proven as gp
from gpu_proven import cp

OUT = gp.OUT
PATH = os.path.join(OUT, "gpu_duel.json")
DEPTHS = [0, 10 ** 2, 10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6, 10 ** 7, 10 ** 8, 10 ** 9]
SMALL = [5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]
SHAPES = ("counter", "quadratic")
PLAIN = ("plain 1", "plain 2", "plain 3")                     # method B: the same quadratic with a constant drawn at random
FIVE = ("counter",) + PLAIN + ("quadratic",)
EXACT = ("A", "B1", "B2", "B3", "C")                           # 58F: m = 2n + 1;  m = n^2 + n + A (three draws of A);  m = n^2 + n + A_CRT
sys.set_int_max_str_digits(0)

KERNEL = r'''
typedef unsigned int u32;
typedef unsigned long long u64;

__device__ u32 mulmod(u32 a, u32 b, u32 p) { return (u32)((u64)a * b % p); }
__device__ u32 powmod(u32 a, u64 e, u32 p) {
    u32 r = 1;
    while (e) { if (e & 1ULL) r = mulmod(r, a, p); a = mulmod(a, a, p); e >>= 1; }
    return r;
}
// The m at which p divides N = 2^b - 3m*2^a + 1:  (2^b + 1) / (3 * 2^a)  (mod p), p >= 5.
__device__ u32 rootm(u32 p, u32 b, u32 a) {
    u32 tb = powmod(2u, b, p), ta = powmod(2u, a, p);
    u32 den = mulmod(3u, ta, p);
    return mulmod((tb + 1u) % p, powmod(den, (u64)p - 2ULL, p), p);
}

// m = c0 + c1*x:  x = (r - c0) / c1.
extern "C" __global__ void roots_line(const u32* ps, int count, u32 b, u32 a, u64 c0, u64 c1, u32* r1, u32* r2) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u32 p = ps[i];
    u32 r = rootm(p, b, a), c0p = (u32)(c0 % p), c1p = (u32)(c1 % p);
    if (c1p == 0u) { r1[i] = 0xFFFFFFFFu; r2[i] = 0xFFFFFFFFu; return; }      // p divides the wheel: by construction it never divides a candidate
    u32 d = r >= c0p ? r - c0p : r + p - c0p;
    u32 x = mulmod(d, powmod(c1p, (u64)p - 2ULL, p), p);
    r1[i] = x; r2[i] = x;
}

// m = q0 + q1*x + q2*x^2:  x = (-q1 +- sqrt(q1^2 - 4 q2 (q0 - r))) / (2 q2).  No solution: both set to 0xFFFFFFFF.
extern "C" __global__ void roots_square(const u32* ps, int count, u32 b, u32 a, u64 q0, u64 q1, u64 q2, u32* r1, u32* r2) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u32 p = ps[i];
    u32 r = rootm(p, b, a), q0p = (u32)(q0 % p), q1p = (u32)(q1 % p), q2p = (u32)(q2 % p);
    u32 c = q0p >= r ? q0p - r : q0p + p - r;                    // q0 - r
    u32 four = mulmod(4u % p, mulmod(q2p, c, p), p);
    u32 sq = mulmod(q1p, q1p, p);
    u32 d = sq >= four ? sq - four : sq + p - four;              // the discriminant
    u32 s;
    if (d == 0) s = 0;
    else {
        if (powmod(d, (p - 1) / 2, p) != 1u) { r1[i] = 0xFFFFFFFFu; r2[i] = 0xFFFFFFFFu; return; }
        u32 q = p - 1; int e = 0;                                // Tonelli-Shanks
        while (!(q & 1u)) { q >>= 1; e++; }
        if (e == 1) s = powmod(d, ((u64)p + 1) / 4, p);
        else {
            u32 z = 2;
            while (powmod(z, (p - 1) / 2, p) != p - 1) z++;
            u32 cc = powmod(z, q, p), x = powmod(d, ((u64)q + 1) / 2, p), tt = powmod(d, q, p);
            int m = e;
            while (tt != 1u) {
                int k = 0; u32 w = tt;
                while (w != 1u) { w = mulmod(w, w, p); k++; }
                u32 bb = cc;
                for (int j = 0; j < m - k - 1; j++) bb = mulmod(bb, bb, p);
                x = mulmod(x, bb, p); cc = mulmod(bb, bb, p); tt = mulmod(tt, cc, p); m = k;
            }
            s = x;
        }
    }
    u32 inv = powmod(mulmod(2u % p, q2p, p), (u64)p - 2ULL, p);
    u32 neg = q1p ? p - q1p : 0u;                                // -q1
    r1[i] = mulmod((u32)(((u64)neg + s) % p), inv, p);
    r2[i] = mulmod((u32)(((u64)neg + (p - s)) % p), inv, p);
}

extern "C" __global__ void roots_counter(const u32* ps, int count, u32 b, u32 a, u64 B, u32* r1, u32* r2) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u32 p = ps[i];
    u32 r = rootm(p, b, a), bp = (u32)(B % p);
    u32 j = r >= bp ? r - bp : r + p - bp;
    r1[i] = j; r2[i] = j;
}

// 3t^2 + 3t + (B - r) = 0 (mod p):  t = (-3 +- sqrt(9 - 12 (B - r))) / 6.  No solution: both set to 0xFFFFFFFF.
extern "C" __global__ void roots_quadratic(const u32* ps, int count, u32 b, u32 a, u64 B, u32* r1, u32* r2) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u32 p = ps[i];
    u32 r = rootm(p, b, a), bp = (u32)(B % p);
    u32 c = bp >= r ? bp - r : bp + p - r;                       // B - r
    u32 d = (u32)(((u64)9 % p + (u64)(p - mulmod(12u % p, c, p))) % p);      // the discriminant
    u32 s;
    if (d == 0) s = 0;
    else {
        if (powmod(d, (p - 1) / 2, p) != 1u) { r1[i] = 0xFFFFFFFFu; r2[i] = 0xFFFFFFFFu; return; }
        u32 q = p - 1; int e = 0;                                // Tonelli-Shanks
        while (!(q & 1u)) { q >>= 1; e++; }
        if (e == 1) s = powmod(d, ((u64)p + 1) / 4, p);
        else {
            u32 z = 2;
            while (powmod(z, (p - 1) / 2, p) != p - 1) z++;
            u32 cc = powmod(z, q, p), x = powmod(d, ((u64)q + 1) / 2, p), tt = powmod(d, q, p);
            int m = e;
            while (tt != 1u) {
                int k = 0; u32 w = tt;
                while (w != 1u) { w = mulmod(w, w, p); k++; }
                u32 bb = cc;
                for (int j = 0; j < m - k - 1; j++) bb = mulmod(bb, bb, p);
                x = mulmod(x, bb, p); cc = mulmod(bb, bb, p); tt = mulmod(tt, cc, p); m = k;
            }
            s = x;
        }
    }
    u32 inv6 = powmod(6u % p, (u64)p - 2ULL, p);
    u32 m3 = p - (3u % p);                                       // -3
    r1[i] = mulmod((u32)(((u64)m3 + s) % p), inv6, p);
    r2[i] = mulmod((u32)(((u64)m3 + (p - s)) % p), inv6, p);
}

// Each prime strikes out its own hits among the places start, start + 1, ..., start + S - 1.
extern "C" __global__ void strike(const u32* ps, const u32* r1, const u32* r2, int count, u64 start, u32 S, unsigned char* alive) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u32 a = r1[i];
    if (a == 0xFFFFFFFFu) return;
    u32 p = ps[i], b = r2[i], sp = (u32)(start % p);
    for (u64 j = (a >= sp ? a - sp : a + p - sp); j < S; j += p) alive[j] = 0;
    if (b != a) for (u64 j = (b >= sp ? b - sp : b + p - sp); j < S; j += p) alive[j] = 0;
}
'''
_mod = None
_primes = None


def kernels():
    global _mod
    if _mod is None:
        _mod = cp.RawModule(code=KERNEL)
    return _mod.get_function("roots_counter"), _mod.get_function("roots_quadratic"), _mod.get_function("strike")


def exact_kernels():
    kernels()
    return _mod.get_function("roots_line"), _mod.get_function("roots_square")


def pick_a_crt(b, a, seed=4860):
    """A such that n^2 + n + A never equals r_p modulo p, for every prime p from 5 to 47."""
    rng = random.Random(seed + b)
    x, mod = 0, 1
    for p in SMALL:
        r = root_of(p, b, a)
        ok = [v for v in range(p) if all((n * n + n + v - r) % p for n in range(p))]
        v = rng.choice(ok)
        x += mod * ((v - x) * pow(mod, -1, p) % p)
        mod *= p
    return x + mod * rng.randrange(1, 8)


def primes_from_5():
    global _primes
    if _primes is None:
        p = gd.primes_upto(10 ** 9)
        _primes = p[p >= 5]
    return _primes


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=1)


def sync():
    cp.cuda.Device(0).synchronize()


def root_of(p, b, a):
    return (pow(2, b, p) + 1) * pow(3 * pow(2, a, p), -1, p) % p


def pick_b(b, a, seed=4800):
    """B such that 3t^2 + 3t + B never equals r_p modulo p, for every prime p from 5 to 47 (so none of them divides a quadratic candidate)."""
    rng = random.Random(seed + b)
    x, mod = 0, 1
    for p in SMALL:
        r = root_of(p, b, a)
        ok = [v for v in range(p) if all((3 * t * t + 3 * t + v - r) % p for t in range(p))]
        v = rng.choice(ok)
        x += mod * ((v - x) * pow(mod, -1, p) % p)
        mod *= p
    return x + mod * rng.randrange(1, 8)


class Duel:
    def __init__(self, nl):
        self.nl, self.hl = nl, (nl + 1) // 2
        self.b, self.a = 32 * nl, 32 * self.hl
        self.B = pick_b(self.b, self.a)
        self.k_counter, self.k_quadratic, self.k_strike = kernels()
        self.digits = len(str(self.value(self.B)))
        mod = math.prod(SMALL)
        self.consts = {"counter": self.B, "quadratic": self.B}
        for k, name in enumerate(PLAIN):                         # the same size as B, no attention paid to small primes
            self.consts[name] = random.Random(4850 + k + self.b).randrange(mod, 8 * mod)
        # 58F, the exact coefficients: m = q0 + q1*x + q2*x^2
        self.poly = {"A": (1, 2, 0), "C": (pick_a_crt(self.b, self.a), 1, 1)}
        for k in range(3):
            self.poly[f"B{k + 1}"] = (random.Random(4870 + k + self.b).randrange(mod, 8 * mod), 1, 1)
        self.k_line, self.k_square = exact_kernels()
        # 59D, the linear CRT wheel: m = r + W*x with W = 5 * 7 * ... * 31 and r never equal to r_p modulo any p dividing W
        wheel = [q for q in SMALL if q <= 31]
        W = math.prod(wheel)
        rng = random.Random(4890 + self.b)
        r, mod = 0, 1
        for q in wheel:
            bad = root_of(q, self.b, self.a)
            v = rng.choice([t for t in range(q) if t != bad])
            r += mod * ((v - r) * pow(mod, -1, q) % q)
            mod *= q
        self.poly["W"] = (r, W, 0)

    def value(self, m):
        return (mpz(1) << self.b) - 3 * mpz(m) * (mpz(1) << self.a) + 1

    def m_of(self, shape, x):
        """The multiplier at place x (a whole number or an array of places)."""
        if shape in self.poly:
            q0, q1, q2 = self.poly[shape]
            return q0 + q1 * x + q2 * x * x if q2 else q0 + q1 * x
        c = self.consts[shape]
        return c + x if shape == "counter" else c + 3 * x * x + 3 * x

    def sieve(self, shape, depth, window, start=0):
        """Places start .. start+window-1 left standing by the primes from 5 up to `depth`. Returns (places on the card, seconds to work
        out the strikes, seconds to strike and gather, primes used)."""
        ps = primes_from_5()
        ps = ps[:np.searchsorted(ps, depth)]
        alive = cp.ones(window, cp.uint8)
        n = len(ps)
        t_roots = t_strike = 0.0
        if n:
            d_ps = cp.asarray(ps)
            r1, r2 = cp.empty(n, cp.uint32), cp.empty(n, cp.uint32)
            sync()
            t0 = time.perf_counter()
            if shape in self.poly:
                q0, q1, q2 = self.poly[shape]
                if q2:
                    self.k_square(*gp.grid(n, 256), (d_ps, np.int32(n), np.uint32(self.b), np.uint32(self.a), np.uint64(q0), np.uint64(q1), np.uint64(q2), r1, r2))
                else:
                    self.k_line(*gp.grid(n, 256), (d_ps, np.int32(n), np.uint32(self.b), np.uint32(self.a), np.uint64(q0), np.uint64(q1), r1, r2))
            else:
                (self.k_counter if shape == "counter" else self.k_quadratic)(*gp.grid(n, 256), (d_ps, np.int32(n), np.uint32(self.b), np.uint32(self.a),
                                                                                                 np.uint64(self.consts[shape]), r1, r2))
            sync()
            t_roots = time.perf_counter() - t0
            t0 = time.perf_counter()
            self.k_strike(*gp.grid(n, 256), (d_ps, r1, r2, np.int32(n), np.uint64(start), np.uint32(window), alive))
            places = cp.nonzero(alive)[0].astype(cp.uint64) + np.uint64(start)
            sync()
            t_strike = time.perf_counter() - t0
            del d_ps, r1, r2
        else:
            places = cp.arange(start, start + window, dtype=cp.uint64)
        return places, t_roots, t_strike, n


def share_guess(shape, depth):
    """Roughly the share of candidates a sieve to `depth` leaves (only used to size the window)."""
    if depth < 5:
        return 1.0
    ps = primes_from_5()
    top = min(depth, 10 ** 6)
    part = ps[:np.searchsorted(ps, top)].astype(np.float64)
    if shape == "quadratic":
        part = part[part > 47]
    s = float(np.prod(1.0 - 1.0 / part)) if len(part) else 1.0
    return s * (math.log(10 ** 6) / math.log(depth) if depth > 10 ** 6 else 1.0)


# ---------- 58A ----------
_PRIMORIAL = None


def _init_primorial():
    global _PRIMORIAL
    _PRIMORIAL = gmpy2.primorial(10 ** 6)


def _shares(args):
    b, a, m = args
    N = (mpz(1) << b) - 3 * mpz(m) * (mpz(1) << a) + 1
    return gmpy2.gcd(N, _PRIMORIAL) != 1


def _proth(args):
    b, a, m = args
    N = (mpz(1) << b) - 3 * mpz(m) * (mpz(1) << a) + 1
    return gmpy2.powmod(3, (N - 1) // 2, N) == N - 1


def check():
    res, ok = {}, True
    f = Duel(104)
    bad_small = bad_three = 0
    for t in range(100000):
        N = f.value(f.m_of("quadratic", t))
        bad_small += any(N % p == 0 for p in SMALL)
        bad_three += N % 3 != 2
    part1 = bad_small == 0 and bad_three == 0
    res["never_divisible"] = {"candidates": 100000, "divisible_by_a_prime_5_to_47": int(bad_small), "not_2_mod_3": int(bad_three), "B": str(f.B), "digits": f.digits}
    print(f"58A(i)   100,000 quadratic candidates of {f.digits:,} digits: {bad_small} divisible by a prime from 5 to 47; {bad_three} not 2 modulo 3", flush=True)

    part2 = True
    with Pool(4, initializer=_init_primorial) as pool:
        for shape in SHAPES:
            places, _, _, _ = f.sieve(shape, 10 ** 6, 100000)
            left = set(cp.asnumpy(places).tolist())
            has = pool.map(_shares, [(f.b, f.a, int(f.m_of(shape, x))) for x in range(100000)], chunksize=500)
            wrongly_struck = sum(1 for x in range(100000) if x not in left and not has[x])
            missed = sum(1 for x in range(100000) if x in left and has[x])
            part2 &= wrongly_struck == 0 and missed == 0
            res[f"sieve_{shape}"] = {"candidates": 100000, "left": len(left), "struck_without_a_factor": wrongly_struck, "left_with_a_factor": missed}
            print(f"58A(ii)  {shape}: 100,000 candidates sieved to a million: {len(left):,} left; {wrongly_struck} struck without a factor below a million; "
                  f"{missed} left with one", flush=True)

    part3 = True
    g = Duel(32)
    tester = gp.Proven(32, bound=0)
    with Pool(4) as pool:
        for shape in SHAPES:
            places, _, _, _ = g.sieve(shape, 10 ** 6, int(20000 / share_guess(shape, 10 ** 6) * 1.1))
            places = places[:20000]
            ms = g.m_of(shape, places)
            got = cp.asnumpy(tester.test(ms)).astype(bool)
            ref = np.array(pool.map(_proth, [(g.b, g.a, int(m)) for m in cp.asnumpy(ms).tolist()], chunksize=200))
            differ = int((got != ref).sum())
            part3 &= differ == 0 and int(ref.sum()) >= 100 and len(got) == 20000
            res[f"verdicts_{shape}"] = {"survivors": int(len(got)), "primes_by_gmp": int(ref.sum()), "primes_on_the_card": int(got.sum()), "verdicts_that_differ": differ, "digits": g.digits}
            print(f"58A(iii) {shape}: {len(got):,} survivors of {g.digits} digits: GMP finds {int(ref.sum())} primes, the card {int(got.sum())}; {differ} verdicts differ", flush=True)
    ok = part1 and part2 and part3
    res["58A"] = bool(ok)
    record("check", res)
    print("58A", "PASS" if ok else "FAIL", flush=True)
    return ok


# ---------- 58B, 58C ----------
def run(nl, target=None):
    f = Duel(nl)
    if nl <= 32:
        tester = gp.Proven(nl, bound=0)
    else:                                                       # gpu_proven.py stops without a message at 104 limbs; the large-size program handles it
        import gpu_proven_big as gpb
        tester = gpb.ProvenBig(nl, depth=10 ** 4)
    target = target or {32: 1000000, 104: 300000}[nl]
    for shape in SHAPES:                                        # warm up: compile, and let the test find its batch size
        places, _, _, _ = f.sieve(shape, 10 ** 4, 200000)
        tester.test(f.m_of(shape, places[:20000]))
    sync()
    rows = []
    for i, depth in enumerate(DEPTHS):
        for shape in (SHAPES if i % 2 == 0 else SHAPES[::-1]):  # alternate who goes first
            window = int(target / share_guess(shape, depth) * 1.02)
            places, t_roots, t_strike, nprimes = f.sieve(shape, depth, window)
            ms = f.m_of(shape, places)
            assert int(ms.max()) < gp.M_MAX
            sync()
            t0 = time.perf_counter()
            flags = tester.test(ms)
            primes = int((flags == 1).sum())
            sync()
            t_test = time.perf_counter() - t0
            total = t_roots + t_strike + t_test
            rows.append({"shape": shape, "depth": depth, "window": window, "primes_in_sieve": nprimes, "survivors": int(len(ms)), "primes": primes,
                         "seconds_strikes_worked_out": t_roots, "seconds_striking": t_strike, "seconds_testing": t_test, "seconds_total": total,
                         "primes_per_1000_tests": 1000.0 * primes / len(ms), "primes_per_second": primes / total,
                         "primes_per_second_long_run": primes / (t_strike + t_test), "primes_per_candidate": primes / window})
            r = rows[-1]
            print(f"       {f.digits:,} digits, depth {depth:>13,}, {shape:9s}: {r['survivors']:>9,} survivors of {window:>11,}; {primes:>6,} proven primes; "
                  f"{r['primes_per_1000_tests']:6.2f} per 1,000 tests; strikes {t_roots:6.2f}s + {t_strike:5.2f}s, tests {t_test:6.1f}s; {r['primes_per_second']:8.1f} primes/s", flush=True)
            del places, ms, flags
            cp.get_default_memory_pool().free_all_blocks()
    record(f"run_{nl}", {"nl": nl, "digits": f.digits, "B": str(f.B), "target_survivors": target, "rows": rows})
    return rows


def judge(rows):
    """58B and 58C for one size."""
    get = lambda shape, depth: next(r for r in rows if r["shape"] == shape and r["depth"] == depth)
    out = {"by_depth": []}
    pooled = {s: [0, 0] for s in SHAPES}
    within = True
    win_at_depth = False
    for depth in DEPTHS:
        c, q = get("counter", depth), get("quadratic", depth)
        pc, pq = c["primes"] / c["survivors"], q["primes"] / q["survivors"]
        se = math.sqrt(pc * (1 - pc) / c["survivors"] + pq * (1 - pq) / q["survivors"])
        z = (pq - pc) / se if se else 0.0
        rate_ratio = q["primes_per_second"] / c["primes_per_second"]
        rate_se = rate_ratio * math.sqrt(1.0 / max(c["primes"], 1) + 1.0 / max(q["primes"], 1))
        row = {"depth": depth, "per_test_ratio": pq / pc, "per_test_z": z, "rate_ratio": rate_ratio, "rate_ratio_standard_error": rate_se,
               "long_run_rate_ratio": q["primes_per_second_long_run"] / c["primes_per_second_long_run"],
               "strike_cost_ratio": (q["seconds_strikes_worked_out"] / c["seconds_strikes_worked_out"]) if c["seconds_strikes_worked_out"] else None}
        out["by_depth"].append(row)
        if depth >= 1000:
            within &= abs(z) < 3
            for s, r in (("counter", c), ("quadratic", q)):
                pooled[s][0] += r["primes"]
                pooled[s][1] += r["survivors"]
            if rate_ratio >= 1.05 and (rate_ratio - 1) / rate_se > 3:
                win_at_depth = True
    r0 = out["by_depth"][0]["per_test_ratio"]
    pooled_ratio = (pooled["quadratic"][0] / pooled["quadratic"][1]) / (pooled["counter"][0] / pooled["counter"][1])
    best = {s: max((r for r in rows if r["shape"] == s), key=lambda r: r["primes_per_second"]) for s in SHAPES}
    best_long = {s: max((r for r in rows if r["shape"] == s), key=lambda r: r["primes_per_second_long_run"]) for s in SHAPES}
    out.update({"no_sieve_per_test_ratio": r0, "pooled_per_test_ratio_from_1000": pooled_ratio, "all_within_3_standard_errors_from_1000": bool(within),
                "58B": bool(2.0 <= r0 <= 2.6 and within and abs(pooled_ratio - 1) < 0.03),
                "best_counter": {"depth": best["counter"]["depth"], "primes_per_second": best["counter"]["primes_per_second"]},
                "best_quadratic": {"depth": best["quadratic"]["depth"], "primes_per_second": best["quadratic"]["primes_per_second"]},
                "best_rate_ratio": best["quadratic"]["primes_per_second"] / best["counter"]["primes_per_second"],
                "best_long_run_rate_ratio": best_long["quadratic"]["primes_per_second_long_run"] / best_long["counter"]["primes_per_second_long_run"],
                "wins_at_some_depth_from_1000": bool(win_at_depth)})
    out["58C_supported"] = bool(out["best_rate_ratio"] >= 1.05 or win_at_depth)
    return out


# ---------- 58D ----------
def big(nl=1040, job=8192):
    import gpu_proven_big as gpb
    f = Duel(nl)
    tester = gpb.ProvenBig(nl, depth=10 ** 4)
    rows = []
    f.sieve("counter", 10 ** 4, 100000)
    f.sieve("quadratic", 10 ** 4, 100000)
    for depth in DEPTHS:
        for shape in SHAPES:
            window = int(job / share_guess(shape, depth) * 1.02)
            best = None
            for _ in range(3):                                  # the sieve is quick: take the best of three timings
                places, t_roots, t_strike, nprimes = f.sieve(shape, depth, window)
                if best is None or t_roots + t_strike < best[1] + best[2]:
                    best = (int(len(places)), t_roots, t_strike)
                del places
            rows.append({"shape": shape, "depth": depth, "window": window, "survivors": best[0], "seconds_strikes_worked_out": best[1], "seconds_striking": best[2]})
            print(f"       {f.digits:,} digits, depth {depth:>13,}, {shape:9s}: {best[0]:,} survivors of {window:,}; strikes {best[1]:.2f}s + {best[2]:.2f}s", flush=True)
    places, _, _, _ = f.sieve("counter", 10 ** 9, int(4096 / share_guess("counter", 10 ** 9) * 1.1))
    ms = f.m_of("counter", places[:4096])
    tester.test(ms, stop_after=20.0)
    done, secs = tester.test(ms, stop_after=60.0)
    rate = len(ms) / (secs / done * (f.b - 1))
    print(f"       test rate at {f.digits:,} digits, 4,096 at once: {rate:.2f} tests a second", flush=True)
    sanity = {}
    for shape in SHAPES:
        places, _, _, _ = f.sieve(shape, 10 ** 9, int(4096 / share_guess(shape, 10 ** 9) * 1.1))
        ms = f.m_of(shape, places[:4096])
        t0 = time.perf_counter()
        flags = cp.asnumpy(tester.test(ms))
        secs = time.perf_counter() - t0
        found = [int(m) for m, fl in zip(cp.asnumpy(ms).tolist(), flags) if fl == 1]
        with Pool(4) as pool:
            ref = pool.map(_proth, [(f.b, f.a, m) for m in found])
        sanity[shape] = {"tested": int(len(ms)), "seconds": secs, "proven_on_the_card": len(found), "confirmed_by_gmp": int(sum(ref)),
                         "primes": [f"2^{f.b} - {3 * m}*2^{f.a} + 1" for m in found]}
        print(f"       sanity batch, {shape}: {len(ms):,} survivors at depth a billion in {secs:.0f}s: {len(found)} proven primes on the card, {sum(ref)} confirmed by GMP", flush=True)
    record("big", {"nl": nl, "digits": f.digits, "B": str(f.B), "job": job, "tests_per_second": rate, "rows": rows, "sanity": sanity})


def judge_big(d, small):
    """Primes an hour for a job of `job` tests, from the measured sieve times, the measured test rate and the primes per candidate of 58B."""
    ln_small, ln_big = small["digits"] * math.log(10), d["digits"] * math.log(10)
    kappa = {}
    for s in SHAPES:                                            # primes per raw candidate, times ln N: a constant of the shape
        rs = [r for r in small["rows"] if r["shape"] == s]
        kappa[s] = sum(r["primes"] for r in rs) / sum(r["window"] for r in rs) * ln_small
    rows = []
    for r in d["rows"]:
        share = r["survivors"] / r["window"]
        density = kappa[r["shape"]] / ln_big / share
        seconds = r["seconds_strikes_worked_out"] + r["seconds_striking"] + d["job"] / d["tests_per_second"]
        rows.append(dict(r, share_left=share, primes_per_1000_tests=1000 * density, expected_primes=d["job"] * density, seconds_total=seconds,
                         primes_per_hour=3600 * d["job"] * density / seconds))
    best = {s: max((r for r in rows if r["shape"] == s), key=lambda r: r["primes_per_hour"]) for s in SHAPES}
    by_depth = [{"depth": depth, "rate_ratio": next(r for r in rows if r["shape"] == "quadratic" and r["depth"] == depth)["primes_per_hour"]
                 / next(r for r in rows if r["shape"] == "counter" and r["depth"] == depth)["primes_per_hour"]} for depth in DEPTHS]
    ratio = best["quadratic"]["primes_per_hour"] / best["counter"]["primes_per_hour"]
    wins = any(x["rate_ratio"] >= 1.05 for x in by_depth if x["depth"] >= 1000)
    return {"rows": rows, "by_depth": by_depth, "kappa": kappa, "best_counter": {"depth": best["counter"]["depth"], "primes_per_hour": best["counter"]["primes_per_hour"]},
            "best_quadratic": {"depth": best["quadratic"]["depth"], "primes_per_hour": best["quadratic"]["primes_per_hour"]}, "best_rate_ratio": ratio,
            "58D_supported": bool(ratio >= 1.05 or wins)}

# ---------- 58B' and 58C': the re-run at 1,002 digits ----------
def together(f, tester, depth, target, start):
    """Sieve each shape on fresh places, then test both shapes' survivors in ONE batch and share the testing time by the number tested."""
    got = {}
    for shape in SHAPES:
        window = int(target / share_guess(shape, depth) * 1.02)
        places, t_roots, t_strike, nprimes = f.sieve(shape, depth, window, start)
        got[shape] = (window, f.m_of(shape, places), t_roots, t_strike, nprimes)
        del places
    both = cp.concatenate([got["counter"][1], got["quadratic"][1]])
    assert int(both.max()) < gp.M_MAX
    sync()
    t0 = time.perf_counter()
    flags = tester.test(both)
    sync()
    t_test = time.perf_counter() - t0
    each = t_test / len(both)
    cut = len(got["counter"][1])
    rows = []
    for shape, part in (("counter", flags[:cut]), ("quadratic", flags[cut:])):
        window, ms, t_roots, t_strike, nprimes = got[shape]
        primes, n = int((part == 1).sum()), int(len(ms))
        total = t_roots + t_strike + n * each
        rows.append({"shape": shape, "depth": depth, "start": start, "window": window, "primes_in_sieve": nprimes, "survivors": n, "primes": primes,
                     "seconds_strikes_worked_out": t_roots, "seconds_striking": t_strike, "seconds_testing": n * each, "seconds_total": total,
                     "seconds_for_one_test": each, "primes_per_1000_tests": 1000.0 * primes / n, "primes_per_second": primes / total,
                     "primes_per_second_long_run": primes / (t_strike + n * each), "primes_per_candidate": primes / window})
    del both, flags, got
    cp.get_default_memory_pool().free_all_blocks()
    return rows


def rerun(nl=104):
    import gpu_proven_big as gpb
    f = Duel(nl)
    tester = gpb.ProvenBig(nl, depth=10 ** 4)
    together(f, tester, 10 ** 4, 20000, 5 * 10 ** 6)             # warm up
    parts = [together(f, tester, 10 ** 6, 250000, 50 * 10 ** 6 + i * 3 * 10 ** 6) for i in range(6)]      # six windows that do not overlap, to fit the card's memory
    big_sample = [{"shape": s, "depth": 10 ** 6, "survivors": sum(p[k]["survivors"] for p in parts), "primes": sum(p[k]["primes"] for p in parts),
                   "window": sum(p[k]["window"] for p in parts)} for k, s in enumerate(SHAPES)]
    for r in big_sample:
        r["primes_per_1000_tests"] = 1000.0 * r["primes"] / r["survivors"]
    c, q = big_sample
    pc, pq = c["primes"] / c["survivors"], q["primes"] / q["survivors"]
    se = math.sqrt(pc * (1 - pc) / c["survivors"] + pq * (1 - pq) / q["survivors"])
    ratio, z = pq / pc, (pq - pc) / se
    ok = abs(ratio - 1) < 0.03 and abs(z) < 3
    print(f"58B'  {f.digits:,} digits, depth a million, fresh candidates: counter {c['primes']:,} proven primes in {c['survivors']:,} tests ({c['primes_per_1000_tests']:.3f} per 1,000), "
          f"quadratic {q['primes']:,} in {q['survivors']:,} ({q['primes_per_1000_tests']:.3f}); ratio {ratio:.4f}, {z:+.1f} standard errors -> {'PASS' if ok else 'FAIL'}", flush=True)
    rows = []
    for depth in DEPTHS:
        pair = together(f, tester, depth, 300000, 10 * 10 ** 6)
        rows += pair
        for r in pair:
            print(f"       {f.digits:,} digits, depth {depth:>13,}, {r['shape']:9s}: {r['survivors']:>8,} survivors of {r['window']:>10,}; {r['primes']:>5,} proven primes; "
                  f"{r['primes_per_1000_tests']:6.2f} per 1,000 tests; strikes {r['seconds_strikes_worked_out']:5.2f}s + {r['seconds_striking']:4.2f}s, "
                  f"tests {r['seconds_testing']:5.1f}s; {r['primes_per_second']:7.1f} primes/s", flush=True)
    record("rerun_104", {"nl": nl, "digits": f.digits, "B": str(f.B), "big_sample": big_sample, "big_sample_ratio": ratio, "big_sample_z": z, "58B_prime": bool(ok), "rows": rows})


def shares(nl=1040, window=4000000):
    """The share of candidates each sieve leaves at this size, on a large window (no testing)."""
    f = Duel(nl)
    out = []
    for depth in DEPTHS:
        row = {"depth": depth}
        for shape in SHAPES:
            places, _, _, _ = f.sieve(shape, depth, window)
            row[shape] = len(places) / window
            del places
        out.append(row)
        print(f"       {f.digits:,} digits, depth {depth:>13,}: share left, counter {row['counter']:.5f}, quadratic {row['quadratic']:.5f}, ratio {row['quadratic'] / row['counter']:.4f}", flush=True)
    record("shares_big", {"nl": nl, "digits": f.digits, "window": window, "rows": out})


def judge_big2(d, sh):
    """58D': primes an hour for the job, from the measured sieve times and test rate. From depth 1,000 up both shapes get the counter's primes
    per test, e^gamma ln(depth) / ln N; below that the quadratic gets its measured advantage, (share ratio at the deepest depth) / (share ratio there)."""
    ln_n = d["digits"] * math.log(10)
    limit = sh["rows"][-1]["quadratic"] / sh["rows"][-1]["counter"]
    rows = []
    for r in d["rows"]:
        s_row = next(x for x in sh["rows"] if x["depth"] == r["depth"])
        base = 3.0 / ln_n / s_row["counter"]                    # the counter: 3 / ln N primes per candidate (never even, never a multiple of 3)
        edge = 1.0 if r["shape"] == "counter" or r["depth"] >= 1000 else limit / (s_row["quadratic"] / s_row["counter"])
        density = base * edge
        seconds = r["seconds_strikes_worked_out"] + r["seconds_striking"] + d["job"] / d["tests_per_second"]
        rows.append(dict(r, primes_per_1000_tests=1000 * density, expected_primes=d["job"] * density, seconds_total=seconds, primes_per_hour=3600 * d["job"] * density / seconds))
    best = {s: max((r for r in rows if r["shape"] == s), key=lambda r: r["primes_per_hour"]) for s in SHAPES}
    by_depth = [{"depth": depth, "rate_ratio": next(r for r in rows if r["shape"] == "quadratic" and r["depth"] == depth)["primes_per_hour"]
                 / next(r for r in rows if r["shape"] == "counter" and r["depth"] == depth)["primes_per_hour"]} for depth in DEPTHS]
    ratio = best["quadratic"]["primes_per_hour"] / best["counter"]["primes_per_hour"]
    wins = any(x["rate_ratio"] >= 1.05 for x in by_depth if x["depth"] >= 1000)
    return {"rows": rows, "by_depth": by_depth, "share_ratio_in_the_limit": limit,
            "best_counter": {"depth": best["counter"]["depth"], "primes_per_hour": best["counter"]["primes_per_hour"]},
            "best_quadratic": {"depth": best["quadratic"]["depth"], "primes_per_hour": best["quadratic"]["primes_per_hour"]}, "best_rate_ratio": ratio,
            "58D_prime_supported": bool(ratio >= 1.05 or wins)}

# ---------- 58E: three methods ----------
def together_many(f, tester, depth, target, start, shapes):
    """As `together`, for any number of sequences. The window for each is sized from a small trial sieve, which is not timed."""
    got = {}
    for shape in shapes:
        trial, _, _, _ = f.sieve(shape, depth, 200000, start)
        window = int(target / (len(trial) / 200000) * 1.02)
        del trial
        places, t_roots, t_strike, nprimes = f.sieve(shape, depth, window, start)
        got[shape] = (window, f.m_of(shape, places), t_roots, t_strike, nprimes)
        del places
    every = cp.concatenate([got[sh][1] for sh in shapes])
    assert int(every.max()) < gp.M_MAX
    sync()
    t0 = time.perf_counter()
    flags = tester.test(every)
    sync()
    each = (time.perf_counter() - t0) / len(every)
    rows, at = [], 0
    for shape in shapes:
        window, ms, t_roots, t_strike, nprimes = got[shape]
        n = int(len(ms))
        primes = int((flags[at:at + n] == 1).sum())
        at += n
        total = t_roots + t_strike + n * each
        rows.append({"shape": shape, "depth": depth, "start": start, "window": window, "primes_in_sieve": nprimes, "survivors": n, "primes": primes,
                     "seconds_strikes_worked_out": t_roots, "seconds_striking": t_strike, "seconds_testing": n * each, "seconds_total": total,
                     "seconds_for_one_test": each, "primes_per_1000_tests": 1000.0 * primes / n, "primes_per_second": primes / total,
                     "primes_per_second_long_run": primes / (t_strike + n * each), "primes_per_candidate": primes / window})
    del every, flags, got
    cp.get_default_memory_pool().free_all_blocks()
    return rows


def three(nl):
    f = Duel(nl)
    if nl <= 32:
        tester = gp.Proven(nl, bound=0)
    else:
        import gpu_proven_big as gpb
        tester = gpb.ProvenBig(nl, depth=10 ** 4)
    target = {32: 500000, 104: 150000}[nl]
    together_many(f, tester, 10 ** 4, 20000, 90 * 10 ** 6, FIVE)       # warm up
    rows = []
    for depth in DEPTHS:
        part = together_many(f, tester, depth, target, 100 * 10 ** 6, FIVE)
        rows += part
        for r in part:
            print(f"       {f.digits:,} digits, depth {depth:>13,}, {r['shape']:9s}: {r['survivors']:>8,} survivors of {r['window']:>10,}; {r['primes']:>6,} proven primes; "
                  f"{r['primes_per_1000_tests']:6.2f} per 1,000 tests; strikes {r['seconds_strikes_worked_out']:5.2f}s + {r['seconds_striking']:4.2f}s, "
                  f"tests {r['seconds_testing']:5.1f}s; {r['primes_per_second']:9.1f} primes/s", flush=True)
    record(f"three_{nl}", {"nl": nl, "digits": f.digits, "constants": {k: str(v) for k, v in f.consts.items()}, "target_survivors": target, "rows": rows})


def verdict3():
    d = json.load(open(PATH))
    out = {}
    for nl in (32, 104):
        if f"three_{nl}" not in d:
            continue
        run_ = d[f"three_{nl}"]
        rows = run_["rows"]
        get = lambda shape, depth: next(r for r in rows if r["shape"] == shape and r["depth"] == depth)
        res = {"digits": run_["digits"], "against_A": {}}
        print(f"{run_['digits']:,} digits. Proven primes a second with everything counted, as a multiple of method A's (and primes per test in brackets):", flush=True)
        print("       depth          " + "".join(f"{name:>20s}" for name in FIVE[1:]), flush=True)
        for depth in DEPTHS:
            a = get("counter", depth)
            cells = []
            for name in FIVE[1:]:
                r = get(name, depth)
                cells.append(f"{r['primes_per_second'] / a['primes_per_second']:9.3f} ({r['primes_per_1000_tests'] / a['primes_per_1000_tests']:5.3f})  ")
            print(f"       {depth:>13,}  " + "".join(f"{c:>20s}" for c in cells), flush=True)
        for name in FIVE[1:]:
            pair = [dict(r, shape="counter") for r in rows if r["shape"] == "counter"] + [dict(r, shape="quadratic") for r in rows if r["shape"] == name]
            j = judge(pair)
            res["against_A"][name] = j
            print(f"  58E  {name:9s} against A: best rate {j['best_quadratic']['primes_per_second']:.1f} (depth {j['best_quadratic']['depth']:,}) against "
                  f"{j['best_counter']['primes_per_second']:.1f} (depth {j['best_counter']['depth']:,}), ratio {j['best_rate_ratio']:.3f}; with no sieve "
                  f"{j['by_depth'][0]['rate_ratio']:.2f} times; wins at some depth from 1,000: {j['wins_at_some_depth_from_1000']} "
                  f"-> {'BETTER' if j['58C_supported'] else 'not better'}", flush=True)
        out[str(nl)] = res
    record("verdict3", out)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    INK, INK2, MUTED, GRID, AXIS, BLUE, ORANGE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6", "#eb6834"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": "white",
                         "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
    sizes = [nl for nl in (32, 104) if f"three_{nl}" in d]
    fig, axes = plt.subplots(1, len(sizes), figsize=(5.0 * len(sizes), 4.0), squeeze=False)
    xs = [1 if x == 0 else x for x in DEPTHS]
    lo, hi = 0.55, 1.65
    for ax, nl in zip(axes[0], sizes):
        rows = d[f"three_{nl}"]["rows"]
        get = lambda shape, depth: next(r for r in rows if r["shape"] == shape and r["depth"] == depth)
        ax.axhspan(0.95, 1.05, color="#eef1f4", zorder=0)
        ax.axhline(1.0, color=INK2, linewidth=1.4, zorder=2, label="A: linear (the yardstick)")
        note = []
        for name, colour, marker, label, width in (("plain 1", ORANGE, "o", "B: quadratic, constant drawn at random (three draws)", 1.2), ("plain 2", ORANGE, "v", None, 1.2),
                                                   ("plain 3", ORANGE, "D", None, 1.2), ("quadratic", BLUE, "s", "C: quadratic, constant built to dodge small primes", 1.9)):
            ys = [get(name, dep)["primes_per_second"] / get("counter", dep)["primes_per_second"] for dep in DEPTHS]
            ax.plot(xs, [min(max(y, lo), hi) for y in ys], color=colour, marker=marker, linewidth=width, markersize=4.5, label=label, zorder=3)
            if ys[0] > hi:
                note.append(f"{ys[0]:.1f}")
        if note:
            ax.text(2.2, hi - 0.03, "C with no sieve: " + ", ".join(note) + " times (off the chart)", fontsize=8, color=BLUE, va="top")
        ax.set_xscale("log")
        ax.set_xticks([1, 100, 10 ** 3, 10 ** 6, 10 ** 9])
        ax.set_xticklabels(["none", "100", "1,000", "a million", "a billion"], fontsize=8.5)
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlim(0.7, 4e9)
        ax.set_ylim(lo, hi)
        ax.set_xlabel("How deep the sieve goes")
        ax.set_ylabel("Speed ÷ method A's speed")
        ax.set_title(f"{d[f'three_{nl}']['digits']:,} digits", fontsize=10)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=8.2, bbox_to_anchor=(0.5, -0.05))
    fig.suptitle("Proven primes a second, all time counted, against the existing linear method", fontsize=10.5, y=1.0)
    fig.tight_layout()
    out_path = os.path.join(_paths.ROOT, "report", "figures", "fig_duel_three.png")
    fig.savefig(out_path)
    plt.close(fig)
    print("wrote", out_path)

# ---------- 58F: the exact coefficients ----------
def exactcheck():
    f = Duel(104)
    P = gmpy2.primorial(10 ** 6)
    ok = True
    res = {}
    for shape in EXACT:
        start = 100 * 10 ** 6 + 4321
        places, _, _, _ = f.sieve(shape, 10 ** 6, 20000, start)
        left = set(cp.asnumpy(places).tolist())
        wrong = 0
        small = 0
        for x in range(start, start + 20000):
            N = f.value(f.m_of(shape, x))
            wrong += (gmpy2.gcd(N, P) != 1) == (x in left)
            if shape == "C":
                small += any(N % q == 0 for q in SMALL)
        ok &= wrong == 0 and small == 0
        res[shape] = {"places": 20000, "left": len(left), "wrong_either_way": wrong}
        print(f"58F  check, {shape}: 20,000 places sieved to a million: {len(left):,} left; {wrong} wrong either way"
              + (f"; {small} of C's candidates divisible by a prime from 5 to 47" if shape == "C" else ""), flush=True)
    res["ok"] = bool(ok)
    res["formulas"] = {k: f"m = {v[0]} + {v[1]}*n" + (f" + {v[2]}*n^2" if v[2] else "") for k, v in f.poly.items()}
    record("exact_check", res)
    print("58F  check", "PASS" if ok else "FAIL", flush=True)
    return ok


def exact(nl):
    f = Duel(nl)
    if nl <= 32:
        tester = gp.Proven(nl, bound=0)
    else:
        import gpu_proven_big as gpb
        tester = gpb.ProvenBig(nl, depth=10 ** 4)
    target = {32: 500000, 104: 150000}[nl]
    together_many(f, tester, 10 ** 4, 20000, 90 * 10 ** 6, EXACT)      # warm up
    rows = []
    for depth in DEPTHS:
        part = together_many(f, tester, depth, target, 100 * 10 ** 6, EXACT)
        rows += part
        for r in part:
            print(f"       {f.digits:,} digits, depth {depth:>13,}, {r['shape']:2s}: {r['survivors']:>8,} survivors of {r['window']:>10,}; {r['primes']:>6,} proven primes; "
                  f"{r['primes_per_1000_tests']:6.2f} per 1,000 tests; sieve {r['seconds_strikes_worked_out'] + r['seconds_striking']:5.2f}s, total {r['seconds_total']:6.2f}s; "
                  f"{3600 * r['primes_per_second']:13,.0f} primes per GPU-hour", flush=True)
    record(f"exact_{nl}", {"nl": nl, "digits": f.digits, "formulas": {k: [str(v[0]), v[1], v[2]] for k, v in f.poly.items()}, "target_survivors": target, "rows": rows})


def verdict4():
    d = json.load(open(PATH))
    out = {}
    for nl in (32, 104):
        if f"exact_{nl}" not in d:
            continue
        run_ = d[f"exact_{nl}"]
        rows = run_["rows"]
        get = lambda shape, depth: next(r for r in rows if r["shape"] == shape and r["depth"] == depth)
        res = {"digits": run_["digits"], "against_A": {}}
        print(f"{run_['digits']:,} digits. Proven primes per GPU-hour with everything counted, as a multiple of method A's (primes per test in brackets):", flush=True)
        print("       depth          " + "".join(f"{name:>20s}" for name in EXACT[1:]), flush=True)
        for depth in DEPTHS:
            a = get("A", depth)
            cells = [f"{get(n_, depth)['primes_per_second'] / a['primes_per_second']:9.3f} ({get(n_, depth)['primes_per_1000_tests'] / a['primes_per_1000_tests']:5.3f})  " for n_ in EXACT[1:]]
            print(f"       {depth:>13,}  " + "".join(f"{c:>20s}" for c in cells), flush=True)
        for name in EXACT[1:]:
            pair = [dict(r, shape="counter") for r in rows if r["shape"] == "A"] + [dict(r, shape="quadratic") for r in rows if r["shape"] == name]
            j = judge(pair)
            res["against_A"][name] = j
            print(f"  58F  {name:2s} against A: best {3600 * j['best_quadratic']['primes_per_second']:,.0f} an hour (depth {j['best_quadratic']['depth']:,}) against "
                  f"{3600 * j['best_counter']['primes_per_second']:,.0f} (depth {j['best_counter']['depth']:,}), ratio {j['best_rate_ratio']:.3f}; with no sieve "
                  f"{j['by_depth'][0]['rate_ratio']:.2f} times; wins at some depth from 1,000: {j['wins_at_some_depth_from_1000']} "
                  f"-> {'BETTER' if j['58C_supported'] else 'not better'}", flush=True)
        out[str(nl)] = res
    record("verdict4", out)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    INK, INK2, MUTED, GRID, AXIS, BLUE, ORANGE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6", "#eb6834"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": "white",
                         "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
    sizes = [nl for nl in (32, 104) if f"exact_{nl}" in d]
    fig, axes = plt.subplots(2, len(sizes), figsize=(5.0 * len(sizes), 7.4), squeeze=False)
    xs = [1 if x == 0 else x for x in DEPTHS]
    lo, hi = 0.4, 1.65
    look = (("A", INK2, "o", "A: k = 3(2n + 1)", 1.9), ("B1", ORANGE, "o", "B: k = 3(n² + n + A), A drawn at random (three draws)", 1.2), ("B2", ORANGE, "v", None, 1.2),
            ("B3", ORANGE, "D", None, 1.2), ("C", BLUE, "s", "C: k = 3(n² + n + A_CRT)", 1.9))
    thousands = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")
    for col, nl in enumerate(sizes):
        rows = d[f"exact_{nl}"]["rows"]
        get = lambda shape, depth: next(r for r in rows if r["shape"] == shape and r["depth"] == depth)
        each = sum(r["seconds_for_one_test"] for r in rows) / len(rows)       # the average time of one test, so that the card's swings between batches do not bend the curves
        hour = lambda r: 3600 * r["primes"] / (r["seconds_strikes_worked_out"] + r["seconds_striking"] + r["survivors"] * each)
        ax = axes[0][col]
        for name, colour, marker, label, width in look:
            ax.plot(xs, [hour(get(name, dep)) for dep in DEPTHS], color=colour, marker=marker, linewidth=width, markersize=4.5, label=label, zorder=3)
        ax.set_ylabel("Proven primes per GPU-hour")
        ax.set_title(f"{d[f'exact_{nl}']['digits']:,} digits", fontsize=10)
        ax.set_ylim(0, None)
        ax.yaxis.set_major_formatter(thousands)
        ax = axes[1][col]
        ax.axhspan(0.95, 1.05, color="#eef1f4", zorder=0)
        ax.axhline(1.0, color=INK2, linewidth=1.4, zorder=2)
        note = []
        for name, colour, marker, label, width in look[1:]:
            ys = [hour(get(name, dep)) / hour(get("A", dep)) for dep in DEPTHS]
            ax.plot(xs, [min(max(y, lo), hi) for y in ys], color=colour, marker=marker, linewidth=width, markersize=4.5, zorder=3)
            if ys[0] > hi:
                note.append(f"{ys[0]:.1f}")
        if note:
            ax.text(2.2, hi - 0.03, "C with no sieve: " + ", ".join(note) + " times (off the chart)", fontsize=8, color=BLUE, va="top")
        ax.text(3e9, 1.055, "within 5%: a tie", ha="right", va="bottom", fontsize=7.5, color=MUTED)
        ax.set_ylabel("Primes per GPU-hour ÷ method A's")
        ax.set_ylim(lo, hi)
        for a2 in (axes[0][col], axes[1][col]):
            a2.set_xscale("log")
            a2.set_xticks([1, 100, 10 ** 3, 10 ** 6, 10 ** 9])
            a2.set_xticklabels(["none", "100", "1,000", "a million", "a billion"], fontsize=8.5)
            a2.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
            a2.set_xlim(0.7, 4e9)
            a2.set_xlabel("How deep the sieve goes")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=1, fontsize=8.5, bbox_to_anchor=(0.5, -0.07))
    fig.suptitle("The three methods with their exact coefficients: proven primes per GPU-hour, all time counted", fontsize=10.5, y=1.0)
    fig.tight_layout()
    out_path = os.path.join(_paths.ROOT, "report", "figures", "fig_duel_exact.png")
    fig.savefig(out_path)
    plt.close(fig)
    print("wrote", out_path)

# ---------- 59D: the linear CRT wheel ----------
TRIO = ("A", "W", "C")


def wheel(nl):
    f = Duel(nl)
    if nl <= 32:
        tester = gp.Proven(nl, bound=0)
    else:
        import gpu_proven_big as gpb
        tester = gpb.ProvenBig(nl, depth=10 ** 4)
    bad = sum(any(f.value(f.m_of("W", x)) % q == 0 for q in SMALL if q <= 31) for x in range(20000))
    print(f"59D  {f.digits:,} digits: of 20,000 wheel candidates, {bad} divisible by a prime from 5 to 31", flush=True)
    target = {32: 500000, 104: 150000}[nl]
    together_many(f, tester, 10 ** 4, 20000, 0, TRIO)                  # warm up
    rows = []
    for depth in DEPTHS:
        part = together_many(f, tester, depth, target, 0, TRIO)
        rows += part
        for r in part:
            print(f"       {f.digits:,} digits, depth {depth:>13,}, {r['shape']:2s}: {r['survivors']:>8,} survivors of {r['window']:>10,}; {r['primes']:>6,} proven primes; "
                  f"{r['primes_per_1000_tests']:6.2f} per 1,000 tests; sieve {r['seconds_strikes_worked_out'] + r['seconds_striking']:5.2f}s, total {r['seconds_total']:6.2f}s; "
                  f"{3600 * r['primes_per_second']:13,.0f} primes per GPU-hour", flush=True)
    record(f"wheel_{nl}", {"nl": nl, "digits": f.digits, "wheel_candidates_divisible_by_5_to_31": bad, "formulas": {k: [str(v[0]), str(v[1]), v[2]] for k, v in f.poly.items()},
                           "target_survivors": target, "rows": rows})


def verdict5():
    d = json.load(open(PATH))
    out = {}
    for nl in (32, 104):
        if f"wheel_{nl}" not in d:
            continue
        run_ = d[f"wheel_{nl}"]
        rows = run_["rows"]
        get = lambda shape, depth: next(r for r in rows if r["shape"] == shape and r["depth"] == depth)
        res = {"digits": run_["digits"], "against_A": {}}
        print(f"{run_['digits']:,} digits. Proven primes per GPU-hour, everything counted, as a multiple of method A's (primes per test in brackets):", flush=True)
        print("       depth                   wheel (W)        CRT quadratic (C)", flush=True)
        for depth in DEPTHS:
            a = get("A", depth)
            cells = [f"{get(n_, depth)['primes_per_second'] / a['primes_per_second']:9.3f} ({get(n_, depth)['primes_per_1000_tests'] / a['primes_per_1000_tests']:5.3f})" for n_ in ("W", "C")]
            print(f"       {depth:>13,}  " + "".join(f"{c:>22s}" for c in cells), flush=True)
        for name in ("W", "C"):
            pair = [dict(r, shape="counter") for r in rows if r["shape"] == "A"] + [dict(r, shape="quadratic") for r in rows if r["shape"] == name]
            j = judge(pair)
            res["against_A"][name] = j
            print(f"  59D  {name} against A: best {3600 * j['best_quadratic']['primes_per_second']:,.0f} an hour (depth {j['best_quadratic']['depth']:,}) against "
                  f"{3600 * j['best_counter']['primes_per_second']:,.0f} (depth {j['best_counter']['depth']:,}), ratio {j['best_rate_ratio']:.3f}; with no sieve "
                  f"{j['by_depth'][0]['rate_ratio']:.2f} times; wins at some depth from 1,000: {j['wins_at_some_depth_from_1000']} "
                  f"-> {'BETTER' if j['58C_supported'] else 'not better'}", flush=True)
        out[str(nl)] = res
    record("verdict5", out)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    INK, INK2, MUTED, GRID, AXIS, BLUE, AQUA = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6", "#1baf7a"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": "white",
                         "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
    sizes = [nl for nl in (32, 104) if f"wheel_{nl}" in d]
    fig, axes = plt.subplots(1, len(sizes), figsize=(5.0 * len(sizes), 3.9), squeeze=False)
    xs = [1 if x == 0 else x for x in DEPTHS]
    lo, hi = 0.6, 1.4
    for ax, nl in zip(axes[0], sizes):
        rows = d[f"wheel_{nl}"]["rows"]
        get = lambda shape, depth: next(r for r in rows if r["shape"] == shape and r["depth"] == depth)
        ax.axhspan(0.95, 1.05, color="#eef1f4", zorder=0)
        ax.axhline(1.0, color=INK2, linewidth=1.4, zorder=2, label="A: k = 3(2n + 1)")
        note = []
        for name, colour, marker, label in (("W", AQUA, "^", "Wheel: k = 3(Wn + r), W = 5 × 7 × … × 31"), ("C", BLUE, "s", "C: k = 3(n² + n + A_CRT)")):
            ys = [get(name, dep)["primes_per_second"] / get("A", dep)["primes_per_second"] for dep in DEPTHS]
            ax.plot(xs, [min(max(y, lo), hi) for y in ys], color=colour, marker=marker, linewidth=1.8, markersize=5, label=label, zorder=3)
            if ys[0] > hi:
                note.append(f"{ys[0]:.1f}")
        if note:
            ax.text(2.2, hi - 0.02, "With no sieve: " + " and ".join(note) + " times (off the chart)", fontsize=8, color=INK2, va="top")
        ax.set_xscale("log")
        ax.set_xticks([1, 100, 10 ** 3, 10 ** 6, 10 ** 9])
        ax.set_xticklabels(["none", "100", "1,000", "a million", "a billion"], fontsize=8.5)
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlim(0.7, 4e9)
        ax.set_ylim(lo, hi)
        ax.set_xlabel("How deep the sieve goes")
        ax.set_ylabel("Primes per GPU-hour ÷ method A's")
        ax.set_title(f"{d[f'wheel_{nl}']['digits']:,} digits", fontsize=10)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=8.2, bbox_to_anchor=(0.5, -0.06))
    fig.suptitle("The linear CRT wheel against the plain counter and the CRT quadratic", fontsize=10.5, y=1.0)
    fig.tight_layout()
    out_path = os.path.join(_paths.ROOT, "report", "figures", "fig_duel_wheel.png")
    fig.savefig(out_path)
    plt.close(fig)
    print("wrote", out_path)


# ---------- 59E: what the multiplications by 3 cost ----------
def times3(nl=1040, count=2048, seconds=30.0):
    import gpu_proven_big as gpb
    t = gpb.ProvenBig(nl, depth=10 ** 4)
    f = Duel(nl)
    ms = cp.asarray(np.arange(count, dtype=np.uint64) + np.uint64(f.B))

    def second_half():
        state = cp.zeros((nl, count), cp.uint32)
        state[0, :] = 3
        return t.test(ms, state=state, hi=t.a - 1, stop_after=seconds)      # bits a-2 .. 0 of the exponent are all zero: squarings only

    t.test(ms, stop_after=15.0)                                             # warm up
    rows = []
    for rep in range(2):
        d1, s1 = t.test(ms, stop_after=seconds)                             # from the top: every step is a squaring and a multiplication by 3
        d2, s2 = second_half()
        rows.append({"first_half_ms_a_step": 1e3 * s1 / d1, "second_half_ms_a_step": 1e3 * s2 / d2, "steps": [int(d1), int(d2)]})
        print(f"59E  run {rep + 1}: with the multiplication by 3, {1e3 * s1 / d1:.3f} ms a step ({d1:,} steps); without, {1e3 * s2 / d2:.3f} ms a step ({d2:,} steps)", flush=True)
    a = sum(r["first_half_ms_a_step"] for r in rows) / len(rows)
    b = sum(r["second_half_ms_a_step"] for r in rows) / len(rows)
    extra = a / b - 1
    whole = extra / 2                                                       # only the first half of a test has them
    ok = extra > 0.05
    record("times3", {"nl": nl, "digits": f.digits, "candidates": count, "rows": rows, "extra_for_a_step_with_the_multiplication": extra,
                      "share_of_a_whole_test": whole, "59E": bool(ok)})
    print(f"59E  a step with the multiplication by 3 costs {100 * extra:.1f}% more than one without; over a whole test that is {100 * whole:.1f}% "
          f"-> {'PASS (worth pursuing)' if ok else 'FAIL (not worth pursuing)'}", flush=True)


def verdict():
    d = json.load(open(PATH))
    out = {}
    for nl in (32, 104):
        if f"run_{nl}" not in d:
            continue
        j = judge(d[f"run_{nl}"]["rows"])
        out[str(nl)] = dict(j, digits=d[f"run_{nl}"]["digits"])
        print(f"{d[f'run_{nl}']['digits']:,} digits:", flush=True)
        print(f"  58B  primes per test, quadratic over counter: {j['no_sieve_per_test_ratio']:.2f} with no sieve; {j['pooled_per_test_ratio_from_1000']:.3f} pooled over depths "
              f"from 1,000 up; all within 3 standard errors there: {j['all_within_3_standard_errors_from_1000']} -> {'PASS' if j['58B'] else 'FAIL'}", flush=True)
        print(f"  58C  best rate, everything counted: counter {j['best_counter']['primes_per_second']:.1f} primes/s at depth {j['best_counter']['depth']:,}; "
              f"quadratic {j['best_quadratic']['primes_per_second']:.1f} at depth {j['best_quadratic']['depth']:,}; ratio {j['best_rate_ratio']:.3f}; "
              f"wins at some depth from 1,000: {j['wins_at_some_depth_from_1000']} -> {'SUPPORTED' if j['58C_supported'] else 'NOT SUPPORTED'}", flush=True)
        for row in j["by_depth"]:
            cost = "   -  " if row["strike_cost_ratio"] is None else f"{row['strike_cost_ratio']:6.2f}"
            print(f"       depth {row['depth']:>13,}: primes per test x{row['per_test_ratio']:.3f} ({row['per_test_z']:+.1f} s.e.); primes per second x{row['rate_ratio']:.3f} "
                  f"(+-{row['rate_ratio_standard_error']:.3f}); long run x{row['long_run_rate_ratio']:.3f}; cost of working out the strikes x{cost}", flush=True)
    if "big" in d and "run_104" in d:
        j = judge_big(d["big"], d["run_104"])
        out["big"] = j
        print(f"{d['big']['digits']:,} digits (worked out from measured parts, a job of {d['big']['job']:,} tests at {d['big']['tests_per_second']:.1f} tests a second):", flush=True)
        for row in j["by_depth"]:
            c = next(r for r in j["rows"] if r["shape"] == "counter" and r["depth"] == row["depth"])
            q = next(r for r in j["rows"] if r["shape"] == "quadratic" and r["depth"] == row["depth"])
            print(f"       depth {row['depth']:>13,}: counter {c['primes_per_hour']:6.1f} primes an hour, quadratic {q['primes_per_hour']:6.1f}; ratio {row['rate_ratio']:.3f}", flush=True)
        print(f"  58D  best: counter {j['best_counter']['primes_per_hour']:.1f} an hour, quadratic {j['best_quadratic']['primes_per_hour']:.1f}; ratio {j['best_rate_ratio']:.3f} "
              f"-> {'SUPPORTED' if j['58D_supported'] else 'NOT SUPPORTED'}", flush=True)
    if "rerun_104" in d:
        rr = d["rerun_104"]
        j = judge(rr["rows"])
        out["rerun_104"] = dict(j, digits=rr["digits"], big_sample_ratio=rr["big_sample_ratio"], big_sample_z=rr["big_sample_z"], **{"58B_prime": rr["58B_prime"]})
        print(f"{rr['digits']:,} digits, the re-run (fresh candidates, both shapes tested in one batch):", flush=True)
        print(f"  58B'  primes per test at depth a million, 1.5 million tests each: quadratic over counter {rr['big_sample_ratio']:.4f} ({rr['big_sample_z']:+.1f} s.e.) "
              f"-> {'PASS' if rr['58B_prime'] else 'FAIL'}", flush=True)
        print(f"  58C'  best rate, everything counted: counter {j['best_counter']['primes_per_second']:.1f} primes/s at depth {j['best_counter']['depth']:,}; "
              f"quadratic {j['best_quadratic']['primes_per_second']:.1f} at depth {j['best_quadratic']['depth']:,}; ratio {j['best_rate_ratio']:.3f}; "
              f"wins at some depth from 1,000: {j['wins_at_some_depth_from_1000']} -> {'SUPPORTED' if j['58C_supported'] else 'NOT SUPPORTED'}", flush=True)
        for row in j["by_depth"]:
            cost = "   -  " if row["strike_cost_ratio"] is None else f"{row['strike_cost_ratio']:6.2f}"
            print(f"       depth {row['depth']:>13,}: primes per test x{row['per_test_ratio']:.3f} ({row['per_test_z']:+.1f} s.e.); primes per second x{row['rate_ratio']:.3f} "
                  f"(+-{row['rate_ratio_standard_error']:.3f}); long run x{row['long_run_rate_ratio']:.3f}; cost of working out the strikes x{cost}", flush=True)
    if "big" in d and "shares_big" in d:
        j = judge_big2(d["big"], d["shares_big"])
        out["big2"] = j
        print(f"{d['big']['digits']:,} digits, worked out again (58D'): a job of {d['big']['job']:,} tests at {d['big']['tests_per_second']:.1f} tests a second", flush=True)
        for row in j["by_depth"]:
            c = next(r for r in j["rows"] if r["shape"] == "counter" and r["depth"] == row["depth"])
            q = next(r for r in j["rows"] if r["shape"] == "quadratic" and r["depth"] == row["depth"])
            print(f"       depth {row['depth']:>13,}: counter {c['primes_per_hour']:6.1f} primes an hour, quadratic {q['primes_per_hour']:6.1f}; ratio {row['rate_ratio']:.4f}", flush=True)
        print(f"  58D'  best: counter {j['best_counter']['primes_per_hour']:.1f} an hour, quadratic {j['best_quadratic']['primes_per_hour']:.1f}; ratio {j['best_rate_ratio']:.4f} "
              f"-> {'SUPPORTED' if j['58D_prime_supported'] else 'NOT SUPPORTED'}", flush=True)
    record("verdict", out)
    return out


# ---------- the picture ----------
def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    d = json.load(open(PATH))
    v = d["verdict"]
    INK, INK2, MUTED, GRID, AXIS, BLUE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": "white",
                         "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
    xs = [1 if x == 0 else x for x in DEPTHS]
    ticks = [1, 10 ** 3, 10 ** 6, 10 ** 9]
    labels = ["none", "1,000", "a million", "a billion"]
    style = {"counter": dict(color=INK2, marker="o", label="Counter (what we have)"), "quadratic": dict(color=BLUE, marker="s", label="Quadratic (the suggestion)")}

    def lines(ax, rows, key, scale=1.0):
        for s in SHAPES:
            ys = [next(r for r in rows if r["shape"] == s and r["depth"] == dep)[key] * scale for dep in DEPTHS]
            ax.plot(xs, ys, linewidth=1.6, markersize=5, **style[s])
        ax.set_xscale("log")
        ax.set_xticks(ticks)
        ax.set_xticklabels(labels, fontsize=8.5)
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlabel("How deep the sieve goes")

    fig, axes = plt.subplots(2, 2, figsize=(9.2, 6.6))
    r104, r32 = (d["rerun_104"] if "rerun_104" in d else d["run_104"])["rows"], d["run_32"]["rows"]
    if "rerun_104" in d:                                        # one test costs the same at every depth: use the average time, so the curve is not bent by the
        each = sum(r["seconds_for_one_test"] for r in r104) / len(r104)        # card's swings from one batch to the next (they hit both shapes alike)
        r104 = [dict(r, primes_per_second=r["primes"] / (r["seconds_strikes_worked_out"] + r["seconds_striking"] + r["survivors"] * each)) for r in r104]
    thousands = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")
    ax = axes[0][0]
    lines(ax, r104, "primes_per_1000_tests")
    ax.set_ylabel("Proven primes per 1,000 tests")
    ax.set_title(f"Quality of the candidates ({d['run_104']['digits']:,} digits)", fontsize=10)
    ax.set_ylim(0, None)
    ax.legend(loc="upper left", fontsize=8.5)
    for ax, rows, run in ((axes[0][1], r32, d["run_32"]), (axes[1][0], r104, d["rerun_104"] if "rerun_104" in d else d["run_104"])):
        lines(ax, rows, "primes_per_second")
        ax.set_ylabel("Proven primes a second, all time counted")
        ax.set_title(f"Speed at {run['digits']:,} digits", fontsize=10)
        ax.set_ylim(0, None)
        ax.yaxis.set_major_formatter(thousands)
    ax = axes[1][1]
    if "big2" in v or "big" in v:
        lines(ax, v["big2" if "big2" in v else "big"]["rows"], "primes_per_hour")
        ax.set_ylabel("Proven primes an hour (worked out)")
        ax.set_title(f"Speed at {d['big']['digits']:,} digits", fontsize=10)
        ax.set_ylim(0, None)
    else:
        ax.axis("off")
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_duel.png")
    fig.savefig(out)
    plt.close(fig)
    print("wrote", out)

    # the second picture: quadratic over counter, speed with all time counted, against depth, for the three sizes
    AQUA, ORANGE = "#1baf7a", "#eb6834"
    series = [(f"{d['run_32']['digits']:,} digits", [x["rate_ratio"] for x in v["32"]["by_depth"]], ORANGE, "o")]
    if "rerun_104" in v:
        rr = {(r["shape"], r["depth"]): r for r in r104}
        series.append((f"{d['rerun_104']['digits']:,} digits", [rr[("quadratic", dep)]["primes_per_second"] / rr[("counter", dep)]["primes_per_second"] for dep in DEPTHS], BLUE, "s"))
    if "big2" in v:
        series.append((f"{d['big']['digits']:,} digits (worked out)", [x["rate_ratio"] for x in v["big2"]["by_depth"]], AQUA, "^"))
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.axhspan(0.95, 1.05, color="#eef1f4", zorder=0)
    ax.axhline(1.0, color=AXIS, linewidth=1.0, zorder=1)
    lo, hi = 0.78, 1.22
    for k, (name, ys, colour, marker) in enumerate(series):
        shown = [min(max(y, lo), hi) for y in ys]
        ax.plot(xs, shown, color=colour, marker=marker, linewidth=1.6, markersize=5.5, label=name, zorder=3)
    off = [f"{ys[0]:.1f}" for _, ys, _, _ in series if ys[0] > hi]
    if off:                                                     # with no sieve the quadratic is far ahead: off the scale, so write the numbers
        ax.text(250, 1.185, "With no sieve at all the quadratic is " + ", ".join(off[:-1]) + (" and " if len(off) > 1 else "") + off[-1]
                + " times as fast" + chr(10) + "(off the top of this chart, in the order of the key)", fontsize=8, color=INK2, va="center")
    ax.text(3e9, 1.052, "within 5%: a tie", ha="right", va="bottom", fontsize=8, color=MUTED)
    ax.text(3e9, 1.12, "quadratic ahead", ha="right", fontsize=8.5, color=INK2)
    ax.text(1.4, 0.80, "counter ahead", fontsize=8.5, color=INK2)
    ax.set_xscale("log")
    ax.set_xticks([1, 100, 10 ** 3, 10 ** 6, 10 ** 9])
    ax.set_xticklabels(["none", "100", "1,000", "a million", "a billion"], fontsize=8.5)
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(0.7, 4e9)
    ax.set_ylim(lo, hi)
    ax.set_xlabel("How deep the sieve goes")
    ax.set_ylabel("Quadratic's speed ÷ counter's speed")
    ax.set_title("Proven primes per second with all time counted: the suggestion against what we have", fontsize=10)
    ax.legend(loc="lower left", fontsize=8.5, bbox_to_anchor=(0.16, 0.02))
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_duel_ratio.png")
    fig.savefig(out)
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        check()
    elif cmd == "run":
        run(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else None)
    elif cmd == "big":
        big()
    elif cmd == "three":
        three(int(sys.argv[2]))
    elif cmd == "exactcheck":
        exactcheck()
    elif cmd == "exact":
        exact(int(sys.argv[2]))
    elif cmd == "verdict4":
        verdict4()
    elif cmd == "wheel":
        wheel(int(sys.argv[2]))
    elif cmd == "verdict5":
        verdict5()
    elif cmd == "times3":
        times3()
    elif cmd == "verdict3":
        verdict3()
    elif cmd == "rerun":
        rerun()
    elif cmd == "shares":
        shares()
    elif cmd == "verdict":
        verdict()
    elif cmd == "picture":
        picture()
