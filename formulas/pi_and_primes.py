"""Round 40: the proven links between pi and the primes, checked on this PC. Textbook results, not ours.

  50A  Euler: the product over primes of 1 / (1 - 1/p^2) is pi^2 / 6.
  50B  Euler: the product over odd primes of p / (p - 1) or p / (p + 1), as p leaves 1 or 3 on division by 4, is pi / 4.
  50C  The explicit formula: psi(x) = x - sum over zeta zeros of x^rho / rho - ln(2 pi) - (1/2) ln(1 - 1/x^2),
       where psi(x) climbs by ln p at every power of a prime p.

  python formulas/pi_and_primes.py        runs all three and draws report/figures/fig_pi_primes.png
"""
import json
import math
import os

import numpy as np

import _paths

OUT = os.path.join(_paths.ROOT, "results")


def primes_below(limit):
    sieve = np.ones(limit // 2, dtype=bool)
    sieve[0] = False
    for i in range(1, int(limit ** 0.5) // 2 + 1):
        if sieve[i]:
            sieve[2 * i * (i + 1)::2 * i + 1] = False
    return np.concatenate([[2], 2 * np.nonzero(sieve)[0] + 1]).astype(np.float64)


def main():
    res = {}
    ps = primes_below(10 ** 8)
    # 50A
    logs = -np.log1p(-1.0 / (ps * ps))
    run_a = np.cumsum(logs)
    pi_a = math.sqrt(6 * math.exp(run_a[-1]))
    ok_a = abs(pi_a - math.pi) < 5e-8
    # 50B
    odd = ps[1:]
    chi = np.where(odd % 4 == 1, 1.0, -1.0)
    run_b = np.cumsum(-np.log1p(-chi / odd))
    pi_b = 4 * math.exp(run_b[-1])
    ok_b = abs(pi_b - math.pi) < 5e-4
    print(f"50A  pi from the product over {len(ps):,} primes below 10^8: {pi_a:.10f} (true {math.pi:.10f}), error {abs(pi_a - math.pi):.1e} -> {'PASS' if ok_a else 'FAIL'}", flush=True)
    print(f"50B  pi from the 1-or-3 product: {pi_b:.7f}, error {abs(pi_b - math.pi):.1e} -> {'PASS' if ok_b else 'FAIL'}", flush=True)
    # 50C
    from cypari import pari
    pari.allocatemem(10 ** 9)
    zeros = [float(g) for g in pari("lfunzeros(1, 500)")]

    def psi_true(x):
        tot = 0.0
        for p in ps[:30]:
            pk = p
            while pk <= x:
                tot += math.log(p)
                pk *= p
        return tot

    def psi_waves(x, count):
        lx = math.log(x)
        s = 0.0
        for g in zeros[:count]:
            rho = complex(0.5, g)
            s += 2 * (complex(math.sqrt(x) * math.cos(g * lx), math.sqrt(x) * math.sin(g * lx)) / rho).real
        return x - s - math.log(2 * math.pi) - 0.5 * math.log(1 - 1 / (x * x))

    xs = [n + 0.5 for n in range(2, 100)]
    errs = [abs(psi_waves(x, len(zeros)) - psi_true(x)) for x in xs]
    within = sum(e < 0.35 for e in errs)
    ok_c = sum(errs) / len(errs) < 0.2 and within >= 0.95 * len(xs)
    print(f"50C  {len(zeros)} zeros up to height 500: at {len(xs)} half-way points the average error is {sum(errs) / len(errs):.3f}, the largest {max(errs):.3f}; "
          f"{within} of {len(xs)} within 0.35 -> {'PASS' if ok_c else 'FAIL'}", flush=True)
    res = {"primes_below": 10 ** 8, "primes": len(ps), "pi_from_squares": pi_a, "error_squares": abs(pi_a - math.pi), "50A": bool(ok_a),
           "pi_from_1_or_3": pi_b, "error_1_or_3": abs(pi_b - math.pi), "50B": bool(ok_b),
           "zeros": len(zeros), "first_zero": zeros[0], "points": len(xs), "average_error": sum(errs) / len(errs), "largest_error": max(errs), "within_0.35": within, "50C": bool(ok_c)}
    with open(os.path.join(OUT, "pi_and_primes.json"), "w") as fh:
        json.dump(res, fh, indent=2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, orange, grey, ink = "#2a78d6", "#c7631d", "#b9b6ab", "#333333"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.0), gridspec_kw={"width_ratios": [1, 1.35]})
    pick = np.unique(np.round(np.logspace(0, math.log10(len(ps) - 2), 400)).astype(int))
    ax1.axhline(math.pi, color=ink, lw=1, ls="--")
    ax1.plot(pick + 1, np.sqrt(6 * np.exp(run_a[pick])), color=blue, label="from the squares of the primes")
    ax1.plot(pick + 1, 4 * np.exp(run_b[pick - 1]), color=orange, label="from which side of 4 each prime falls")
    ax1.set_xscale("log")
    ax1.set_ylim(2.6, 3.6)
    ax1.set_xlabel("Number of primes used")
    ax1.set_ylabel("Value obtained for pi")
    ax1.text(1.3, math.pi + 0.02, "pi = 3.14159...", fontsize=9, color=ink)
    ax1.set_title("Pi, worked out from the list of primes alone", fontsize=10)
    ax1.legend(frameon=False, fontsize=8.5, loc="lower right")
    grid = np.linspace(2, 50, 2400)
    ax2.plot(grid, [psi_true(x) for x in grid], color=ink, lw=1.2, label="the primes' staircase (a step at each prime power)")
    ax2.plot(grid, [psi_waves(x, 10) for x in grid], color=grey, lw=1.2, label="formula with 10 waves")
    ax2.plot(grid, [psi_waves(x, len(zeros)) for x in grid], color=blue, lw=1.0, label=f"formula with {len(zeros)} waves")
    ax2.set_xlabel("x")
    ax2.set_ylabel("height of the staircase")
    ax2.set_title("The primes rebuilt from waves; the formula contains ln(2·pi)", fontsize=10)
    ax2.legend(frameon=False, fontsize=8.5, loc="upper left")
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_pi_primes.png")
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print("wrote", out)


if __name__ == "__main__":
    main()
