"""The separate checker (checks/verify_spiral.gp) put to the test, and run on the saved certificates.

  python checks/check_certificates.py small      63A (i): the 300 primes' certificates accepted, 300 composites refused for x = 2..11
  python checks/check_certificates.py axes       63F (ii): on the axes and diagonals, accepted exactly when prime
  python checks/check_certificates.py saved [W]  63A (iii): every certificate in results/spiral_certificates.json, W at a time

The checker shares no code with the programs that find and prove the primes: it is PARI/GP, written from the
mathematical statement alone.  This file is only the harness around it.
"""
import json
import os
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "formulas"))

CERTS = os.path.join(ROOT, "results", "spiral_certificates.json")
OUT = os.path.join(ROOT, "results", "spiral_cert.json")


def record(key, value):
    d = json.load(open(OUT)) if os.path.exists(OUT) else {}
    d[key] = value
    with open(OUT, "w") as fh:
        json.dump(d, fh, indent=2)


def small():
    import spiral_cert as sc
    from verify_spiral_run import check
    primes, composites = sc.sample_39e()
    t0 = time.perf_counter()
    accepted, no_cert = 0, 0
    for a, b, L, N in primes:
        v, x, _ = sc.prove_gauss(a, b, L, N=N)
        if v != "PROVEN":
            no_cert += 1
            continue
        accepted += check(a, b, L, x, quiet=True)
    false_accepts = 0
    for a, b, L, N in composites:
        false_accepts += any(check(a, b, L, x, quiet=True) for x in range(2, 12))
    ok = accepted == 300 and false_accepts == 0
    record("checker_small", {"primes": 300, "certificates_made": 300 - no_cert, "accepted_by_checker": accepted, "composites": 300,
                             "composites_accepted_with_x_2_to_11": false_accepts, "seconds": time.perf_counter() - t0, "63A_i": bool(ok)})
    print(f"63A (i)   checker accepts {accepted} of 300 certificates; composites accepted: {false_accepts} of 300 "
          f"({time.perf_counter() - t0:.0f}s) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def axes(top=2000):
    """63F (ii): on the axes and diagonals the checker must accept exactly the primes (its N - 1 branch)."""
    import gmpy2
    import spiral_lab as sl
    from verify_spiral_run import check
    t0 = time.perf_counter()
    primes = composites = disagree = 0
    examples = []
    for L in (4, 8, 16):
        for a in range(2, top + 1, 2):
            for z in ((a, 0), (a, a)):
                truth = bool(gmpy2.is_prime(sl.spiral(z[0], z[1], L), 25))
                got = check(z[0], z[1], L, 2, quiet=True)
                primes += truth
                composites += not truth
                if got != truth:
                    disagree += 1
                    examples.append((z[0], z[1], L, truth))
    ok = disagree == 0 and primes > 0
    record("checker_axes", {"L": [4, 8, 16], "even_a_up_to": top, "primes": primes, "composites": composites, "disagreements": disagree,
                            "examples": examples[:5], "seconds": time.perf_counter() - t0, "63F_ii": bool(ok)})
    print(f"63F (ii)  axes and diagonals: {primes} primes and {composites} composites; checker disagrees with GMP on {disagree} "
          f"({time.perf_counter() - t0:.0f}s) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def _job(c):
    from verify_spiral_run import check
    t0 = time.perf_counter()
    ok = check(c["a"], c["b"], c["L"], c["x"], quiet=True)
    return c["a"], c["b"], c["L"], c["x"], c["digits"], bool(ok), time.perf_counter() - t0


def saved(workers=4, only_unchecked=True):
    d = json.load(open(CERTS))
    todo = [c for c in d["certificates"] if not (only_unchecked and c.get("checker") == "ACCEPTED")]
    if not todo:
        print("every saved certificate has already been accepted by the checker")
        return True
    all_ok = True
    with Pool(min(workers, len(todo))) as pool:
        for a, b, L, x, digits, ok, secs in pool.imap_unordered(_job, todo):
            print(f"z = {a} + {b}i, L = {L} ({digits:,} digits), x = {x}: {'ACCEPTED' if ok else 'REJECTED'} by the checker in {secs:.0f}s", flush=True)
            all_ok &= ok
            d = json.load(open(CERTS))
            for c in d["certificates"]:
                if (c["a"], c["b"], c["L"], c["x"]) == (a, b, L, x):
                    c["checker"] = "ACCEPTED" if ok else "REJECTED"
                    c["checker_accepted"] = bool(ok)
                    c["checker_seconds"] = round(secs, 1)
            with open(CERTS, "w") as fh:
                json.dump(d, fh, indent=2)
    print(f"saved certificates: {'all accepted' if all_ok else 'NOT all accepted'}", flush=True)
    return all_ok


def add(path):
    """Add the proven primes of a hunt's result file (gpu/gpu_spiral_deep.py) to the saved certificates."""
    res = json.load(open(path))
    d = json.load(open(CERTS))
    have = {(c["a"], c["b"], c["L"]) for c in d["certificates"]}
    added = 0
    for p in res["primes"]:
        key = (p["a"], p["b"], res["L"])
        if p.get("curve_proof") == "PROVEN" and key not in have:
            d["certificates"].append({"a": p["a"], "b": p["b"], "L": res["L"], "x": p["witness_x"], "digits": p["digits"], "form": p["form"],
                                      "proved_by": "formulas/spiral_cert.py prove_gauss", "proof_seconds": round(p["proof_seconds"], 1),
                                      "found_in": os.path.basename(path)})
            added += 1
    d["certificates"].sort(key=lambda c: -c["digits"])
    with open(CERTS, "w") as fh:
        json.dump(d, fh, indent=2)
    print(f"{added} certificates added from {os.path.basename(path)}; {len(d['certificates'])} on record", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "small"
    if cmd == "small":
        small()
    elif cmd == "axes":
        axes()
    elif cmd == "add":
        add(sys.argv[2])
    elif cmd == "saved":
        saved(workers=int(sys.argv[2]) if len(sys.argv) > 2 else 4)
