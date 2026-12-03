"""The package's own tests (TESTS.md, round 54): selftest (64A), resume-test (64B), bigstep (64C).

They need nothing outside the package: the reference arithmetic is gmpy2, and the 256 candidates of 64A (iii) are
written out below.
"""
import json
import math
import os
import random
import subprocess
import sys
import threading
import time
from multiprocessing import Pool

import gmpy2
import numpy as np

from . import plan as planner
from .arith import KINDS, OneWord, P, TwoWord, cp, load_checkpoint, powers, psi_tables, tables
from .numbers import Ring, admissible, ap_primes, digits, gmp_fermat3, product, spiral
from .sieve import Sieves, gather

# 64A (iii): six proven primes at L = 4,096 (round 30, test 39D) and the first 250 other entries of the sieved list
# results/spiral_sieved_4096.npz, all known composite. None of the six is among the first 256 entries of that list.
SIX = [(793, 9), (949, 59), (866, 76), (747, 77), (755, 91), (750, 106)]
OTHER_A = [720, 726, 728, 736, 742, 748, 750, 754, 756, 766, 768, 772, 774, 776, 778, 782, 790, 796, 798, 802, 806, 810, 812, 814, 818, 826, 828,
           832, 836, 844, 846, 848, 852, 854, 858, 864, 868, 870, 874, 878, 882, 888, 890, 892, 894, 896, 906, 908, 912, 922, 928, 940, 942, 944,
           958, 962, 964, 966, 968, 970, 974, 976, 980, 994, 719, 721, 723, 725, 727, 729, 731, 735, 737, 743, 747, 753, 755, 757, 765, 769, 771,
           777, 781, 785, 787, 799, 801, 809, 811, 813, 815, 817, 819, 823, 825, 827, 829, 831, 835, 843, 845, 855, 863, 865, 867, 877, 881, 887,
           889, 893, 895, 897, 901, 915, 917, 927, 931, 933, 943, 945, 957, 959, 965, 967, 969, 975, 979, 985, 989, 993, 995, 999, 1003, 716, 724,
           742, 750, 762, 764, 768, 770, 774, 778, 780, 782, 784, 786, 794, 800, 804, 806, 810, 812, 816, 822, 826, 828, 830, 832, 834, 848, 852,
           864, 870, 874, 878, 880, 882, 884, 892, 896, 902, 908, 910, 918, 920, 922, 946, 952, 956, 958, 970, 982, 986, 988, 994, 996, 998, 1000,
           1006, 713, 725, 727, 733, 735, 737, 749, 751, 755, 759, 761, 763, 765, 769, 771, 773, 775, 781, 785, 787, 797, 803, 807, 815, 821, 833,
           839, 841, 851, 855, 857, 861, 863, 865, 873, 875, 877, 879, 881, 885, 887, 893, 897, 899, 911, 913, 915, 919, 921, 923, 925, 931, 933,
           945, 947, 951, 955, 957, 969, 971]
OTHER_B = [0] * 64 + [1] * 69 + [2] * 59 + [3] * 58


def say(msg):
    print(msg, flush=True)


def record(out, key, value):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "tests.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    with open(path + ".tmp", "w") as fh:
        json.dump(d, fh, indent=2)
    os.replace(path + ".tmp", path)


def free():
    cp.get_default_memory_pool().free_all_blocks()


# ---------- 64A ----------
def exact_steps(f, zs, rng):
    """Squarings, and squarings then times 3, of random digit strings against ordinary arithmetic modulo N."""
    L = f.L
    rings = [Ring(a, b, L) for a, b in zs]
    dr, di, imgs = np.zeros((L, len(zs)), np.int32), np.zeros((L, len(zs)), np.int32), []
    for s, ring in enumerate(rings):
        x = ring.random_element(rng)
        dr[:, s], di[:, s] = x[0], x[1]
        imgs.append(ring.image(*x))
    row = {}
    for triple in (False, True):
        outr, outi, flags = f.step_once([z[0] for z in zs], [z[1] for z in zs], dr.copy(), di.copy(), triple)
        wrong = sum(ring.image(outr[:, s], outi[:, s]) != img * img * (3 if triple else 1) % ring.N for s, (ring, img) in enumerate(zip(rings, imgs)))
        row["square_then_times_3" if triple else "square"] = {"wrong": int(wrong), "unsettled_carries": int((flags == 2).sum()),
                                                             "largest_digit": int(max(np.abs(outr).max(), np.abs(outi).max()))}
    return row, rings


def sample_one(rng, L, top, nmax, count=200):
    zs = []
    while len(zs) < count:
        a, b = rng.randrange(3, top), rng.randrange(1, top)
        if admissible(a, b) and a * a + b * b <= nmax and a != b:
            try:
                Ring(a, b, L)                                  # the map to Z/N needs Im(z^L) - 1 coprime to N; skip the rare z without it
            except AssertionError:
                continue
            zs.append((a, b))
    return zs


def sample_two(rng, L, bits, nmax, count=200):
    centre = math.isqrt(1 << bits)
    zs = []
    while len(zs) < count:
        a, b = centre + rng.randrange(-centre // 4, centre // 4), rng.randrange(1, centre // 2)
        if (a - b) % 2 or a * a + b * b > nmax:
            continue
        try:
            Ring(a, b, L)
        except AssertionError:
            continue
        zs.append((a, b))
    return zs


def part_i():
    ok, res = True, {}
    rng = random.Random(30)
    # the divide-and-conquer map against the old one (L multiplications), so that the reference itself is checked
    r = Ring(901, 3, 256)
    x = r.random_element(rng)
    same = r.image(*x) == r.image_horner(*x)
    ok &= same
    say(f"64A(i)   reference map: divide and conquer equals the old step-by-step map at L = 256: {same}")
    old_tw = [pow(pow(7, (P - 1) // 4096, P), k, P) for k in range(2048)]
    tw, _, _ = tables(12)
    psi = pow(7, (P - 1) // (4 * 4096), P)
    _, _, ps, _ = psi_tables(4096)
    same_t = tw.tolist() == old_tw and ps.tolist() == [pow(psi, k, P) for k in range(4096)]
    ok &= same_t
    say(f"64A(i)   tables at L = 4,096 equal to the old Python-loop tables: {same_t}")
    for name, cls, cases in (("one word", OneWord, ((256, 1500), (4096, 700))), ("two words", TwoWord, ((256, 40), (4096, 47)))):
        rng = random.Random(30 if cls is OneWord else 5300)
        for L, param in cases:
            f = cls(L)
            zs = sample_one(rng, L, param, f.nmax) if cls is OneWord else sample_two(rng, L, param, f.nmax)
            row, rings = exact_steps(f, zs, rng)
            row["digits_of_N"] = int(digits(rings[0].N))
            for op in ("square", "square_then_times_3"):
                good = row[op]["wrong"] == 0 and row[op]["unsettled_carries"] == 0
                ok &= good
                say(f"64A(i)   {name}, L = {L:,}{'' if cls is OneWord else f', a^2 + b^2 near 2^{param}'} ({row['digits_of_N']:,} digits): 200 x "
                    f"{op.replace('_', ' ')}: {row[op]['wrong']} differ from ordinary arithmetic, {row[op]['unsettled_carries']} unsettled carries "
                    f"(largest digit {row[op]['largest_digit']:,})")
            res[f"{cls.kind}_L{L}"] = row
            del f
            free()
    return ok, res


def verdicts(f, za, zb, pool):
    got = f.test(za, zb)
    ref = np.array(pool.map(gmp_fermat3, [(int(a), int(b), f.L) for a, b in zip(za, zb)], chunksize=50))
    bad = int((got.astype(bool) != ref).sum()) + int((got == 2).sum())
    return bad, int(ref.sum())


def part_ii(workers=4):
    ok, res = True, {}
    with Pool(workers) as pool:
        for cls, top_a, top_b, low_b in ((OneWord, 2000, 2000, 0), (TwoWord, 10 ** 6, 10 ** 6, 1)):
            rng = random.Random(41 if cls is OneWord else 53)
            f = cls(16)
            zs = []
            while len(zs) < 20000:
                a, b = rng.randrange(3, top_a), rng.randrange(low_b, top_b)
                if admissible(a, b) and a * a + b * b <= f.nmax:
                    zs.append((a, b))
            bad, primes = verdicts(f, np.array([z[0] for z in zs]), np.array([z[1] for z in zs]), pool)
            good = bad == 0 and primes > 0
            ok &= good
            res[f"{cls.kind}_L16"] = {"candidates": 20000, "differ": bad, "primes": primes}
            say(f"64A(ii)  {cls.kind} word{'s' if cls is TwoWord else ''}, L = 16: 20,000 candidates: {bad} verdicts differ from GMP ({primes} primes)")
            del f
            free()
            f = cls(256)
            sv = Sieves(256)
            nlo, nhi = (f.nmax // 2, f.nmax) if cls is OneWord else (1 << 40, (1 << 40) + (1 << 34))
            za, zb, info = gather(sv, nlo, nhi, 2000, 10 ** 8, log=None)
            bad, primes = verdicts(f, za, zb, pool)
            good = bad == 0 and primes > 0 and len(za) == 2000
            ok &= good
            d = int(digits(spiral(int(za[0]), int(zb[0]), 256)))
            res[f"{cls.kind}_L256"] = {"candidates": int(len(za)), "differ": bad, "primes": primes, "digits": d, "norms": [int(nlo), int(nhi)]}
            say(f"64A(ii)  {cls.kind} word{'s' if cls is TwoWord else ''}, L = 256: {len(za):,} sieved candidates (sieve to 1e8) of about {d:,} digits: "
                f"{bad} verdicts differ from GMP ({primes} primes)")
            del f, sv
            free()
    return ok, res


def part_iii():
    zs = SIX + list(zip(OTHER_A, OTHER_B))
    random.Random(64).shuffle(zs)
    za, zb = np.array([z[0] for z in zs]), np.array([z[1] for z in zs])
    f = OneWord(4096)
    t0 = time.perf_counter()
    flags = f.test(za, zb, progress=30.0, log=say)
    secs = time.perf_counter() - t0
    passed = sorted((int(a), int(b)) for a, b, fl in zip(za, zb, flags) if fl == 1)
    ok = passed == sorted(SIX) and not (flags == 2).any()
    say(f"64A(iii) one word, L = 4,096: 256 candidates holding the six proven primes of 39D: {len(passed)} pass {passed}; "
        f"{int((flags == 2).sum())} unsettled ({secs:.0f}s on the card)")
    del f
    free()
    return ok, {"candidates": 256, "passed": passed, "exactly_the_six": passed == sorted(SIX), "unsettled": int((flags == 2).sum()), "seconds": secs}


def _strike_ok(args):
    a, b, L, p = args
    return spiral(a, b, L) % p == 0


_PROD = None


def _init_prod(L, hi):
    global _PROD
    _PROD = product(p for arr in ap_primes(4 * L, 0, hi) for p in arr.tolist())


def _missed(args):
    a, b, L = args
    N = spiral(a, b, L)
    return int(gmpy2.gcd(_PROD % N, N) != 1)


def part_iv(workers=4, L=4096, norm=350000000, first_to=4 * 10 ** 9, deep_to=10 ** 10):
    sv = Sieves(L)
    A0, W, B0, H = math.isqrt(norm), 400, 1, 100
    a, b, fac, ps, s1 = sv.first(A0, W, B0, H, 0, None, first_to)
    struck1 = np.nonzero(fac)[0]
    keep = np.nonzero(fac == 0)[0]
    a1, b1 = a[keep], b[keep]
    alive, fac2, used, c2, m2 = sv.deep(a1, b1, first_to, deep_to, log=None)
    struck2 = np.nonzero(alive == 0)[0]
    left = np.nonzero(alive == 1)[0]
    with Pool(workers) as pool:
        t1 = pool.map(_strike_ok, [(int(a[i]), int(b[i]), L, int(fac[i])) for i in struck1], chunksize=64)
        t2 = pool.map(_strike_ok, [(int(a1[i]), int(b1[i]), L, int(fac2[i])) for i in struck2], chunksize=64)
    sample = random.Random(6404).sample(left.tolist(), min(500, len(left)))
    with Pool(workers, initializer=_init_prod, initargs=(L, deep_to)) as pool:
        missed = sum(pool.map(_missed, [(int(a1[i]), int(b1[i]), L) for i in sample], chunksize=8))
    bad1, bad2 = len(t1) - sum(t1), len(t2) - sum(t2)
    ok = bad1 == 0 and bad2 == 0 and missed == 0 and len(sample) == 500
    d = int(digits(spiral(int(a[0]), int(b[0]), L)))
    say(f"64A(iv)  L = {L:,}, window from a = {A0:,} ({W} wide, rows {B0} to {B0 + H - 1}), about {d:,} digits: {len(a):,} candidates; first sieve to "
        f"{first_to:.0e}: {len(struck1):,} struck ({bad1} not true divisors), {len(a1):,} left ({s1:.1f}s); deeper sieve to {deep_to:.0e} "
        f"({used:,} primes): {len(struck2):,} struck ({bad2} not true divisors), {len(left):,} left ({c2 + m2:.1f}s); "
        f"{missed} of {len(sample)} sampled survivors have a missed factor")
    del sv
    free()
    return ok, {"L": L, "window": [A0, W, B0, H], "digits": d, "candidates": int(len(a)), "struck_first": int(len(struck1)), "wrong_first": int(bad1),
                "struck_deep": int(len(struck2)), "wrong_deep": int(bad2), "left": int(len(left)), "sampled": len(sample), "missed": int(missed)}


def selftest(out, parts="i,ii,iii,iv"):
    parts = [p.strip() for p in parts.split(",")]
    allok, res = True, {}
    for name, fn in (("i", part_i), ("ii", part_ii), ("iii", part_iii), ("iv", part_iv)):
        if name in parts:
            t0 = time.perf_counter()
            ok, r = fn()
            r["seconds"] = time.perf_counter() - t0
            r["pass"] = bool(ok)
            res[name] = r
            allok &= ok
            say(f"64A({name}) -> {'PASS' if ok else 'FAIL'} ({r['seconds']:.0f}s)")
            record(out, f"64A_{name}", r)
    say(f"64A ({', '.join(parts)}) -> {'PASS' if allok else 'FAIL'}")
    return allok


# ---------- 64B ----------
class Child:
    """A child process whose output lines are read as they come."""

    def __init__(self, args):
        env = dict(os.environ, PYTHONUNBUFFERED="1")
        self.p = subprocess.Popen([sys.executable, "-m", "spiral"] + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
        self.lines, self.checkpoints = [], 0
        self.t = threading.Thread(target=self._read, daemon=True)
        self.t.start()

    def _read(self):
        for line in self.p.stdout:
            self.lines.append(line.rstrip())
            if "checkpoint" in line and "written" in line:
                self.checkpoints += 1

    def wait_checkpoints(self, k, timeout=600):
        t0 = time.time()
        while self.checkpoints < k and self.p.poll() is None and time.time() - t0 < timeout:
            time.sleep(0.05)
        return self.checkpoints >= k

    def kill(self):
        self.p.kill()
        self.p.wait()
        self.t.join(5)

    def finish(self, timeout=1800):
        self.p.wait(timeout)
        self.t.join(5)
        return self.p.returncode


def resume_test(out, every_seconds=6.0):
    d = os.path.join(out, "resume_test")
    os.makedirs(d, exist_ok=True)
    zs = [z for z in zip(OTHER_A, OTHER_B)][:63]
    zs.insert(17, (793, 9))                                     # one known prime among 64
    za, zb = np.array([z[0] for z in zs], np.int64), np.array([z[1] for z in zs], np.int64)
    ckpt, cand, verd = os.path.join(d, "broken.checkpoint.npz"), os.path.join(d, "candidates.npz"), os.path.join(d, "broken_verdicts.npy")
    for p in (ckpt, verd):
        if os.path.exists(p):
            os.remove(p)
    np.savez(cand, za=za, zb=zb)
    minutes = f"{every_seconds / 60:.4f}"
    say(f"64B  broken run: 64 candidates at L = 4,096 (one known prime), checkpoints every {every_seconds:g}s")
    c1 = Child(["_start-test", cand, ckpt, verd, "one", "4096", minutes])
    c1.wait_checkpoints(2)
    time.sleep(2.0)
    c1.kill()
    st = load_checkpoint(ckpt)
    say(f"64B  first process killed after {c1.checkpoints} checkpoints; the file says {1 - int(st['hi']) / st['bits']:.1%} done")
    c2 = Child(["resume", ckpt, "--checkpoint-minutes", minutes])
    c2.wait_checkpoints(1)
    time.sleep(3.0)
    c2.kill()
    st = load_checkpoint(ckpt)
    say(f"64B  second process (resumed) killed after {c2.checkpoints} more checkpoint(s); the file says {1 - int(st['hi']) / st['bits']:.1%} done")
    c3 = Child(["resume", ckpt, "--checkpoint-minutes", minutes])
    code = c3.finish()
    if code != 0 or not os.path.exists(verd):
        say("\n".join(c3.lines[-20:]))
        say("64B -> FAIL (the last resumed process did not finish)")
        return False
    broken = np.load(verd)
    st = load_checkpoint(ckpt)
    hi_last = int(st["hi"])
    say(f"64B  third process (resumed) finished; its last checkpoint was at {hi_last:,} squarings from the end (of {st['bits']:,}), "
        f"checkpoint number {int(st['saves'])}")
    f = OneWord(4096)
    t0 = time.perf_counter()
    whole, captured = f.test(za, zb, capture_at=hi_last)
    secs = time.perf_counter() - t0
    same_verdicts = bool((whole == broken).all())
    same_digits = captured is not None and bool((captured["dr"] == st["dr"]).all() and (captured["di"] == st["di"]).all())
    same_flags = captured is not None and bool((captured["flags"] == st["flags"]).all())
    passed = [zs[i] for i in np.nonzero(whole == 1)[0]]
    ok = same_verdicts and same_digits and same_flags
    say(f"64B  unbroken run ({secs:.0f}s): passed {passed}; verdicts identical: {same_verdicts}; digit strings at the last checkpoint identical: "
        f"{same_digits}; flags there identical: {same_flags} -> {'PASS' if ok else 'FAIL'}")
    record(out, "64B", {"candidates": 64, "known_prime": [793, 9], "checkpoint_seconds": every_seconds, "kills": 2,
                        "checkpoints_before_kills": [c1.checkpoints, c2.checkpoints, int(st["saves"])], "last_checkpoint_bits_to_go": hi_last,
                        "bits": int(st["bits"]), "passed": passed, "verdicts_identical": same_verdicts, "digits_identical": same_digits,
                        "flags_identical": same_flags, "unbroken_seconds": secs, "pass": bool(ok)})
    return ok


def start_test(cand, ckpt, verd, kind, L, minutes):
    """The first process of 64B: a bare test with checkpoints (no hunt around it)."""
    with np.load(cand) as z:
        za, zb = z["za"], z["zb"]
    f = KINDS[kind](int(L))
    meta = {"command": "test", "verdicts": verd, "every_minutes": float(minutes)}
    flags = f.test(za, zb, checkpoint=ckpt, every=60.0 * float(minutes), meta=meta, log=say)
    np.save(verd, flags)
    say(f"finished: verdicts in {verd}")


# ---------- 64C ----------
def bigstep(out):
    ok, res = True, {"steps": [], "plans": [], "tables": []}
    rng = random.Random(6403)
    for L in (65536, 131072):
        for cls in (OneWord, TwoWord):
            t0 = time.perf_counter()
            f = cls(L)
            t_build = time.perf_counter() - t0
            top = math.isqrt(int(0.9 * f.nmax))
            zs = []
            b = 1
            while len(zs) < 4:
                a = top - 2 * len(zs) * 7 - ((top - b) % 2)
                if admissible(a, b) and a * a + b * b <= f.nmax:
                    try:
                        Ring(a, b, L)
                        zs.append((a, b))
                    except AssertionError:
                        pass
                b += 2
            t0 = time.perf_counter()
            row, rings = exact_steps(f, zs, rng)
            secs = time.perf_counter() - t0
            dg = [int(digits(r.N)) for r in rings]
            good = all(row[op]["wrong"] == 0 and row[op]["unsettled_carries"] == 0 for op in ("square", "square_then_times_3"))
            ok &= good
            res["steps"].append({"L": L, "kind": cls.kind, "z": zs, "digits": dg, "build_seconds": t_build, "check_seconds": secs, **row, "pass": good})
            say(f"64C  {cls.kind} word{'s' if cls is TwoWord else ''}, L = {L:,}, a^2 + b^2 near {zs[0][0] ** 2:.3e} ({min(dg):,} to {max(dg):,} digits): "
                f"4 x square: {row['square']['wrong']} differ, 4 x square then times 3: {row['square_then_times_3']['wrong']} differ; unsettled "
                f"{row['square']['unsettled_carries'] + row['square_then_times_3']['unsettled_carries']} (built in {t_build:.1f}s, checked in {secs:.0f}s)")
            del f
            free()
    say("64C  planner:")
    say(f"     {'digits':>12}  {'arithmetic':>10}  {'L':>9}  {'a^2 + b^2 from':>16}  {'limit':>16}  {'sample z':>14}  {'its digits':>12}  {'off by':>7}")
    for D in (30000, 60000, 100000, 500000, 1000000, 10000000):
        p = planner.plan(D)
        a, b = planner.sample_z(p)
        n = a * a + b * b
        dN = int(digits(spiral(a, b, p["L"])))
        good = n <= p["nmax"] and D <= dN <= 1.01 * D
        ok &= good
        res["plans"].append({"digits": D, "kind": p["kind"], "L": p["L"], "nlo": p["nlo"], "nhi": p["nhi"], "nmax": p["nmax"], "points": p["points"],
                             "sample": [a, b], "sample_digits": dN, "pass": good})
        say(f"     {D:>12,}  {p['kind'] + ' word' + ('s' if p['kind'] == 'two' else ''):>10}  {p['L']:>9,}  {p['nlo']:>16,}  {p['nmax']:>16,}  "
            f"{f'{a} + {b}i':>14}  {dN:>12,}  {(dN - D) / D:>7.3%}{'' if good else '  OUTSIDE'}")
    say("     tables at large lengths (built as arrays; 64 entries each checked with pow()):")
    for lg in (16, 18, 20, 22):
        t0 = time.perf_counter()
        tw, twi, _ = tables(lg)
        psi, I, ps, psi_i = psi_tables(1 << lg)
        secs = time.perf_counter() - t0
        om = pow(7, (P - 1) // (1 << lg), P)
        idx = random.Random(lg).sample(range(1 << (lg - 1)), 64)
        good = all(int(tw[k]) == pow(om, k, P) for k in idx) and all(int(ps[2 * k]) == pow(psi, 2 * k, P) for k in idx) \
            and all(int(ps[k]) * int(psi_i[k]) % P == 1 for k in idx)
        ok &= good
        res["tables"].append({"L": 1 << lg, "seconds": secs, "pass": good})
        say(f"     L = 2^{lg} = {1 << lg:,}: {secs:.2f}s, entries right: {good}")
    for cls in (OneWord, TwoWord):
        t0 = time.perf_counter()
        f = cls(1 << 20)
        res["tables"].append({"L": 1 << 20, "kind": cls.kind, "built_and_compiled_seconds": time.perf_counter() - t0})
        say(f"     {cls.kind}-word arithmetic at L = 2^20 built and compiled in {time.perf_counter() - t0:.1f}s (not run)")
        del f
        free()
    res["pass"] = bool(ok)
    record(out, "64C", res)
    say(f"64C -> {'PASS' if ok else 'FAIL'}")
    return ok


# ---------- round 55: the target -i (the mirror half), on the processor only ----------
def _mirror_job(args):
    """For one mirror-half point: the package's proof, then the separate checker on its certificate."""
    from .proof import prove_gauss, run_checker
    a, b, L = args
    verdict, x, secs = prove_gauss(a, b, L)
    return a, b, L, verdict, x, (run_checker(a, b, L, x) if verdict == "PROVEN" else None)


def _mirror_composite_job(args):
    from .proof import prove_gauss
    a, b, L = args
    return sum(1 for x in range(2, 12) if prove_gauss(a, b, L, x=x)[0] == "PROVEN")


def choices_test(out, workers=4):
    """65A and 65B of TESTS.md."""
    from .numbers import zpow
    t0 = time.perf_counter()
    ok = True
    # 65A: the arithmetic of the argument
    bad_mirror = bad_split = cases = 0
    for L in (4, 8, 16, 32):
        for a in range(2, 61):
            for b in range(1, a):
                if (a - b) % 2:
                    continue
                cases += 1
                u, v = zpow(a, b, L)
                s, t = zpow(a, b, L // 2)
                if u * u + (v + 1) ** 2 != spiral(b, a, L):                                  # |z^L + i|^2 against |(b + ai)^L - i|^2
                    bad_mirror += 1
                f1, f2 = (s - 1) ** 2 + t * t, (s + 1) ** 2 + t * t                          # |z^(L/2) - 1|^2, |z^(L/2) + 1|^2
                g1, g2 = s * s + (t - 1) ** 2, s * s + (t + 1) ** 2                          # |z^(L/2) - i|^2, |z^(L/2) + i|^2
                if (u - 1) ** 2 + v * v != f1 * f2 or (u + 1) ** 2 + v * v != g1 * g2 or min(f1, f2, g1, g2) <= 1:
                    bad_split += 1
    twice, per_L = 0, {}
    for L in (4, 8, 16, 32):
        seen = {}
        for a in range(1, 61):
            for b in range(1, 61):
                if a != b and (a - b) % 2 == 0:
                    seen.setdefault(spiral(a, b, L), []).append((a, b))
        per_L[L] = len(seen)
        twice += sum(1 for pts in seen.values() if len(pts) > 1)
    a_ok = bad_mirror == 0 and bad_split == 0 and twice == 0
    ok &= a_ok
    say(f"65A: {cases:,} points and lengths; mirror identity wrong in {bad_mirror}; targets 1 and -1 not split as stated in {bad_split}; "
        f"numbers appearing twice within one length: {twice} (of {sum(per_L.values()):,} numbers): {'pass' if a_ok else 'FAIL'}")
    record(out, "65A", {"pass": bool(a_ok), "cases": cases, "mirror_identity_wrong": bad_mirror, "split_wrong": bad_split,
                        "numbers_per_length": per_L, "appearing_twice": twice})
    # 65B: the proof and the checker on mirror-half primes
    try:
        from cypari import pari
        pari.allocatemem(10 ** 9, silent=True)
        prime_of, how = (lambda n: bool(gmpy2.is_prime(n, 5)) and bool(pari.isprime(int(n)))), "PARI isprime (a proof)"
    except ImportError:
        prime_of, how = (lambda n: bool(gmpy2.is_prime(n, 40))), "gmpy2 is_prime (cypari is not installed, so no proof and no separate checker)"
    primes, comps, dig = [], [], []
    for L in (16, 32, 64):
        p_here, c_here = [], []
        for a in range(1, 41):
            for b in range(300, 421):
                if (a - b) % 2 or (len(p_here) >= 20 and len(c_here) >= 20):
                    continue
                N = spiral(a, b, L)
                if prime_of(N):
                    if len(p_here) < 20:
                        p_here.append((a, b, L))
                        dig.append(int(digits(N)))
                elif len(c_here) < 20:
                    c_here.append((a, b, L))
        primes += p_here
        comps += c_here
    with Pool(workers) as pool:
        proved = pool.map(_mirror_job, primes)
        wrongly = pool.map(_mirror_composite_job, comps)
    n_proven = sum(1 for r in proved if r[3] == "PROVEN")
    n_accepted = sum(1 for r in proved if r[5] is True)
    n_wrong = sum(1 for w in wrongly if w)
    b_ok = len(primes) == 60 and len(comps) == 60 and n_proven == 60 and n_accepted == 60 and n_wrong == 0
    ok &= b_ok
    say(f"65B: {len(primes)} mirror-half primes ({min(dig)} to {max(dig)} digits, primality by {how}): {n_proven} PROVEN, {n_accepted} accepted by the "
        f"separate checker, largest witness x = {max(r[4] for r in proved if r[4])}; {len(comps)} composites, {n_wrong} proven with x = 2 to 11: "
        f"{'pass' if b_ok else 'FAIL'}")
    record(out, "65B", {"pass": bool(b_ok), "primes": len(primes), "proven": n_proven, "accepted": n_accepted, "composites": len(comps),
                        "composites_proven": n_wrong, "digits": [min(dig), max(dig)], "primality_by": how,
                        "first_primes": [list(r[:3]) + [r[4]] for r in proved[:6]], "seconds": round(time.perf_counter() - t0, 1)})
    return ok
