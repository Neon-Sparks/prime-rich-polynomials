"""A hunt from one command: plan, window, both sieves, the test on the card with checkpoints, then for every number that
passes: GMP's Fermat test to base 3, the proof, the certificate and the separate checker."""
import json
import os
import time
from multiprocessing import Pool

import numpy as np

from . import plan as planner
from .arith import KINDS, cp, load_checkpoint
from .numbers import digits_of_norm
from .proof import checker_available, full_job, write_certificate
from .sieve import Sieves, gather


def say(msg):
    print(msg, flush=True)


def hunt(D, batch=None, sieve_to=10 ** 12, out=None, every_minutes=10.0, workers=4, choices=None):
    """choices: the user's settings from plan.choices() (target i or -i, the starting line, a chosen length); None or
    plan.DEFAULTS is the standard hunt, which is what this function did before the choices existed."""
    out = os.path.abspath(out or "spiral_out")
    os.makedirs(out, exist_ok=True)
    t0 = time.perf_counter()
    ch = dict(planner.DEFAULTS if choices is None else choices)
    mirror = ch["target"] == "-i"
    say(planner.describe(ch))
    p = planner.plan(D, ch["length"])
    say(f"plan: {D:,} digits -> {p['kind']} word{'s' if p['kind'] == 'two' else ''} a digit, L = {p['L']:,}, "
        f"a^2 + b^2 from {p['nlo']:,} to {p['nhi']:,} (limit {p['nmax']:,})")
    if p["points"] < planner.NEED:
        say(f"      this length leaves only about {p['points']:,} grid points of the right size (the planner asks for {planner.NEED:,})")
    f = KINDS[p["kind"]](p["L"])
    L = p["L"]
    bits_guess = int(L * np.log2(p["nhi"])) + 2
    size = f.batch_size(bits_guess, batch)
    if batch and size < batch:
        say(f"batch: {batch:,} asked, {size:,} fit in the card's free memory")
    sv = Sieves(L)
    za, zb, info = gather(sv, p["nlo"], p["nhi"], size, sieve_to, log=say, start=ch["start"], mirror=mirror)
    say(f"sieves: {info['grid_points']:,} grid points, {info['left_by_first_sieve']:,} left by the first sieve (to {info['first_sieve_to']:.0e}, "
        f"{info['seconds_first']:.0f}s), {info['left_by_both']:,} by the deeper one (to {info['deep_sieve_to']:.0e}, {info['seconds_deep']:.0f}s); "
        f"testing {len(za):,}")
    del sv
    if len(za) == 0:
        say("no candidates left: nothing to test")
        return None
    name = f"hunt_{D}digits_L{L}_{p['kind']}" + ("_minus_i" if mirror else "") + (f"_from{ch['start']}" if ch["start"] != 1 else "")
    meta = {"command": "hunt", "digits": D, "out": out, "name": name, "sieve_to": sieve_to, "plan": {k: p[k] for k in ("kind", "L", "nlo", "nhi")},
            "choices": ch, "candidates_a": [int(x) for x in za], "candidates_b": [int(x) for x in zb],
            "sieves": info, "every_minutes": every_minutes, "workers": workers, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    return run_test(f, za, zb, meta, state=None, t_begin=t0)


def run_test(f, za, zb, meta, state, t_begin):
    out, name = meta["out"], meta["name"]
    ckpt = os.path.join(out, name + ".checkpoint.npz")
    n = np.asarray(za, np.int64) ** 2 + np.asarray(zb, np.int64) ** 2
    lo_d, hi_d = digits_of_norm(f.L, int(n.min())), digits_of_norm(f.L, int(n.max()))
    say(f"test: {len(za):,} candidates of about {lo_d:,} to {hi_d:,} digits, {f.kind} word arithmetic at L = {f.L:,}; checkpoint every "
        f"{meta['every_minutes']:g} minutes to {ckpt}")
    t0 = time.perf_counter()
    while True:
        try:
            flags = f.test(za, zb, checkpoint=ckpt, every=60.0 * meta["every_minutes"], meta=meta, state=state, progress=300.0, log=say)
            break
        except cp.cuda.memory.OutOfMemoryError:
            if state is not None:
                raise
            say("the card is out of memory: waiting a minute, then trying with half the batch")
            cp.get_default_memory_pool().free_all_blocks()
            time.sleep(60)
            za, zb = za[:max(1, len(za) // 2)], zb[:max(1, len(zb) // 2)]
    secs = time.perf_counter() - t0
    found = [(int(a), int(b)) for a, b, fl in zip(za, zb, flags) if fl == 1]
    unsettled = int((flags == 2).sum())
    say(f"card: {len(za):,} tested in {secs / 60:.1f} minutes; {len(found)} passed; {unsettled} with a carry that did not settle")
    mirror = meta.get("choices", {}).get("target") == "-i"
    for a, b in found:
        say(f"  passed: z = {a} + {b}i, L = {f.L}" + (f"   (with the target -i: z = {b} + {a}i)" if mirror else ""))
    L = f.L
    del f
    cp.get_default_memory_pool().free_all_blocks()
    res = dict(meta, tested=int(len(za)), test_seconds=secs, found_by_card=len(found), unsettled_carries=unsettled, found=found,
               checker_installed=checker_available(), primes=[])
    path = os.path.join(out, meta["name"] + ".json")
    _write(path, res)                                          # kept even if the processor stage is interrupted
    if found:
        with Pool(min(meta.get("workers", 4), len(found))) as pool:
            for r in pool.imap(full_job, [(a, b, L) for a, b in found]):
                c = r["certificate"]
                if r["proof"] == "PROVEN":
                    r["certificate_file"] = write_certificate(c, out)
                if mirror:                                     # the same number, written with the other target
                    r["with_target_minus_i"] = {"a": c["b"], "b": c["a"], "L": c["L"], "formula": "|(a + bi)^L + i|^2"}
                res["primes"].append(r)
                say(f"  z = {c['a']} + {c['b']}i ({c['digits']:,} digits): GMP Fermat base 3 {r['gmp_fermat_base_3']}; proof {r['proof']} "
                    f"(witness x = {c['x']}, {r['proof_seconds']:.0f}s); separate checker {r['checker']} ({r['checker_seconds']:.0f}s)")
                _write(path, res)
    res["proven_and_checked"] = sum(1 for r in res["primes"] if r["proof"] == "PROVEN" and r["checker"] == "ACCEPTED")
    res["proven"] = sum(1 for r in res["primes"] if r["proof"] == "PROVEN")
    res["total_seconds"] = time.perf_counter() - t_begin
    res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _write(path, res)
    say(f"done in {res['total_seconds'] / 60:.1f} minutes: {len(found)} passed on the card, {res['proven']} PROVEN, "
        f"{res['proven_and_checked']} accepted by the separate checker; results in {path}")
    return res


def _write(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=2)
    os.replace(tmp, path)


def resume(path, every_minutes=None):
    st = load_checkpoint(path)
    meta = st["meta"]
    if every_minutes is not None:
        meta["every_minutes"] = every_minutes
    if meta.get("multiplier"):                                 # a hunt with a multiplier has its own arithmetic
        from . import multiplier
        say(f"resuming {path}: multiplier c = {multiplier.show(meta['multiplier'])}, {st['kind']} word arithmetic at L = {st['L']:,}, "
            f"{len(st['za']):,} candidates, {1 - int(st['hi']) / st['bits']:.2%} of the squarings already done")
        return multiplier.resume(st, every_minutes, say)
    f = KINDS[st["kind"]](st["L"])
    say(f"resuming {path}: {st['kind']} word arithmetic at L = {st['L']:,}, {len(st['za']):,} candidates, "
        f"{1 - int(st['hi']) / st['bits']:.2%} of the squarings already done (checkpoint {int(st['saves'])})")
    if meta.get("command") == "hunt":
        return run_test(f, st["za"], st["zb"], meta, st, time.perf_counter())
    # a bare test (used by resume-test): finish it and save the verdicts next to the checkpoint
    ckpt = path
    flags = f.test(st["za"], st["zb"], checkpoint=ckpt, every=60.0 * meta.get("every_minutes", 10.0), meta=meta, state=st, log=say)
    np.save(meta["verdicts"], flags)
    say(f"finished: verdicts in {meta['verdicts']}")
    return flags
