"""Gather the results of rounds 55 and 56 into one file the paper and the public repository can read.

Round 55: the user's choices in the program (target -i, --start, --length, --default).
Round 56: a multiplier, N = |c z^L - i|^2.

Reads spiral_out/round55/, spiral_out/round56/ and writes results/spiral_choices.json. Nothing is computed here; every
number is copied from a file a test wrote.

  python tools/collect_choices.py
"""
import json
import os
import time

import _paths

HERE = _paths.ROOT
R55 = os.path.join(HERE, "spiral_out", "round55")
R56 = os.path.join(HERE, "spiral_out", "round56")


def load(*parts):
    path = os.path.join(*parts)
    return json.load(open(path)) if os.path.exists(path) else None


def hunt(h):
    """The part of a hunt's result file worth keeping: no candidate lists, no paths."""
    if h is None:
        return None
    primes = []
    for r in h.get("primes", []):
        c = r["certificate"]
        q = {k: c[k] for k in ("a", "b", "L", "x", "digits") if k in c}
        for k in ("c1", "c2", "c"):
            if k in c:
                q[k] = c[k]
        q.update(gmp_fermat_base_3=r.get("gmp_fermat_base_3"), proof=r.get("proof"), proof_seconds=r.get("proof_seconds"),
                 checker=r.get("checker"), checker_seconds=r.get("checker_seconds"))
        for k in ("witnesses_tried", "tried"):
            if k in r:
                q[k] = r[k]
        primes.append(q)
    keep = {k: h.get(k) for k in ("name", "digits", "sieve_to", "plan", "choices", "multiplier", "sieves", "tested", "test_seconds", "found_by_card",
                                 "unsettled_carries", "found", "proven", "proven_and_checked", "total_seconds", "started", "finished") if k in h}
    keep["primes"] = primes
    return keep


def main():
    t55 = load(R55, "tests.json") or {}
    t56 = load(R56, "tests.json") or {}
    out = {"written": time.strftime("%Y-%m-%d %H:%M:%S"),
           "what": "Rounds 55 and 56 of the laboratory record: the choices of the program spiral/ (tests 65A to 65D) and the multiplier, "
                   "N = |c z^L - i|^2 (tests 66A to 66G). Copied from the files the tests wrote.",
           "round55": {k: t55[k] for k in ("65A", "65B", "65C") if k in t55},
           "round56": {}}
    out["round55"]["hunts"] = {
        "target_minus_i": hunt(load(R55, "mirror", "hunt_12000digits_L2048_one_minus_i.json")),
        "start_301": hunt(load(R55, "start301", "hunt_12000digits_L2048_one_from301.json")),
        "length_1024": hunt(load(R55, "length1024", "hunt_12000digits_L1024_two.json")),
        "default": hunt(load(R55, "default", "hunt_12000digits_L2048_one.json")),
    }
    r = out["round56"]
    for k in ("66B", "66C", "66G", "speed_std", "speed_c", "66D_iii"):
        if k in t56:
            r[k] = t56[k]
    if "66A" in t56:
        a = dict(t56["66A"])
        a.pop("first", None)
        r["66A"] = a
    if "66D" in t56:
        d = t56["66D"]
        sq = {k: v for k, v in d.items() if k.startswith("i_")}
        vd = {k: v for k, v in d.items() if k.startswith("ii_")}
        r["66D"] = {"squaring_cases": len(sq), "squarings_wrong": sum(v["square"]["wrong"] + v["square_then_times_3"]["wrong"] for v in sq.values()),
                    "unsettled": sum(v["square"]["unsettled"] + v["square_then_times_3"]["unsettled"] for v in sq.values()),
                    "digits": [min(v["digits_of_N"] for v in sq.values()), max(v["digits_of_N"] for v in sq.values())] if sq else None,
                    "verdict_cases": {k: {"candidates": v["candidates"], "differ": v["differ"], "primes": v["primes"]} for k, v in vd.items()},
                    "pass_i_ii": d.get("pass_i_ii")}
    r["66E_hunt"] = hunt(load(R56, "hunt", "hunt_12000digits_L2048_one_c1_1.json"))
    st = load(R56, "selftest", "tests.json")
    if st:
        r["selftest_after_round56"] = {k: (v.get("pass") if isinstance(v, dict) else v) for k, v in st.items()}
    path = os.path.join(HERE, "results", "spiral_choices.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    missing = [k for k, v in out["round55"]["hunts"].items() if v is None] + ([] if r["66E_hunt"] else ["66E_hunt"])
    print(f"wrote {path} ({os.path.getsize(path):,} bytes); not there yet: {missing or 'nothing'}")


if __name__ == "__main__":
    main()
