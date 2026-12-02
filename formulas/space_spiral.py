"""Round 33: the space spiral, on small numbers (processor only).

    N(z, w) = |z^L - i*w^L|^2,   z = a + bi, w = c + di grid points, L a power of two,
    z and w with no common factor, exactly one of them "even" (a + b even).

Picture: stack one square grid per whole number k. z^k is a spiral rising through the levels, i*w^k a second, tighter one;
N is the squared distance between them at level L. With w = 1 this is the spiral formula of round 27.

Pass/fail criteria are fixed in TESTS.md (round 33, tests 42A to 42D).

  python formulas/space_spiral.py law       42A  the factor law
  python formulas/space_spiral.py rich      42B  as rich as the old formula, with far more candidates
  python formulas/space_spiral.py arith     42C  the same wrap-around arithmetic, with a carry multiplied by w
  python formulas/space_spiral.py proof     42D  does the curve proof survive?
  python formulas/space_spiral.py narrow    42B' and 42C': the same with |w| at most 0.2 |z|
  python formulas/space_spiral.py all
"""
import json
import math
import os
import random
import sys
import time

import gmpy2
from gmpy2 import mpz

import _paths

OUT = os.path.join(_paths.ROOT, "results")
sys.set_int_max_str_digits(0)
I_UNIT = (0, 1)


# ---------- Gaussian integers as pairs ----------
def gmul(x, y):
    return (x[0] * y[0] - x[1] * y[1], x[0] * y[1] + x[1] * y[0])


def gadd(x, y):
    return (x[0] + y[0], x[1] + y[1])


def gsub(x, y):
    return (x[0] - y[0], x[1] - y[1])


def norm(x):
    return x[0] * x[0] + x[1] * x[1]


def nearest(a, n):
    """The whole number nearest a / n (n > 0)."""
    return (2 * a + n) // (2 * n)


def ground(x, y):
    """The grid point nearest x / y."""
    n = norm(y)
    return (nearest(x[0] * y[0] + x[1] * y[1], n), nearest(x[1] * y[0] - x[0] * y[1], n))


def ggcd(x, y):
    while y != (0, 0):
        x, y = y, gsub(x, gmul(ground(x, y), y))
    return x


def gpow2(z, L):
    for _ in range(L.bit_length() - 1):
        z = gmul(z, z)
    return z


def pi_of(z, w, L):
    """z^L - i*w^L as a pair (P, Q)."""
    u, v = gpow2(z, L)
    s, t = gpow2(w, L)
    return (u + t, v - s)


def number(z, w, L):
    return norm(pi_of(z, w, L))


def admissible(z, w):
    return (z[0] + z[1]) % 2 != (w[0] + w[1]) % 2 and norm(ggcd(z, w)) == 1


def record(key, value):
    path = os.path.join(OUT, "space_spiral.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    with open(path, "w") as fh:
        json.dump(d, fh, indent=2)


def random_pair(rng, top, lo_norm=2, ratio=1.0):
    """A random admissible pair in the first quadrant with lo_norm <= |w|^2 and |w| < ratio * |z| (w is not a unit when lo_norm = 2)."""
    while True:
        z = (rng.randrange(1, top), rng.randrange(0, top))
        w = (rng.randrange(1, top), rng.randrange(0, top))
        if lo_norm <= norm(w) < ratio * ratio * norm(z) and admissible(z, w):
            return z, w


# ---------- 42A ----------
def law():
    from cypari import pari
    rng = random.Random(42)
    res, ok = {}, True
    for L, top in ((4, 300000), (8, 440), (16, 18)):
        seen, good, twice, bad, examples = set(), 0, 0, 0, []
        while len(seen) < 1000:
            z, w = random_pair(rng, top)
            if (z, w) in seen:
                continue
            N = number(z, w, L)
            if N >= 10 ** 45 or N < 10 ** 6:
                continue
            seen.add((z, w))
            f = pari(N).factor()
            for p, e in zip([int(x) for x in f[0]], [int(x) for x in f[1]]):
                if p % (4 * L) == 1:
                    good += 1
                elif p % 2 == 1 and p % (2 * L) == 2 * L - 1 and e >= 2:
                    twice += 1
                else:
                    bad += 1
                    examples.append([list(z), list(w), p, e])
        ok &= bad == 0
        res[f"L{L}"] = {"pairs": 1000, "factors_1_mod_4L": good, "factors_minus1_mod_2L_dividing_twice": twice, "exceptions": bad, "examples": examples[:5]}
        print(f"42A  L = {L}: 1,000 pairs factored completely: {good:,} prime factors = 1 (mod {4 * L}), {twice} = -1 (mod {2 * L}) dividing twice, "
              f"exceptions {bad}", flush=True)
    res["42A"] = bool(ok)
    record("law", res)
    print("42A", "PASS" if ok else "FAIL", flush=True)
    return ok


# ---------- 42B ----------
def rich(ratio=1.0, tag="42B", key="rich", seed=4242):
    L, lo, hi, top = 8, 10 ** 30, 10 ** 40, 317
    old_c = old_p = 0
    old_expect = 0.0
    for a in range(1, top):
        for b in range(0, top):
            if (a + b) % 2:
                continue
            N = number((a, b), (1, 0), L)
            if lo <= N <= hi:
                old_c += 1
                old_p += gmpy2.is_prime(N, 20)
                old_expect += 1 / math.log(N)
    rng = random.Random(seed)
    tries = new_c = new_p = 0
    new_expect = 0.0
    while new_c < 100000:
        tries += 1
        z = (rng.randrange(1, top), rng.randrange(0, top))
        w = (rng.randrange(1, top), rng.randrange(0, top))
        if not (2 <= norm(w) < ratio * ratio * norm(z) and admissible(z, w)):
            continue
        N = number(z, w, L)
        if not lo <= N <= hi:
            continue
        new_c += 1
        new_p += gmpy2.is_prime(N, 20)
        new_expect += 1 / math.log(N)
    box = ((top - 1) * top) ** 2
    pairs_estimate = box * new_c / tries
    share_old, share_new = old_p / old_c, new_p / new_c
    rich_old, rich_new = old_p / old_expect, new_p / new_expect
    part1 = abs(share_new - share_old) <= 0.15 * share_old
    part2 = pairs_estimate >= 1000 * old_c
    ok = part1 and part2
    record(key, {"largest_w_over_z_allowed": ratio, "L": L, "range": ["1e30", "1e40"], "old_candidates": old_c, "old_primes": int(old_p), "old_share": share_old,
                    "new_sampled": new_c, "new_primes": int(new_p), "new_share": share_new, "share_ratio": share_new / share_old,
                    "richness_old": rich_old, "richness_new": rich_new, "pairs_in_range_estimate": pairs_estimate,
                    "times_as_many_candidates": pairs_estimate / old_c, tag + "_i": bool(part1), tag + "_ii": bool(part2), tag: bool(ok)})
    print(f"{tag}  L = 8, numbers of 10^30 to 10^40. Old formula: {old_p:,} primes among {old_c:,} candidates (share {share_old:.4f}, richness {rich_old:.2f}). "
          f"Space spiral: {new_p:,} among {new_c:,} sampled pairs (share {share_new:.4f}, richness {rich_new:.2f}); ratio of shares {share_new / share_old:.3f}. "
          f"About {pairs_estimate:.3g} pairs in the range, {pairs_estimate / old_c:,.0f} times as many -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 42C ----------
class Ring:
    """Z[i]/(z^L - i*w^L) = Z/N, with residues written as L digits on the mixed powers z^k * w^(L-1-k)."""

    def __init__(self, z, w, L):
        self.z, self.w, self.L = z, w, L
        P, Q = pi_of(z, w, L)
        self.N = mpz(P * P + Q * Q)
        g = gmpy2.gcd(Q, self.N)
        if g != 1:
            raise ValueError("no map")
        self.J = (-P * gmpy2.invert(Q, self.N)) % self.N       # the image of i
        assert (self.J * self.J + 1) % self.N == 0
        self.zi, self.wi = self.image(z), self.image(w)
        self.scale = gmpy2.invert(gmpy2.powmod(self.wi, L - 1, self.N), self.N)
        self.passes = 0
        self.biggest = 0

    def image(self, g):
        return (g[0] + g[1] * self.J) % self.N

    def value(self, digits):
        """The residue a digit string stands for: sum d_k z^k w^(L-1-k), divided by w^(L-1)."""
        L, tot = self.L, mpz(0)
        zp = [mpz(1)]
        wp = [mpz(1)]
        for _ in range(L - 1):
            zp.append(zp[-1] * self.zi % self.N)
            wp.append(wp[-1] * self.wi % self.N)
        for k, d in enumerate(digits):
            tot += self.image(d) * zp[k] * wp[L - 1 - k]
        return tot * self.scale % self.N

    def carry(self, c, mult=1):
        """Reduce every coefficient to a digit modulo z. A carry enters the next place multiplied by w, and comes back
        from the top to the bottom multiplied by i*w."""
        L, z, w = self.L, self.z, self.w
        c = [(x[0] * mult, x[1] * mult) for x in c]
        inc, passes = (0, 0), 0
        while True:
            passes += 1
            for k in range(L):
                if passes > 1 and inc == (0, 0):
                    self.passes = max(self.passes, passes)
                    return c
                v = gadd(c[k], inc)
                q = ground(v, z)
                c[k] = gsub(v, gmul(q, z))
                inc = gmul(q, w)
            inc = gmul(inc, I_UNIT)
            if passes > 60:
                raise RuntimeError("carry did not settle")

    def mul(self, f, g, mult=1):
        L = self.L
        c = [(0, 0)] * (2 * L - 1)
        for i, x in enumerate(f):
            if x == (0, 0):
                continue
            for j, y in enumerate(g):
                c[i + j] = gadd(c[i + j], gmul(x, y))
        h = [gadd(c[k], gmul(I_UNIT, c[k + L])) if k + L < 2 * L - 1 else c[k] for k in range(L)]   # the wrap X^L = i
        self.biggest = max(self.biggest, max(max(abs(x[0]), abs(x[1])) for x in h))
        return self.carry(h, mult)

    def random_digits(self, rng):
        z, n = self.z, norm(self.z)
        out = []
        for _ in range(self.L):
            v = (rng.randrange(-n, n), rng.randrange(-n, n))
            out.append(gsub(v, gmul(ground(v, z), z)))
        return out

    def fermat3(self):
        """3^(N-1) = 1 (mod N), by this arithmetic: verdict 'every digit of the result minus 1 is zero'."""
        L = self.L
        x = [(1, 0)] + [(0, 0)] * (L - 1)
        e = int(self.N) - 1
        for bit in bin(e)[2:]:
            x = self.mul(x, x, 3 if bit == "1" else 1)
        x[0] = (x[0][0] - 1, x[0][1])
        x = self.carry(x)
        return all(d == (0, 0) for d in x)


def arith(ratio=1.0, tag="42C", key="arith", seed=4243, lo_norm=2):
    """ratio = 1 is test 42C as first written (any w smaller than z); a smaller ratio keeps |w| < ratio * |z|."""
    rng = random.Random(seed)
    res, ok = {"largest_w_over_z_allowed": ratio}, True
    # (i) products
    for L, top in ((8, 300), (16, 60)):
        wrong = done = unsettled = 0
        worst = 0.0
        passes = 0
        ratios = []                                            # |w|/|z| of the pairs whose carry never settled
        while done < 200:
            z, w = random_pair(rng, top, lo_norm, ratio)
            try:
                ring = Ring(z, w, L)
            except ValueError:
                continue
            f, g = ring.random_digits(rng), ring.random_digits(rng)
            try:
                h = ring.mul(f, g)
                wrong += ring.value(h) != ring.value(f) * ring.value(g) % ring.N
                h3 = ring.mul(f, f, 3)
                wrong += ring.value(h3) != 3 * ring.value(f) * ring.value(f) % ring.N
            except RuntimeError:
                unsettled += 1
                ratios.append(math.sqrt(norm(w) / norm(z)))
            worst = max(worst, ring.biggest / (L * norm(z)))
            passes = max(passes, ring.passes)
            done += 1
        ok &= wrong == 0 and unsettled == 0
        res[f"products_L{L}"] = {"pairs": 200, "products_checked": 400, "wrong": int(wrong), "carry_never_settled": unsettled,
                                 "smallest_w_over_z_unsettled": min(ratios, default=None), "largest_coefficient_over_L_norm_z": worst, "most_carry_passes": passes}
        print(f"{tag}(i)   L = {L}: 200 pairs, two products each: {wrong} differ from ordinary arithmetic modulo N; carry never settled for {unsettled} pairs"
              f"{f' (smallest |w|/|z| among them {min(ratios):.2f})' if ratios else ''}; largest coefficient {worst:.2f} x L|z|^2; at most {passes} carry passes", flush=True)
    part3 = all(res[k]["largest_coefficient_over_L_norm_z"] <= 2 for k in ("products_L8", "products_L16"))
    # (ii) verdicts
    L, bad, primes, done, misses = 8, 0, 0, 0, []
    while done < 2000:
        z, w = random_pair(rng, 120, lo_norm, ratio)
        try:
            ring = Ring(z, w, L)
        except ValueError:
            continue
        ref = gmpy2.powmod(3, ring.N - 1, ring.N) == 1
        try:
            got = ring.fermat3()
        except RuntimeError:
            got = None
        primes += ref
        if got != ref:
            bad += 1
            misses.append([list(z), list(w), bool(ref), math.sqrt(norm(w) / norm(z))])
        done += 1
    part2 = bad == 0 and primes > 0
    res["verdicts_L8"] = {"candidates": 2000, "differ": bad, "pass_base_3": int(primes), "misses": misses[:10],
                          "largest_w_over_z_among_misses": max((m[3] for m in misses), default=None)}
    print(f"{tag}(ii)  L = 8: 2,000 candidates: {bad} verdicts differ from GMP or never settled ({primes} pass the base-3 test)"
          f"{f'; smallest |w|/|z| among the misses {min(m[3] for m in misses):.2f}' if misses else ''}", flush=True)
    print(f"{tag}(iii) largest coefficient before carrying is at most 2 x L|z|^2: {part3}", flush=True)
    part1 = all(res[k]["wrong"] == 0 and res[k]["carry_never_settled"] == 0 for k in ("products_L8", "products_L16"))
    ok = part1 and part2 and part3
    res["smallest_w_over_z_among_misses"] = min((m[3] for m in misses), default=None)
    res.update({tag + "_i": bool(part1), tag + "_ii": bool(part2), tag + "_iii": bool(part3), tag: bool(ok)})
    record(key, res)
    print(tag, "PASS" if ok else "FAIL", flush=True)
    return ok


# ---------- 42D ----------
def four_counts(z, w, L):
    P, Q = pi_of(z, w, L)
    N = P * P + Q * Q
    return N, [N + 1 - 2 * P, N + 1 + 2 * P, N + 1 - 2 * Q, N + 1 + 2 * Q]


def proof():
    from cypari import pari
    rng = random.Random(4244)
    # the classical formula for the four twists, checked against PARI on smaller primes
    checked = agree = 0
    while checked < 40:
        z, w = random_pair(rng, 40)
        N, counts = four_counts(z, w, 8)
        if not (10 ** 18 < N < 10 ** 40 and gmpy2.is_prime(N, 25)):
            continue
        g = 2
        while gmpy2.jacobi(g, N) != -1 or pow(g, (N - 1) // 4, N) in (1, N - 1):
            g += 1                                             # a number that is not a square, so 1, g, g^2, g^3 give the four twists
        got = sorted(int(pari(f"ellcard(ellinit([-{pow(g, k, N)}, 0], {N}))")) for k in range(4))
        agree += got == sorted(counts)
        checked += 1
    print(f"42D  the four point counts N + 1 +- 2P, N + 1 +- 2Q equal PARI's on {agree} of {checked} smaller primes", flush=True)
    if agree != checked:
        record("proof", {"formula_check": {"primes": checked, "agree": agree}, "42D": None, "note": "formula check failed; 42D not run"})
        print("42D not run: the formula check failed", flush=True)
        return False
    primes = []
    while len(primes) < 300:
        L = rng.choice((16, 32))
        z = (rng.randrange(1000, 20000), rng.randrange(0, 20000))
        w = (rng.randrange(1, 20000), rng.randrange(0, 20000))
        if not (2 <= norm(w) < norm(z) and admissible(z, w)):
            continue
        N, counts = four_counts(z, w, L)
        if 100 <= len(str(N)) <= 300 and gmpy2.is_prime(N, 25):
            primes.append((z, w, L, N, counts))
    enough, best_share = 0, []
    for z, w, L, N, counts in primes:
        free = norm(z) * norm(w)
        for u in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            free *= norm(gsub(z, gmul(u, w)))
        ps = [int(p) for p in pari(free).factor()[0]]
        bound = (gmpy2.iroot(mpz(N), 4)[0] + 2) ** 2
        top_part = 1
        for M in counts:
            part, rest = 1, M
            for p in ps:
                while rest % p == 0:
                    rest //= p
                    part *= p
            top_part = max(top_part, part)
        enough += top_part > bound
        best_share.append(math.log(top_part) / math.log(N) if top_part > 1 else 0.0)
    ok = enough == len(primes)
    best_share.sort()
    record("proof", {"formula_check": {"primes": checked, "agree": agree}, "primes": len(primes), "digits": [min(len(str(p[3])) for p in primes), max(len(str(p[3])) for p in primes)],
                     "with_a_large_enough_known_part": enough, "median_known_part_as_power_of_N": best_share[len(best_share) // 2],
                     "largest_known_part_as_power_of_N": best_share[-1], "needed_power_of_N": 0.5, "42D": bool(ok)})
    print(f"42D  {len(primes)} primes of {min(len(str(p[3])) for p in primes)} to {max(len(str(p[3])) for p in primes)} digits: {enough} have a point count whose "
          f"known part is large enough for a proof; the known part is N^{best_share[len(best_share) // 2]:.3f} at the median and N^{best_share[-1]:.3f} at best "
          f"(N^0.5 is needed) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.perf_counter()
    for name, fn in (("law", law), ("rich", rich), ("arith", arith), ("proof", proof)):
        if cmd in (name, "all"):
            fn()
    if cmd == "narrow":                                        # 42B' and 42C': the second spiral at most a fifth of the first
        rich(0.2, "42B'", "rich_narrow", 4252)
        arith(0.2, "42C'", "arith_narrow", 4253)
    print(f"({time.perf_counter() - t0:.0f}s)")
