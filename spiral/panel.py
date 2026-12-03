"""A control panel in the browser for the spiral hunt: `python -m spiral panel` (this computer only, 127.0.0.1).

The server uses the Python standard library only. It never imports cupy and never touches the graphics card: planning
is done by a short child process (`python -m spiral.panel --helper`) that imports the package's own planner and runs the
package's own `plan` command, and every hunt, resume, proof and check is `python -m spiral ...` run as a child process
with an argument list (never a shell string). One run at a time.

API (all JSON; the page uses the same calls):
  GET  /api/ping
  GET  /api/state                     the graphics card, and the run going now or last
  GET  /api/plan?digits=&start=&target=&length=&multiplier=&batch=&workers=
  GET  /api/hunts                     earlier hunts (result files) and checkpoint files that can be resumed
  POST /api/start   {digits, start, target, length, multiplier, batch, sieve_to, checkpoint_minutes, workers, folder, confirm}
  POST /api/stop    {}
  POST /api/resume  {file, checkpoint_minutes}
  POST /api/prove   {a, b, L, multiplier}
  POST /api/check   {a, b, L, x, multiplier}
"""
import ast
import atexit
import collections
import json
import math
import os
import re
import struct
import subprocess
import sys
import threading
import time
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

APP = "spiral-panel-1"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                                   # the folder that holds the spiral package: cwd of every command
PAGE = os.path.join(HERE, "panel.html")
WIN = os.name == "nt"
PY = sys.executable
LENGTHS = [1 << k for k in range(4, 27)]                       # as plan.LENGTHS
MARK = "@@SPIRAL-PANEL@@"
NO_WINDOW = {"creationflags": 0x08000000} if WIN else {}       # CREATE_NO_WINDOW, for the small helper commands
FOLDER = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
DEFAULT_BATCH = 8192                                           # the package's largest batch unless more is asked for

OUT = os.path.abspath("spiral_out")
PORT = 8795
JOB = None                                                     # the run going now, or the last one
PROC = None
LOCK = threading.Lock()
HELPER_SEM = threading.Semaphore(2)
PLAN_CACHE = {}
_gpu_cache = {"t": 0.0, "v": None}


# ---------------------------------------------------------------- the helper (runs in a child process) ----------
def choice_args(q):
    """The command-line options for the four choices, left out when they are the default."""
    a = []
    if q.get("start", 1) != 1:
        a += ["--start", str(q["start"])]
    if q.get("target", "i") != "i":
        a += ["--target", "minus-i"]
    if q.get("length"):
        a += ["--length", str(q["length"])]
    if q.get("multiplier"):
        a += ["--multiplier", f"{q['multiplier'][0]},{q['multiplier'][1]}"]
    return a


def _helper():
    """Child side: read one request on stdin, answer one JSON line. Imports the package (and so cupy, through the
    planner), but does not use the card."""
    import contextlib
    import io
    req = json.loads(sys.stdin.read())
    from . import multiplier as M
    from . import plan as planner
    from .__main__ import main
    res = {}
    if req.get("action") == "usable":
        try:
            c = M.parse(req["c"])
            M.check_usable(c)
            res = {"ok": True, "show": M.show(c)}
        except ValueError as e:
            res = {"ok": False, "error": str(e)}
    elif req.get("action") == "plan":
        q = req["q"]
        argv = ["plan", "--digits", str(q["digits"])] + choice_args(q)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                code = main(argv)
            except SystemExit as e:
                code = e.code
        text = buf.getvalue()
        res = {"ok": code == 0, "text": text, "argv": argv}
        if code == 0:
            ch = planner.choices(q.get("length"), q.get("target", "i"), q.get("start", 1))
            c = None
            if q.get("multiplier"):
                c = M.parse(q["multiplier"])
                if ch["target"] == "-i":
                    c = (-c[0], -c[1])
                M.check_usable(c)
                if c == (1, 0):
                    c = None
            p = M.plan(q["digits"], c, ch["length"]) if c else planner.plan(q["digits"], ch["length"])
            res["plan"] = {k: p[k] for k in ("kind", "L", "nlo", "nhi", "points", "nmax")}
            res["plan"]["z_size"] = p["z_size"]
            res["multiplier_used"] = list(c) if c else None
            res["multiplier_show"] = M.show(c) if c else None
            res["describe"] = planner.describe(ch)
            try:
                L = planner.plan(q["digits"], ch["length"])["L"]
            except ValueError:
                L = p["L"]
            box = 40                                           # as `multipliers --length L`
            res["multipliers"] = {"L": L, "box": box,
                                  "one": [[c1, c2, M.show((c1, c2))] for c1, c2 in M.qualifying(L, "one", box)],
                                  "two": [[c1, c2, M.show((c1, c2))] for c1, c2 in M.qualifying(L, "two", box)]}
        else:
            res["error"] = text.strip() or "The planner refused this."
    sys.stdout.write(MARK + json.dumps(res) + "\n")
    sys.stdout.flush()


def helper(req, timeout=90):
    with HELPER_SEM:
        r = subprocess.run([PY, "-m", "spiral.panel", "--helper"], input=json.dumps(req), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=ROOT, timeout=timeout,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"), **NO_WINDOW)
    for line in reversed(r.stdout.splitlines()):
        if line.startswith(MARK):
            return json.loads(line[len(MARK):])
    tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["no answer"]
    return {"ok": False, "error": "The planner could not be run: " + tail[0]}


def plan_for(q):
    key = json.dumps({k: q.get(k) for k in ("digits", "start", "target", "length", "multiplier")}, sort_keys=True)
    if key in PLAN_CACHE:
        return PLAN_CACHE[key]
    res = helper({"action": "plan", "q": q})
    if "could not be run" not in res.get("error", ""):
        if len(PLAN_CACHE) > 400:
            PLAN_CACHE.clear()
        PLAN_CACHE[key] = res
    return res


# ---------------------------------------------------------------- checking what comes in ----------
def as_int(v, what, lo, hi):
    if isinstance(v, bool) or v is None:
        return None, f"{what} must be a whole number."
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, str):
        s = v.strip().replace(",", "").replace("_", "").replace(" ", "")
        if not re.fullmatch(r"[+-]?\d{1,15}", s):
            return None, f"{what} must be a whole number, written with digits only."
        v = int(s)
    if not isinstance(v, int):
        return None, f"{what} must be a whole number."
    if v < lo:
        return None, f"{what} must be at least {lo:,}."
    if v > hi:
        return None, f"{what} can be at most {hi:,}."
    return v, None


def as_float(v, what, lo, hi):
    try:
        x = float(str(v).strip().replace(",", "")) if not isinstance(v, bool) else None
    except ValueError:
        x = None
    if x is None or not math.isfinite(x):
        return None, f"{what} must be a number, such as 0.5."
    if x < lo or x > hi:
        return None, f"{what} must be from {lo:g} to {hi:g}."
    return x, None


def blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


def read_multiplier(v):
    """None (no multiplier) or (c1, c2) from "c1,c2" or [c1, c2]."""
    if blank(v) or v in ("none", "1,0", [1, 0]):
        return None, None
    if isinstance(v, (list, tuple)) and len(v) == 2:
        parts = list(v)
    elif isinstance(v, str) and re.fullmatch(r"\s*[+-]?\d{1,6}\s*,\s*[+-]?\d{1,6}\s*", v):
        parts = v.split(",")
    else:
        return None, "The multiplier must be two whole numbers c1,c2, for example 1,1 for c = 1 + i."
    c1, e1 = as_int(parts[0], "The multiplier's first number", -100000, 100000)
    c2, e2 = as_int(parts[1], "The multiplier's second number", -100000, 100000)
    if e1 or e2:
        return None, e1 or e2
    return (c1, c2), None


def read_choices(src):
    """The digits and the four choices, checked. Returns (q, error)."""
    q = {}
    if blank(src.get("digits")):
        return None, "Type the number of digits, for example 12000."
    q["digits"], err = as_int(src.get("digits"), "The number of digits", 1, 100_000_000)
    if err:
        return None, err
    if blank(src.get("start")):
        q["start"] = 1
    else:
        q["start"], err = as_int(src.get("start"), "The start row", -10 ** 12, 10 ** 12)
        if err:
            return None, err
        if q["start"] < 1:
            return None, "The start row must be 1 or more."
    t = str(src.get("target") or "i").strip().lower()
    if t not in ("i", "minus-i"):
        return None, "The target must be standard (i) or the mirror half (minus-i)."
    q["target"] = t
    if blank(src.get("length")) or str(src.get("length")).strip().lower() in ("planner", "auto", "none"):
        q["length"] = None
    else:
        q["length"], err = as_int(src.get("length"), "The length L", 16, LENGTHS[-1])
        if err:
            return None, err
        if q["length"] not in LENGTHS:
            return None, f"The length L must be a power of two from 16 to {LENGTHS[-1]:,}."
    q["multiplier"], err = read_multiplier(src.get("multiplier"))
    if err:
        return None, err
    return q, None


def read_extras(src):
    """Batch, workers, sieve depth, checkpoint minutes, output folder. Returns (x, error)."""
    x = {"batch": None, "sieve_to": None, "checkpoint_minutes": 10.0, "workers": 4, "folder": None}
    if not blank(src.get("batch")):
        x["batch"], err = as_int(src.get("batch"), "The batch size", 1, 65536)
        if err:
            return None, err
    if not blank(src.get("workers")):
        x["workers"], err = as_int(src.get("workers"), "The number of processor workers", 1, max(1, os.cpu_count() or 1))
        if err:
            return None, err
    if not blank(src.get("sieve_to")):
        x["sieve_to"], err = as_float(src.get("sieve_to"), "The sieve depth", 1e4, 1e16)
        if err:
            return None, err
    if not blank(src.get("checkpoint_minutes")):
        x["checkpoint_minutes"], err = as_float(src.get("checkpoint_minutes"), "The checkpoint interval (minutes)", 0.05, 1440)
        if err:
            return None, err
    if not blank(src.get("folder")):
        f = str(src.get("folder")).strip()
        if not FOLDER.fullmatch(f):
            return None, "The output folder name may use only letters, digits, _ and - (no spaces, no slashes, at most 64)."
        x["folder"] = f
    return x, None


# ---------------------------------------------------------------- the graphics card ----------
def gpu():
    if time.time() - _gpu_cache["t"] < 5 and _gpu_cache["v"]:
        return _gpu_cache["v"]
    v = {"found": False}
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10, **NO_WINDOW)
        line = r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else ""
        parts = [p.strip() for p in line.split(",")]
        if len(parts) == 4:
            v = {"found": True, "name": parts[0], "memory_mb": int(float(parts[1])), "used_mb": int(float(parts[2])), "load": int(float(parts[3]))}
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        pass
    _gpu_cache.update(t=time.time(), v=v)
    return v


# ---------------------------------------------------------------- result files and checkpoints ----------
def show_c(c):
    """c = c1 + c2 i written as the package writes it (multiplier.show)."""
    if not c:
        return None
    c1, c2 = int(c[0]), int(c[1])
    if c2 == 0:
        return str(c1)
    im = ("" if abs(c2) == 1 else str(abs(c2))) + "i"
    return (("-" if c2 < 0 else "") + im) if c1 == 0 else f"{c1} {'-' if c2 < 0 else '+'} {im}"


def rel(path):
    try:
        r = os.path.relpath(path, OUT)
    except ValueError:
        return path
    return path if r.startswith("..") else r.replace("\\", "/")


def prime_view(r, c=None):
    cert = r.get("certificate", {})
    mirror = r.get("with_target_minus_i")
    cf = r.get("certificate_file")
    return {"a": cert.get("a"), "b": cert.get("b"), "L": cert.get("L"), "c": show_c(cert.get("c") or c), "digits": cert.get("digits"),
            "gmp": r.get("gmp_fermat_base_3"), "proof": r.get("proof"), "checker": r.get("checker"), "x": cert.get("x"),
            "certificate": os.path.basename(cf) if cf else None, "mirror_z": [mirror["a"], mirror["b"]] if mirror else None,
            "proof_seconds": r.get("proof_seconds"), "checker_seconds": r.get("checker_seconds")}


def hunt_view(path, d):
    ch = d.get("choices") or {}
    plan = d.get("plan") or {}
    c = d.get("multiplier")
    sv = d.get("sieves") or {}
    sieve_s = sv.get("seconds") if "seconds" in sv else (sv.get("seconds_first", 0) or 0) + (sv.get("seconds_deep", 0) or 0)
    return {"file": rel(path), "folder": rel(os.path.dirname(path)), "name": d.get("name"), "digits": d.get("digits"),
            "L": plan.get("L"), "kind": plan.get("kind"), "target": ch.get("target", "i"), "start": ch.get("start", 1),
            "length_chosen": ch.get("length"), "multiplier": show_c(c), "sieve_to": d.get("sieve_to"),
            "tested": d.get("tested"), "test_seconds": d.get("test_seconds"), "sieve_seconds": sieve_s,
            "passed": [list(p) for p in d.get("found") or []], "proven": d.get("proven"), "accepted": d.get("proven_and_checked"),
            "total_seconds": d.get("total_seconds"), "started": d.get("started"), "finished": d.get("finished"),
            "workers": d.get("workers"), "primes": [prime_view(r, c) for r in d.get("primes") or []]}


def busy_files():
    j = JOB
    if j and j["status"] == "running":
        return {os.path.normcase(os.path.abspath(p)) for p in (j.get("result_json"), j.get("checkpoint")) if p}
    return set()


def list_hunts():
    """Every hunt result file under the output folder, newest first. The file of a run that is going now is left
    alone: on Windows, reading it at the moment the run replaces it would make the run fail."""
    skip, out = busy_files(), []
    for dirpath, dirs, files in os.walk(OUT):
        for n in files:
            if not (n.startswith("hunt_") and n.endswith(".json")):
                continue
            p = os.path.join(dirpath, n)
            if os.path.normcase(os.path.abspath(p)) in skip:
                continue
            try:
                with open(p, encoding="utf-8") as fh:
                    d = json.load(fh)
            except (OSError, ValueError):
                continue
            if not isinstance(d, dict) or d.get("command") != "hunt":
                continue
            v = hunt_view(p, d)
            v["mtime"] = os.path.getmtime(p)
            out.append(v)
    out.sort(key=lambda v: (v.get("started") or "", v["mtime"]), reverse=True)
    return out


def npy_value(raw):
    """A scalar from a .npy file (int64 or a unicode string), without numpy. Also returns the shape."""
    if raw[:6] != b"\x93NUMPY":
        raise ValueError("not a .npy file")
    if raw[6] == 1:
        hl, off = struct.unpack("<H", raw[8:10])[0], 10
    else:
        hl, off = struct.unpack("<I", raw[8:12])[0], 12
    head = ast.literal_eval(raw[off:off + hl].decode("latin1"))
    data, descr = raw[off + hl:], head["descr"]
    if head["shape"] != ():
        return None, head["shape"]
    if descr == "<i8":
        return struct.unpack("<q", data[:8])[0], ()
    if descr.startswith("<U"):
        n = int(descr[2:])
        return data[:4 * n].decode("utf-32-le").rstrip("\x00"), ()
    raise ValueError("unexpected type " + descr)


def read_checkpoint(path):
    with zipfile.ZipFile(path) as z:
        val = lambda k: npy_value(z.read(k + ".npy"))[0]
        meta = json.loads(val("meta"))
        n = npy_value(z.read("za.npy"))[1][0]
        return {"meta": meta, "hi": val("hi"), "bits": val("bits"), "saves": val("saves"), "L": val("L"), "kind": val("kind"), "n": n}


def list_checkpoints():
    skip, out = busy_files(), []
    for dirpath, dirs, files in os.walk(OUT):
        for n in files:
            if not n.endswith(".checkpoint.npz"):
                continue
            p = os.path.join(dirpath, n)
            if os.path.normcase(os.path.abspath(p)) in skip:
                continue
            try:
                st = read_checkpoint(p)
            except Exception:
                continue
            meta = st["meta"]
            if meta.get("command") != "hunt":
                continue                                       # a bare test from resume-test, not a hunt
            res = os.path.join(dirpath, n[:-len(".checkpoint.npz")] + ".json")
            finished = False
            if os.path.exists(res) and os.path.getmtime(res) >= os.path.getmtime(p):
                try:
                    with open(res, encoding="utf-8") as fh:
                        finished = bool(json.load(fh).get("finished"))
                except (OSError, ValueError):
                    pass
            ch = meta.get("choices") or {}
            out.append({"file": rel(p), "name": meta.get("name"), "digits": meta.get("digits"), "L": st["L"], "kind": st["kind"],
                        "candidates": st["n"], "percent": round(100 * (1 - st["hi"] / st["bits"]), 2), "saves": st["saves"],
                        "multiplier": show_c(meta.get("multiplier")), "target": ch.get("target", "i"), "start": ch.get("start", 1),
                        "every_minutes": meta.get("every_minutes"), "finished": finished,
                        "saved": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(p))), "mtime": os.path.getmtime(p)})
    out.sort(key=lambda v: v["mtime"], reverse=True)
    return out


# ---------------------------------------------------------------- the estimate ----------
def median(xs):
    xs = sorted(xs)
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def measurements(L, kind):
    rows = []
    for h in list_hunts():
        if h["L"] == L and h["kind"] == kind and h.get("tested") and h.get("test_seconds") and h.get("finished"):
            per_prime = [(p.get("proof_seconds") or 0) + (p.get("checker_seconds") or 0) for p in h["primes"]]
            rows.append({"card": h["test_seconds"], "sieve": h.get("sieve_seconds") or 0,
                         "passed": len(h["passed"]), "tested": h["tested"], "per_prime": per_prime, "file": h["file"]})
    return rows


def hours_text(s):
    if s < 1.5:
        return "about 1 second"
    if s < 90:
        return f"about {round(s)} seconds"
    if s < 90 * 60:
        return f"about {round(s / 60)} minutes"
    h = s / 3600
    return f"about {h:.1f} hours" if h < 10 else f"about {round(h):,} hours"


def estimate(L, kind, batch, workers, remaining=1.0):
    ms = measurements(L, kind)
    if not ms:
        return {"available": False, "text": f"No measurement at this size yet (no finished hunt at L = {L:,}, {kind} word{'s' if kind == 'two' else ''} "
                                            "a digit, on this PC). There is no estimate of how long it will take."}
    n = batch or DEFAULT_BATCH
    # The card tests a batch side by side, so time is not in proportion to the batch below the card's capacity. Use the
    # runs whose batch was nearest to this one; scale up in proportion for a larger batch, never down for a smaller one.
    dist = [abs(math.log(m["tested"] / n)) for m in ms]
    near = [m for m, d in zip(ms, dist) if d <= min(dist) + math.log(1.5)]
    scale = lambda m: max(1.0, n / m["tested"])
    card = [m["card"] * scale(m) * remaining for m in near]
    sieve = median([m["sieve"] * scale(m) for m in near]) if remaining >= 1 else 0.0
    sizes = sorted({m["tested"] for m in near})
    rate = sum(m["passed"] for m in ms) / sum(m["tested"] for m in ms)
    pp = [s for m in ms for s in m["per_prime"]]
    per_prime = median(pp) if pp else 0.0
    expect = rate * n
    proofs = math.ceil(expect / max(1, workers)) * per_prime if expect > 0 else 0.0
    mid = median(card) + sieve + proofs
    lo, hi = min(card) + sieve + proofs, max(card) + sieve + proofs
    if pp:
        ptext = (f"proofs: about {expect:.1f} number{'s' if round(expect, 1) != 1 else ''} expected to pass on the card, {hours_text(per_prime)} each, "
                 f"{min(workers, max(1, math.ceil(expect)))} at a time")
    else:
        ptext = "proofs: not included, since no number passed on the card in the earlier hunts at this size"
    text = (f"Estimate: {hours_text(mid)} in all" + (f" (earlier runs like it suggest {hours_text(lo)[6:]} to {hours_text(hi)[6:]})" if hi > lo * 1.15 else "")
            + f". On the card: {hours_text(median(card))}; sieve: {hours_text(sieve)}; {ptext}. "
            f"Card and sieve times come from {len(near)} finished hunt{'s' if len(near) != 1 else ''} at L = {L:,} on this PC with a batch of "
            + " or ".join(f"{s:,}" for s in sizes) + (f", scaled up in proportion to {n:,}" if n > sizes[-1] * 1.01 else "")
            + ("" if batch else f" (the largest batch, {DEFAULT_BATCH:,}, is assumed; fewer are taken if the card's memory is short)")
            + ". It is an estimate, not a promise: the card's speed depends on what else it is doing.")
    return {"available": True, "seconds": mid, "low": lo, "high": hi, "card_seconds": median(card), "text": text,
            "hours": round(mid / 3600, 1), "expected_passes": round(expect, 2), "measurements": len(near)}


def needs_tick(est):
    if not est.get("available"):
        return "no estimate at this size"
    if est["seconds"] > 3600:
        return f"I know this will take {hours_text(est['seconds'])}"
    return None


# ---------------------------------------------------------------- runs ----------
def new_job(kind, title, args, extra=None):
    j = {"id": time.strftime("%Y%m%d-%H%M%S"), "kind": kind, "title": title, "command": "python -m spiral " + " ".join(f'"{a}"' if " " in a else a for a in args[4:]),
         "status": "running", "phase": "Starting", "detail": "", "started": time.strftime("%Y-%m-%d %H:%M:%S"), "t0": time.time(),
         "ended": None, "seconds": 0, "log": collections.deque(maxlen=400), "lines": 0, "percent": None, "percent_t": None,
         "minutes_left": None, "estimated_percent": None, "card_t0": None, "est_card_seconds": None, "candidates": None,
         "passed": [], "primes": [], "result_json": None, "checkpoint": None, "checkpoint_saves": 0, "checkpoint_written": False,
         "exit_code": None, "stopped": False, "settings_line": None, "plan_line": None, "outcome": None, "multiplier": None, "pid": None}
    if extra:
        j.update(extra)
    return j


RX_PCT = re.compile(r"^\s+([\d.]+)% of the squarings done; about ([\d.]+) minutes left")
RX_CKPT = re.compile(r"^\s+checkpoint (\d+) written:\s+([\d.]+)% of the squarings done")
RX_TEST = re.compile(r"^test: ([\d,]+) candidates .* checkpoint every .* minutes to (.+\.checkpoint\.npz)\s*$")
RX_RESUME = re.compile(r"^resuming (.+\.checkpoint\.npz): (?:multiplier c = (.+?), )?\w+ word arithmetic at L = ([\d,]+), ([\d,]+) candidates, ([\d.]+)% of the squarings already done")
RX_CARD = re.compile(r"^card: ([\d,]+) tested in ([\d.]+) minutes; (\d+) passed")
RX_PASSED = re.compile(r"^\s+passed: z = (-?\d+) \+ (-?\d+)i, L = (\d+)")
RX_PRIME = re.compile(r"^\s+z = (-?\d+) \+ (-?\d+)i(?:, c = (.+?))? \(([\d,]+) digits\): GMP Fermat base 3 (\w+); proof (.+?) "
                      r"\(witness x = (\S+?), ([\d.]+)s\); separate checker (.+) \(([\d.]+)s\)\s*$")
RX_DONE = re.compile(r"^done in .*results in (.+\.json)\s*$")


def take_line(j, line):
    """Follow what the run is doing from the lines it prints."""
    now = time.time()
    s = line.rstrip()
    if s.startswith("settings:"):
        j["settings_line"] = s
    elif s.startswith("plan:"):
        j["plan_line"] = s
        j["phase"], j["detail"] = "Sieving", "Striking out grid points with small factors (on the card)."
    elif s.startswith("batch:"):
        j["detail"] = s
    elif s.startswith("sieves:") or s.startswith("sieve (every prime"):
        j["detail"] = s
    elif RX_TEST.match(s):
        m = RX_TEST.match(s)
        j["candidates"] = int(m.group(1).replace(",", ""))
        j["checkpoint"] = m.group(2)
        j["result_json"] = m.group(2)[:-len(".checkpoint.npz")] + ".json"
        if j["kind"] == "resume":
            return
        j["phase"], j["detail"] = "Testing on the card", f"{j['candidates']:,} numbers, all at once."
        j["card_t0"] = now
        if j.get("L") and j.get("plan_kind"):
            est = estimate(j["L"], j["plan_kind"], j["candidates"], 1)
            j["est_card_seconds"] = est.get("card_seconds")
    elif RX_RESUME.match(s):
        m = RX_RESUME.match(s)
        j["checkpoint"] = m.group(1)
        j["result_json"] = m.group(1)[:-len(".checkpoint.npz")] + ".json"
        j["candidates"] = int(m.group(4).replace(",", ""))
        j["percent"], j["percent_t"], j["resume_from"] = float(m.group(5)), now, float(m.group(5))
        j["phase"], j["detail"] = "Testing on the card", f"Going on from the checkpoint: {float(m.group(5)):.2f}% was already done."
        j["card_t0"] = now
    elif RX_PCT.match(s):
        m = RX_PCT.match(s)
        j["percent"], j["minutes_left"], j["percent_t"] = float(m.group(1)), float(m.group(2)), now
    elif RX_CKPT.match(s):
        m = RX_CKPT.match(s)
        j["checkpoint_saves"], j["percent"], j["percent_t"] = int(m.group(1)), float(m.group(2)), now
        j["checkpoint_written"] = True
    elif s.startswith("the card is out of memory"):
        j["detail"] = s
    elif RX_CARD.match(s):
        m = RX_CARD.match(s)
        k = int(m.group(3))
        j["percent"], j["minutes_left"], j["percent_t"] = 100.0, 0.0, now
        if k:
            j["phase"], j["detail"] = "Proving on the processor", f"{k} number{'s' if k != 1 else ''} passed on the card; proving each one."
        else:
            j["phase"], j["detail"] = "Finishing", "No number passed on the card in this batch."
    elif RX_PASSED.match(s):
        m = RX_PASSED.match(s)
        j["passed"].append([int(m.group(1)), int(m.group(2)), int(m.group(3))])
    elif RX_PRIME.match(s):
        m = RX_PRIME.match(s)
        j["primes"].append({"a": int(m.group(1)), "b": int(m.group(2)), "L": j.get("L"), "c": m.group(3) or j.get("multiplier"),
                            "digits": int(m.group(4).replace(",", "")), "gmp": m.group(5) == "True", "proof": m.group(6),
                            "x": None if m.group(7) == "None" else m.group(7), "proof_seconds": float(m.group(8)),
                            "checker": m.group(9), "checker_seconds": float(m.group(10)), "certificate": None, "mirror_z": None})
        if j["passed"]:
            j["detail"] = f"{len(j['primes'])} of {len(j['passed'])} proved or tried."
    elif RX_DONE.match(s):
        j["result_json"] = RX_DONE.match(s).group(1)
        j["phase"], j["outcome"] = "Finished", s
    elif s.startswith("no candidates left"):
        j["outcome"] = s
    elif s.startswith("Cannot start this hunt") or s.startswith("Cannot plan this") or s.startswith("Cannot do this"):
        j["outcome"] = s
    elif s.startswith("PROVEN:") or s.startswith("ACCEPTED:") or s.startswith("REJECTED:") or s.startswith("COMPOSITE") or s.startswith("not proven"):
        j["outcome"] = s
    elif j["kind"] in ("prove", "check") and s.startswith("The separate checker needs"):
        j["outcome"] = s


def reader(p, j):
    try:
        for line in p.stdout:
            with LOCK:
                j["log"].append(line.rstrip("\r\n"))
                j["lines"] += 1
                try:
                    take_line(j, line)
                except Exception:
                    pass
    finally:
        code = p.wait()
        with LOCK:
            j["exit_code"] = code
            j["ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
            j["seconds"] = time.time() - j["t0"]
            if j["stopped"]:
                j["status"], j["phase"] = "stopped", "Stopped"
                if j["kind"] in ("hunt", "resume"):
                    have = j.get("checkpoint") and os.path.exists(j["checkpoint"])
                    j["detail"] = ("Stopped by you. The checkpoint file is kept; choose it under Resume to go on." if have else
                                   "Stopped by you. No checkpoint had been written yet, so this run cannot be resumed; start it again.")
                else:
                    j["detail"] = "Stopped by you."
            elif code == 0:
                j["status"], j["phase"] = "finished", "Finished"
                j["detail"] = j.get("outcome") or "The run ended normally."
            else:
                j["status"], j["phase"] = "failed", "Ended without success" if j["kind"] in ("prove", "check") else "Ended with an error"
                last = [x for x in j["log"] if x.strip()][-1:] or ["(no output)"]
                j["detail"] = j.get("outcome") or last[0]
            path = j.get("result_json")
        if path and os.path.exists(path) and j["kind"] in ("hunt", "resume"):
            try:
                with open(path, encoding="utf-8") as fh:
                    d = json.load(fh)
                v = hunt_view(path, d)
                with LOCK:
                    if v["primes"]:
                        j["primes"] = v["primes"]
                    if j["status"] == "finished" and v.get("finished"):
                        j["detail"] = (f"{v['tested']:,} tested on the card; {len(v['passed'])} passed on the card; {v['proven'] or 0} PROVEN; "
                                       f"{v['accepted'] or 0} accepted by the separate checker.")
                    j["result"] = {k: v[k] for k in ("file", "tested", "proven", "accepted", "finished")}
            except (OSError, ValueError):
                pass


def running():
    return JOB is not None and JOB["status"] == "running"


def launch(j, args):
    """Start args (a list, no shell) as the one run. The caller holds LOCK and has checked nothing runs."""
    global JOB, PROC
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    kw = {} if WIN else {"start_new_session": True}
    p = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         text=True, encoding="utf-8", errors="replace", env=env, **kw)
    j["pid"] = p.pid
    JOB, PROC = j, p
    threading.Thread(target=reader, args=(p, j), daemon=True).start()


def kill_tree(pid):
    """End the run's process and every process it started (the proofs' pool), and nothing else."""
    if WIN:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"], capture_output=True, timeout=60, **NO_WINDOW)
    else:
        import signal
        try:
            os.killpg(int(pid), signal.SIGKILL)
        except OSError:
            pass


def start_hunt(body):
    if running():
        return None, "A run is already going. Stop it, or wait for it to finish, before starting another."
    q, err = read_choices(body)
    if err:
        return None, err
    x, err = read_extras(body)
    if err:
        return None, err
    res = plan_for(q)
    if not res.get("ok"):
        return None, res.get("error") or "The planner refused this."
    p = res["plan"]
    est = estimate(p["L"], p["kind"], x["batch"], x["workers"])
    tick = needs_tick(est)
    if tick and body.get("confirm") is not True:
        return None, f"Tick the box \"{tick}\" first." if est.get("available") else "There is no estimate at this size: tick the box \"no estimate at this size\" first."
    folder = x["folder"] or "panel_" + time.strftime("%Y%m%d_%H%M%S")
    out = os.path.join(OUT, folder)
    c = res.get("multiplier_used")
    name = (f"hunt_{q['digits']}digits_L{p['L']}_{p['kind']}" + (f"_c{c[0]}_{c[1]}" if c else ("_minus_i" if q["target"] == "minus-i" else ""))
            + (f"_from{q['start']}" if q["start"] != 1 else ""))
    if os.path.exists(os.path.join(out, name + ".json")) or os.path.exists(os.path.join(out, name + ".checkpoint.npz")):
        return None, (f"The folder {folder} already holds a hunt with these settings ({name}). A new hunt would replace its files. "
                      "Choose another output folder name under Advanced, or resume it instead.")
    args = [PY, "-u", "-m", "spiral", "hunt", "--digits", str(q["digits"])] + choice_args(q)
    if x["batch"]:
        args += ["--batch", str(x["batch"])]
    if x["sieve_to"]:
        args += ["--sieve-to", repr(float(x["sieve_to"]))]
    args += ["--out", out, "--checkpoint-minutes", f"{x['checkpoint_minutes']:g}", "--workers", str(x["workers"])]
    j = new_job("hunt", f"Hunt for primes of {q['digits']:,} digits", args,
                {"L": p["L"], "plan_kind": p["kind"], "multiplier": res.get("multiplier_show"), "estimate": est,
                 "folder": folder, "settings_line": (res.get("text") or "").splitlines()[0] if res.get("text") else None})
    with LOCK:
        if running():
            return None, "A run is already going. Stop it, or wait for it to finish, before starting another."
        launch(j, args)
    return {"id": j["id"], "command": j["command"], "folder": folder}, None


def resume_hunt(body):
    if running():
        return None, "A run is already going. Stop it, or wait for it to finish, before starting another."
    f = body.get("file")
    if not isinstance(f, str) or not f:
        return None, "Choose a checkpoint file to resume."
    cks = {c["file"]: c for c in list_checkpoints()}
    if f not in cks:
        return None, "That checkpoint file is not in the list. Refresh the list and choose again."
    ck = cks[f]
    args = [PY, "-u", "-m", "spiral", "resume", os.path.normpath(os.path.join(OUT, f))]
    if not blank(body.get("checkpoint_minutes")):
        m, err = as_float(body.get("checkpoint_minutes"), "The checkpoint interval (minutes)", 0.05, 1440)
        if err:
            return None, err
        args += ["--checkpoint-minutes", f"{m:g}"]
    est = estimate(ck["L"], ck["kind"], ck["candidates"], 4, remaining=1 - ck["percent"] / 100)
    j = new_job("resume", f"Going on with {ck['name']}", args, {"L": ck["L"], "plan_kind": ck["kind"], "multiplier": ck["multiplier"],
                                                                 "estimate": est, "est_card_seconds": est.get("card_seconds")})
    with LOCK:
        if running():
            return None, "A run is already going. Stop it, or wait for it to finish, before starting another."
        launch(j, args)
    return {"id": j["id"], "command": j["command"]}, None


def read_number(body, with_x):
    a, err = as_int(body.get("a"), "a", 0, 10 ** 12)
    if err:
        return None, err
    b, err = as_int(body.get("b"), "b", 0, 10 ** 12)
    if err:
        return None, err
    L, err = as_int(body.get("L"), "The length L", 16, LENGTHS[-1])
    if err:
        return None, err
    if L not in LENGTHS:
        return None, f"The length L must be a power of two from 16 to {LENGTHS[-1]:,}."
    v = {"a": a, "b": b, "L": L}
    if with_x:
        v["x"], err = as_int(body.get("x"), "The witness x", 1, 10 ** 9)
        if err:
            return None, err
    v["multiplier"], err = read_multiplier(body.get("multiplier"))
    if err:
        return None, err
    if v["multiplier"]:
        r = helper({"action": "usable", "c": list(v["multiplier"])})
        if not r.get("ok"):
            return None, "Cannot use this multiplier: " + r.get("error", "refused") + "."
    return v, None


def start_number(body, kind):
    if running():
        return None, "A run is already going. Stop it, or wait for it to finish, before starting another."
    v, err = read_number(body, kind == "check")
    if err:
        return None, err
    args = [PY, "-u", "-m", "spiral", kind, str(v["a"]), str(v["b"]), str(v["L"])]
    if kind == "check":
        args.append(str(v["x"]))
    else:
        args += ["--out", os.path.join(OUT, "one_number")]
    if v["multiplier"]:
        args += ["--multiplier", f"{v['multiplier'][0]},{v['multiplier'][1]}"]
    title = ("Prove" if kind == "prove" else "Check the certificate of") + f" z = {v['a']} + {v['b']}i, L = {v['L']:,}" \
        + (f", c = {show_c(v['multiplier'])}" if v["multiplier"] else "")
    j = new_job(kind, title, args, {"L": v["L"], "multiplier": show_c(v["multiplier"])})
    j["phase"] = "Proving on the processor" if kind == "prove" else "Checking on the processor"
    with LOCK:
        if running():
            return None, "A run is already going. Stop it, or wait for it to finish, before starting another."
        launch(j, args)
    return {"id": j["id"], "command": j["command"]}, None


def stop_run():
    j, p = JOB, PROC
    if not (j and p and j["status"] == "running"):
        return None, "Nothing is running."
    j["stopped"] = True
    j["phase"] = "Stopping"
    kill_tree(p.pid)
    try:
        p.wait(timeout=60)
    except subprocess.TimeoutExpired:
        return None, "The run did not stop within a minute. Close the panel's window to end it."
    for _ in range(50):                                        # let the reader finish its bookkeeping
        if j["status"] != "running":
            break
        time.sleep(0.1)
    return {"stopped": True}, None


def job_view(j):
    if j is None:
        return None
    with LOCK:
        v = {k: (list(val) if isinstance(val, collections.deque) else val) for k, val in j.items() if k not in ("log",)}
        v["log"] = list(j["log"])[-60:]
    now = time.time()
    v["seconds"] = (now - j["t0"]) if j["status"] == "running" else j["seconds"]
    if j["status"] == "running" and j.get("card_t0") and j["phase"] == "Testing on the card" and j.get("est_card_seconds"):
        base = 0.0 if j["kind"] == "hunt" else (j.get("resume_from") or 0.0)
        v["estimated_percent"] = min(99.0, base + (100.0 - base) * (now - j["card_t0"]) / j["est_card_seconds"])
    for k in ("result_json", "checkpoint"):
        if v.get(k):
            v[k + "_name"] = rel(v[k])
    v.pop("t0", None)
    v.pop("card_t0", None)
    return v


# ---------------------------------------------------------------- the web server ----------
class Handler(BaseHTTPRequestHandler):
    server_version = "spiral-panel"
    sys_version = ""

    def log_message(self, *a):
        pass

    def send(self, code, data, ctype="application/json; charset=utf-8"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        if ctype.startswith("text/html"):
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                                                        "connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def refuse(self, code, text):
        self.send(code, {"ok": False, "error": text})

    def checked(self):
        host = (self.headers.get("Host") or "").strip().lower()
        m = re.fullmatch(r"(127\.0\.0\.1|localhost)(:(\d+))?", host)
        if not m:
            self.refuse(403, "This panel only answers to 127.0.0.1 or localhost.")
            return False
        origin = self.headers.get("Origin")
        if origin is not None and origin not in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            self.refuse(403, "Requests from other web pages are refused.")
            return False
        return True

    def do_GET(self):
        if not self.checked():
            return
        u = urlparse(self.path)
        path = u.path
        try:
            if path in ("/", "/index.html"):
                with open(PAGE, "rb") as fh:
                    self.send(200, fh.read(), "text/html; charset=utf-8")
            elif path == "/api/ping":
                self.send(200, {"ok": True, "app": APP})
            elif path == "/api/state":
                self.send(200, {"ok": True, "gpu": gpu(), "busy": running(), "job": job_view(JOB), "out": OUT, "cpus": os.cpu_count()})
            elif path == "/api/plan":
                src = {k: v[0] for k, v in parse_qs(u.query).items()}
                q, err = read_choices(src)
                if err:
                    return self.refuse(400, err)
                x, err = read_extras(src)
                if err:
                    return self.refuse(400, err)
                res = plan_for(q)
                if not res.get("ok"):
                    return self.refuse(400, res.get("error") or "The planner refused this.")
                p = res["plan"]
                est = estimate(p["L"], p["kind"], x["batch"], x["workers"])
                self.send(200, {"ok": True, "text": res["text"], "settings_line": res["text"].splitlines()[0], "plan": p,
                                "multiplier_used": res.get("multiplier_show"), "describe": res.get("describe"),
                                "multipliers": res.get("multipliers"), "estimate": est, "tick": needs_tick(est),
                                "command": "python -m spiral " + " ".join(res["argv"])})
            elif path == "/api/hunts":
                self.send(200, {"ok": True, "out": OUT, "hunts": list_hunts(), "checkpoints": list_checkpoints()})
            elif path.startswith("/api/"):
                self.refuse(404, "Unknown address.")
            else:
                self.refuse(404, "Not found.")
        except Exception as e:                                 # never a page of Python errors
            self.refuse(500, f"Something went wrong inside the panel: {type(e).__name__}: {e}")

    def do_POST(self):
        if not self.checked():
            return
        path = urlparse(self.path).path
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self.refuse(415, "Send the request as JSON (Content-Type: application/json).")
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > 10000:
            return self.refuse(400, "The request is too large.")
        raw = self.rfile.read(n) if n else b""
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except (ValueError, UnicodeDecodeError):
            return self.refuse(400, "The request was not valid JSON.")
        if not isinstance(body, dict):
            return self.refuse(400, "The request must be a JSON object.")
        try:
            if path == "/api/start":
                res, err = start_hunt(body)
            elif path == "/api/stop":
                res, err = stop_run()
            elif path == "/api/resume":
                res, err = resume_hunt(body)
            elif path == "/api/prove":
                res, err = start_number(body, "prove")
            elif path == "/api/check":
                res, err = start_number(body, "check")
            else:
                return self.refuse(404, "Unknown address.")
            if err:
                return self.refuse(409 if "already going" in err else 400, err)
            self.send(200, dict(res, ok=True))
        except Exception as e:
            self.refuse(500, f"Something went wrong inside the panel: {type(e).__name__}: {e}")

    def do_PUT(self):
        self.refuse(405, "Not allowed.")

    do_DELETE = do_PATCH = do_PUT


def ours(port):
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=2) as r:
            return json.loads(r.read().decode()).get("app") == APP
    except Exception:
        return False


def _end_run():
    if running() and PROC is not None:
        JOB["stopped"] = True
        kill_tree(PROC.pid)


def serve(port=8795, open_browser=True, out="spiral_out"):
    global OUT, PORT
    OUT, PORT = os.path.abspath(out), int(port)
    os.makedirs(OUT, exist_ok=True)
    url = f"http://127.0.0.1:{PORT}/"
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        if ours(PORT):
            print(f"The spiral panel is already running at {url}")
            if open_browser:
                webbrowser.open(url)
            return 0
        print(f"Port {PORT} is in use by another program. Start the panel with another port, e.g. python -m spiral panel --port {PORT + 1}")
        return 1
    httpd.daemon_threads = True
    atexit.register(_end_run)
    print(f"Spiral control panel: {url}")
    print(f"Results folder: {OUT}")
    print("Keep this window open while you use the panel. Closing it also ends a run in progress.")
    if open_browser:
        threading.Timer(0.6, webbrowser.open, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        _end_run()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--helper"]:
        _helper()
    else:
        print("Start the panel with: python -m spiral panel")
