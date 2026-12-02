"""Round 23: a sieve to a trillion for the large proven roof, N(m) = 2^b - 3m*2^a + 1 (gpu_proven_big.py).

gpu_proven_big.py throws out every candidate with a prime factor below 10^9. This program carries on from
there to 10^12. The 37.6 billion primes up to 10^12 are too many to store, so they are made in slices on the
GPU: an ordinary Sieve of Eratosthenes over the odd numbers of each slice (134 million numbers at a time).
For each prime p the one residue of m at which p divides N(m) is

    m = (2^(b-a) + 2^(-a)) / 3   (mod p),

computed in Montgomery form with 64-bit words. If that residue falls inside the window of candidates, the
candidate is struck out and p is recorded against it, so that every strike can be checked afterwards.

One pass can serve several number sizes at once: the primes are the same, only the residues differ.

Pass/fail criteria are fixed in TESTS.md (round 23, test 32).

  python gpu/gpu_trillion.py selftest          tests 32A (to 10^10) and 32B
  python gpu/gpu_trillion.py speed             time a short stretch at 10^9, 10^11 and 10^12 and estimate a full pass
  python gpu/gpu_trillion.py hunt [NL] [COUNT] [MINUTES] [BATCH]
                                           gpu_proven_big's hunt, on the candidates left in results/sieved_NL.npz (test 32G)
  python gpu/gpu_trillion.py run [HI]          the full pass to HI (default 10^12) for 10,019, 30,209 and 101,108 digits:
                                           tests 32A (full count), 32C, 32D, 32E; survivors saved in results/sieved_NL.npz
"""
import json
import math
import os
import sys
import time

import numpy as np

import _paths
import gpu_deep as gd
import gpu_proven_big as pb
import gpu_under as gu
from gpu_under import cp, pt

OUT = pt.OUT
sys.set_int_max_str_digits(0)

SEG = 1 << 26                # odd numbers per slice (so a slice covers 2^27 numbers)
CHUNK = 1024                 # the smallest primes are struck chunk by chunk, one GPU thread per chunk
SPLIT = 256                  # primes below this are "smallest"
PI = {10 ** 9: 50847534, 10 ** 10: 455052511, 10 ** 11: 4118054813, 10 ** 12: 37607912018, 10 ** 13: 346065536839}

KERNEL = r'''
typedef unsigned int u32;
typedef unsigned long long u64;

// Byte j of a slice stands for the odd number L + 2j + 1 (L even). 1 = still possibly prime, 0 = composite.
extern "C" __global__ void seg_small(const u32* ps, int count, u64 L, u32 S, unsigned char* flags) {
    u64 lo = ((u64)blockIdx.x * blockDim.x + threadIdx.x) * CHUNK;
    if (lo >= S) return;
    u64 hi = lo + CHUNK; if (hi > S) hi = S;
    u64 x0 = L + 2 * lo + 1;
    for (int i = 0; i < count; i++) {
        u64 p = ps[i], r = x0 % p, d = r ? p - r : 0;
        if (d & 1ULL) d += p;                                  // the multiple has to be odd
        for (u64 j = lo + (d >> 1); j < hi; j += p) flags[j] = 0;
    }
}

extern "C" __global__ void seg_big(const u32* ps, int count, u64 L, u32 S, unsigned char* flags) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u64 p = ps[i], r = (L + 1) % p, d = r ? p - r : 0;
    if (d & 1ULL) d += p;
    for (u64 j = d >> 1; j < S; j += p) flags[j] = 0;
}

__device__ __forceinline__ u64 mmul(u64 a, u64 b, u64 p, u64 ninv) {      // a*b/2^64 mod p, for odd p < 2^63
    u64 lo = a * b, hi = __umul64hi(a, b);
    u64 t = hi + __umul64hi(lo * ninv, p) + (lo != 0ULL);
    return t >= p ? t - p : t;
}

// The residue of m at which p divides 2^b - 3m*2^a + 1:  (2^eb + 2^-ea) / 3 mod p, with eb = b - a, ea = a.
__device__ u64 root_of(u64 p, u32 eb, u32 ea) {
    u64 inv = p;                                               // p*p = 1 (mod 8); each step doubles the correct bits
    for (int k = 0; k < 5; k++) inv *= 2ULL - p * inv;
    u64 ninv = 0ULL - inv;
    u64 one = (0ULL - p) % p;                                  // 2^64 mod p: the number 1 in Montgomery form
    u64 t = one, u = one;
    int k = 31; while (!((eb >> k) & 1U)) k--;
    for (; k >= 0; k--) { t = mmul(t, t, p, ninv); if ((eb >> k) & 1U) { t += t; if (t >= p) t -= p; } }
    k = 31; while (!((ea >> k) & 1U)) k--;
    for (; k >= 0; k--) { u = mmul(u, u, p, ninv); if ((ea >> k) & 1U) u = (u & 1ULL) ? (u >> 1) + (p >> 1) + 1ULL : u >> 1; }
    u64 s = t + u; if (s >= p) s -= p;
    u64 inv3 = (p % 3ULL == 2ULL) ? (p + 1ULL) / 3ULL : (2ULL * p + 1ULL) / 3ULL;
    return mmul(s, inv3, p, ninv);                             // multiplying by a plain number leaves Montgomery form
}

extern "C" __global__ void roots_raw(const u64* ps, int count, u32 eb, u32 ea, u64* root) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < count) root[i] = root_of(ps[i], eb, ea);
}

// idx: positions of the primes in the slice. factor[j] = p records that p divides N(m0 + j).
extern "C" __global__ void strike(const long long* idx, int count, u64 L, u32 eb, u32 ea, u64 m0, u64 W, u64* factor) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u64 p = L + 2ULL * (u64)idx[i] + 1ULL;
    u64 r = root_of(p, eb, ea), j = m0 % p;
    j = r >= j ? r - j : r + p - j;
    for (; j < W; j += p) factor[j] = p;
}
'''
_mod = None


def kernels():
    global _mod
    if _mod is None:
        mod = cp.RawModule(code=KERNEL, options=(f"-DCHUNK={CHUNK}",))
        _mod = {k: mod.get_function(k) for k in ("seg_small", "seg_big", "roots_raw", "strike")}
    return _mod


def sync():
    cp.cuda.Stream.null.synchronize()


class Slices:
    """The primes of (lo, hi], one slice at a time, as positions j with p = L + 2j + 1."""

    def __init__(self, hi):
        base = gd.primes_upto(10 ** 9)
        base = base[base <= math.isqrt(hi) + 1]
        self.small, self.big = cp.asarray(base[base < SPLIT]), cp.asarray(base[base >= SPLIT])
        self.flags = cp.empty(SEG, cp.uint8)
        self.k = kernels()
        self.t_sieve = self.t_pack = 0.0

    def run(self, lo, hi):
        assert lo % 2 == 0 and hi % 2 == 0 and lo >= 10 ** 9 and hi <= (math.isqrt(10 ** 18)) ** 2 and len(self.big)
        L = lo
        while L < hi:
            S = min(SEG, (hi - L) // 2)
            t0 = time.perf_counter()
            flags = self.flags[:S]
            flags.fill(1)
            args = (np.uint64(L), np.uint32(S), flags)
            self.k["seg_small"](*gu.grid((S + CHUNK - 1) // CHUNK, 128), (self.small, np.int32(len(self.small))) + args)
            self.k["seg_big"](*gu.grid(len(self.big), 128), (self.big, np.int32(len(self.big))) + args)
            sync()
            t1 = time.perf_counter()
            idx = cp.flatnonzero(flags)
            sync()
            self.t_sieve += t1 - t0
            self.t_pack += time.perf_counter() - t1
            yield L, idx
            L += 2 * S


class Target:
    """One number size and its window of candidates (the survivors of the sieve to 10^9, in increasing order)."""

    def __init__(self, nl, ms):
        self.nl, self.hl = nl, (nl + 1) // 2
        self.b, self.a = 32 * nl, 32 * self.hl
        self.ms = cp.asarray(ms, dtype=cp.uint64)
        self.m0 = int(self.ms[0])
        self.W = int(self.ms[-1]) - self.m0 + 1
        self.factor = cp.zeros(self.W, cp.uint64)
        self.t_roots = 0.0

    def value(self, m):
        return (1 << self.b) - 3 * m * (1 << self.a) + 1

    def hit(self):
        return self.factor[self.ms - np.uint64(self.m0)]       # for each candidate: the prime that struck it, or 0


def sieve(targets, lo, hi, slices=None, progress=None):
    """Strike, in every target, the candidates divisible by a prime of (lo, hi]. Returns the number of primes used."""
    sl = slices or Slices(hi)
    k = kernels()["strike"]
    count, t0 = 0, time.perf_counter()
    for L, idx in sl.run(lo, hi):
        n = len(idx)
        count += n
        for t in targets:
            t1 = time.perf_counter()
            k(*gu.grid(n, 128), (idx, np.int32(n), np.uint64(L), np.uint32(t.b - t.a), np.uint32(t.a), np.uint64(t.m0), np.uint64(t.W), t.factor))
            sync()
            t.t_roots += time.perf_counter() - t1
        if progress and time.perf_counter() - progress[0] > progress[1]:
            progress[0] = time.perf_counter()
            print(f"      at {L + 2 * SEG:.4e}  ({(L - lo) / (hi - lo):.1%} of this stretch, {time.perf_counter() - t0:,.0f}s)", flush=True)
    return count


def window(nl, want):
    """The first `want` survivors of the sieve to 10^9 at this size (as gpu_proven_big.py makes them)."""
    f = pb.ProvenBig(nl)
    ms = cp.asnumpy(f.next_batch(want))
    del f
    cp.get_default_memory_pool().free_all_blocks()
    return ms


class Sieved(pb.ProvenBig):
    """gpu_proven_big's program, drawing its candidates from the deeper-sieved list that `run` saved."""

    def __init__(self, nl, **kw):
        super().__init__(nl, **kw)
        z = np.load(os.path.join(OUT, f"sieved_{nl}.npz"))
        self.deep, self.depth = z["ms"], int(z["depth"])

    def next_batch(self, want):
        pos = int(np.searchsorted(self.deep, np.uint64(self.m0)))      # m0 is saved in checkpoints, so a resumed hunt carries on
        assert pos + want <= len(self.deep), "the sieved list is used up: run `python gpu/gpu_trillion.py run` with a larger window"
        ms = cp.asarray(self.deep[pos:pos + want])
        self.m0 = int(ms[-1]) + 1
        return ms


def hunt(nl=1040, count=10 ** 6, minutes=0.0, batch=None):
    """One batch by default (minutes = 0 stops after the first). Results go to results/gpu_proven_bigNL_sieved.json."""
    pb.hunt(nl, count, minutes if minutes > 0 else 0.01, batch, make=Sieved, tag="_sieved")


def py_root(p, b, a):
    return (pow(2, b, p) + 1) * pow(3 * pow(2, a, p), -1, p) % p   # the form used in gpu_proven_big.py


def selftest():
    import cypari
    pari = cypari.pari
    ok = True
    # 32A, first part: the count of primes between 10^9 and 10^10
    sl = Slices(10 ** 12)
    t0 = time.perf_counter()
    n = sum(len(idx) for _, idx in sl.run(10 ** 9, 10 ** 10))
    want = PI[10 ** 10] - PI[10 ** 9]
    good = n == want
    ok &= good
    print(f"32A  primes between 10^9 and 10^10: {n:,} (known count {want:,}) in {time.perf_counter() - t0:.0f}s -> {'PASS' if good else 'FAIL'}", flush=True)
    # 32B: the striking position against Python, and the primes themselves against PARI
    k = kernels()["roots_raw"]
    bad = notprime = checked = direct = 0
    for start in (10 ** 9, 10 ** 11, 10 ** 12 - 2 * 10 ** 6):
        L, idx = next(sl.run(start, start + 2 * 10 ** 6))
        ps = (cp.uint64(L) + 2 * idx[:20000].astype(cp.uint64) + 1)
        plist = cp.asnumpy(ps).tolist()
        notprime += sum(1 for p in plist[:2000] if not pari.isprime(p))
        for nl in (33, 1040, 10496):
            hl = (nl + 1) // 2
            b, a = 32 * nl, 32 * hl
            root = cp.empty(len(ps), cp.uint64)
            k(*gu.grid(len(ps), 128), (ps, np.int32(len(ps)), np.uint32(b - a), np.uint32(a), root))
            got = cp.asnumpy(root).tolist()
            bad += sum(1 for p, r in zip(plist, got) if r != py_root(p, b, a))
            checked += len(plist)
            for p, r in list(zip(plist, got))[:20]:            # and directly: p really divides N(r)
                direct += ((1 << b) - 3 * r * (1 << a) + 1) % p != 0
    good = bad == 0 and notprime == 0 and direct == 0
    ok &= good
    print(f"32B  striking position: {checked:,} checked against Python, {bad} differ; {direct} of 180 fail the direct division; "
          f"{notprime} of 6,000 sampled 'primes' are not prime (PARI) -> {'PASS' if good else 'FAIL'}", flush=True)
    print("selftest:", "PASS" if ok else "FAIL")
    return ok


def speed():
    """Time two slices at each of three places and estimate a whole pass (the work per slice changes slowly)."""
    sl = Slices(10 ** 12)
    ts = [Target(nl, np.arange(1, 100001, dtype=np.uint64)) for nl in (1040, 3136, 10496)]
    next(sl.run(10 ** 9, 10 ** 9 + 2 * SEG))                   # warm up (compile)
    for start in (10 ** 9, 10 ** 11, 10 ** 12 - 8 * SEG):
        sl.t_sieve = sl.t_pack = 0.0
        for t in ts:
            t.t_roots = 0.0
        n = sieve(ts, start, start + 8 * SEG, sl)
        print(f"at {start:.2e}: 4 slices, {n:,} primes; per slice: sieve {sl.t_sieve / 4 * 1e3:.0f} ms, pack {sl.t_pack / 4 * 1e3:.0f} ms, "
              + ", ".join(f"residues at {t.nl} limbs {t.t_roots / 4 * 1e3:.0f} ms" for t in ts)
              + f"  -> {(sl.t_sieve + sl.t_pack + ts[2].t_roots) / 4 * (10 ** 12 / (2 * SEG)) / 60:.0f} min per 10^12 numbers at this rate (one size)", flush=True)


def run(hi=10 ** 12, want=60000):
    import gmpy2
    edges = [e for e in (10 ** 9, 10 ** 10, 10 ** 11, 10 ** 12, 10 ** 13) if e < hi] + [hi]
    known = {1040: [3723, 15491, 43211, 48882], 3136: [42077, 45182]}      # m of the proven primes of rounds 20 and 21
    print(f"making the windows: the first {want:,} survivors of the sieve to 10^9 at each size", flush=True)
    ts = [Target(nl, window(nl, want)) for nl in (1040, 3136, 10496)]
    sl = Slices(hi)
    res = {"hi": hi, "candidates": want, "sizes": {}, "stages": []}
    primes, t_start = 0, time.perf_counter()
    for lo, top in zip(edges[:-1], edges[1:]):
        primes += sieve(ts, lo, top, sl, progress=[time.perf_counter(), 300])
        row = {"to": top, "primes_so_far": primes, "known_count": PI.get(top, 0) - PI[10 ** 9] if top in PI else None,
               "seconds_sieve": sl.t_sieve, "seconds_pack": sl.t_pack, "wall_seconds": time.perf_counter() - t_start, "sizes": {}}
        for t in ts:
            struck = int(cp.count_nonzero(t.hit()))
            row["sizes"][str(t.nl)] = {"struck": struck, "share": struck / want, "seconds_residues": t.t_roots,
                                       "predicted_share": 1 - math.log(10 ** 9) / math.log(top)}
        res["stages"].append(row)
        print(f"to {top:.0e}: {primes:,} primes" + (f" (known count {row['known_count']:,})" if row["known_count"] else "")
              + f"; sieve {sl.t_sieve:,.0f}s, pack {sl.t_pack:,.0f}s; "
              + "; ".join(f"{t.nl} limbs: {row['sizes'][str(t.nl)]['share']:.2%} struck (theory {row['sizes'][str(t.nl)]['predicted_share']:.2%}), residues {t.t_roots:,.0f}s" for t in ts), flush=True)
    counts_ok = all(r["known_count"] is None or r["primes_so_far"] == r["known_count"] for r in res["stages"])
    print(f"32A  prime counts at every decade equal the known counts: {counts_ok} -> {'PASS' if counts_ok else 'FAIL'}", flush=True)
    ok_c = True
    for t in ts:
        hit = cp.asnumpy(t.hit()).tolist()
        ms = cp.asnumpy(t.ms).tolist()
        t0 = time.perf_counter()
        wrong = sum(1 for m, p in zip(ms, hit) if p and gmpy2.mpz(t.value(m)) % p != 0)
        struck = sum(1 for p in hit if p)
        lost = [m for m in known.get(t.nl, []) if hit[ms.index(m)]] if all(m in ms for m in known.get(t.nl, [])) else ["window does not hold them"]
        digits = len(str(t.value(1)))
        good = wrong == 0 and not lost
        ok_c &= good
        res["sizes"][str(t.nl)] = {"digits": digits, "struck": struck, "strikes_with_a_wrong_factor": wrong, "known_primes_lost": lost,
                                   "seconds_residues": t.t_roots, "seconds_total_one_size": sl.t_sieve + sl.t_pack + t.t_roots}
        print(f"32C  {digits:,} digits: {struck:,} of {want:,} struck; {wrong} strikes where the recorded prime does not divide N (GMP, {time.perf_counter() - t0:.0f}s); "
              f"known primes lost: {lost if lost else 'none'} ({len(known.get(t.nl, []))} known) -> {'PASS' if good else 'FAIL'}", flush=True)
        keep = cp.asnumpy(t.ms)[np.array(hit, dtype=np.uint64) == 0]
        np.savez_compressed(os.path.join(OUT, f"sieved_{t.nl}.npz"), ms=keep, depth=hi, window_from=t.m0, window_to=t.m0 + t.W - 1)
    share = res["stages"][-1]["sizes"]["10496"]["share"]
    theory = 1 - math.log(10 ** 9) / math.log(hi)
    ok_d = abs(share - theory) <= 0.02
    print(f"32D  share removed between 10^9 and {hi:.0e}: {share:.2%} at 101,108 digits (theory {theory:.2%}; pass mark within 2 points) -> {'PASS' if ok_d else 'FAIL'}", flush=True)
    # 32E: hours per prime with the sieve's own time counted, one batch of 8,192 paying for the whole pass
    rate_path = os.path.join(OUT, "gpu_proven_big_rate.json")
    tune_path = os.path.join(OUT, "tune_proven.json")
    rates = {10496: [r for r in json.load(open(rate_path))["rows"] if r["limbs"] == 10496 and r["batch"] == 8192][-1]["tests_per_second"],
             3136: [r for r in json.load(open(tune_path))["clean"] if r["limbs"] == 3136 and r["batch"] == 8192][-1]["tests_per_second"],
             1040: [r for r in json.load(open(rate_path))["rows"] if r["limbs"] == 1040][-1]["tests_per_second"]}
    res["worth"] = {}
    ok_e = True
    for t in ts:
        batch = 8192 if t.nl >= 2000 else 4096
        tests = rates[t.nl]
        base_chance = 1.781 * math.log(10 ** 9) / (t.b * math.log(2))
        before = 1 / (base_chance * tests) / 3600
        rows = []
        for st in res["stages"]:
            s = st["sizes"][str(t.nl)]
            secs = st["seconds_sieve"] + st["seconds_pack"] + s["seconds_residues"]      # this size alone
            chance = base_chance / (1 - s["share"])                                        # measured, not theoretical
            one = (secs + batch / tests) / (batch * chance) / 3600
            ten = (secs + 10 * batch / tests) / (10 * batch * chance) / 3600
            rows.append({"to": st["to"], "sieve_seconds_this_size": secs, "hours_per_prime_one_batch": one, "hours_per_prime_ten_batches": ten,
                         "gain_one_batch": before / one, "gain_ten_batches": before / ten})
        res["worth"][str(t.nl)] = {"digits": len(str(t.value(1))), "batch": batch, "tests_per_second": tests, "hours_per_prime_before": before, "rows": rows}
        print(f"32E  {len(str(t.value(1))):,} digits ({tests:.4f} tests/s, batch {batch:,}): {before:.3f} hours per prime with the sieve to 10^9; "
              + "; ".join(f"to {r['to']:.0e}: {r['hours_per_prime_one_batch']:.3f} h ({r['gain_one_batch']:.2f}x; shared by ten batches {r['gain_ten_batches']:.2f}x)" for r in rows), flush=True)
        if t.nl == 10496:
            ok_e = rows[-1]["hours_per_prime_one_batch"] <= 0.85 * before
            print(f"     pass mark: at least 15% fewer hours per prime at 101,108 digits with one batch paying for the whole sieve -> {'PASS' if ok_e else 'FAIL'}", flush=True)
    res.update({"32A": bool(counts_ok), "32C": bool(ok_c), "32D": bool(ok_d), "32E": bool(ok_e), "wall_seconds": time.perf_counter() - t_start})
    for name in ("gpu_trillion.json", f"gpu_trillion_{hi:.0e}.json".replace("+", "")):      # the second copy is kept per depth
        with open(os.path.join(OUT, name), "w") as fh:
            json.dump(res, fh, indent=2)
    print(f"whole run: {(time.perf_counter() - t_start) / 60:.1f} minutes for three sizes together", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "speed":
        speed()
    elif cmd == "hunt":
        arg = lambda i, d, t=int: t(sys.argv[i]) if len(sys.argv) > i else d
        hunt(arg(2, 1040), arg(3, 10 ** 6), arg(4, 0.0, float), arg(5, None))
    elif cmd == "run":
        run(int(float(sys.argv[2])) if len(sys.argv) > 2 else 10 ** 12)
