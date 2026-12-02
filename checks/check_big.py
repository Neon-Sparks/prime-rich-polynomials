"""Round 16, an extra check on test 23: did the GPU miss any primes at 5,010 and 10,019 digits?

gpu_big.py compared 200 verdicts with Python at each size, but so few of those were prime that a kernel
which missed some primes could have slipped through. Here every candidate of the 5,010-digit run, and the
first 1,024 of the 10,019-digit run, is tested again on the CPU with PARI (base-3 Fermat), and the set of
passes is compared with the primes the GPU reported (results/gpu_big.json).

  python checks/check_big.py
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import _paths
import gpu_big as gb
from gpu_under import cp, pt

sys.set_int_max_str_digits(0)


def pari_fermat3(args):
    b, c = args
    from cypari import pari
    return bool(pari(f"my(n = 2^{b} - {c}); Mod(3, n)^(n - 1) == 1"))


def main():
    saved = json.load(open(os.path.join(pt.OUT, "gpu_big.json")))
    out = []
    for nl, batch, upto in ((520, 8192, 8192), (1040, 4096, 1024)):
        f = gb.Big(nl, 10 ** 6)
        row = next(r for r in saved["rows"] if r["bits"] == f.b)
        assert str(f.a) == row["a"]
        ns = cp.asnumpy(gb.survivors(f, batch)).tolist()[:upto]
        cs = [k * k + k + f.a for k in ns]
        t0 = time.perf_counter()
        with Pool(10) as pool:
            ok = pool.map(pari_fermat3, [(f.b, c) for c in cs], chunksize=8)
        cpu = {str(c) for c, v in zip(cs, ok) if v}
        gpu = {c for c in row["prime_c_values"] if int(c) in set(cs)}
        res = {"digits": row["digits"], "candidates_rechecked": len(cs), "cpu_primes": len(cpu), "gpu_primes_in_range": len(gpu),
               "missed_by_gpu": len(cpu - gpu), "extra_on_gpu": len(gpu - cpu), "seconds": time.perf_counter() - t0}
        out.append(res)
        print(f"{row['digits']:,} digits: {len(cs):,} candidates re-tested with PARI in {res['seconds']:.0f}s: {len(cpu)} prime; "
              f"the GPU reported {len(gpu)} of them, missed {res['missed_by_gpu']}, reported {res['extra_on_gpu']} others", flush=True)
        with open(os.path.join(pt.OUT, "check_big.json"), "w") as fh:
            json.dump({"rows": out}, fh, indent=2)


def gmp_fermat3(args):
    import gmpy2
    b, c = args
    n = (gmpy2.mpz(1) << b) - c
    return bool(gmpy2.powmod(3, n - 1, n) == 1)


def full():
    """Test 57A (round 47): every one of the 4,096 candidates of the 10,019-digit run, not just the first 1,024, which held no primes."""
    saved = json.load(open(os.path.join(pt.OUT, "gpu_big.json")))
    f = gb.Big(1040, 10 ** 6)
    row = next(r for r in saved["rows"] if r["bits"] == f.b)
    assert str(f.a) == row["a"]
    ns = cp.asnumpy(gb.survivors(f, 4096)).tolist()
    del f
    cp.get_default_memory_pool().free_all_blocks()
    cs = [k * k + k + int(row["a"]) for k in ns]
    t0 = time.perf_counter()
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 10) as pool:      # fewer processes when the card is being timed at the same moment
        ok = pool.map(gmp_fermat3, [(row["bits"], c) for c in cs], chunksize=4)
    cpu = {str(c) for c, v in zip(cs, ok) if v}
    gpu = set(row["prime_c_values"])
    inside = {c for c in gpu if int(c) in set(cs)}
    good = cpu == gpu and len(inside) == len(gpu) and len(gpu) >= 1
    res = {"digits": row["digits"], "candidates_rechecked": len(cs), "cpu_primes": len(cpu), "gpu_primes": len(gpu), "gpu_primes_in_the_list": len(inside),
           "missed_by_gpu": len(cpu - gpu), "extra_on_gpu": len(gpu - cpu), "seconds": time.perf_counter() - t0, "57A": bool(good)}
    path = os.path.join(pt.OUT, "check_big.json")
    d = json.load(open(path)) if os.path.exists(path) else {"rows": []}
    d["full_10019"] = res
    with open(path, "w") as fh:
        json.dump(d, fh, indent=2)
    print(f"57A  {row['digits']:,} digits: all {len(cs):,} candidates re-tested with GMP in {res['seconds'] / 60:.0f} minutes: {len(cpu)} prime; the card reported "
          f"{len(gpu)}, missed {res['missed_by_gpu']}, reported {res['extra_on_gpu']} others -> {'PASS' if good else 'FAIL'}", flush=True)


if __name__ == "__main__":
    full() if len(sys.argv) > 1 and sys.argv[1] == "full" else main()
