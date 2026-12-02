"""Round 46: can the space spiral's primes be proven?

    N(z, w) = |z^L - i*w^L|^2 = Norm(pi),  pi = z^L - i*w^L.
    Our proofs need the point count of the curve y^2 = x^3 - x, which is Norm(pi - u) for a unit u, to be mostly factored.

Pass/fail criteria are fixed in TESTS.md (round 46, tests 56A and 56B).

  python formulas/space_proof.py locks     56A: tie w to z by a rule and look for a rule that makes pi - u split into small pieces
  python formulas/space_proof.py ecpp      56B: a general proof (ECPP) of a locked space-spiral prime of about 2,000 digits
"""
import json
import os
import random
import sys
import time

import gmpy2

import _paths
from space_spiral import number

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "space_proof.json")
UNITS = {"1": "1", "-1": "(-1)", "i": "I", "-i": "(-I)"}


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def g(c):
    return f"({c[0]} + {c[1]}*I)"


# ---------- 56A ----------
def locks():
    from cypari import pari
    pari.allocatemem(10 ** 9)
    grid = [(a, b) for a in range(-3, 4) for b in range(-3, 4)]
    cases = [(kind, k, c) for kind in ("z = k*w + c", "w = k*z + c") for k in grid if k != (0, 0) for c in grid]
    t0 = time.perf_counter()
    table, splitters = {}, 0
    for n, (kind, k, c) in enumerate(cases):
        lin = f"({g(k)}*x + {g(c)})"
        small = {}                                             # (L, unit) -> degree in factors of degree 1 or 2
        skip = False
        for L in (4, 8, 16):
            pi = f"({lin}^{L} - I*x^{L})" if kind.startswith("z") else f"(x^{L} - I*{lin}^{L})"
            fp = pari(f"factor({pi}, I)")
            if int(pari.matsize(fp)[0]) != 1 or int(fp[1][0]) != 1 or int(pari.poldegree(fp[0][0])) < L:
                skip = True                                    # pi itself splits (or has dropped in degree): no primes from this lock
                break
            for name, u in UNITS.items():
                f = pari(f"factor({pi} - {u}, I)")
                rows = int(pari.matsize(f)[0])
                small[(L, name)] = sum(int(pari.poldegree(f[0][r])) * int(f[1][r]) for r in range(rows) if int(pari.poldegree(f[0][r])) <= 2)
        if skip:
            splitters += 1
            continue
        for name in UNITS:
            table[(kind, k, c, name)] = [small[(L, name)] for L in (4, 8, 16)]
        if n % 500 == 0:
            print(f"       {n:,} of {len(cases):,} locks ({time.perf_counter() - t0:.0f}s)", flush=True)
    leads = [key for key, v in table.items() if all(2 * d >= L for d, L in zip(v, (4, 8, 16)))]
    best = sorted(table.items(), key=lambda kv: (-kv[1][2], -kv[1][1], -kv[1][0]))[:12]
    with_any = sum(1 for v in table.values() if v[2] > 0)
    res = {"locks_tried": len(cases), "locks_where_pi_itself_splits": splitters, "cases_judged": len(table),
           "cases_with_any_small_factor_at_L16": with_any,
           "best": [{"lock": key[0], "k": list(key[1]), "c": list(key[2]), "unit": key[3], "small_factor_degree_at_L_4_8_16": v} for key, v in best],
           "leads": [{"lock": key[0], "k": list(key[1]), "c": list(key[2]), "unit": key[3]} for key in leads],
           "seconds": time.perf_counter() - t0, "56A": bool(leads)}
    record("locks", res)
    print(f"56A  {len(cases):,} locks tried; {splitters:,} left out because pi itself splits; {len(table):,} cases judged (lock and unit).", flush=True)
    print(f"     cases with any factor of degree 1 or 2 at L = 16: {with_any:,}. Best (degree in small factors at L = 4, 8, 16):", flush=True)
    for key, v in best[:6]:
        print(f"       {key[0]}, k = {key[1]}, c = {key[2]}, unit {key[3]}: {v}", flush=True)
    print(f"     leads (small factors make up half the degree at all three L): {len(leads)} -> {'PASS' if leads else 'FAIL'}", flush=True)
    return bool(leads)


# ---------- 56B ----------
def ecpp(L=256, want_digits=2000):
    from cypari import pari
    sys.set_int_max_str_digits(0)
    rng = random.Random(5602)
    top = int((10 ** (want_digits / L) / 9) ** 0.5 / 1.2) + 2      # Norm(z) = Norm(3w + 1) is about 9 Norm(w)
    t0, tried = time.perf_counter(), 0
    while True:
        w = (rng.randrange(top // 2, top), rng.randrange(1, top))
        z = (3 * w[0] + 1, 3 * w[1])
        N = number(z, w, L)
        tried += 1
        if len(str(N)) >= want_digits - 60 and gmpy2.is_prime(N, 5):
            break
    digits = len(str(N))
    print(f"56B  locked space spiral, L = {L}: w = {w[0]} + {w[1]}i, z = 3w + 1, {digits:,} digits, a probable prime after {tried:,} tries "
          f"({time.perf_counter() - t0:.0f}s). Proving it with ECPP ...", flush=True)
    pari.allocatemem(4 * 10 ** 9)
    t1 = time.perf_counter()
    cert = pari.primecert(int(N))
    proof_secs = time.perf_counter() - t1
    t2 = time.perf_counter()
    valid = bool(pari.primecertisvalid(cert))
    check_secs = time.perf_counter() - t2
    ok = valid and int(cert[0][0]) == int(N) and proof_secs <= 90 * 60
    with open(os.path.join(OUT, "space_proof_certificate.json"), "w") as fh:
        json.dump({"number": f"|z^{L} - i*w^{L}|^2 with w = {w[0]} + {w[1]}i and z = 3w + 1", "digits": digits,
                   "made_by": "PARI/GP primecert (ECPP), version " + str(pari("version()")),
                   "how_to_check": "in PARI/GP: primecertisvalid(certificate) should give 1, and certificate[1][1] is the number",
                   "certificate": str(cert)}, fh)
    record("ecpp", {"L": L, "w": list(w), "z": list(z), "digits": digits, "tries": tried, "proof_seconds": proof_secs, "check_seconds": check_secs,
                    "certificate_valid": valid, "certificate_steps": int(pari.matsize(cert)[1]) if valid else 0, "56B": bool(ok)})
    print(f"56B  proof in {proof_secs / 60:.1f} minutes; certificate valid: {valid} (checked in {check_secs:.0f}s) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- the picture ----------
def picture():
    """Three small primes, one from each shape, each with its four neighbours on the grid. The proof needs a neighbour whose
    size is a product known before any work is done. Draws report/figures/fig_proof_neighbours.png."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from space_spiral import gmul, gpow2, norm
    INK, INK2, MUTED, GRID, NEUTRAL, GREEN, ORANGE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#b9b7ae", "#008300", "#eb6834"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "text.color": INK, "savefig.dpi": 200, "savefig.bbox": "tight",
                         "figure.facecolor": "white"})
    z = (4, 2)
    p = gpow2(z, 4)
    old = (p[0], p[1] - 1)
    q = (1, 0)
    for k in range(4):
        q = gmul(q, (1 + k, 1))
    step = (q[0], q[1] - 1)
    a, b = gpow2((1, 2), 4), gpow2((1, 1), 4)
    space = (a[0] + b[1], a[1] - b[0])
    panels = [("Spiral formula", "z = 4 + 2i, power 4", old, (0, 1), "20 × 20 × 20 × 20"),
              ("Step-changing spiral", "z = 1 + i, four steps", step, (0, 1), "2 × 5 × 10 × 17"),
              ("Space spiral", "z = 1 + 2i, w = 1 + i, power 4", space, None, None)]
    fig, axes = plt.subplots(1, 3, figsize=(8.4, 3.3))
    for ax, (title, sub, pi, lucky, product) in zip(axes, panels):
        assert gmpy2.is_prime(norm(pi))
        ax.set_xlim(-1.75, 1.75)
        ax.set_ylim(-1.9, 1.75)
        ax.set_aspect("equal")
        ax.axis("off")
        for t in (-1, 0, 1):
            ax.plot([-1.45, 1.45], [t, t], color=GRID, linewidth=0.8, zorder=1)
            ax.plot([t, t], [-1.45, 1.45], color=GRID, linewidth=0.8, zorder=1)
        box = lambda colour: dict(boxstyle="round,pad=0.4", facecolor=colour, edgecolor="white", linewidth=1.5)
        ax.text(0, 0, f"{norm(pi):,}", ha="center", va="center", fontsize=8.5, color="white", fontweight="bold", zorder=4, bbox=box(ORANGE))
        ax.text(0.1, -0.36, "prime", ha="left", va="center", fontsize=7.5, color=INK2, zorder=4)
        for u in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = norm((pi[0] + u[0], pi[1] + u[1]))
            good = u == lucky
            ax.text(u[0], u[1], f"{n:,}", ha="center", va="center", fontsize=8.5, color="white" if good else INK, fontweight="bold" if good else "normal",
                    zorder=4, bbox=box(GREEN if good else NEUTRAL))
            if good:
                ax.text(u[0], u[1] + 0.42, "= " + product, ha="center", va="center", fontsize=8.5, color=GREEN, fontweight="bold")
        ax.set_title(title, fontsize=10.5, pad=2)
        ax.text(0, -1.62, sub, ha="center", va="center", fontsize=8, color=MUTED)
        ax.text(0, -1.88, "one neighbour is a product known in advance" if lucky else "no neighbour is a product known in advance",
                ha="center", va="center", fontsize=8, color=GREEN if lucky else INK2)
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_proof_neighbours.png")
    fig.savefig(out)
    record("picture", {"old": {"z": [4, 2], "L": 4, "N": int(norm(old)), "neighbour": int(norm((old[0], old[1] + 1)))},
                       "step": {"z": [1, 1], "steps": 4, "N": int(norm(step)), "neighbour": int(norm((step[0], step[1] + 1)))},
                       "space": {"z": [1, 2], "w": [1, 1], "L": 4, "N": int(norm(space)),
                                 "neighbours": [int(norm((space[0] + u[0], space[1] + u[1]))) for u in ((1, 0), (-1, 0), (0, 1), (0, -1))]}})
    print("wrote", out)


if __name__ == "__main__":
    {"locks": locks, "ecpp": ecpp, "picture": picture}[sys.argv[1] if len(sys.argv) > 1 else "locks"]()
