"""A multiplier: N = |c * z^L - i|^2 with c = c1 + c2*i a second Gaussian integer (TESTS.md, round 56).

c = 1 is the standard formula and never comes through this file. For another c:

  proof      kept. c*z^L is fully factored, the same curve has that many points, and the proof multiplies its point by c
             first. A certificate is (a, b, L, c1, c2, x).
  factor law lost. A prime p = 1 (mod 4) divides N(a + bi) exactly when c(J)*(a + bJ)^L = J or c(-J)*(a - bJ)^L = -J
             (mod p), J a square root of -1; so every prime has to be tried by the sieve.
  arithmetic a residue is still a string of L digits in base z, but the rule is c*z^L = i. The transform works with a
             twist psi_c, psi_c^L = I / c(I) modulo P, and multiplies its result by c(I): that gives c*lo + i*hi, which
             is c times the square. So the test holds its numbers divided by c: it starts from 1/c (the digit -i*z in
             the top place), and a prime ends at 1/c again. A carry out of the top place is taken modulo c*z.
             The twist exists only when c(I) is an L-th power modulo P (for two words, c(-I) as well): about one c in L.

The CUDA code here is built from the package's kernels: the transform passes are used as they are, and the carry and
the test loop are written out again with the top place's own divisor.
"""
import math
import time

import gmpy2
import numpy as np
from gmpy2 import mpz

from . import kernels
from .numbers import digits, g_div, g_mul, gauss_eval, gauss_primes, round_div, zpow

P = (1 << 64) - (1 << 32) + 1
ODD = (P - 1) >> 32                                            # P - 1 = 2^32 * ODD, ODD = 3 * 5 * 17 * 257 * 65537
GEN = 7                                                        # generates the multiplicative group modulo P
I_P = pow(GEN, (P - 1) // 4, P)                                # the square root of -1 the arithmetic uses (psi^L for every L)


# ---------- the numbers ----------
def parse(text):
    """'1,1' -> (1, 1); also '1+i', '2-3i', '5', 'i'. None or '1' or '1,0' -> (1, 0)."""
    if text is None:
        return (1, 0)
    if isinstance(text, (tuple, list)):
        return int(text[0]), int(text[1])
    s = str(text).replace(" ", "").lower()
    if "," in s:
        c1, c2 = s.split(",")
        return int(c1), int(c2)
    if "i" not in s:
        return int(s), 0
    s = s.replace("*", "")
    body = s[:-1] if s.endswith("i") else None
    if body is None:
        raise ValueError(f"cannot read the multiplier {text!r}; write it as c1,c2 (for example 1,1 for 1 + i)")
    cut = max(body.rfind("+"), body.rfind("-"))
    re, im = (body[:cut], body[cut:]) if cut > 0 else ("0", body)
    im = {"": "1", "+": "1", "-": "-1"}.get(im, im)
    return int(re), int(im)


def show(c):
    c1, c2 = c
    if c2 == 0:
        return str(c1)
    im = ("" if abs(c2) == 1 else str(abs(c2))) + "i"
    return (("-" if c2 < 0 else "") + im) if c1 == 0 else f"{c1} {'-' if c2 < 0 else '+'} {im}"


def splits(c):
    """True when c = i * e^2 for a Gaussian integer e: then c*z^L - i = -i (1 - e z^(L/2)) (1 + e z^(L/2)), never prime."""
    s, t = c[1], -c[0]                                         # c / i
    m = s * s + t * t
    r = math.isqrt(m)
    if r * r != m:
        return False
    for p2, q2 in (((r + s), (r - s)),):
        if p2 % 2 or q2 % 2 or p2 < 0 or q2 < 0:
            return False
        p, q = math.isqrt(p2 // 2), math.isqrt(q2 // 2)
        if p * p != p2 // 2 or q * q != q2 // 2:
            return False
        return 2 * p * q == abs(t)
    return False


def check_usable(c):
    if tuple(c) == (0, 0):
        raise ValueError("the multiplier cannot be 0")
    if splits(c):
        raise ValueError(f"with c = {show(c)} the number always splits into two factors (c is i times a square), so it is never prime")


def wval(a, b, L, c):
    """c * (a + bi)^L as exact integers (U, V)."""
    u, v = zpow(a, b, L)
    return c[0] * u - c[1] * v, c[0] * v + c[1] * u


def number(a, b, L, c):
    """N = |c * (a + bi)^L - i|^2."""
    U, V = wval(a, b, L, c)
    return U * U + (V - 1) * (V - 1)


def digits_estimate(L, n, c):
    return int(math.floor(L * math.log10(n) + math.log10(c[0] * c[0] + c[1] * c[1]))) + 1


def gmp_fermat3(args):
    a, b, L, c = args
    N = number(a, b, L, c)
    return bool(gmpy2.powmod(3, N - 1, N) == 1)


# ---------- the proof ----------
def prove(a, b, L, c, x=None, N=None, xmax=400):
    """As proof.prove_gauss, for N = |c z^L - i|^2: (verdict, witness x or None, seconds)."""
    from .proof import Composite, g_affine, g_point
    t0 = time.perf_counter()
    done = lambda verdict, wit=None: (verdict, wit, time.perf_counter() - t0)
    U, V = wval(a, b, L, c)
    N = mpz(U * U + (V - 1) * (V - 1) if N is None else N)
    den = (V - 1) % N
    if N < 2 or gmpy2.gcd(den, N) != 1:
        return done("COMPOSITE")
    j = U * gmpy2.invert(den, N) % N                           # a square root of -1 modulo N
    assert (j * j + 1) % N == 0
    zz, cc = (int(a), -int(b)), (int(c[0]), -int(c[1]))        # the conjugates, as in prove_gauss
    primes = gauss_primes(*zz)
    lam = zpow(zz[0], zz[1], L)
    rad = (1, 0)
    for pw, _ in primes:
        rad = g_mul(rad, pw)
    bulk = g_mul(g_div(lam, rad), cc)                          # the point is multiplied by c as well
    bound = (gmpy2.iroot(N, 4)[0] + 2) ** 2
    for x1 in ([x] if x is not None else range(2, xmax)):
        x1 = mpz(x1)
        w = (x1 * x1 * x1 - x1) % N
        g = gmpy2.gcd(w, N)
        if g != 1:
            if g != N:
                return done("COMPOSITE")
            continue
        if gmpy2.jacobi(w, N) != 1:
            continue
        A, k = (-w * w) % N, w * w % N
        try:
            R = g_point(bulk[0], bulk[1], w * x1 % N, w * w % N, j, A, N)
            if R is None:
                continue
            g = gmpy2.gcd(R[2], N)
            if g == N:
                continue
            if g != 1:
                return done("COMPOSITE")
            zi = gmpy2.invert(R[2], N)
            r0 = (R[0] * zi * zi % N, R[1] * zi * zi % N * zi % N)
            shown, wrong = mpz(1), False
            for pw, m in primes:
                cof = g_div(rad, pw)
                T = g_affine(cof[0], cof[1], r0, j, k, N)
                if T is None:
                    continue
                if g_affine(pw[0], pw[1], T, j, k, N) is not None:
                    wrong = True
                    break
                shown *= mpz(pw[0] * pw[0] + pw[1] * pw[1]) ** (m * L)
        except Composite:
            return done("COMPOSITE")
        if not wrong and shown > bound:
            return done("PROVEN", int(x1))
    return done("not proven")


def certificate(a, b, L, c, x, N=None):
    N = number(a, b, L, c) if N is None else N
    return {"a": int(a), "b": int(b), "L": int(L), "c": [int(c[0]), int(c[1])], "x": int(x), "digits": int(digits(N)),
            "formula": "N = |c * (a + b i)^L - i|^2 with c = c[0] + c[1] i"}


_pari = None


def run_checker(a, b, L, c, x, quiet=True):
    """The separate checker for certificates with a multiplier (verify_spiral_c.gp through cypari): True, False, or
    None if cypari or the checker file is missing."""
    import os
    global _pari
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_spiral_c.gp")
    try:
        from cypari import pari
    except ImportError:
        return None
    if not os.path.exists(path):
        return None
    if _pari is None:
        pari.allocatemem(2 * 10 ** 9, silent=True)
        pari('read("%s")' % path.replace("\\", "/"))
        _pari = pari
    _pari("vc_quiet = %d" % (1 if quiet else 0))
    return int(_pari("verify_spiral_c(%d, %d, %d, %d, %d, %d)" % (int(a), int(b), int(L), int(c[0]), int(c[1]), int(x)))) == 1


def full_job(args):
    """As proof.full_job, with a multiplier."""
    a, b, L, c = args
    t0 = time.perf_counter()
    N = number(a, b, L, c)
    fermat = bool(gmpy2.powmod(3, N - 1, N) == 1)
    t_fermat = time.perf_counter() - t0
    verdict, x, t_proof, t_check, tried = "not tried", None, 0.0, 0.0, 0
    if fermat:
        verdict, x, t_proof, said, t_check, tried = prove_and_check(a, b, L, c, N)
    cert = certificate(a, b, L, c, x, N) if verdict == "PROVEN" else {"a": int(a), "b": int(b), "L": int(L), "c": [int(c[0]), int(c[1])], "x": None,
                                                                    "digits": int(digits(N))}
    if verdict != "PROVEN":
        said = "not run (no proof)"
    return {"certificate": cert, "gmp_fermat_base_3": fermat, "fermat_seconds": round(t_fermat, 2), "proof": verdict, "proof_seconds": round(t_proof, 2),
            "checker": said, "checker_seconds": round(t_check, 2), "witnesses_tried": tried}


def prove_and_check(a, b, L, c, N=None, xmax=400):
    """The proof, then the separate checker on its certificate; if the checker refuses the witness (its whole-number
    form of the criterion is the stricter, test 66A), the next witnesses are tried until both accept.
    Returns (verdict, x, proof seconds, checker's word, checker seconds, witnesses tried)."""
    words = {True: "ACCEPTED", False: "REJECTED", None: "not run (cypari or the checker file is missing)"}
    verdict, x, t_proof = prove(a, b, L, c, N=N, xmax=xmax)
    if verdict != "PROVEN":
        return verdict, x, t_proof, "not run (no proof)", 0.0, 0
    t1 = time.perf_counter()
    first, tried = x, 1
    ok = run_checker(a, b, L, c, x)
    t_check = time.perf_counter() - t1
    while ok is False and x + 1 < xmax:
        x += 1
        v2, _, s2 = prove(a, b, L, c, x=x, N=N)
        t_proof += s2
        if v2 == "COMPOSITE":
            return "COMPOSITE", None, t_proof, "not run (no proof)", t_check, tried
        if v2 != "PROVEN":
            continue
        tried += 1
        t1 = time.perf_counter()
        ok = run_checker(a, b, L, c, x)
        t_check += time.perf_counter() - t1
    if ok is False:
        x = first                                              # no witness found that both accept: the proof stands, the check does not
    return "PROVEN", x, t_proof, words[ok], t_check, tried


# ---------- which c keep the speed ----------
def image_of(c, sign=1):
    """c(I) = c1 + c2*I modulo P (sign = -1: c(-I))."""
    return (c[0] + sign * c[1] * I_P) % P


def is_power(t, L):
    return pow(t, (P - 1) // L, P) == 1


def qualifies(c, L, kind):
    """Can the transform of this arithmetic carry the multiplier c at length L? one: c(I) an L-th power modulo P;
    two: c(-I) as well."""
    if not is_power(image_of(c), L):
        return False
    return kind == "one" or is_power(image_of(c, -1), L)


def root(t, L):
    """An L-th root of t modulo P (t an L-th power, L a power of two up to 2^32)."""
    assert is_power(t, L)
    alpha, beta = pow(ODD, -1, 1 << 32), pow(1 << 32, -1, ODD)
    t2, todd = pow(t, ODD * alpha, P), pow(t, (1 << 32) * beta, P)
    h = pow(GEN, ODD, P)                                       # order 2^32
    hinv, k = pow(h, P - 2, P), 0
    for bit in range(32):                                      # t2 = h^k, one bit at a time
        if pow(t2 * pow(hinv, k, P) % P, 1 << (31 - bit), P) != 1:
            k |= 1 << bit
    assert k % L == 0 and pow(h, k, P) == t2
    r = pow(h, k // L, P) * pow(todd, pow(L, -1, ODD), P) % P
    assert pow(r, L, P) == t
    return r


def qualifying(L, kind, box=60, limit=None):
    """The usable c with |c1|, |c2| <= box that qualify, by increasing norm (c1 > 0 or c1 = 0 < c2: one of each +-pair is
    not dropped, since c and -c are different multipliers; all four quadrants are listed)."""
    out = []
    for c1 in range(-box, box + 1):
        for c2 in range(-box, box + 1):
            c = (c1, c2)
            if c == (0, 0) or c1 * c1 + c2 * c2 == 1 or splits(c):
                continue
            if qualifies(c, L, kind):
                out.append(c)
    out.sort(key=lambda c: (c[0] * c[0] + c[1] * c[1], c))
    return out[:limit] if limit else out


def nmax_of(kind, L, c):
    """The largest a^2 + b^2 the arithmetic allows with this c: every coefficient is |c| times larger, and the top
    digit is |c| times larger."""
    from .arith import nmax_of as std
    k = math.isqrt(c[0] * c[0] + c[1] * c[1] - 1) + 1          # the whole number at or above |c|
    return std(kind, L) * L // (k * (L + 2 * k + k * k))


# ---------- the reference arithmetic ----------
class RingC:
    """Z[i]/(c z^L - i) = Z/N: a digit string in base z is mapped to a whole number modulo N."""

    def __init__(self, a, b, L, c):
        self.a, self.b, self.L, self.c = a, b, L, c
        U, V = wval(a, b, L, c)
        self.N = U * U + (V - 1) * (V - 1)
        assert gmpy2.gcd(V - 1, self.N) == 1
        self.I = (-U * gmpy2.invert(V - 1, self.N)) % self.N
        assert (self.I * self.I + 1) % self.N == 0
        self.z = (a + b * self.I) % self.N
        self.cN = (c[0] + c[1] * self.I) % self.N
        assert (self.cN * gmpy2.powmod(self.z, L, self.N) - self.I) % self.N == 0

    def image(self, dr, di):
        re, im = gauss_eval(dr, di, self.a, self.b)
        return (re + im * self.I) % self.N

    def random_element(self, rng):
        n = self.a * self.a + self.b * self.b
        dr, di = [], []
        for _ in range(self.L):
            cr, ci = rng.randrange(-4 * n, 4 * n), rng.randrange(-4 * n, 4 * n)
            qr, qi = round_div(cr, ci, self.a, self.b, n)
            dr.append(cr - (qr * self.a - qi * self.b))
            di.append(ci - (qr * self.b + qi * self.a))
        return dr, di


# =====================================================================================================================
# The card: the two arithmetics with a multiplier, and the sieve that tries every prime.
# cupy is imported only from here on, through .arith.
# =====================================================================================================================
ONE_C = r'''
// carry3() of the standard kernel with the top place's own divisor: every place is reduced modulo z, the top place
// modulo c*z = ta + tb*i, so that a carry out of the top is a whole multiple of c*z^L = i and comes back in at the
// bottom multiplied by i. mult multiplies every coefficient on the way in (first pass only).
__device__ int carry_c(D dr, D di, long long a, long long b, double invn, long long ta, long long tb, double invt, long long mult) {
    long long qr = 0, qi = 0;
    for (int pass = 0; pass < 6; pass++) {
        for (int k = 0; k < NN; k++) {
            if (pass > 0 && qr == 0 && qi == 0) return 1;
            long long cr = (long long)dr[k] * mult + qr, ci = (long long)di[k] * mult + qi;
            long long A = a, B = b; double IN = invn;
            if (k == NN - 1) { A = ta; B = tb; IN = invt; }
            qr = llrint((double)(cr * A + ci * B) * IN);
            qi = llrint((double)(ci * A - cr * B) * IN);
            dr[k] = (int)(cr - (qr * A - qi * B));
            di[k] = (int)(ci - (qr * B + qi * A));
        }
        mult = 1;
        long long t = qr; qr = -qi; qi = t;
    }
    return (qr == 0 && qi == 0);
}

// A slice of the Fermat test to base 3 of N = |c z^L - i|^2. The digit string holds (the running power of 3) / c:
// the transform (tables psi, psii built for this c) returns c * x^2, so x/c squared comes out as x^2/c.
// With finish = 1 and lo = 0: the number must be 1/c, the digit -i*z = b - a*i in the top place.
extern "C" __global__ void spart2c(const int* za, const int* zb, int count, int* dr, int* di, u64* work, const u32* ebits,
        int hi, int lo, int finish, unsigned char* pass, const u64* psi, const u64* psii, const u64* tw, const u64* twi,
        u64 ninv, u64 I, long long x1, long long y1, long long x2, long long y2, double S1, double S2, long long c1, long long c2) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long a = za[s], b = zb[s];
    double invn = 1.0 / (double)(a * a + b * b);
    long long ta = c1 * a - c2 * b, tb = c1 * b + c2 * a;
    double invt = 1.0 / (double)(ta * ta + tb * tb);
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = work + s; x.st = (size_t)count;
    K c; c.psi = psi; c.psii = psii; c.I = I; c.x1 = x1; c.y1 = y1; c.x2 = x2; c.y2 = y2; c.S1 = S1; c.S2 = S2;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        FORWARD
        INVERSE
        long long mult = ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) ? 3 : 1;
        ok &= carry_c(r, m, a, b, invn, ta, tb, invt, mult);
    }
    if (!ok) pass[s] = 2;
    if (finish && lo == 0 && pass[s] != 2) {
        r[NN - 1] -= (int)b; m[NN - 1] += (int)a;
        ok = carry_c(r, m, a, b, invn, ta, tb, invt, 1);
        int zero = 1;
        for (int k = 0; k < NN; k++) if (r[k] | m[k]) zero = 0;
        pass[s] = (unsigned char)(ok ? zero : 2);
    }
}
'''

TWO_C = r'''
// settle() of the standard kernel with the top place's own divisor c*z = ta + tb*i.
__device__ int settle_c(D dr, D di, long long a, long long b, double ia, double ib, long long ta, long long tb, double tia, double tib,
                        long long qr, long long qi) {
    for (int pass = 0; pass < 6; pass++) {
        long long t = qr; qr = -qi; qi = t;
        for (int k = 0; k < NN; k++) {
            if (qr == 0 && qi == 0) return 1;
            int rr, ri;
            if (k == NN - 1) reduce((long long)dr[k] + qr, (long long)di[k] + qi, ta, tb, tia, tib, qr, qi, rr, ri);
            else reduce((long long)dr[k] + qr, (long long)di[k] + qi, a, b, ia, ib, qr, qi, rr, ri);
            dr[k] = rr; di[k] = ri;
        }
    }
    return (qr == 0 && qi == 0);
}

// x = mult * c * x * x in Z[i]/(c z^L - i), mult = 1 or 3. pxi, pxo: the twist with psi^L = I / c(I), in and out
// (out already multiplied by c(I)); pyi, pyo: the same for the other embedding, psi^L = -I / c(-I), times c(-I).
__device__ int wsqr_c(D dr, D di, W64 x, W64 y, long long a, long long b, double ia, double ib, long long ta, long long tb,
                      double tia, double tib, long long mult, const u64* pxi, const u64* pyi, const u64* pxo, const u64* pyo,
                      const u64* tw, const u64* twi, u64 ninv, u64 I, u64 inv2, u64 inv2I) {
    for (int k = 0; k < NN; k++) {
        long long re = dr[k], im = di[k];
        u64 r = re < 0 ? P + (u64)re : (u64)re;
        u64 m = gmul(im < 0 ? P + (u64)im : (u64)im, I);
        x[k] = gmul(gadd(r, m), pxi[k]);
        y[k] = gmul(gsub(r, m), pyi[k]);
    }
    FWD_X
    INV_X
    FWD_Y
    INV_Y
    long long qr = 0, qi = 0;
    for (int k = 0; k < NN; k++) {
        u64 U = gmul(x[k], pxo[k]), V = gmul(y[k], pyo[k]);
        long long cr = centred(gmul(gadd(U, V), inv2)) * mult + qr;
        long long ci = centred(gmul(gsub(U, V), inv2I)) * mult + qi;
        int rr, ri;
        if (k == NN - 1) reduce(cr, ci, ta, tb, tia, tib, qr, qi, rr, ri);
        else reduce(cr, ci, a, b, ia, ib, qr, qi, rr, ri);
        dr[k] = rr; di[k] = ri;
    }
    return settle_c(dr, di, a, b, ia, ib, ta, tb, tia, tib, qr, qi);
}

// A slice of the Fermat test to base 3 of N = |c z^L - i|^2 (see spart2c): the string holds (power of 3) / c.
extern "C" __global__ void wpartc(const long long* za, const long long* zb, int count, int* dr, int* di, u64* wx, u64* wy,
        const u32* ebits, int hi, int lo, int finish, unsigned char* pass, const u64* pxi, const u64* pyi,
        const u64* tw, const u64* twi, u64 ninv, u64 I, u64 inv2, u64 inv2I, const u64* pxo, const u64* pyo, long long c1, long long c2) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long a = za[s], b = zb[s];
    double n = (double)a * (double)a + (double)b * (double)b;
    double ia = (double)a / n, ib = (double)b / n;
    long long ta = c1 * a - c2 * b, tb = c1 * b + c2 * a;
    double tn = (double)ta * (double)ta + (double)tb * (double)tb;
    double tia = (double)ta / tn, tib = (double)tb / tn;
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = wx + s; x.st = (size_t)count;
    W64 y; y.p = wy + s; y.st = (size_t)count;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        long long mult = ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) ? 3 : 1;
        ok &= wsqr_c(r, m, x, y, a, b, ia, ib, ta, tb, tia, tib, mult, pxi, pyi, pxo, pyo, tw, twi, ninv, I, inv2, inv2I);
    }
    if (!ok) pass[s] = 2;
    if (finish && lo == 0 && pass[s] != 2) {
        long long qr, qi; int rr, ri;
        reduce((long long)r[NN - 1] - b, (long long)m[NN - 1] + a, ta, tb, tia, tib, qr, qi, rr, ri);
        r[NN - 1] = rr; m[NN - 1] = ri;
        ok = (qr == 0 && qi == 0) ? 1 : settle_c(r, m, a, b, ia, ib, ta, tb, tia, tib, qr, qi);
        int zero = 1;
        for (int k = 0; k < NN; k++) if (r[k] | m[k]) zero = 0;
        pass[s] = (unsigned char)(ok ? zero : 2);
    }
}
'''

SIEVE_C = r'''
typedef unsigned long long u64;

__device__ __forceinline__ u64 mmul(u64 a, u64 b, u64 p, u64 ninv) {      // a*b/2^64 mod p, for odd p < 2^63
    u64 lo = a * b, hi = __umul64hi(a, b);
    u64 t = hi + __umul64hi(lo * ninv, p) + (lo != 0ULL);
    return t >= p ? t - p : t;
}

// One thread for each prime p = 1 (mod 4); it goes through the candidates still standing. p divides
// N = |c z^L - i|^2 exactly when c(J) (a + bJ)^L = J or c(-J) (a - bJ)^L = -J modulo p, J a square root of -1.
// (sdeep of the standard sieve with the multiplier added; a, b, c1, c2 are reduced modulo p first, so p may be small.)
extern "C" __global__ void sdeepc(const u64* ps, int nprimes, const long long* za, const long long* zb, int ncand, int lgL,
        long long c1, long long c2, unsigned char* alive, u64* factor) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= nprimes) return;
    u64 p = ps[i];
    u64 inv = p;
    for (int k = 0; k < 5; k++) inv *= 2ULL - p * inv;
    u64 ninv = 0ULL - inv;
    u64 one = (0ULL - p) % p;
    u64 r2 = one;
    for (int k = 0; k < 64; k++) { r2 += r2; if (r2 >= p) r2 -= p; }
    u64 mone = p - one, J = 0ULL, ex = (p - 1ULL) >> 2;
    for (u64 x = 2ULL; x < 400ULL && !J; x++) {
        u64 xm = mmul(x % p, r2, p, ninv), t = one;
        for (int k = 63; k >= 0; k--) {
            t = mmul(t, t, p, ninv);
            if ((ex >> k) & 1ULL) t = mmul(t, xm, p, ninv);
        }
        if (mmul(t, t, p, ninv) == mone) J = t;
    }
    if (!J) return;
    u64 nJ = p - J;
    long long sp = (long long)p;
    u64 k1 = mmul((u64)(((c1 % sp) + sp) % sp), r2, p, ninv), k2 = mmul((u64)(((c2 % sp) + sp) % sp), r2, p, ninv);
    u64 k2J = mmul(k2, J, p, ninv);
    u64 cp = k1 + k2J; if (cp >= p) cp -= p;                   // c(J)
    u64 cm = k1 >= k2J ? k1 - k2J : k1 + p - k2J;              // c(-J)
    for (int c = 0; c < ncand; c++) {
        if (!alive[c]) continue;
        u64 am = mmul((u64)(za[c] % sp), r2, p, ninv), bm = mmul((u64)(zb[c] % sp), r2, p, ninv);
        u64 bj = mmul(bm, J, p, ninv);
        u64 s = am + bj; if (s >= p) s -= p;
        u64 d = am >= bj ? am - bj : am + p - bj;
        for (int k = 0; k < lgL; k++) { s = mmul(s, s, p, ninv); d = mmul(d, d, p, ninv); }
        if (mmul(s, cp, p, ninv) == J || mmul(d, cm, p, ninv) == nJ) { alive[c] = 0; factor[c] = p; }
    }
}
'''


def _tables_for(c, L, sign):
    """In and out tables of the twist for one embedding (sign = 1: i -> I, sign = -1: i -> -I): psi_c^k and
    psi_c^-k * c(+-I), with psi_c^L = (+-I) / c(+-I)."""
    from .arith import mulmod, powers
    psi = pow(GEN, (P - 1) // (4 * L), P)                      # psi^L = I
    base = psi if sign == 1 else pow(psi, P - 2, P)            # (1/psi)^L = -I
    ci = image_of(c, sign)
    rho = root(pow(ci, P - 2, P), L)                           # rho^L = 1 / c(+-I)
    t = base * rho % P
    assert pow(t, L, P) * ci % P == (I_P if sign == 1 else P - I_P)
    return powers(t, L), mulmod(powers(pow(t, P - 2, P), L), np.uint64(ci))


def arithmetic(kind, L, c):
    """The arithmetic of this kind with the multiplier c (a subclass of the standard one, with its own kernel)."""
    from . import arith
    from .arith import DEVICE, SHARED, cp, lattice, schedule

    c = (int(c[0]), int(c[1]))
    if not qualifies(c, L, kind):
        raise ValueError(f"the multiplier {show(c)} cannot be carried by the {kind}-word transform at L = {L:,} "
                         f"(its image modulo the transform prime is not an L-th power); see `python -m spiral multipliers --length {L}`")

    class OneC(arith.Arithmetic):
        kind, words = "one", 1

        def __init__(self):
            arith.Arithmetic.__init__(self, L)
            fwd, h = [], L >> 1
            for i, r in enumerate(self.sched):
                last = "true" if i == len(self.sched) - 1 else "false"
                fwd.append(f"dif_in<{r}>(r, m, x, {h}, tw, {last}, ninv, c);" if i == 0 else f"dif<{r}>(x, {h}, tw, {last}, ninv);")
                h >>= r
            inv, q, back = [], 1, list(reversed(self.sched))
            for i, r in enumerate(back):
                inv.append(f"dit_out<{r}>(x, r, m, {q}, twi, c);" if i == len(back) - 1 else f"dit<{r}>(x, {q}, twi);")
                q <<= r
            head = kernels.FAST.split("// carry() of gpu_spiral.py with every coefficient multiplied")[0]      # struct K, dif_in, dit_out
            assert "dif_in" in head and "dit_out" in head and "carry3" not in head
            code = DEVICE + SHARED + head + ONE_C.replace("FORWARD", " ".join(fwd)).replace("INVERSE", " ".join(inv))
            self.k_part = cp.RawModule(code=code, options=(f"-DLG={self.lg}",)).get_function("spart2c")
            self.b1, self.b2, self.S1, self.S2 = lattice(self.I)
            pin, pout = _tables_for(c, L, 1)
            self.psi, self.psii = cp.asarray(pin), cp.asarray(pout)
            self.nmax = nmax_of("one", L, c)
            self.c = c

        def number(self, a, b):
            return number(a, b, self.L, self.c)

        def consts(self):
            return (self.psi, self.psii, self.tw, self.twi, np.uint64(self.ninv), np.uint64(self.I), np.int64(self.b1[0]), np.int64(self.b1[1]),
                    np.int64(self.b2[0]), np.int64(self.b2[1]), np.float64(self.S1), np.float64(self.S2), np.int64(self.c[0]), np.int64(self.c[1]))

        def _start(self, dr, di, za, zb):
            dr[self.L - 1, :] = cp.asarray(np.asarray(zb, np.int32))            # 1/c = -i z^L: the digit -i z = b - a i in the top place
            di[self.L - 1, :] = cp.asarray(-np.asarray(za, np.int32))

        def _coords(self, za, zb):
            return cp.asarray(np.asarray(za), dtype=cp.int32), cp.asarray(np.asarray(zb), dtype=cp.int32)

        def _work(self, n):
            return (cp.empty((self.L, n), cp.uint64),)

        def _launch(self, n, d_a, d_b, dr, di, work, ebits, hi, lo, finish, out):
            self.k_part(*arith.grid(n, self.tpb), (d_a, d_b, np.int32(n), dr, di, work[0], ebits, np.int32(hi), np.int32(lo), np.int32(finish), out)
                        + self.consts())

    class TwoC(arith.Arithmetic):
        kind, words = "two", 2

        def __init__(self):
            arith.Arithmetic.__init__(self, L)

            def passes(name):
                fwd, h = [], L >> 1
                for i, r in enumerate(self.sched):
                    fwd.append(f"dif<{r}>({name}, {h}, tw, {'true' if i == len(self.sched) - 1 else 'false'}, ninv);")
                    h >>= r
                inv, q = [], 1
                for r in reversed(self.sched):
                    inv.append(f"dit<{r}>({name}, {q}, twi);")
                    q <<= r
                return " ".join(fwd), " ".join(inv)
            fx, ix = passes("x")
            fy, iy = passes("y")
            head = kernels.WIDE.split("// A carry that is still travelling")[0]                                  # struct D, centred, reduce
            assert "reduce(" in head and "settle" not in head
            code = DEVICE + head + TWO_C.replace("FWD_X", fx).replace("INV_X", ix).replace("FWD_Y", fy).replace("INV_Y", iy)
            self.k_part = cp.RawModule(code=code, options=(f"-DLG={self.lg}",)).get_function("wpartc")
            self.inv2, self.inv2I = (P + 1) // 2, pow(2 * self.I, P - 2, P)
            xin, xout = _tables_for(c, L, 1)
            yin, yout = _tables_for(c, L, -1)
            self.pxi, self.pxo, self.pyi, self.pyo = cp.asarray(xin), cp.asarray(xout), cp.asarray(yin), cp.asarray(yout)
            self.nmax = nmax_of("two", L, c)
            self.c = c

        def number(self, a, b):
            return number(a, b, self.L, self.c)

        def consts(self):
            return (self.pxi, self.pyi, self.tw, self.twi, np.uint64(self.ninv), np.uint64(self.I), np.uint64(self.inv2), np.uint64(self.inv2I),
                    self.pxo, self.pyo, np.int64(self.c[0]), np.int64(self.c[1]))

        def _start(self, dr, di, za, zb):
            dr[self.L - 1, :] = cp.asarray(np.asarray(zb, np.int64).astype(np.int32))
            di[self.L - 1, :] = cp.asarray((-np.asarray(za, np.int64)).astype(np.int32))

        def _coords(self, za, zb):
            return cp.asarray(np.asarray(za), dtype=cp.int64), cp.asarray(np.asarray(zb), dtype=cp.int64)

        def _work(self, n):
            return cp.empty((self.L, n), cp.uint64), cp.empty((self.L, n), cp.uint64)

        def _launch(self, n, d_a, d_b, dr, di, work, ebits, hi, lo, finish, out):
            self.k_part(*arith.grid(n, self.tpb), (d_a, d_b, np.int32(n), dr, di, work[0], work[1], ebits, np.int32(hi), np.int32(lo), np.int32(finish), out)
                        + self.consts())

    return OneC() if kind == "one" else TwoC()


# ---------- the sieve ----------
INERT_TO = 1000                                                # primes q = 3 (mod 4) below this are tried on the processor


def inert_alive(za, zb, L, c, limit=INERT_TO):
    """False for the candidates with a prime factor q = 3 (mod 4) below the limit: q divides N exactly when it divides
    c z^L - i (and then q^2 divides N). Whole-number arithmetic modulo q on arrays."""
    from .numbers import small_primes
    za, zb = np.asarray(za, np.int64), np.asarray(zb, np.int64)
    alive = np.ones(len(za), bool)
    for q in small_primes(limit):
        q = int(q)
        if q % 4 != 3:
            continue
        x, y = za % q, zb % q
        k = L
        while k > 1:
            x, y = (x * x - y * y) % q, (2 * x * y) % q
            k //= 2
        u, v = (c[0] * x - c[1] * y) % q, (c[0] * y + c[1] * x) % q
        alive &= ~((u == 0) & (v == 1 % q))
    return alive


class SieveC:
    """Every prime p = 1 (mod 4) up to a limit, on the card, against a list of candidates."""

    def __init__(self, L, c):
        from .arith import cp
        self.cp = cp
        self.L, self.lg, self.c = L, L.bit_length() - 1, (int(c[0]), int(c[1]))
        self.k = cp.RawModule(code=SIEVE_C).get_function("sdeepc")
        self.launch, self.take = 0.4, 256

    def run(self, za, zb, lo, hi, progress=60.0, log=print):
        """Strike the candidates with a prime factor p = 1 (mod 4), lo < p <= hi. Returns (alive, factor, primes, seconds)."""
        from .arith import grid
        from .numbers import ap_primes
        cp = self.cp
        za, zb = np.asarray(za, np.int64), np.asarray(zb, np.int64)
        n = len(za)
        if n == 0 or hi <= lo:
            return np.ones(n, np.uint8), np.zeros(n, np.uint64), 0, 0.0
        d_a, d_b = cp.asarray(za), cp.asarray(zb)
        alive, factor = cp.ones(n, cp.uint8), cp.zeros(n, cp.uint64)
        used, t0, t_say = 0, time.perf_counter(), time.perf_counter()
        for ps in ap_primes(4, lo, hi):
            at = 0
            while at < len(ps):
                part = cp.asarray(ps[at:at + self.take])
                t1 = time.perf_counter()
                self.k(*grid(len(part), 128), (part, np.int32(len(part)), d_a, d_b, np.int32(n), np.int32(self.lg),
                                              np.int64(self.c[0]), np.int64(self.c[1]), alive, factor))
                cp.cuda.Device(0).synchronize()
                dt = time.perf_counter() - t1
                at += len(part)
                used += len(part)
                self.take = int(min(1 << 18, max(128, self.take * min(2.0, self.launch / max(dt, 1e-4)))))
                if progress and log and time.perf_counter() - t_say > progress:
                    t_say = time.perf_counter()
                    log(f"       sieve at {float(ps[min(at, len(ps) - 1)]):.2e}; {int(alive.sum()):,} of {n:,} left")
        return cp.asnumpy(alive), cp.asnumpy(factor), used, time.perf_counter() - t0

    def staged(self, za, zb, hi, log=print, stages=(10 ** 4, 10 ** 6, 10 ** 8)):
        """The small primes q = 3 (mod 4) on the processor, then the primes p = 1 (mod 4) in stages, dropping the
        struck candidates between stages. Returns (a, b, counts)."""
        za, zb = np.asarray(za, np.int64), np.asarray(zb, np.int64)
        counts = {"points": int(len(za))}
        keep = inert_alive(za, zb, self.L, self.c)
        za, zb = za[keep], zb[keep]
        counts["after_small_q"] = int(len(za))
        lo, secs, used = 0, 0.0, 0
        for top in [s for s in stages if s < hi] + [hi]:
            self.take = 256 if top <= 10 ** 6 else self.take   # small primes strike a great deal: short launches first
            alive, _, u, s = self.run(za, zb, lo, top, log=log)
            za, zb = za[alive == 1], zb[alive == 1]
            counts[f"after_{top:.0e}"] = int(len(za))
            lo, secs, used = top, secs + s, used + u
        counts.update(seconds=round(secs, 1), primes=int(used), sieve_to=int(hi))
        return za, zb, counts


def rows(nlo, nhi, start=1, width=1 << 16):
    """Admissible points row by row (b = start upwards), each row's a from the inner edge of the ring: yields (a, b) arrays."""
    b = int(start)
    while b * b <= nhi:
        amax = math.isqrt(nhi - b * b)
        rest = nlo - b * b
        amin = 1 if rest <= 1 else math.isqrt(rest - 1) + 1
        if amax >= amin:
            a = np.arange(amin, min(amax, amin + width - 1) + 1, dtype=np.int64)
            a = a[((a - b) % 2 == 0) & (a != b)]
            if len(a):
                yield a, np.full(len(a), b, np.int64)
        b += 1


def gather(L, c, nlo, nhi, want, sieve_to, start=1, log=print, chunk=None):
    """Candidates with nlo <= a^2 + b^2 <= nhi left by the sieve, rows b = start upwards, until there are `want`."""
    sv = SieveC(L, c)
    chunk = chunk or max(1 << 16, 40 * want)
    got_a, got_b, total, have = [], [], {}, 0
    buf_a, buf_b, size = [], [], 0

    def flush():
        nonlocal buf_a, buf_b, size, have
        if not size:
            return
        a, b, counts = sv.staged(np.concatenate(buf_a), np.concatenate(buf_b), sieve_to, log=log)
        for k, v in counts.items():
            total[k] = v if k == "sieve_to" else total.get(k, 0) + v
        got_a.append(a)
        got_b.append(b)
        have += len(a)
        buf_a, buf_b, size = [], [], 0

    for a, b in rows(nlo, nhi, start):
        buf_a.append(a)
        buf_b.append(b)
        size += len(a)
        if size >= chunk:
            flush()
            if have >= want:
                break
    if have < want:
        flush()
    a = np.concatenate(got_a) if got_a else np.zeros(0, np.int64)
    b = np.concatenate(got_b) if got_b else np.zeros(0, np.int64)
    return a[:want], b[:want], total


# ---------- the planner and the hunt ----------
def plan(D, c, length=None):
    """Arithmetic, length and size of z for D digits with the multiplier c (as plan.plan, with this c's limits and
    only the arithmetics whose transform can carry c)."""
    from . import plan as planner
    rows_ = []
    for kind in ("one", "two"):
        for L in planner.LENGTHS:
            if length is not None and L != length:
                continue
            if not qualifies(c, L, kind):
                continue
            top = nmax_of(kind, L, c)
            lo_exp, hi_exp = (D - 1) / L, 1.01 * D / L
            if lo_exp > 19:
                continue
            nlo = math.ceil(10 ** lo_exp)
            while L * math.log10(nlo) < D - 1:
                nlo += 1
            nhi = min(top, int(10 ** min(hi_exp, 19)))
            while nhi > nlo and L * math.log10(nhi) >= 1.01 * D:
                nhi -= 1
            if nhi <= nlo:
                continue
            pts = planner.count_points(nlo, nhi)
            rows_.append({"kind": kind, "L": L, "nlo": nlo, "nhi": nhi, "points": pts, "feasible": pts >= planner.NEED,
                          "cost": planner.COST[kind] * L, "nmax": top})
    good = [r for r in rows_ if (r["points"] > 0 if length is not None else r["feasible"])]
    if not good:
        raise ValueError(f"no arithmetic and length found for {D:,} digits with the multiplier {show(c)}"
                         + (f" at L = {length:,}" if length else ""))
    best = min(good, key=lambda r: (r["cost"], r["L"]))
    return dict(best, digits=D, z_size=math.sqrt(best["nlo"]), c=[int(c[0]), int(c[1])])


def hunt(D, c, batch=None, sieve_to=10 ** 9, out=None, every_minutes=10.0, workers=4, length=None, start=1, log=print):
    """A hunt with a multiplier from one command: plan, sieve (every prime, to sieve_to), the test on the card with
    checkpoints, then GMP's Fermat test, the proof, the certificate and the separate checker."""
    import os
    c = (int(c[0]), int(c[1]))
    check_usable(c)
    out = os.path.abspath(out or "spiral_out")
    os.makedirs(out, exist_ok=True)
    t0 = time.perf_counter()
    p = plan(D, c, length)
    L = p["L"]
    log(f"settings: changed: multiplier c = {show(c)}: N = |c z^L - i|^2" + (f"; lines from {start:,}" if start != 1 else "")
        + (f"; length L = {length:,} by choice" if length else "") + ". Leave --multiplier out, or add --default, for the standard hunt")
    log(f"plan: {D:,} digits -> {p['kind']} word{'s' if p['kind'] == 'two' else ''} a digit, L = {L:,}, a^2 + b^2 from {p['nlo']:,} to {p['nhi']:,} "
        f"(limit with this c {p['nmax']:,})")
    f = arithmetic(p["kind"], L, c)
    size = f.batch_size(int(L * np.log2(p["nhi"])) + 8, batch)
    za, zb, info = gather(L, c, p["nlo"], p["nhi"], size, sieve_to, start=start, log=log)
    log("sieve (every prime, since the multiplier removes the factor law): "
        + ", ".join(f"{k.replace('after_', 'after ').replace('_', ' ')} {v:,}" for k, v in info.items() if k not in ("seconds", "sieve_to"))
        + f"; {info.get('seconds', 0):.0f}s; testing {len(za):,}")
    if len(za) == 0:
        log("no candidates left: nothing to test")
        return None
    name = f"hunt_{D}digits_L{L}_{p['kind']}_c{c[0]}_{c[1]}" + (f"_from{start}" if start != 1 else "")
    meta = {"command": "hunt", "multiplier": [c[0], c[1]], "digits": D, "out": out, "name": name, "sieve_to": sieve_to,
            "plan": {k: p[k] for k in ("kind", "L", "nlo", "nhi")}, "choices": {"length": length, "target": "i", "start": start, "multiplier": [c[0], c[1]]},
            "candidates_a": [int(x) for x in za], "candidates_b": [int(x) for x in zb], "sieves": info, "every_minutes": every_minutes,
            "workers": workers, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    return run_test(f, za, zb, meta, None, t0, log)


def run_test(f, za, zb, meta, state, t_begin, log=print):
    import json
    import os
    from multiprocessing import Pool
    from .arith import cp
    out, name, c = meta["out"], meta["name"], tuple(meta["multiplier"])
    ckpt = os.path.join(out, name + ".checkpoint.npz")
    n = np.asarray(za, np.int64) ** 2 + np.asarray(zb, np.int64) ** 2
    log(f"test: {len(za):,} candidates of about {digits_estimate(f.L, int(n.min()), c):,} to {digits_estimate(f.L, int(n.max()), c):,} digits, "
        f"{f.kind} word arithmetic at L = {f.L:,}; checkpoint every {meta['every_minutes']:g} minutes to {ckpt}")
    t0 = time.perf_counter()
    flags = f.test(za, zb, checkpoint=ckpt, every=60.0 * meta["every_minutes"], meta=meta, state=state, progress=300.0, log=log)
    secs = time.perf_counter() - t0
    found = [(int(a), int(b)) for a, b, fl in zip(za, zb, flags) if fl == 1]
    unsettled = int((flags == 2).sum())
    log(f"card: {len(za):,} tested in {secs / 60:.1f} minutes; {len(found)} passed; {unsettled} with a carry that did not settle")
    for a, b in found:
        log(f"  passed: z = {a} + {b}i, L = {f.L}, c = {show(c)}")
    L = f.L
    del f
    cp.get_default_memory_pool().free_all_blocks()
    res = dict(meta, tested=int(len(za)), test_seconds=secs, found_by_card=len(found), unsettled_carries=unsettled, found=found, primes=[])
    path = os.path.join(out, name + ".json")

    def write():
        with open(path + ".tmp", "w") as fh:
            json.dump(res, fh, indent=2)
        os.replace(path + ".tmp", path)
    write()
    if found:
        with Pool(min(meta.get("workers", 4), len(found))) as pool:
            for r in pool.imap(full_job, [(a, b, L, c) for a, b in found]):
                cert = r["certificate"]
                if r["proof"] == "PROVEN":
                    cpath = os.path.join(out, f"certificate_{cert['a']}_{cert['b']}_{cert['L']}_c{c[0]}_{c[1]}.json")
                    with open(cpath, "w") as fh:
                        json.dump(cert, fh, indent=2)
                    r["certificate_file"] = cpath
                res["primes"].append(r)
                log(f"  z = {cert['a']} + {cert['b']}i, c = {show(c)} ({cert['digits']:,} digits): GMP Fermat base 3 {r['gmp_fermat_base_3']}; proof {r['proof']} "
                    f"(witness x = {cert['x']}, {r['proof_seconds']:.0f}s); separate checker {r['checker']} ({r['checker_seconds']:.0f}s)")
                write()
    res["proven_and_checked"] = sum(1 for r in res["primes"] if r["proof"] == "PROVEN" and r["checker"] == "ACCEPTED")
    res["proven"] = sum(1 for r in res["primes"] if r["proof"] == "PROVEN")
    res["total_seconds"] = time.perf_counter() - t_begin
    res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write()
    log(f"done in {res['total_seconds'] / 60:.1f} minutes: {len(found)} passed on the card, {res['proven']} PROVEN, "
        f"{res['proven_and_checked']} accepted by the separate checker; results in {path}")
    return res


def resume(st, every_minutes=None, log=print):
    """Continue a hunt with a multiplier from its checkpoint (called by hunt.resume)."""
    meta = st["meta"]
    if every_minutes is not None:
        meta["every_minutes"] = every_minutes
    f = arithmetic(st["kind"], st["L"], tuple(meta["multiplier"]))
    return run_test(f, st["za"], st["zb"], meta, st, time.perf_counter(), log)
