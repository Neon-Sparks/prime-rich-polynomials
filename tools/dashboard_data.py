"""Collect every result file into four small tables for the results dashboard.

Reads results/*.json written by the test programs and writes results/dashboard/*.json,
each as {rows, meta}. Run after any test:  python tools/dashboard_data.py
"""
import json
import os
import _paths

HERE = _paths.ROOT
RES = os.path.join(HERE, "results")
OUT = os.path.join(RES, "dashboard")


def load(name):
    with open(os.path.join(RES, name)) as f:
        return json.load(f)


def save(name, rows, inputs):
    with open(__file__, encoding="utf-8") as f:
        code = f.read()
    meta = [{"label": "dashboard_data.py", "value": code, "type": "code", "lang": "python"},
            {"label": "Input", "value": inputs}]
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, indent=1)
    print(name, len(rows), "rows")


def ladder():
    fam, six = load("families_summary.json"), load("sixd_summary.json")
    dodge = {2: "1 in 2", 3: "2 in 3", 4: "3 in 4", 5: "4 in 5", 6: "5 in 6"}
    stuck = {"4D Gras quartic": "never dodges 2", "6D Gras sextic": "never dodges 3"}
    rows = []
    for name, r in fam.items():
        b = r["best"]
        rows.append({"shape": name, "dimension": r["dimension"], "dodges_each_prime": dodge[r["dimension"]],
                     "richness": round(b["richness"], 3), "pattern_score": round(b["score"], 3),
                     "primes_in_30000": b["primes"], "value_digits": b["digits"],
                     "stuck": stuck.get(name, "")})
    b = six["8B"]["best"]
    rows.append({"shape": "6D (2D x 3D combined)", "dimension": 6, "dodges_each_prime": "5 in 6",
                 "richness": round(b["richness"], 3), "pattern_score": round(b["score"], 3),
                 "primes_in_30000": b["primes"], "value_digits": b["digits"], "stuck": ""})
    rows.sort(key=lambda r: (r["dimension"], r["stuck"] != ""))
    save("ladder.json", rows, "families_summary.json, sixd_summary.json")


def formulas():
    rows = [{"formula": "Euler's n²+n+41 (1772)", "dimension": 2, "value_digits": 3,
             "richness": 6.640, "status": "published"},
            {"formula": "Published 2D record (2003)", "dimension": 2, "value_digits": 72,
             "richness": 11.315, "status": "published"},
            {"formula": "Ours, 2D 19-digit", "dimension": 2, "value_digits": 19,
             "richness": 10.883, "status": "certified"}]
    for name, key in (("gpu_forced131_seed0.json", "Ours, 2D 69-digit"),
                      ("gpu_forced401_seed0.json", "Ours, 2D 182-digit")):
        c = load(name)["candidates"][0]
        rows.append({"formula": key, "dimension": 2, "value_digits": c["digits"],
                     "richness": round(2 * c["C_1e8"], 3), "status": "numerical"})
    for fam, digits in ((3, 21), (4, 47), (5, 62)):
        c = load(f"gpu_family{fam}.json")["candidates"][0]
        rows.append({"formula": f"Ours, {fam}D", "dimension": fam, "value_digits": digits,
                     "richness": round(c["richness_1e8"], 3), "status": "numerical"})
    best = {}
    for r in load("woven_pursuit.json")["rows"]:
        if r["shapes"] not in best or r["richness_300000"] > best[r["shapes"]]["richness_300000"]:
            best[r["shapes"]] = r
    for r in best.values():
        rows.append({"formula": f"Ours, woven {r['dimension']}D", "dimension": r["dimension"], "woven": "yes",
                     "value_digits": (r["digits_at_1"] + r["digits_at_30000"]) // 2,
                     "richness": round(r["richness_300000"], 3), "status": "numerical"})
    for shapes in (2, 3, 4):            # the same formula with its last constant searched by the GPU
        r = max(load(f"gpu_woven{shapes}.json")["rows"], key=lambda x: x["richness_300000"])
        rows.append({"formula": f"Ours, woven {r['dimension']}D by GPU", "dimension": r["dimension"], "woven": "yes",
                     "value_digits": (r["digits_at_1"] + r["digits_at_30000"]) // 2,
                     "richness": round(r["richness_300000"], 3), "status": "numerical"})
    # round 15: richness recomputed from class numbers (certify_woven.py) replaces the counted value
    cert = {r["label"]: r["C_class_number"] for r in load("certify_woven.json")["rows"]}
    which = {"Ours, woven 4D": "two shapes, 14-18 digits", "Ours, woven 4D by GPU": "two shapes, 27 digits",
             "Ours, woven 8D by GPU": "three shapes, 68 digits", "Ours, woven 16D by GPU": "four shapes, 111 digits"}
    for r in rows:
        if r["formula"] in which:
            r["richness"] = round(cert[which[r["formula"]]], 3)
            r["status"] = "certified"
    for r in rows:                      # colour group on the chart: 2D, 3D, 4D, 5D, woven
        r["group"] = 4 if r.get("woven") else r["dimension"] - 2
    save("formulas.json", rows, "woven_pursuit.json, gpu_forced131_seed0.json, gpu_forced401_seed0.json, gpu_family3/4/5.json; "
         "published values from Jacobson & Williams 2003; value_digits for 3D-5D is the middle of the "
         "range of the formula's first 30,000 values")


def speed():
    rows = []
    for c in load("benchmark.json")["cases"]:
        std = max(r["primes_per_second"] for r in c["rows"] if r["method"].startswith("Standard"))
        for r in c["rows"]:
            m = r["method"]
            group = ("Standard sieve" if m.startswith("Standard") else
                     "Formula + sieve" if m.startswith("Formula +") else m)
            rows.append({"case": c["label"].split(" built")[0], "dimension": c["dimension"],
                         "digits": c["digits"], "method": m, "group": group,
                         "primes_per_second": round(r["primes_per_second"], 2),
                         "primes_per_1000_tests": round(r["primes_per_1000_tests"], 2),
                         "effective_richness": round(r["richness"], 2),
                         "speed_vs_standard": round(r["primes_per_second"] / std, 3)})
    save("speed.json", rows, "benchmark.json (primetool.py bench)")


def tests():
    big = load("gpu_big.json") if os.path.exists(os.path.join(RES, "gpu_big.json")) else {}
    R23A = None if "23A" not in big else "pass" if big["23A"] else "fail"
    R23C = None if "23C" not in big else "pass" if big["23C"] else "fail"
    t = [("1A", 1, "Do pattern-rich rows of k·2^n−1 hold more primes?", "pass", "pass"),
         ("1B", 1, "Does that give more primes per full test?", "fail", "fail"),
         ("1C", 1, "Does a row's first half predict its second half?", "pass", "pass"),
         ("2A", 1, "Does the pattern score predict real primes for quadratics?", "pass", "pass"),
         ("2B", 1, "Can we beat Euler's formula?", "pass", "pass"),
         ("2C", 1, "Is the CPU search a record?", "fail", "fail"),
         ("3A", 2, "Is the GPU search correct?", "pass", "pass"),
         ("3B", 2, "Is it at least 1000 times faster than round 1?", "pass", "pass"),
         ("3C", 2, "Does it beat the 19-digit published formula?", "fail", "pass"),
         ("4A", 3, "Is the forced-prime mode correct?", "pass", "pass"),
         ("4B", 3, "Beat the published record at 70 digits or fewer?", "pass", "pass"),
         ("5A", 4, "Does the pattern score work for cubics (3D)?", "pass", "pass"),
         ("5B", 4, "Does 3D beat 2D at the same search size?", "pass", "pass"),
         ("6A", 5, "Do the 3D to 6D formulas behave as expected?", "pass", "pass"),
         ("6B", 5, "Does richness rise from 2D to 3D to 4D?", "pass", "pass"),
         ("6C", 5, "Does it keep rising through 5D and the standard 6D shape?", "pass", "fail"),
         ("7A", 5, "Is the GPU correct for 3D, 4D and 5D?", "pass", "pass"),
         ("7B", 5, "Does a GPU 3D or 4D formula beat our best small 2D one?", "pass", "pass"),
         ("8A", 6, "Do the 6D formula's roots multiply exactly?", "pass", "fail"),
         ("8B", 6, "Does the combined 6D shape beat 5D?", "pass", "pass"),
         ("9A", 6, "Is every formula at least 4 times faster than random?", "pass", "pass"),
         ("9B", 6, "Is any formula method 20% faster than the standard sieve?", "fail", "fail"),
         ("10A", 6, "Is the prime walk different from chance?", "pass", "pass"),
         ("10B", 6, "Does the prime walk predict the next prime's turn?", "fail", "fail"),
         ("11A", 7, "Is the GPU constellation search correct?", "pass", "pass"),
         ("11B", 7, "Is it 10 times faster than a CPU sieve with CPU testing?", "pass", "fail"),
         ("12A", 7, "Is our own GPU primality test correct?", "pass", "pass"),
         ("12B", 7, "Is the all-GPU constellation search 10 times faster than a CPU sieve?", "pass", "pass"),
         ("13A", 8, "Is the GPU prime finder correct up to 300 digits?", "pass", "pass"),
         ("13B", 8, "Is it 10 times faster than the one-core CPU champion at every size?", "pass", "pass"),
         ("14A", 9, "Are the 3D, 4D and 5D GPU prime finders correct?", "pass", "pass"),
         ("14B", 9, "Is 5D on the GPU 100 times faster than its CPU version?", "pass", "pass"),
         ("14C", 9, "Does 5D beat 2D on the GPU at the same size?", "fail", "fail"),
         ("15A", 10, "Does the scoring hold up for the woven formula?", "pass", "pass"),
         ("15B", 10, "Do two woven shapes beat the best published-family 4D formula?", "pass", "pass"),
         ("15C", 10, "Are three woven shapes richer than anything we had at that size?", "pass", "pass"),
         ("15D", 10, "Do four woven shapes beat our richest formula (12.80)?", "pass", "pass"),
         ("16A", 11, "Does the scoring hold up for the GPU-searched woven formula?", "pass", "pass"),
         ("16B", 11, "Does the GPU search beat the CPU search for the woven constants?", "pass", "pass"),
         ("17A", 11, "Is the GPU mirror test correct (no prime missed, no composite passed)?", "pass", "pass"),
         ("17B", 11, "Is the mirror method faster than 2D on the GPU at every size?", "pass", "fail"),
         ("18A", 12, "Is the roof formula's GPU test correct?", "pass", "pass"),
         ("18B", 12, "Is the roof formula 1.5 times faster than 2D at every size from 100 digits?", "pass", "fail"),
         ("19A", 13, "Does a much larger GPU search improve the three-shape woven formula?", "pass", "pass"),
         ("19B", 13, "Does a four-shape woven formula chosen by the GPU beat three shapes?", "pass", "pass"),
         ("19C", 13, "Do score and measured richness agree for both?", "pass", "pass"),
         ("20A", 14, "Does a deep sieve bring every formula to the same richness?", "pass", "pass"),
         ("20B", 14, "Does the sieve add least to the richest formula?", "pass", "pass"),
         ("21A", 15, "Does our class-number method reproduce the two confirmed woven values?", "pass", "pass"),
         ("21B", 15, "Do class numbers confirm the newest woven values within 0.5%?", "pass", "pass"),
         ("22A", 15, "Is the roof formula correct at 1,002 digits, with 50 primes proved?", "pass", "pass"),
         ("22C", 15, "Does the squaring shortcut add 15% at 309 digits?", "unsure", "fail"),
         ("23A", 16, "Are the roof program and the FFT squaring correct at 2,004 to 10,019 digits?", "pass", R23A),
         ("23C", 16, "Is FFT squaring faster than schoolbook at 10,019 digits?", "fail", R23C),
         ("24A", 16, "Is the proven roof correct, with sampled primes confirmed by PARI?", "pass", "pass"),
         ("24B", 16, "Are proven primes at least 0.8 as fast as probable ones?", "pass", "fail"),
         ("25A", 17, "Is the deep sieve (to a billion) correct, losing no primes?", "pass", "pass"),
         ("25B", 17, "Is the deep sieve 1.3 times faster at 309 and 1,002 digits?", "pass", "pass"),
         ("26A", 17, "Does Karatsuba squaring give identical verdicts?", "pass", "pass"),
         ("26B", 17, "Is Karatsuba 1.3 times faster at 5,010 and 10,019 digits?", "pass", "pass"),
         ("27A", 18, "Do GMP on the CPU and the GPU give the same verdicts?", "pass", "pass"),
         ("27B", 18, "Is the GPU 20 times faster than GMP on 12 threads at 309 digits?", "pass", "pass"),
         ("28A", 19, "Is the ERH bound implemented correctly?", "pass", "pass"),
         ("28B", 19, "Is the 69-digit 2D formula above the published record under ERH?", "pass", "pass"),
         ("29A", 20, "Is the large proven-roof program correct?", "pass", "pass"),
         ("29B", 20, "A proven prime of 10,019 digits within 30 minutes?", "pass", "pass"),
         ("30A", 21, "Is the rebuilt program (shared memory, checkpoints) correct?", "pass", "pass"),
         ("30B", 21, "A proven prime of 30,209 digits within 60 minutes?", "pass", "fail"),
         ("31A", 22, "Is the tuned large-number program still correct?", "pass", "pass"),
         ("31B", 22, "Does tuning give 1.3 times the speed at 101,108 digits?", "pass", "pass"),
         ("32A", 23, "Does the deeper sieve make exactly the known number of primes?", "pass", "pass"),
         ("32B", 23, "Are its striking positions right?", "pass", "pass"),
         ("32C", 23, "Does it strike only composites and keep the known primes?", "pass", "pass"),
         ("32D", 23, "Does a sieve to a trillion remove a quarter of the candidates?", "pass", "pass"),
         ("32E", 23, "15% fewer hours per prime at 101,108 digits, sieve time included?", "pass", "pass"),
         ("32F", 23, "Is a sieve to ten trillion better still at 101,108 digits?", "pass", "pass"),
         ("32G", 23, "Do the sieved candidates give more proven primes in a batch?", "pass", "pass"),
         ("33A", 24, "Is the transform squaring exact?", "pass", "pass"),
         ("33B", 24, "Does it take at most two thirds of the present step at 101,108 digits?", "unsure", "pass"),
         ("33C", 24, "Wired in: same verdicts and 1.3 times the speed at 101,108 digits?", "unsure", "pass"),
         ("34A", 25, "Does PARI's ECPP prove roof primes, with certificates that check?", "unsure", "pass"),
         ("34B", 25, "Is a 10,019-digit ECPP proof extrapolated to at most 7 days on one thread?", "fail", "fail"),
         ("35A", 26, "Roof formula with transform squaring correct, and round 17's nine primes among the first 4,096?", "pass", "fail"),
         ("35A′", 26, "Same verdicts as round 17's program on the same 4,096 candidates, nine pass, finds confirmed?", "pass", "pass"),
         ("35B", 26, "At least 2.5 tests a second at 30,209 digits?", "pass", "pass"),
         ("35C", 26, "Is the sieve stage from 10^9 to 10^12 right?", "pass", "pass"),
         ("35D", 26, "A roof prime of 30,209 digits confirmed by GMP and BPSW?", "pass", "pass"),
         ("36A", 27, "Spiral formula: does every small prime factor obey the factor law?", "pass", "pass"),
         ("36B", 27, "100 times the primes of a^16 + 1 at 0.8 of its richness or better?", "pass", "pass"),
         ("36C", 27, "Is (a^2 + b^2)^L always one of the four curve point counts?", "pass", "pass"),
         ("36D", 27, "First proof step: 300 primes proven, no composite?", "pass", "fail"),
         ("36D′", 27, "Corrected proof step within 40 curves?", "pass", "fail"),
         ("36D″", 27, "The same with up to 400 curves?", "fail", "fail"),
         ("36D‴", 27, "Curve proof off the axis, classical proof on it: all 300, no composite?", "pass", "pass"),
         ("36E", 27, "Complex-base arithmetic exact, capacity at least 2^16.3, one-word transform exact?", "pass", "pass"),
         ("37A", 28, "Does the wheel prime maker make exactly the same primes?", "pass", "pass"),
         ("37B", 28, "Is it at least 1.5 times faster from 10^9 to 10^11?", "pass", "pass"),
         ("37C", 28, "Does the roof formula's deeper sieve strike the same candidates with it?", "pass", "pass"),
         ("38A", 29, "Are the curve point counts the norms of the neighbours, on all nine grids?", "pass", "pass"),
         ("38B", 29, "Does the factor law hold on all nine grids?", "pass", "pass"),
         ("38C", 29, "All primes proven and no composite, on all nine grids?", "pass", "fail"),
         ("38C′", 29, "The same on the eight other grids?", "pass", "pass"),
         ("39A", 30, "Spiral formula on the GPU: arithmetic exact and verdicts equal GMP's?", "pass", "pass"),
         ("39B", 30, "At least 1.3 times the roof formula's tests per second at about 24,000 digits?", "pass", "fail"),
         ("39C", 30, "Is the spiral sieve right at L = 4,096?", "pass", "pass"),
         ("39D", 30, "Proven primes of about 24,000 digits from one batch?", "pass", "pass"),
         ("39E", 30, "Division-free proof: all 300 primes, no composite?", "pass", "pass"),
         ("39F", 30, "The plain curve always right, proofs need no search?", "pass", None),
         ("40A", 31, "Is the spiral sieve right at L = 8,192?", "pass", "pass"),
         ("40B", 31, "A proven prime of at least 44,000 digits?", "pass", None)]
    rows = [{"test": i, "round": r, "question": q, "predicted": p, "result": res,
             "prediction_right": "n/a" if p == "unsure" else "yes" if p == res else "no"}
            for i, r, q, p, res in t if res is not None]
    save("tests.json", rows, "TESTS.md (results copied by hand)")


def gpu():
    rows = [{"digits": r["digits"], "formula": "2D", "gpu_primes_per_second": round(r["gpu_primes_per_second"]),
             "gpu_tests_per_second": round(r["gpu_tests_per_second"]),
             "cpu_one_core": round(max(r["cpu_formula_sieve"], r["cpu_standard_sieve"])),
             "times_faster": round(r["ratio"]), "gpu_sieve_to": r["gpu_sieve_to"]}
            for r in load("gpu_factory.json")["rows"]]
    rows += [{"digits": r["digits"], "formula": f"{r['dimension']}D",
              "gpu_primes_per_second": round(r["gpu_primes_per_second"]),
              "gpu_tests_per_second": round(r["gpu_tests_per_second"]),
              "cpu_one_core": round(r["cpu_own_formula"]), "times_faster": round(r["vs_own_cpu"]),
              "gpu_sieve_to": r["gpu_sieve_to"]} for r in load("gpu_factory_poly.json")["rows"]]
    rows.sort(key=lambda r: r["digits"])
    save("gpu.json", rows, "gpu_factory.json and gpu_factory_poly.json (gpu_factory.py bench, bench-poly)")


def sieve():
    names = {0: "No sieve", 1000: "Sieve to 1,000", 10000: "Sieve to 10,000", 100000: "Sieve to 100,000"}
    rows = [{"formula": r["formula"], "sieve": names[r["sieve_to"]], "step": list(names).index(r["sieve_to"]),
             "digits": r["digits"], "primes_per_1000_tests": round(r["primes_per_1000_tests"], 1),
             "richness_at_test": round(r["richness_at_test"], 2),
             "primes_per_second": None if r["primes_per_second"] is None else round(r["primes_per_second"])}
            for r in load("sieve_compare.json")["rows"]]
    save("sieve.json", rows, "sieve_compare.json (sieve_compare.py)")


def catalogue():
    def woven(path, pick=None):
        rows = load(path)["rows"]
        return rows[pick] if pick is not None else max(rows, key=lambda r: r["richness_300000"])
    w2, w3, w4 = woven("woven_pursuit.json", 0), woven("gpu_woven3.json"), woven("gpu_woven4.json")
    fam = {r["dimension"]: r for r in (load(f"gpu_family{d}.json")["candidates"][0] | {"dimension": d} for d in (3, 4, 5))}
    under = {r["digits"]: r for r in load("gpu_under.json")["rows"]}

    def consts(r):
        return ", ".join(f"{a:,}" for a in r["constants"])

    rows = [
        {"formula": "Euler's formula (1772)", "written_out": "n² + n + 41", "richness": 6.64,
         "known_for": "The classic. Our reference point", "status": "Reference", "whose": "Published"},
        {"formula": "2D formula", "written_out": "n² + n + A, with A built for the size wanted. Certified example: "
         "A = 7,973,353,767,905,339,111", "richness": 10.883,
         "known_for": "Any exact size. Our only fully certified value", "status": "Keeping (fallback)",
         "whose": "Euler's shape; our constants and GPU code"},
        {"formula": "3D formula", "written_out": "n³ − a·n² − (a+3)·n − 1, a = "
         f"{fam[3]['a']:,}", "richness": round(fam[3]["richness_1e8"], 3),
         "known_for": "Ties 2D for speed on the GPU", "status": "Beaten by the woven formula",
         "whose": "Published family (Shanks); our parameter"},
        {"formula": "4D formula", "written_out": "n⁴ − t²n³ − (t³+2t²+4t+2)n² − t²n + 1, t = "
         f"{fam[4]['a']:,}", "richness": round(fam[4]["richness_1e8"], 3),
         "known_for": "13% faster than 2D at 60 digits", "status": "Beaten by the woven formula",
         "whose": "Published family (Washington); our parameter"},
        {"formula": "5D formula", "written_out": f"Lehmer's degree-5 formula with a = {fam[5]['a']:,}",
         "richness": round(fam[5]["richness_1e8"], 3), "known_for": "Was our richest until the woven formula",
         "status": "Beaten by the woven formula", "whose": "Published family (Lehmer); our parameter"},
        {"formula": "Mirror method", "written_out": "N = k·2^m − 1, tested by feeding s → s² − 2 back into itself",
         "richness": None, "known_for": "Proves its primes; about 2D's speed from 100 digits up",
         "status": "Dropped: not new", "whose": "Classical test (Lucas, Lehmer, Riesel); the user's idea rediscovered it"},
        {"formula": "Woven formula, two shapes", "written_out": "n⁴ + 4n³ + 20,353,427n² + 40,706,846n + "
         "93,725,595,706,231  (from the constants " + consts(w2) + ")", "richness": 11.312,
         "known_for": "Rich with small numbers (14 to 18 digits)", "status": "Keeping",
         "whose": "Ours; no prior record found"},
        {"formula": "Woven formula, three shapes", "written_out": "Degree-8 formula from the constants " + consts(w3),
         "richness": round(w3["score_to_1e6"], 3), "known_for": f"{w3['digits_at_1']}-digit numbers; about 1 value in 11 is prime",
         "status": "Keeping", "whose": "Ours; no prior record found"},
        {"formula": "Woven formula, four shapes", "written_out": "Degree-16 formula from the constants " + consts(w4),
         "richness": round(w4["score_to_1e6"], 3), "known_for": f"Our richest. {w4['digits_at_1']}-digit numbers; about 1 value in 16 is prime",
         "status": "Keeping (richest)", "whose": "Ours; no prior record found"},
        {"formula": "Roof formula", "written_out": "N = 2^b − (n² + n + A)", "richness": None,
         "known_for": f"Our fastest: {round(under[309]['roof_primes_per_second']):,} primes a second at 309 digits, "
         f"{round(under[78]['roof_primes_per_second']):,} at 78", "status": "Keeping (fastest)",
         "whose": "Our combination; the cheap arithmetic is standard"},
        {"formula": "Constellations", "written_out": "n, n+4, n+6, n+10, n+12, n+16 all prime at once",
         "richness": None, "known_for": "2,112 clusters of six 31-digit primes a second", "status": "Shelved",
         "whose": "Standard method; our GPU pipeline"},
    ]
    for i, r in enumerate(rows):
        r["order"] = i + 1
    save("catalogue.json", rows, "woven_pursuit.json, gpu_woven3.json, gpu_woven4.json, gpu_family3/4/5.json, gpu_under.json; "
         "wording and status written by hand from BOARD.md")


def roof():
    rows = [{"digits": r["digits"], "roof_primes_per_second": round(r["roof_primes_per_second"]),
             "twod_primes_per_second": round(r["gpu_2d_primes_per_second"]),
             "times_faster": round(r["ratio"], 2), "roof_tests_per_second": round(r["roof_tests_per_second"]),
             "twod_tests_per_second": round(r["gpu_2d_tests_per_second"])}
            for r in load("gpu_under.json")["rows"]]
    save("roof.json", rows, "gpu_under.json (gpu_under.py bench)")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    catalogue()
    sieve()
    roof()
    gpu()
    ladder()
    formulas()
    speed()
    tests()
