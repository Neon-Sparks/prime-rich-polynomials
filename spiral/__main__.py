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
    s = sub.add_parser("plan", help="which arithmetic, length and size of z for a number of digits")
    s.add_argument("--digits", type=int, required=True)
    s = sub.add_parser("hunt", help="look for primes of about this many digits")
    s.add_argument("--digits", type=int, required=True)
    s.add_argument("--batch", type=int, default=None, help="candidates tested at once (default: as many as fit, at most 8,192)")
    s.add_argument("--sieve-to", type=float, default=1e12, help="sieve depth (default 1e12)")
    s.add_argument("--out", default="spiral_out")
    s.add_argument("--checkpoint-minutes", type=float, default=10.0)
    s.add_argument("--workers", type=int, default=4, help="processor workers for the proofs")
    s = sub.add_parser("prove", help="prove one number prime and write its certificate")
    for k in ("a", "b", "L"):
        s.add_argument(k, type=int)
    s.add_argument("x", type=int, nargs="?", default=None)
    s.add_argument("--out", default="spiral_out")
    s = sub.add_parser("check", help="check a certificate with the separate checker (needs cypari)")
    for k in ("a", "b", "L", "x"):
        s.add_argument(k, type=int)
    s = sub.add_parser("resume", help="continue a run from its checkpoint file")
    s.add_argument("file")
    s.add_argument("--checkpoint-minutes", type=float, default=None)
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
        p = planner.plan(args.digits)
        a, b = planner.sample_z(p)
        print(f"{args.digits:,} digits: {p['kind']} word{'s' if p['kind'] == 'two' else ''} a digit, L = {p['L']:,}; a^2 + b^2 from {p['nlo']:,} "
              f"to {p['nhi']:,} (|z| about {p['z_size']:,.0f}; the arithmetic allows up to {p['nmax']:,}); about {p['points']:,} grid points")
        if args.digits <= 2_000_000:
            print(f"  for example z = {a} + {b}i gives a number of {int(digits(spiral(a, b, p['L']))):,} digits")
        return 0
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
        from .hunt import hunt
        res = hunt(args.digits, batch=args.batch, sieve_to=int(args.sieve_to), out=args.out, every_minutes=args.checkpoint_minutes, workers=args.workers)
        return 0 if res else 1
    if args.cmd == "resume":
        from .hunt import resume
        resume(args.file, args.checkpoint_minutes)
        return 0
    if args.cmd == "_start-test":
        from .checks import start_test
        start_test(args.cand, args.ckpt, args.verd, args.kind, args.L, args.minutes)
        return 0
    from . import checks
    if args.cmd == "selftest":
        return 0 if checks.selftest(args.out, args.parts) else 1
    if args.cmd == "resume-test":
        return 0 if checks.resume_test(args.out) else 1
    if args.cmd == "bigstep":
        return 0 if checks.bigstep(args.out) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
