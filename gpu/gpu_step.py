"""Round 39: the step-changing spiral on the graphics card. General modular arithmetic for any odd number N.

    N(z, m) = |z (z+1) ... (z+m-1) - i|^2 has no special shape, so each step of the Fermat test is Montgomery's
    method: with R = 2^(32 NL) and N' = -1/N (mod R),
        T = x * x;   q = (T mod R) * N' mod R;   x = (T + q * N) / R,   minus N if needed.
    The three big products use the exact transform of gpu_ntt.py (modulo 2^64 - 2^32 + 1). N and N' are transformed
    once per candidate, so each product is one forward and one inverse transform.
    Numbers are kept in Montgomery form (x stands for x / R); the test starts from 1 and multiplies by 3 at each set
    bit of N - 1, so candidates of different lengths can share a batch.

Pass/fail criteria are fixed in TESTS.md (round 39, tests 49C to 49E).

  python gpu/gpu_step.py selftest                 49C
  python gpu/gpu_step.py rate M [SECONDS]         49D: tests a second on the card and with GMP on 10 processes
  python gpu/gpu_step.py hunt M DIGITS KEY        49E: sieve, test on the card, then prove on the processor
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
from gpu_under import cp

sys.path.insert(0, os.path.join(_paths.ROOT, "formulas"))
import step_proof as stp  # noqa: E402

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "gpu_step.json")
sys.set_int_max_str_digits(0)

STEP = r'''
struct L32 { u32* p; size_t st; __device__ __forceinline__ u32& operator[](int k) const { return p[(size_t)k * st]; } };

// The forward transform of gpu_ntt.py with a choice of what happens to the values at the end of the last pass:
// mode 0 nothing, 1 square them (times ninv), 2 multiply them by a stored transform c (which already holds ninv).
template <int R> __device__ __forceinline__ void difc(W64 x, int h, const u64* tw, int mode, u64 ninv, W64 c) {
    const int G = 1 << R;
    const int q = h >> (R - 1);
    for (int k = 0; k < NN; k += 2 * h)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = G >> (r + 1);
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 u = a[lb + lj], v = a[lb + lj + H];
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gmul(gsub(u, v), tw[(j + lj * q) * step]);
                    }
            }
            if (mode == 1) for (int t = 0; t < G; t++) a[t] = gmul(gmul(a[t], a[t]), ninv);
            else if (mode == 2) for (int t = 0; t < G; t++) a[t] = gmul(a[t], c[k + j + t * q]);
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// The first `nlimbs` 32-bit limbs of src, cut into ND digits of WB bits, zero above.
__device__ void split(L32 src, int nlimbs, W64 x) {
    const u64 mask = (1ULL << WB) - 1ULL;
    for (int d = 0; d < NN; d++) {
        u64 v = 0;
        if (d < ND) {
            int o = d * WB, i = o >> 5, sh = o & 31;
            u64 lo = i < nlimbs ? src[i] : 0u, hi = (i + 1 < nlimbs) ? src[i + 1] : 0u;
            v = (((hi << 32) | lo) >> sh) & mask;
        }
        x[d] = v;
    }
}

// Reads the coefficients of a product back as 32-bit limbs, one limb per call, carrying as it goes.
struct Em { u64 acc; u64 buf; int nb; int d; };
__device__ __forceinline__ u32 next_limb(Em& e, W64 x) {
    const u64 mask = (1ULL << WB) - 1ULL;
    while (e.nb < 32) {
        if (e.d < NN) e.acc += x[e.d];
        e.d++;
        e.buf |= (e.acc & mask) << e.nb; e.nb += WB; e.acc >>= WB;
    }
    u32 r = (u32)e.buf; e.buf >>= 32; e.nb -= 32;
    return r;
}

__device__ __forceinline__ int at_least(L32 a, L32 n) {         // a >= n, both NL limbs
    for (int i = NL - 1; i >= 0; i--) { u32 u = a[i], v = n[i]; if (u != v) return u > v; }
    return 1;
}
__device__ __forceinline__ u64 take_away(L32 a, L32 n) {        // a -= n; returns the borrow
    u64 br = 0;
    for (int i = 0; i < NL; i++) { u64 d = (u64)a[i] - n[i] - br; a[i] = (u32)d; br = (d >> 63) & 1ULL; }
    return br;
}

// The transform of a constant (N or N'), times ninv, stored for the products.
extern "C" __global__ void mont_setup(int count, u32* src, u64* dst, u64* work, const u64* tw, u64 ninv) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    L32 a; a.p = src + s; a.st = (size_t)count;
    W64 w; w.p = work + s; w.st = (size_t)count;
    W64 d; d.p = dst + s; d.st = (size_t)count;
    split(a, NL, w);
    FWD_PLAIN
    for (int k = 0; k < NN; k++) d[k] = gmul(w[k], ninv);
}

// Bits hi-1 down to lo of the exponent N - 1: x = x*x, then x = 3x at a set bit, all in Montgomery form.
// With finish = 1 and lo = 0 the verdict is written: 1 if the result is 1 (probable prime), else 0.
extern "C" __global__ void mont_part(int count, u32* xs, u32* ns, u64* fn, u64* fnp, u64* work, u32* ts, const u32* ebits,
        int hi, int lo, int finish, u32* ones, unsigned char* pass, const u64* tw, const u64* twi, u64 ninv) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    size_t st = (size_t)count;
    L32 x; x.p = xs + s; x.st = st;
    L32 n; n.p = ns + s; n.st = st;
    L32 T; T.p = ts + s; T.st = st;
    W64 w; w.p = work + s; w.st = st;
    W64 FN; FN.p = fn + s; FN.st = st;
    W64 FNP; FNP.p = fnp + s; FNP.st = st;
    for (int e = hi - 1; e >= lo; e--) {
        split(x, NL, w);                                        // T = x * x
        FWD_SQUARE
        INVERSE
        { Em em = {0, 0, 0, 0}; for (int i = 0; i < 2 * NL; i++) T[i] = next_limb(em, w); }
        split(T, NL, w);                                        // q = (T mod R) * N' mod R, kept in x
        FWD_NPRIME
        INVERSE
        { Em em = {0, 0, 0, 0}; for (int i = 0; i < NL; i++) x[i] = next_limb(em, w); }
        split(x, NL, w);                                        // T += q * N
        FWD_N
        INVERSE
        u64 c = 0;
        { Em em = {0, 0, 0, 0}; for (int i = 0; i < 2 * NL; i++) { u64 sum = (u64)T[i] + next_limb(em, w) + c; T[i] = (u32)sum; c = sum >> 32; } }
        for (int i = 0; i < NL; i++) x[i] = T[NL + i];           // x = T / R
        if (c || at_least(x, n)) take_away(x, n);
        if ((ebits[(size_t)(e >> 5) * st + s] >> (e & 31)) & 1u) {
            u64 cw = 0;
            for (int i = 0; i < NL; i++) { u64 v = (u64)x[i] * 3ULL + cw; x[i] = (u32)v; cw = v >> 32; }
            for (int rep = 0; rep < 2; rep++) {
                if (!(cw || at_least(x, n))) break;
                cw -= take_away(x, n);
            }
        }
    }
    if (finish && lo == 0) {
        L32 one; one.p = ones + s; one.st = st;
        int same = 1;
        for (int i = 0; i < NL; i++) if (x[i] != one[i]) same = 0;
        pass[s] = (unsigned char)same;
    }
}
'''


def limbs(values, nl):
    arr = np.empty((nl, len(values)), np.uint32)
    for s, v in enumerate(values):
        arr[:, s] = np.frombuffer(int(v).to_bytes(4 * nl, "little"), dtype=np.uint32)
    return arr


class Step:
    def __init__(self, nl, radix=None):
        self.nl = nl
        self.lg, self.w, self.nd = gn.params(nl)
        sched = gn.schedule(self.lg, radix)
        n = 1 << self.lg

        def forward(mode, const):
            out, h = [], n >> 1
            for i, r in enumerate(sched):
                out.append(f"difc<{r}>(w, {h}, tw, {mode if i == len(sched) - 1 else 0}, ninv, {const});")
                h >>= r
            return " ".join(out)
        inv, q = [], 1
        for r in reversed(sched):
            inv.append(f"dit<{r}>(w, {q}, twi);")
            q <<= r
        device = gn.KERNEL.split("// out (2*NL limbs)")[0]
        code = device + (STEP.replace("FWD_PLAIN", forward(0, "w")).replace("FWD_SQUARE", forward(1, "w")).replace("FWD_NPRIME", forward(2, "FNP"))
                         .replace("FWD_N", forward(2, "FN")).replace("INVERSE", " ".join(inv)))
        mod = cp.RawModule(code=code, options=(f"-DNL={nl}", f"-DLG={self.lg}", f"-DWB={self.w}", f"-DND={self.nd}"))
        self.k_setup, self.k_part = mod.get_function("mont_setup"), mod.get_function("mont_part")
        self.tw, self.twi, self.ninv = gn.tables(self.lg)
        self.R = mpz(1) << (32 * nl)
        self.launch, self.slice, self.tpb = 0.4, 1, 128

    def load(self, Ns):
        """Everything the card needs for these numbers (all odd, all below 2^(32 NL))."""
        count, nl, n = len(Ns), self.nl, 1 << self.lg
        self.count = count
        self.d_n = cp.asarray(limbs(Ns, nl))
        nprime = [int(self.R - gmpy2.invert(N, self.R)) for N in Ns]
        self.d_one = cp.asarray(limbs([self.R % N for N in Ns], nl))
        self.work = cp.empty((n, count), cp.uint64)
        self.fn, self.fnp = cp.empty((n, count), cp.uint64), cp.empty((n, count), cp.uint64)
        self.T = cp.empty((2 * nl, count), cp.uint32)
        grid = gu.grid(count, self.tpb)
        self.k_setup(*grid, (np.int32(count), self.d_n, self.fn, self.work, self.tw, np.uint64(self.ninv)))
        d_np = cp.asarray(limbs(nprime, nl))
        self.k_setup(*grid, (np.int32(count), d_np, self.fnp, self.work, self.tw, np.uint64(self.ninv)))
        del d_np

    def part(self, x, ebits, hi, lo, finish, out):
        self.k_part(*gu.grid(self.count, self.tpb), (np.int32(self.count), x, self.d_n, self.fn, self.fnp, self.work, self.T, ebits, np.int32(hi), np.int32(lo),
                                                     np.int32(finish), self.d_one, out, self.tw, self.twi, np.uint64(self.ninv)))

    def square_once(self, Ns, xs):
        """x -> x * x / R (mod N) for each pair; for the tests."""
        self.load(Ns)
        x = cp.asarray(limbs(xs, self.nl))
        out = cp.zeros(len(Ns), cp.uint8)
        self.part(x, cp.zeros((1, len(Ns)), cp.uint32), 1, 0, 0, out)
        got = cp.asnumpy(x)
        return [int.from_bytes(got[:, s].tobytes(), "little") for s in range(len(Ns))]

    def test(self, Ns, stop_after=None, progress=None):
        """Fermat test to base 3 of every N. With stop_after (seconds): (squarings done, seconds, bits)."""
        self.load(Ns)
        count = len(Ns)
        vals = [int(N) - 1 for N in Ns]
        bits = max(v.bit_length() for v in vals)
        ebits = cp.asarray(limbs(vals, (bits + 31) // 32))
        x = self.d_one.copy()
        out = cp.zeros(count, cp.uint8)
        hi, t_start = bits, time.perf_counter()
        while hi > 0:
            lo = max(0, hi - self.slice)
            t0 = time.perf_counter()
            self.part(x, ebits, hi, lo, 1, out)
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            self.slice = int(min(4096, max(1, self.slice * min(2.0, self.launch / max(dt, 1e-4)))))
            hi = lo
            now = time.perf_counter()
            if stop_after and now - t_start > stop_after:
                return bits - hi, now - t_start, bits
            if progress and now - progress[0] > progress[1]:
                progress[0] = now
                print(f"       {1 - hi / bits:6.2%} of the squarings done; about {(now - t_start) * hi / max(bits - hi, 1) / 60:.0f} minutes left", flush=True)
        return cp.asnumpy(out)


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def nl_for(Ns):
    return (max(int(N).bit_length() for N in Ns) + 31) // 32


def _gmp(N):
    N = mpz(N)
    return gmpy2.powmod(3, N - 1, N) == 1


def sieved(m, a0, width, rows, limit):
    import gpu_step_sieve as gss
    hits, _ = gss.sieve(m, a0, width, rows, limit)
    cp.get_default_memory_pool().free_all_blocks()
    return [(a, b) for a in range(a0, a0 + width) for b in rows if (a, b) not in hits]


def selftest():
    rng = random.Random(4903)
    res, ok = {}, True
    for digits in (3000, 8000):
        bits = int(digits * 3.3219)
        Ns = [mpz(rng.getrandbits(bits) | (1 << (bits - 1)) | 1) for _ in range(200)]
        xs = [mpz(rng.randrange(1, int(N))) for N in Ns]
        f = Step(nl_for(Ns))
        got = f.square_once(Ns, xs)
        Rinv = [gmpy2.invert(f.R, N) for N in Ns]
        wrong = sum(g != x * x * ri % N for g, x, ri, N in zip(got, xs, Rinv, Ns))
        ok &= wrong == 0
        res[f"squarings_{digits}"] = {"numbers": 200, "wrong": int(wrong), "limbs": f.nl, "transform_length": 1 << f.lg, "digit_bits": f.w}
        print(f"49C(i)   about {digits:,} digits: 200 Montgomery squarings on the card, {wrong} differ from ordinary arithmetic "
              f"(transform length {1 << f.lg}, {f.w}-bit digits)", flush=True)
        del f
        cp.get_default_memory_pool().free_all_blocks()
    m = 600
    zs = sieved(m, 60, 400, list(range(1, 41)), 10 ** 7)
    with Pool(10) as pool:
        picked, primes, pos = [], 0, 0
        while len(picked) < 500 or primes < 2:
            block = zs[pos:pos + 250]
            pos += 250
            flags = pool.map(_gmp, [int(stp.number(z, m)) for z in block], chunksize=5)
            for z, fl in zip(block, flags):
                if len(picked) < 500 or (primes < 2 and fl):
                    if len(picked) >= 500:                     # make room for a prime
                        drop = next(i for i in range(len(picked) - 1, -1, -1) if not picked[i][1])
                        picked.pop(drop)
                    picked.append((z, bool(fl)))
                    primes += fl
    Ns = [stp.number(z, m) for z, _ in picked]
    f = Step(nl_for(Ns))
    got = f.test(Ns)
    bad = sum(bool(g) != ref for g, (_, ref) in zip(got, picked))
    part2 = bad == 0 and primes >= 2
    ok &= part2
    res["verdicts"] = {"candidates": len(picked), "probable_primes_by_gmp": int(primes), "differ": int(bad), "digits": len(str(Ns[0]))}
    res["49C"] = bool(ok)
    record("selftest", res)
    print(f"49C(ii)  {len(picked)} sieved candidates of about {len(str(Ns[0])):,} digits ({primes} probable primes by GMP): {bad} verdicts differ", flush=True)
    print("49C", "PASS" if ok else "FAIL", flush=True)
    return ok


def rate(m, seconds=60.0):
    a0 = 0
    zs = sieved(m, a0, 400, list(range(1, 41)), 10 ** 7)
    batch = zs[:1024]
    Ns = [stp.number(z, m) for z in batch]
    digits = len(str(Ns[0]))
    f = Step(nl_for(Ns))
    f.test(Ns, stop_after=15.0)
    done, secs, bits = f.test(Ns, stop_after=seconds)
    gpu = len(Ns) / (secs / done * bits)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    t0 = time.perf_counter()
    n_cpu = 0
    with Pool(10) as pool:
        pool.map(_gmp, [int(N) for N in Ns[:10]])               # warm up the processes
        t0 = time.perf_counter()
        for _ in pool.imap_unordered(_gmp, (int(N) for N in Ns[10:]), chunksize=1):
            n_cpu += 1
            if time.perf_counter() - t0 > seconds:
                pool.terminate()
                break
    cpu = n_cpu / (time.perf_counter() - t0)
    ok = gpu >= 3 * cpu
    record(f"rate_{m}", {"m": m, "digits": digits, "batch": len(Ns), "card_tests_per_second": gpu, "gmp_10_processes_tests_per_second": cpu, "ratio": gpu / cpu, "49D": bool(ok)})
    print(f"49D  {m} steps, about {digits:,} digits, {len(Ns)} at once: card {gpu:.2f} tests/s; GMP on 10 processes {cpu:.2f} tests/s; ratio {gpu / cpu:.1f} "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def hunt(m, want_digits, key, limit=10 ** 8, batch=4096, hours=3.0):
    from cypari import pari
    t0 = time.perf_counter()
    a0 = 0
    while len(str(stp.number((a0, 1), m))) < want_digits:
        a0 += 1
    width = min(400, m)
    zs = sieved(m, a0, width, list(range(1, 41)), limit)
    print(f"{key}  {m} steps from column {a0}: {len(zs):,} candidates left by the sieve to {limit:.0e} ({time.perf_counter() - t0:.0f}s)", flush=True)
    found, tested = None, 0
    for start in range(0, len(zs), batch):
        part = zs[start:start + batch]
        Ns = [stp.number(z, m) for z in part]
        f = Step(nl_for(Ns))
        flags = f.test(Ns, progress=[time.perf_counter(), 300])
        del f
        cp.get_default_memory_pool().free_all_blocks()
        tested += len(part)
        hits = [z for z, fl in zip(part, flags) if fl]
        print(f"{key}  {tested:,} tested on the card ({time.perf_counter() - t0:.0f}s): {len(hits)} passed", flush=True)
        if hits:
            found = hits
            break
        if time.perf_counter() - t0 > hours * 3600:
            break
    if not found:
        record(key, {"m": m, "tested": tested, "found": None, "seconds": time.perf_counter() - t0, key: False})
        print(f"{key}  nothing found -> FAIL", flush=True)
        return False
    rows, first = [], None
    for z in found:
        N = stp.number(z, m)
        gmp_ok = bool(_gmp(N))
        bpsw = bool(pari(int(N)).ispseudoprime())
        verdict, attempts, secs, share = stp.prove(z, m, N, log=lambda s: print("     " + s, flush=True), workers=8)
        rows.append({"z": list(z), "form": f"|z(z+1)...(z+{m - 1}) - i|^2 with z = {z[0]} + {z[1]}i", "digits": len(str(N)), "gmp_fermat_base_3": gmp_ok, "pari_bpsw": bpsw,
                     "proof": verdict, "attempts": attempts, "proof_seconds": secs, "share_of_order_shown": share})
        print(f"{key}  z = {z[0]} + {z[1]}i, {len(str(N)):,} digits: GMP {gmp_ok}, BPSW {bpsw}, proof {verdict} ({secs:.0f}s)", flush=True)
        if first is None and verdict == "PROVEN" and gmp_ok and bpsw and len(str(N)) >= want_digits:
            first = time.perf_counter() - t0
    total = time.perf_counter() - t0
    # The test asks for one proven prime inside the time allowed, so the clock that counts stops at the first proof;
    # every candidate that passed on the card must still check out.
    ok = all(r["digits"] >= want_digits and r["gmp_fermat_base_3"] and r["pari_bpsw"] and r["proof"] == "PROVEN" for r in rows) and first is not None and first <= hours * 3600
    record(key, {"m": m, "sieve_to": limit, "candidates_after_sieve": len(zs), "tested": tested, "primes": rows, "seconds_to_first_proof": first,
                 "total_seconds": total, key: bool(ok)})
    print(f"{key}  total {total / 60:.1f} minutes -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "rate":
        rate(int(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 60.0)
    elif cmd == "hunt":
        hunt(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "hunt")
