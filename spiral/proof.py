"""The proof that N = |z^L - i|^2 is prime, its certificate, and the separate checker.

The proof (formulas/spiral_cert.py prove_gauss, test 63B, unchanged). The curve is Y^2 = X^3 - w^2 X modulo N with
w = x^3 - x and the point P = (w x, w^2), x a small whole number (the "witness"). Modulo N the number j = u / (v - 1)
(z^L = u + v i) is a square root of -1, so phi(X, Y) = (-X, j Y) maps the curve to itself and acts like multiplication
by i. "Multiply P by the Gaussian integer s + t i" means [s]P + [t]phi(P).

The criterion stands for ANY N, whatever suggested the curve. Let Lambda = (a - b i)^L. If for Gaussian primes pw of
a - b i whose full powers in Lambda have norms multiplying to more than (N^(1/4) + 1)^2
    [Lambda / pw] P is a true point modulo every prime factor of N,   and   [Lambda] P is the zero point,
then N is prime. Modulo a prime factor p of N the multipliers that kill P form an ideal (gamma) of Z[i]; the multiples of
P are Norm(gamma) different points, so Norm(gamma) <= (sqrt(p) + 1)^2; the two checks force the full power of each such
pw into gamma; so p > sqrt(N) for every prime factor p.

This is the method of Abatzoglou, Silverberg, Sutherland and Wong (2016), with the curve's own multiplication by i used
as in Gallant, Lambert and Vanstone (2001). Nothing here is new mathematics.

A certificate is the four small numbers a, b, L, x (and the digit count). The separate checker, verify_spiral.gp (a copy
of checks/verify_spiral.gp, written separately from the statement of the criterion and sharing no code with this file),
checks one with PARI by the older whole-number criterion.
"""
import json
import os
import time

import gmpy2
from gmpy2 import mpz

from .numbers import digits, g_div, g_mul, gauss_primes, spiral, zpow

MIRROR = True                                                  # Lambda = (a - b i)^L (fixed by test 63B on small cases)
CHECKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_spiral.gp")


class Composite(Exception):
    pass


# ---------- curve arithmetic on y^2 = x^3 - k x modulo N ----------
def ec_add(P, Q, k, N):
    """Affine addition. None is the zero point. A denominator that shares a proper factor with N raises Composite."""
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2:
        if (y1 + y2) % N == 0:
            return None
        if y1 != y2:
            raise Composite
        num, den = (3 * x1 * x1 - k) % N, (2 * y1) % N
    else:
        num, den = (y2 - y1) % N, (x2 - x1) % N
    g = gmpy2.gcd(den, N)
    if g != 1:
        if g == N:
            return None
        raise Composite
    lam = num * gmpy2.invert(den, N) % N
    x3 = (lam * lam - x1 - x2) % N
    return x3, (lam * (x1 - x3) - y1) % N


def ec_mul(m, P, k, N):
    R = None
    for bit in bin(m)[2:]:
        R = ec_add(R, R, k, N)
        if bit == "1":
            R = ec_add(R, P, k, N)
    return R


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
    result has Z = 0 modulo that factor from then on, which the caller's tests reject."""
    ZZ = Z * Z % N
    H = (x2 * ZZ - X) % N
    R = (y2 * ZZ % N * Z - Y) % N
    HH = H * H % N
    HHH = HH * H % N
    V = X * HH % N
    X3 = (R * R - HHH - 2 * V) % N
    return X3, (R * (V - X3) - Y * HHH) % N, Z * H % N


def naf(k):
    """Signed digits of k >= 0, most significant first, no two neighbours both non-zero."""
    if k == 0:
        return []
    hb = bin(3 * k)[2:]
    kb = bin(k)[2:].zfill(len(hb))
    return [int(h) - int(c) for h, c in zip(hb[:-1], kb[:-1])]


def g_point(s, t, x, y, j, A, N):
    """[s + t i](x, y) on Y^2 = X^3 + A X, without divisions: (X, Y, Z), or None if a table point degenerates or
    s = t = 0. Raises Composite if a table denominator shares a proper factor with N."""
    k = (-A) % N
    p1 = (x, y if s >= 0 else (N - y) % N)
    jy = j * y % N
    q1 = ((N - x) % N, jy if t >= 0 else (N - jy) % N)
    s, t = abs(int(s)), abs(int(t))
    both = ec_add(p1, q1, k, N)
    diff = ec_add(p1, (q1[0], (N - q1[1]) % N), k, N)
    if both is None or diff is None:
        return None
    neg = lambda pt: (pt[0], (N - pt[1]) % N)
    table = {(1, 0): p1, (0, 1): q1, (1, 1): both, (1, -1): diff,
             (-1, 0): neg(p1), (0, -1): neg(q1), (-1, -1): neg(both), (-1, 1): neg(diff)}
    ds, dt = naf(s), naf(t)
    n = max(len(ds), len(dt))
    ds, dt = [0] * (n - len(ds)) + ds, [0] * (n - len(dt)) + dt
    R = None
    for d1, d2 in zip(ds, dt):
        if R is not None:
            R = jac_double(R[0], R[1], R[2], A, N)
        if d1 or d2:
            px, py = table[(d1, d2)]
            R = (px, py, mpz(1)) if R is None else jac_add(R[0], R[1], R[2], px, py, A, N)
    return R


def g_affine(s, t, pt, j, k, N):
    """[s + t i] of an affine point by affine steps, every exceptional case detected: a point, None (the zero point
    modulo N, hence modulo every prime factor) or Composite raised."""
    x, y = pt
    jy = j * y % N
    first = ec_mul(abs(int(s)), (x, y if s >= 0 else (N - y) % N), k, N)
    second = ec_mul(abs(int(t)), ((N - x) % N, jy if t >= 0 else (N - jy) % N), k, N)
    return ec_add(first, second, k, N)


def prove_gauss(a, b, L, x=None, N=None, xmax=400, mirror=None):
    """Returns (verdict, witness x or None, seconds). Verdicts: PROVEN, COMPOSITE, not proven.
    With x given only that witness is tried (this is how a certificate is checked by our own routine)."""
    t0 = time.perf_counter()
    done = lambda verdict, wit=None: (verdict, wit, time.perf_counter() - t0)
    mirror = MIRROR if mirror is None else mirror
    N = mpz(spiral(a, b, L) if N is None else N)
    u, v = zpow(a, b, L)
    den = (v - 1) % N
    if gmpy2.gcd(den, N) != 1:
        return done("COMPOSITE")
    j = u * gmpy2.invert(den, N) % N                           # a square root of -1 modulo N
    assert (j * j + 1) % N == 0
    zz = (int(a), -int(b)) if mirror else (int(a), int(b))
    primes = gauss_primes(*zz)
    lam = zpow(zz[0], zz[1], L)
    rad = (1, 0)
    for pw, _ in primes:
        rad = g_mul(rad, pw)
    bulk = g_div(lam, rad)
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
            continue                                           # the other twist
        A, k = (-w * w) % N, w * w % N
        try:
            R = g_point(bulk[0], bulk[1], w * x1 % N, w * w % N, j, A, N)
            if R is None:
                continue
            g = gmpy2.gcd(R[2], N)
            if g == N:
                continue                                       # this point's order is too small; another one
            if g != 1:
                return done("COMPOSITE")
            zi = gmpy2.invert(R[2], N)
            r0 = (R[0] * zi * zi % N, R[1] * zi * zi % N * zi % N)
            shown, wrong = mpz(1), False
            for pw, m in primes:
                cof = g_div(rad, pw)
                T = g_affine(cof[0], cof[1], r0, j, k, N)
                if T is None:
                    continue                                   # [Lambda / pw]P is the zero point: not shown by this point
                if g_affine(pw[0], pw[1], T, j, k, N) is not None:
                    wrong = True                               # [Lambda]P is not the zero point: cannot happen for a prime N
                    break
                shown *= mpz(pw[0] * pw[0] + pw[1] * pw[1]) ** (m * L)
        except Composite:
            return done("COMPOSITE")
        if not wrong and shown > bound:
            return done("PROVEN", int(x1))
    return done("not proven")


# ---------- certificates and the separate checker ----------
def certificate(a, b, L, x, N=None):
    """The certificate: only small numbers and a digit count, never N itself."""
    N = spiral(a, b, L) if N is None else N
    return {"a": int(a), "b": int(b), "L": int(L), "x": int(x), "digits": int(digits(N))}


def write_certificate(cert, out_dir):
    path = os.path.join(out_dir, f"certificate_{cert['a']}_{cert['b']}_{cert['L']}.json")
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(cert, fh, indent=2)
    os.replace(tmp, path)
    return path


_pari = None


def checker_available():
    try:
        import cypari  # noqa: F401
        return True
    except ImportError:
        return False


def run_checker(a, b, L, x, quiet=True):
    """The separate checker (verify_spiral.gp through cypari). True = accepted, False = rejected, None = cypari is not
    installed, so the check was not run."""
    global _pari
    try:
        from cypari import pari
    except ImportError:
        return None
    if _pari is None:
        pari.allocatemem(2 * 10 ** 9, silent=True)
        pari('read("%s")' % CHECKER.replace("\\", "/"))
        _pari = pari
    _pari("vs_quiet = %d" % (1 if quiet else 0))
    return int(_pari("verify_spiral(%d, %d, %d, %d)" % (int(a), int(b), int(L), int(x)))) == 1


def full_job(args):
    """Everything the processor does for one number the card passed: GMP's Fermat test to base 3, the proof, and the
    separate checker on the certificate. For a pool of processes."""
    a, b, L = args
    t0 = time.perf_counter()
    N = spiral(a, b, L)
    fermat = bool(gmpy2.powmod(3, N - 1, N) == 1)
    t_fermat = time.perf_counter() - t0
    verdict, x, t_proof = prove_gauss(a, b, L, N=N) if fermat else ("not tried", None, 0.0)
    cert = certificate(a, b, L, x, N) if verdict == "PROVEN" else {"a": int(a), "b": int(b), "L": int(L), "x": None, "digits": int(digits(N))}
    t1 = time.perf_counter()
    if verdict != "PROVEN":
        said = "not run (no proof)"
    else:
        said = {True: "ACCEPTED", False: "REJECTED", None: "not run (cypari is not installed)"}[run_checker(a, b, L, x)]
    return {"certificate": cert, "gmp_fermat_base_3": fermat, "fermat_seconds": round(t_fermat, 2), "proof": verdict, "proof_seconds": round(t_proof, 2),
            "checker": said, "checker_seconds": round(time.perf_counter() - t1, 2)}
