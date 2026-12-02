"""Round 32: the spiral formula's arithmetic, tuned. Same mathematics as gpu_spiral.py, less traffic through memory.

Three passes over the digits are folded into their neighbours:
  1. the digits are packed into words inside the first pass of the forward transform (dif_in);
  2. they are unpacked inside the last pass of the inverse transform (dit_out);
  3. the multiplication by 3 of the Fermat test happens inside the carry pass that follows the squaring (carry3).
gpu_spiral.py is left as it was, so rounds 30 and 31 can be repeated.

Pass/fail criteria are fixed in TESTS.md (round 32, tests 41A to 41D).

  python gpu/gpu_spiral2.py selftest               41A and 41B
  python gpu/gpu_spiral2.py again                  41C: the proven primes of rounds 30 and 31, found again
  python gpu/gpu_spiral2.py rate old|new|roof [L]  one timing for 41D; run each in a fresh process
  python gpu/gpu_spiral2.py verdict                41D from the recorded timings
  python gpu/gpu_spiral2.py hunt L [BATCH] [SKIP]  a batch with the tuned routine, starting SKIP candidates down the sieved
                                               list; results in results/gpu_spiralL_tuned_SKIP.json
"""
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool

import numpy as np

import _paths
import gpu_ntt as gn
import gpu_spiral as gs
import gpu_under as gu
import spiral_lab as sl
from gpu_under import cp

OUT = gs.OUT
sys.set_int_max_str_digits(0)

FAST = r'''
struct K { const u64* psi; const u64* psii; u64 I; long long x1, y1, x2, y2; double S1, S2; };

// The first R stages of the forward transform, reading the digits themselves: digit k is packed as (re + im*I) * psi^k.
template <int R> __device__ __forceinline__ void dif_in(D dr, D di, W64 x, int h, const u64* tw, bool square, u64 ninv, const K& c) {
    const int G = 1 << R;
    const int q = h >> (R - 1);
    for (int k = 0; k < NN; k += 2 * h)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) {
                const int at = k + j + t * q;
                long long re = dr[at], im = di[at];
                u64 r = re < 0 ? P + (u64)re : (u64)re;
                u64 m = im < 0 ? P + (u64)im : (u64)im;
                a[t] = gmul(gadd(r, gmul(m, c.I)), c.psi[at]);
            }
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
            if (square) for (int t = 0; t < G; t++) a[t] = gmul(gmul(a[t], a[t]), ninv);
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// The last R stages of the inverse transform, writing the coefficients of the square (not yet carried) as integers.
template <int R> __device__ __forceinline__ void dit_out(W64 x, D dr, D di, int q, const u64* tw, const K& c) {
    const int G = 1 << R;
    for (int k = 0; k < NN; k += G * q)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = 1 << r;
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 u = a[lb + lj], v = gmul(a[lb + lj + H], tw[(j + lj * q) * step]);
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gsub(u, v);
                    }
            }
            for (int t = 0; t < G; t++) {
                const int at = k + j + t * q;
                u64 v = gmul(a[t], c.psii[at]);
                long long m1 = llrint((double)v * c.S1), m2 = llrint((double)v * c.S2);
                dr[at] = (int)(long long)(v - (u64)m1 * (u64)c.x1 - (u64)m2 * (u64)c.x2);
                di[at] = (int)(-(long long)((u64)m1 * (u64)c.y1 + (u64)m2 * (u64)c.y2));
            }
        }
}

// carry() of gpu_spiral.py with every coefficient multiplied by mult on the way in (first pass only).
__device__ int carry3(D dr, D di, long long a, long long b, double invn, long long mult) {
    long long qr = 0, qi = 0;
    for (int pass = 0; pass < 6; pass++) {
        for (int k = 0; k < NN; k++) {
            if (pass > 0 && qr == 0 && qi == 0) return 1;
            long long cr = (long long)dr[k] * mult + qr, ci = (long long)di[k] * mult + qi;
            qr = llrint((double)(cr * a + ci * b) * invn);
            qi = llrint((double)(ci * a - cr * b) * invn);
            dr[k] = (int)(cr - (qr * a - qi * b));
            di[k] = (int)(ci - (qr * b + qi * a));
        }
        mult = 1;
        long long t = qr; qr = -qi; qi = t;
    }
    return (qr == 0 && qi == 0);
}

// The same slice of the Fermat test as spart in gpu_spiral.py, with the same arguments and the same verdicts.
extern "C" __global__ void spart2(const int* za, const int* zb, int count, int* dr, int* di, u64* work, const u32* ebits,
        int hi, int lo, int finish, unsigned char* pass, const u64* psi, const u64* psii, const u64* tw, const u64* twi,
        u64 ninv, u64 I, long long x1, long long y1, long long x2, long long y2, double S1, double S2) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long a = za[s], b = zb[s];
    double invn = 1.0 / (double)(a * a + b * b);
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = work + s; x.st = (size_t)count;
    K c; c.psi = psi; c.psii = psii; c.I = I; c.x1 = x1; c.y1 = y1; c.x2 = x2; c.y2 = y2; c.S1 = S1; c.S2 = S2;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        FORWARD
        INVERSE
        long long mult = ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) ? 3 : 1;
        ok &= carry3(r, m, a, b, invn, mult);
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
'''


class Spiral2(gs.Spiral):
    """gpu_spiral.Spiral with the tuned test kernel. The sieve and everything else are inherited."""

    def __init__(self, L, radix=gs.RADIX):
        super().__init__(L, radix)
        sched = gn.schedule(self.lg, radix)
        fwd, h = [], L >> 1
        for i, r in enumerate(sched):
            last = "true" if i == len(sched) - 1 else "false"
            fwd.append(f"dif_in<{r}>(r, m, x, {h}, tw, {last}, ninv, c);" if i == 0 else f"dif<{r}>(x, {h}, tw, {last}, ninv);")
            h >>= r
        inv, q, back = [], 1, list(reversed(sched))
        for i, r in enumerate(back):
            inv.append(f"dit_out<{r}>(x, r, m, {q}, twi, c);" if i == len(back) - 1 else f"dit<{r}>(x, {q}, twi);")
            q <<= r
        device = gn.KERNEL.split("// out (2*NL limbs)")[0]
        shared = gs.SPIRAL.split("// x = x*x in")[0]                       # struct D and carry()
        code = device + shared + FAST.replace("FORWARD", " ".join(fwd)).replace("INVERSE", " ".join(inv))
        self.k_part = cp.RawModule(code=code, options=(f"-DLG={self.lg}",)).get_function("spart2")


def step_once(f, za, zb, dr, di, triple):
    """One squaring, followed by the multiplication by 3 if `triple`."""
    n = len(za)
    d_r, d_i = cp.asarray(dr), cp.asarray(di)
    work = cp.empty((f.L, n), cp.uint64)
    ebits = cp.full((1, n), 1 if triple else 0, cp.uint32)
    out = cp.zeros(n, cp.uint8)
    f.k_part(*gu.grid(n, f.tpb), (cp.asarray(za, dtype=cp.int32), cp.asarray(zb, dtype=cp.int32), np.int32(n), d_r, d_i, work, ebits,
                                  np.int32(1), np.int32(0), np.int32(0), out) + f.consts())
    return cp.asnumpy(d_r), cp.asnumpy(d_i), cp.asnumpy(out)


def record(key, value):
    path = os.path.join(OUT, "gpu_spiral2.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    with open(path, "w") as fh:
        json.dump(d, fh, indent=2)


def selftest():
    rng = random.Random(30)                                    # the samples of 39A
    ok, res = True, {}
    for L, top in ((256, 1500), (4096, 700)):
        f = Spiral2(L)
        zs, ring_list = [], []
        while len(zs) < 200:
            a, b = rng.randrange(3, top), rng.randrange(1, top)
            if sl.admissible(a, b) and a * a + b * b <= f.nmax and a != b:
                try:
                    ring_list.append(sl.Ring(a, b, L))
                except AssertionError:
                    continue
                zs.append((a, b))
        rings, dr, di = [], np.zeros((L, 200), np.int32), np.zeros((L, 200), np.int32)
        for s, ring in enumerate(ring_list):
            x = ring.random_element(rng)
            dr[:, s], di[:, s] = x[0], x[1]
            rings.append((ring, ring.image(*x)))
        row = {"pairs": 200}
        for triple, name in ((False, "square"), (True, "square_then_times_3")):
            outr, outi, flags = step_once(f, [z[0] for z in zs], [z[1] for z in zs], dr.copy(), di.copy(), triple)
            wrong = sum(ring.image(outr[:, s], outi[:, s]) != img * img * (3 if triple else 1) % ring.N for s, (ring, img) in enumerate(rings))
            big = int(max(np.abs(outr).max(), np.abs(outi).max()))
            ok &= wrong == 0 and not flags.any()
            row[name] = {"wrong": int(wrong), "unsettled_carries": int((flags == 2).sum()), "largest_digit": big}
            print(f"41A  L = {L}: 200 x ({name.replace('_', ' ')}): {wrong} differ from ordinary arithmetic modulo N; largest digit {big}", flush=True)
        res[f"exact_L{L}"] = row
        del f
        cp.get_default_memory_pool().free_all_blocks()
    res["41A"] = bool(ok)
    print("41A", "PASS" if ok else "FAIL", flush=True)
    ok_b = True
    f = Spiral2(16)
    zs = []
    while len(zs) < 20000:
        a, b = rng.randrange(3, 2000), rng.randrange(0, 2000)
        if sl.admissible(a, b) and a * a + b * b <= f.nmax:
            zs.append((a, b))
    got = f.test([z[0] for z in zs], [z[1] for z in zs])
    ref = np.array([gs.gmp_fermat3((a, b, 16)) for a, b in zs])
    bad = int((got.astype(bool) != ref).sum()) + int((got == 2).sum())
    ok_b &= bad == 0 and ref.sum() > 0
    res["verdicts_L16"] = {"candidates": 20000, "differ": bad, "primes": int(ref.sum())}
    print(f"41B  L = 16: 20,000 candidates: {bad} verdicts differ from GMP ({int(ref.sum())} primes)", flush=True)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    f = Spiral2(256)
    a, b, fac, ps, _ = f.sieve(f.nmax // 2, f.nmax, limit=10 ** 8)
    keep = np.nonzero(fac == 0)[0][:2000]
    za, zb = a[keep], b[keep]
    got = f.test(za, zb)
    with Pool(10) as pool:
        ref = np.array(pool.map(gs.gmp_fermat3, [(int(x), int(y), 256) for x, y in zip(za, zb)], chunksize=20))
    bad = int((got.astype(bool) != ref).sum()) + int((got == 2).sum())
    ok_b &= bad == 0 and ref.sum() > 0
    res["verdicts_L256"] = {"candidates": int(len(za)), "differ": bad, "primes": int(ref.sum())}
    print(f"41B  L = 256: {len(za):,} sieved candidates: {bad} verdicts differ from GMP ({int(ref.sum())} primes)", flush=True)
    res["41B"] = bool(ok_b)
    print("41B", "PASS" if ok_b else "FAIL", flush=True)
    record("selftest", res)
    return ok and ok_b


def again():
    res, ok = {}, True
    for L, others in ((4096, 250), (8192, 63)):
        known = json.load(open(os.path.join(OUT, f"gpu_spiral{L}.json")))
        primes = [(x["a"], x["b"]) for x in known["primes"] if x["proven"]]
        z = np.load(gs.sieved_path(L))
        rest = [(int(a), int(b)) for a, b in zip(z["a"][:others + len(primes) + 8], z["b"][:others + len(primes) + 8]) if (int(a), int(b)) not in primes][:others]
        zs = primes + rest
        random.Random(41).shuffle(zs)
        za, zb = np.array([p[0] for p in zs], np.int32), np.array([p[1] for p in zs], np.int32)
        verdicts, secs = {}, {}
        for name, cls in (("untuned", gs.Spiral), ("tuned", Spiral2)):
            f = cls(L)
            t0 = time.perf_counter()
            verdicts[name] = f.test(za, zb)
            secs[name] = time.perf_counter() - t0
            del f
            cp.get_default_memory_pool().free_all_blocks()
        differ = int((verdicts["untuned"] != verdicts["tuned"]).sum())
        passed = [zs[i] for i in np.nonzero(verdicts["tuned"] == 1)[0]]
        found = all(p in passed for p in primes)
        good = differ == 0 and found and not (verdicts["tuned"] == 2).any()
        ok &= good
        res[f"L{L}"] = {"candidates": len(zs), "proven_primes_in_the_sample": len(primes), "passed_tuned": len(passed), "verdicts_that_differ": differ,
                        "all_proven_primes_pass": bool(found), "seconds_untuned": secs["untuned"], "seconds_tuned": secs["tuned"]}
        print(f"41C  L = {L}: {len(zs)} candidates with {len(primes)} proven prime(s) among them: {len(passed)} pass with the tuned routine, "
              f"{differ} verdicts differ from the untuned routine ({secs['untuned']:.0f}s against {secs['tuned']:.0f}s) -> {'ok' if good else 'NOT ok'}", flush=True)
    res["41C"] = bool(ok)
    record("again", res)
    print("41C", "PASS" if ok else "FAIL", flush=True)
    return ok


def rate(which, L=4096, batch=8192, seconds=90.0):
    if which == "roof":
        import gpu_roof_ntt as grn
        nl = {4096: 2496}[L]
        f = grn.RoofNTT(nl)
        ns = f.next_batch(batch)
        f.test(ns, stop_after=20.0)
        done, secs = f.test(ns, stop_after=seconds)
        per, bits, n = secs / done, f.b, batch
    else:
        f = (gs.Spiral if which == "old" else Spiral2)(L)
        z = np.load(gs.sieved_path(L))
        za, zb = z["a"][:batch], z["b"][:batch]
        f.test(za, zb, stop_after=20.0)
        done, secs, bits = f.test(za, zb, stop_after=seconds)
        per, n = secs / done, len(za)
    tests = n / (per * bits)
    row = {"program": which, "L": L, "batch": int(n), "bits": int(bits), "digits": int(bits * math.log10(2)) + 1,
           "seconds_per_squaring_step": per, "tests_per_second": tests}
    print(f"41D  {which} at L = {L} ({row['digits']:,} digits), {n:,} at once: {per * 1e3:.2f} ms per squaring step -> {tests:.3f} tests/s", flush=True)
    path = os.path.join(OUT, "gpu_spiral2.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    record("rate", dict(d.get("rate", {}), **{f"{which}_{L}": row}))
    return row


def verdict():
    d = json.load(open(os.path.join(OUT, "gpu_spiral2.json")))["rate"]
    old, new, roof = (d[f"{k}_4096"]["tests_per_second"] for k in ("old", "new", "roof"))
    ok = new >= 1.15 * old and new >= 1.3 * roof
    record("41D", {"untuned": old, "tuned": new, "roof": roof, "tuned_over_untuned": new / old, "tuned_over_roof": new / roof,
                   "untuned_over_roof": old / roof, "41D": bool(ok)})
    print(f"41D  tests a second at L = 4,096: untuned {old:.3f}, tuned {new:.3f}, roof {roof:.3f}; tuned is {new / old:.2f} times the untuned "
          f"(pass mark 1.15) and {new / roof:.2f} times the roof (pass mark 1.3) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "again":
        again()
    elif cmd == "rate":
        rate(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4096)
    elif cmd == "verdict":
        verdict()
    elif cmd == "hunt":
        L = int(sys.argv[2])
        skip = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        gs.hunt(L, int(sys.argv[3]) if len(sys.argv) > 3 else 8192, make=Spiral2, skip=skip, tag=f"_tuned_{skip}")
