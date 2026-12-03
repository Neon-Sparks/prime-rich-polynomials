"""Test 64E: the package `spiral/` against the programs it replaces, tests a second, the same candidates, 8,192 at once.

Each of the four measurements is run in a fresh process with the card otherwise idle:
  python tools/bench_package.py old1     gpu_spiral2.Spiral2, one word a digit, L = 4,096
  python tools/bench_package.py new1     spiral.arith.OneWord, the same candidates
  python tools/bench_package.py old2     gpu_spiral_wide.Wide, two words a digit, L = 4,096, a^2 + b^2 near 3.5 x 10^8
  python tools/bench_package.py new2     spiral.arith.TwoWord, the same candidates
  python tools/bench_package.py verdict  the two ratios against the pass mark (no more than 3% slower)
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "gpu"), os.path.join(HERE, "formulas")]
OUT = os.path.join(HERE, "results", "bench_package.json")
L, BATCH, SECONDS = 4096, 8192, 90.0


def record(key, value):
    d = json.load(open(OUT)) if os.path.exists(OUT) else {}
    d[key] = value
    with open(OUT, "w") as fh:
        json.dump(d, fh, indent=2)


def candidates(which):
    if which.endswith("1"):
        z = np.load(os.path.join(HERE, "results", f"spiral_sieved_{L}.npz"))
        return z["a"][:BATCH], z["b"][:BATCH]
    a0 = math.isqrt(350000000)
    pts = [(a, b) for b in range(1, 121) for a in range(a0, a0 + 400) if (a - b) % 2 == 0 and a != b]
    pts = pts[:BATCH]
    return np.array([p[0] for p in pts], np.int64), np.array([p[1] for p in pts], np.int64)


def measure(which):
    za, zb = candidates(which)
    if which == "old1":
        import gpu_spiral2 as g2
        f = g2.Spiral2(L)
    elif which == "old2":
        import gpu_spiral_wide as gw
        f = gw.Wide(L)
    else:
        from spiral.arith import OneWord, TwoWord
        f = (OneWord if which == "new1" else TwoWord)(L)
    f.test(za, zb, stop_after=20.0)
    done, secs, bits = f.test(za, zb, stop_after=SECONDS)
    tests = len(za) / (secs / done * bits)
    row = {"program": which, "L": L, "batch": int(len(za)), "bits": int(bits), "digits": int(bits * math.log10(2)) + 1,
           "squarings_timed": int(done), "seconds": secs, "tests_per_second": tests}
    record(which, row)
    print(f"64E  {which}: L = {L}, {row['digits']:,} digits, {len(za):,} at once: {tests:.3f} tests/s", flush=True)


def verdict():
    d = json.load(open(OUT))
    r1 = d["new1"]["tests_per_second"] / d["old1"]["tests_per_second"]
    r2 = d["new2"]["tests_per_second"] / d["old2"]["tests_per_second"]
    ok = r1 >= 0.97 and r2 >= 0.97
    record("64E", {"one_word_new_over_old": r1, "two_word_new_over_old": r2, "pass_mark": 0.97, "pass": bool(ok)})
    print(f"64E  one word: package {d['new1']['tests_per_second']:.3f} against {d['old1']['tests_per_second']:.3f} tests/s ({r1:.3f}); "
          f"two words: {d['new2']['tests_per_second']:.3f} against {d['old2']['tests_per_second']:.3f} ({r2:.3f}) -> {'PASS' if ok else 'FAIL'}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1]
    verdict() if cmd == "verdict" else measure(cmd)
