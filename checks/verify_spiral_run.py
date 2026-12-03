"""Glue for verify_spiral.gp: python checks/verify_spiral_run.py A B L X

Loads verify_spiral.gp through cypari and calls verify_spiral(a, b, L, x).
Prints ACCEPTED or REJECTED and the seconds taken; exit code 0 / 1.
Import:  from verify_spiral_run import check;  check(a, b, L, x) -> bool
N is never converted to a decimal string (only the small inputs are).
"""
import os
import sys
import time

from cypari import pari

_HERE = os.path.dirname(os.path.abspath(__file__))
_GP = os.path.join(_HERE, "verify_spiral.gp").replace("\\", "/")
_loaded = False


def _load():
    global _loaded
    if not _loaded:
        pari.allocatemem(2 * 10**9, silent=True)
        pari('read("%s")' % _GP)
        _loaded = True


def check(a, b, L, x, quiet=False):
    _load()
    pari("vs_quiet = %d" % (1 if quiet else 0))
    r = pari("verify_spiral(%d, %d, %d, %d)" % (int(a), int(b), int(L), int(x)))
    return int(r) == 1


def main(argv):
    if len(argv) != 5:
        print("usage: verify_spiral_run.py A B L X")
        return 2
    a, b, L, x = (int(s) for s in argv[1:5])
    t0 = time.time()
    ok = check(a, b, L, x)
    dt = time.time() - t0
    print("ACCEPTED" if ok else "REJECTED", "%.2f seconds" % dt)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
