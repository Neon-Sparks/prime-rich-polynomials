"""Round 16, test 23: first step towards big primes. The roof formula at 2,004 to 10,019 digits,
and a first FFT squaring to see where it starts to pay.

Two things live here.

1. Big: the roof formula's test (gpu_under.py, column-wise squaring) run in slices. At these sizes one
   whole test would keep the card busy for minutes in a single launch, which Windows does not allow,
   so each launch does a few dozen squarings for every candidate and leaves the numbers in GPU memory.

2. fft_square: squaring mod N = 2^b - c for many candidates at once with a floating-point FFT
   (cuFFT through CuPy, 16-bit pieces, balanced digits), then the fold 2^b = c and parallel carries.
   A prototype made of ordinary CuPy calls, not a tuned kernel.

Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_big.py bench            tests 23A to 23D; writes results/gpu_big.json
  python gpu/gpu_big.py find NL COUNT    look for probable primes of 32*NL bits
"""
import json
import os
import random
import sys
import time
from multiprocessing import Pool

import numpy as np

import _paths
import gpu_under as gu
from gpu_under import cp, pt

OUT = pt.OUT
sys.set_int_max_str_digits(0)                                 # we print numbers of more than 4,300 digits

EXTRA = r'''
// A slice of the base-3 Fermat test: exponent bits hi-1 down to lo. x lives in global memory between launches.
extern "C" __global__ void upart(const u64* ns, u64 A, int n, u32* state, int hi, int lo, unsigned char* pass) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    u64 m = ns[s];
    u64 c = m * m + m + A;
    u32 c0 = (u32)c, c1 = (u32)(c >> 32);
    u64 elow = 0ULL - c - 1ULL;
    u32* g = state + (size_t)s * NL;
    u32 x[NL];
    for (int j = 0; j < NL; j++) x[j] = g[j];
    for (int b = hi - 1; b >= lo; b--) {
        usqr(x, c0, c1, c);
        u32 bit = (b >= 64) ? 1u : (u32)((elow >> b) & 1ULL);
        if (bit) {
            u64 cy = 0;
            for (int j = 0; j < NL; j++) { u64 t = (u64)x[j] * 3u + cy; x[j] = (u32)t; cy = t >> 32; }
            add_small(x, cy, c);
        }
    }
    for (int j = 0; j < NL; j++) g[j] = x[j];
    if (lo == 0) {
        u64 n1 = 0ULL - c + 1ULL;
        int is_one = (x[0] == 1u && x[1] == 0u), is_n1 = (x[0] == (u32)n1 && x[1] == (u32)(n1 >> 32));
        for (int j = 2; j < NL; j++) { if (x[j] != 0u) is_one = 0; if (x[j] != 0xFFFFFFFFu) is_n1 = 0; }
        pass[s] = (unsigned char)(is_one | is_n1);
    }
}
'''


class Big(gu.Under):
    """The roof formula at sizes where one test has to be spread over many GPU launches."""

    def __init__(self, nl, bound=10 ** 6, seed=0, launch=0.4):
        if (nl, True) not in gu._mods:                         # one module holding the old kernels and the new one
            mod = cp.RawModule(code=gu.KERNEL + EXTRA, options=(f"-DNL={nl}", "-DCOMBA"))
            gu._mods[(nl, True)] = (mod.get_function("ufermat"), mod.get_function("usieve"))
            _parts[nl] = mod.get_function("upart")
        super().__init__(nl, bound, seed, comba=True)
        self.k_part = _parts[nl]
        self.launch = launch
        self.slice = 4

    def fermat(self, ns, progress=None):
        n = len(ns)
        state = cp.zeros((n, self.nl), cp.uint32)
        state[:, 0] = 3
        out = cp.zeros(n, cp.uint8)
        hi = 32 * self.nl - 1                                  # the top bit is the starting 3; bits below it remain
        t_start = time.perf_counter()
        while hi > 0:
            lo = max(0, hi - self.slice)
            t0 = time.perf_counter()
            self.k_part(*gu.grid(n), (ns, np.uint64(self.a), np.int32(n), state, np.int32(hi), np.int32(lo), out))
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            self.slice = int(min(8192, max(1, self.slice * min(2.0, self.launch / max(dt, 1e-4)))))
            hi = lo
            if progress and time.perf_counter() - progress[0] > 60:
                progress[0] = time.perf_counter()
                done = 1 - hi / (32 * self.nl)
                print(f"       {done:5.1%} of the squarings done, {time.perf_counter() - t_start:,.0f}s", flush=True)
        return out


_parts = {}


def survivors(f, want):
    """The first `want` values of n that survive f's sieve, gathered in launches of the usual size."""
    parts, got = [], 0
    while got < want:
        ns = f.candidates(f.batch)
        f.n0 += f.batch
        parts.append(ns)
        got += len(ns)
    return cp.concatenate(parts)[:want]


def py_fermat3(v):
    return pow(3, v - 1, v) == 1


# ---------------------------------------------------------------------------------- FFT squaring

def smooth(m):
    """Smallest length >= m with no prime factor above 7 (what cuFFT handles best)."""
    while True:
        k = m
        for p in (2, 3, 5, 7):
            while k % p == 0:
                k //= p
        if k == 1:
            return m
        m += 1


def to_digits(vals, m):
    raw = b"".join(v.to_bytes(2 * m, "little") for v in vals)
    return np.frombuffer(raw, np.uint16).reshape(len(vals), m).astype(np.int64)


def from_digits(row):
    v = 0
    for d in reversed(row.tolist()):
        v = (v << 16) + int(d)
    return v


def carry(t, passes):
    """Balanced digits base 2^16, carries moved one place per pass (the array must be wide enough)."""
    for _ in range(passes):
        q = (t + 32768) >> 16
        t -= q << 16
        t[:, 1:] += q[:, :-1]
    return t


def fft_square(x, cd, n):
    """x: (B, m) float64 balanced digits of numbers below about 2^(16n); cd: (B, 4) int64 digits of c.
    Returns x*x mod (2^(16n) - c) in the same form, and the largest rounding error seen."""
    m = x.shape[1]
    length = 2 * m
    spec = cp.fft.rfft(x, n=length, axis=1)
    y = cp.fft.irfft(spec * spec, n=length, axis=1)
    r = cp.rint(y)
    err = float(cp.abs(y - r).max())
    y = r.astype(cp.int64)
    h = length - n                                             # width of the part above 2^b
    t = cp.zeros((x.shape[0], length + 8), cp.int64)
    t[:, :n] = y[:, :n]
    for i in range(4):                                         # 2^b = c: the high part comes back times c
        t[:, i:i + h] += cd[:, i:i + 1] * y[:, n:]
    carry(t, 5)
    k = 2 * (m - n) + 12                                       # what is above 2^b again: only a few places now
    v = t[:, n:n + k].copy()
    out = cp.zeros((x.shape[0], m), cp.int64)
    out[:, :n] = t[:, :n]
    for i in range(4):
        out[:, i:i + k] += cd[:, i:i + 1] * v
    carry(out, 4)
    return out.astype(cp.float64), err


def fft_setup(f, count, rng):
    """count random numbers below N for random candidates of the roof formula f; everything the FFT needs."""
    n = f.b // 16
    m = smooth(n + 8)
    ns = [rng.randrange(1, 1 << 30) for _ in range(count)]
    cs = [k * k + k + f.a for k in ns]
    mods = [(1 << f.b) - c for c in cs]
    xs = [rng.randrange(2, v) for v in mods]
    x = carry(cp.asarray(to_digits(xs, m)), 2).astype(cp.float64)
    cd = cp.asarray(to_digits(cs, 4))
    return n, m, xs, mods, x, cd


def bench():
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(1)
    rows = []
    for nl, batch in ((208, 16384), (520, 8192), (1040, 4096)):
        f = Big(nl, 10 ** 6)
        digits = len(str(f.value(1)))
        ns = survivors(f, batch)
        t0 = time.perf_counter()
        flags = cp.asnumpy(f.fermat(ns, progress=[time.perf_counter()])).astype(bool)
        secs = time.perf_counter() - t0
        vals = [f.value(int(k)) for k in cp.asnumpy(ns[:200]).tolist()]
        with Pool(10) as pool:
            ref = np.array(pool.map(py_fermat3, vals, chunksize=2))
        bad = int((flags[:200] != ref).sum())
        tests = len(ns) / secs
        hits = [f.value(int(k)) for k in cp.asnumpy(ns)[flags].tolist()]
        with Pool(10) as pool:                                 # and every "prime" verdict, up to 40 of them
            hit_ok = int(sum(pool.map(py_fermat3, hits[:40], chunksize=1)))
        row = {"digits": digits, "bits": f.b, "tested": len(ns), "seconds": secs, "tests_per_second": tests,
               "primes": len(hits), "primes_per_second": len(hits) / secs, "verdicts_checked": 200,
               "verdict_mismatches": bad, "passed_among_checked": int(ref.sum()),
               "prime_verdicts_checked": len(hits[:40]), "prime_verdicts_confirmed": hit_ok,
               "schoolbook_us_per_squaring": 1e6 / (tests * f.b), "a": str(f.a),
               "prime_c_values": [str((1 << f.b) - v) for v in hits[:20]]}
        print(f"23A/B {digits:>6,} digits: {len(ns):,} candidates in {secs:,.0f}s = {tests:,.1f} tests/s, {len(hits)} probable "
              f"primes ({row['primes_per_second']:.3f}/s); 200 verdicts against Python: {200 - bad} agree "
              f"({int(ref.sum())} passed); Python confirms {hit_ok} of {len(hits[:40])} GPU primes", flush=True)

        # FFT squaring: exact against Python on 200 numbers, then timed on a full batch
        n, m, xs, mods, x, cd = fft_setup(f, 200, rng)
        y, err = fft_square(x, cd, n)
        got = cp.asnumpy(y).astype(np.int64)
        wrong = sum(from_digits(got[i]) % mods[i] != xs[i] * xs[i] % mods[i] for i in range(200))
        fb = max(64, (1 << 23) // (2 * m))
        n, m, xs, mods, x, cd = fft_setup(f, fb, rng)
        for _ in range(3):
            x, _ = fft_square(x, cd, n)
        cp.cuda.Device(0).synchronize()
        t0 = time.perf_counter()
        reps = 20
        worst = 0.0
        for _ in range(reps):
            x, e = fft_square(x, cd, n)
            worst = max(worst, e)
        cp.cuda.Device(0).synchronize()
        per = (time.perf_counter() - t0) / reps / fb * 1e6
        got = cp.asnumpy(x[:4]).astype(np.int64)               # 23 squarings in a row still agree with Python
        chain = sum(from_digits(got[i]) % mods[i] != pow(xs[i], 1 << 23, mods[i]) for i in range(4))
        row.update({"fft_wrong_of_200": int(wrong), "fft_chain_wrong_of_4": int(chain), "fft_batch": fb,
                    "fft_length": 2 * m, "fft_us_per_squaring": per, "fft_max_rounding_error": worst,
                    "fft_over_schoolbook": row["schoolbook_us_per_squaring"] / per})
        print(f"23A/C {digits:>6,} digits: FFT squaring exact on {200 - wrong} of 200 (and {4 - chain} of 4 after 23 in a row); "
              f"{per:.2f} us per squaring per candidate against {row['schoolbook_us_per_squaring']:.2f} the schoolbook way "
              f"-> FFT is {row['fft_over_schoolbook']:.2f}x the speed (worst rounding error {worst:.3f})", flush=True)
        rows.append(row)
        with open(os.path.join(OUT, "gpu_big.json"), "w") as fh:
            json.dump({"rows": rows}, fh, indent=2)
    ok_a = all(r["verdict_mismatches"] == 0 and r["fft_wrong_of_200"] == 0
               and r["prime_verdicts_confirmed"] == r["prime_verdicts_checked"] for r in rows)
    ok_c = rows[-1]["fft_over_schoolbook"] > 1
    print(f"23A  correct at all three sizes -> {'PASS' if ok_a else 'FAIL'}")
    print(f"23C  FFT squaring faster at {rows[-1]['digits']:,} digits -> {'PASS' if ok_c else 'FAIL'}")
    big = [r for r in rows if r["primes"]]
    if big:
        from cypari import pari
        pari.allocatemem(2 * 10 ** 9, silent=True)
        r = big[-1]
        v = (1 << r["bits"]) - int(r["prime_c_values"][0])
        t0 = time.perf_counter()
        strong = bool(pari(f"ispseudoprime({v})"))
        r["bpsw"] = strong
        print(f"23D  2^{r['bits']} - {r['prime_c_values'][0]} ({r['digits']:,} digits): PARI BPSW says "
              f"{'probable prime' if strong else 'COMPOSITE'} ({time.perf_counter() - t0:.0f}s)", flush=True)
    with open(os.path.join(OUT, "gpu_big.json"), "w") as fh:
        json.dump({"rows": rows, "23A": bool(ok_a), "23C": bool(ok_c)}, fh, indent=2)


def find(nl, count=1):
    f = Big(nl, 10 ** 6)
    found = 0
    while found < count:
        ns = survivors(f, 4096)
        flags = cp.asnumpy(f.fermat(ns, progress=[time.perf_counter()])).astype(bool)
        for k in cp.asnumpy(ns)[flags].tolist():
            print(f"2^{f.b} - {k * k + k + f.a}   ({len(str(f.value(k))):,} digits, probable prime)", flush=True)
            found += 1


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bench"
    if cmd == "bench":
        bench()
    elif cmd == "find":
        find(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1)
