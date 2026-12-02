"""Round 45: faster general arithmetic for the step-changing spiral. Montgomery's method with Q = B^n - 1 and R = B^n + 1.

    One step  x -> x * x / Q (mod N)  for any odd N with 4N <= B^n,  B = 2^WB,  numbers held as n digits:
        u = x*x (mod Q);   m = u * N' (mod Q)            two wrap-around products          (N' = -1/N mod Q)
        s = x*x + m*N (mod R)                             two wrap-around products with a sign change, added before one inverse
        2t = -s (mod R),  t = (x*x + m*N)/Q < 2N;         minus N if needed
    Seven transforms of length n, where gpu_step.py uses six of length 2n or more. The method is McLaughlin's; the reference in
    ordinary Python is formulas/mclaughlin.py. gpu_step.py is not changed.

Pass/fail criteria are fixed in TESTS.md (round 45, tests 55B to 55D).

  python gpu/gpu_step2.py selftest              55B and 55C
  python gpu/gpu_step2.py rate M new|old        55D: tests a second, 4,096 at once (run each in a fresh process)
  python gpu/gpu_step2.py verdict               55D: the ratios, from the saved timings
"""
import json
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
import mclaughlin as mcl  # noqa: E402
import step_proof as stp  # noqa: E402

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "gpu_step2.json")
P = gn.P
sys.set_int_max_str_digits(0)

STEP2 = r'''
struct L32 { u32* p; size_t st; __device__ __forceinline__ u32& operator[](int k) const { return p[(size_t)k * st]; } };

// The forward transform, with a choice of what happens to the values at the end of the last pass:
// mode 0 nothing; 1 square them (times ninv); 2 multiply by a stored transform c (which already holds ninv); 3 the same, then add d.
template <int R> __device__ __forceinline__ void difm(W64 x, int h, const u64* tw, int mode, u64 ninv, W64 c, W64 d) {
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
            else if (mode == 3) for (int t = 0; t < G; t++) a[t] = gadd(gmul(a[t], c[k + j + t * q]), d[k + j + t * q]);
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// Coefficients of a wrap-around product (all below 2^62) into digits; what leaves the top comes back at the bottom (B^n = 1).
__device__ __forceinline__ int settle_cyc(W64 w) {
    const u64 mask = (1ULL << WB) - 1ULL;
    u64 carry = 0;
    for (int k = 0; k < NN; k++) { u64 v = w[k] + carry; w[k] = v & mask; carry = v >> WB; }
    for (int pass = 0; pass < 4 && carry; pass++) {
        u64 c = carry;
        for (int k = 0; k < NN; k++) { u64 v = w[k] + c; w[k] = v & mask; c = v >> WB; if (!c) break; }
        carry = c;
    }
    return carry == 0;
}

// The sign-change product: undo the twist, take minus the centred coefficient, and carry into digits of 2t (B^n = -1).
__device__ __forceinline__ int settle_neg(W64 w, const u64* psii, L32 x) {
    const long long mask = (1LL << WB) - 1LL;
    long long carry = 0;
    for (int k = 0; k < NN; k++) {
        u64 r = gmul(w[k], psii[k]);
        long long v = (r > (P >> 1)) ? (long long)(P - r) : -(long long)r;
        long long low = (v & mask) + carry;
        x[k] = (u32)(low & mask);
        carry = (v >> WB) + (low >> WB);
    }
    for (int pass = 0; pass < 4 && carry; pass++) {
        long long c = -carry;
        for (int k = 0; k < NN; k++) { long long v = (long long)x[k] + c; x[k] = (u32)(v & mask); c = v >> WB; if (!c) break; }
        carry = c;
    }
    return carry == 0;
}

__device__ __forceinline__ int at_least(L32 a, L32 n) {         // a >= n, both NN digits
    for (int i = NN - 1; i >= 0; i--) { u32 u = a[i], v = n[i]; if (u != v) return u > v; }
    return 1;
}
__device__ __forceinline__ void take_away(L32 a, L32 n) {       // a -= n (a >= n)
    const u32 mask = (1u << WB) - 1u;
    u32 br = 0;
    for (int i = 0; i < NN; i++) { u32 d = a[i] - n[i] - br; br = d >> 31; a[i] = d & mask; }
}

// The transform of a constant, times ninv: N' plain (twist = 0) or N with the sign-change twist (twist = 1).
extern "C" __global__ void mc_setup(int count, u32* src, u64* dst, const u64* tw, const u64* psi, int twist, u64 ninv) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    L32 a; a.p = src + s; a.st = (size_t)count;
    W64 w; w.p = dst + s; w.st = (size_t)count;
    for (int k = 0; k < NN; k++) w[k] = twist ? gmul((u64)a[k], psi[k]) : (u64)a[k];
    FWD_PLAIN
    for (int k = 0; k < NN; k++) w[k] = gmul(w[k], ninv);
}

// Bits hi-1 down to lo of the exponent N - 1: x = x*x, then x = 3x at a set bit, all in Montgomery form.
// With finish = 1 and lo = 0 the verdict is written: 1 if the result is 1 (probable prime), else 0. bad[s] is set if a carry did not settle.
extern "C" __global__ void mc_part(int count, u32* xs, u32* ns, u64* fn, u64* fnp, u64* work, u64* work2, const u32* ebits,
        int hi, int lo, int finish, u32* ones, unsigned char* pass, unsigned char* bad,
        const u64* tw, const u64* twi, const u64* psi, const u64* psii, u64 ninv) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    size_t st = (size_t)count;
    L32 x; x.p = xs + s; x.st = st;
    L32 n; n.p = ns + s; n.st = st;
    W64 w; w.p = work + s; w.st = st;
    W64 v; v.p = work2 + s; v.st = st;
    W64 FN; FN.p = fn + s; FN.st = st;
    W64 FNP; FNP.p = fnp + s; FNP.st = st;
    const u32 mask = (1u << WB) - 1u;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        for (int k = 0; k < NN; k++) w[k] = (u64)x[k];          // u = x * x (mod Q)
        CYC_SQUARE
        INV_W
        ok &= settle_cyc(w);
        CYC_NPRIME                                              // m = u * N' (mod Q)
        INV_W
        ok &= settle_cyc(w);
        for (int k = 0; k < NN; k++) { u64 p = psi[k]; v[k] = gmul((u64)x[k], p); w[k] = gmul(w[k], p); }
        NEG_SQUARE                                              // v = transform of x, squared
        NEG_N                                                   // w = transform of m, times that of N, plus v
        INV_W
        ok &= settle_neg(w, psii, x);                           // x = 2t
        for (int k = 0; k < NN; k++) { u32 nx = (k + 1 < NN) ? x[k + 1] : 0u; x[k] = (x[k] >> 1) | ((nx & 1u) << (WB - 1)); }
        if (at_least(x, n)) take_away(x, n);
        if ((ebits[(size_t)(e >> 5) * st + s] >> (e & 31)) & 1u) {
            u32 cw = 0;
            for (int i = 0; i < NN; i++) { u32 t = x[i] * 3u + cw; x[i] = t & mask; cw = t >> WB; }
            for (int rep = 0; rep < 2; rep++) { if (!at_least(x, n)) break; take_away(x, n); }
        }
    }
    if (!ok) bad[s] = 1;
    if (finish && lo == 0) {
        L32 one; one.p = ones + s; one.st = st;
        int same = 1;
        for (int i = 0; i < NN; i++) if (x[i] != one[i]) same = 0;
        pass[s] = (unsigned char)same;
    }
}
'''


def digits_of(values, n, w):
    """Whole numbers -> an (n, count) array of w-bit digits."""
    arr = np.empty((n, len(values)), np.uint32)
    weights = (np.uint32(1) << np.arange(w, dtype=np.uint32)).astype(np.uint32)
    nbytes = (n * w + 7) // 8
    for s, v in enumerate(values):
        bits = np.unpackbits(np.frombuffer(int(v).to_bytes(nbytes, "little"), dtype=np.uint8), bitorder="little")[:n * w]
        arr[:, s] = bits.reshape(n, w).astype(np.uint32) @ weights
    return arr


def limbs(values, nl):
    arr = np.empty((nl, len(values)), np.uint32)
    for s, v in enumerate(values):
        arr[:, s] = np.frombuffer(int(v).to_bytes(4 * nl, "little"), dtype=np.uint32)
    return arr


def from_digits(col, w):
    v = mpz(0)
    for x in col[::-1]:
        v = (v << w) + int(x)
    return v


class Step2:
    def __init__(self, bits, radix=None):
        self.n, self.w = mcl.params(bits)
        self.lg = self.n.bit_length() - 1
        n, sched = self.n, gn.schedule(self.lg, radix)

        def forward(var, mode, c="w", d="w"):
            out, h = [], n >> 1
            for i, r in enumerate(sched):
                out.append(f"difm<{r}>({var}, {h}, tw, {mode if i == len(sched) - 1 else 0}, ninv, {c}, {d});")
                h >>= r
            return " ".join(out)
        inv, q = [], 1
        for r in reversed(sched):
            inv.append(f"dit<{r}>(w, {q}, twi);")
            q <<= r
        device = gn.KERNEL.split("// out (2*NL limbs)")[0]
        code = device + (STEP2.replace("FWD_PLAIN", forward("w", 0)).replace("CYC_SQUARE", forward("w", 1)).replace("CYC_NPRIME", forward("w", 2, "FNP"))
                         .replace("NEG_SQUARE", forward("v", 1)).replace("NEG_N", forward("w", 3, "FN", "v")).replace("INV_W", " ".join(inv)))
        mod = cp.RawModule(code=code, options=(f"-DLG={self.lg}", f"-DWB={self.w}"))
        self.k_setup, self.k_part = mod.get_function("mc_setup"), mod.get_function("mc_part")
        self.tw, self.twi, self.ninv = gn.tables(self.lg)
        psi = pow(7, (P - 1) // (2 * n), P)                        # psi^n = -1
        psii = pow(psi, P - 2, P)
        a, b, t1, t2 = 1, 1, [], []
        for _ in range(n):
            t1.append(a)
            t2.append(b)
            a, b = a * psi % P, b * psii % P
        self.psi, self.psii = cp.asarray(np.array(t1, dtype=np.uint64)), cp.asarray(np.array(t2, dtype=np.uint64))
        self.Q = (mpz(1) << (n * self.w)) - 1
        self.launch, self.slice, self.tpb = 0.4, 1, 128

    def load(self, Ns):
        """Everything the card needs for these numbers (odd, 4N <= B^n). A number sharing a factor with Q cannot be handled by the method.
        It is swapped for a stand-in and listed in self.shared, with its verdict in self.forced: composite if the shared factor is a
        proper one, and GMP's own test in the freak case that N divides Q."""
        n, w, Q = self.n, self.w, self.Q
        Ns = [mpz(N) for N in Ns]
        assert all(N % 2 == 1 and 4 * N <= Q + 1 for N in Ns)
        self.shared = [s for s, N in enumerate(Ns) if gmpy2.gcd(N, Q) != 1]
        self.forced = [int(gmpy2.gcd(Ns[s], Q) == Ns[s] and gmpy2.powmod(3, Ns[s] - 1, Ns[s]) == 1) for s in self.shared]
        stand = next(N for s, N in enumerate(Ns) if s not in set(self.shared))
        for s in self.shared:
            Ns[s] = stand
        self.count = count = len(Ns)
        self.Ns = Ns
        self.d_n = cp.asarray(digits_of(Ns, n, w))
        self.d_one = cp.asarray(digits_of([Q % N for N in Ns], n, w))
        self.fn, self.fnp = cp.empty((n, count), cp.uint64), cp.empty((n, count), cp.uint64)
        self.work, self.work2 = cp.empty((n, count), cp.uint64), cp.empty((n, count), cp.uint64)
        grid = gu.grid(count, self.tpb)
        self.k_setup(*grid, (np.int32(count), self.d_n, self.fn, self.tw, self.psi, np.int32(1), np.uint64(self.ninv)))
        d_np = cp.asarray(digits_of([Q - gmpy2.invert(N, Q) for N in Ns], n, w))
        self.k_setup(*grid, (np.int32(count), d_np, self.fnp, self.tw, self.psi, np.int32(0), np.uint64(self.ninv)))
        del d_np
        self.bad = cp.zeros(count, cp.uint8)

    def part(self, x, ebits, hi, lo, finish, out):
        self.k_part(*gu.grid(self.count, self.tpb), (np.int32(self.count), x, self.d_n, self.fn, self.fnp, self.work, self.work2, ebits, np.int32(hi), np.int32(lo),
                                                     np.int32(finish), self.d_one, out, self.bad, self.tw, self.twi, self.psi, self.psii, np.uint64(self.ninv)))

    def square_once(self, Ns, xs):
        """x -> x * x / Q (mod N) for each pair; for the tests. Returns (values, carries left unsettled)."""
        self.load(Ns)
        x = cp.asarray(digits_of(xs, self.n, self.w))
        out = cp.zeros(len(Ns), cp.uint8)
        self.part(x, cp.zeros((1, len(Ns)), cp.uint32), 1, 0, 0, out)
        got = cp.asnumpy(x)
        return [from_digits(got[:, s], self.w) for s in range(len(Ns))], int(cp.asnumpy(self.bad).sum())

    def test(self, Ns, stop_after=None, progress=None):
        """Fermat test to base 3 of every N: 1 probable prime, 0 composite. With stop_after (seconds): (squarings done, seconds, bits)."""
        self.load(Ns)
        count = len(Ns)
        vals = [int(N) - 1 for N in self.Ns]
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
        res = cp.asnumpy(out)
        res[self.shared] = self.forced
        self.unsettled = int(cp.asnumpy(self.bad).sum())
        return res


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def free():
    cp.get_default_memory_pool().free_all_blocks()


def _gmp(N):
    N = mpz(N)
    return gmpy2.powmod(3, N - 1, N) == 1


def sieved(m, a0, width, rows, limit):
    import gpu_step_sieve as gss
    hits, _ = gss.sieve(m, a0, width, rows, limit)
    free()
    return [(a, b) for a in range(a0, a0 + width) for b in rows if (a, b) not in hits]


def first_column(m, want_digits):
    a0 = 0
    while len(str(stp.number((a0, 1), m))) < want_digits:
        a0 += 1
    return a0


# ---------- 55B and 55C ----------
def selftest():
    rng = random.Random(5502)
    res, ok = {}, True
    for digits in (3000, 8000):
        bits = int(digits * 3.3219)
        f = Step2(bits)
        Ns = []
        while len(Ns) < 200:
            N = mpz(rng.getrandbits(bits) | (1 << (bits - 1)) | 1)
            if gmpy2.gcd(N, f.Q) == 1:
                Ns.append(N)
        xs = [mpz(rng.randrange(1, int(N))) for N in Ns]
        got, unsettled = f.square_once(Ns, xs)
        wrong = sum(g != x * x * gmpy2.invert(f.Q, N) % N for g, x, N in zip(got, xs, Ns))
        ok &= wrong == 0 and unsettled == 0
        res[f"squarings_{digits}"] = {"numbers": 200, "wrong": int(wrong), "unsettled": unsettled, "transform_length": f.n, "digit_bits": f.w}
        print(f"55B  about {digits:,} digits: 200 steps on the card, {wrong} differ from ordinary arithmetic, {unsettled} carries unsettled "
              f"(transform length {f.n:,}, {f.w}-bit digits)", flush=True)
        del f
        free()
    res["55B"] = bool(ok)
    record("exact", res)
    print("55B", "PASS" if ok else "FAIL", flush=True)

    m = 600                                                     # the same 500 candidates as 49C(ii): same seed-free rule, same order
    zs = sieved(m, 60, 400, list(range(1, 41)), 10 ** 7)
    with Pool(10) as pool:
        picked, primes, pos = [], 0, 0
        while len(picked) < 500 or primes < 2:
            block = zs[pos:pos + 250]
            pos += 250
            flags = pool.map(_gmp, [int(stp.number(z, m)) for z in block], chunksize=5)
            for z, fl in zip(block, flags):
                if len(picked) < 500 or (primes < 2 and fl):
                    if len(picked) >= 500:
                        drop = next(i for i in range(len(picked) - 1, -1, -1) if not picked[i][1])
                        picked.pop(drop)
                    picked.append((z, bool(fl)))
                    primes += fl
    Ns = [stp.number(z, m) for z, _ in picked]
    f = Step2(max(int(N).bit_length() for N in Ns))
    got = f.test(Ns)
    bad = sum(bool(g) != ref for g, (_, ref) in zip(got, picked))
    part1 = bad == 0 and primes >= 2 and f.unsettled == 0
    c = {"small": {"candidates": len(picked), "probable_primes_by_gmp": int(primes), "differ": int(bad), "unsettled": f.unsettled, "digits": len(str(Ns[0])),
                   "shared_a_factor_with_Q": len(f.shared)}}
    print(f"55C(i)   {len(picked)} sieved candidates of about {len(str(Ns[0])):,} digits ({primes} probable primes by GMP): {bad} verdicts differ", flush=True)
    del f
    free()

    import gpu_step as g1                                      # the seven proven primes of 49E among 64 candidates, old program against new
    old = json.load(open(os.path.join(OUT, "gpu_step.json")))["49E"]
    m, known = old["m"], [tuple(p["z"]) for p in old["primes"]]
    zs = sieved(m, first_column(m, 20000), 400, list(range(1, 41)), 10 ** 8)
    others = [z for z in zs if z not in set(known)][:64 - len(known)]
    batch = known + others
    Ns = [stp.number(z, m) for z in batch]
    f = Step2(max(int(N).bit_length() for N in Ns))
    new = [bool(x) for x in f.test(Ns)]
    unsettled, shared = f.unsettled, len(f.shared)
    del f
    free()
    g = g1.Step(g1.nl_for(Ns))
    was = [bool(x) for x in g.test(Ns)]
    del g
    free()
    part2 = all(new[:len(known)]) and new == was and unsettled == 0
    c["large"] = {"candidates": len(batch), "known_primes": len(known), "known_primes_passing": int(sum(new[:len(known)])), "passing_in_all": int(sum(new)),
                  "differ_from_old_program": int(sum(a != b for a, b in zip(new, was))), "unsettled": unsettled, "digits": len(str(Ns[0])),
                  "shared_a_factor_with_Q": shared}
    c["55C"] = bool(part1 and part2)
    record("verdicts", c)
    print(f"55C(ii)  {len(batch)} candidates of about {len(str(Ns[0])):,} digits: {sum(new[:len(known)])} of the {len(known)} proven primes pass; "
          f"{sum(new)} pass in all; {sum(a != b for a, b in zip(new, was))} verdicts differ from the old program's", flush=True)
    print("55C", "PASS" if c["55C"] else "FAIL", flush=True)
    return ok and c["55C"]


# ---------- 55D ----------
def rate(m, which, batch=4096, seconds=60.0):
    want = {1500: 8000, 3300: 20000}.get(m, 0)
    zs = sieved(m, first_column(m, want) if want else 0, 400, list(range(1, 41)), 10 ** 7)[:batch]
    Ns = [stp.number(z, m) for z in zs]
    digits = len(str(Ns[0]))
    if which == "new":
        f = Step2(max(int(N).bit_length() for N in Ns))
        shape = {"transform_length": f.n, "digit_bits": f.w, "transforms_a_step": 7}
    else:
        import gpu_step as g1
        f = g1.Step(g1.nl_for(Ns))
        shape = {"transform_length": 1 << f.lg, "digit_bits": f.w, "transforms_a_step": 6}
    f.test(Ns, stop_after=15.0)
    done, secs, bits = f.test(Ns, stop_after=seconds)
    tests = len(Ns) / (secs / done * bits)
    row = dict(shape, m=m, digits=digits, batch=len(Ns), seconds_per_step=secs / done, tests_per_second=tests)
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    record("rate", dict(d.get("rate", {}), **{f"{which}_{m}": row}))
    print(f"55D  {which} program, {m} steps, about {digits:,} digits, {len(Ns):,} at once (length {shape['transform_length']:,}, {shape['digit_bits']}-bit digits): "
          f"{secs / done * 1e3:.2f} ms a step -> {tests:.2f} tests/s", flush=True)
    return row


def verdict():
    r = json.load(open(PATH))["rate"]
    out, ok = {}, True
    for m, mark in ((1500, 2.0), (3300, 1.4)):
        ratio = r[f"new_{m}"]["tests_per_second"] / r[f"old_{m}"]["tests_per_second"]
        out[str(m)] = {"digits": r[f"new_{m}"]["digits"], "old": r[f"old_{m}"]["tests_per_second"], "new": r[f"new_{m}"]["tests_per_second"], "ratio": ratio, "asked": mark}
        ok &= ratio >= mark
        print(f"55D  about {r[f'new_{m}']['digits']:,} digits: new {r[f'new_{m}']['tests_per_second']:.2f} against old {r[f'old_{m}']['tests_per_second']:.2f} "
              f"tests/s, {ratio:.2f} times (asked {mark})", flush=True)
    out["55D"] = bool(ok)
    record("55D", out)
    print("55D", "PASS" if ok else "FAIL", flush=True)
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "rate":
        rate(int(sys.argv[2]), sys.argv[3])
    elif cmd == "verdict":
        verdict()
