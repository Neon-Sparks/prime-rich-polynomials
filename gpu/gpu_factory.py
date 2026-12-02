"""Round 8: the 2D speed champion (formula + sieve) with sieve and primality test on the GPU.

Candidates are n^2 + n + A for n = 1, 2, 3, ...; A is built for the requested size so the formula
dodges small primes by construction. The GPU strikes out values hit by further primes and runs
a base-2 Fermat test (Montgomery arithmetic, up to 1,088 bits) on the survivors.
Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_factory.py selftest
  python gpu/gpu_factory.py bench [SECONDS]        19 to 300 digits, GPU against the one-core CPU champion
  python gpu/gpu_factory.py find DIGITS [COUNT]    print COUNT primes of DIGITS digits
"""
import json
import math
import os
import sys
import time
import warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore", message="CUDA path could not be detected")
import cupy as cp  # noqa: E402

import _paths  # noqa: E402
import primetool as pt  # noqa: E402
from tuples import FERMAT, limbs  # noqa: E402

OUT = pt.OUT
KERNELS = FERMAT + r'''
// Strike out n whose formula value is divisible by one of the listed primes (n = n0 + thread index).
extern "C" __global__ void qsieve(const u32* ps, const u32* n0p, const u32* r1, const u32* r2,
        int nsp, int n, unsigned char* alive) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    for (int k = 0; k < nsp; k++) {
        u32 a = (n0p[k] + (u32)s) % ps[k];
        if (a == r1[k] || a == r2[k]) { alive[s] = 0; return; }
    }
    alive[s] = 1;
}

// Fermat test of n^2 + n + A for each listed n.
extern "C" __global__ void qfermat(const u64* ns, const u32* cA, int n, unsigned char* pass) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    u64 m = ns[s];
    u64 lo = m * m, hi = __umul64hi(m, m);
    u64 lo2 = lo + m;
    if (lo2 < lo) hi++;
    u32 w[4] = {(u32)lo2, (u32)(lo2 >> 32), (u32)hi, (u32)(hi >> 32)};
    u32 v[NL];
    u64 c = 0;
    for (int l = 0; l < NL; l++) {
        u64 t = (u64)cA[l] + (l < 4 ? w[l] : 0u) + c;
        v[l] = (u32)t;
        c = t >> 32;
    }
    pass[s] = (unsigned char)fermat2(v);
}

// ---- any polynomial (3D, 4D, 5D formulas) ----
__device__ void mul64_add(u32* acc, u64 m, const u32* add) {        // acc = acc*m + add
    u32 m0 = (u32)m, m1 = (u32)(m >> 32);
    u32 lo[NL], hi[NL];
    u64 c = 0;
    for (int j = 0; j < NL; j++) { u64 s = (u64)acc[j] * m0 + c; lo[j] = (u32)s; c = s >> 32; }
    c = 0;
    hi[0] = 0;
    for (int j = 0; j + 1 < NL; j++) { u64 s = (u64)acc[j] * m1 + c; hi[j + 1] = (u32)s; c = s >> 32; }
    c = 0;
    for (int j = 0; j < NL; j++) { u64 s = (u64)lo[j] + hi[j] + add[j] + c; acc[j] = (u32)s; c = s >> 32; }
}

// Strike out n where the formula has a root mod one of the listed primes (R root slots per prime).
extern "C" __global__ void rsieve(const u32* ps, const u32* n0p, const u32* roots, int R,
        int nsp, int n, unsigned char* alive) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    for (int k = 0; k < nsp; k++) {
        u32 a = (n0p[k] + (u32)s) % ps[k];
        const u32* r = roots + (long long)k * R;
        for (int i = 0; i < R; i++) if (a == r[i]) { alive[s] = 0; return; }
    }
    alive[s] = 1;
}

// |f(n)| by Horner, positive and negative coefficients kept apart, then the Fermat test.
extern "C" __global__ void pfermat(const u64* ns, const u32* cpos, const u32* cneg, int deg, int n,
        unsigned char* pass) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= n) return;
    u64 m = ns[s];
    u32 P[NL], Q[NL];
    for (int l = 0; l < NL; l++) { P[l] = cpos[l]; Q[l] = cneg[l]; }
    for (int k = 1; k <= deg; k++) {
        mul64_add(P, m, cpos + k * NL);
        mul64_add(Q, m, cneg + k * NL);
    }
    if (geq(P, Q)) { sub(P, Q); pass[s] = (unsigned char)fermat2(P); }
    else { sub(Q, P); pass[s] = (unsigned char)fermat2(Q); }
}
'''
_mods = {}


def kernels(nl):
    if nl not in _mods:
        m = cp.RawModule(code=KERNELS, options=(f"-DNL={nl}",))
        _mods[nl] = {k: m.get_function(k) for k in ("qsieve", "qfermat", "rsieve", "pfermat")}
    return _mods[nl]


def grid(total, block=128):
    return ((int(total) + block - 1) // block,), (block,)


def safe_nl(nl):
    """NVIDIA's runtime compiler crashes on this source at exactly 11 limbs; 12 limbs holds the same numbers."""
    return 12 if nl == 11 else nl


class Factory:
    def __init__(self, a, bound=10 ** 4):
        self.a, self.bound = a, bound
        self.nl = safe_nl(max(4, -(-(max(a.bit_length(), 84) + 3) // 32)))
        assert self.nl <= 34, "numbers above 1,088 bits are not supported"
        self.k = kernels(self.nl)
        self.d_a = cp.asarray(limbs(a, self.nl))
        self.bits = a.bit_length()
        ps, r1, r2 = [], [], []
        if bound:
            pr = pt.PRIMES[(pt.PRIMES > 2) & (pt.PRIMES < bound)]
            for p, am in zip(pr.tolist(), pt.big_mod(a, pr).tolist()):
                r = pt.sqrt_mod(1 - 4 * am, p)
                if r is not None:
                    half = (p + 1) // 2
                    ps.append(p)
                    r1.append((-1 + r) * half % p)
                    r2.append((-1 - r) * half % p)
        self.ps = np.array(ps, np.uint64)
        self.d_ps = cp.asarray(self.ps.astype(np.uint32))
        self.d_r1, self.d_r2 = cp.asarray(np.array(r1, np.uint32)), cp.asarray(np.array(r2, np.uint32))
        self.batch = int(min(1 << 22, max(1 << 14, 8e9 / max(len(ps), 1))))
        self.chunk = 4096                                     # Fermat launch size, tuned as it runs
        self.n0 = 1

    def value(self, n):
        return n * n + n + self.a

    def fermat(self, ns):
        """GPU Fermat verdicts for an array of n (cupy uint64)."""
        out = cp.zeros(len(ns), cp.uint8)
        lo = 0
        while lo < len(ns):
            part = ns[lo:lo + self.chunk]
            t0 = time.perf_counter()
            self.launch_fermat(part, out[lo:lo + len(part)])
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            lo += len(part)
            if len(part) == self.chunk:                       # aim for about 0.3 s per launch
                self.chunk = int(min(1 << 22, max(1024, self.chunk * 0.3 / max(dt, 1e-4))))
        return out

    def launch_fermat(self, part, out):
        self.k["qfermat"](*grid(len(part)), (part, self.d_a, np.int32(len(part)), out))

    def launch_sieve(self, n0p, s, alive):
        self.k["qsieve"](*grid(s), (self.d_ps, n0p, self.d_r1, self.d_r2, np.int32(len(self.ps)), np.int32(s), alive))

    def step(self):
        """One batch of n: sieve, test, return (primes found as n values, candidates tested)."""
        s = self.batch
        if len(self.ps):
            alive = cp.empty(s, cp.uint8)
            n0p = cp.asarray((np.uint64(self.n0) % self.ps).astype(np.uint32))
            self.launch_sieve(n0p, s, alive)
            ns = cp.nonzero(alive)[0].astype(cp.uint64) + np.uint64(self.n0)
        else:
            ns = cp.arange(self.n0, self.n0 + s, dtype=cp.uint64)
        self.n0 += s
        flags = self.fermat(ns)
        return ns[flags == 1], len(ns)

    def run(self, seconds):
        t0 = time.perf_counter()
        primes = tests = 0
        sample = []
        while time.perf_counter() - t0 < seconds:
            hits, n = self.step()
            primes += len(hits)
            tests += n
            if len(sample) < 300:
                sample += [self.value(int(x)) for x in cp.asnumpy(hits[:300 - len(sample)]).tolist()]
        secs = time.perf_counter() - t0
        return {"primes": primes, "tests": tests, "seconds": secs, "primes_per_second": primes / secs,
                "tests_per_second": tests / secs, "bound": self.bound, "sample": sample}


N_MAX = 1 << 34      # largest n the polynomial kernels are sized for


def evaluate(coeffs, n):
    acc = 0
    for c in coeffs:
        acc = acc * n + c
    return acc


class PolyFactory(Factory):
    """The same pipeline for any one-parameter formula in families.FAMILIES (3D, 4D, 5D)."""

    def __init__(self, family, param, bound=10 ** 4, coeffs=None):
        from cypari import pari
        self.family, self.param, self.bound = family, param, bound
        self.coeffs = list(coeffs) if coeffs else pt.FAMILIES[family][1](param)   # highest power first
        self.deg = len(self.coeffs) - 1
        top = max(abs(evaluate([abs(c) for c in self.coeffs], N_MAX)), 1)
        self.nl = safe_nl(max(4, -(-(top.bit_length() + 3) // 32)))
        assert self.nl <= 34
        self.k = kernels(self.nl)
        self.d_pos = cp.asarray(np.concatenate([limbs(max(c, 0), self.nl) for c in self.coeffs]))
        self.d_neg = cp.asarray(np.concatenate([limbs(max(-c, 0), self.nl) for c in self.coeffs]))
        ps, roots = [], []
        if bound:
            if not _mods.get("pari_ready"):
                pari.allocatemem(10 ** 9, silent=True)
                _mods["pari_ready"] = True
            poly = " + ".join(f"({c})*x^{self.deg - i}" for i, c in enumerate(self.coeffs))
            found = pari(f"my(f={poly}, L=List()); forprime(p=2, {bound - 1}, my(r=polrootsmod(f,p)); "
                         f"if(#r, listput(L, concat([p], lift(r))))); Vec(L)")
            for item in found:
                vals = [int(x) for x in item]
                ps.append(vals[0])
                roots.append(vals[1:] + [0xFFFFFFFF] * (self.deg - len(vals) + 1))
        self.ps = np.array(ps, np.uint64)
        self.d_ps = cp.asarray(self.ps.astype(np.uint32))
        self.d_roots = cp.asarray(np.array(roots, np.uint32).reshape(-1))
        self.batch = int(min(1 << 22, max(1 << 14, 8e9 / max(len(ps) * self.deg / 2, 1))))
        self.chunk = 4096
        self.n0 = 1

    def value(self, n):
        return abs(evaluate(self.coeffs, n))

    def launch_fermat(self, part, out):
        self.k["pfermat"](*grid(len(part)), (part, self.d_pos, self.d_neg, np.int32(self.deg),
                                             np.int32(len(part)), out))

    def launch_sieve(self, n0p, s, alive):
        self.k["rsieve"](*grid(s), (self.d_ps, n0p, self.d_roots, np.int32(self.deg), np.int32(len(self.ps)),
                                    np.int32(s), alive))


BEST = {"3D Shanks cubic": 7719478819646615, "4D Washington quartic": 122090569277057,
        "5D Lehmer quintic": 288811946178199}


def selftest_poly(samples=20000):
    ok = True
    for family, param in BEST.items():
        f = PolyFactory(family, param, bound=0)
        got = cp.asnumpy(f.fermat(cp.arange(1, samples + 1, dtype=cp.uint64))).astype(bool)
        with Pool() as pool:
            ref = np.array(pool.map(py_fermat, [f.value(n) for n in range(1, samples + 1)], chunksize=500))
        bad = int((got != ref).sum())
        g, h = PolyFactory(family, param, bound=0), PolyFactory(family, param, bound=10 ** 4)
        g.batch = h.batch = 20000
        plain, _ = g.step()
        sieved, _ = h.step()
        same = cp.asnumpy(plain).tolist() == cp.asnumpy(sieved).tolist()
        r = PolyFactory(family, param, bound=10 ** 4).run(2)
        failed = bpsw(r["sample"])
        good = bad == 0 and same and failed == 0
        ok &= good
        print(f"[{family}] {32 * f.nl}-bit arithmetic: {samples - bad:,} of {samples:,} verdicts agree with Python "
              f"({int(ref.sum()):,} passed); sieved = unsieved: {same}; BPSW {len(r['sample']) - failed}/"
              f"{len(r['sample'])} -> {'ok' if good else 'MISMATCH'}", flush=True)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def tuned(make, bounds, seconds):
    best = None
    for bound in bounds:
        r = make(bound).run(2.5)
        if best is None or r["primes_per_second"] > best["primes_per_second"]:
            best = r
    f = make(best["bound"])
    r = f.run(seconds)
    r["digits"] = len(str(f.value(max(1, f.n0 // 2))))
    r["bpsw_failed"] = bpsw(r["sample"])
    return r


def bench_poly(seconds=8.0):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "benchmark.json")) as fh:
        cpu_cases = {c["dimension"]: c for c in json.load(fh)["cases"] if "(GPU)" in c["label"] and c["dimension"] > 2}
    rows = []
    for family, param in BEST.items():
        dim = pt.FAMILIES[family][0]
        r = tuned(lambda b: PolyFactory(family, param, b), (0, 10 ** 3, 10 ** 4, 10 ** 5), seconds)
        a, _ = pt.quick_quadratic(r["digits"])
        q = tuned(lambda b: Factory(a, b), (0, 10 ** 3, 10 ** 4, 10 ** 5), seconds)
        cpu = cpu_cases[dim]["rows"]
        cpu_own = max(x["primes_per_second"] for x in cpu if x["method"].startswith("Formula"))
        row = {"family": family, "dimension": dim, "digits": r["digits"],
               "gpu_primes_per_second": r["primes_per_second"], "gpu_tests_per_second": r["tests_per_second"],
               "gpu_sieve_to": r["bound"], "richness_at_test": r["primes"] / r["tests"] * math.log(10) * r["digits"],
               "cpu_own_formula": cpu_own, "vs_own_cpu": r["primes_per_second"] / cpu_own,
               "gpu_2d_same_digits": q["primes_per_second"], "gpu_2d_sieve_to": q["bound"],
               "vs_2d_gpu": r["primes_per_second"] / q["primes_per_second"],
               "bpsw_checked": len(r["sample"]), "bpsw_failed": r["bpsw_failed"] + q["bpsw_failed"]}
        rows.append(row)
        print(f"{family}: {r['digits']} digits, GPU {r['primes_per_second']:,.0f} primes/s (sieve to {r['bound']:,}, "
              f"{r['tests_per_second']:,.0f} tests/s) | own CPU version {cpu_own:,.0f} ({row['vs_own_cpu']:,.0f}x) | "
              f"2D on GPU at {r['digits']} digits {q['primes_per_second']:,.0f} ({row['vs_2d_gpu']:.2f}x) | "
              f"BPSW failures {row['bpsw_failed']}", flush=True)
    five = next(r for r in rows if r["dimension"] == 5)
    b_pass, c_pass = five["vs_own_cpu"] >= 100, five["vs_2d_gpu"] >= 1.0
    with open(os.path.join(OUT, "gpu_factory_poly.json"), "w") as fh:
        json.dump({"rows": rows, "14B": bool(b_pass), "14C": bool(c_pass)}, fh, indent=2)
    print(f"14B  5D on GPU at least 100x its CPU version: {five['vs_own_cpu']:,.0f}x  -> {'PASS' if b_pass else 'FAIL'}")
    print(f"14C  5D on GPU at least as fast as 2D on GPU at the same size: {five['vs_2d_gpu']:.2f}x  -> "
          f"{'PASS' if c_pass else 'FAIL'}")


def bench_woven(seconds=8.0):
    """Speed of the woven formulas on the GPU, against 2D on the GPU at the same size of prime."""
    with open(os.path.join(OUT, "woven_pursuit.json")) as fh:
        found = json.load(fh)["rows"]
    best = {}
    for r in found:                                   # richest formula for each number of shapes
        if r["shapes"] not in best or r["richness_300000"] > best[r["shapes"]]["richness_300000"]:
            best[r["shapes"]] = r
    rows = []
    for shapes, r in sorted(best.items()):
        coeffs = [int(c) for c in r["coefficients"]]
        g = PolyFactory("woven", None, bound=0, coeffs=coeffs)
        n = 20000
        got = cp.asnumpy(g.fermat(cp.arange(1, n + 1, dtype=cp.uint64))).astype(bool)
        bad = sum(bool(a) != py_fermat(g.value(i + 1)) for i, a in enumerate(got.tolist()))
        t = tuned(lambda b: PolyFactory("woven", None, b, coeffs=coeffs), (0, 10 ** 3, 10 ** 4, 10 ** 5), seconds)
        a, _ = pt.quick_quadratic(t["digits"])
        q = tuned(lambda b: Factory(a, b), (0, 10 ** 3, 10 ** 4, 10 ** 5), seconds)
        row = {"shapes": shapes, "dimension": r["dimension"], "constants": r["constants"], "digits": t["digits"],
               "gpu_primes_per_second": t["primes_per_second"], "gpu_tests_per_second": t["tests_per_second"],
               "gpu_sieve_to": t["bound"], "gpu_2d_same_digits": q["primes_per_second"],
               "vs_2d_gpu": t["primes_per_second"] / q["primes_per_second"], "verdict_mismatches": bad,
               "bpsw_failed": t["bpsw_failed"] + q["bpsw_failed"]}
        rows.append(row)
        print(f"{shapes} woven shapes ({r['dimension']}D): {t['digits']} digits, GPU {t['primes_per_second']:,.0f} primes/s "
              f"(sieve to {t['bound']:,}) | 2D on GPU at {t['digits']} digits {q['primes_per_second']:,.0f} "
              f"({row['vs_2d_gpu']:.2f}x) | GPU vs Python verdict mismatches {bad} of {n:,} | BPSW failures "
              f"{row['bpsw_failed']}", flush=True)
    with open(os.path.join(OUT, "gpu_factory_woven.json"), "w") as fh:
        json.dump({"rows": rows}, fh, indent=2)


def py_fermat(v):
    return pow(2, v - 1, v) == 1


def check_size(digits, samples=20000):
    a, _ = pt.quick_quadratic(digits)
    f = Factory(a, bound=0)
    ns = cp.arange(1, samples + 1, dtype=cp.uint64)
    got = cp.asnumpy(f.fermat(ns)).astype(bool)
    with Pool() as pool:
        ref = np.array(pool.map(py_fermat, [f.value(n) for n in range(1, samples + 1)], chunksize=200))
    bad = int((got != ref).sum())
    print(f"GPU Fermat test vs Python at {len(str(a))} digits ({32 * f.nl}-bit arithmetic): "
          f"{samples - bad:,} of {samples:,} verdicts agree ({int(ref.sum()):,} passed) -> "
          f"{'ok' if bad == 0 else 'MISMATCH'}", flush=True)
    return bad == 0


def bpsw(values):
    from cypari import pari
    return sum(not bool(pari(f"ispseudoprime({v})")) for v in values)


def selftest():
    ok = all([check_size(100), check_size(300)])
    for digits in (100, 300):
        a, _ = pt.quick_quadratic(digits)
        f = Factory(a, bound=10 ** 4)
        r = f.run(3)
        bad = bpsw(r["sample"])
        # the sieve must not throw away primes: compare with an unsieved run over the same n
        g = Factory(a, bound=0)
        f2 = Factory(a, bound=10 ** 4)
        g.batch = f2.batch = 20000
        hits_plain, _ = g.step()
        hits_sieved, _ = f2.step()
        same = cp.asnumpy(hits_plain).tolist() == cp.asnumpy(hits_sieved).tolist()
        ok &= bad == 0 and same
        print(f"{digits} digits: {len(r['sample'])} sampled primes, {len(r['sample']) - bad} pass PARI's BPSW; "
              f"sieved and unsieved runs find the same primes: {same}", flush=True)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def bench(seconds=8.0):
    os.makedirs(OUT, exist_ok=True)
    quad = pt.FAMILIES["2D quadratic"][1]
    rows = []
    for digits in (19, 31, 69, 100, 182, 300):
        a, top = pt.quick_quadratic(digits)
        cost = pt.test_cost(digits)
        budget = max(2.0, 6000 * cost)
        cpu_f = pt.time_method(pt.Formula("q", quad, a, bound=10 ** 6,
                                          width=pt.width_for(budget, cost, 0.45)), budget)
        cpu_s = pt.time_method(pt.StandardSieve(digits, 10 ** 6, pt.width_for(budget, cost, 1.123 / math.log(10 ** 6))), budget)
        best = None
        for bound in (0, 10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6):
            r = Factory(a, bound).run(2.5)
            if best is None or r["primes_per_second"] > best["primes_per_second"]:
                best = r
        r = Factory(a, best["bound"]).run(seconds)
        bad = bpsw(r["sample"])
        cpu = max(cpu_f["primes_per_second"], cpu_s["primes_per_second"])
        row = {"digits": digits, "dodges_to": top, "gpu_primes_per_second": r["primes_per_second"],
               "gpu_tests_per_second": r["tests_per_second"], "gpu_sieve_to": r["bound"],
               "gpu_primes": r["primes"], "cpu_formula_sieve": cpu_f["primes_per_second"],
               "cpu_standard_sieve": cpu_s["primes_per_second"], "ratio": r["primes_per_second"] / cpu,
               "bpsw_checked": len(r["sample"]), "bpsw_failed": bad}
        rows.append(row)
        print(f"{digits:>3} digits: GPU {r['primes_per_second']:>12,.0f} primes/s (sieve to {r['bound']:,}, "
              f"{r['tests_per_second']:,.0f} tests/s) | CPU formula+sieve {cpu_f['primes_per_second']:>9,.0f}, "
              f"standard {cpu_s['primes_per_second']:>9,.0f} | {row['ratio']:,.0f}x | BPSW "
              f"{len(r['sample']) - bad}/{len(r['sample'])}", flush=True)
    ok = all(r["ratio"] >= 10 and r["bpsw_failed"] == 0 for r in rows)
    with open(os.path.join(OUT, "gpu_factory.json"), "w") as f:
        json.dump({"rows": rows, "13B": bool(ok)}, f, indent=2)
    print(f"13B  at least 10 times the one-core CPU champion at every size  -> {'PASS' if ok else 'FAIL'}")


def find(digits, count=10):
    from cypari import pari
    a, top = pt.quick_quadratic(digits)
    f = Factory(a, bound=10 ** 4)
    t0, out = time.perf_counter(), []
    while len(out) < count:
        hits, _ = f.step()
        out += [f.value(int(x)) for x in cp.asnumpy(hits).tolist()]
    secs = time.perf_counter() - t0
    for v in out[:count]:
        assert bool(pari(f"ispseudoprime({v})"))
        print(v)
    print(f"{len(out):,} probable primes of {digits} digits in {secs:.2f}s (showing {count}; formula dodges primes to {top})")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["selftest"]:
        sys.exit(0 if selftest() else 1)
    elif args[:1] == ["bench"]:
        bench(float(args[1]) if len(args) > 1 else 8.0)
    elif args[:1] == ["selftest-poly"]:
        sys.exit(0 if selftest_poly() else 1)
    elif args[:1] == ["bench-poly"]:
        bench_poly(float(args[1]) if len(args) > 1 else 8.0)
    elif args[:1] == ["bench-woven"]:
        bench_woven(float(args[1]) if len(args) > 1 else 8.0)
    elif args[:1] == ["find"] and len(args) >= 2:
        find(int(args[1]), int(args[2]) if len(args) > 2 else 10)
    else:
        print(__doc__)
