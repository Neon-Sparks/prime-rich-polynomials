"""Round 11, test 16: GPU search for the last constant of a woven formula.

The earlier constants are fixed. For each prime, an exact root-count table says which residues
of the new constant make the woven formula dodge it. Primes where about half the residues fail
become the two-sided groups and bit patterns; every other prime below 3000 is scored by table.

  python gpu/gpu_woven.py 2 [PAIRINGS]     search the second constant (A1 = 247757)
  python gpu/gpu_woven.py 3 [PAIRINGS]     search the third constant (A1 = 247757, A2 = 9928954)
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

import _paths
import gpu_quadratics as gq
import woven as w
import woven2 as w2
from gpu_quadratics import Search, cp, small_primes

FIXED = {2: ([247757], [1], 1), 3: ([247757, 9928954], [1, 1], 2),      # constants, multipliers, new multiplier
         4: ([247757, 9928954, 25953312847774], [1, 1, 2], 2)}


def root_table_gpu(prev, m, p):
    """Same as woven.root_table, on the GPU: roots of the woven formula for each new constant mod p."""
    xu = cp.arange(p, dtype=cp.int64)[None, :]
    xv = (-m) % p
    rows_per = max(1, int(2e7 // p))                 # large primes are done a block of rows at a time
    out = []
    for lo in range(0, p, rows_per):
        r = cp.arange(lo, min(p, lo + rows_per), dtype=cp.int64)[:, None]
        au = cp.full((r.shape[0], p), prev[0] % p, cp.int64)
        av = cp.zeros((r.shape[0], p), cp.int64)
        for c in prev[1:]:
            t = av * xv % p
            u = (au * xu - r * t) % p
            av = (au * xv + av * xu - t) % p
            au = (u + c % p) % p
        out.append(cp.asnumpy(((au * au - au * av + r * (av * av % p)) % p == 0).sum(axis=1)))
    return np.concatenate(out)


class WovenSearch(Search):
    def __init__(self, prev, m, g1, g2, masks, tables, **kw):
        self.prev, self.m, self.tables = prev, m, tables
        super().__init__(g1, g2, masks, **kw)

    def dodge_a(self, p):
        return self.tables[p] == 0

    def logtab_a(self, p):
        return w.log_local(self.tables[p], p).astype(np.float32)

    def scoring_primes(self, top):
        used = set(self.g1 + self.g1_outer + self.g2 + self.qs)
        return [p for p in small_primes(gq.SCORE_P) if p not in used]


def make(prev, m, total, n2_max=4e6, n1_max=3e7, n_masks=22, mask_bytes=3.0e9):
    primes = small_primes(gq.SCORE_P)
    tables = {p: root_table_gpu(prev, m, p) for p in primes}
    cnt = {p: int((tables[p] == 0).sum()) for p in primes}
    strong = [p for p in primes if 0 < cnt[p] <= 0.6 * p]      # primes where about half the residues fail
    crt, n = [], 1
    for p in strong:
        if n * cnt[p] > total:
            break
        crt.append(p)
        n *= cnt[p]
    rest = strong[len(crt):]
    g2, n2 = [], 1
    while crt and n2 * cnt[crt[0]] <= n2_max:
        n2 *= cnt[crt[0]]
        g2.append(crt.pop(0))
    g1, n1 = [], 1
    while crt and n1 * cnt[crt[0]] <= n1_max:
        n1 *= cnt[crt[0]]
        g1.append(crt.pop(0))
    words = (n2 + 63) // 64
    masks, rows = [], 0
    for p in rest:
        if len(masks) >= n_masks or (rows + p) * words * 8 > mask_bytes:
            break
        masks.append(p)
        rows += p
    s = WovenSearch(prev, m, g1, g2, masks, tables, g1_outer=crt, label=f"woven{len(prev)}")
    keep = math.prod(cnt[q] / q for q in masks)
    s.batch_limit = max(1, int((1 << 22) / (n2 * keep)))       # keep each launch's survivors inside the buffer
    return s


def run(shapes, total=6e13):
    consts, mults, m = FIXED[shapes]
    prev = w2.build(consts, mults)
    t0 = time.perf_counter()
    if shapes >= 4:                                  # the filter primes are sparse here, so look further up
        gq.SCORE_P = 6000
        s = make(prev, m, total, n2_max=2e5, n_masks=26)
    else:
        s = make(prev, m, total)
    print(f"{shapes} woven shapes: fixed constants {consts}, searching the next one below {s.M:.3e} "
          f"({len(str(s.M))} digits)\n  groups {s.g2} x {s.g1} x outer {s.g1_outer}; bit patterns "
          f"{s.qs[0]}..{s.qs[-1]} ({len(s.qs)} primes); {s.pairings:.3e} pairings", flush=True)
    u1, u2, wrap, sc = s.run()
    print(f"sieve+score: {s.sieve_s:.0f}s ({s.pairings / s.sieve_s:.2e} pairings/s), {s.survivors:,} survivors",
          flush=True)
    order = np.argsort(sc)[::-1][:300]
    cands = []
    for i in order:
        a = s.value(u1[i], u2[i], wrap[i])
        poly = w.weave(prev, a, m)
        if w.irreducible(poly):
            cands.append((w2.pari_score(poly, 10 ** 5), a, poly))
    cands.sort(reverse=True)
    rows = []
    with Pool() as pool:
        for _, a, poly in cands[:3]:
            row = w2.report("GPU search", consts + [a], mults + [m], pool, int(s.pairings))
            rows.append(row)
    best = max(rows, key=lambda r: r["richness_300000"])
    a_pass = abs(best["richness_300000"] / best["score_to_1e6"] - 1) <= 0.01
    target = {2: 11.341, 3: 12.480, 4: 13.277}[shapes]
    b_pass = best["richness_300000"] > target
    print(f"16A  score {best['score_to_1e6']:.3f} vs measured {best['richness_300000']:.3f}  -> "
          f"{'PASS' if a_pass else 'FAIL'}")
    print(f"16B  {best['richness_300000']:.3f} vs CPU-searched {target}  -> {'PASS' if b_pass else 'FAIL'}")
    print(f"total {time.perf_counter() - t0:.0f}s")
    with open(os.path.join(gq.OUT, f"gpu_woven{shapes}.json"), "w") as f:
        json.dump({"shapes": shapes, "pairings": int(s.pairings), "sieve_seconds": s.sieve_s, "rows": rows,
                   "16A": bool(a_pass), "16B": bool(b_pass)}, f, indent=2)


if __name__ == "__main__":
    run(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 6e13)
