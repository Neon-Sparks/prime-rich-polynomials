"""Round 22, test 31: tuning the large-number program (gpu_proven_big.py).

Short timing runs, no test is finished. One setting is changed at a time from the present values, then
the best of each are combined. Settings:
  batch   candidates tested at once
  kbase   Karatsuba stops splitting at pieces of this many limbs or fewer
  localn  pieces of this many limbs or fewer are squared in each thread's private memory
  tpb     GPU threads per block

  python gpu/tune_proven.py 3136            30,209 digits
  python gpu/tune_proven.py 10496           101,108 digits
Results are added to results/tune_proven.json.
"""
import json
import math
import os
import sys
import time

import _paths
import gpu_proven_big as pb
from gpu_under import cp, pt

OUT = pt.OUT
PATH = os.path.join(OUT, "tune_proven.json")


def measure(nl, batch, kbase, localn, tpb, warm=12.0, seconds=40.0):
    """Tests per second for one combination of settings, or None if the card refuses it (out of memory)."""
    pb.KBASE, pb.LOCALN, pb.TPB = kbase, localn, tpb
    try:
        f = pb.ProvenBig(nl)
        ms = f.next_batch(batch)
        f.test(ms, stop_after=warm)
        done, secs = f.test(ms, stop_after=seconds)
        rate = batch / (secs / done * f.b)
        bits = f.b
    except Exception as exc:                                   # noqa: BLE001 - report and carry on with the next setting
        print(f"    refused: {type(exc).__name__}: {str(exc)[:90]}", flush=True)
        rate, bits = None, 32 * nl
    finally:
        f = ms = None
        cp.get_default_memory_pool().free_all_blocks()
    return rate, bits


def describe(nl, batch, rate, bits):
    chance = 1.781 * math.log(10 ** 9) / (bits * math.log(2))  # one candidate, after the sieve to 10^9
    hours_batch = batch / rate / 3600
    p_batch = 1 - math.exp(-batch * chance)
    return {"hours_per_batch": hours_batch, "chance_batch_has_prime": p_batch,
            "expected_hours_per_prime": 1 / (chance * rate) / 3600, "expected_wait_for_first_prime_hours": hours_batch / p_batch}


def chain(nl):
    out = [nl]
    while out[-1] % 2 == 0:
        out.append(out[-1] // 2)
    return out


def main(nl):
    sizes = chain(nl)                                          # the piece sizes Karatsuba passes through
    base = {"batch": 4096, "kbase": 130, "localn": 1312, "tpb": 128}
    eff_k = max(x for x in sizes if x <= 130)                  # the piece size the present kbase actually stops at
    eff_l = max(x for x in sizes if x <= 1312)
    lower = lambda x: [y for y in sizes if y < x][:1]
    higher = lambda x: [y for y in sizes if y > x][-1:]
    options = {
        "batch": [8192, 16384] + ([32768] if nl < 5000 else []),
        "kbase": lower(eff_k) + higher(eff_k),
        "localn": lower(eff_l) + higher(eff_l),
        "tpb": [64, 256],
    }
    rows = []

    def run(label, cfg):
        t0 = time.perf_counter()
        rate, bits = measure(nl, cfg["batch"], cfg["kbase"], cfg["localn"], cfg["tpb"])
        row = {"limbs": nl, "label": label, **cfg, "tests_per_second": rate}
        if rate:
            row.update(describe(nl, cfg["batch"], rate, bits))
        rows.append(row)
        print(f"{label:<34} batch {cfg['batch']:>6}  kbase {cfg['kbase']:>4}  localn {cfg['localn']:>5}  tpb {cfg['tpb']:>3}  -> "
              + (f"{rate:.4f} tests/s; expected wait for the first prime {row['expected_wait_for_first_prime_hours']:.2f} h" if rate else "not possible")
              + f"   ({time.perf_counter() - t0:.0f}s)", flush=True)
        save(nl, rows)
        return rate or 0.0

    ref = run("present settings", dict(base))
    best = dict(base)
    for key, values in options.items():
        top = ref
        for v in values:
            cfg = dict(base)
            cfg[key] = v
            r = run(f"{key} = {v}", cfg)
            if r > top * 1.02:                                 # a change has to be worth at least 2% to be taken
                top, best[key] = r, v
    if best != base:
        combo = run("best of each, together", dict(best))
        if combo < ref:
            best = dict(base)
    # for a hunt, what counts is the wait for the first prime: try the neighbouring batch sizes with the best other settings
    cands = [r for r in rows if r["tests_per_second"]]
    win = min(cands, key=lambda r: r["expected_wait_for_first_prime_hours"])
    fast = max(cands, key=lambda r: r["tests_per_second"])
    print(f"fastest:           {fast['label']}: {fast['tests_per_second']:.4f} tests/s ({fast['tests_per_second'] / ref:.2f}x the present settings)")
    print(f"shortest wait:     {win['label']}: batch {win['batch']}, {win['expected_wait_for_first_prime_hours']:.2f} hours expected for the first prime "
          f"({win['hours_per_batch']:.2f} h per batch, {win['chance_batch_has_prime']:.0%} chance each)")
    save(nl, rows, {"reference": ref, "fastest": fast, "shortest_wait": win})


def save(nl, rows, summary=None):
    data = json.load(open(PATH)) if os.path.exists(PATH) else {}
    data[str(nl)] = {"rows": rows, **({"summary": summary} if summary else {})}
    with open(PATH, "w") as fh:
        json.dump(data, fh, indent=2)


def one(nl, batch, kbase, localn, tpb, seconds):
    """One combination in a process of its own (a clean GPU), timed for longer. The first pass showed that
    measurements taken one after another in the same process can disagree by a factor of two at 101,108 digits."""
    rate, bits = measure(nl, batch, kbase, localn, tpb, warm=20.0, seconds=seconds)
    row = {"limbs": nl, "batch": batch, "kbase": kbase, "localn": localn, "tpb": tpb, "seconds": seconds, "tests_per_second": rate}
    if rate:
        row.update(describe(nl, batch, rate, bits))
    print(f"clean run: {nl} limbs, batch {batch:>5}, kbase {kbase:>3}, localn {localn:>4}, tpb {tpb:>3} -> "
          + (f"{rate:.4f} tests/s; {row['hours_per_batch']:.2f} h per batch, {row['chance_batch_has_prime']:.0%} chance of a prime, "
             f"expected wait {row['expected_wait_for_first_prime_hours']:.1f} h" if rate else "not possible"), flush=True)
    data = json.load(open(PATH)) if os.path.exists(PATH) else {}
    data.setdefault("clean", []).append(row)
    with open(PATH, "w") as fh:
        json.dump(data, fh, indent=2)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "one":
        one(*(int(x) for x in sys.argv[2:7]), float(sys.argv[7]) if len(sys.argv) > 7 else 90.0)
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 3136)
