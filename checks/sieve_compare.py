"""Round 14: what the Sieve of Eratosthenes adds to each of our formulas.

Every kept formula is run on the GPU with no sieve and with values that have a factor below
1,000 / 10,000 / 100,000 struck out first. Pass/fail criteria are fixed in TESTS.md.

  python checks/sieve_compare.py [SECONDS_PER_RUN]
"""
import json
import math
import os
import sys

import _paths
import primetool as pt
from gpu_factory import Factory, PolyFactory, bpsw
from gpu_under import Under

OUT = pt.OUT
BOUNDS = (0, 10 ** 3, 10 ** 4, 10 ** 5)


def best(path):
    with open(os.path.join(OUT, path)) as fh:
        rows = json.load(fh)["rows"]
    return max(rows, key=lambda r: r["richness_300000"])


def measure(make, seconds):
    out = []
    for bound in BOUNDS:
        f = make(bound)
        r = f.run(seconds)
        digits = len(str(f.value(max(1, f.n0 // 2))))
        hit = r["primes"] / max(r["tests"], 1)
        out.append({"sieve_to": bound, "digits": digits, "primes_per_1000_tests": 1000 * hit,
                    "richness_at_test": hit * digits * math.log(10), "primes_per_second": r["primes_per_second"],
                    "tests_per_second": r["tests_per_second"], "bpsw_failed": bpsw(r["sample"][:100])})
    return out


def main(seconds=3.0):
    with open(os.path.join(OUT, "woven_pursuit.json")) as fh:
        two = json.load(fh)["rows"][0]
    three, four = best("gpu_woven3.json"), best("gpu_woven4.json")
    a2d, _ = pt.quick_quadratic(97)
    todo = [("Roof formula", lambda b: Under(10, b)),
            ("2D formula", lambda b: Factory(a2d, b))]
    for label, r in (("Woven, two shapes", two), ("Woven, three shapes", three), ("Woven, four shapes", four)):
        coeffs = [int(c) for c in r["coefficients"]]
        todo.append((label, lambda b, c=coeffs: PolyFactory("woven", None, b, coeffs=c)))
    rows = []
    for label, make in todo:
        for m in measure(make, seconds):
            rows.append({"formula": label, **m})
            print(f"{label:<20} sieve to {m['sieve_to']:>7,}: {m['digits']:>3} digits, "
                  f"{m['primes_per_1000_tests']:6.1f} primes per 1000 tests, richness at test "
                  f"{m['richness_at_test']:5.2f}, {m['primes_per_second']:>12,.0f} primes/s", flush=True)
    # plain consecutive odd numbers with the same sieve (CPU; the hit rate does not depend on hardware)
    cost = pt.test_cost(97)
    r0 = pt.time_method(pt.RandomOdd(97, 2000), 2.0)
    plain = [(0, r0)]
    for b in BOUNDS[1:]:
        plain.append((b, pt.time_method(pt.StandardSieve(97, b, pt.width_for(2.0, cost, 1.123 / math.log(b))), 2.0)))
    for b, r in plain:
        hit = r["primes"] / max(r["tests"], 1)
        rows.append({"formula": "Plain odd numbers (CPU)", "sieve_to": b, "digits": 97,
                     "primes_per_1000_tests": 1000 * hit, "richness_at_test": hit * 97 * math.log(10),
                     "primes_per_second": None, "tests_per_second": None, "bpsw_failed": 0})
        print(f"{'Plain odd numbers':<20} sieve to {b:>7,}:  97 digits, {1000 * hit:6.1f} primes per 1000 tests, "
              f"richness at test {hit * 97 * math.log(10):5.2f}", flush=True)

    deep = {r["formula"]: r["richness_at_test"] for r in rows if r["sieve_to"] == 10 ** 5}
    none = {r["formula"]: r["richness_at_test"] for r in rows if r["sieve_to"] == 0}
    gain = {k: deep[k] / none[k] for k in deep}
    a_pass = all(abs(v / 20.5 - 1) <= 0.10 for v in deep.values())
    order = sorted(gain, key=gain.get)
    b_pass = order[0] == "Woven, four shapes" and order[-1] == "Plain odd numbers (CPU)"
    print("\nrichness at the test, no sieve -> sieve to 100,000 (gain):")
    for k in order:
        print(f"  {k:<26} {none[k]:5.2f} -> {deep[k]:5.2f}  ({gain[k]:.2f}x)")
    print(f"20A  all within 10% of 20.5 at 100,000  -> {'PASS' if a_pass else 'FAIL'}")
    print(f"20B  smallest gain for four woven shapes, largest for plain numbers  -> {'PASS' if b_pass else 'FAIL'}")
    with open(os.path.join(OUT, "sieve_compare.json"), "w") as fh:
        json.dump({"rows": rows, "gain": gain, "20A": bool(a_pass), "20B": bool(b_pass)}, fh, indent=2)


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 3.0)
