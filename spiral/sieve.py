"""The two sieves, both on a window of the grid: columns A0 .. A0+W-1, rows B0 .. B0+H-1.

Only primes p = 1 (mod 4L) can divide N(z) to the first power (primes p = -1 (mod 2L) divide it only as p^2 and are left
alone). Both sieves look for those.

  first  For each prime p = 1 (mod 4L) below a limit (at most 4 x 10^9, so a prime fits in 32 bits) and each root r of
         r^(2L) = -1 modulo p, walk the window: p divides N(a + bi) exactly when a = r - b*J (mod p), J = r^L.
         Kernel wstrike of gpu/gpu_spiral_wide.py.
  deep   For each candidate still standing and each prime p = 1 (mod 4L) in a range above that: p divides N exactly when
         (a + bJ)^L = J or (a - bJ)^L = -J (mod p), J a square root of -1. Kernel sdeep of gpu/gpu_spiral_deep.py.
"""
import math
import time

import numpy as np

from . import kernels
from .arith import DEVICE, cp, grid
from .numbers import ap_primes

FIRST_TO = 4 * 10 ** 9                                         # below 2^32: the first sieve's primes are stored in 32 bits
WIDE_SIEVE = "// The sieve for a window" + kernels.WIDE.split("// The sieve for a window", 1)[1]


def sieve_primes(L, limit):
    """The primes p = 1 (mod 4L) below the limit, each with an element h of order 4L (as gpu_spiral.sieve_primes)."""
    assert limit <= FIRST_TO
    m = 4 * L
    ps, hs = [], []
    for arr in ap_primes(m, 0, limit - 1):
        for p in arr.tolist():
            x = 2
            while True:
                h = pow(x, (p - 1) // m, p)
                if pow(h, m // 2, p) == p - 1:
                    break
                x += 1
            ps.append(p)
            hs.append(h)
    return np.array(ps, np.uint32), np.array(hs, np.uint32)


class Sieves:
    def __init__(self, L):
        self.L, self.lg = L, L.bit_length() - 1
        self.k_strike = cp.RawModule(code=DEVICE + WIDE_SIEVE, options=(f"-DLG={self.lg}",)).get_function("wstrike")
        self.k_deep = cp.RawModule(code=kernels.DEEP).get_function("sdeep")
        self.launch, self.take = 0.4, 256
        self._primes = {}

    def primes(self, limit):
        if limit not in self._primes:
            self._primes[limit] = sieve_primes(self.L, limit)
        return self._primes[limit]

    def first(self, A0, W, B0, H, nlo=0, nhi=None, limit=FIRST_TO, skip_axes=True):
        """Admissible z = a + bi in the window with nlo <= a^2 + b^2 <= nhi (and, with skip_axes, b > 0 and a != b,
        where z^L is a whole number), and for each the prime that struck it or 0. Returns (a, b, factor, primes, seconds)."""
        aa, bb = np.meshgrid(np.arange(A0, A0 + W, dtype=np.int64), np.arange(B0, B0 + H, dtype=np.int64))    # rows are b
        nn = aa * aa + bb * bb
        keep = (aa >= 1) & (bb >= 0) & ((aa - bb) % 2 == 0) & (nn >= nlo)
        if nhi is not None:
            keep &= nn <= nhi
        if skip_axes:
            keep &= (bb > 0) & (aa != bb)
        alive0 = keep.astype(np.uint8)
        alive, factor = cp.asarray(alive0), cp.zeros(alive0.shape, cp.uint32)
        ps, hs = self.primes(limit)
        t0 = time.perf_counter()
        step = 128
        for i in range(0, len(ps), step):
            p_part, h_part = cp.asarray(ps[i:i + step]), cp.asarray(hs[i:i + step])
            self.k_strike(*grid(len(p_part) * 2 * self.L, 256), (p_part, h_part, np.int32(len(p_part)), np.int32(2 * self.L), np.int32(self.L),
                                                               np.int64(A0), np.int32(W), np.int32(B0), np.int32(H), alive, factor))
        cp.cuda.Device(0).synchronize()
        secs = time.perf_counter() - t0
        idx = np.nonzero(alive0)
        return aa[idx], bb[idx], cp.asnumpy(factor)[idx], ps, secs

    def deep(self, za, zb, lo, hi, progress=60.0, log=print):
        """Strike every candidate with a prime factor p = 1 (mod 4L), lo < p <= hi (gpu_spiral_deep.Deep.run).
        Returns (alive, factor, primes used, seconds on the card, seconds making primes)."""
        za, zb = np.asarray(za, np.int64), np.asarray(zb, np.int64)
        n = len(za)
        if n == 0 or hi <= lo:
            return np.ones(n, np.uint8), np.zeros(n, np.uint64), 0, 0.0, 0.0
        assert za.min() >= 0 and zb.min() >= 0 and hi < 1 << 62
        assert lo >= max(int(za.max()), int(zb.max())), "the deeper sieve needs every prime above the largest a and b"
        d_a, d_b = cp.asarray(za), cp.asarray(zb)
        alive, factor = cp.ones(n, cp.uint8), cp.zeros(n, cp.uint64)
        used, t_card, t_make, t_say = 0, 0.0, 0.0, time.perf_counter()
        t0 = time.perf_counter()
        for ps in ap_primes(4 * self.L, lo, hi):
            t_make += time.perf_counter() - t0
            at = 0
            while at < len(ps):
                part = cp.asarray(ps[at:at + self.take])
                t1 = time.perf_counter()
                self.k_deep(*grid(len(part), 128), (part, np.int32(len(part)), d_a, d_b, np.int32(0), np.int32(n), np.int32(self.lg), alive, factor))
                cp.cuda.Device(0).synchronize()
                dt = time.perf_counter() - t1
                t_card += dt
                at += len(part)
                used += len(part)
                self.take = int(min(1 << 18, max(128, self.take * min(2.0, self.launch / max(dt, 1e-4)))))
                if progress and log and time.perf_counter() - t_say > progress:
                    t_say = time.perf_counter()
                    log(f"       deeper sieve at {float(ps[min(at, len(ps) - 1)]):.2e}; {int(alive.sum()):,} of {n:,} left")
            t0 = time.perf_counter()
        return cp.asnumpy(alive), cp.asnumpy(factor), used, t_card, t_make


def gather(sv, nlo, nhi, want, sieve_to, log=print, max_cells=1 << 24, max_width=1 << 16, start=1, mirror=False):
    """Candidates with nlo <= a^2 + b^2 <= nhi left by both sieves, row band by row band (b = start upwards, start = 1
    unless chosen), until there are `want` of them or the quarter ring is used up. Returns (a, b, counts).

    With mirror=True the bands are of columns instead (a = start upwards, b large): the half of the quarter ring on the
    other side of the diagonal. N(b + ai) = |(a + bi)^L + i|^2, so these are the numbers of the target -i."""
    if mirror:
        return _gather_columns(sv, nlo, nhi, want, sieve_to, log, max_cells, start)
    first_to = min(sieve_to, FIRST_TO)
    got_a, got_b = [], []
    total = left1 = left2 = 0
    t_first = t_deep = 0.0
    B0 = int(start)
    max_cells = int(min(max_cells, max(1 << 16, 24 * want)))   # about twelve admissible points for each candidate wanted
    while sum(len(x) for x in got_a) < want and B0 * B0 <= nhi:
        amax = math.isqrt(nhi - B0 * B0)
        amin0 = max(1, math.isqrt(max(0, nlo - B0 * B0)))
        W = min(max_width, amax - amin0 + 1)
        H = max(1, min(4096, max_cells // max(W, 1)))
        bl = B0 + H - 1
        amin = max(1, math.isqrt(max(0, nlo - bl * bl)))
        W = min(max_width, amax - amin + 1)
        if W <= 0:
            break
        a, b, fac, _, s1 = sv.first(amin, W, B0, H, nlo, nhi, first_to)
        t_first += s1
        total += len(a)
        keep = np.nonzero(fac == 0)[0]
        a, b = a[keep], b[keep]
        left1 += len(a)
        if sieve_to > first_to and len(a):
            alive, _, _, c, m = sv.deep(a, b, first_to, sieve_to, log=log)
            t_deep += c + m
            a, b = a[alive == 1], b[alive == 1]
        left2 += len(a)
        got_a.append(a)
        got_b.append(b)
        B0 += H
    a = np.concatenate(got_a) if got_a else np.zeros(0, np.int64)
    b = np.concatenate(got_b) if got_b else np.zeros(0, np.int64)
    return a[:want], b[:want], {"grid_points": int(total), "left_by_first_sieve": int(left1), "left_by_both": int(left2),
                                "first_sieve_to": first_to, "deep_sieve_to": max(sieve_to, first_to), "seconds_first": t_first, "seconds_deep": t_deep}


def _gather_columns(sv, nlo, nhi, want, sieve_to, log, max_cells, start, max_rows=4096):
    """gather() for the mirror half: bands of columns a = start upwards, each over the rows b that put a^2 + b^2 in the
    ring (at most 4,096 rows of it, from the inner edge, so that the sieve's kernel never walks more rows than it does
    in the standard hunt). Within a band the candidates are put in order of a, then b."""
    first_to = min(sieve_to, FIRST_TO)
    got_a, got_b = [], []
    total = left1 = left2 = 0
    t_first = t_deep = 0.0
    A0 = int(start)
    max_cells = int(min(max_cells, max(1 << 16, 24 * want)))
    while sum(len(x) for x in got_a) < want and A0 * A0 <= nhi:
        bmax = math.isqrt(nhi - A0 * A0)
        bmin0 = max(1, math.isqrt(max(0, nlo - A0 * A0)))
        H = min(max_rows, bmax - bmin0 + 1)
        W = max(1, min(1 << 16, max_cells // max(H, 1)))
        al = A0 + W - 1
        bmin = max(1, math.isqrt(max(0, nlo - al * al)))
        H = min(max_rows, bmax - bmin + 1)
        if H <= 0:
            break
        a, b, fac, _, s1 = sv.first(A0, W, bmin, H, nlo, nhi, first_to)
        t_first += s1
        total += len(a)
        keep = np.nonzero(fac == 0)[0]
        a, b = a[keep], b[keep]
        left1 += len(a)
        if sieve_to > first_to and len(a):
            alive, _, _, c, m = sv.deep(a, b, first_to, sieve_to, log=log)
            t_deep += c + m
            a, b = a[alive == 1], b[alive == 1]
        left2 += len(a)
        order = np.lexsort((b, a))                             # by a, then b
        got_a.append(a[order])
        got_b.append(b[order])
        A0 += W
    a = np.concatenate(got_a) if got_a else np.zeros(0, np.int64)
    b = np.concatenate(got_b) if got_b else np.zeros(0, np.int64)
    return a[:want], b[:want], {"grid_points": int(total), "left_by_first_sieve": int(left1), "left_by_both": int(left2),
                                "first_sieve_to": first_to, "deep_sieve_to": max(sieve_to, first_to), "seconds_first": t_first, "seconds_deep": t_deep}
