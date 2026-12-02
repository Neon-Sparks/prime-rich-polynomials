"""Round 51, test 61J: would 32-bit arithmetic pay on this graphics card?

Our transforms multiply modulo P = 2^64 - 2^32 + 1, a 64-bit prime whose reduction needs no multiplication. A 32-bit
design would use primes of 31 bits (here Q = 15 * 2^27 + 1) with Montgomery's reduction; two such primes carry what one
64-bit word carries. This times the multiplication alone, in registers, with no memory traffic: every thread runs a
chain  a = a * b,  b = b + a  (one product and one sum a step, the mix of a transform's butterfly).

    chain64     one chain modulo P
    chain32     one chain modulo Q
    chain32x2   two chains modulo Q in the same thread: the work that stands in for one chain modulo P

Pass/fail criteria are fixed in TESTS.md (round 51, test 61J).

  python gpu/gpu_mulrate.py        61J
"""
import json
import os
import sys
import time

import numpy as np

import _paths
import gpu_ntt as gn
import gpu_under as gu
from gpu_under import cp

P = gn.P
Q = 15 * (1 << 27) + 1
QNEG = (-pow(Q, -1, 1 << 32)) % (1 << 32)
PATH = os.path.join(gn.OUT, "gpu_mulrate.json")

KERNEL = gn.KERNEL.split("struct W64")[0] + r'''
__device__ __forceinline__ u32 qadd(u32 a, u32 b) { u32 s = a + b; return s >= Q ? s - Q : s; }
__device__ __forceinline__ u32 qmul(u32 a, u32 b) {             // a*b/2^32 mod Q (Montgomery)
    u64 t = (u64)a * b;
    u32 m = (u32)t * QNEG;
    u32 r = (u32)((t + (u64)m * Q) >> 32);
    return r >= Q ? r - Q : r;
}

extern "C" __global__ void chain64(u64* out, int count, int steps) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    u64 a = 3ULL + (u64)s, b = 5ULL + 2ULL * (u64)s;
    for (int i = 0; i < steps; i++) { a = gmul(a, b); b = gadd(b, a); }
    out[s] = a;
}

extern "C" __global__ void chain32(u32* out, int count, int steps) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    u32 a = 3u + (u32)s, b = 5u + 2u * (u32)s;
    for (int i = 0; i < steps; i++) { a = qmul(a, b); b = qadd(b, a); }
    out[s] = a;
}

extern "C" __global__ void chain32x2(u32* out, int count, int steps) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    u32 a = 3u + (u32)s, b = 5u + 2u * (u32)s, c = 7u + (u32)s, d = 11u + 2u * (u32)s;
    for (int i = 0; i < steps; i++) { a = qmul(a, b); b = qadd(b, a); c = qmul(c, d); d = qadd(d, c); }
    out[s] = a ^ c;
}
'''


def py64(s, steps):
    a, b = 3 + s, 5 + 2 * s
    for _ in range(steps):
        a = a * b % P
        b = (b + a) % P
    return a


def py32(a, b, steps):
    rinv = pow(1 << 32, -1, Q)
    for _ in range(steps):
        a = a * b * rinv % Q
        b = (b + a) % Q
    return a


def main(threads=1 << 20, steps=20000, reps=5):
    mod = cp.RawModule(code=KERNEL, options=("-DLG=4", f"-DQ={Q}u", f"-DQNEG={QNEG}u"))
    res = {"threads": threads, "steps": steps, "prime_31_bits": Q}
    # the chains are right before they are timed: 20 threads of each against Python, on a short run
    short = 300
    for name, dtype in (("chain64", cp.uint64), ("chain32", cp.uint32), ("chain32x2", cp.uint32)):
        out = cp.zeros(64, dtype)
        mod.get_function(name)(*gu.grid(64, 64), (out, np.int32(64), np.int32(short)))
        got = cp.asnumpy(out)
        if name == "chain64":
            wrong = sum(int(got[s]) != py64(s, short) for s in range(20))
        elif name == "chain32":
            wrong = sum(int(got[s]) != py32(3 + s, 5 + 2 * s, short) for s in range(20))
        else:
            wrong = sum(int(got[s]) != py32(3 + s, 5 + 2 * s, short) ^ py32(7 + s, 11 + 2 * s, short) for s in range(20))
        res[name] = {"wrong_of_20_against_python": int(wrong)}
        assert wrong == 0, name
    for name, dtype, per in (("chain64", cp.uint64, 1), ("chain32", cp.uint32, 1), ("chain32x2", cp.uint32, 2)):
        k = mod.get_function(name)
        out = cp.zeros(threads, dtype)
        args = (out, np.int32(threads), np.int32(steps))
        k(*gu.grid(threads, 256), args)
        cp.cuda.Device(0).synchronize()
        best = 1e9
        for _ in range(reps):
            t0 = time.perf_counter()
            k(*gu.grid(threads, 256), args)
            cp.cuda.Device(0).synchronize()
            best = min(best, time.perf_counter() - t0)
        res[name].update({"seconds": best, "products_a_second": per * threads * steps / best})
        print(f"61J  {name}: {threads:,} threads x {steps:,} steps in {best:.3f}s -> {res[name]['products_a_second']:.3e} products a second", flush=True)
    ratio = res["chain32"]["products_a_second"] / res["chain64"]["products_a_second"]
    pair = res["chain32x2"]["products_a_second"] / res["chain64"]["products_a_second"]
    res["products_31_bit_over_64_bit"] = ratio
    res["products_31_bit_in_pairs_over_64_bit"] = pair
    res["61J"] = "PASS" if max(ratio, pair) >= 2.2 else "FAIL"
    with open(PATH, "w") as fh:
        json.dump(res, fh, indent=2)
    print(f"61J  31-bit products a second / 64-bit products a second: {ratio:.2f} singly, {pair:.2f} in pairs; 2.2 is asked -> {res['61J']}", flush=True)


T32 = r'''
struct W32 { u32* p; size_t st; __device__ __forceinline__ u32& operator[](size_t j) const { return p[j * st]; } };
__device__ __forceinline__ u32 qsub(u32 a, u32 b) { return a >= b ? a - b : a + Q - b; }

template <int R> __device__ __forceinline__ void dif32(W32 x, int h, const u32* tw, bool square) {
    const int G = 1 << R;
    const int q = h >> (R - 1);
    for (int k = 0; k < NN; k += 2 * h)
        for (int j = 0; j < q; j++) {
            u32 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = G >> (r + 1);
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u32 u = a[lb + lj], v = a[lb + lj + H];
                        a[lb + lj] = qadd(u, v);
                        a[lb + lj + H] = qmul(qsub(u, v), tw[(j + lj * q) * step]);
                    }
            }
            if (square) for (int t = 0; t < G; t++) a[t] = qmul(a[t], a[t]);
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

template <int R> __device__ __forceinline__ void dit32(W32 x, int q, const u32* tw) {
    const int G = 1 << R;
    for (int k = 0; k < NN; k += G * q)
        for (int j = 0; j < q; j++) {
            u32 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = 1 << r;
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u32 u = a[lb + lj], v = qmul(a[lb + lj + H], tw[(j + lj * q) * step]);
                        a[lb + lj] = qadd(u, v);
                        a[lb + lj + H] = qsub(u, v);
                    }
            }
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// forward and inverse transform of `arrays` 64-bit work arrays (as a step of the roof does with two)
extern "C" __global__ void t64(u64* w, int arrays, int count, const u64* tw, const u64* twi) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    const u64 ninv = 0;
    for (int a = 0; a < arrays; a++) {
        W64 x; x.p = w + (size_t)a * NN * count + s; x.st = (size_t)count;
        FWD64
        INV64
    }
}

// the same for `arrays` 32-bit work arrays, each modulo the 31-bit prime; square = 1 squares every point in between
extern "C" __global__ void t32(u32* w, int arrays, int count, const u32* tw, const u32* twi, int square) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    for (int a = 0; a < arrays; a++) {
        W32 x; x.p = w + (size_t)a * NN * count + s; x.st = (size_t)count;
        if (square) { FWD32S } else { FWD32 }
        INV32
    }
}
'''


def transform(L=8192, count=8192, radix=5, reps=5):
    """61M: a whole forward-and-inverse transform, two 64-bit arrays against four 32-bit arrays (the same bits, the same memory)."""
    lg = L.bit_length() - 1
    g = 31                                                      # a generator of the nonzero numbers modulo Q
    assert all(pow(g, (Q - 1) // f, Q) != 1 for f in (2, 3, 5))
    R = (1 << 32) % Q
    sched = gn.schedule(lg, radix)

    def strings(dif, dit, last):
        fwd, h = [], L >> 1
        for i, r in enumerate(sched):
            extra = (", " + ("true" if (last and i == len(sched) - 1) else "false")) if dif == "dif32" else ", false, ninv"
            fwd.append(f"{dif}<{r}>(x, {h}, tw{extra});")
            h >>= r
        inv, q = [], 1
        for r in reversed(sched):
            inv.append(f"{dit}<{r}>(x, {q}, twi);")
            q <<= r
        return " ".join(fwd), " ".join(inv)

    f64, i64 = strings("dif", "dit", False)
    f32, i32 = strings("dif32", "dit32", False)
    f32s, _ = strings("dif32", "dit32", True)
    q_defs = KERNEL[len(gn.KERNEL.split("struct W64")[0]):].split('extern "C"')[0]         # qadd and qmul
    code = gn.KERNEL.split("// out (2*NL limbs)")[0] + q_defs + T32
    code = code.replace("FWD64", f64).replace("INV64", i64).replace("FWD32S", f32s).replace("FWD32", f32).replace("INV32", i32)
    mod = cp.RawModule(code=code, options=(f"-DLG={lg}", f"-DQ={Q}u", f"-DQNEG={QNEG}u"))
    k64, k32 = mod.get_function("t64"), mod.get_function("t32")
    tw, twi, _ = gn.tables(lg)
    om = pow(g, (Q - 1) // L, Q)
    omi = pow(om, Q - 2, Q)
    tw32 = cp.asarray(np.array([pow(om, i, Q) * R % Q for i in range(L // 2)], dtype=np.uint32))
    twi32 = cp.asarray(np.array([pow(omi, i, Q) * R % Q for i in range(L // 2)], dtype=np.uint32))
    res = {"L": L, "count": count, "stages_per_pass": radix}
    # exactness of the 32-bit transform: there and back gives L times the input; and a wrap-around square against Python
    rng = np.random.default_rng(614)
    x = rng.integers(0, Q, size=(L, 64), dtype=np.uint32)
    w = cp.asarray(x.copy())
    k32(*gu.grid(64, 64), (w, np.int32(1), np.int32(64), tw32, twi32, np.int32(0)))
    back = cp.asnumpy(w)
    wrong = int((back.astype(np.uint64) != x.astype(np.uint64) * L % Q).any(axis=0).sum())
    w = cp.asarray(x.copy())
    k32(*gu.grid(64, 64), (w, np.int32(1), np.int32(64), tw32, twi32, np.int32(1)))
    sq = cp.asnumpy(w)
    rinv = pow(R, -1, Q)
    wsq = 0
    for s in range(20):
        col = [int(v) for v in x[:, s]]
        conv = [0] * L
        for i in range(0, L, max(1, L // 64)):                  # 64 coefficients of each square, the full sum for each
            conv[i] = sum(col[j] * col[(i - j) % L] for j in range(L)) % Q
        wsq += any(int(sq[i, s]) != conv[i] * L * rinv % Q for i in range(0, L, max(1, L // 64)))
    res["exact"] = {"there_and_back_wrong_of_64": wrong, "squares_wrong_of_20": int(wsq)}
    assert wrong == 0 and wsq == 0, res["exact"]
    print(f"61M  32-bit transform: there and back {wrong} of 64 wrong; wrap-around squares {wsq} of 20 wrong", flush=True)
    w64 = cp.asarray(rng.integers(0, 1 << 62, size=(2 * L, count), dtype=np.uint64))
    w32 = cp.asarray(rng.integers(0, Q, size=(4 * L, count), dtype=np.uint32))
    for name, k, args in (("two_64_bit_arrays", k64, (w64, np.int32(2), np.int32(count), tw, twi)),
                          ("four_32_bit_arrays", k32, (w32, np.int32(4), np.int32(count), tw32, twi32, np.int32(0)))):
        k(*gu.grid(count, 128), args)
        cp.cuda.Device(0).synchronize()
        best = 1e9
        for _ in range(reps):
            t0 = time.perf_counter()
            k(*gu.grid(count, 128), args)
            cp.cuda.Device(0).synchronize()
            best = min(best, time.perf_counter() - t0)
        res[name] = best
        print(f"61M  {name}: {best * 1e3:.2f} ms for {count:,} candidates at length {L:,}", flush=True)
    ratio = res["four_32_bit_arrays"] / res["two_64_bit_arrays"]
    res["time_32_over_64"] = ratio
    res["61M"] = "PASS" if ratio <= 2 / 3 else "FAIL"
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d["transform"] = res
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)
    print(f"61M  time of the 32-bit transforms / time of the 64-bit ones: {ratio:.2f}; two thirds or less is asked -> {res['61M']}", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "transform":
        transform()
    else:
        main()
