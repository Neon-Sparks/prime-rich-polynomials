"""The control panel's runner: one run of one method, started by panel/server.py in its own process.

It calls the programs' own classes and functions (the same ones their `find` and `hunt` commands use) and does not
change what they compute. What it adds: progress and results as lines starting with "@@PANEL " (JSON) that the
server reads, a plain text file of the primes (results/panel/primes_<run id>.txt, written as the run goes), results
kept only under results/panel/ (the programs' `find`/`hunt` commands write fixed files in results/, which a panel run
must not touch), and a start point so that each panel run carries on where the last one stopped.

  python panel/worker.py info
  python panel/worker.py run METHOD SIZE AMOUNT START BATCH WORKDIR [out=PATH] [keep=...] [full=0|1] [n=N] [from=X]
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
FILE_CAP = 2 * 10 ** 9


def emit(ev, **kw):
    print("@@PANEL " + json.dumps(dict(ev=ev, t=round(time.perf_counter() - T0, 3), **kw)), flush=True)


def ascii_form(f):
    return f.replace("²", "^2").replace("−", "-").replace("·", "*")


class PrimeFile:
    """The run's primes file: appended to as the run goes, flushed every second, never above FILE_CAP."""

    def __init__(self, path, header=()):
        self.path, self.lines, self.capped, self.last = path, 0, False, 0.0
        self.fh = open(path, "a", encoding="utf-8", newline="\n") if path else None
        if self.fh and header and os.path.getsize(path) == 0:
            self.fh.write("".join(f"# {h}\n" for h in header))
        self.tick(True)

    def write(self, lines):
        if not self.fh or self.capped or not lines:
            return
        data = "".join(l + "\n" for l in lines)
        room = FILE_CAP - self.size()
        if len(data) > room:                                   # keep whole lines up to the cap, then stop writing
            keep, used = [], 0
            for l in lines:
                if used + len(l) + 1 > room:
                    break
                keep.append(l)
                used += len(l) + 1
            data, lines = "".join(l + "\n" for l in keep), keep
            self.capped = True
            emit("file_capped", text="The primes file reached the 2 GB limit for one run; later primes are counted but not written.")
        self.fh.write(data)
        self.fh.flush()                                        # so that a stopped run's file holds everything found so far
        self.lines += len(lines)
        self.tick()

    def size(self):
        self.fh.flush()
        return os.path.getsize(self.path)

    def tick(self, force=False):
        if self.fh and (force or time.perf_counter() - self.last > 1.0):
            emit("file", path=self.path, lines=self.lines, bytes=self.size(), capped=self.capped)
            self.last = time.perf_counter()

    def close(self, footer=None):
        if self.fh:
            if footer:
                self.fh.write(f"# {ascii_form(footer)}\n")
            self.tick(True)
            self.fh.close()


LIST_MAX = 5000                        # primes listed on the page and in the run's record; the file has them all


class Primes:
    """Numbers the prime events (the sample shown on the page) and keeps count."""

    def __init__(self):
        self.n = 0

    def add(self, formula, digits, label, **details):
        self.n += 1
        if self.n <= LIST_MAX:
            emit("prime", id=self.n, formula=formula, digits=int(digits), label=label, details=details)
        return self.n


def gmp_check(N):
    """An independent look on the processor with GMP: (is it prime?, how it was checked)."""
    import gmpy2
    N = gmpy2.mpz(N)
    d = int(N.bit_length() * 0.30103) + 1
    if d <= 2000:
        return bool(gmpy2.is_prime(N, 25)), "double-checked on the processor (GMP, 25 Miller-Rabin rounds)"
    if d <= 20000:
        return bool(gmpy2.is_strong_prp(N, 3)), "double-checked on the processor (GMP strong test to base 3)"
    return bool(gmpy2.is_fermat_prp(N, 3)), "double-checked on the processor (GMP Fermat test to base 3)"


class Checker:
    """At untested sizes: every listed prime is re-checked with GMP before it is listed, and in the first batch a sample
    of 8 candidates the card called composite is re-checked too. Any disagreement stops the run."""

    def __init__(self, on, digits=0):
        self.on, self.sampled = on, False
        self.size = 8 if digits <= 20000 else 2                  # GMP takes minutes per number above 20,000 digits

    def fail(self, text):
        emit("recheck_failed", text=text)
        raise SystemExit("A re-check on the processor disagreed with the graphics card: " + text)

    def prime(self, N, name):
        if not self.on:
            return {}
        ok, how = gmp_check(N)
        if not ok:
            self.fail(f"the card said {name} is (probably) prime, GMP says it is not.")
        return {"recheck": how}

    def composites(self, values, name_of=str):
        if not self.on or self.sampled or not values:
            return
        self.sampled = True
        vals = values[:self.size]
        for N in vals:
            ok, _ = gmp_check(N)
            if ok:
                self.fail(f"the card said {name_of(N)} is not prime, GMP says it is.")
        emit("recheck", composites_checked=len(vals), agree=True,
             text=f"{len(vals)} candidates the graphics card called composite were re-checked with GMP: all composite.")


def used(text, **constants):
    """What the run is really using, in plain words, and the constants in full (shown in the 'This run' box)."""
    emit("used", text=text, constants={k: str(v) for k, v in constants.items()})
    return text


def line(formula, digits, label, value=None):
    return f"{ascii_form(formula)}\t{digits}\t{label}" + (f"\t{value}" if value is not None else "")


def free_gpu():
    from gpu_under import cp
    cp.get_default_memory_pool().free_all_blocks()


# ------------------------------------------------------------------ 2D formula (gpu_factory.py find)
def run_factory(digits, count, start, opt, **_):
    from cypari import pari
    import gpu_factory as gf
    import primetool as pt
    from gpu_factory import cp
    a, top = pt.quick_quadratic(digits)
    f = gf.Factory(a, bound=10 ** 4)
    f.n0 = max(1, start)
    pf = opt["file"](["2D formula n^2 + n + A, probable primes (base-2 Fermat test; the listed ones also pass PARI's BPSW)",
                      f"A = {a}", "columns: formula with n, digits, kind" + (", the number in full" if opt["full"] else "")])
    emit("constants", A=str(a), A_digits=len(str(a)), dodges_to=top, first_n=f.n0)
    emit("phase", text=f"Testing n² + n + A from n = {f.n0:,} on the graphics card")
    out, tests, total = Primes(), 0, 0
    first = f.n0
    chk = Checker(opt["check"])
    note = used(f"n² + n + A, with A = the {len(str(a))}-digit constant A, about to try n from {first:,}.", A=a)
    while out.n < count:
        n_before = f.n0
        hits, n = f.step()
        if chk.on and not chk.sampled:                        # 8 sieve survivors the card called composite
            import gmpy2
            hitset = set(cp.asnumpy(hits[:100000]).tolist())
            sieve = gmpy2.primorial(10 ** 4) // 2
            comp = [f.value(x) for x in range(n_before, n_before + 20000)
                    if x not in hitset and gmpy2.gcd(f.value(x), sieve) == 1][:8]
            chk.composites(comp)
        tests += n
        total += len(hits)
        note = used(f"n² + n + A, with A = the {len(str(a))}-digit constant A, tried for n from {first:,} to {f.n0 - 1:,}.", A=a)
        listed = []
        for x in cp.asnumpy(hits[:count - out.n]).tolist():
            v = f.value(int(x))
            ok = bool(pari(f"ispseudoprime({v})"))           # the find command asserts this for every prime it prints
            out.add("n² + n + A", len(str(v)), "probable" if ok else "failed the check", n=str(x),
                    **(chk.prime(v, f"n = {x}") if out.n < LIST_MAX else {}))
            listed.append(line(f"n^2 + n + A, n = {x}", len(str(v)), "probable" if ok else "failed the check", v if opt["full"] else None))
        if opt["keep"] == "all":
            rest = cp.asnumpy(hits[len(listed):]).tolist()
            listed += [line(f"n^2 + n + A, n = {x}", digits, "probable", f.value(x) if opt["full"] else None) for x in rest]
        pf.write(listed)
        emit("progress", unit="primes", done=out.n, total=count, tests=tests, found_total=total)
        emit("next", start=f.n0)                              # after every step, so a stopped run is not repeated
    pf.close(note)
    return f"{total:,} probable primes among {tests:,} numbers tested; {out.n:,} listed."


# ------------------------------------------------------------------ roof formula up to 1,002 digits (gpu_deep.py find)
def deep_step(f):
    """gpu_under.Under.step, without its limit of 400 primes per step (so every prime can go to the file)."""
    import gpu_under as gu
    from gpu_under import cp
    s = f.batch
    if f.n0 + s >= gu.N_MAX:
        f.new_a()
        s = f.batch
    ns = f.candidates(s)
    a = f.a
    f.n0 += s
    flags = f.fermat(ns)
    comp = [f.value(int(x), a) for x in cp.asnumpy(ns[flags == 0][:8]).tolist()]
    return [f.value(int(x), a) for x in cp.asnumpy(ns[flags == 1]).tolist()], len(ns), comp


def run_deep(nl, count, start, opt, **_):
    import gpu_deep as gd
    seed = max(0, start)
    f = gd.DeepUnder(nl, 10 ** 9, seed=seed)
    pf = opt["file"]([f"Roof formula 2^{f.b} - c with c = n^2 + n + A, probable primes (base-3 Fermat test)",
                      "columns: formula, digits, kind" + (", the number in full" if opt["full"] else "")])
    emit("constants", seed=seed, A=str(f.a), bits=f.b)
    emit("phase", text=f"Testing 2^{f.b} − (n² + n + A) on the graphics card (start number {seed})")
    emit("next", start=seed + 1)                              # the next run, even after a stop, uses a new A
    f.limit = f.batch = min(f.batch, 1 << 14)                 # run(pace=1.0), as the find command does
    out, tests, total = Primes(), 0, 0
    chk = Checker(opt["check"])
    note = used(f"2^b − (n² + n + A), with b = {f.b} and A = {f.a}, about to try n from 1.", b=f.b, A=f.a)
    while out.n < count:
        t1 = time.perf_counter()
        a_was = f.a
        hits, n, comp = deep_step(f)
        chk.composites(comp, lambda N: f"2^{f.b} - {(1 << f.b) - N}")
        if f.a != a_was:
            note = used(f"2^b − (n² + n + A), with b = {f.b}; A changed to {f.a} after n reached about 2.1 billion.", b=f.b, A=f.a)
        note = used(f"2^b − (n² + n + A), with b = {f.b} and A = {f.a}, tried for n from 1 to {f.n0 - 1:,}.", b=f.b, A=f.a)
        grow = min(4.0, 1.0 / max(time.perf_counter() - t1, 1e-3))
        f.limit = int(min(1 << 24, max(1 << 12, f.batch * grow)))
        f.batch = min(f.cap, f.limit)
        tests += n
        total += len(hits)
        listed = hits[:count - out.n]
        for v in listed:
            out.add(f"2^{f.b} − {(1 << f.b) - v}", len(str(v)), "probable",
                    **(chk.prime(v, f"2^{f.b} - {(1 << f.b) - v}") if out.n < LIST_MAX else {}))
        keep = hits if opt["keep"] == "all" else listed
        pf.write([line(f"2^{f.b} - {(1 << f.b) - v}", len(str(v)), "probable", v if opt["full"] else None) for v in keep])
        emit("progress", unit="primes", done=out.n, total=count, tests=tests, found_total=total)
    pf.close(note)
    return f"{total:,} probable primes among {tests:,} numbers tested; {out.n:,} listed."


# ------------------------------------------------------------------ roof formula, 2,004 to 10,019 digits (gpu_kara.py find)
def run_kara(nl, count, start, opt, **_):
    from multiprocessing import Pool
    import gpu_kara as gk
    from gpu_under import cp
    f = gk.make(gk.DeepBig, nl, 10 ** 9)
    f.n0 = max(1, start)
    pf = opt["file"]([f"Roof formula 2^{f.b} - c, probable primes (base-3 Fermat test on the graphics card; PARI checks them at the end)",
                      "columns: formula, digits, kind" + (", the number in full" if opt["full"] else "")])
    emit("constants", A=str(f.a), bits=f.b, first_n=f.n0)
    emit("phase", text=f"Testing 2^{f.b} − (n² + n + A) on the graphics card, 2,048 at a time")
    out, tested, ids, batches = Primes(), 0, [], 0
    chk = Checker(opt["check"])
    first = f.n0
    note = used(f"2^b − (n² + n + A), with b = {f.b} and A = {f.a}, about to try n from {first:,}.", b=f.b, A=f.a)
    while out.n < count:
        ns = f.candidates(1 << 16)[:2048]
        f.n0 += 1 << 16
        note = used(f"2^b − (n² + n + A), with b = {f.b} and A = {f.a}: the first 2,048 survivors of the sieve in each block "
                    f"of 65,536 values of n, n from {first:,} to {f.n0 - 1:,}.", b=f.b, A=f.a)
        emit("batch", size=int(len(ns)))
        flags = cp.asnumpy(f.fermat(ns, progress=[time.perf_counter()])).astype(bool)
        tested += len(ns)
        batches += 1
        rows = []
        chk.composites([f.value(int(k)) for k in cp.asnumpy(ns)[~flags][:8].tolist()],
                       lambda N: f"2^{f.b} - {(1 << f.b) - N}")
        for k in cp.asnumpy(ns)[flags].tolist():
            c = k * k + k + f.a
            if chk.on:
                emit("phase", text=f"Re-checking 2^{f.b} − {c} on the processor with GMP")
            ids.append((out.add(f"2^{f.b} − {c}", len(str(f.value(k))), "probable", **chk.prime(f.value(k), f"2^{f.b} - {c}")), c))
            rows.append(line(f"2^{f.b} - {c}", digits_of(f.b), "probable", f.value(k) if opt["full"] else None))
        pf.write(rows)
        emit("progress", unit="primes", done=out.n, total=count, tests=tested, found_total=out.n, batches=batches)
        emit("next", start=f.n0)
    emit("phase", text="Confirming each prime with PARI on the processor")
    with Pool(min(10, len(ids))) as pool:
        ok = pool.map(gk.pari_fermat3, [(f.b, c) for _, c in ids], chunksize=1)
    for (i, c), good in zip(ids, ok):
        emit("update", id=i, label="probable" if good else "not confirmed", details={"pari_confirms": bool(good)})
        if not good:
            pf.write([f"# correction: 2^{f.b} - {c} was NOT confirmed by PARI"])
    pf.close(note)
    return f"{tested:,} candidates tested, {out.n} probable primes; PARI confirms {sum(ok)} of {len(ok)}."


# ------------------------------------------------------------------ roof formula, 24,044 and 30,209 digits (gpu_roof_ntt.py hunt)
def run_roof_ntt(nl, batches, start, batch, work, opt, **_):
    import numpy as np
    import gpu_roof_ntt as gr
    from gpu_under import cp
    f = gr.RoofNTT(nl)                                        # the sieve to 10^9, seed 0: the program's own A
    f.checkpoint = os.path.join(work, f"checkpoint_roof_{nl}.npz")
    f.m0 = max(1, start)
    pf = opt["file"]([f"Roof formula 2^{f.b} - c, probable primes (GPU Fermat test, then GMP Fermat and PARI BPSW)",
                      "columns: formula, digits, kind" + (", the number in full" if opt["full"] else "")])
    emit("constants", A=str(f.A), bits=f.b, first_n=f.m0)
    b, A, digits = f.b, f.A, digits_of(f.b)
    out, tested, found = Primes(), 0, []
    chk = Checker(opt["check"], digits)
    first = f.m0
    note = used(f"2^b − (n² + n + A), with b = {b} and A = {A}, n from {first:,} (survivors of the sieve to a billion).", b=b, A=A)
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
        if chk.on and not chk.sampled:
            emit("phase", text="Re-checking a sample of the candidates the card called composite, with GMP on the processor")
        chk.composites([(1 << b) - f.c(int(n)) for n in cp.asnumpy(ns)[~flags][:8].tolist()], lambda N: f"2^{b} - {(1 << b) - N}")
        for n in cp.asnumpy(ns)[flags].tolist():
            c = f.c(int(n))
            found.append((out.add(f"2^{b} − {c}", digits, "checking", n=str(n)), c))
        emit("progress", unit="batches", done=k + 1, total=batches, tests=tested, found_total=out.n)
        emit("next", start=f.m0)
        note = used(f"2^b − (n² + n + A), with b = {b} and A = {A}, tried for n from {first:,} to {f.m0 - 1:,} "
                    "(survivors of the sieve to a billion).", b=b, A=A)
    del f
    free_gpu()
    emit("phase", text="Confirming each prime on the processor (GMP Fermat test, PARI BPSW)")
    for i, c in found:
        g, p = bool(gr.gmp_fermat3((b, c))), bool(gr.pari_bpsw((b, c)))
        label = "probable" if g and p else "not confirmed"
        emit("update", id=i, label=label, details={"gmp_fermat_base_3": g, "pari_bpsw": p})
        pf.write([line(f"2^{b} - {c}", digits, label, (1 << b) - c if opt["full"] else None)])
    pf.close(note)
    return f"{tested:,} candidates of {digits:,} digits tested; {len(found)} passed on the graphics card."


# ------------------------------------------------------------------ proven shape up to 309 digits (gpu_proven.py find)
def proven_step(f):
    """gpu_proven.Proven.step, without its limit of 400 primes per step."""
    import gpu_proven as gp
    from gpu_under import cp
    s = f.batch
    if f.m0 + s >= gp.M_MAX:
        raise SystemExit("Ran out of numbers of this shape at this size; use a larger size.")
    ms = f.candidates(s)
    f.m0 += s
    flags = f.test(ms)
    return [int(m) for m in cp.asnumpy(ms[flags == 1]).tolist()], len(ms)


def run_proven_small(nl, count, start, opt, **_):
    import gpu_proven as gp
    f = gp.Proven(nl, 10 ** 4)
    f.m0 = max(1, start)
    pf = opt["file"]([f"Proven shape 2^{f.b} - n*2^{f.a} + 1 with n = 3m, proven primes (Proth's theorem)",
                      "columns: formula, digits, kind" + (", the number in full" if opt["full"] else "")])
    emit("constants", bits=f.b, a_bits=f.a, first_m=f.m0)
    emit("phase", text=f"Testing 2^{f.b} − n·2^{f.a} + 1 on the graphics card (Proth's test)")
    out, tests, total = Primes(), 0, 0
    dg = digits_of(f.b)
    first = f.m0
    note = used(f"2^b − n·2^a + 1, with b = {f.b}, a = {f.a} and n = 3m, about to try m from {first:,}.", b=f.b, a=f.a)
    while out.n < count:
        hits, n = proven_step(f)
        note = used(f"2^b − n·2^a + 1, with b = {f.b}, a = {f.a} and n = 3m, tried for m from {first:,} to {f.m0 - 1:,} "
                    f"(n from {3 * first:,} to {3 * (f.m0 - 1):,}).", b=f.b, a=f.a)
        tests += n
        total += len(hits)
        listed = hits[:count - out.n]
        for m in listed:
            out.add(f"2^{f.b} − {3 * m}·2^{f.a} + 1", len(str(f.value(m))), "proven")
        keep = hits if opt["keep"] == "all" else listed
        pf.write([line(f"2^{f.b} - {3 * m}*2^{f.a} + 1", dg, "proven", f.value(m) if opt["full"] else None) for m in keep])
        emit("progress", unit="primes", done=out.n, total=count, tests=tests, found_total=total)
        emit("next", start=f.m0)
    pf.close(note)
    return f"{total:,} proven primes among {tests:,} numbers tested; {out.n:,} listed."


# ------------------------------------------------------------------ proven shape, 10,019 to 101,108 digits (gpu_proven_big.py hunt)
def run_proven_big(nl, batches, start, batch, work, opt, **_):
    import numpy as np
    import gpu_proven_big as pb
    import gpu_trillion as gt
    from gpu_under import cp
    import gpu_proven_ntt as gpn
    has_list = os.path.exists(os.path.join(_paths.ROOT, "results", f"sieved_{nl}.npz"))
    if nl >= 2000:
        cls = gpn.Fast if has_list else gpn.ProvenNTT        # transform squaring; sieve to 10^13 where the list exists
    else:
        cls = gt.Sieved if has_list else pb.ProvenBig        # Karatsuba; sieve to 10^13 where the list exists, else to 10^9
    f = cls(nl)
    f.checkpoint = os.path.join(work, f"checkpoint_proven_{nl}.npz")
    f.m0 = max(1, start)
    digits = digits_of(f.b)
    pf = opt["file"]([f"Proven shape 2^{f.b} - n*2^{f.a} + 1, proven by Proth's theorem (GPU, then GMP and PARI on the processor)",
                      "columns: formula, digits, kind" + (", the number in full" if opt["full"] else "")])
    emit("constants", bits=f.b, a_bits=f.a, first_m=f.m0, sieved_to=int(getattr(f, "depth", 10 ** 9)))
    out, tested = Primes(), 0
    chk = Checker(opt["check"], digits)
    first = f.m0
    where = (f"m taken from the list sieved to 10 trillion (results/sieved_{nl}.npz)" if has_list else
             "m taken from the survivors of the program's own sieve to a billion (no deeper list exists for this size)")
    note = used(f"2^b − n·2^a + 1, with b = {f.b}, a = {f.a} and n = 3m, {where}, from m = {first:,}.", b=f.b, a=f.a)
    for k in range(batches):
        if os.path.exists(f.checkpoint):
            ck = np.load(f.checkpoint)
            ms, state, hi = cp.asarray(ck["ms"]), cp.asarray(ck["state"]), int(ck["hi"])
            f.m0 = int(ck["m0"])
            emit("batch", size=int(len(ms)), resumed=round(1 - hi / f.b, 4))
            emit("phase", text=f"Batch {k + 1} of {batches}: carrying on a stopped batch from {1 - hi / f.b:.1%}")
            flags = f.test(ms, progress=[time.perf_counter(), 15], state=state, hi=hi, save_every=300)
        else:
            left = len(f.deep) - int(np.searchsorted(f.deep, np.uint64(f.m0))) if has_list else batch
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
        left = len(f.deep) - int(np.searchsorted(f.deep, np.uint64(f.m0))) if has_list else None
        emit("next", start=f.m0, left=left)
        note = used(f"2^b − n·2^a + 1, with b = {f.b}, a = {f.a} and n = 3m, {where}, m from {first:,} to {f.m0 - 1:,}.", b=f.b, a=f.a)
        if chk.on and not chk.sampled:
            emit("phase", text="Re-checking a sample of the candidates the card called composite, with GMP on the processor")
        chk.composites([f.value(int(m)) for m in cp.asnumpy(ms)[~flags][:8].tolist()],
                       lambda N: f"2^{f.b} - {((1 << f.b) + 1 - N) // (1 << f.a)}*2^{f.a} + 1")
        if found:
            emit("phase", text=f"Batch {k + 1}: proving {len(found)} prime(s) on the processor (GMP and PARI)")
        for i, m in zip(ids, found):                          # the proof: Proth's criterion again, on the CPU, twice
            kk = (1 << (f.b - f.a)) - 3 * m
            shape = 0 < kk < (1 << f.a) and f.value(m) == kk * (1 << f.a) + 1
            g, p = bool(pb.gmp_proth((f.b, f.a, m))), bool(pb.pari_proth((f.b, f.a, m)))
            label = "proven" if shape and g and p else "not confirmed"
            emit("update", id=i, label=label, details={"proth_shape_ok": shape, "gmp_confirms": g, "pari_confirms": p})
            pf.write([line(f"2^{f.b} - {3 * m}*2^{f.a} + 1", digits, label, f.value(m) if opt["full"] else None)])
        emit("progress", unit="batches", done=k + 1, total=batches, tests=tested, found_total=out.n)
    pf.close(note)
    return f"{tested:,} candidates of {digits:,} digits tested; {out.n} found."


# ------------------------------------------------------------------ spiral formula (gpu_spiral2.py hunt)
def run_spiral(L, count, start, work, opt, **_):
    from multiprocessing import Pool
    import numpy as np
    import gpu_spiral as gs
    import gpu_spiral2 as g2
    import spiral_lab as sl
    import catalog
    skip = max(0, start)
    path = catalog.spiral_list(L)
    if not os.path.exists(path):                              # build the list (Spiral.sieve, as gpu_spiral.py sieve does)
        emit("phase", text=f"Stage 1: building the candidate list for L = {L:,} (sieve with the primes 1 mod {4 * L:,} below 4 billion)")
        emit("batch", size=0)
        s0 = g2.Spiral2(L)
        a, b, fac, ps, secs = s0.sieve(s0.nmax // 2, s0.nmax)
        keep = fac == 0
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez(path, a=a[keep], b=b[keep])
        emit("phase", text=f"Stage 1 done: {len(a):,} candidates, {int(keep.sum()):,} left after the sieve ({secs:.0f} s); "
                           f"kept in {path}")
        del s0
        free_gpu()
    z = np.load(path)
    za, zb = z["a"][skip:skip + count], z["b"][skip:skip + count]
    if len(za) < count:
        raise SystemExit(f"Only {len(za):,} prepared candidates are left at L = {L}.")
    f = g2.Spiral2(L)
    chk = Checker(opt["check"], len(str(sl.spiral(int(za[0]), int(zb[0]), L))) if len(za) else 0)
    pf = opt["file"]([f"Spiral formula |(a + bi)^{L} - i|^2; proven by the curve proof on the processor",
                      "columns: formula, digits, kind" + (", the number in full" if opt["full"] else "")])
    emit("constants", L=L, first_in_list=skip, list_length=int(len(z["a"])))
    note = used(f"|z^L − i|², with L = {L} and z = a + bi taken from positions {skip:,} to {skip + len(za) - 1:,} of the "
                f"prepared list of {len(z['a']):,} candidates ({os.path.relpath(path, _paths.ROOT)}).", L=L)
    emit("batch", size=int(len(za)))
    emit("phase", text=f"Testing {len(za):,} candidates on the graphics card (list positions {skip:,} to {skip + len(za) - 1:,})")
    flags = f.test(za, zb, progress=[time.perf_counter(), 15])
    found = [(int(a), int(b)) for a, b, fl in zip(za, zb, flags) if fl == 1]
    if (flags == 2).any():
        emit("phase", text=f"{int((flags == 2).sum())} candidate(s) had an unsettled carry and were not decided")
    if chk.on:
        emit("phase", text="Re-checking a sample of the candidates the card called composite, with GMP on the processor")
        chk.composites([sl.spiral(int(a), int(b), L) for a, b, fl in zip(za, zb, flags) if fl == 0][:8])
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
        for i, (a, b), g, p, (_, _, v, t, ps) in zip(ids, found, fermat, bpsw, proofs):
            label = "proven" if g and p and v == "PROVEN" else ("probable" if g and p else "not confirmed")
            emit("update", id=i, label=label, details={"gmp_fermat_base_3": bool(g), "pari_bpsw": bool(p), "curve_proof": v,
                                                       "proof_seconds": round(ps)})
            N = sl.spiral(a, b, L)
            pf.write([line(f"|({a} + {b}i)^{L} - i|^2", len(str(N)), label, N if opt["full"] else None)])
    pf.close(note)
    return f"{len(za):,} candidates tested; {len(found)} passed on the graphics card."


# ------------------------------------------------------------------ spiral formula, any size (gpu_spiral_wide.py) and space spiral (gpu_space.py)
def run_grid(method, digits, count, start, batch, work, opt, **_):
    """As the programs' own hunt commands do: sieve a patch of the grid on the card, test the survivors on the card, then
    check them on the processor (and, for the wide spiral, prove them). Candidates are taken patch after patch to the right;
    the start point is patch * 10^6 + position among that patch's survivors. Nothing is written to the programs' own records."""
    from multiprocessing import Pool
    import numpy as np
    import catalog
    import gpu_spiral as gs
    import spiral_lab as sl
    wide = method == "wide"
    if wide:
        import gpu_spiral_wide as mod
    else:
        import gpu_space as mod
    L = catalog.grid_L(method, digits)
    if L is None:
        raise SystemExit("This size is beyond the program's arithmetic.")
    num = (lambda x, y: sl.spiral(x, y, L)) if wide else (lambda x, y: mod.number(x, y, L))
    limit, W, H = catalog.grid_limit(L), catalog.GRID_COLS, catalog.GRID_ROWS
    f = mod.Wide(L) if wide else mod.Space(L)
    A0 = (mod.window_for(L, int(10 ** (digits / L)) + 1, rows=H, cols=W) if wide else mod.window_for(L, digits, rows=H, cols=W))[0]
    if wide:
        form = lambda x, y: f"|({x} + {y}i)^{L} − i|²"
        plain = lambda x, y: f"|({x} + {y}i)^{L} - i|^2"
        coords = "z = a + bi, columns a"
    else:
        form = lambda x, y: f"|z^{L} − i·w^{L}|² with w = {x} + {y}i, z = 3w + 1"
        plain = lambda x, y: f"|z^{L} - i*w^{L}|^2 with w = {x} + {y}i, z = 3w + 1"
        coords = "w = c + di, columns c"
    pf = opt["file"]([(f"Spiral formula, any size |z^{L} - i|^2 (gpu/gpu_spiral_wide.py); proven by the curve proof on the processor" if wide else
                       f"Space spiral |z^{L} - i*w^{L}|^2 with z = 3w + 1 (gpu/gpu_space.py); probable primes; no proof is known for this shape"),
                      "columns: formula, digits, kind" + (", the number in full" if opt["full"] else "")])
    emit("constants", L=L, first_column=A0, columns=W, rows=H, sieved_to=limit)
    emit("phase", text=f"Listing the sieve primes (the primes 1 mod {4 * L:,} below {catalog.fmt_big(limit)})")
    ps, hs = gs.Spiral.sieve_primes(f, limit)
    k, pos = divmod(max(0, start), 10 ** 6)
    first_k = k
    cache = {}

    def survivors(k):
        if k not in cache:
            cache.clear()
            emit("phase", text=f"Sieving patch {k + 1:,} of the grid on the graphics card ({coords} {A0 + k * W:,} to {A0 + (k + 1) * W - 1:,}, rows 1 to {H})")
            a, b, fac, _, secs = f.sieve(A0 + k * W, W, 1, H, limit, primes=(ps, hs))
            if len(a) == 0:
                raise SystemExit("The grid points at this size have run out within the program's arithmetic. Choose a slightly different size.")
            keep = fac == 0
            cache[k] = (a[keep], b[keep])
        return cache[k]

    def take(n):
        nonlocal k, pos
        xa, xb, empty = [], [], 0
        while n > 0:
            a, b = survivors(k)
            ga, gb = a[pos:pos + n], b[pos:pos + n]
            xa.append(ga)
            xb.append(gb)
            n -= len(ga)
            pos += len(ga)
            empty = empty + 1 if len(ga) == 0 else 0
            if empty > 50:
                raise SystemExit("The sieve left no candidates in 50 patches of the grid in a row.")
            if pos >= len(a):
                k, pos = k + 1, 0
        return np.concatenate(xa), np.concatenate(xb)

    chk = Checker(opt["check"], digits)
    out, found, flagged, tested = Primes(), [], [], 0
    batch = max(1, batch or count)
    nb = -(-count // batch)
    note = ""
    for j in range(nb):
        za, zb = take(min(batch, count - tested))
        note = used(f"{'|z^L − i|²' if wide else '|z^L − i·w^L|² with z = 3w + 1'}, with L = {L:,}; {coords} from {A0 + first_k * W:,} to "
                    f"{A0 + (k + 1) * W - 1:,}, rows 1 to {H} (patches {first_k + 1:,} to {k + 1:,} of the grid), sieved with the primes "
                    f"1 mod {4 * L:,} below {catalog.fmt_big(limit)}; {tested + len(za):,} candidates taken.", L=L)
        emit("batch", size=int(len(za)))
        emit("phase", text=f"Batch {j + 1} of {nb}: testing {len(za):,} candidates on the graphics card (Fermat test to base 3)")
        flags = f.test(za, zb, progress=[time.perf_counter(), 15])
        tested += len(za)
        if chk.on and not chk.sampled:
            emit("phase", text="Re-checking a sample of the candidates the card called composite, with GMP on the processor")
        chk.composites([f.number(int(x), int(y)) for x, y, fl in zip(za, zb, flags) if fl == 0][:8])
        for x, y, fl in zip(za, zb, flags):
            if fl == 1:
                x, y = int(x), int(y)
                found.append((out.add(form(x, y), len(str(f.number(x, y))), "checking", **({"a": x, "b": y} if wide else {"c": x, "d": y})), x, y))
            elif fl == 2:
                flagged.append((int(x), int(y)))
        emit("progress", unit="batches", done=j + 1, total=nb, tests=tested, found_total=out.n)
        emit("next", start=k * 10 ** 6 + pos)
    del f
    free_gpu()
    if flagged:                                                # flagged on the card: not a verdict; GMP decides
        emit("phase", text=f"{len(flagged)} candidate(s) flagged on the card (a carry did not settle): re-testing them with GMP on the processor")
        with Pool(min(8, len(flagged))) as pool:
            again = pool.map(mod._gmp, [(x, y, L) for x, y in flagged])
        for (x, y), g in zip(flagged, again):
            if g:
                found.append((out.add(form(x, y), len(str(num(x, y))), "checking",
                                      flagged_on_card=True), x, y))
    proven = confirmed = 0
    if found:
        what = (f"Confirming {len(found)} prime(s) with GMP and PARI, then proving them on the processor (several at once)" if wide else
                f"Checking {len(found)} probable prime(s) with GMP and PARI on the processor")
        emit("phase", text=what)
        jobs = [(x, y, L) for _, x, y in found]
        with Pool(min(8, len(found))) as pool:
            fermat = pool.map(mod._gmp, jobs)
            bpsw = pool.map(mod._bpsw, jobs)
            proofs = pool.map(mod._prove, jobs) if wide else [None] * len(jobs)
        for (i, x, y), g, p, pr in zip(found, fermat, bpsw, proofs):
            g, p = bool(g), bool(p)
            if chk.on and not g:
                chk.fail(f"the card said {plain(x, y)} is (probably) prime, GMP says it is not.")
            details = {"gmp_fermat_base_3": g, "pari_bpsw": p}
            if chk.on:
                details["recheck"] = "double-checked on the processor (GMP Fermat test to base 3)"
            if wide:
                v, secs = pr[2], pr[4]
                label = "proven" if g and p and v == "PROVEN" else ("probable" if g and p else "not confirmed")
                details.update(curve_proof=v, proof_seconds=round(secs))
                proven += label == "proven"
            else:
                label = "probable" if g and p else "not confirmed"
                details["note"] = "probable prime; no proof is known for this shape"
            confirmed += g and p
            emit("update", id=i, label=label, details=details)
            N = num(x, y)
            pf.write([line(plain(x, y), len(str(N)), label, N if opt["full"] else None)])
    pf.close(note)
    if wide:
        return f"{tested:,} candidates tested; {len(found)} passed on the graphics card; {proven} proven."
    return (f"{tested:,} candidates tested; {len(found)} passed on the graphics card; {confirmed} probable primes "
            "(probable primes; no proof is known for this shape).")


# ------------------------------------------------------------------ prime maker (gpu_wheel.py)
def run_wheel(x, opt, **_):
    """Counts every prime up to x. Keeps, as asked: only the count; the largest N primes; or every prime from a start."""
    import numpy as np
    import gpu_deep as gd
    import catalog
    keep, N, frm = opt["keep"], opt["n"], opt["from"]
    pf = opt["file"](()) if keep in ("largest", "range") else None
    used(f"Every prime up to {x:,} is counted. Kept in the file: " +
         {"count": "nothing (only the count).", "largest": f"the largest {N:,} primes up to {x:,}.",
          "range": f"every prime from {frm:,} up to {x:,}."}[keep], limit=x)
    emit("phase", text="Loading the primes up to a billion (built once and kept in results/)")
    base = gd.primes_upto(10 ** 9)                            # odd primes up to 10^9
    total, last = 1, []
    tail = np.array([2], np.uint64) if x >= 2 else np.zeros(0, np.uint64)

    def put(arr):
        """arr: ascending primes (numpy uint64) of the stretch just made."""
        nonlocal tail
        if keep == "largest":
            tail = np.concatenate([tail, arr])[-N:] if len(arr) < N else arr[-N:]
        elif keep == "range":
            sel = arr[arr >= frm]
            for i in range(0, len(sel), 1 << 20):
                pf.write([str(v) for v in sel[i:i + (1 << 20)].tolist()])

    if keep == "range" and frm <= 2:
        pf.write(["2"])
    small = base[:int(np.searchsorted(base, np.uint32(min(x, 10 ** 9)), side="right"))]
    total += len(small)
    last = [2] + [int(p) for p in small[-5:]]
    if keep in ("largest", "range") and (keep == "largest" or frm <= min(x, 10 ** 9)):
        put(small.astype(np.uint64))
    if x <= 10 ** 9:
        emit("progress", unit="numbers", done=1, total=1, tests=x, found_total=total)
    else:
        import gpu_wheel as gw
        hi = x + (x % 2)                                       # the maker wants an even end; x + 1 is then even, so not prime
        sl = gw.WheelSlices(hi)
        emit("phase", text=f"Making the primes from 1 billion to {catalog.fmt_big(x)} on the graphics card")
        for B, idx in sl.run(10 ** 9, hi):
            total += len(idx)
            if len(idx):
                lastp = idx[-5:].get().tolist()
                last = (last + [B + 2 * int(j) + 1 for j in lastp])[-5:]
                top = B + 30 * gw.NB
                if keep == "largest" or (keep == "range" and top >= frm):
                    need = idx[-N:] if keep == "largest" else idx
                    put((need.astype(np.uint64) * 2 + np.uint64(B + 1)).get())
            done = min(x, B + 30 * gw.NB) - 10 ** 9                # one slice covers 30 * NB numbers
            emit("progress", unit="numbers", done=done, total=x - 10 ** 9, tests=done, found_total=total)
            if pf:
                pf.tick()
    if keep == "largest":
        tail = tail[tail <= x]
        for i in range(0, len(tail), 1 << 20):
            pf.write([str(v) for v in tail[i:i + (1 << 20)].tolist()])
    if pf:
        pf.close()
    known = catalog.PI.get(x)
    out = Primes()
    for p in reversed(last[-5:]):
        out.add(str(p), len(str(p)), "proven", note="from the sieve")
    emit("summary", count=total, known_count=known, matches=(known == total) if known else None)
    return f"{total:,} primes up to {x:,}" + (f"; the known count is {known:,}: {'the same' if known == total else 'DIFFERENT'}" if known else "")


# ------------------------------------------------------------------ step-changing spiral (gpu/gpu_step.py, gpu/gpu_step_sieve.py, formulas/step_proof.py)
def _step_try(args):
    """formulas/step_proof.py's own test of one candidate (trial division, then Fermat to base 3 with GMP)."""
    import step_proof as stp
    return stp._try(args)


def step2_card(Ns, chk):
    """The card test of gpu/gpu_step2.py (Step2): flags for each N. A candidate whose carry did not settle on the card is
    re-tested with GMP on the processor; numbers sharing a factor with Q get the program's own forced verdict."""
    import gmpy2
    import gpu_step2 as g2
    from gpu_under import cp
    f = g2.Step2(max(int(N).bit_length() for N in Ns))
    flags = [bool(x) for x in f.test(Ns, progress=[time.perf_counter(), 15])]
    bad = cp.asnumpy(f.bad).astype(bool).tolist()
    shared = len(f.shared)
    del f
    cp.get_default_memory_pool().free_all_blocks()
    redo = [j for j, b in enumerate(bad) if b]
    if redo:
        emit("phase", text=f"{len(redo)} candidate(s) had a carry that did not settle on the card; re-testing them with GMP on the processor")
        for j in redo:
            N = gmpy2.mpz(Ns[j])
            flags[j] = bool(gmpy2.powmod(3, N - 1, N) == 1)
    print(f"Faster arithmetic: {len(Ns):,} tested on the card; {len(redo)} unsettled carry(s) re-tested with GMP; {shared} number(s) "
          "sharing a factor with the method's modulus got the program's own verdict.", flush=True)
    return flags


def run_step2(m, count, start, batch, work, opt, **_):
    """The step-changing spiral with the card test of gpu/gpu_step2.py; everything else as run_step."""
    return run_step(m, count, start, batch, work, opt, card=step2_card)


def run_step(m, count, start, batch, work, opt, card=None, **_):
    """Sieve a block of columns on the card, test the survivors (on the card from 2,000 digits, else with GMP on the
    processor), then confirm each find with GMP and PARI's BPSW and prove it (step_proof.prove). As gpu_step.hunt does,
    without its record in results/gpu_step.json. With `card` (run_step2), that function does the test on the card."""
    from multiprocessing import Pool
    import gmpy2
    import catalog
    import gpu_step as gs
    import step_proof as stp
    from cypari import pari
    from gpu_under import cp
    pari.allocatemem(2 * 10 ** 9, silent=True)
    width, rows = catalog.step_width(m), list(range(1, catalog.STEP_ROWS + 1))
    workers = min(8, os.cpu_count() or 1)
    a0, pos = divmod(max(0, start), 10 ** 6)
    digits0 = len(str(stp.number((a0, 1), m)))
    limit = catalog.step_limit(digits0)
    on_card = digits0 >= catalog.STEP_CARD_FROM
    chk = Checker(opt["check"], digits0)
    pf = opt["file"]([f"Step-changing spiral |z(z+1)...(z+{m - 1}) - i|^2, {m} steps; every prime proven by step_proof.prove"
                      + ("; tested on the card with the faster arithmetic (gpu/gpu_step2.py)" if card else ""),
                      "columns: formula with z and m, digits, kind, proof seconds" + (", the number in full" if opt["full"] else "")])
    out, tested, proven = Primes(), 0, 0
    p_guess = catalog.step_chance(digits0, limit)
    emit("step_rate", p=p_guess)
    note = ""
    while proven < count:
        # ---- 1. sieve this block of columns on the card
        emit("phase", text=f"Sieving columns {a0:,} to {a0 + width - 1:,}, rows 1 to {len(rows)}, on the graphics card "
                           f"with the primes 1 mod 4 up to {limit:,}")
        t1 = time.perf_counter()
        zs = gs.sieved(m, a0, width, rows, limit)
        sieve_s = time.perf_counter() - t1
        total_block = width * len(rows)
        note = used(f"|z(z+1)···(z+m−1) − i|² with m = {m:,} steps; z = a + bi for columns a = {a0:,} to {a0 + width - 1:,} and rows "
                    f"b = 1 to {len(rows)}; sieved to {limit:,}, which left {len(zs):,} of {total_block:,} candidates "
                    f"({sieve_s:.0f} s); starting at candidate {pos:,} of them.", m=m)
        part_all = zs[pos:]
        i = 0
        while i < len(part_all) and proven < count:
            # ---- 2. test a batch (on the card, or with GMP on the processor below 2,000 digits)
            part = part_all[i:i + (batch if on_card else 4 * workers)]
            Ns = [stp.number(z, m) for z in part]
            if on_card and card:
                emit("batch", size=len(part))
                emit("phase", text=f"Testing {len(part):,} candidates on the graphics card (Fermat test to base 3, faster arithmetic)")
                flags = card(Ns, chk)
                chk.composites([N for N, fl in zip(Ns, flags) if not fl][:8], lambda N: "a candidate")
            elif on_card:
                emit("batch", size=len(part))
                emit("phase", text=f"Testing {len(part):,} candidates on the graphics card (Fermat test to base 3)")
                f = gs.Step(gs.nl_for(Ns))
                flags = [bool(x) for x in f.test(Ns, progress=[time.perf_counter(), 15])]
                del f
                cp.get_default_memory_pool().free_all_blocks()
                chk.composites([N for N, fl in zip(Ns, flags) if not fl][:8], lambda N: "a candidate")
            else:
                emit("phase", text=f"Testing candidates with GMP on the processor ({workers} processes)")
                with Pool(workers) as pool:
                    flags = [ok for _, ok in pool.map(_step_try, [(z, m) for z in part], chunksize=1)]
            i += len(part)
            tested += len(part)
            emit("progress", unit="primes", done=proven, total=count, tests=tested, found_total=proven)
            # ---- 3. confirm and prove every find on the processor (the start point moves on only after this)
            for j, (z, N, fl) in enumerate(zip(part, Ns, flags)):
                if proven >= count:                           # enough: the next run starts right after the last prime used,
                    emit("next", start=a0 * 10 ** 6 + pos + i - len(part) + j)   # so later finds of this batch are not lost
                    break
                if not fl:
                    continue
                d = len(str(N))
                form = f"|z(z+1)···(z+{m - 1}) − i|² with z = {z[0]} + {z[1]}i, {m:,} steps"
                pid = out.add(form, d, "checking", a=z[0], b=z[1], m=m)
                emit("phase", text=f"Confirming z = {z[0]} + {z[1]}i ({d:,} digits) with GMP and PARI's BPSW, then proving it on "
                                   f"{workers} processor threads: about {catalog.hours_text(catalog.step_proof_seconds(d, workers))[6:]} "
                                   "(an estimate; the proof gives no finer progress)")
                g = bool(gmpy2.powmod(3, N - 1, N) == 1)
                bpsw = bool(pari(int(N)).ispseudoprime())
                if not (g and bpsw):
                    emit("update", id=pid, label="NOT PRIME", details={"gmp_fermat_base_3": g, "pari_bpsw": bpsw})
                    pf.write([line(form, d, "NOT PRIME (confirmation failed)")])
                    emit("recheck_failed", text=f"z = {z[0]} + {z[1]}i passed on the {'card' if on_card else 'first test'} but "
                                                f"GMP says {g} and PARI's BPSW says {bpsw}.")
                    raise SystemExit(f"z = {z[0]} + {z[1]}i: the confirmation on the processor failed (GMP {g}, BPSW {bpsw}).")
                verdict, attempts, secs, share = stp.prove(z, m, N, workers=workers)
                if verdict == "COMPOSITE":
                    emit("update", id=pid, label="NOT PRIME", details={"proof": verdict})
                    pf.write([line(form, d, "NOT PRIME (the proof found a factor)")])
                    emit("recheck_failed", text=f"the proof says z = {z[0]} + {z[1]}i gives a composite number.")
                    raise SystemExit(f"z = {z[0]} + {z[1]}i: the proof says COMPOSITE.")
                label = "proven" if verdict == "PROVEN" else "probable (proof did not finish)"
                emit("update", id=pid, label=label, details={"gmp_fermat_base_3": g, "pari_bpsw": bpsw, "proof": f"step_proof.prove: {verdict}",
                                                             "proof_seconds": round(secs, 1), "attempts": attempts})
                pf.write([line(form, d, label, None) + f"\t{secs:.1f} s" + (f"\t{N}" if opt["full"] else "")])
                proven += verdict == "PROVEN"
                emit("progress", unit="primes", done=proven, total=count, tests=tested, found_total=out.n)
            else:
                emit("next", start=a0 * 10 ** 6 + pos + i)       # the whole batch is settled
        if proven < count:                                    # this block is used up: the next block of columns
            a0, pos = a0 + width, 0
            emit("next", start=a0 * 10 ** 6)
    pf.close(note)
    return f"{tested:,} candidates tested; {out.n} found, {proven} proven."


def digits_of(bits):
    return int(bits * math.log10(2)) + 1


ENGINES = {"factory": run_factory, "deep": run_deep, "kara": run_kara, "roof_ntt": run_roof_ntt,
           "proven_small": run_proven_small, "proven_big": run_proven_big, "spiral": run_spiral, "wheel": run_wheel,
           "step": run_step, "step2": run_step2,
           "wide": lambda *a, **k: run_grid("wide", *a, **k), "space": lambda *a, **k: run_grid("space", *a, **k)}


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


def options(extra, s):
    """The optional key=value arguments; the server has already checked them, and they are checked again here."""
    o = dict(a.split("=", 1) for a in extra if "=" in a)
    keep = o.get("keep", "largest" if s["engine"] == "wheel" else "asked")
    if keep not in ("asked", "all", "count", "largest", "range"):
        raise SystemExit("Unknown choice of what to keep.")
    out = o.get("out")
    if out:
        out = os.path.abspath(out)
        if not os.path.basename(out).startswith("primes_") or not out.endswith(".txt"):
            raise SystemExit("The primes file must be named primes_<run>.txt.")
    n = int(o.get("n", 1000))
    frm = int(o.get("from", 2))
    return {"keep": keep, "check": o.get("check", "0") == "1", "full": o.get("full", "0") == "1", "n": max(1, n), "from": max(2, frm),
            "file": lambda header: PrimeFile(out, header)}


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
    opt = options(args[7:], s)
    os.makedirs(work, exist_ok=True)
    emit("phase", text="Starting: loading the graphics-card library and building its routines")
    eng = s["engine"]
    kw = {"start": start, "batch": batch, "work": work, "opt": opt}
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
