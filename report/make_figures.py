"""Draw the report's graphs from the saved result files, and collect its table data.

Reads A:\\primes\\results\\*.json; writes report/figures/*.png and report/data.json.
Run:  python make_figures.py
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
FIG = os.path.join(HERE, "figures")

# reference palette (light), fixed order; chrome and ink
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"
INK, INK2, MUTED, GRID, AXIS, NEUTRAL = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#b9b7ae"

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight",
    "legend.frameon": False,
})


def load(name):
    with open(os.path.join(RES, name)) as f:
        return json.load(f)


def save(fig, name):
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)
    print("wrote", name)


def best(rows, key="richness_300000"):
    return max(rows, key=lambda r: r[key])


def fig_ladder(data):
    fam, six = load("families_summary.json"), load("sixd_summary.json")
    stuck = {"4D Gras quartic": "cannot dodge 2", "6D Gras sextic": "cannot dodge 3"}
    rows = [(n, r["dimension"], r["best"]["richness"], stuck.get(n)) for n, r in fam.items()]
    rows.append(("6D (2D woven with 3D)", 6, six["8B"]["best"]["richness"], None))
    rows.sort(key=lambda r: (r[1], r[3] is not None))
    data["ladder"] = [{"shape": n, "dimension": d, "richness": round(v, 2), "note": s or ""} for n, d, v, s in rows]
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    y = range(len(rows))[::-1]
    ax.barh(list(y), [r[2] for r in rows], height=0.56, color=[NEUTRAL if r[3] else BLUE for r in rows])
    for yi, r in zip(y, rows):
        ax.text(r[2] + 0.12, yi, f"{r[2]:.2f}" + (f"  ({r[3]})" if r[3] else ""), va="center", fontsize=9, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlabel("Richness (best formula found among ten million candidates)")
    ax.set_xlim(0, 14.5)
    ax.grid(axis="y", visible=False)
    save(fig, "fig_ladder.png")


def fig_size(data):
    cert = {r["label"]: r for r in load("certify_woven.json")["rows"]}
    w2 = load("woven_pursuit.json")["rows"][0]
    g2, g3, g4 = (best(load(f"gpu_woven{k}.json")["rows"]) for k in (2, 3, 4))
    fam = {d: load(f"gpu_family{d}.json")["candidates"][0] for d in (3, 4, 5)}
    f131 = load("gpu_forced131_seed0.json")["candidates"][0]
    f401 = load("gpu_forced401_seed0.json")["candidates"][0]
    pts = [
        ("Euler, n\u00b2+n+41", 3, 6.64, "pub"), ("Published record (2D, 2003)", 72, 11.315, "pub"),
        ("2D, certified", 19, 10.883, "other"), ("2D, 69 digits", 69, 2 * f131["C_1e8"], "other"),
        ("2D, 182 digits", 182, 2 * f401["C_1e8"], "other"),
        ("3D", 21, fam[3]["richness_1e8"], "other"), ("4D", 47, fam[4]["richness_1e8"], "other"),
        ("5D", 62, fam[5]["richness_1e8"], "other"),
        ("Woven, 2 shapes", 16, cert["two shapes, 14-18 digits"]["C_class_number"], "woven"),
        ("Woven, 2 shapes (GPU)", 27, cert["two shapes, 27 digits"]["C_class_number"], "woven"),
        ("Woven, 3 shapes", 57, cert["three shapes, 57 digits"]["C_class_number"], "woven"),
        ("Woven, 3 shapes (larger search)", 68, cert["three shapes, 68 digits"]["C_class_number"], "woven"),
        ("Woven, 4 shapes", 111, cert["four shapes, 111 digits"]["C_class_number"], "woven"),
    ]
    data["size"] = [{"formula": n, "digits": d, "richness": round(v, 3), "group": g} for n, d, v, g in pts]
    colour = {"woven": BLUE, "other": ORANGE, "pub": AQUA}
    name = {"woven": "Woven formula (ours)", "other": "Our other formulas", "pub": "Published by others"}
    marker = {"woven": "o", "other": "s", "pub": "D"}
    fig, ax = plt.subplots(figsize=(6.6, 4.3))
    for g in ("woven", "other", "pub"):
        sel = [p for p in pts if p[3] == g]
        ax.scatter([p[1] for p in sel], [p[2] for p in sel], s=46, color=colour[g], marker=marker[g],
                   edgecolor="white", linewidth=1.2, label=name[g], zorder=3)
    nudge = {"Published record (2D, 2003)": (6, -12), "2D, 69 digits": (8, 3), "5D": (-6, 6), "4D": (-7, 5),
             "Woven, 3 shapes": (-8, 6), "Woven, 3 shapes (larger search)": (8, 2), "3D": (7, -3),
             "2D, certified": (7, -10), "Woven, 2 shapes": (-8, 6), "Woven, 2 shapes (GPU)": (-8, 6)}
    for n, d, v, g in pts:
        dx, dy = nudge.get(n, (7, -3))
        ax.annotate(n, (d, v), xytext=(dx, dy), textcoords="offset points", fontsize=8, color=INK2,
                    ha="right" if dx < 0 else "left")
    ax.set_xscale("log")
    ax.set_xticks([3, 10, 20, 50, 100, 200])
    ax.set_xticklabels(["3", "10", "20", "50", "100", "200"])
    ax.set_xlim(2, 420)
    ax.set_ylim(6, 16.6)
    ax.set_xlabel("Digits in the numbers the formula produces")
    ax.set_ylabel("Richness")
    ax.legend(loc="lower right", fontsize=8.5)
    save(fig, "fig_size.png")


def fig_sieve(data):
    rows = load("sieve_compare.json")["rows"]
    order = ["Woven, four shapes", "Woven, three shapes", "Woven, two shapes", "2D formula", "Roof formula",
             "Plain odd numbers (CPU)"]
    cols = [BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN]
    steps = [0, 1000, 10000, 100000]
    data["sieve"] = [{"formula": n, **{str(s): round(next(r["richness_at_test"] for r in rows
                                                           if r["formula"] == n and r["sieve_to"] == s), 2)
                                       for s in steps}} for n in order]
    data["sieve_speed"] = [{"formula": n, **{str(s): next(r["primes_per_second"] for r in rows
                                                           if r["formula"] == n and r["sieve_to"] == s)
                                             for s in steps}} for n in order[:-1]]
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    for n, c in zip(order, cols):
        ys = [next(r["richness_at_test"] for r in rows if r["formula"] == n and r["sieve_to"] == s) for s in steps]
        ax.plot(range(4), ys, color=c, linewidth=2, marker="o", markersize=5.5, markeredgecolor="white",
                markeredgewidth=1, label=n.replace(" (CPU)", ""))
        ax.annotate(f"{ys[0]:.1f}", (0, ys[0]), xytext=(-7, 0), textcoords="offset points", ha="right",
                    va="center", fontsize=8, color=INK2)
    ax.annotate("19 to 21", (3, 20.6), xytext=(-4, 12), textcoords="offset points", ha="right", fontsize=8.5,
                color=INK2)
    ax.set_xticks(range(4))
    ax.set_xticklabels(["No sieve", "1,000", "10,000", "100,000"])
    ax.set_xlim(-0.45, 3.2)
    ax.set_ylim(0, 23.5)
    ax.set_xlabel("Values with a factor below this are struck out before the test")
    ax.set_ylabel("Richness of what reaches the test")
    ax.legend(loc="lower right", fontsize=8.5, ncol=2)
    save(fig, "fig_sieve.png")


def fig_speed(data):
    fac, und = load("gpu_factory.json")["rows"], load("gpu_under.json")["rows"]
    data["speed_2d"] = [{"digits": r["digits"], "gpu": round(r["gpu_primes_per_second"]),
                         "cpu": round(max(r["cpu_formula_sieve"], r["cpu_standard_sieve"])),
                         "ratio": round(r["ratio"])} for r in fac]
    data["speed_roof"] = [{"digits": r["digits"], "roof": round(r["roof_primes_per_second"]),
                           "twod": round(r["gpu_2d_primes_per_second"]), "ratio": round(r["ratio"], 2)} for r in und]
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    series = [("Roof formula, GPU", [r["digits"] for r in und], [r["roof_primes_per_second"] for r in und], BLUE),
              ("2D formula, GPU", [r["digits"] for r in fac], [r["gpu_primes_per_second"] for r in fac], ORANGE),
              ("2D formula, one CPU core", [r["digits"] for r in fac],
               [max(r["cpu_formula_sieve"], r["cpu_standard_sieve"]) for r in fac], AQUA)]
    for name, xs, ys, c in series:
        ax.plot(xs, ys, color=c, linewidth=2, marker="o", markersize=5.5, markeredgecolor="white",
                markeredgewidth=1, label=name)
        ax.annotate(name, (xs[-1], ys[-1]), xytext=(8, {BLUE: 7, ORANGE: -7}.get(c, 0)), textcoords="offset points",
                    va="center", fontsize=8.5, color=INK2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([20, 30, 50, 100, 200, 300])
    ax.set_xticklabels(["20", "30", "50", "100", "200", "300"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(17, 900)
    ax.set_xlabel("Digits in the primes")
    ax.set_ylabel("Primes per second (log scale)")
    ax.legend(loc="lower left", fontsize=8.5)
    save(fig, "fig_speed.png")


def fig_woven(data):
    cert = {r["label"]: r for r in load("certify_woven.json")["rows"]}
    pur = load("woven_pursuit.json")["rows"]
    cpu = {2: pur[0]["richness_300000"], 3: best([r for r in pur if r["shapes"] == 3])["richness_300000"],
           4: best([r for r in pur if r["shapes"] == 4])["richness_300000"]}
    gpu = {2: cert["two shapes, 27 digits"]["C_class_number"],
           3: cert["three shapes, 68 digits"]["C_class_number"], 4: cert["four shapes, 111 digits"]["C_class_number"]}
    data["woven_steps"] = [{"shapes": k, "cpu": round(cpu[k], 2), "gpu": round(gpu[k], 2)} for k in (2, 3, 4)]
    data["certified"] = [{"label": r["label"], "constants": [str(c) for c in r["constants"]], "multipliers": r["multipliers"],
                          "class_number_value": round(r["C_class_number"], 4), "product_value": round(r["C_product_1e6"], 4),
                          "fields": len(r["fields"])} for r in cert.values()]
    fig, ax = plt.subplots(figsize=(6.0, 3.4))
    x = [0, 1, 2]
    ax.bar([i - 0.19 for i in x], [cpu[k] for k in (2, 3, 4)], width=0.34, color=ORANGE, label="Constants searched on the CPU")
    ax.bar([i + 0.19 for i in x], [gpu[k] for k in (2, 3, 4)], width=0.34, color=BLUE, label="Last constant searched on the GPU")
    for i, k in zip(x, (2, 3, 4)):
        ax.text(i - 0.19, cpu[k] + 0.2, f"{cpu[k]:.2f}", ha="center", fontsize=9)
        ax.text(i + 0.19, gpu[k] + 0.2, f"{gpu[k]:.2f}", ha="center", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(["Two shapes\n(degree 4)", "Three shapes\n(degree 8)", "Four shapes\n(degree 16)"])
    ax.set_ylabel("Richness")
    ax.set_ylim(0, 18.5)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=8.5)
    save(fig, "fig_woven.png")


def fig_published(data):
    rows = [("2", 11.31, 11.68), ("3", 7.12, 11.85), ("4", 6.20, 12.27), ("5", None, 12.80), ("6", None, 11.57),
            ("8", None, 14.15), ("16", None, 15.77)]
    data["published"] = [{"degree": d, "published": p, "ours": o} for d, p, o in rows]
    fig, ax = plt.subplots(figsize=(6.8, 3.3))
    x = range(len(rows))
    ax.bar([i - 0.19 for i in x], [r[1] or 0 for r in rows], width=0.34, color=AQUA, label="Best published value found")
    ax.bar([i + 0.19 for i in x], [r[2] for r in rows], width=0.34, color=BLUE, label="Ours")
    for i, r in zip(x, rows):
        if r[1]:
            ax.text(i - 0.19, r[1] + 0.2, f"{r[1]:.2f}", ha="center", fontsize=8.5, color=INK)
        else:
            ax.text(i - 0.19, 0.35, "none found", ha="center", va="bottom", rotation=90, fontsize=7.5, color=MUTED)
        ax.text(i + 0.19, r[2] + 0.2, f"{r[2]:.2f}", ha="center", fontsize=8.5)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"Degree {r[0]}" for r in rows])
    ax.set_ylabel("Richness")
    ax.set_ylim(0, 18.5)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=8.5)
    save(fig, "fig_published.png")


def fig_clusters(data):
    t = load("tuples_race.json")
    rows = [("CPU sieve, 10 processes", t["cpu"]["rate"]), ("GPU sieve, CPU test", t["gpu"]["rate"]),
            ("GPU sieve, GPU test", t["gpu_test"]["rate"])]
    data["clusters"] = [{"method": n, "per_second": round(v, 1)} for n, v in rows]
    fig, ax = plt.subplots(figsize=(6.0, 2.1))
    y = [2, 1, 0]
    ax.barh(y, [r[1] for r in rows], height=0.5, color=BLUE)
    for yi, r in zip(y, rows):
        ax.text(r[1] + 25, yi, f"{r[1]:,.1f}", va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlabel("Clusters of six 31-digit primes found per second")
    ax.set_xlim(0, 2500)
    ax.grid(axis="y", visible=False)
    save(fig, "fig_clusters.png")


def fig_gaps(data):
    """Primes that get past the threads of the three-shape woven formula (primes below 1,789)."""
    consts = [247757, 9928954, 25953312847774]
    sieve = bytearray([1]) * 1789
    primes = []
    for p in range(2, 1789):
        if sieve[p]:
            primes.append(p)
            for q in range(p * p, 1789, p):
                sieve[q] = 0
    odd = primes[1:]
    def passes(a, p):                       # p can divide a value of n^2+n+a: 1-4a is a square mod p
        d = (1 - 4 * a) % p
        return d == 0 or pow(d, (p - 1) // 2, p) == 1
    counts = [sum(all(passes(a, p) for a in consts[:k]) for p in odd) for k in (1, 2, 3)]
    data["gaps"] = {"odd_primes_below_1789": len(odd), "past_1": counts[0], "past_1_2": counts[1], "past_all": counts[2]}
    fig, ax = plt.subplots(figsize=(6.0, 2.2))
    labels = ["One shape", "Two shapes woven", "Three shapes woven"]
    y = [2, 1, 0]
    ax.barh(y, [len(odd)] * 3, height=0.5, color="#f0efec")
    ax.barh(y, counts, height=0.5, color=BLUE)
    for yi, c in zip(y, counts):
        ax.text(len(odd) + 5, yi, f"{c} of {len(odd)}", va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, len(odd) * 1.22)
    ax.set_xlabel("Small primes (below 1,789) that can still divide a value")
    ax.grid(axis="y", visible=False)
    save(fig, "fig_gaps.png")


def small_primes(limit):
    return [p for p in range(2, limit) if all(p % q for q in range(2, int(p ** 0.5) + 1))]


def roots_mod(coeffs, p):
    """Roots mod p of a polynomial given highest power first (brute force; p is small)."""
    out = []
    for x in range(p):
        v = 0
        for c in coeffs:
            v = (v * x + c) % p
        if v == 0:
            out.append(x)
    return out


def is_prime(n):
    return n > 1 and all(n % q for q in range(2, int(n ** 0.5) + 1))


def examples(data):
    """Small worked examples for both documents, computed here so that the text cannot drift from the arithmetic."""
    import sys
    sys.path.insert(0, os.path.join(HERE, "..", "formulas"))      # woven2.py lives in formulas/ (2 Dec 2026)
    import woven2
    ex = {}
    # 1. Euler's polynomial: no root modulo any prime below 41
    ps = small_primes(60)
    ex["euler_roots"] = [[p, len(roots_mod([1, 1, 41], p))] for p in ps]
    prod = 1.0
    for p in ps:
        if p < 41:
            prod *= 1 / (1 - 1 / p)
    ex["euler_product_below_41"] = round(prod, 3)
    # 2. a sieve by hand: n^2 + n + 11 for n = 0..39
    f = [1, 1, 11]
    upto = 40
    sieving = [p for p in small_primes(41) if roots_mod(f, p)]
    ex["sieve_poly"] = "n² + n + 11"
    ex["sieve_dodged"] = [p for p in small_primes(41) if not roots_mod(f, p)]
    ex["sieve_primes"] = [[p, roots_mod(f, p)] for p in sieving]
    vals = [n * n + n + 11 for n in range(upto)]
    struck = {n: [p for p in sieving if vals[n] % p == 0 and vals[n] != p] for n in range(upto)}
    ex["sieve_struck"] = sum(1 for n in range(upto) if struck[n])
    ex["sieve_survivors"] = [n for n in range(upto) if not struck[n]]
    ex["sieve_all_prime"] = all(is_prime(vals[n]) for n in ex["sieve_survivors"])
    ex["sieve_prime_count"] = sum(is_prime(v) for v in vals)
    # 3. a toy woven polynomial: n^2+n+41 woven with the best even second constant below 3,000
    big = small_primes(3000)

    def passes(a, p):                                         # p can divide a value of n^2 + n + a
        if p == 2:
            return a % 2 == 0
        d = (1 - 4 * a) % p
        return d == 0 or pow(d, (p - 1) // 2, p) == 1

    pl = small_primes(400)
    shortlist = sorted(range(2, 3000, 2), key=lambda a: -next(p for p in big if passes(41, p) and passes(a, p)))[:60]
    a2 = max(shortlist, key=lambda a: next(p for p in pl if roots_mod(woven2.build([41, a], [1, 1]), p)))   # exact root counts
    ex["toy_a2"] = a2
    poly = woven2.build([41, a2], [1, 1])
    ex["toy_woven"] = [str(c) for c in poly]
    counts = [[p, len(roots_mod(poly, p))] for p in pl]
    ex["toy_first_roots"] = [p for p, k in counts if k][:6]
    ex["toy_get_past"] = {"first": [p for p in pl if passes(41, p)][:6], "second": [p for p in pl if passes(a2, p)][:6]}
    ex["toy_richness"] = round(woven2.pari_score(poly), 2)
    ex["toy_values"] = [sum(c * n ** (4 - i) for i, c in enumerate(poly)) for n in range(4)]
    ex["toy_prime_count_100"] = sum(is_prime(sum(c * n ** (4 - i) for i, c in enumerate(poly))) for n in range(100))
    # 4. the fold, with a 16-bit roof
    b, c, x = 16, 15, 40000
    N = (1 << b) - c
    sq = x * x
    h1, l1 = sq >> b, sq & ((1 << b) - 1)
    t1 = h1 * c + l1
    h2, l2 = t1 >> b, t1 & ((1 << b) - 1)
    t2 = h2 * c + l2
    ex["fold"] = {"b": b, "c": c, "N": N, "N_prime": is_prime(N), "x": x, "square": sq, "H": h1, "L": l1, "after1": t1, "H2": h2, "L2": l2,
                  "after2": t2, "final": t2 - N if t2 >= N else t2, "check": sq % N}
    assert ex["fold"]["final"] == ex["fold"]["check"]
    # 5. the quartic found by the GPU, written out
    ex["quartic_gpu"] = [str(c) for c in woven2.build([247757, 25753675366636], [1, 1])]
    data["examples"] = ex

    # picture: each prime strikes its own multiples
    fig, ax = plt.subplots(figsize=(6.8, 2.9))
    rows = sieving + ["left"]
    for r, p in enumerate(rows):
        y = len(rows) - 1 - r
        for n in range(upto):
            if p == "left":
                if not struck[n]:
                    ax.add_patch(plt.Rectangle((n + 0.08, y + 0.1), 0.84, 0.8, color=AQUA, lw=0))
                else:
                    ax.add_patch(plt.Rectangle((n + 0.08, y + 0.1), 0.84, 0.8, color="#f0efec", lw=0))
            elif p in struck[n]:
                ax.add_patch(plt.Rectangle((n + 0.08, y + 0.1), 0.84, 0.8, color=ORANGE, lw=0))
            else:
                ax.add_patch(plt.Rectangle((n + 0.08, y + 0.1), 0.84, 0.8, color="#f0efec", lw=0))
    ax.set_xlim(0, upto)
    ax.set_ylim(0, len(rows))
    ax.set_yticks([len(rows) - 0.5 - r for r in range(len(rows))])
    ax.set_yticklabels([f"prime {p}" for p in sieving] + ["survivors"])
    ax.set_xticks([n + 0.5 for n in range(0, upto, 5)])
    ax.set_xticklabels([str(n) for n in range(0, upto, 5)])
    ax.set_xlabel("n   (the candidate is n² + n + 11)")
    ax.grid(False)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    save(fig, "fig_sievedemo.png")


def fig_progress(data):
    bench = [c for c in load("benchmark.json")["cases"] if c["digits"] == 300][0]
    cpu = max(r["primes_per_second"] for r in bench["rows"])
    fac = [r for r in load("gpu_factory.json")["rows"] if r["digits"] == 300][0]["gpu_primes_per_second"]
    roof = [r for r in load("gpu_under.json")["rows"] if r["digits"] == 309][0]["roof_primes_per_second"]
    rows = [("Round 6: best method, one processor core", cpu), ("Round 8: 2D formula on the graphics card", fac),
            ("Round 12: roof formula", roof)]
    if os.path.exists(os.path.join(RES, "gpu_deep.json")):
        deep = [r for r in load("gpu_deep.json")["rows"] if r["digits"] == 309][0]["deep_primes_per_second"]
        rows.append(("Round 17: roof formula with the deep sieve", deep))
    data["progress"] = [{"step": n, "primes_per_second": round(v, 1)} for n, v in rows]
    fig, ax = plt.subplots(figsize=(6.6, 2.4))
    y = list(range(len(rows)))[::-1]
    ax.barh(y, [r[1] for r in rows], height=0.52, color=BLUE)
    for yi, r in zip(y, rows):
        ax.text(r[1] * 1.25, yi, f"{r[1]:,.0f}", va="center", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(5, 1.2e6)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlabel("Primes of about 300 digits found per second (log scale)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig_progress.png")


def fig_sievegain(data):
    if not os.path.exists(os.path.join(RES, "gpu_deep.json")):
        return
    rows = load("gpu_deep.json")["rows"]
    fig, ax = plt.subplots(figsize=(6.0, 3.1))
    x = range(len(rows))
    ax.bar([i - 0.19 for i in x], [r["old_primes_per_1000_tests"] for r in rows], width=0.34, color=ORANGE, label="Old sieve")
    ax.bar([i + 0.19 for i in x], [r["deep_primes_per_1000_tests"] for r in rows], width=0.34, color=BLUE, label="Deep sieve")
    for i, r in zip(x, rows):
        ax.text(i - 0.19, r["old_primes_per_1000_tests"] + 2, f"{r['old_primes_per_1000_tests']:.0f}", ha="center", fontsize=9)
        ax.text(i + 0.19, r["deep_primes_per_1000_tests"] + 2, f"{r['deep_primes_per_1000_tests']:.0f}", ha="center", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{r['digits']:,} digits" for r in rows])
    ax.set_ylabel("Primes found per 1,000 tests")
    ax.set_ylim(0, 215)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", fontsize=8.5)
    save(fig, "fig_sievegain.png")


def have(*names):
    return all(os.path.exists(os.path.join(RES, n)) for n in names)


def spell(seconds):
    return f"{seconds:.0f} seconds" if seconds < 90 else f"{seconds / 60:.0f} minutes"


def fig_deepshare(data):
    """Round 23: the share of candidates the deeper sieve removes, measured and predicted, with what it costs."""
    if not have("gpu_trillion_1e13.json"):
        return
    tr = load("gpu_trillion_1e13.json")
    n = tr["candidates"]
    rows = []
    for s in tr["stages"]:
        k = len(str(s["to"])) - 1
        share = 100 * sum(z["struck"] for z in s["sizes"].values()) / (n * len(s["sizes"]))
        secs = s["seconds_sieve"] + s["seconds_pack"] + s["sizes"]["10496"]["seconds_residues"]
        rows.append((k, share, 100 * (1 - 9 / k), secs))
    data["deepshare"] = [{"to": f"1e{k}", "removed_percent": round(m, 2), "predicted_percent": round(q, 2), "seconds": round(t, 1)}
                         for k, m, q, t in rows]
    fig, ax = plt.subplots(figsize=(6.6, 3.5))
    xs = [9 + i / 50 for i in range(201)]
    ax.plot(xs, [100 * (1 - 9 / x) for x in xs], color=NEUTRAL, linewidth=2, label="Predicted (Mertens' theorem)", zorder=2)
    ax.scatter([r[0] for r in rows], [r[1] for r in rows], s=52, color=BLUE, edgecolor="white", linewidth=1.2,
               label=f"Measured on {n * 3:,} candidates", zorder=3)
    for k, m, q, t in rows:
        ax.annotate(f"{m:.1f}%", (k, m), xytext=(-8, 6), textcoords="offset points", ha="right", fontsize=9, color=INK)
    names = {9: "1 billion", 10: "10 billion", 11: "100 billion", 12: "1 trillion", 13: "10 trillion"}
    ax.set_xticks([9] + [r[0] for r in rows])
    ax.set_xticklabels(["1 billion\n(the old sieve)"] + [f"{names[k]}\n{spell(t)}" for k, m, q, t in rows])
    ax.set_xlim(8.8, 13.3)
    ax.set_ylim(0, 36)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_xlabel("Sieve carried on to primes of this size, and the time that takes")
    ax.set_ylabel("Candidates removed")
    ax.legend(loc="lower right", fontsize=8.5)
    save(fig, "fig_deepshare.png")


def fig_deepgain(data):
    """Round 23: what the deeper sieve is worth at each size of number, its own time included."""
    if not have("gpu_trillion_1e13.json"):
        return
    tr = load("gpu_trillion_1e13.json")
    sizes = [("10496", BLUE), ("3136", ORANGE), ("1040", AQUA)]
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    ax.axhline(1, color=MUTED, linewidth=1, zorder=1)
    ax.annotate("no gain", (14.6, 1), xytext=(-4, 4), textcoords="offset points", ha="right", fontsize=8.5, color=INK2)
    out = []
    for nl, c in sizes:
        w = tr["worth"][nl]
        xs = [9] + [len(str(r["to"])) - 1 for r in w["rows"]]
        ys = [1.0] + [r["gain_one_batch"] for r in w["rows"]]
        name = f"{w['digits']:,} digits"
        ax.plot(xs, ys, color=c, linewidth=2, marker="o", markersize=5.5, markeredgecolor="white", markeredgewidth=1, label=name, zorder=3)
        ax.annotate(f"{name}: {ys[-1]:.2f}", (xs[-1], ys[-1]), xytext=(8, 0), textcoords="offset points", va="center", fontsize=8.5, color=INK2)
        best = max(range(len(ys)), key=lambda i: ys[i])
        out.append({"digits": w["digits"], "batch": w["batch"], "gain": {f"1e{x}": round(y, 3) for x, y in zip(xs[1:], ys[1:])}, "best": f"1e{xs[best]}"})
    data["deepgain"] = out
    ax.set_xticks([9, 10, 11, 12, 13])
    ax.set_xticklabels(["1 billion\n(the old sieve)", "10 billion", "100 billion", "1 trillion", "10 trillion"])
    ax.set_xlim(8.8, 14.6)
    ax.set_ylim(0, 1.6)
    ax.set_xlabel("Sieve carried on to primes of this size")
    ax.set_ylabel("Primes per hour, against the old sieve")
    ax.legend(loc="lower left", fontsize=8.5)
    save(fig, "fig_deepgain.png")


def fig_transform(data):
    """Round 24: whole tests per second with Karatsuba squaring and with transform squaring."""
    if not have("gpu_proven_ntt_rate.json", "gpu_proven_big_rate.json", "tune_proven.json"):
        return
    new = load("gpu_proven_ntt_rate.json")["rows"]
    old = load("gpu_proven_big_rate.json")["rows"]
    tune = load("tune_proven.json")["clean"]
    pick = lambda rows, nl, batch: [r for r in rows if r["limbs"] == nl and r["batch"] == batch][-1]["tests_per_second"]
    rows = [(10019, pick(old, 1040, 4096), pick(new, 1040, 4096)),
            (30209, [r for r in tune if (r["limbs"], r["batch"], r["kbase"], r["localn"]) == (3136, 8192, 196, 1568)][-1]["tests_per_second"], pick(new, 3136, 8192)),
            (101108, pick(old, 10496, 8192), pick(new, 10496, 8192))]
    data["transform"] = [{"digits": d, "karatsuba": round(a, 4), "transform": round(b, 4), "ratio": round(b / a, 2)} for d, a, b in rows]
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    xs = [r[0] for r in rows]
    for name, ys, c, side in (("Karatsuba squaring (before)", [r[1] for r in rows], ORANGE, -1), ("Transform squaring (round 24)", [r[2] for r in rows], BLUE, 1)):
        ax.plot(xs, ys, color=c, linewidth=2, marker="o", markersize=5.5, markeredgecolor="white", markeredgewidth=1, label=name, zorder=3)
        for i, (x, y) in enumerate(zip(xs, ys)):
            above = (y >= max(rows[i][1], rows[i][2]))
            ax.annotate(f"{y:.1f}" if y >= 10 else f"{y:.2f}" if y >= 1 else f"{y:.3f}", (x, y), xytext=(8, 7) if above else (-8, -9),
                        textcoords="offset points", va="center", ha="left" if above else "right", fontsize=8.5, color=INK)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{d:,} digits\n" + (f"{b / a:.1f} times faster" if b > a else f"{a / b:.1f} times slower") for d, a, b in rows])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.tick_params(axis="x", which="minor", length=0)
    ax.set_xlim(6800, 150000)
    ax.set_ylim(0.03, 60)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_ylabel("Whole tests per second (log scale)")
    ax.set_xlabel("Size of the numbers tested")
    ax.legend(loc="upper right", fontsize=8.5)
    save(fig, "fig_transform.png")


def fig_bigprime(data):
    """Rounds 21 to 24: expected hours of running per proven prime of 101,108 digits, sieving time included."""
    if not have("gpu_proven_big_rate.json", "gpu_trillion_1e13.json", "gpu_proven_ntt_rate.json"):
        return
    rate = {r["batch"]: r for r in load("gpu_proven_big_rate.json")["rows"] if r["digits"] > 100000}
    tr = load("gpu_trillion_1e13.json")
    worth = {r["to"]: r for r in tr["worth"]["10496"]["rows"]}
    s = [x for x in tr["stages"] if x["to"] == 10 ** 13][0]
    new = [r for r in load("gpu_proven_ntt_rate.json")["rows"] if r["limbs"] == 10496 and r["batch"] == 8192][-1]
    secs = s["seconds_sieve"] + s["seconds_pack"] + s["sizes"]["10496"]["seconds_residues"]
    chance = 1.781 * math.log(1e9) / (32 * 10496 * math.log(2)) / (1 - s["sizes"]["10496"]["share"])
    last = (secs + new["batch"] / new["tests_per_second"]) / (new["batch"] * chance) / 3600
    rows = [("Round 21: first program for this size", rate[4096]["expected_hours_per_prime"]),
            ("Round 22: settings tuned", rate[8192]["expected_hours_per_prime"]),
            ("Round 23: sieve to a trillion", worth[10 ** 12]["hours_per_prime_one_batch"]),
            ("Round 23: sieve to ten trillion", worth[10 ** 13]["hours_per_prime_one_batch"]),
            ("Round 24: transform squaring", last)]
    data["bigprime"] = [{"step": n, "hours_per_prime": round(v, 2)} for n, v in rows]
    fig, ax = plt.subplots(figsize=(6.6, 2.7))
    y = list(range(len(rows)))[::-1]
    ax.barh(y, [r[1] for r in rows], height=0.52, color=BLUE)
    for yi, r in zip(y, rows):
        ax.text(r[1] + 0.6, yi, f"{r[1]:.1f} hours", va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlim(0, 47)
    ax.set_xlabel("Expected hours of running for each proven prime of 101,108 digits")
    ax.grid(axis="y", visible=False)
    save(fig, "fig_bigprime.png")


def spell_time(s):
    if s < 600:
        return f"{s:.1f} s" if s < 10 else f"{s:.0f} s"
    if s < 5400:
        return f"{s / 60:.0f} min"
    if s < 2 * 86400:
        return f"{s / 3600:.1f} hours"
    return f"{s / 86400:.1f} days"


def fig_ecpp(data):
    """Round 25: time for a general proof (PARI's ECPP) of roof primes, and the fit continued to 10,019 digits."""
    if not have("ecpp_time.json"):
        return
    e = load("ecpp_time.json")
    fit = e.get("fit")
    rows = [r for r in e.get("rows", []) if r.get("certificate_valid")]
    if not fit or len(rows) < 2:
        return
    k, target = fit["exponent_all_points"], fit["target_digits"]
    at = lambda d: fit["days_from_fit"] * 86400 * (d / target) ** k      # the fitted line, as stored by ecpp_time.py
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    lo = min(r["digits"] for r in rows) * 0.8
    xs = [lo * (target * 1.05 / lo) ** (i / 200) for i in range(201)]
    last = max(r["digits"] for r in rows)
    ax.plot([x for x in xs if x <= last], [at(x) for x in xs if x <= last], color=NEUTRAL, linewidth=2, zorder=2,
            label=f"Fit: time grows like digits^{k:.1f}")
    ax.plot([x for x in xs if x >= last], [at(x) for x in xs if x >= last], color=NEUTRAL, linewidth=2, linestyle=(0, (4, 3)), zorder=2,
            label="The same fit continued (not measured)")
    ax.scatter([r["digits"] for r in rows], [r["seconds_proof"] for r in rows], s=52, color=BLUE, edgecolor="white", linewidth=1.2,
               zorder=3, label="Measured: proof with a valid certificate")
    for r in rows:
        ax.annotate(spell_time(r["seconds_proof"]), (r["digits"], r["seconds_proof"]), xytext=(-8, 6), textcoords="offset points",
                    ha="right", fontsize=9, color=INK)
    t = at(target)
    ax.scatter([target], [t], s=52, facecolor="white", edgecolor=ORANGE, linewidth=1.6, zorder=4)
    ax.annotate(f"about {fit['days_from_fit']:.1f} days at {target:,} digits\n({fit['days_from_last_two']:.1f} days from the last two points)",
                (target, t), xytext=(-10, 8), textcoords="offset points", ha="right", va="bottom", fontsize=8.5, color=INK2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ticks = sorted({r["digits"] for r in rows} | {target})
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{d:,}" for d in ticks])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.tick_params(axis="x", which="minor", length=0)
    ax.set_xlim(lo, target * 1.4)
    ax.set_ylim(0.5, 4e7)
    ax.set_yticks([1, 60, 3600, 86400, 864000])
    ax.set_yticklabels(["1 second", "1 minute", "1 hour", "1 day", "10 days"])
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xlabel("Digits of the roof prime 2^b − c (log scale)")
    ax.set_ylabel("Time to prove, one thread (log scale)")
    ax.legend(loc="lower right", fontsize=8.5)
    data["ecpp_figure"] = [{"digits": r["digits"], "seconds": round(r["seconds_proof"], 1)} for r in rows]
    save(fig, "fig_ecpp.png")


def fig_spiral(data):
    """Round 27: where the spiral formula N(z) = |z^8 - i|^2 is prime, on the grid of z = a + bi."""
    import gmpy2
    R, L = 240, 8
    pts, primes = [], []
    for a in range(1, R + 1):
        for b in range(a % 2, R + 1, 2):
            x, y = gmpy2.mpz(a), gmpy2.mpz(b)
            for _ in range(3):                                # z^8 by three squarings
                x, y = x * x - y * y, 2 * x * y
            n = x * x + (y - 1) * (y - 1)
            pts.append((a, b))
            if n > 3 and gmpy2.is_prime(n, 8):
                primes.append((a, b))
    line = [(a, b) for a, b in primes if b == 0]
    off = [(a, b) for a, b in primes if b != 0]
    data["spiral_map"] = {"L": L, "radius": R, "grid_points": len(pts), "primes": len(primes), "primes_on_the_line_b_0": len(line)}
    fig, ax = plt.subplots(figsize=(6.2, 6.0))
    ax.scatter([p[0] for p in off], [p[1] for p in off], s=2.2, color=BLUE, linewidths=0, label=f"z off the axis: {len(off):,} primes")
    ax.scatter([p[0] for p in line], [p[1] for p in line], s=30, color=ORANGE, edgecolor="white", linewidth=0.8, zorder=3,
               label=f"z on the axis (the one-variable shape a^16 + 1): {len(line)} primes")
    ax.set_xlim(0, R + 2)
    ax.set_ylim(-6, R + 2)
    ax.set_aspect("equal")
    ax.set_xlabel("a")
    ax.set_ylabel("b")
    ax.grid(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.09), ncol=1, fontsize=8.5)
    save(fig, "fig_spiral.png")


def fig_spiral_how(data):
    """Round 27: how one spiral number is made, z = 3 + 11i and L = 4, on a logarithmic radius."""
    a, b, L = 3, 11, 4
    pw = {1: (a, b)}
    x, y = a, b
    k = 1
    while k < L:                                              # z^2, z^4 by squaring
        x, y = x * x - y * y, 2 * x * y
        k *= 2
        pw[k] = (x, y)
    u, v = pw[L]
    N = u * u + (v - 1) ** 2
    data["spiral_how"] = {"a": a, "b": b, "L": L, "powers": {str(k): list(p) for k, p in pw.items()}, "N": N, "norm": a * a + b * b}
    th, r1 = math.atan2(b, a), math.log10(math.hypot(a, b))
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    for rr in (1, 2, 3, 4):                                   # circles |w| = 10, 100, 1,000, 10,000
        t = [i / 200 * 2 * math.pi for i in range(201)]
        ax.plot([rr * math.cos(s) for s in t], [rr * math.sin(s) for s in t], color=GRID, linewidth=0.8, zorder=1)
        ax.text(rr * math.cos(math.radians(-25)), rr * math.sin(math.radians(-25)), f"|w| = {10 ** rr:,}", fontsize=7.5, color=MUTED, ha="center", va="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
    ax.axhline(0, color=AXIS, linewidth=0.8, zorder=1)
    ax.axvline(0, color=AXIS, linewidth=0.8, zorder=1)
    ts = [i / 100 * (L + 0.15) for i in range(101)]
    ax.plot([t * r1 * math.cos(t * th) for t in ts], [t * r1 * math.sin(t * th) for t in ts], color=NEUTRAL, linewidth=2, zorder=2,
            label="the spiral through the powers of z")
    sgn = lambda s: f"− {abs(s):,}" if s < 0 else f"+ {s:,}"
    num = lambda s: f"−{abs(s):,}" if s < 0 else f"{s:,}"
    names = {1: f"z = {a} + {b}i", 2: f"z² = {num(pw[2][0])} {sgn(pw[2][1])}i", 4: f"z⁴ = {num(u)} {sgn(v)}i"}
    offs = {1: (10, 4), 2: (-10, 8), 4: (10, -4)}
    for k, (px, py) in pw.items():
        r, ang = math.log10(math.hypot(px, py)), math.atan2(py, px)
        X, Y = r * math.cos(ang), r * math.sin(ang)
        ax.scatter([X], [Y], s=60, color=BLUE if k < L else ORANGE, edgecolor="white", linewidth=1.2, zorder=3)
        ax.annotate(names[k], (X, Y), xytext=offs[k], textcoords="offset points", ha="left" if offs[k][0] > 0 else "right", va="center", fontsize=9, color=INK)
    chain = (f"z → z² → z⁴ → subtract i: {u:,} {sgn(v - 1)}i\n"
             f"→ squared size N = {u:,}² + {abs(v - 1):,}² = {N:,}" + (" (prime)" if is_prime(N) else ""))
    ax.text(0.0, -0.13, chain, transform=ax.transAxes, fontsize=9, color=INK, ha="left", va="top")
    ax.set_aspect("equal")
    ax.set_xlim(-4.6, 4.6)
    ax.set_ylim(-4.6, 4.6)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.set_title("Powers of z drawn with radius log₁₀|w|: each squaring doubles the angle and the radius", fontsize=9, color=INK2)
    ax.legend(loc="upper left", fontsize=8.5)
    save(fig, "fig_spiral_how.png")


def fig_neighbours(data):
    """Round 29: the neighbour rule. Two neighbours on the line; four on the square grid; six on the triangular grid."""
    u, v = 8188, -14784                                       # z^4 for z = 3 + 11i
    pi = (u, v - 1)
    nb = [("π + i = z⁴", (u, v)), ("π + 1", (u + 1, v - 1)), ("π − 1", (u - 1, v - 1)), ("π − i", (u, v - 2))]
    N = pi[0] ** 2 + pi[1] ** 2
    rows = [(n, p[0] ** 2 + p[1] ** 2) for n, p in nb]
    data["neighbours"] = {"N": N, "pi": list(pi), "neighbour_norms": {n: m for n, m in rows}}
    fig = plt.figure(figsize=(6.8, 3.7))
    gs = fig.add_gridspec(2, 3, height_ratios=[2.2, 0.8], hspace=0.05, wspace=0.25)
    ax1, ax2, ax3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[0, 2])
    for ax in (ax1, ax2, ax3):
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)
    # the number line
    ax1.plot([-2.2, 2.2], [0, 0], color=AXIS, linewidth=1.2)
    for xx, lab, c in ((-1, "N − 1", AQUA), (0, "N", ORANGE), (1, "N + 1", AQUA)):
        ax1.scatter([xx], [0], s=80 if xx == 0 else 55, color=c, edgecolor="white", linewidth=1.2, zorder=3)
        ax1.text(xx, -0.45, lab, ha="center", va="top", fontsize=9)
    ax1.set_xlim(-2.4, 2.4)
    ax1.set_ylim(-1.6, 1.6)
    ax1.set_title("Whole numbers:\ntwo neighbours", fontsize=9, color=INK2)
    # the square grid
    for i in range(-2, 3):
        for j in range(-2, 3):
            ax2.scatter([i], [j], s=10, color=NEUTRAL, zorder=2)
    for (dx, dy), lab in (((1, 0), "π + 1"), ((-1, 0), "π − 1"), ((0, 1), "π + i"), ((0, -1), "π − i")):
        ax2.plot([0, dx], [0, dy], color=AQUA, linewidth=1.5, zorder=2)
        ax2.scatter([dx], [dy], s=55, color=AQUA, edgecolor="white", linewidth=1.2, zorder=3)
    ax2.scatter([0], [0], s=80, color=ORANGE, edgecolor="white", linewidth=1.2, zorder=4)
    ax2.text(0.22, -0.22, "π", fontsize=10, ha="left", va="top")
    ax2.set_xlim(-2.5, 2.5)
    ax2.set_ylim(-2.5, 2.5)
    ax2.set_title("Square grid x² + y²:\nfour neighbours", fontsize=9, color=INK2)
    # the triangular grid
    h = math.sqrt(3) / 2
    for i in range(-3, 4):
        for j in range(-2, 3):
            X, Y = i + 0.5 * j, h * j
            if abs(X) <= 2.4:
                ax3.scatter([X], [Y], s=10, color=NEUTRAL, zorder=2)
    for kk in range(6):
        X, Y = math.cos(kk * math.pi / 3), math.sin(kk * math.pi / 3)
        ax3.plot([0, X], [0, Y], color=AQUA, linewidth=1.5, zorder=2)
        ax3.scatter([X], [Y], s=55, color=AQUA, edgecolor="white", linewidth=1.2, zorder=3)
    ax3.scatter([0], [0], s=80, color=ORANGE, edgecolor="white", linewidth=1.2, zorder=4)
    ax3.text(0.0, -0.3, "π", fontsize=10, ha="center", va="top")
    ax3.set_xlim(-2.5, 2.5)
    ax3.set_ylim(-2.5, 2.5)
    ax3.set_title("Triangular grid x² + xy + y²:\nsix neighbours", fontsize=9, color=INK2)
    # the real example
    axt = fig.add_subplot(gs[1, :])
    axt.axis("off")
    lines = [f"Example: z = 3 + 11i, π = z⁴ − i = {pi[0]:,} − {abs(pi[1]):,}i,  N = Norm(π) = {N:,} (prime)."]
    lines.append("Norms of the four neighbours of π, which are the four point counts of y² = x³ − kx modulo N:")
    lines.append("     ".join(f"{n}: {m:,}" for n, m in rows))
    lines.append("The neighbour π + i = z⁴ has norm 130⁴ = 285,610,000, completely factored: that is what makes N provable.")
    axt.text(0.0, 0.95, "\n".join(lines), transform=axt.transAxes, fontsize=8.3, va="top", ha="left", color=INK, linespacing=1.6)
    save(fig, "fig_neighbours.png")


GRID_NAMES = [("square (x^2 + y^2)", "x² + y² (square)", None), ("triangular (x^2 + xy + y^2)", "x² + xy + y² (triangular)", None),
              ("x^2 + 2y^2", "x² + 2y²", None), ("x^2 + xy + 2y^2", "x² + xy + 2y²", 2), ("x^2 + xy + 3y^2", "x² + xy + 3y²", 3),
              ("x^2 + xy + 5y^2", "x² + xy + 5y²", 5), ("x^2 + xy + 11y^2", "x² + xy + 11y²", 11), ("x^2 + xy + 17y^2", "x² + xy + 17y²", 17),
              ("x^2 + xy + 41y^2", "x² + xy + 41y²", 41)]


def fig_grids(data):
    """Round 29 (38D): primes below 10^40 at L = 8 on each grid, and their richness."""
    if not have("neighbour_lab.json"):
        return
    d = load("neighbour_lab.json").get("38D")
    if not d:
        return
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    names = [g for g in GRID_NAMES if g[0] in d]
    y = list(range(len(names)))[::-1]
    top = max(d[g[0]]["primes"] for g in names)
    for yi, (key, lab, m) in zip(y, names):
        r = d[key]
        c = ORANGE if m else BLUE
        if r["primes"] == 0:
            ax.text(top * 0.01, yi, "always factors: no primes", va="center", fontsize=8.5, color=INK2, style="italic")
            continue
        ax.barh([yi], [r["primes"]], height=0.6, color=c)
        ax.text(r["primes"] + top * 0.01, yi, f"{r['primes']:,}, richness {r['richness']:.2f}", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([lab + (f"   (Euler's {m})" if m else "") for _, lab, m in names], fontsize=8.5)
    ax.set_xlim(0, top * 1.45)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("Primes N(z) below 10^40 with L = 8")
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=BLUE, label="square and triangular grids"), Patch(color=ORANGE, label="grids of Euler's lucky numbers m: x² + xy + m·y²")],
              loc="lower right", fontsize=8)
    save(fig, "fig_grids.png")


def fig_family_compare(data):
    """Rounds 27 and the deep search (36B, 36F): primes in the same size range for three families at L = 8."""
    if not have("spiral_lab.json"):
        return
    s = load("spiral_lab.json")
    if "36B" not in s or "36F" not in s:
        return
    B, F = s["36B"], s["36F"]
    rows = [("One-variable shape a^16 + 1", B["one_variable_primes_same_range"], NEUTRAL),
            ("Two-base family a^16 + b^16\n(Björn and Riesel, 1998)", F["primes"], AQUA),
            ("Spiral formula |z^8 − i|²", B["spiral_primes"], BLUE)]
    data["family_compare"] = [{"family": n.replace("\n", " "), "primes": p} for n, p, _ in rows]
    fig, ax = plt.subplots(figsize=(6.6, 2.7))
    y = list(range(len(rows)))[::-1]
    for yi, (n, p, c) in zip(y, rows):
        ax.barh([yi], [p], height=0.55, color=c)
        ax.text(p * 1.15, yi, f"{p:,}", va="center", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(10, 2e6)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.5)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("Primes with values up to 2,000^16 (log scale)")
    ax.grid(axis="y", visible=False)
    ax.text(1.0, -0.42, "Only the spiral formula comes with a built-in proof for its primes.", transform=ax.transAxes, ha="right", fontsize=8.5, color=INK2)
    save(fig, "fig_family_compare.png")


def fig_proof_curves(data):
    """Round 29 (38C): how many random curves a proof needed, on average and at most, in each grid."""
    if not have("neighbour_lab.json"):
        return
    d = load("neighbour_lab.json").get("38C")
    if not d:
        return
    names = [g for g in GRID_NAMES if g[0] in d]
    fig, ax = plt.subplots(figsize=(6.6, 3.7))
    y = list(range(len(names)))[::-1]
    for yi, (key, lab, m) in zip(y, names):
        r = d[key]
        if not r.get("primes"):
            ax.text(0.2, yi, "no primes, so no proofs", va="center", fontsize=8.5, color=INK2, style="italic")
            continue
        ax.barh([yi], [r["average_curves"]], height=0.6, color=ORANGE if m else BLUE)
        ax.scatter([r["most_curves"]], [yi], marker="|", s=120, color=INK2, zorder=3)
        ax.text(r["most_curves"] + 0.6, yi, f"average {r['average_curves']:.1f}, most {r['most_curves']}", va="center", fontsize=8.3, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([lab for _, lab, _ in names], fontsize=8.5)
    ax.set_xlim(0, 46)
    ax.set_xlabel("Random curves tried before a proof succeeded (bar: average; tick: the most)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig_proof_curves.png")


def fig_wheel(data):
    """Round 28: time to make the primes with the present maker and the wheel maker."""
    if not have("gpu_wheel.json"):
        return
    w = load("gpu_wheel.json")
    if "time_old" in w and "time_new" in w:                   # the fair comparison of test 37B
        a, b = w["time_old"], w["time_new"]
        rows = [("Present maker (round 23)", a["seconds"], a["seconds_sieve"], a["seconds_pack"]), ("Wheel maker (round 28)", b["seconds"], b["seconds_sieve"], b["seconds_pack"])]
        span, fair = "10^9 to 10^11", True
    elif "count" in w and have("gpu_trillion_1e12.json"):
        s = [x for x in load("gpu_trillion_1e12.json")["stages"] if x["to"] == 10 ** 12][0]
        c = [r for r in w["count"]["rows"] if r["to"] == 10 ** 12][-1]
        rows = [("Present maker (round 23)", s["seconds_sieve"] + s["seconds_pack"], s["seconds_sieve"], s["seconds_pack"]),
                ("Wheel maker (round 28)", c["seconds_sieve"] + c["seconds_pack"], c["seconds_sieve"], c["seconds_pack"])]
        span, fair = "10^9 to 10^12", False
    else:
        return
    data["wheel_figure"] = {"fair": fair, "span": span, "rows": [{"maker": n, "seconds": round(t, 1)} for n, t, _, _ in rows]}
    fig, ax = plt.subplots(figsize=(6.6, 2.4))
    y = [1, 0]
    for yi, (n, t, si, pa) in zip(y, rows):
        ax.barh([yi], [si], height=0.55, color=BLUE, label="sieving" if yi == 1 else None)
        ax.barh([yi], [pa], left=[si], height=0.55, color=AQUA, label="packing the list" if yi == 1 else None)
        ax.text(t + max(r[1] for r in rows) * 0.015, yi, f"{t:,.1f} s", va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.5)
    ax.set_xlim(0, max(r[1] for r in rows) * 1.18)
    ax.set_xlabel(f"Seconds to make every prime from {span}" + ("" if fair else " (wheel maker timed on a shared card)"))
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=8)
    save(fig, "fig_wheel.png")


def fig_roof30k(data):
    """Round 26 (35D): the largest roof-formula probable primes, by round. Drawn only once the 30,209-digit hunt has a confirmed prime."""
    if not have("gpu_roof_ntt3136.json"):
        return
    h = load("gpu_roof_ntt3136.json")
    if "35D" not in h or not any(p.get("confirmed") for p in h.get("primes", [])):
        return
    rows = [("Round 15: 1,002 digits", 1002), ("Rounds 16 and 17: 10,019 digits", 10019), (f"Round 26: {h['digits']:,} digits", h["digits"])]
    fig, ax = plt.subplots(figsize=(6.6, 2.4))
    y = [2, 1, 0]
    for yi, (n, dg) in zip(y, rows):
        ax.barh([yi], [dg], height=0.55, color=BLUE if yi else ORANGE)
        ax.text(dg * 1.01 + 200, yi, f"{dg:,}", va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.5)
    ax.set_xlim(0, h["digits"] * 1.18)
    ax.set_xlabel("Digits of the largest probable prime 2^b − (n² + n + A) found")
    ax.grid(axis="y", visible=False)
    save(fig, "fig_roof30k.png")


def fig_spiral_hunt(data):
    """Rounds 30 and 31: the quarter-rings of candidates on the grid, the batch tested, and the primes found."""
    if not have("spiral_sieved_4096.npz", "gpu_spiral4096.json", "gpu_spiral.json"):
        return
    import numpy as np
    g = load("gpu_spiral.json")
    h = load("gpu_spiral4096.json")
    z4 = np.load(os.path.join(RES, "spiral_sieved_4096.npz"))
    a4, b4 = z4["a"], z4["b"]
    n4 = h["tested"]
    fig, ax = plt.subplots(figsize=(6.4, 6.0))
    rings = [("4096", g.get("sieve_4096"), BLUE)]
    h8 = load("gpu_spiral8192.json") if have("gpu_spiral8192.json") else None
    if have("spiral_sieved_8192.npz") and "sieve_8192" in g:
        z8 = np.load(os.path.join(RES, "spiral_sieved_8192.npz"))
        rings.append(("8192", g["sieve_8192"], AQUA))
        ax.scatter(z8["a"], z8["b"], s=0.15, color=NEUTRAL, linewidths=0, rasterized=True, zorder=1)
        if h8 and "40B" in h8:
            n8 = h8["tested"]
            ax.scatter(z8["a"][:n8], z8["b"][:n8], s=0.4, color=AQUA, linewidths=0, rasterized=True, zorder=2,
                       label=f"L = 8,192: the {n8:,} candidates tested (round 31)")
    ax.scatter(a4, b4, s=0.15, color=NEUTRAL, linewidths=0, rasterized=True, zorder=1)
    ax.scatter(a4[:n4], b4[:n4], s=0.4, color=BLUE, linewidths=0, rasterized=True, zorder=2)
    t = [i / 200 * math.pi / 2 for i in range(201)]
    for key, s, c in rings:
        if not s:
            continue
        for r2 in s["norm_range"]:
            r = math.sqrt(r2)
            ax.plot([r * math.cos(u) for u in t], [r * math.sin(u) for u in t], color=INK2, linewidth=0.8, zorder=3)
        rm = math.sqrt(sum(s["norm_range"]) / 2)
        ang = math.radians(62 if key == "4096" else 55)
        ax.text(rm * math.cos(ang), rm * math.sin(ang), f"L = {int(key):,}\n{s['digits'][0]:,} to {s['digits'][1]:,} digits",
                ha="center", va="center", fontsize=8.5, color=INK, bbox=dict(facecolor="white", edgecolor="none", pad=1.5), zorder=5)
    marks = [(p["a"], p["b"]) for p in h["primes"] if p.get("proven")]
    ax.scatter([m[0] for m in marks], [m[1] for m in marks], s=70, marker="*", color=ORANGE, edgecolor=INK, linewidth=0.5, zorder=6,
               label=f"the {len(marks)} proven primes of round 30")
    if h8 and "40B" in h8:
        m8 = [(p["a"], p["b"]) for p in h8["primes"] if p.get("proven")]
        if m8:
            ax.scatter([m[0] for m in m8], [m[1] for m in m8], s=70, marker="D", color=YELLOW, edgecolor=INK, linewidth=0.5, zorder=6,
                       label=f"the {len(m8)} proven prime{'s' if len(m8) > 1 else ''} of round 31")
    ax.set_aspect("equal")
    ax.set_xlim(0, 1060)
    ax.set_ylim(0, 1060)
    ax.set_xlabel("a")
    ax.set_ylabel("b")
    ax.grid(False)
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], linestyle="none", marker="s", markersize=6, color=NEUTRAL, label="candidates left by the sieve"),
          Line2D([], [], linestyle="none", marker="s", markersize=6, color=BLUE, label=f"L = 4,096: the {n4:,} candidates tested (round 30)")]
    if h8 and "40B" in h8:
        hs.append(Line2D([], [], linestyle="none", marker="s", markersize=6, color=AQUA, label=f"L = 8,192: the {h8['tested']:,} candidates tested (round 31)"))
    hs.append(Line2D([], [], linestyle="none", marker="*", markersize=10, color=ORANGE, markeredgecolor=INK, markeredgewidth=0.5, label=f"the {len(marks)} proven primes of round 30"))
    if h8 and "40B" in h8 and any(p.get("proven") for p in h8["primes"]):
        hs.append(Line2D([], [], linestyle="none", marker="D", markersize=7, color=YELLOW, markeredgecolor=INK, markeredgewidth=0.5, label="the proven primes of round 31"))
    ax.legend(handles=hs, loc="upper right", fontsize=7.8, frameon=True, facecolor="white", edgecolor=GRID)
    data["spiral_hunt"] = {"tested_4096": int(n4), "left_4096": int(len(a4)), "primes_4096": [list(m) for m in marks]}
    save(fig, "fig_spiral_hunt.png")


def fig_spiral_proofs(data):
    """Round 30 (39D) against 39F (iii): curves tried and minutes per proof for the six 24,000-digit primes."""
    if not have("spiral_proof.json", "gpu_spiral4096.json"):
        return
    six = load("spiral_proof.json").get("six")
    if not six or "rows" not in six:
        return
    old = {(p["a"], p["b"]): p for p in load("gpu_spiral4096.json")["primes"]}
    rows = [(r, old.get((r["a"], r["b"]))) for r in six["rows"]]
    rows = [(r, o) for r, o in rows if o]
    if not rows:
        return
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 3.2), sharey=True)
    y = list(range(len(rows)))[::-1]
    labels = [f"{r['a']} + {r['b']}i" for r, _ in rows]
    h = 0.36
    ax1.barh([v + h / 2 for v in y], [o["curves_tried"] for _, o in rows], height=h, color=NEUTRAL, label="random curves (39D)")
    ax1.barh([v - h / 2 for v in y], [r["curves"] for r, _ in rows], height=h, color=BLUE, label="the plain curve (39F)")
    ax2.barh([v + h / 2 for v in y], [o["proof_seconds"] / 60 for _, o in rows], height=h, color=NEUTRAL)
    ax2.barh([v - h / 2 for v in y], [r["seconds"] / 60 for r, _ in rows], height=h, color=BLUE)
    ax1.set_yticks(y)
    ax1.set_yticklabels([f"z = {s}" for s in labels], fontsize=8.5)
    ax1.set_xlabel("Curves tried")
    ax2.set_xlabel("Minutes for the proof")
    for ax in (ax1, ax2):
        ax.grid(axis="y", visible=False)
    ax1.set_xticks(range(0, max(o["curves_tried"] for _, o in rows) + 2, 2))
    handles, names = ax1.get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", ncol=2, fontsize=7.8, frameon=False)     # above both panels, clear of the bars
    fig.subplots_adjust(top=0.88)
    data["spiral_proofs"] = [{"a": r["a"], "b": r["b"], "curves_old": o["curves_tried"], "curves_new": r["curves"],
                              "minutes_old": round(o["proof_seconds"] / 60, 1), "minutes_new": round(r["seconds"] / 60, 1)} for r, o in rows]
    save(fig, "fig_spiral_proofs.png")


def fig_spiral_tuned(data):
    """Round 32 (41D): tests a second before and after tuning the spiral arithmetic, with the roof formula for comparison."""
    if not have("gpu_spiral2.json"):
        return
    d = load("gpu_spiral2.json")
    r = d.get("rate", {})
    if not all(k in r for k in ("old_4096", "new_4096", "roof_4096")) or "41D" not in d:
        return
    groups = [("About 24,000 digits", [("Roof formula", r["roof_4096"], NEUTRAL), ("Spiral, before tuning", r["old_4096"], NEUTRAL),
                                         ("Spiral, tuned", r["new_4096"], BLUE)])]
    if "old_8192" in r and "new_8192" in r:
        groups.append(("About 46,000 digits", [("Spiral, before tuning", r["old_8192"], NEUTRAL), ("Spiral, tuned", r["new_8192"], BLUE)]))
    fig, axes = plt.subplots(1, len(groups), figsize=(6.8, 2.6), gridspec_kw={"width_ratios": [1.25, 1][:len(groups)]})
    axes = [axes] if len(groups) == 1 else list(axes)
    for ax, (title, bars) in zip(axes, groups):
        y = list(range(len(bars)))[::-1]
        vals = [b[1]["tests_per_second"] for b in bars]
        ax.barh(y, vals, height=0.55, color=[b[2] for b in bars])
        for yy, v in zip(y, vals):
            ax.text(v + max(vals) * 0.02, yy, f"{v:.2f}", va="center", fontsize=8.5)
        ax.set_yticks(y)
        ax.set_yticklabels([b[0] for b in bars], fontsize=8.5)
        ax.set_xlim(0, max(vals) * 1.18)
        ax.set_xlabel("Tests a second (8,192 candidates at once)")
        ax.set_title(title, fontsize=9.5)
        ax.grid(axis="y", visible=False)
    fig.tight_layout()
    data["spiral_tuned_fig"] = True
    save(fig, "fig_spiral_tuned.png")


def fig_wide_spiral(data):
    """Round 43: the sizes the spiral formula can reach with one transform word for each digit and with two, and what the second word costs."""
    if not have("gpu_spiral_wide.json"):
        return
    d = load("gpu_spiral_wide.json")
    r = d.get("rate", {})
    if "53D" not in d or "tuned_4096_same_day" not in r:
        return
    lg = math.log10
    old_max = lambda L: (((1 << 31) - (1 << 26)) * 2) // L          # gpu_spiral.py
    new_max = lambda L: (1 << 59) // L                              # gpu_spiral_wide.py
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"width_ratios": [1.45, 1]})
    # left: sizes
    for L in (2048, 4096, 8192):
        lo, hi = L * lg(old_max(L) // 2), L * lg(old_max(L))
        ax.barh(1, hi - lo, left=lo, height=0.42, color=INK2)
        ax.text((lo + hi) / 2, 1.33, f"near {round(hi / 1000)},000", ha="center", fontsize=8, color=INK2)
    run = {2048: True, 4096: True, 8192: False}                     # lengths the wide program has been run at
    edge = 1024 * lg(new_max(1024))
    for L in (2048, 4096, 8192):
        hi = L * lg(new_max(L))
        ax.barh(0, hi - edge, left=edge, height=0.42, color=BLUE if run[L] else "white", edgecolor="white" if run[L] else BLUE,
                linewidth=2.0 if run[L] else 1.0, hatch=None if run[L] else "////")
        ax.text(math.sqrt(edge * hi), -0.36, f"length {L:,}" + ("" if run[L] else "\n(not run yet)"), ha="center", va="top", fontsize=8, color=INK2)
        edge = hi
    marks = [(r[k]["digits"], "timed") for k in r if k != "tuned_4096_same_day"]
    proven = [p["digits"] for p in d.get("53E", {}).get("primes", []) if p.get("proven")]
    ax.scatter([m[0] for m in marks], [0] * len(marks), s=26, color="white", edgecolor=INK, linewidth=1.0, zorder=5, label="speed timed")
    if proven:
        ax.scatter(proven, [0] * len(proven), s=70, marker="*", color=YELLOW, edgecolor=INK, linewidth=0.6, zorder=6, label="proven prime")
    ax.set_xscale("log")
    ax.set_xlim(11000, 125000)
    ax.set_xticks([12000, 20000, 30000, 50000, 80000, 120000])
    ax.set_xticklabels(["12,000", "20,000", "30,000", "50,000", "80,000", "120,000"], fontsize=8)
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_ylim(-1.0, 1.75)
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["Two words\nfor each digit", "One word\n(until now)"], fontsize=8.5)
    ax.set_xlabel("Size of the number (digits)")
    ax.set_title("Sizes the spiral formula can reach", fontsize=9.5)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper right", fontsize=7.5, handletextpad=0.3, borderaxespad=0.1)
    # right: speed
    tuned = [(r["tuned_4096_same_day"]["digits"], r["tuned_4096_same_day"]["tests_per_second"])]
    if have("gpu_spiral2.json"):
        o = load("gpu_spiral2.json").get("rate", {})
        if "new_8192" in o:
            tuned.append((o["new_8192"]["digits"], o["new_8192"]["tests_per_second"]))
    wide = sorted((r[k]["digits"], r[k]["tests_per_second"]) for k in r if k != "tuned_4096_same_day")
    bx.plot([t[0] for t in tuned], [t[1] for t in tuned], "o-", color=INK2, markersize=6, linewidth=1.2, label="One word (tuned)")
    bx.plot([t[0] for t in wide], [t[1] for t in wide], "o-", color=BLUE, markersize=6, linewidth=1.2, label="Two words")
    for x, y in tuned:
        bx.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(7, 4), fontsize=8, color=INK2)
    for x, y in wide:
        bx.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(-6, -12), ha="right", fontsize=8, color=INK)
    bx.set_xscale("log")
    bx.set_yscale("log")
    bx.set_xlim(21000, 52000)
    bx.set_ylim(1.6, 14)
    bx.set_xticks([25000, 35000, 47000])
    bx.set_xticklabels(["25,000", "35,000", "47,000"], fontsize=8)
    bx.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    bx.set_yticks([2, 3, 5, 10])
    bx.set_yticklabels(["2", "3", "5", "10"])
    bx.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    bx.set_xlabel("Size of the number (digits)")
    bx.set_ylabel("Tests a second")
    bx.set_title("What the second word costs", fontsize=9.5)
    bx.legend(loc="upper right", fontsize=7.5)
    fig.tight_layout()
    data["wide_fig"] = True
    save(fig, "fig_wide_spiral.png")


def fig_step_speed(data):
    """Round 45 (55D): the step-changing spiral's test with the old arithmetic and with McLaughlin's, at two sizes."""
    if not have("gpu_step2.json"):
        return
    d = load("gpu_step2.json")
    if "55D" not in d:
        return
    v = d["55D"]
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.5))
    for ax, m in zip(axes, ("1500", "3300")):
        row = v[m]
        bars = [("Six long transforms\n(round 39)", row["old"], NEUTRAL), ("Seven short transforms\n(round 45)", row["new"], BLUE)]
        y = [1, 0]
        ax.barh(y, [b[1] for b in bars], height=0.55, color=[b[2] for b in bars])
        for yy, b in zip(y, bars):
            ax.text(b[1] + row["new"] * 0.02, yy, f"{b[1]:.2f}", va="center", fontsize=8.5)
        ax.set_yticks(y)
        ax.set_yticklabels([b[0] for b in bars], fontsize=8.5)
        ax.set_xlim(0, row["new"] * 1.2)
        ax.set_xlabel("Tests a second (4,096 candidates at once)")
        ax.set_title(f"About {row['digits']:,} digits: {row['ratio']:.1f} times", fontsize=9.5)
        ax.grid(axis="y", visible=False)
    fig.tight_layout()
    data["step_speed_fig"] = True
    save(fig, "fig_step_speed.png")


def main():
    os.makedirs(FIG, exist_ok=True)
    data = {}
    for f in (fig_ladder, fig_size, fig_sieve, fig_speed, fig_woven, fig_published, fig_clusters, fig_gaps, examples, fig_progress, fig_sievegain,
              fig_deepshare, fig_deepgain, fig_transform, fig_bigprime, fig_ecpp, fig_spiral,
              fig_spiral_how, fig_neighbours, fig_grids, fig_family_compare, fig_proof_curves, fig_wheel, fig_roof30k, fig_spiral_hunt, fig_spiral_proofs, fig_spiral_tuned, fig_wide_spiral, fig_step_speed):
        f(data)
    extra = {"benchmark": load("benchmark.json"), "mirror": load("gpu_mirror.json")["rows"],
             "walk": load("primewalk_summary.json"), "poly": load("gpu_factory_poly.json")["rows"]}
    data["cpu_bench"] = [{"label": c["label"].split(" built")[0], "digits": c["digits"],
                          **{("formula" if r["method"] == "Formula" else "formula_sieve" if r["method"].startswith("Formula +")
                              else "random" if r["method"] == "Random" else "std_" + r["method"].split(" to ")[1].replace(",", "")):
                             round(r["primes_per_second"]) for r in c["rows"]}} for c in extra["benchmark"]["cases"]]
    data["mirror"] = [{"digits": r["digits"], "mirror": round(r["mirror_primes_per_second"]),
                       "twod": round(r["gpu_2d_primes_per_second"]), "ratio": round(r["ratio"], 2)} for r in extra["mirror"]]
    data["walk"] = extra["walk"]
    data["poly"] = [{"family": r["family"], "digits": r["digits"], "gpu": round(r["gpu_primes_per_second"]),
                     "cpu": round(r["cpu_own_formula"]), "vs_cpu": round(r["vs_own_cpu"]), "vs_2d": round(r["vs_2d_gpu"], 2)}
                    for r in extra["poly"]]
    sc = load("sieve_compare.json")["rows"]
    data["glance"] = {name: {str(r["sieve_to"]): {"richness": round(r["richness_at_test"], 2), "primes_per_second": round(r["primes_per_second"]),
                                                  "digits": r.get("digits")}
                             for r in sc if r["formula"] == name}
                      for name in ("2D formula", "Roof formula", "Woven, two shapes", "Woven, three shapes", "Woven, four shapes")}
    data["a182"] = str(load("gpu_forced401_seed0.json")["candidates"][0]["A"])
    data["certified_full"] = [
        {"label": r["label"], "constants": [str(c) for c in r["constants"]], "multipliers": r["multipliers"],
         "C_class_number": r["C_class_number"], "C_product_1e6": r["C_product_1e6"],
         "fields": [{"d": str(f["d"]), "h": f"{f['h']:,}", "R": "" if f["regulator"] is None else f"{f['regulator']:.10g}",
                     "L1": f"{f['L1']:.8f}"} for f in r["fields"]]}
        for r in load("certify_woven.json")["rows"]]
    import sys
    sys.path.insert(0, os.path.join(HERE, "..", "formulas"))      # woven2.py lives in formulas/ (2 Dec 2026)
    import woven2
    data["poly8"] = [str(c) for c in woven2.build([247757, 9928954, 25953312847774], [1, 1, 2])]
    for key, name in (("proven", "gpu_proven.json"), ("big", "gpu_big.json"), ("check_big", "check_big.json"),
                      ("deep", "gpu_deep.json"), ("kara", "gpu_kara.json"), ("kara_find", "gpu_kara_find1040.json"),
                      ("race", "cpu_race.json"), ("repeat", "repeat_timings.json"), ("bach", "bach_bound.json"),
                      ("proven_big", "gpu_proven_big1040.json"), ("proven_30k", "gpu_proven_big3136.json"),
                      ("proven_rate", "gpu_proven_big_rate.json"), ("tune", "tune_proven.json"),
                      ("trillion", "gpu_trillion_1e13.json"), ("proven_sieved", "gpu_proven_big1040_sieved.json"),
                      ("ntt", "gpu_ntt.json"), ("ntt_rate", "gpu_proven_ntt_rate.json"), ("ecpp", "ecpp_time.json"),
                      ("roofntt", "gpu_roof_ntt.json"), ("roofntt_30k", "gpu_roof_ntt3136.json"), ("spiral", "spiral_lab.json"),
                      ("neighbour", "neighbour_lab.json"), ("wheel", "gpu_wheel.json"),
                      ("spiral_gpu", "gpu_spiral.json"), ("spiral4096", "gpu_spiral4096.json"), ("spiral_proof", "spiral_proof.json"),
                      ("spiral8192", "gpu_spiral8192.json"), ("spiral8192_found", "gpu_spiral8192_found.json"),
                      ("spiral_tuned", "gpu_spiral2.json"),
                      ("space1", "space_spiral.json"), ("space2", "space_spiral2.json"), ("space3", "space_spiral3.json"),
                      ("tri_between", "triangle_between.json"), ("step", "step_spiral.json"), ("step_proof", "step_proof.json"),
                      ("step_sieve", "gpu_step_sieve.json"), ("gpu_step", "gpu_step.json"), ("pi_primes", "pi_and_primes.json"),
                      ("pattern", "pattern_hunt.json"), ("wave_cost", "wave_cost.json"), ("wide", "gpu_spiral_wide.json"),
                      ("tri_transform", "triangle_transform.json"), ("mclaughlin", "mclaughlin.json"), ("gpu_step2", "gpu_step2.json"),
                      ("space_proof", "space_proof.json"), ("duel", "gpu_duel.json"),
                      ("space_gpu", "gpu_space.json"), ("roof_fold", "roof_fold.json"), ("bench", "bench_established.json"),
                      ("roof_slot", "roof_slot.json"), ("roof_gpu", "gpu_roof_slot.json"), ("mulrate", "gpu_mulrate.json")):
        if os.path.exists(os.path.join(RES, name)):
            data[key] = load(name)
    if os.path.exists(os.path.join(RES, "gpu_under_titanic.json")):
        data["titanic"] = load("gpu_under_titanic.json")
    with open(os.path.join(HERE, "data.json"), "w") as f:
        json.dump(data, f, indent=1)
    print("wrote data.json")


if __name__ == "__main__":
    main()
