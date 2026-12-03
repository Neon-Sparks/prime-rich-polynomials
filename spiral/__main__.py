"""python -m spiral <command>   (run `python -m spiral help` for the list)"""
import argparse
import os
import sys
import time


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m spiral", description="Primes of the form N = |(a + bi)^L - i|^2 on an NVIDIA card.")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("selftest", help="64A: the arithmetic, the verdicts and the sieves against ordinary arithmetic")
    s.add_argument("--parts", default="i,ii,iii,iv", help="which parts, e.g. i,ii")
    s.add_argument("--out", default="spiral_out")
    s = sub.add_parser("resume-test", help="64B: a run stopped twice and resumed gives the same answers")
    s.add_argument("--out", default="spiral_out")
    s = sub.add_parser("bigstep", help="64C: squarings at L = 65,536 and 131,072, and the planner's table")
    s.add_argument("--out", default="spiral_out")
    def add_choices(s):
        s.add_argument("--target", default="i", metavar="i|minus-i",
                       help="i (default) or minus-i: the mirror half, N = |z^L + i|^2, which is the same family with a and b swapped")
        s.add_argument("--start", type=int, default=1, metavar="S", help="begin at line S of the grid instead of line 1 (default 1)")
        s.add_argument("--length", type=int, default=None, metavar="L", help="use this length L (a power of two) instead of the planner's")
        s.add_argument("--multiplier", default=None, metavar="C1,C2",
                       help="hunt N = |c z^L - i|^2 with c = C1 + C2 i, for example 1,1 for c = 1 + i (see the command `multipliers`)")
        s.add_argument("--default", action="store_true", help="ignore --target, --start, --length and --multiplier: the standard hunt")

    def multiplier_of(args):
        """(c1, c2) or None for the standard formula. The target -i with a multiplier c is the multiplier -c."""
        from . import multiplier as M
        if getattr(args, "default", False) or args.multiplier is None:
            return None
        c = M.parse(args.multiplier)
        if str(getattr(args, "target", "i")).strip().lower() in ("minus-i", "-i"):
            c = (-c[0], -c[1])
        M.check_usable(c)
        return None if c == (1, 0) else c

    s = sub.add_parser("plan", help="which arithmetic, length and size of z for a number of digits")
    s.add_argument("--digits", type=int, required=True)
    add_choices(s)
    s = sub.add_parser("hunt", help="look for primes of about this many digits")
    s.add_argument("--digits", type=int, required=True)
    add_choices(s)
    s.add_argument("--batch", type=int, default=None, help="candidates tested at once (default: as many as fit, at most 8,192)")
    s.add_argument("--sieve-to", type=float, default=None, help="sieve depth (default 1e12; with a multiplier 1e9, since every prime is tried)")
    s.add_argument("--out", default="spiral_out")
    s.add_argument("--checkpoint-minutes", type=float, default=10.0)
    s.add_argument("--workers", type=int, default=4, help="processor workers for the proofs")
    s = sub.add_parser("prove", help="prove one number prime and write its certificate")
    for k in ("a", "b", "L"):
        s.add_argument(k, type=int)
    s.add_argument("x", type=int, nargs="?", default=None)
    s.add_argument("--out", default="spiral_out")
    s.add_argument("--multiplier", default=None, metavar="C1,C2")
    s = sub.add_parser("check", help="check a certificate with the separate checker (needs cypari)")
    for k in ("a", "b", "L", "x"):
        s.add_argument(k, type=int)
    s.add_argument("--multiplier", default=None, metavar="C1,C2")
    s = sub.add_parser("multipliers", help="the multipliers c that keep the card's speed at a length L")
    s.add_argument("--length", type=int, required=True)
    s.add_argument("--box", type=int, default=40, help="look at |c1|, |c2| up to this (default 40)")
    s = sub.add_parser("choices-test", help="65A, 65B: the target -i (the mirror half) checked on the processor")
    s.add_argument("--out", default="spiral_out")
    s = sub.add_parser("resume", help="continue a run from its checkpoint file")
    s.add_argument("file")
    s.add_argument("--checkpoint-minutes", type=float, default=None)
    s = sub.add_parser("panel", help="a control panel in the browser, on this computer only (127.0.0.1)")
    s.add_argument("--port", type=int, default=8795)
    s.add_argument("--no-browser", action="store_true", help="do not open the browser")
    s.add_argument("--out", default="spiral_out", help="the results folder the panel works in (default spiral_out)")
    s = sub.add_parser("_start-test")                          # used by resume-test only
    for k in ("cand", "ckpt", "verd", "kind", "L", "minutes"):
        s.add_argument(k)
    args = ap.parse_args(argv)

    if args.cmd is None:
        ap.print_help()
        return 0
    if args.cmd == "plan":
        from . import plan as planner
        from .numbers import digits, spiral
        try:
            c = multiplier_of(args)
            ch = planner.choices(args.length, args.target, args.start, args.default)
            if c is not None:
                from . import multiplier as M
                p = M.plan(args.digits, c, ch["length"])
                print(f"settings: changed: multiplier c = {M.show(c)}: N = |c z^L - i|^2. Leave --multiplier out, or add --default, for the standard hunt")
                print(f"{args.digits:,} digits: {p['kind']} word{'s' if p['kind'] == 'two' else ''} a digit, L = {p['L']:,}; a^2 + b^2 from {p['nlo']:,} "
                      f"to {p['nhi']:,} (|z| about {p['z_size']:,.0f}; the arithmetic allows up to {p['nmax']:,} with this c); about {p['points']:,} grid points")
                print("  the sieve tries every prime (a multiplier removes the rule that only primes 4Lk + 1 can divide), so fewer points survive it")
                return 0
            p = planner.plan(args.digits, ch["length"])
        except ValueError as e:
            print(f"Cannot plan this: {e}.")
            return 2
        sample = planner.sample_z(p, ch["start"], ch["target"] == "-i")
        print(planner.describe(ch))
        if p["points"] < planner.NEED:
            print(f"this length leaves only about {p['points']:,} grid points of the right size (the planner asks for {planner.NEED:,})")
        print(f"{args.digits:,} digits: {p['kind']} word{'s' if p['kind'] == 'two' else ''} a digit, L = {p['L']:,}; a^2 + b^2 from {p['nlo']:,} "
              f"to {p['nhi']:,} (|z| about {p['z_size']:,.0f}; the arithmetic allows up to {p['nmax']:,}); about {p['points']:,} grid points")
        if sample is None:
            print(f"  line {ch['start']:,} has no point of the right size; the hunt goes on to the next lines that have one")
        elif args.digits <= 2_000_000:
            a, b = sample
            print(f"  for example z = {a} + {b}i gives a number of {int(digits(spiral(a, b, p['L']))):,} digits"
                  + (f" (with the target -i that is z = {b} + {a}i)" if ch["target"] == "-i" else ""))
        return 0
    if args.cmd == "multipliers":
        from . import multiplier as M
        L = args.length
        one, two = M.qualifying(L, "one", args.box), M.qualifying(L, "two", args.box)
        print(f"Multipliers c with |c1|, |c2| <= {args.box} that keep the card's speed at L = {L:,} (c = 1 is the standard formula; i, -i, 2, -2 and")
        print("every other i times a square are left out because the number then always splits):")
        print("  one word a digit: " + (", ".join(M.show(c) for c in one) or "none"))
        print("  two words a digit: " + (", ".join(M.show(c) for c in two) or "none"))
        print("Give one as --multiplier C1,C2, for example --multiplier 1,1 for c = 1 + i.")
        return 0
    if args.cmd in ("check", "prove") and args.multiplier is not None:
        from . import multiplier as M
        try:
            c = M.parse(args.multiplier)
            M.check_usable(c)
        except ValueError as e:
            print(f"Cannot do this: {e}.")
            return 2
        if c != (1, 0):
            t0 = time.perf_counter()
            if args.cmd == "check":
                r = M.run_checker(args.a, args.b, args.L, c, args.x)
                if r is None:
                    print("The separate checker needs cypari (pip install cypari) and the file verify_spiral_c.gp; nothing was checked.")
                    return 2
                print(f"{'ACCEPTED' if r else 'REJECTED'}: a = {args.a}, b = {args.b}, L = {args.L}, c = {M.show(c)}, x = {args.x} ({time.perf_counter() - t0:.1f}s)")
                return 0 if r else 1
            N = M.number(args.a, args.b, args.L, c)
            said = None
            if args.x is None:                                 # look for a witness that the separate checker accepts as well
                v, x, secs, said, _, _ = M.prove_and_check(args.a, args.b, args.L, c, N)
            else:
                v, x, secs = M.prove(args.a, args.b, args.L, c, x=args.x, N=N)
            if v == "PROVEN":
                import json
                cert = M.certificate(args.a, args.b, args.L, c, x, N)
                os.makedirs(args.out, exist_ok=True)
                path = os.path.join(args.out, f"certificate_{args.a}_{args.b}_{args.L}_c{c[0]}_{c[1]}.json")
                with open(path, "w") as fh:
                    json.dump(cert, fh, indent=2)
                print(f"PROVEN: N = |({M.show(c)}) ({args.a} + {args.b}i)^{args.L} - i|^2 ({cert['digits']:,} digits), witness x = {x}, {secs:.1f}s"
                      + (f"; separate checker: {said}" if said else "") + f"; certificate {path}")
                return 0
            print(f"{v} ({secs:.1f}s)")
            return 1
    if args.cmd == "check":
        from .proof import run_checker
        t0 = time.perf_counter()
        r = run_checker(args.a, args.b, args.L, args.x)
        if r is None:
            print("The separate checker needs cypari (pip install cypari); it is not installed, so nothing was checked.")
            return 2
        print(f"{'ACCEPTED' if r else 'REJECTED'}: a = {args.a}, b = {args.b}, L = {args.L}, x = {args.x} ({time.perf_counter() - t0:.1f}s)")
        return 0 if r else 1
    if args.cmd == "prove":
        from .numbers import spiral
        from .proof import certificate, prove_gauss, write_certificate
        N = spiral(args.a, args.b, args.L)
        v, x, secs = prove_gauss(args.a, args.b, args.L, x=args.x, N=N)
        if v == "PROVEN":
            c = certificate(args.a, args.b, args.L, x, N)
            os.makedirs(args.out, exist_ok=True)
            path = write_certificate(c, args.out)
            print(f"PROVEN: N = |({args.a} + {args.b}i)^{args.L} - i|^2 ({c['digits']:,} digits), witness x = {x}, {secs:.1f}s; certificate {path}")
            return 0
        print(f"{v} ({secs:.1f}s)")
        return 1
    if args.cmd == "hunt":
        from . import plan as planner
        try:
            c = multiplier_of(args)
            ch = planner.choices(args.length, args.target, args.start, args.default)
            if c is not None:
                from . import multiplier as M
                M.plan(args.digits, c, ch["length"])
            else:
                planner.plan(args.digits, ch["length"])
        except ValueError as e:
            print(f"Cannot start this hunt: {e}.")
            return 2
        if c is not None:
            res = M.hunt(args.digits, c, batch=args.batch, sieve_to=int(args.sieve_to or 1e9), out=args.out, every_minutes=args.checkpoint_minutes,
                         workers=args.workers, length=ch["length"], start=ch["start"])
            return 0 if res else 1
        from .hunt import hunt
        res = hunt(args.digits, batch=args.batch, sieve_to=int(args.sieve_to or 1e12), out=args.out, every_minutes=args.checkpoint_minutes,
                   workers=args.workers, choices=ch)
        return 0 if res else 1
    if args.cmd == "resume":
        from .hunt import resume
        resume(args.file, args.checkpoint_minutes)
        return 0
    if args.cmd == "panel":
        from .panel import serve
        return serve(port=args.port, open_browser=not args.no_browser, out=args.out)
    if args.cmd == "_start-test":
        from .checks import start_test
        start_test(args.cand, args.ckpt, args.verd, args.kind, args.L, args.minutes)
        return 0
    from . import checks
    if args.cmd == "selftest":
        return 0 if checks.selftest(args.out, args.parts) else 1
    if args.cmd == "choices-test":
        return 0 if checks.choices_test(args.out) else 1
    if args.cmd == "resume-test":
        return 0 if checks.resume_test(args.out) else 1
    if args.cmd == "bigstep":
        return 0 if checks.bigstep(args.out) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
