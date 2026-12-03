"""The arithmetic on the graphics card: the transform and the two ways of holding a digit, with one interface.

A residue modulo N is a string of L complex digits in base z (the ring Z[i]/(z^L - i), which is Z/N). Squaring is a
transform of length L modulo P = 2^64 - 2^32 + 1 with the wrap-around X^L = i built in (psi^L = I, a square root of -1).

  OneWord  one transform word for each digit (re + im*I); fast; a^2 + b^2 up to ((2^31 - 2^26) * 2) // L.
           The tuned kernel of gpu/gpu_spiral2.py (spart2).
  TwoWord  two transform words for each digit (re + im*I and re - im*I); a^2 + b^2 up to 2^59 // L.
           The kernel of gpu/gpu_spiral_wide.py (wpart).

Both have test(), step_once() and nmax. test() is Fermat's test to base 3 of N(a + bi) for a batch of candidates, one
candidate per thread, in short launches (about 0.4 s each, so a card that also drives a screen stays usable), with an
optional checkpoint file so that a long run can be stopped and continued with exactly the same result.
The CUDA source is in kernels.py, unchanged from the old programs.
"""
import json
import os
import time
import warnings

import numpy as np

warnings.filterwarnings("ignore", message="CUDA path could not be detected")
import cupy as cp  # noqa: E402

from . import kernels  # noqa: E402
from .numbers import spiral  # noqa: E402

P = (1 << 64) - (1 << 32) + 1
EPS = (1 << 32) - 1
RADIX = 5                                                      # transform stages per pass (as in the old programs)
DEVICE = kernels.NTT.split("// out (2*NL limbs)")[0]           # field arithmetic and the transform passes
SHARED = kernels.SPIRAL.split("// x = x*x in")[0]              # struct D and carry()
BATCH_CAP = 8192                                               # the largest batch unless more is asked for


def grid(total, block=128):
    return ((int(total) + block - 1) // block,), (block,)


def schedule(lg, radix=None):
    """Stages per pass, e.g. 15 -> [4, 4, 4, 3] (gpu_ntt.schedule)."""
    radix = radix or RADIX
    k = -(-lg // radix)
    return [lg // k + (1 if i < lg % k else 0) for i in range(k)]


# ---------- tables, built without a Python loop of L pow() calls ----------
def mulmod(a, b):
    """a * b modulo P for uint64 arrays, the same steps as gmul() in the kernel (2^64 = 2^32 - 1, 2^96 = -1 mod P)."""
    a, b = np.asarray(a, np.uint64), np.asarray(b, np.uint64)
    m32 = np.uint64(EPS)
    s32 = np.uint64(32)
    a0, a1, b0, b1 = a & m32, a >> s32, b & m32, b >> s32
    p00, p01, p10, p11 = a0 * b0, a0 * b1, a1 * b0, a1 * b1
    mid = (p00 >> s32) + (p01 & m32) + (p10 & m32)
    lo = (p00 & m32) | ((mid & m32) << s32)
    hi = p11 + (p01 >> s32) + (p10 >> s32) + (mid >> s32)
    hh, hl = hi >> s32, hi & m32
    t = lo - hh
    t = np.where(lo < hh, t - m32, t)
    m = hl * m32
    r = t + m
    r = np.where(r < m, r + m32, r)
    return np.where(r >= np.uint64(P), r - np.uint64(P), r)


def powers(g, n):
    """g^0, g^1, ..., g^(n-1) modulo P as uint64: two short tables in Python, multiplied together as arrays."""
    s = 1
    while s * s < n:
        s <<= 1
    small, big, x, y = [], [], 1, 1
    gs = pow(g, s, P)
    for _ in range(s):
        small.append(x)
        x = x * g % P
    for _ in range(-(-n // s)):
        big.append(y)
        y = y * gs % P
    small, big = np.array(small, np.uint64), np.array(big, np.uint64)
    return mulmod(big[:, None], small[None, :]).reshape(-1)[:n]


def tables(lg):
    """Twiddle factors of the length-2^lg transform (gpu_ntt.tables, built faster): (tw, twi, 1/n) on the host."""
    n = 1 << lg
    om = pow(7, (P - 1) // n, P)                               # 7 generates the multiplicative group modulo P
    omi = pow(om, P - 2, P)
    return powers(om, n // 2), powers(omi, n // 2), pow(n, P - 2, P)


def psi_tables(L):
    """psi of order 4L (psi^L = I, a square root of -1), and the tables psi^k, psi^-k for k < L."""
    psi = pow(7, (P - 1) // (4 * L), P)
    I = pow(psi, L, P)
    assert I * I % P == P - 1
    psi_inv = pow(psi, P - 2, P)
    return psi, I, powers(psi, L), powers(psi_inv, L)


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
    return b1, b2, b2[1] / det, -b1[1] / det


def free_memory():
    """Bytes free on the card, counting memory cupy holds but is not using."""
    free, _ = cp.cuda.runtime.memGetInfo()
    pool = cp.get_default_memory_pool()
    return int(free + pool.free_bytes())


def save_atomic(path, **arrays):
    """Write an .npz file whole or not at all: a temporary file, then os.replace."""
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        np.savez(fh, **arrays)
        fh.flush()
        os.fsync(fh.fileno())
    for attempt in range(50):                                  # on Windows a reader holding the file open blocks the swap for a moment
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.2)
    os.replace(tmp, path)


class Arithmetic:
    kind = None
    words = None

    def __init__(self, L, radix=RADIX):
        self.L, self.lg = L, L.bit_length() - 1
        assert 1 << self.lg == L and L >= 16, "L must be a power of two, at least 16"
        self.sched = schedule(self.lg, radix)
        tw, twi, self.ninv = tables(self.lg)
        self.tw, self.twi = cp.asarray(tw), cp.asarray(twi)
        _, self.I, psi, psii = psi_tables(L)
        self.psi, self.psii = cp.asarray(psi), cp.asarray(psii)
        self.launch, self.slice, self.tpb = 0.4, 1, 128

    def number(self, a, b):
        return spiral(a, b, self.L)

    def _start(self, dr, di, za, zb):
        """The digit string of the number the test starts from: 1."""
        dr[0, :] = 1

    def bytes_per_candidate(self, bits):
        """Card memory for one candidate: digit strings, transform work space, exponent bits, small things."""
        return 4 * 2 * self.L + 8 * self.words * self.L + 4 * ((bits + 31) // 32) + 32

    def batch_size(self, bits, want=None):
        """The largest batch that fits in 60% of the free card memory, and never more than 8,192 unless asked."""
        fits = int(0.6 * free_memory()) // self.bytes_per_candidate(bits)
        if fits < 1:
            raise MemoryError("not enough free memory on the card for even one candidate of this size")
        return max(1, min(fits, want if want else BATCH_CAP))

    def exponents(self, za, zb):
        """N - 1 for every candidate as 32-bit words, limb-major, and the largest bit length."""
        vals = [int(self.number(int(a), int(b))) - 1 for a, b in zip(za, zb)]
        bits = max(v.bit_length() for v in vals)
        ew = (bits + 31) // 32
        arr = np.empty((ew, len(vals)), np.uint32)
        for s, v in enumerate(vals):
            arr[:, s] = np.frombuffer(v.to_bytes(4 * ew, "little"), dtype=np.uint32)
        return arr, bits

    def step_once(self, za, zb, dr, di, triple):
        """One squaring, followed by the multiplication by 3 if `triple`, of digit strings (numpy int32 [L, count])."""
        n = len(za)
        d_a, d_b = self._coords(za, zb)
        d_r, d_i = cp.asarray(np.asarray(dr, np.int32)), cp.asarray(np.asarray(di, np.int32))
        work = self._work(n)
        ebits = cp.full((1, n), 1 if triple else 0, cp.uint32)
        out = cp.zeros(n, cp.uint8)
        self._launch(n, d_a, d_b, d_r, d_i, work, ebits, 1, 0, 0, out)
        cp.cuda.Device(0).synchronize()
        return cp.asnumpy(d_r), cp.asnumpy(d_i), cp.asnumpy(out)

    def test(self, za, zb, checkpoint=None, every=600.0, meta=None, state=None, capture_at=None, progress=None, stop_after=None, log=print):
        """Fermat's test to base 3 of N(a + bi) for every candidate: 1 = probable prime, 0 = composite, 2 = a carry
        did not settle. With `checkpoint` (a file name) the state is saved there every `every` seconds; `state` (from
        load_checkpoint) continues a saved run. `capture_at` = a squaring position (bits still to go) at which the
        digit strings are copied out, for the stop-and-go test. With stop_after (seconds) it returns early with
        (squarings done, seconds, bits), for timing. Otherwise returns the verdicts, or (verdicts, captured)."""
        za, zb = np.asarray(za), np.asarray(zb)
        n = len(za)
        eb, bits = self.exponents(za, zb)
        ebits = cp.asarray(eb)
        d_a, d_b = self._coords(za, zb)
        work = self._work(n)
        if state is None:
            dr, di = cp.zeros((self.L, n), cp.int32), cp.zeros((self.L, n), cp.int32)
            self._start(dr, di, za, zb)
            out = cp.zeros(n, cp.uint8)
            hi, saves = bits, 0
        else:
            assert state["kind"] == self.kind and state["L"] == self.L and state["bits"] == bits
            dr, di = cp.asarray(state["dr"]), cp.asarray(state["di"])
            out = cp.asarray(state["flags"])
            hi, saves = int(state["hi"]), int(state["saves"])
            self.slice = int(state["slice"])
        captured = None
        t_start = t_save = t_say = time.perf_counter()
        hi0 = hi
        while hi > 0:
            lo = max(0, hi - self.slice)
            if capture_at is not None and hi > capture_at:
                lo = max(lo, capture_at)
            t0 = time.perf_counter()
            self._launch(n, d_a, d_b, dr, di, work, ebits, hi, lo, 1, out)
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            self.slice = int(min(8192, max(1, self.slice * min(2.0, self.launch / max(dt, 1e-4)))))
            hi = lo
            now = time.perf_counter()
            if capture_at is not None and hi == capture_at:
                captured = {"dr": cp.asnumpy(dr), "di": cp.asnumpy(di), "flags": cp.asnumpy(out)}
            if stop_after and now - t_start > stop_after:
                return hi0 - hi, now - t_start, bits
            if checkpoint and hi > 0 and now - t_save > every:
                saves += 1
                save_atomic(checkpoint, kind=np.array(self.kind), L=np.int64(self.L), za=za, zb=zb, hi=np.int64(hi), bits=np.int64(bits),
                            dr=cp.asnumpy(dr), di=cp.asnumpy(di), flags=cp.asnumpy(out), slice=np.int64(self.slice), saves=np.int64(saves),
                            meta=np.array(json.dumps(meta or {})))
                t_save = time.perf_counter()
                if log:
                    log(f"       checkpoint {saves} written: {1 - hi / bits:6.2%} of the squarings done")
            if progress and log and now - t_say > progress:
                t_say = now
                log(f"       {1 - hi / bits:6.2%} of the squarings done; about {(now - t_start) * hi / max(hi0 - hi, 1) / 60:.1f} minutes left")
        flags = cp.asnumpy(out)
        return (flags, captured) if capture_at is not None else flags


class OneWord(Arithmetic):
    """One transform word for each digit; the tuned kernel spart2 of gpu/gpu_spiral2.py."""
    kind, words = "one", 1

    def __init__(self, L, radix=RADIX):
        super().__init__(L, radix)
        fwd, h = [], L >> 1
        for i, r in enumerate(self.sched):
            last = "true" if i == len(self.sched) - 1 else "false"
            fwd.append(f"dif_in<{r}>(r, m, x, {h}, tw, {last}, ninv, c);" if i == 0 else f"dif<{r}>(x, {h}, tw, {last}, ninv);")
            h >>= r
        inv, q, back = [], 1, list(reversed(self.sched))
        for i, r in enumerate(back):
            inv.append(f"dit_out<{r}>(x, r, m, {q}, twi, c);" if i == len(back) - 1 else f"dit<{r}>(x, {q}, twi);")
            q <<= r
        code = DEVICE + SHARED + kernels.FAST.replace("FORWARD", " ".join(fwd)).replace("INVERSE", " ".join(inv))
        self.k_part = cp.RawModule(code=code, options=(f"-DLG={self.lg}",)).get_function("spart2")
        self.b1, self.b2, self.S1, self.S2 = lattice(self.I)
        self.nmax = (((1 << 31) - (1 << 26)) * 2) // L        # a^2 + b^2 up to this keeps every coefficient well below 2^31

    def consts(self):
        return (self.psi, self.psii, self.tw, self.twi, np.uint64(self.ninv), np.uint64(self.I), np.int64(self.b1[0]), np.int64(self.b1[1]),
                np.int64(self.b2[0]), np.int64(self.b2[1]), np.float64(self.S1), np.float64(self.S2))

    def _coords(self, za, zb):
        return cp.asarray(np.asarray(za), dtype=cp.int32), cp.asarray(np.asarray(zb), dtype=cp.int32)

    def _work(self, n):
        return (cp.empty((self.L, n), cp.uint64),)

    def _launch(self, n, d_a, d_b, dr, di, work, ebits, hi, lo, finish, out):
        self.k_part(*grid(n, self.tpb), (d_a, d_b, np.int32(n), dr, di, work[0], ebits, np.int32(hi), np.int32(lo), np.int32(finish), out) + self.consts())


class TwoWord(Arithmetic):
    """Two transform words for each digit; the kernel wpart of gpu/gpu_spiral_wide.py."""
    kind, words = "two", 2

    def __init__(self, L, radix=RADIX):
        super().__init__(L, radix)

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
        code = DEVICE + kernels.WIDE.replace("FWD_X", fx).replace("INV_X", ix).replace("FWD_Y", fy).replace("INV_Y", iy)
        self.k_part = cp.RawModule(code=code, options=(f"-DLG={self.lg}",)).get_function("wpart")
        self.inv2, self.inv2I = (P + 1) // 2, pow(2 * self.I, P - 2, P)
        self.nmax = (1 << 59) // L                             # a^2 + b^2 up to this keeps 3 x every coefficient below 2^62

    def consts(self):
        return (self.psi, self.psii, self.tw, self.twi, np.uint64(self.ninv), np.uint64(self.I), np.uint64(self.inv2), np.uint64(self.inv2I))

    def _coords(self, za, zb):
        return cp.asarray(np.asarray(za), dtype=cp.int64), cp.asarray(np.asarray(zb), dtype=cp.int64)

    def _work(self, n):
        return cp.empty((self.L, n), cp.uint64), cp.empty((self.L, n), cp.uint64)

    def _launch(self, n, d_a, d_b, dr, di, work, ebits, hi, lo, finish, out):
        self.k_part(*grid(n, self.tpb), (d_a, d_b, np.int32(n), dr, di, work[0], work[1], ebits, np.int32(hi), np.int32(lo), np.int32(finish), out)
                    + self.consts())


KINDS = {"one": OneWord, "two": TwoWord}


def nmax_of(kind, L):
    """The largest a^2 + b^2 each arithmetic allows at length L (without building it)."""
    return (((1 << 31) - (1 << 26)) * 2) // L if kind == "one" else (1 << 59) // L


def load_checkpoint(path):
    with np.load(path, allow_pickle=False) as z:
        st = {k: z[k] for k in z.files}
    st["kind"] = str(st["kind"])
    st["L"] = int(st["L"])
    st["bits"] = int(st["bits"])
    st["meta"] = json.loads(str(st["meta"]))
    return st
