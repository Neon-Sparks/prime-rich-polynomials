"""Round 24: the large proven roof (gpu_proven_big.py) with the transform squaring of gpu_ntt.py.

Only the squaring is replaced. The fold below 2^b, the sliced test, the checkpoints, the sieves and the
CPU proofs are those of gpu_proven_big.py, unchanged.

Pass/fail criteria are fixed in TESTS.md (round 24, test 33C).

  python gpu/gpu_proven_ntt.py selftest                    33C: same verdicts as the present program; the same ten primes
  python gpu/gpu_proven_ntt.py rate NL [BATCH] [SECONDS]   tests per second, without finishing a test
  python gpu/gpu_proven_ntt.py hunt [NL] [COUNT] [MINUTES] [BATCH]
        a hunt on the candidates sieved to 10^13 (results/sieved_NL.npz); results in results/gpu_proven_bigNL_ntt.json
"""
import json
import math
import os
import sys
import time

import numpy as np

import _paths
import gpu_ntt as gn
import gpu_proven_big as pb
import gpu_trillion as gt
from gpu_under import cp, pt

OUT = pt.OUT
RADIX = 5                    # transform stages per pass (32 values in registers); the best in test 33B


def source(nl, radix):
    code, opts = gn.source(nl, radix)
    device = code.split('extern "C"')[0]                       # the device functions only
    device = "\n".join(line for line in device.splitlines() if not line.startswith("typedef"))
    k = pb.KERNEL
    for a, b in (
        ("// x = x*x mod N, kept below 2^b.", device + "\n// x = x*x mod N, kept below 2^b."),
        ("__device__ void psqr(V x, u64 n, V w) {", "__device__ void psqr(V x, u64 n, V w, W64 xw, const u64* tw, const u64* twi, u64 ninv) {"),
        ("K<NL, LEAF(NL)>::sqr(x, T, h + NL);", "ntt_square(x.p, xw, T.p, x.st, tw, twi, ninv);"),
        ("int hi, int lo, unsigned char* pass) {", "int hi, int lo, unsigned char* pass, u64* work64, const u64* tw, const u64* twi, u64 ninv) {"),
        ("V w; w.p = work + s; w.st = (size_t)count;", "V w; w.p = work + s; w.st = (size_t)count;\n    W64 xw; xw.p = work64 + s; xw.st = (size_t)count;"),
        ("psqr(x, n, w);", "psqr(x, n, w, xw, tw, twi, ninv);"),
    ):
        assert k.count(a) == 1, a
        k = k.replace(a, b)
    return k, tuple(o for o in opts if not o.startswith("-DNL="))


class ProvenNTT(pb.ProvenBig):
    def __init__(self, nl, radix=None, **kw):
        self.radix = radix or RADIX
        super().__init__(nl, **kw)

    def make_kernels(self, nl):
        code, opts = source(nl, self.radix)
        self.lg = gn.params(nl)[0]
        self.tw, self.twi, self.ninv = gn.tables(self.lg)
        mod = cp.RawModule(code=code, options=(f"-DNL={nl}", f"-DHL={(nl + 1) // 2}", f"-DKBASE={pb.KBASE}", f"-DLOCALN={pb.LOCALN}",
                                               f"-DWS={pb.work_size(nl)}") + opts)
        return tuple(mod.get_function(k) for k in ("ppart", "proots", "pstrike"))

    def work_limbs(self):
        return 3 * self.nl + 16                                # T (2NL+8) and h (NL); the transform has its own 64-bit work space

    def extra_args(self, n):
        self.work64 = None
        cp.get_default_memory_pool().free_all_blocks()
        self.work64 = cp.empty((1 << self.lg, n), cp.uint64)
        return (self.work64, self.tw, self.twi, np.uint64(self.ninv))


class Fast(gt.Sieved, ProvenNTT):
    """Candidates sieved to 10^13 and the transform squaring together."""


def measure(nl, batch, seconds=90.0, radix=None, warm=20.0):
    f = ProvenNTT(nl, radix)
    ms = f.next_batch(batch)
    f.test(ms, stop_after=warm)
    done, secs = f.test(ms, stop_after=seconds)
    per = secs / done
    return batch / (per * f.b), per, f.b


def rate(nl, batch=8192, seconds=90.0, radix=None):
    tests, per, bits = measure(nl, batch, seconds, radix)
    digits = int(bits * math.log10(2)) + 1
    row = {"limbs": nl, "digits": digits, "batch": batch, "stages_per_pass": radix or RADIX, "seconds_per_squaring_step": per, "tests_per_second": tests}
    for depth in (10 ** 9, 10 ** 13):
        chance = 1.781 * math.log(depth) / (bits * math.log(2))
        row[f"expected_hours_per_prime_sieved_to_1e{len(str(depth)) - 1}"] = 1 / (chance * tests) / 3600
    row["hours_per_batch"] = batch / tests / 3600
    print(f"rate  {digits:,} digits, {batch:,} at once, {radix or RADIX} stages a pass: {per * 1e3:.1f} ms per squaring step -> {tests:.4f} tests/s; "
          f"a batch takes {row['hours_per_batch']:.2f} h; expected hours per prime {row['expected_hours_per_prime_sieved_to_1e9']:.2f} (sieve to 10^9), "
          f"{row['expected_hours_per_prime_sieved_to_1e13']:.2f} (sieve to 10^13, its own time not counted)", flush=True)
    path = os.path.join(OUT, "gpu_proven_ntt_rate.json")
    rows = json.load(open(path))["rows"] if os.path.exists(path) else []
    rows = [r for r in rows if (r["limbs"], r["batch"], r["stages_per_pass"]) != (nl, batch, radix or RADIX)] + [row]
    with open(path, "w") as fh:
        json.dump({"rows": rows}, fh, indent=2)
    return row


def selftest():
    ok = True
    # (i) the same verdicts as the present program on 2,000 sieved candidates of 2,004 digits
    old = pb.ProvenBig(208)
    ms = old.next_batch(2000)
    a = cp.asnumpy(old.test(ms)).astype(bool)
    new = ProvenNTT(208)
    b = cp.asnumpy(new.test(ms)).astype(bool)
    diff = int((a != b).sum())
    good = diff == 0 and a.sum() > 0
    ok &= good
    print(f"33C  2,004 digits: 2,000 candidates, {int(a.sum())} primes by the present program, {int(b.sum())} by the new one, {diff} verdicts differ -> {'PASS' if good else 'FAIL'}", flush=True)
    # (ii) the same ten primes among the first 4,096 candidates of 10,019 digits sieved to 10^13
    want = sorted(int(p["m"]) for p in json.load(open(os.path.join(OUT, "gpu_proven_big1040_sieved.json")))["primes"])
    f = Fast(1040)
    ms = f.next_batch(4096)
    t0 = time.perf_counter()
    flags = cp.asnumpy(f.test(ms)).astype(bool)
    secs = time.perf_counter() - t0
    got = sorted(cp.asnumpy(ms)[flags].tolist())
    good = got == want
    ok &= good
    print(f"33C  10,019 digits: 4,096 sieved candidates in {secs:.0f}s ({4096 / secs:.1f} tests/s); primes found {len(got)}, the same as the present program's {len(want)}: {good} "
          f"-> {'PASS' if good else 'FAIL'}", flush=True)
    print("selftest:", "PASS" if ok else "FAIL")
    return ok


def hunt(nl=1040, count=10 ** 6, minutes=0.0, batch=None):
    pb.hunt(nl, count, minutes if minutes > 0 else 0.01, batch, make=Fast, tag="_ntt")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    arg = lambda i, d, t=int: t(sys.argv[i]) if len(sys.argv) > i else d
    if cmd == "selftest":
        selftest()
    elif cmd == "rate":
        rate(arg(2, 10496), arg(3, 8192), arg(4, 90.0, float), arg(5, None))
    elif cmd == "hunt":
        hunt(arg(2, 1040), arg(3, 10 ** 6), arg(4, 0.0, float), arg(5, None))
