"""Round 57: the control panel of the program spiral/ (python -m spiral panel), tested from outside.

The panel must already be running:   python -m spiral panel --no-browser --port 8796

  python tools/check_round57.py 67A [port]      the panel's plan against `python -m spiral plan`, ten cases
  python tools/check_round57.py 67D [port]      what the panel must refuse
  python tools/check_round57.py 67B FILE        a finished default hunt (its result file) against the saved candidates and 64D
  python tools/check_round57.py 67C FILE        a hunt that was stopped and resumed (its result file) against GMP
  python tools/check_round57.py 67E             self-test parts i, ii and the package against the copy pushed as 72aac89

Results go to spiral_out/round57/tests.json. Nothing here imports the panel: it is used only through its web address.
"""
import json
import os
import re
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from multiprocessing import Pool

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "spiral_out", "round57")
RX = re.compile(r"(one|two) words? a digit, L = ([\d,]+); a\^2 \+ b\^2 from ([\d,]+)\s+to ([\d,]+)")


def record(key, value):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "tests.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    json.dump(d, open(path, "w"), indent=2)


def call(port, path, body=None, headers=None, host="127.0.0.1", timeout=180):
    """(status, json) from the panel. A POST when body is given."""
    data = None if body is None else json.dumps(body).encode()
    h = {"Content-Type": "application/json"} if body is not None else {}
    h.update(headers or {})
    req = urllib.request.Request(f"http://{host}:{port}{path}", data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except ValueError:
            return e.code, {}


def numbers(text):
    m = RX.search(text)
    return None if not m else (m.group(1), int(m.group(2).replace(",", "")), int(m.group(3).replace(",", "")), int(m.group(4).replace(",", "")))


def t67a(port):
    cases = [({"digits": d}, []) for d in (300, 3000, 12000, 60000, 100000, 1000000)]
    cases += [({"digits": 12000, "start": 301}, ["--start", "301"]), ({"digits": 12000, "target": "minus-i"}, ["--target", "minus-i"]),
              ({"digits": 12000, "length": 1024}, ["--length", "1024"]), ({"digits": 12000, "multiplier": "1,1"}, ["--multiplier", "1,1"])]
    rows, ok = [], True
    for q, opts in cases:
        cli = subprocess.run([sys.executable, "-m", "spiral", "plan", "--digits", str(q["digits"])] + opts, cwd=HERE, capture_output=True, text=True).stdout
        want = numbers(cli)
        code, r = call(port, "/api/plan?" + urllib.parse.urlencode(q))
        p = r.get("plan") or {}
        got = (p.get("kind"), p.get("L"), p.get("nlo"), p.get("nhi"))
        shown = numbers(r.get("text") or "")                 # the text the page prints under the digits box
        same = code == 200 and want is not None and got == want and shown == want
        ok &= same
        rows.append({"case": q, "command_line": want, "panel_numbers": got, "panel_text": shown, "same": same})
        print(f"{'same' if same else 'DIFFERENT'}: {q}: command line {want}, panel {got}", flush=True)
    record("67A", {"pass": ok, "cases": rows})
    print("67A:", "PASS" if ok else "FAIL")
    return ok


def t67d(port):
    base = {"digits": 3000, "batch": 256, "folder": "check67D"}
    res, ok = [], True

    def refused(what, code, r, want_codes=(400,)):
        nonlocal ok
        busy = call(port, "/api/state")[1].get("busy")
        good = code in want_codes and bool(r.get("error")) and not busy
        ok &= good
        res.append({"what": what, "status": code, "message": r.get("error"), "run_started": bool(busy), "refused": good})
        print(f"{'refused' if good else 'NOT REFUSED'} ({code}): {what}: {r.get('error')}", flush=True)

    for what, change in [("digits as letters", {"digits": "twelve"}), ("digits negative", {"digits": -12000}), ("digits 0", {"digits": 0}),
                         ("batch 0", {"batch": 0}), ("multiplier i", {"multiplier": "0,1"}), ("multiplier 2", {"multiplier": "2,0"}),
                         ("multiplier 3", {"multiplier": "3,0"}), ("start row -5", {"start": -5})]:
        code, r = call(port, "/api/start", dict(base, **change))
        refused(what, code, r)
    code, r = call(port, "/api/start", base, headers={"Origin": "http://example.com"})
    refused("a start request with another site's Origin", code, r, (403,))
    code, r = call(port, "/api/state", headers={"Host": "192.168.1.50:%d" % port})
    refused("a request whose Host is not 127.0.0.1", code, r, (403,))

    # the PC's network address: nothing must be listening there
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        lan = s.getsockname()[0]
    except OSError:
        lan = None
    finally:
        s.close()
    if lan and not lan.startswith("127."):
        c = socket.socket()
        c.settimeout(3)
        reached = c.connect_ex((lan, port)) == 0
        c.close()
        good = not reached
        res.append({"what": "a connection to the PC's network address", "reached": reached, "refused": good})
        print(f"{'refused' if good else 'NOT REFUSED'}: a connection to the PC's own network address, port {port}: {'answered' if reached else 'nothing listens there'}")
    else:
        good = False
        res.append({"what": "a connection to the PC's network address", "refused": False, "note": "no network address found, not tested"})
        print("NOT TESTED: no network address found")
    ok &= good

    # a second hunt while one is running
    code, r = call(port, "/api/start", base)
    started = code == 200
    code2, r2 = call(port, "/api/start", dict(base, folder="check67D_second"))
    still = call(port, "/api/state")[1]
    good = started and code2 == 409 and bool(r2.get("error")) and not os.path.exists(os.path.join(HERE, "spiral_out", "check67D_second"))
    ok &= good
    res.append({"what": "a second hunt while one is running", "first_started": started, "status": code2, "message": r2.get("error"), "refused": good})
    print(f"{'refused' if good else 'NOT REFUSED'} ({code2}): a second hunt while one is running: {r2.get('error')}")
    call(port, "/api/stop", {})
    record("67D", {"pass": ok, "refusals": res, "of": len(res)})
    print("67D:", "PASS" if ok else "FAIL", f"({sum(1 for x in res if x['refused'])} of {len(res)} refused)")
    return ok


def t67b(path):
    h = json.load(open(path))
    old = json.load(open(os.path.join(HERE, "spiral_out", "round55", "old_candidates.json")))
    same_c = h["candidates_a"] == old["a"] and h["candidates_b"] == old["b"] and h["tested"] == 2048
    same_p = h["found"] == [[852, 90], [864, 102], [865, 137], [870, 144]]
    good = all(p["proof"] == "PROVEN" and p["checker"] == "ACCEPTED" and p["gmp_fermat_base_3"] for p in h["primes"]) and len(h["primes"]) == 4
    ok = same_c and same_p and good
    record("67B_file", {"pass": ok, "file": os.path.relpath(path, HERE), "same_candidates": same_c, "same_primes": same_p, "all_proven_and_accepted": good,
                        "minutes": round(h["total_seconds"] / 60, 1)})
    print(f"67B (the file; the page is looked at separately): same 2,048 candidates {same_c}; same four primes {same_p}; all PROVEN and ACCEPTED {good}: {'pass' if ok else 'FAIL'}")
    return ok


def _fermat(args):
    import gmpy2
    from spiral.numbers import spiral
    a, b, L = args
    N = spiral(a, b, L)
    return bool(gmpy2.powmod(3, N - 1, N) == 1)


def t67c(path):
    h = json.load(open(path))
    za, zb, L = h["candidates_a"], h["candidates_b"], h["plan"]["L"]
    with Pool(6) as pool:
        gmp = pool.map(_fermat, [(a, b, L) for a, b in zip(za, zb)], chunksize=8)
    card = {tuple(z) for z in h["found"]}
    want = {(a, b) for a, b, g in zip(za, zb, gmp) if g}
    ok = card == want and len(za) == h["tested"] == 512 and h["unsettled_carries"] == 0
    record("67C_file", {"pass": ok, "file": os.path.relpath(path, HERE), "candidates": len(za), "gmp_primes": sorted(want), "card_primes": sorted(card)})
    print(f"67C (the file): {len(za)} candidates; GMP passes {sorted(want)}; the card after stop and resume passes {sorted(card)}: {'pass' if ok else 'FAIL'}")
    return ok


def t67e():
    r = subprocess.run([sys.executable, "-m", "spiral", "selftest", "--parts", "i,ii", "--out", os.path.join(OUT, "selftest")], cwd=HERE, capture_output=True, text=True)
    tail = [ln for ln in r.stdout.splitlines() if "->" in ln]
    print("\n".join(tail))
    st = json.load(open(os.path.join(OUT, "selftest", "tests.json")))
    self_ok = bool(st["64A_i"]["pass"] and st["64A_ii"]["pass"])
    pushed = os.path.join(HERE, "prime-rich-polynomials", "spiral")
    head = subprocess.run(["git", "log", "--oneline", "-1"], cwd=os.path.dirname(pushed), capture_output=True, text=True).stdout.strip()
    changed, new = [], []
    for name in sorted(os.listdir(os.path.join(HERE, "spiral"))):
        src = os.path.join(HERE, "spiral", name)
        if not os.path.isfile(src):
            continue
        dst = os.path.join(pushed, name)
        if not os.path.exists(dst):
            new.append(name)
        elif open(src, "rb").read().replace(b"\r\n", b"\n") != open(dst, "rb").read().replace(b"\r\n", b"\n"):
            changed.append(name)
    files_ok = changed == ["__main__.py"] and sorted(new) == ["panel.html", "panel.py"] and head.startswith("72aac89")
    ok = self_ok and files_ok
    record("67E", {"pass": ok, "selftest_i_ii": self_ok, "compared_with": head, "changed": changed, "new": new})
    print(f"67E: self-test parts i, ii {self_ok}; against {head}: changed {changed}, new {new}: {'PASS' if ok else 'FAIL'}")
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd in ("67A", "67D"):
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8796
        sys.exit(0 if (t67a if cmd == "67A" else t67d)(port) else 1)
    if cmd in ("67B", "67C"):
        sys.exit(0 if (t67b if cmd == "67B" else t67c)(os.path.abspath(sys.argv[2])) else 1)
    if cmd == "67E":
        sys.exit(0 if t67e() else 1)
    print(__doc__)
