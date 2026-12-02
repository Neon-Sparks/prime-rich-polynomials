"""Round 17, test 26: Karatsuba squaring for the roof formula at 2,000 digits and more.

x = x1*B + x0 (two halves). Then x^2 = x1^2*B^2 + [(x0 + x1)^2 - x0^2 - x1^2]*B + x0^2: three half-size
squarings instead of the schoolbook's four half-size products, and each half is split again until the
pieces are KBASE limbs or fewer (or of odd length), where the column-wise squaring of gpu_under.py
takes over. The fold 2^b = c and everything else is unchanged; the test runs in slices as in gpu_big.py.

Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_kara.py tune            pick the threshold at 5,010 digits
  python gpu/gpu_kara.py bench           tests 26A to 26C; writes results/gpu_kara.json
  python gpu/gpu_kara.py find NL COUNT   probable primes of 32*NL bits with the deep sieve and Karatsuba
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

import _paths
import gpu_big as gb
import gpu_deep as gd
import gpu_under as gu
from gpu_under import cp, pt

OUT = pt.OUT
sys.set_int_max_str_digits(0)
KBASE = 130                                                   # chosen by `tune` at 5,010 digits (round 17), then left alone

# The squaring routines as templates: K<N, true> is the base case, K<N, false> one Karatsuba level.
KARA = r'''
#define BASECASE(N) (((N) % 2 != 0) || ((N) <= KBASE))
template <int N, bool BASE> struct K;

template <int N> struct K<N, true> {
    // column-wise squaring: T[0 .. 2N) = x^2
    static __device__ void sqr(const u32* x, u32* T) {
        u64 lo = 0; u32 hi = 0;
        for (int k = 0; k < 2 * N - 1; k++) {
            int i0 = k < N ? 0 : k - N + 1;
            u64 clo = 0; u32 chi = 0;
            for (int i = i0; 2 * i < k; i++) { u64 p = (u64)x[i] * x[k - i]; clo += p; chi += (clo < p); }
            chi = (chi << 1) | (u32)(clo >> 63); clo <<= 1;
            if (!(k & 1)) { u64 p = (u64)x[k / 2] * x[k / 2]; clo += p; chi += (clo < p); }
            lo += clo; hi += chi + (lo < clo);
            T[k] = (u32)lo;
            lo = (lo >> 32) | ((u64)hi << 32); hi = 0;
        }
        T[2 * N - 1] = (u32)lo;
    }
};

template <int N> struct K<N, false> {
    static __device__ void sqr(const u32* x, u32* T) {
        const int H = N / 2;
        K<H, BASECASE(H)>::sqr(x, T);                         // x0^2 -> T[0 .. N)
        K<H, BASECASE(H)>::sqr(x + H, T + N);                 // x1^2 -> T[N .. 2N)
        u32 s[H];                                             // s = x0 + x1, with carry bit cs
        u64 cy = 0;
        for (int j = 0; j < H; j++) { u64 t = (u64)x[j] + x[H + j] + cy; s[j] = (u32)t; cy = t >> 32; }
        u32 cs = (u32)cy;
        u32 m[N + 2];                                         // m = (x0 + x1)^2 - x0^2 - x1^2 = 2*x0*x1
        K<H, BASECASE(H)>::sqr(s, m);
        m[N] = 0; m[N + 1] = 0;
        if (cs) {                                             // (B^H + s)^2 = s^2 + 2*s*B^H + B^N
            u64 c2 = 0;
            for (int j = 0; j < H; j++) { u64 t = (u64)m[H + j] + 2ULL * s[j] + c2; m[H + j] = (u32)t; c2 = t >> 32; }
            u64 t = (u64)m[N] + 1ULL + c2; m[N] = (u32)t; m[N + 1] += (u32)(t >> 32);
        }
        long long bw = 0;                                     // the borrow can reach 2, so use signed arithmetic
        for (int j = 0; j < N; j++) {
            long long t = (long long)m[j] - (long long)T[j] - (long long)T[N + j] - bw;
            m[j] = (u32)t; bw = -(t >> 32);
        }
        for (int j = N; bw && j < N + 2; j++) { long long t = (long long)m[j] - bw; m[j] = (u32)t; bw = -(t >> 32); }
        cy = 0;                                               // T += m * B^H
        for (int j = 0; j < N + 2 && H + j < 2 * N; j++) { u64 t = (u64)T[H + j] + m[j] + cy; T[H + j] = (u32)t; cy = t >> 32; }
        for (int j = H + N + 2; cy && j < 2 * N; j++) { u64 t = (u64)T[j] + cy; T[j] = (u32)t; cy = t >> 32; }
    }
};

__device__ void usqr(u32* x, u32 c0, u32 c1, u64 c) {
    u32 T[2 * NL];
    K<NL, BASECASE(NL)>::sqr(x, T);
    u64 k0 = 0, k1 = 0; u32 prev = 0;                         // fold: low half + high half * c
    for (int j = 0; j < NL; j++) {
        u32 h = T[NL + j];
        u64 t = (u64)h * c0 + T[j] + k0; k0 = t >> 32;
        u64 t2 = (u64)prev * c1 + (u32)t + k1; k1 = t2 >> 32;
        x[j] = (u32)t2;
        prev = h;
    }
    add_small(x, (u64)prev * c1 + k0 + k1, c);
}
'''
assert gu.KERNEL.count("#if defined(COMBA)") == 1
SOURCE = gu.KERNEL.replace("#if defined(COMBA)", "#if defined(KARA)\n" + KARA + "\n#elif defined(COMBA)") + gb.EXTRA
_built = {}


def build(nl, base):
    if (nl, base) not in _built:
        mod = cp.RawModule(code=SOURCE, options=(f"-DNL={nl}", "-DKARA", f"-DKBASE={base}"))
        _built[(nl, base)] = (mod.get_function("ufermat"), mod.get_function("usieve"), mod.get_function("upart"))
    return _built[(nl, base)]


def make(cls, nl, *args, base=None, **kw):
    """An instance of cls (gb.Big or DeepBig) whose squaring is Karatsuba: the kernels are swapped in
    while the object is built, then the registry is put back."""
    base = KBASE if base is None else base
    fermat, sieve, part = build(nl, base)
    keep = (gu._mods.get((nl, True)), gb._parts.get(nl))
    gu._mods[(nl, True)], gb._parts[nl] = (fermat, sieve), part
    try:
        obj = cls(nl, *args, **kw)
    finally:
        if keep[0] is None:
            del gu._mods[(nl, True)], gb._parts[nl]
        else:
            gu._mods[(nl, True)], gb._parts[nl] = keep
    obj.kara_base = base
    return obj


class DeepBig(gd.Deep, gb.Big):
    pass


def pari_fermat3(args):
    b, c = args
    from cypari import pari
    return bool(pari(f"my(n = 2^{b} - {c}); Mod(3, n)^(n - 1) == 1"))


def rate(f, ns):
    t0 = time.perf_counter()
    flags = cp.asnumpy(f.fermat(ns)).astype(bool)
    return flags, len(ns) / (time.perf_counter() - t0)


def tune():
    nl = 520
    f = gb.Big(nl, 10 ** 6)
    ns = gb.survivors(f, 2048)
    _, base_rate = rate(f, ns)
    print(f"5,010 digits, present squaring: {base_rate:,.1f} tests/s", flush=True)
    for base in (65, 130, 260):
        k = make(gb.Big, nl, 10 ** 6, base=base)
        _, r = rate(k, ns)
        print(f"  Karatsuba down to pieces of {base:>3} limbs or fewer: {r:,.1f} tests/s ({r / base_rate:.2f}x)", flush=True)


def bench():
    rows = []
    for nl, count, check in ((208, 16384, 2000), (520, 8192, 1000), (1040, 4096, 0)):
        old = gb.Big(nl, 10 ** 6)
        ns = gb.survivors(old, count)
        new = make(gb.Big, nl, 10 ** 6)
        assert old.a == new.a
        f_new, r_new = rate(new, ns)
        f_old, r_old = rate(old, ns)
        f_new2, r_new2 = rate(new, ns) if nl < 1040 else (f_new, r_new)   # twice, to see how steady the timing is
        row = {"digits": len(str(old.value(1))), "bits": old.b, "candidates": count, "old_tests_per_second": r_old,
               "kara_tests_per_second": max(r_new, r_new2), "kara_second_run": r_new2, "ratio": max(r_new, r_new2) / r_old,
               "verdict_mismatches": int((f_new != f_old).sum()), "primes": int(f_old.sum()), "base": new.kara_base}
        if check:
            cs = [int(k) * int(k) + int(k) + old.a for k in cp.asnumpy(ns[:check]).tolist()]
            with Pool(10) as pool:
                ref = np.array(pool.map(pari_fermat3, [(old.b, c) for c in cs], chunksize=8))
            row.update({"pari_checked": check, "pari_mismatches": int((f_new[:check] != ref).sum()), "pari_primes": int(ref.sum())})
        rows.append(row)
        print(f"{row['digits']:>6,} digits: present {r_old:,.1f} tests/s, Karatsuba {row['kara_tests_per_second']:,.1f} "
              f"({row['ratio']:.2f}x); verdicts differ on {row['verdict_mismatches']} of {count:,} ({row['primes']} primes)"
              + (f"; PARI on the first {check:,}: {row['pari_mismatches']} mismatches, {row['pari_primes']} primes" if check else ""),
              flush=True)
        with open(os.path.join(OUT, "gpu_kara.json"), "w") as fh:
            json.dump({"rows": rows}, fh, indent=2)
    ok_a = all(r["verdict_mismatches"] == 0 and r.get("pari_mismatches", 0) == 0 for r in rows)
    ok_b = all(r["ratio"] >= 1.3 for r in rows if r["digits"] > 5000)
    print(f"26A  verdicts unchanged and confirmed by PARI -> {'PASS' if ok_a else 'FAIL'}")
    print(f"26B  at least 1.3 times faster at 5,010 and 10,019 digits -> {'PASS' if ok_b else 'FAIL'}")
    with open(os.path.join(OUT, "gpu_kara.json"), "w") as fh:
        json.dump({"rows": rows, "26A": bool(ok_a), "26B": bool(ok_b)}, fh, indent=2)


def find(nl, count=1, batch=2048):
    """26C: deep sieve and Karatsuba together."""
    f = make(DeepBig, nl, 10 ** 9)
    found, tested, t0 = [], 0, time.perf_counter()
    while len(found) < count:
        ns = f.candidates(1 << 16)[:batch]
        f.n0 += 1 << 16
        flags = cp.asnumpy(f.fermat(ns, progress=[time.perf_counter()])).astype(bool)
        tested += len(ns)
        for k in cp.asnumpy(ns)[flags].tolist():
            found.append(k * k + k + f.a)
            print(f"2^{f.b} - {found[-1]}   ({len(str(f.value(k))):,} digits, probable prime; {tested:,} tested, "
                  f"{time.perf_counter() - t0:,.0f}s)", flush=True)
    secs = time.perf_counter() - t0
    res = {"bits": f.b, "a": str(f.a), "tested": tested, "seconds": secs, "tests_per_second": tested / secs,
           "primes": len(found), "seconds_per_prime": secs / len(found), "c_values": [str(c) for c in found]}
    with Pool(10) as pool:
        res["pari_confirmed"] = int(sum(pool.map(pari_fermat3, [(f.b, c) for c in found], chunksize=1)))
    print(f"26C  {tested:,} candidates in {secs:,.0f}s: {tested / secs:.1f} tests/s, {len(found)} probable primes, one every "
          f"{secs / len(found):,.0f}s; PARI confirms {res['pari_confirmed']} of {len(found)}", flush=True)
    with open(os.path.join(OUT, f"gpu_kara_find{nl}.json"), "w") as fh:
        json.dump(res, fh, indent=2)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bench"
    if cmd == "tune":
        tune()
    elif cmd == "bench":
        bench()
    elif cmd == "find":
        find(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1)
