"""The control panel's proof job: PARI's general primality prover (primecert, ECPP) on one probable prime,
exactly as checks/ecpp_time.py does it, with the certificate checked by primecertisvalid and saved.

Started by panel/server.py, which works out the number from its own record of the run; nothing comes from the browser.

  python panel/prover.py roof BITS C CERTFILE       N = 2^BITS - C
  python panel/prover.py quad A N CERTFILE          N = n^2 + n + A   (the 2D formula)
"""
import json
import sys
import time

T0 = time.perf_counter()
sys.set_int_max_str_digits(0)


def emit(ev, **kw):
    print("@@PANEL " + json.dumps(dict(ev=ev, t=round(time.perf_counter() - T0, 3), **kw)), flush=True)


def main():
    kind, x, y, cert_path = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    if kind == "roof":
        if not 8 <= x <= 400000 or not 0 < y < (1 << 64):
            raise SystemExit("Not a roof-formula number the panel knows.")
        N, name = (1 << x) - y, f"2^{x} - {y}"
    elif kind == "quad":
        if not 0 < x < 10 ** 400 or not 0 < y < (1 << 64):
            raise SystemExit("Not a 2D-formula number the panel knows.")
        N, name = y * y + y + x, f"n^2 + n + A with n = {y}, A = {x}"
    else:
        raise SystemExit("Unknown kind of number.")
    digits = len(str(N))
    from cypari import pari
    pari.allocatemem(4 * 10 ** 9 if digits > 1500 else 10 ** 9, silent=True)
    emit("phase", text=f"Proving a {digits:,}-digit prime with PARI's general prover (ECPP) on one processor thread. "
                       "PARI reports no progress while it works.")
    if not bool(pari(f"Mod(3, {N})^({N} - 1) == 1")):            # a quick first look; a proof needs a prime
        emit("proof", verdict="NOT PRIME", seconds=time.perf_counter() - T0,
             evidence=f"3^(N-1) mod N is not 1 for N = {name}, so N is not prime (Fermat's little theorem).")
        emit("end", text="PARI says this number is NOT prime.")
        return
    t0 = time.perf_counter()
    cert = pari.primecert(N)
    secs = time.perf_counter() - t0
    if not cert:                                                   # primecert gives 0 for a number that is not prime
        emit("proof", verdict="NOT PRIME", seconds=secs, evidence=f"PARI's primecert returned 0 for N = {name}.")
        emit("end", text="PARI says this number is NOT prime.")
        return
    t1 = time.perf_counter()
    valid = bool(pari.primecertisvalid(cert))
    check = time.perf_counter() - t1
    with open(cert_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# Primality certificate for N = {name} ({digits} digits)\n")
        fh.write(f"# made by PARI/GP primecert (ECPP), version {pari('version()')}, in {secs:.1f} s; "
                 f"primecertisvalid says {int(valid)} (checked in {check:.1f} s)\n")
        fh.write("# to check it in PARI/GP: c = <the line below>; primecertisvalid(c) should give 1, and c[1][1] is N\n")
        fh.write(str(cert) + "\n")
    emit("proof", verdict="PROVEN" if valid else "CERTIFICATE NOT VALID", seconds=secs + check, steps=len(cert),
         certificate=cert_path, certificate_valid=valid)
    emit("end", text=f"Proven prime: certificate made in {secs:.1f} s and checked in {check:.1f} s." if valid
         else "PARI made a certificate but it did not check out; the prime is NOT counted as proven.")


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        if isinstance(e.code, str):
            emit("error", text=e.code)
            sys.exit(3)
        raise
