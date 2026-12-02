"""Round 25: time PARI's general primality prover (ECPP, `primecert`) on roof-formula primes 2^b - c.

These primes have no special shape that a quick proof could use, so a proof needs a general method.
Pass/fail criteria are fixed in TESTS.md (round 25, tests 34A and 34B).

  python checks/ecpp_time.py one BITS       prove one roof prime of that many bits, check the certificate, record the time
  python checks/ecpp_time.py check BITS     re-check the certificate saved in results/ecpp_cert_BITS.json
  python checks/ecpp_time.py fit            fit time = constant * digits^k to the recorded times and extrapolate to 10,019 digits

Each size is run in a process of its own. Results: results/ecpp_time.json
"""
import json
import math
import os
import sys
import time

import cypari
import gmpy2
import _paths

HERE = _paths.ROOT
OUT = os.path.join(HERE, "results", "ecpp_time.json")
pari = cypari.pari


def roof_prime(bits):
    """A roof prime 2^bits - c with c = n^2 + n + a: a saved one where we have it, else the first found on the CPU."""
    if bits == 3328:
        t = json.load(open(os.path.join(HERE, "results", "gpu_under_titanic.json")))
        return int(t["sample_n2_plus_n_plus_a"][0]), "saved in gpu_under_titanic.json"
    if bits == 33280:
        t = json.load(open(os.path.join(HERE, "results", "gpu_kara_find1040.json")))
        return int(t["c_values"][0]), "saved in gpu_kara_find1040.json"
    a = 48018522322158057                                  # the constant of the 1,002-digit run; any odd a gives the same shape
    n = 1
    while True:
        c = n * n + n + a
        if gmpy2.is_prime((1 << bits) - c, 25):
            return c, f"first prime found on the CPU, n = {n}"
        n += 1


def load():
    return json.load(open(OUT)) if os.path.exists(OUT) else {"rows": []}


def save(d):
    with open(OUT, "w") as f:
        json.dump(d, f, indent=2)


def one(bits):
    c, source = roof_prime(bits)
    N = (1 << bits) - c
    digits = len(str(N))
    pari.allocatemem(4 * 10 ** 9)
    print(f"proving 2^{bits} - {c}  ({digits:,} digits; {source})", flush=True)
    t0 = time.perf_counter()
    cert = pari.primecert(N)
    secs = time.perf_counter() - t0
    t1 = time.perf_counter()
    valid = bool(pari.primecertisvalid(cert))
    check = time.perf_counter() - t1
    steps = len(cert)                                      # the certificate is a list of steps, each reducing to a smaller prime
    if bits >= 3328:                                       # keep the certificate, so that anyone can check the proof
        with open(os.path.join(HERE, "results", f"ecpp_cert_{bits}.json"), "w") as f:
            json.dump({"number": f"2^{bits} - {c}", "digits": digits, "made_by": "PARI/GP primecert (ECPP), version " + str(pari("version()")),
                       "how_to_check": "in PARI/GP: primecertisvalid(certificate) should give 1, and certificate[1][1] is the number",
                       "certificate": str(cert)}, f)
    row = {"bits": bits, "digits": digits, "c": str(c), "source": source, "seconds_proof": secs, "steps": steps,
           "certificate_valid": valid, "seconds_check": check, "threads": int(pari("default(nbthreads)"))}
    print(f"  proof {secs:.1f} s, {steps} steps; certificate valid: {valid} (checked in {check:.1f} s)", flush=True)
    d = load()
    d["rows"] = [r for r in d["rows"] if r["bits"] != bits] + [row]
    d["rows"].sort(key=lambda r: r["bits"])
    save(d)
    return row


def fit(target=10019):
    d = load()
    rows = [r for r in d["rows"] if r["certificate_valid"] and r["seconds_proof"] > 1]
    xs = [math.log(r["digits"]) for r in rows]
    ys = [math.log(r["seconds_proof"]) for r in rows]
    n = len(rows)
    mx, my = sum(xs) / n, sum(ys) / n
    k = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    c = math.exp(my - k * mx)
    last = rows[-1]
    k2 = math.log(rows[-1]["seconds_proof"] / rows[-2]["seconds_proof"]) / math.log(rows[-1]["digits"] / rows[-2]["digits"])
    est_fit = c * target ** k
    est_last = last["seconds_proof"] * (target / last["digits"]) ** k2
    est_quartic = last["seconds_proof"] * (target / last["digits"]) ** 4
    d["fit"] = {"exponent_all_points": k, "exponent_last_two": k2, "target_digits": target,
                "days_from_fit": est_fit / 86400, "days_from_last_two": est_last / 86400, "days_if_fourth_power_from_largest": est_quartic / 86400,
                "34A": all(r["certificate_valid"] for r in d["rows"]), "34B": max(est_fit, est_last) <= 7 * 86400}
    save(d)
    for r in d["rows"]:
        print(f"  {r['digits']:>6,} digits: {r['seconds_proof']:>10.1f} s, {r['steps']} steps, certificate valid {r['certificate_valid']}")
    print(f"growth: digits^{k:.2f} over all points, digits^{k2:.2f} between the last two")
    print(f"extrapolated to {target:,} digits: {est_fit / 86400:.1f} days (fit), {est_last / 86400:.1f} days (last two), {est_quartic / 86400:.1f} days (fourth power from the largest)")
    print("34A:", "PASS" if d["fit"]["34A"] else "FAIL", "  34B:", "PASS" if d["fit"]["34B"] else "FAIL")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "fit"
    if cmd == "one":
        one(int(sys.argv[2]))
    elif cmd == "check":                                   # re-check a saved certificate, and that it is for the number named
        d = json.load(open(os.path.join(HERE, "results", f"ecpp_cert_{int(sys.argv[2])}.json")))
        pari.allocatemem(4 * 10 ** 9)
        cert = pari(d["certificate"])
        bits, c = d["number"][2:].split(" - ")
        print(d["number"], "| certificate is for this number:", int(cert[0][0]) == (1 << int(bits)) - int(c), "| valid:", bool(pari.primecertisvalid(cert)))
    else:
        fit()
