"""Round 18: a fair race against the processor (test 27), and repeat timings.

CPU side: GMP (gmpy2) doing the same base-3 Fermat test on 12 processes. It is handed the candidates
the GPU's deep sieve produced, so only the testing is compared. GPU side: the roof formula as it stands
(gpu_deep.py; with Karatsuba squaring from gpu_kara.py at 5,010 digits).

  python cpu_race.py race       test 27; writes results/cpu_race.json
  python cpu_race.py repeat     five runs of each headline timing; writes results/repeat_timings.json
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
sys.set_int_max_str_digits(0)


def gmp_chunk(args):
    """Base-3 Fermat test with GMP for N = 2^b - (n^2 + n + a), for each n in the chunk."""
    import gmpy2
    b, a, ns = args
    top = gmpy2.mpz(1) << b
    three = gmpy2.mpz(3)
    out = bytearray(len(ns))
    for i, n in enumerate(ns):
        v = top - (n * n + n + a)
        out[i] = gmpy2.powmod(three, v - 1, v) == 1
    return bytes(out)


def race():
    import gpu_big as gb
    import gpu_deep as gd
    import gpu_kara as gk
    from gpu_under import cp
    rows = []
    # (limbs, how many candidates the GPU tests, how many of them the CPU re-tests)
    for nl, gpu_count, cpu_count in ((8, 24_000_000, 3_000_000), (32, 3_000_000, 120_000), (104, 60_000, 8_000), (520, 4096, 240)):
        f = gk.make(gk.DeepBig, nl, 10 ** 9) if nl >= 208 else gd.DeepUnder(nl, 10 ** 9)
        parts, got = [], 0
        while got < gpu_count:
            ns = f.candidates(f.block)
            f.n0 += f.block
            parts.append(ns)
            got += len(ns)
        ns = cp.concatenate(parts)[:gpu_count]
        f.fermat(ns[:max(1024, gpu_count // 50)])                 # warm up: compile, settle the launch size
        cp.cuda.Device(0).synchronize()
        t0 = time.perf_counter()
        flags = cp.asnumpy(f.fermat(ns)).astype(bool)
        gpu_rate = len(ns) / (time.perf_counter() - t0)
        sub = cp.asnumpy(ns[:cpu_count]).tolist()
        chunk = max(1, cpu_count // 240)
        jobs = [(f.b, f.a, sub[i:i + chunk]) for i in range(0, cpu_count, chunk)]
        with Pool(12) as pool:
            pool.map(gmp_chunk, [(f.b, f.a, sub[:12])] * 12)      # start the processes before the clock
            t0 = time.perf_counter()
            res = pool.map(gmp_chunk, jobs, chunksize=1)
            cpu_secs = time.perf_counter() - t0
        ref = np.frombuffer(b"".join(res), np.uint8).astype(bool)
        row = {"digits": len(str(f.value(1))), "gpu_tested": len(ns), "gpu_tests_per_second": gpu_rate,
               "cpu_tested": cpu_count, "cpu_seconds": cpu_secs, "cpu_tests_per_second": cpu_count / cpu_secs,
               "ratio": gpu_rate / (cpu_count / cpu_secs), "verdict_mismatches": int((flags[:cpu_count] != ref).sum()),
               "primes_among_checked": int(ref.sum())}
        rows.append(row)
        print(f"{row['digits']:>6,} digits: GPU {gpu_rate:>14,.1f} tests/s | GMP on 12 processes {row['cpu_tests_per_second']:>12,.1f} tests/s | "
              f"GPU is {row['ratio']:.1f}x | verdicts differ on {row['verdict_mismatches']} of {cpu_count:,} ({row['primes_among_checked']} primes)",
              flush=True)
        with open(os.path.join(OUT, "cpu_race.json"), "w") as fh:
            json.dump({"rows": rows}, fh, indent=2)
    ok_a = all(r["verdict_mismatches"] == 0 for r in rows)
    ok_b = next(r for r in rows if r["digits"] == 309)["ratio"] >= 20
    print(f"27A  same verdicts -> {'PASS' if ok_a else 'FAIL'}")
    print(f"27B  GPU at least 20 times faster than 12 CPU threads at 309 digits -> {'PASS' if ok_b else 'FAIL'}")
    with open(os.path.join(OUT, "cpu_race.json"), "w") as fh:
        json.dump({"rows": rows, "27A": bool(ok_a), "27B": bool(ok_b)}, fh, indent=2)


def repeat(runs=5):
    import gpu_big as gb
    import gpu_deep as gd
    import gpu_kara as gk
    rows = []
    for nl, depth in ((8, 10 ** 8), (32, 10 ** 9), (104, 10 ** 9)):
        vals = [gd.DeepUnder(nl, depth).run(10, pace=1.0) for _ in range(runs)]
        rates = [v["primes_per_second"] for v in vals]
        rows.append({"what": "roof formula with deep sieve, probable primes per second", "digits": vals[0]["digits"], "runs": rates})
        print(f"{vals[0]['digits']:>6,} digits, primes/s: " + ", ".join(f"{r:,.1f}" for r in rates), flush=True)
    old = gb.Big(520, 10 ** 6)
    ns = gb.survivors(old, 2048)
    k = gk.make(gb.Big, 520, 10 ** 6)
    rates = [gk.rate(k, ns)[1] for _ in range(runs)]
    rows.append({"what": "Karatsuba squaring, tests per second (2,048 candidates)", "digits": 5010, "runs": rates})
    print(" 5,010 digits, tests/s: " + ", ".join(f"{r:,.1f}" for r in rates), flush=True)
    for r in rows:
        r.update({"mean": float(np.mean(r["runs"])), "low": min(r["runs"]), "high": max(r["runs"]),
                  "spread_percent": 100 * (max(r["runs"]) - min(r["runs"])) / float(np.mean(r["runs"]))})
        print(f"  {r['digits']:>6,} digits: mean {r['mean']:,.1f}, low {r['low']:,.1f}, high {r['high']:,.1f}, spread {r['spread_percent']:.1f}%")
    with open(os.path.join(OUT, "repeat_timings.json"), "w") as fh:
        json.dump({"rows": rows}, fh, indent=2)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "race"
    race() if cmd == "race" else repeat()
