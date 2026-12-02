"""The control panel's runner: one run of one method, started by panel/server.py in its own process.

It calls the programs' own classes and functions (the same ones their `find` and `hunt` commands use) and does not
change what they compute. What it adds: progress and results as lines starting with "@@PANEL " (JSON) that the
server reads, results kept only under results/panel/ (the programs' `find`/`hunt` commands write fixed files in
results/, which a panel run must not touch), and a start point so that each panel run carries on where the last one
stopped instead of finding the same primes again.

  python panel/worker.py info
  python panel/worker.py run METHOD SIZE AMOUNT START BATCH WORKDIR
"""
import json
import math
import os
import sys
import time
import warnings

import _paths

T0 = time.perf_counter()
sys.set_int_max_str_digits(0)
warnings.filterwarnings("ignore", message="CUDA path could not be detected")


def emit(ev, **kw):
    print("@@PANEL " + json.dumps(dict(ev=ev, t=round(time.perf_counter() - T0, 3), **kw)), flush=True)


class Primes:
    """Numbers the prime events and keeps count."""

    def __init__(self):
        self.n = 0

    def add(self, formula, digits, label, **details):
        self.n += 1
        emit("prime", id=self.n, formula=formula, digits=int(digits), label=label, details=details)
        return self.n


def free_gpu():
    from gpu_under import cp
    cp.get_default_memory_pool().free_all_blocks()


# ------------------------------------------------------------------ 2D formula (gpu_factory.py find)
def run_factory(digits, count, start, **_):
    from cypari import pari
    import gpu_factory as gf
    import primetool as pt
    from gpu_factory import cp
    a, top = pt.quick_quadratic(digits)
    f = gf.Factory(a, bound=10 ** 4)
    f.n0 = max(1, start)
    emit("constants", A=str(a), A_digits=len(str(a)), dodges_to=top, first_n=f.n0)
    emit("phase", text=f"Testing n² + n + A from n = {f.n0:,} on the graphics card")
    out, tests, total = Primes(), 0, 0
    while out.n < count:
        hits, n = f.step()
        tests += n
        total += len(hits)
        for x in cp.asnumpy(hits[:count - out.n]).tolist():
            v = f.value(int(x))
            ok = bool(pari(f"ispseudoprime({v})"))           # the find command asserts this for every prime it prints
            out.add("n² + n + A", len(str(v)), "probable" if ok else "failed the check", n=str(x))
        emit("progress", unit="primes", done=out.n, total=count, tests=tests, found_total=total)
        emit("next", start=f.n0)                              # after every step, so a stopped run is not repeated
    return f"{total:,} probable primes among {tests:,} numbers tested; {out.n:,} listed."


# ------------------------------------------------------------------ roof formula up to 1,002 digits (gpu_deep.py find)
def run_deep(nl, count, start, **_):
    import gpu_deep as gd
    seed = max(0, start)
    f = gd.DeepUnder(nl, 10 ** 9, seed=seed)
    emit("constants", seed=seed, A=str(f.a), bits=f.b)
    emit("phase", text=f"Testing 2^{f.b} − (n² + n + A) on the graphics card (start number {seed})")
    emit("next", start=seed + 1)                              # the next run, even after a stop, uses a new A
    f.limit = f.batch = min(f.batch, 1 << 14)                 # run(pace=1.0), as the find command does
    out, tests, total = Primes(), 0, 0
    while out.n < count:
        t1 = time.perf_counter()
        hits, cnt, n = f.step()
        grow = min(4.0, 1.0 / max(time.perf_counter() - t1, 1e-3))
        f.limit = int(min(1 << 24, max(1 << 12, f.batch * grow)))
        f.batch = min(f.cap, f.limit)
        tests += n
        total += cnt
        for v in hits[:count - out.n]:
            out.add(f"2^{f.b} − {(1 << f.b) - v}", len(str(v)), "probable")
        emit("progress", unit="primes", done=out.n, total=count, tests=tests, found_total=total)
    return f"{total:,} probable primes among {tests:,} numbers tested; {out.n:,} listed."


# ------------------------------------------------------------------ roof formula, 2,004 to 10,019 digits (gpu_kara.py find)
def run_kara(nl, count, start, **_):
    from multiprocessing import Pool
    import gpu_kara as gk
    from gpu_under import cp
    f = gk.make(gk.DeepBig, nl, 10 ** 9)
    f.n0 = max(1, start)
    emit("constants", A=str(f.a), bits=f.b, first_n=f.n0)
    emit("phase", text=f"Testing 2^{f.b} − (n² + n + A) on the graphics card, 2,048 at a time")
    out, tested, ids, batches = Primes(), 0, [], 0
    while out.n < count:
        ns = f.candidates(1 << 16)[:2048]
        f.n0 += 1 << 16
        emit("batch", size=int(len(ns)))
        flags = cp.asnumpy(f.fermat(ns, progress=[time.perf_counter()])).astype(bool)
        tested += len(ns)
        batches += 1
        for k in cp.asnumpy(ns)[flags].tolist():
            c = k * k + k + f.a
            ids.append((out.add(f"2^{f.b} − {c}", len(str(f.value(k))), "probable"), c))
        emit("progress", unit="primes", done=out.n, total=count, tests=tested, found_total=out.n, batches=batches)
        emit("next", start=f.n0)
    emit("phase", text="Confirming each prime with PARI on the processor")
    with Pool(min(10, len(ids))) as pool:
        ok = pool.map(gk.pari_fermat3, [(f.b, c) for _, c in ids], chunksize=1)
    for (i, _), good in zip(ids, ok):
        emit("update", id=i, label="probable" if good else "not confirmed", details={"pari_confirms": bool(good)})
    return f"{tested:,} candidates tested, {out.n} probable primes; PARI confirms {sum(ok)} of {len(ok)}."


# ------------------------------------------------------------------ roof formula, 24,044 and 30,209 digits (gpu_roof_ntt.py hunt)
def run_roof_ntt(nl, batches, start, batch, work, **_):
    import numpy as np
    import gpu_roof_ntt as gr
    from gpu_under import cp
    f = gr.RoofNTT(nl)                                        # the sieve to 10^9, seed 0: the program's own A
    f.checkpoint = os.path.join(work, f"checkpoint_roof_{nl}.npz")
    f.m0 = max(1, start)
    emit("constants", A=str(f.A), bits=f.b, first_n=f.m0)
    b, A, digits = f.b, f.A, digits_of(f.b)
    out, tested, found = Primes(), 0, []
    for k in range(batches):
        if os.path.exists(f.checkpoint):
            ck = np.load(f.checkpoint)
            ns, state, hi = cp.asarray(ck["ms"]), cp.asarray(ck["state"]), int(ck["hi"])
            f.m0 = int(ck["m0"])
            emit("batch", size=int(len(ns)), resumed=round(1 - hi / f.b, 4))
            emit("phase", text=f"Batch {k + 1} of {batches}: carrying on a stopped batch from {1 - hi / f.b:.1%}")
            flags = f.test(ns, progress=[time.perf_counter(), 15], state=state, hi=hi, save_every=300)
        else:
            ns = f.next_batch(batch)
            emit("batch", size=int(len(ns)))
            emit("phase", text=f"Batch {k + 1} of {batches}: testing {len(ns):,} candidates on the graphics card")
            flags = f.test(ns, progress=[time.perf_counter(), 15], save_every=300)
        if os.path.exists(f.checkpoint):
            os.remove(f.checkpoint)
        flags = cp.asnumpy(flags).astype(bool)
        tested += len(ns)
        for n in cp.asnumpy(ns)[flags].tolist():
            c = f.c(int(n))
            found.append((out.add(f"2^{b} − {c}", digits, "checking", n=str(n)), c))
        emit("progress", unit="batches", done=k + 1, total=batches, tests=tested, found_total=out.n)
        emit("next", start=f.m0)
    del f
    free_gpu()
    emit("phase", text="Confirming each prime on the processor (GMP Fermat test, PARI BPSW)")
    for i, c in found:
        g, p = bool(gr.gmp_fermat3((b, c))), bool(gr.pari_bpsw((b, c)))
        emit("update", id=i, label="probable" if g and p else "not confirmed", details={"gmp_fermat_base_3": g, "pari_bpsw": p})
    return f"{tested:,} candidates of {digits:,} digits tested; {len(found)} passed on the graphics card."


# ------------------------------------------------------------------ proven shape up to 309 digits (gpu_proven.py find)
def run_proven_small(nl, count, start, **_):
    import gpu_proven as gp
    f = gp.Proven(nl, 10 ** 4)
    f.m0 = max(1, start)
    emit("constants", bits=f.b, a_bits=f.a, first_m=f.m0)
    emit("phase", text=f"Testing 2^{f.b} − n·2^{f.a} + 1 on the graphics card (Proth's test)")
    out, tests, total = Primes(), 0, 0
    while out.n < count:
        hits, cnt, n = f.step()
        tests += n
        total += cnt
        for v in hits[:count - out.n]:
            m = ((1 << f.b) + 1 - v) // (3 << f.a)
            out.add(f"2^{f.b} − {3 * m}·2^{f.a} + 1", len(str(v)), "proven")
        emit("progress", unit="primes", done=out.n, total=count, tests=tests, found_total=total)
        emit("next", start=f.m0)
    return f"{total:,} proven primes among {tests:,} numbers tested; {out.n:,} listed."


# ------------------------------------------------------------------ proven shape, 10,019 to 101,108 digits (gpu_proven_big.py hunt)
def run_proven_big(nl, batches, start, batch, work, **_):
    import numpy as np
    import gpu_proven_big as pb
    import gpu_trillion as gt
    from gpu_under import cp
    if nl >= 2000:
        import gpu_proven_ntt as gpn
        cls = gpn.Fast                                        # the sieve to 10^13 and the transform squaring
    else:
        cls = gt.Sieved                                       # the sieve to 10^13 and Karatsuba
    f = cls(nl)
    f.checkpoint = os.path.join(work, f"checkpoint_proven_{nl}.npz")
    f.m0 = max(1, start)
    digits = digits_of(f.b)
    emit("constants", bits=f.b, a_bits=f.a, first_m=f.m0, sieved_to=int(f.depth))
    out, tested = Primes(), 0
    for k in range(batches):
        if os.path.exists(f.checkpoint):
            ck = np.load(f.checkpoint)
            ms, state, hi = cp.asarray(ck["ms"]), cp.asarray(ck["state"]), int(ck["hi"])
            f.m0 = int(ck["m0"])
            emit("batch", size=int(len(ms)), resumed=round(1 - hi / f.b, 4))
            emit("phase", text=f"Batch {k + 1} of {batches}: carrying on a stopped batch from {1 - hi / f.b:.1%}")
            flags = f.test(ms, progress=[time.perf_counter(), 15], state=state, hi=hi, save_every=300)
        else:
            left = len(f.deep) - int(np.searchsorted(f.deep, np.uint64(f.m0)))
            if left < batch:
                raise SystemExit(f"Only {left:,} prepared candidates are left at this size; a batch needs {batch:,}.")
            ms = f.next_batch(batch)
            emit("batch", size=int(len(ms)))
            emit("phase", text=f"Batch {k + 1} of {batches}: testing {len(ms):,} candidates on the graphics card")
            flags = f.test(ms, progress=[time.perf_counter(), 15], save_every=300 if nl >= 2000 else None)
        if os.path.exists(f.checkpoint):
            os.remove(f.checkpoint)
        flags = cp.asnumpy(flags).astype(bool)
        tested += len(ms)
        found = [int(m) for m in cp.asnumpy(ms)[flags].tolist()]
        ids = [out.add(f"2^{f.b} − {3 * m}·2^{f.a} + 1", digits, "checking", m=str(m)) for m in found]
        left = len(f.deep) - int(np.searchsorted(f.deep, np.uint64(f.m0)))
        emit("next", start=f.m0, left=left)
        if found:
            emit("phase", text=f"Batch {k + 1}: proving {len(found)} prime(s) on the processor (GMP and PARI)")
        for i, m in zip(ids, found):                          # the proof: Proth's criterion again, on the CPU, twice
            kk = (1 << (f.b - f.a)) - 3 * m
            shape = 0 < kk < (1 << f.a) and f.value(m) == kk * (1 << f.a) + 1
            g, p = bool(pb.gmp_proth((f.b, f.a, m))), bool(pb.pari_proth((f.b, f.a, m)))
            emit("update", id=i, label="proven" if shape and g and p else "not confirmed",
                 details={"proth_shape_ok": shape, "gmp_confirms": g, "pari_confirms": p})
        emit("progress", unit="batches", done=k + 1, total=batches, tests=tested, found_total=out.n)
    return f"{tested:,} candidates of {digits:,} digits tested; {out.n} found."


# ------------------------------------------------------------------ spiral formula (gpu_spiral2.py hunt)
def run_spiral(L, count, start, work, **_):
    from multiprocessing import Pool
    import numpy as np
    import gpu_spiral as gs
    import gpu_spiral2 as g2
    import spiral_lab as sl
    skip = max(0, start)
    z = np.load(gs.sieved_path(L))
    za, zb = z["a"][skip:skip + count], z["b"][skip:skip + count]
    if len(za) < count:
        raise SystemExit(f"Only {len(za):,} prepared candidates are left at L = {L}.")
    f = g2.Spiral2(L)
    emit("constants", L=L, first_in_list=skip, list_length=int(len(z["a"])))
    emit("batch", size=int(len(za)))
    emit("phase", text=f"Testing {len(za):,} candidates on the graphics card (list positions {skip:,} to {skip + len(za) - 1:,})")
    flags = f.test(za, zb, progress=[time.perf_counter(), 15])
    found = [(int(a), int(b)) for a, b, fl in zip(za, zb, flags) if fl == 1]
    del f
    free_gpu()
    out = Primes()
    ids = [out.add(f"|({a} + {b}i)^{L} − i|²", len(str(sl.spiral(a, b, L))), "checking", a=a, b=b) for a, b in found]
    emit("progress", unit="batches", done=1, total=1, tests=int(len(za)), found_total=len(found))
    emit("next", start=skip + len(za), left=int(len(z["a"])) - skip - len(za))
    if found:
        emit("phase", text=f"Proving {len(found)} prime(s) on the processor (about 15 minutes each at L = 4,096, 35 at 8,192; several at once)")
        with Pool(min(10, len(found))) as pool:
            fermat = pool.map(gs.gmp_fermat3, [(a, b, L) for a, b in found])
            bpsw = pool.map(gs.pari_bpsw, [(a, b, L) for a, b in found])
            proofs = pool.map(gs._prove_job, [(a, b, L) for a, b in found])
        for i, g, p, (_, _, v, t, ps) in zip(ids, fermat, bpsw, proofs):
            label = "proven" if g and p and v == "PROVEN" else ("probable" if g and p else "not confirmed")
            emit("update", id=i, label=label, details={"gmp_fermat_base_3": bool(g), "pari_bpsw": bool(p), "curve_proof": v,
                                                       "proof_seconds": round(ps)})
    return f"{len(za):,} candidates tested; {len(found)} passed on the graphics card."


# ------------------------------------------------------------------ prime maker (gpu_wheel.py)
def run_wheel(x, **_):
    import numpy as np
    import gpu_deep as gd
    import catalog
    emit("phase", text="Loading the primes up to a billion (built once and kept in results/)")
    base = gd.primes_upto(10 ** 9)                            # odd primes up to 10^9
    total, last = 1, []
    if x <= 10 ** 9:
        i = int(np.searchsorted(base, np.uint32(x), side="right"))
        total += i
        last = [int(p) for p in base[max(0, i - 5):i]]
        emit("progress", unit="numbers", done=1, total=1, tests=x, found_total=total)
    else:
        import gpu_wheel as gw
        total += len(base)
        hi = x + (x % 2)                                       # the maker wants an even end; x + 1 is then even, so not prime
        sl = gw.WheelSlices(hi)
        emit("phase", text=f"Making the primes from 10⁹ to {x:,} on the graphics card")
        for B, idx in sl.run(10 ** 9, hi):
            total += len(idx)
            if len(idx):
                tail = idx[-5:].get().tolist()
                last = (last + [B + 2 * int(j) + 1 for j in tail])[-5:]
            done = min(x, B + 30 * gw.NB) - 10 ** 9                # one slice covers 30 * NB numbers
            emit("progress", unit="numbers", done=done, total=x - 10 ** 9, tests=done, found_total=total)
    known = catalog.PI.get(x)
    out = Primes()
    for p in reversed(last):
        out.add(str(p), len(str(p)), "proven", note="from the sieve")
    emit("summary", count=total, known_count=known, matches=(known == total) if known else None)
    return f"{total:,} primes up to {x:,}" + (f"; the known count is {known:,}: {'the same' if known == total else 'DIFFERENT'}" if known else "")


def digits_of(bits):
    return int(bits * math.log10(2)) + 1


ENGINES = {"factory": run_factory, "deep": run_deep, "kara": run_kara, "roof_ntt": run_roof_ntt,
           "proven_small": run_proven_small, "proven_big": run_proven_big, "spiral": run_spiral, "wheel": run_wheel}


def info():
    """Lengths of the prepared candidate lists (the server has no numpy)."""
    import numpy as np
    out = {}
    for name, key in (("sieved_1040", "ms"), ("sieved_3136", "ms"), ("sieved_10496", "ms"),
                      ("spiral_sieved_4096", "a"), ("spiral_sieved_8192", "a")):
        path = os.path.join(_paths.ROOT, "results", name + ".npz")
        if os.path.exists(path):
            out[name] = int(len(np.load(path)[key]))
    print(json.dumps(out))


def main():
    import catalog
    args = sys.argv[1:]
    if args[:1] == ["info"]:
        return info()
    method, size, amount, start, batch, work = args[1], int(args[2]), int(args[3]), int(args[4]), int(args[5]), args[6]
    s, amount, err = catalog.validate(method, size, amount)
    if err:
        emit("error", text=err)
        sys.exit(2)
    os.makedirs(work, exist_ok=True)
    emit("phase", text="Starting: loading the graphics-card library and building its routines")
    eng = s["engine"]
    kw = {"start": start, "batch": batch, "work": work}
    if eng == "spiral":
        text = run_spiral(size, amount, **kw)
    elif eng == "wheel":
        text = run_wheel(size, **kw)
    else:
        text = ENGINES[eng](size, amount, **kw)
    emit("end", text=text)


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        if isinstance(e.code, str):
            emit("error", text=e.code)
            sys.exit(3)
        raise
