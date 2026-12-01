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
    sys.path.insert(0, os.path.join(HERE, ".."))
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


def main():
    os.makedirs(FIG, exist_ok=True)
    data = {}
    for f in (fig_ladder, fig_size, fig_sieve, fig_speed, fig_woven, fig_published, fig_clusters, fig_gaps, examples, fig_progress, fig_sievegain,
              fig_deepshare, fig_deepgain, fig_transform, fig_bigprime):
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
    sys.path.insert(0, os.path.join(HERE, ".."))
    import woven2
    data["poly8"] = [str(c) for c in woven2.build([247757, 9928954, 25953312847774], [1, 1, 2])]
    for key, name in (("proven", "gpu_proven.json"), ("big", "gpu_big.json"), ("check_big", "check_big.json"),
                      ("deep", "gpu_deep.json"), ("kara", "gpu_kara.json"), ("kara_find", "gpu_kara_find1040.json"),
                      ("race", "cpu_race.json"), ("repeat", "repeat_timings.json"), ("bach", "bach_bound.json"),
                      ("proven_big", "gpu_proven_big1040.json"), ("proven_30k", "gpu_proven_big3136.json"),
                      ("proven_rate", "gpu_proven_big_rate.json"), ("tune", "tune_proven.json"),
                      ("trillion", "gpu_trillion_1e13.json"), ("proven_sieved", "gpu_proven_big1040_sieved.json"),
                      ("ntt", "gpu_ntt.json"), ("ntt_rate", "gpu_proven_ntt_rate.json")):
        if os.path.exists(os.path.join(RES, name)):
            data[key] = load(name)
    if os.path.exists(os.path.join(RES, "gpu_under_titanic.json")):
        data["titanic"] = load("gpu_under_titanic.json")
    with open(os.path.join(HERE, "data.json"), "w") as f:
        json.dump(data, f, indent=1)
    print("wrote data.json")


if __name__ == "__main__":
    main()
