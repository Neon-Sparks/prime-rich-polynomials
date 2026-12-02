"""The prime project's control panel: a small local web server and one page.

  python panel/server.py              start it and open the page in the browser
  python panel/server.py --no-browser start it without opening the browser

Listens on 127.0.0.1 only (port 8765, or the next free one up to 8775). Standard library only. Runs one method at a
time in its own process (panel/worker.py) and keeps one JSON file per run in results/panel/.
The browser never sends a command: it sends a method name and numbers, which are checked against the fixed list in
panel/catalog.py; the run is then started from a fixed argument list, without a shell.
"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import catalog  # noqa: E402

ROOT = catalog.ROOT
RUNS = os.path.join(ROOT, "results", "panel")
WORK = os.path.join(RUNS, "work")
CONTINUE = os.path.join(RUNS, "continue.json")
WORKER = os.path.join(HERE, "worker.py")
PAGE = os.path.join(HERE, "index.html")
PORTS = range(8765, 8776)
APP = "prime-control-panel"
PCT = re.compile(r"(\d+(?:\.\d+)?)% of the (?:squarings|steps) done")   # "steps": gpu/gpu_roof_slot.py
RUN_ID = re.compile(r"^run_\d{8}_\d{6}(_\d+)?$")
WIN = os.name == "nt"
NOTICE = "Tested only on an RTX 4070 (12 GB). Other NVIDIA cards should work but are untested."

lock = threading.RLock()
current = None                      # the run in progress (dict), or None
proc = None
list_info = {}                      # lengths of the prepared candidate lists


# ------------------------------------------------------------------ small helpers
def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    os.replace(tmp, path)


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def no_window():
    return {"creationflags": 0x08000000} if WIN else {}          # CREATE_NO_WINDOW for helper commands


_gpu_cache = {"t": 0, "v": None}


def gpu():
    """Name, memory and load of the graphics card from nvidia-smi (cached for 5 seconds)."""
    if time.time() - _gpu_cache["t"] < 5 and _gpu_cache["v"]:
        return _gpu_cache["v"]
    v = {"found": False}
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10, **no_window())
        line = r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else ""
        parts = [p.strip() for p in line.split(",")]
        if len(parts) == 4:
            v = {"found": True, "name": parts[0], "memory_mb": int(float(parts[1])), "used_mb": int(float(parts[2])),
                 "load": int(float(parts[3]))}
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        pass
    _gpu_cache.update(t=time.time(), v=v)
    return v


def scale():
    g = gpu()
    return min(1.0, g["memory_mb"] / catalog.TESTED_MB) if g.get("found") else 1.0


def pid_alive(pid):
    if not pid:
        return False
    try:
        if WIN:
            r = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/FO", "CSV", "/NH"], capture_output=True,
                               text=True, timeout=10, **no_window())
            return f'"{int(pid)}"' in r.stdout and "python" in r.stdout.lower()
        os.kill(int(pid), 0)
        return True
    except (OSError, subprocess.SubprocessError, ValueError):
        return False


def kill_tree(pid):
    """End the run's process and everything it started, and nothing else."""
    if WIN:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"], capture_output=True, timeout=30, **no_window())
    else:
        import signal
        try:
            os.killpg(int(pid), signal.SIGKILL)
        except OSError:
            pass


def load_list_info():
    global list_info
    try:
        r = subprocess.run([sys.executable, WORKER, "info"], capture_output=True, text=True, timeout=120, cwd=ROOT, **no_window())
        list_info = json.loads(r.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        list_info = {}


def continue_key(method, size, device="gpu"):
    """Runs on the processor carry on from their own start points (they number their candidates their own way)."""
    return f"{method}:{size}" if device != "cpu" or method == "standard" else f"{method}@cpu:{size}"


def start_point(method, s):
    """Where this run starts: the program's own start the first time, then where the last panel run stopped."""
    saved = read_json(CONTINUE, {}).get(continue_key(method, s["value"], s.get("device", "gpu")))
    eng = s["engine"]
    if saved:
        return saved.get("start", 0), saved.get("left")
    if eng == "spiral_cpu":                                    # the same list as the card: the same first position
        own = catalog.spiral_list(s["value"]).startswith(catalog.RESULTS + os.sep + "spiral_sieved")
        n = list_info.get(f"spiral_sieved_{s['value']}")
        return (8192, n - 8192) if own and n else (0, None)
    if eng == "standard":
        return catalog.STANDARD_K0, None
    if eng in ("step_cpu", "wide_cpu", "space_cpu", "roof_slot", "wheel_cpu"):
        return 0, None                                         # roof_slot: 0 = the program's own start (m from the size)
    if eng == "spiral":
        own = catalog.spiral_list(s["value"]).startswith(catalog.RESULTS + os.sep + "spiral_sieved")
        n = list_info.get(f"spiral_sieved_{s['value']}")
        if own and n:
            return 8192, n - 8192                              # the first 8,192 of each list were tested in rounds 30 to 32
        return 0, None                                         # a list the panel builds (or built): from its start
    if eng == "proven_big":
        return 1, list_info.get(f"sieved_{s['value']}") if s.get("sieved_list") else None
    if eng == "deep":
        return 0, None                                         # the seed: 0 is the program's own choice of A
    if eng == "step":
        return 0, None                                         # column a0 * 10^6 + position in that block's sieved list
    if eng in ("step2", "wide", "space"):
        return 0, None                                         # step2 as step; wide, space: patch * 10^6 + position among its survivors
    return 1, None


def start_text(method, s, start):
    eng = s["engine"]
    if eng in CPU_START:
        return CPU_START[eng](s, start)
    if eng == "factory":
        return "from n = 1 (the program's own start)" if start <= 1 else f"from n = {start:,}, where the last panel run stopped"
    if eng == "deep":
        return "with the program's own constant A" if start == 0 else f"with a new constant A (number {start}), so new primes"
    if eng == "spiral":
        return f"at position {start:,} of the candidate list"
    if eng in ("step", "step2"):
        a0, pos = divmod(start, 10 ** 6)
        return f"from column {a0:,}" + (f", candidate {pos:,} of that block, where the last panel run stopped" if pos else "")
    if eng in ("wide", "space"):
        k, pos = divmod(start, 10 ** 6)
        if start == 0:
            return "at the first patch of the grid (the program's own start)"
        return f"at patch {k + 1:,} of the grid, candidate {pos:,} of it, where the last panel run stopped"
    if eng == "wheel":
        return ""
    return "at the program's own start" if start <= 1 else f"from {start:,}, where the last panel run stopped"


def _grid_start(s, start):
    k, pos = divmod(start, 10 ** 6)
    return ("at the first patch of the grid (the program's own start)" if start == 0 else
            f"at patch {k + 1:,} of the grid, candidate {pos:,} of it, where the last panel run stopped")


def _step_start(s, start):
    a0, pos = divmod(start, 10 ** 6)
    return f"from column {a0:,}" + (f", candidate {pos:,} of that block, where the last panel run stopped" if pos else "")


def _slot_start(s, start):
    if start == 0:
        return f"at exponent m = {s['value']:,} (the size asked for)"
    m, pos = divmod(start, 1000)
    return f"at exponent m = {m:,}" + (f", candidate {pos:,} of it" if pos else "") + ", where the last panel run stopped"


CPU_START = {      # where a run on the processor (and the two new methods) starts, in words
    "factory_cpu": lambda s, st: "from n = 1 (the program's own start)" if st <= 1 else f"from n = {st:,}, where the last processor run stopped",
    "roof_cpu": lambda s, st: "from n = 1" if st <= 1 else f"from n = {st:,}, where the last processor run stopped",
    "proven_cpu": lambda s, st: "from m = 1" if st <= 1 else f"from m = {st:,}, where the last processor run stopped",
    "standard": lambda s, st: (f"from k = {catalog.STANDARD_K0:,}" if st <= catalog.STANDARD_K0 else f"from k = {st:,}, where the last run stopped"),
    "spiral_cpu": lambda s, st: f"at position {st:,} of the candidate list",
    "step_cpu": _step_start, "wide_cpu": _grid_start, "space_cpu": _grid_start, "wheel_cpu": lambda s, st: "",
    "roof_slot": _slot_start,
}


def measured_speed(s):
    """A speed the panel measured on this computer at this size, or the nearest one within 10% of the digits."""
    d = read_json(os.path.join(RUNS, "speeds.json"), {})
    exact = d.get(f"{s['engine']}:{s['value']}")
    if exact:
        return exact
    near = [x for k, x in d.items() if k.startswith(s["engine"] + ":") and abs(x["digits"] - s["digits"]) <= 0.1 * s["digits"]]
    return min(near, key=lambda x: abs(x["digits"] - s["digits"])) if near else None


def save_speed(run):
    """After a run at an untested size: keep its measured speed for the next estimate there."""
    tests = live_tests(run)
    if not run.get("untested") or not run.get("t_ready") or tests <= 0:
        return
    secs = (run.get("t_end") or time.time()) - run["t_ready"]
    if secs < 5:
        return
    path = os.path.join(RUNS, "speeds.json")
    d = read_json(path, {})
    d[f"{run['engine']}:{run['size']}"] = {
        "engine": run["engine"], "size": run["size"], "digits": run["digits"], "sec_per_test": secs / tests,
        "tests_per_second": tests / secs, "primes_per_test": (run.get("found_total") or 0) / tests if run.get("found_total") else None,
        "batch": run.get("batch"), "date": time.strftime("%Y-%m-%d"), "run": run["id"],
        **({"threads": run["threads"]} if run.get("threads") else {})}
    write_json(path, d)
    run["speed_saved"] = d[f"{run['engine']}:{run['size']}"]


def gpu_free_bytes():
    g = gpu()
    if not g.get("found"):
        return None
    return (g["memory_mb"] - g["used_mb"]) * 1024 * 1024


def build_estimate(body):
    method, amount = body.get("method"), body.get("amount")
    s, size_note, err = catalog.resolve(method, body)          # the typed size is checked and snapped here
    if err:
        d = body.get("digits")
        if method == "two_d" and isinstance(d, int) and not isinstance(d, bool) and d > catalog.LIMIT_2D:
            return None, {"error": err, "switch": {"method": "roof", "digits": d,
                                                   "label": "Use the roof formula at this size"}}
        return None, err
    reset = "amount_kind" in body and body.get("amount_kind") != s["amount"]["kind"]
    if not reset and "amount_for" in body and body.get("amount_for") != s["value"]:
        reset = catalog.check_amount(s, amount)[2] is not None  # the amount was for another size and does not fit this one
    if reset:                                                  # the typed size moved to a size counted differently
        amount = None
    s, amount, err = catalog.check_amount(s, amount)
    if err:
        return None, err
    cpu = s.get("device") == "cpu"
    threads = None
    if cpu:
        if not s.get("available", True):
            return None, s.get("why_not") or "This size cannot run on the processor here."
        threads = body.get("threads")
        if threads is None:
            threads = catalog.CPU_THREADS
        threads, err = catalog.check_int(threads, "number of processor threads")
        if err:
            return None, err
        if not 1 <= threads <= catalog.CPU_THREADS:
            return None, f"Choose between 1 and {catalog.CPU_THREADS} processor threads (this computer has {catalog.CPU_THREADS})."
    else:
        g = gpu()
        if not g.get("found"):
            return None, ("No NVIDIA graphics card was found, so the methods that use it cannot run. Choose 'Run on: processor' "
                          "for the methods that can run without it.")
    eng = s["engine"]
    start, left = start_point(method, s)
    # memory: shrink the batch (halving) until it fits the card's free memory; refuse only if even a small one does not
    free_gpu = gpu_free_bytes()
    batch, mem_note = None, None
    if eng in ("roof_ntt", "proven_big"):
        full = s["amount"]["batch"]
        batch, need, why = catalog.fit_batch(eng, s["value"], full, free_gpu)
        if why:
            return None, why
        if batch < full:
            mem_note = (f"Batch made smaller to fit the card's free memory ({catalog.fmt_bytes(free_gpu)}): {batch:,} candidates "
                        f"at a time instead of {full:,} (about {catalog.fmt_bytes(need)} on the card). Each batch is then less efficient.")
    elif eng == "step" and s["digits"] >= catalog.STEP_CARD_FROM:
        # enough candidates for about three times the primes asked for, between 256 and 4,096 at a time
        want = 3 * amount / catalog.step_chance(s["digits"], catalog.step_limit(s["digits"]))
        start_b = min(4096, max(256, catalog.pow2_floor(int(want)) * 2))
        batch, need, why = catalog.fit_batch(eng, s["value"], start_b, free_gpu)
        if why:
            return None, why
        if batch < start_b:
            mem_note = f"Batch made smaller to fit the card's free memory: {batch:,} candidates at a time instead of {start_b:,}."
    elif eng == "step2" and s["digits"] >= catalog.STEP_CARD_FROM:
        want = 3 * amount / catalog.step_chance(s["digits"], catalog.step_limit(s["digits"]))
        start_b = min(4096, max(256, catalog.pow2_floor(int(want)) * 2))
        batch, need, why = catalog.fit_batch(eng, s["value"], start_b, free_gpu)
        if why:
            return None, why
        if batch < start_b:
            mem_note = f"Batch made smaller to fit the card's free memory: {batch:,} candidates at a time instead of {start_b:,}."
    elif eng in ("wide", "space"):
        start_b = min(amount, 8192)                            # the programs' own batch; more candidates go in several batches
        batch, need, why = catalog.fit_batch(eng, s["value"], start_b, free_gpu, smallest=16)
        if why:
            return None, why
        if batch < start_b:
            mem_note = (f"Batch made smaller to fit the card's free memory ({catalog.fmt_bytes(free_gpu)}): {batch:,} candidates "
                        f"at a time instead of {start_b:,}.")
    elif eng == "roof_slot":
        full = s["amount"]["batch"]
        batch, need, why = catalog.fit_batch(eng, s["value"], full, free_gpu, smallest=256)
        if why:
            return None, why
        if batch < full:
            mem_note = (f"Batch made smaller to fit the card's free memory ({catalog.fmt_bytes(free_gpu)}): {batch:,} candidates "
                        f"at a time instead of {full:,}. Each batch is then less efficient.")
    elif eng == "spiral":
        b, need, why = catalog.fit_batch(eng, s["value"], amount, free_gpu, smallest=1)
        if why or b < amount:
            return None, (f"{amount:,} candidates at L = {s['value']:,} need about "
                          f"{catalog.fmt_bytes(catalog.gpu_bytes(eng, s['value'], amount)[0] + catalog.gpu_bytes(eng, s['value'], amount)[1] * amount)} "
                          f"on the graphics card; it has {catalog.fmt_bytes(free_gpu)} free. At most about {b:,} fit."
                          if b else why)
        batch = amount
    if eng == "spiral" and left is not None and left < amount:
        return None, f"Only {left:,} candidates are left in the list at this size."
    if eng == "proven_big" and left is not None and left < batch * amount:
        return None, f"Only {left:,} prepared candidates are left at this size; that is not enough for {amount} batch(es)."
    if eng == "spiral_cpu" and left is not None and left < amount:
        return None, f"Only {left:,} candidates are left in the list at this size."
    e = catalog.estimate(method, s, amount, start, left, 1.0 if cpu else scale(), batch=batch,
                         measured=None if s["tested"] else measured_speed(s), threads=threads)
    if mem_note:
        e["notes"].append(mem_note)
    both = s.get("device") == "both"
    if both:                                                   # the card's run, with PRST on the processor alongside
        top = max(1, catalog.CPU_THREADS - 1)                  # the last thread feeds the card
        threads = body.get("threads", top)
        threads, err = catalog.check_int(threads, "number of processor threads")
        if err or not 1 <= threads <= top:
            return None, f"For both at once, choose between 1 and {top} processor threads for PRST (one is kept for the card)."
        e["notes"].insert(0, catalog.both_note(s, amount, batch, e["seconds"], threads))
    last = None
    for r in list_runs():
        if (r["method"] == method and r["size"] == s["value"] and r.get("amount") == amount and r["status"] == "finished"
                and (r.get("device") or "gpu") == (s.get("device") or "gpu")):
            last = {"seconds": r["seconds"], "when": r["started"]}
            break
    resume = eng in ("proven_big", "roof_ntt") and os.path.exists(
        os.path.join(WORK, f"checkpoint_{'roof' if eng == 'roof_ntt' else 'proven'}_{s['value']}.npz"))
    try:
        free = shutil.disk_usage(RUNS).free
    except OSError:
        free = None
    plan, err = catalog.output_plan(method, s, amount, body, free)   # what goes into the primes file, checked here
    if err:
        return None, err
    sec = e["seconds"]
    extra = {"device": "cpu" if cpu else "both", "threads": threads} if cpu or both else {}   # card-only estimates are as before
    return dict(extra, **{"output": plan, "file_options": file_options(s), "method": method, "method_name": catalog.METHOD_TEXT[method][0],
            "size": s["value"], "size_label": s["label"], "digits": s["digits"], "amount": amount,
            "amount_kind": s["amount"]["kind"], "engine": eng, "label": catalog.METHOD_TEXT[method][1],
            "seconds": None if sec is None else round(sec, 1), "time_text": e["time_text"], "untested": e["untested"],
            "primes": e["primes"], "primes_text": catalog.primes_text(e["primes"], s["amount"]["kind"]),
            "notes": e["notes"], "long": e["long"], "hours": None if sec is None else round(sec / 3600, 1), "batch": batch,
            "start": start, "left": left, "start_text": start_text(method, s, start), "last_time": last,
            "resume": resume, "size_note": size_note, "amount_spec": s["amount"], "amount_reset": reset}), None


def file_options(s):
    """Which choices about the primes file the page should offer for this size."""
    if s["engine"] in ("wheel", "wheel_cpu"):
        return {"kind": "wheel"}
    return {"kind": "formula", "keep_all": s["engine"] in catalog.FIND_ENGINES, "full_default": s["digits"] <= 1000,
            "digits": s["digits"]}


def primes_path(rid):
    return os.path.join(RUNS, f"primes_{rid}.txt")


# ------------------------------------------------------------------ runs
def summary(run):
    keys = ("id", "method", "method_name", "size", "size_label", "digits", "amount", "amount_kind", "label", "status",
            "started", "ended", "seconds", "estimate_seconds", "primes_listed", "found_total", "tests", "result_text", "file", "device")
    return {k: run.get(k) for k in keys}


_runs_cache = {}


def list_runs():
    out = []
    try:
        names = sorted((n for n in os.listdir(RUNS) if n.startswith("run_") and n.endswith(".json")), reverse=True)
    except OSError:
        names = []
    for n in names[:200]:
        path = os.path.join(RUNS, n)
        mt = os.path.getmtime(path)
        if n not in _runs_cache or _runs_cache[n][0] != mt:
            d = read_json(path)
            if not d:
                continue
            _runs_cache[n] = (mt, summary(d))
        out.append(_runs_cache[n][1])
    return out


def save_run(run):
    write_json(os.path.join(RUNS, run["id"] + ".json"), run)


def new_id():
    base = "run_" + time.strftime("%Y%m%d_%H%M%S")
    rid, k = base, 1
    while os.path.exists(os.path.join(RUNS, rid + ".json")):
        k += 1
        rid = f"{base}_{k}"
    return rid


def handle_event(run, ev):
    kind = ev.get("ev")
    t = ev.get("t", 0)
    if kind == "prime":
        run["primes"].append({"id": ev["id"], "formula": ev["formula"], "digits": ev["digits"], "label": ev["label"],
                              "details": ev.get("details", {}), "found_at": round(time.time() - run["t0"], 1)})
        run["primes_listed"] = len(run["primes"])
        run["found_total"] = max(run.get("found_total") or 0, run["primes_listed"])
    elif kind == "update":
        for p in run["primes"]:
            if p["id"] == ev["id"]:
                p["label"] = ev["label"]
                p["details"].update(ev.get("details", {}))
    elif kind == "progress":
        run["progress"] = {"unit": ev["unit"], "done": ev["done"], "total": ev["total"]}
        if "batches" in ev:
            run["batches_done"] = ev["batches"]
        run["tests"] = ev.get("tests", run.get("tests"))
        run["found_total"] = ev.get("found_total", run.get("found_total"))
        run["batch_pct"] = 0.0
        add_point(run)
    elif kind == "batch":
        run["batch_size"] = ev.get("size")
        run["batch_pct"] = 100.0 * ev.get("resumed", 0)
        run["batch_start_tests"] = run.get("tests") or 0
    elif kind == "phase":
        run["phase"] = ev["text"]
    elif kind == "constants":
        run["constants"] = {k: v for k, v in ev.items() if k not in ("ev", "t")}
    elif kind == "next":
        cont = read_json(CONTINUE, {})
        key = run.get("cont_key") or continue_key(run["method"], run["size"])
        if run.get("device") == "both" and isinstance(ev.get("key"), str) and re.fullmatch(r"standard:\d+", ev["key"]):
            key = ev["key"]                                    # 'Both at once': PRST's own start point (standard numbers)
        cont[key] = {"start": ev["start"], "left": ev.get("left"),
                                                         "saved": time.strftime("%Y-%m-%d %H:%M")}
        write_json(CONTINUE, cont)
    elif kind == "file":
        if run.get("file") is not None:
            run["file"].update(lines=ev.get("lines", 0), bytes=ev.get("bytes", 0), capped=ev.get("capped", False))
    elif kind == "used":
        run["used"] = {k: v for k, v in ev.items() if k not in ("ev", "t")}
        run.setdefault("t_ready", time.time())                # set up and testing from now: the speed is measured from here
    elif kind == "recheck_failed":
        run["error"] = "STOPPED: " + ev.get("text", "a re-check on the processor disagreed with the graphics card.")
    elif kind == "recheck":
        run["recheck"] = {k: v for k, v in ev.items() if k not in ("ev", "t")}
    elif kind == "proof":
        run["proof_result"] = {k: v for k, v in ev.items() if k not in ("ev", "t")}
        if ev.get("verdict") == "PROVEN":
            run["found_total"] = 1
    elif kind == "file_capped":
        run.setdefault("notes", []).append(ev.get("text"))
    elif kind == "step_rate":
        run["step_p"] = ev.get("p")
    elif kind == "summary":
        run["summary"] = {k: v for k, v in ev.items() if k not in ("ev", "t")}
    elif kind == "end":
        run["result_text"] = ev.get("text")
        run["ended_ok"] = True
    elif kind == "error":
        run["error"] = ev.get("text")
    run["worker_t"] = t


def live_tests(run):
    """Tests done so far, counting the part of the current batch the program reports as done."""
    tests = run.get("tests") or 0
    if run.get("batch_size") and run.get("batch_pct"):
        tests = (run.get("batch_start_tests") or 0) + run["batch_size"] * run["batch_pct"] / 100.0
        tests = max(tests, run.get("tests") or 0)
    return tests


def fraction(run):
    p = run.get("progress")
    pct = run.get("batch_pct") or 0.0
    if run.get("engine") in ("roof_ntt", "proven_big", "spiral", "roof_slot"):
        done = p["done"] if p else 0
        total = p["total"] if p else (1 if run.get("engine") == "spiral" else max(1, run.get("amount") or 1))
        return min(1.0, (done + (pct / 100.0 if done < total else 0)) / max(total, 1))
    if run.get("engine") in ("wide", "space"):                # batches of candidates, as the spiral formula
        done = p["done"] if p else 0
        total = p["total"] if p else max(1, -(-(run.get("amount") or 1) // max(1, run.get("batch") or 1)))
        return min(1.0, (done + (pct / 100.0 if done < total else 0)) / max(total, 1))
    if run.get("engine") in ("step", "step2", "step_cpu") and run.get("step_p"):  # proven primes come by luck: count tests by the expected rate
        exp_tests = (run.get("amount") or 1) / run["step_p"]
        return min(0.99, max(live_tests(run) / exp_tests, p["done"] / p["total"] if p else 0.0))
    if run.get("engine") == "kara":                            # primes come a batch at a time: count batches by the expected rate
        exp = 2048 * catalog.chance(10 ** 9, 32 * run["size"])
        done_b = (run.get("batches_done") or 0) + pct / 100.0
        by_batches = done_b * exp / max(1, run.get("amount") or 1)
        return min(0.99 if not p or p["done"] < p["total"] else 1.0, max(by_batches, p["done"] / p["total"] if p else 0.0))
    if p and p["total"]:
        return min(1.0, p["done"] / p["total"])
    return 0.0


def add_point(run):
    now = round(time.time() - run["t0"], 1)
    tests = live_tests(run)
    series = run["series"]
    rate = None
    if series:
        dt = now - series[-1][0]
        if dt > 0:
            rate = (tests - series[-1][3]) / dt
    if series and now - series[-1][0] < 1.0:
        return
    series.append([now, run.get("found_total") or 0, rate if rate is None else round(rate, 3), tests])
    if len(series) > 2000:
        del series[1:len(series):2]


def reader(p, run):
    """Reads the worker's output line by line until it ends."""
    last_save = time.time()
    for line in p.stdout:
        line = line.rstrip("\r\n")
        with lock:
            if line.startswith("@@PANEL "):
                try:
                    handle_event(run, json.loads(line[8:]))
                except (ValueError, KeyError):
                    run["log"].append(line)
            else:
                run["log"].append(line)
                m = PCT.search(line)
                if m:
                    run["batch_pct"] = float(m.group(1))
                    add_point(run)
            if time.time() - last_save > 5:
                save_snapshot(run)
                last_save = time.time()
    code = p.wait()
    finish(run, code)


def save_snapshot(run):
    d = dict(run)
    d["log"] = list(run["log"])[-300:]
    d["seconds"] = round(time.time() - run["t0"], 1)
    d.pop("t0", None)
    save_run(d)


def finish(run, code):
    global current, proc
    with lock:
        run["exit_code"] = code
        run["t_end"] = time.time()
        run["ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            save_speed(run)
        except (OSError, ValueError, KeyError, TypeError):
            pass
        run["seconds"] = round(time.time() - run["t0"], 1)
        if run.get("stop_requested"):
            run["status"] = "stopped"
        elif code == 0 and run.get("ended_ok"):
            run["status"] = "finished"
        else:
            run["status"] = "failed"
            if not run.get("error"):
                tail = [x for x in list(run["log"])[-8:] if x.strip()]
                run["error"] = "The program stopped with an error. Its last lines: " + " | ".join(tail[-3:])
        unchecked = []
        for pr in run["primes"]:
            if pr["label"] == "checking":
                pr["label"] = "not checked (run ended first)"
                unchecked.append(pr)
        f = run.get("file")
        if unchecked and f and f.get("path"):               # the run's process has ended, so the file is ours now
            try:
                with open(f["path"], "a", encoding="utf-8", newline="\n") as fh:
                    for pr in unchecked:
                        form = pr["formula"].replace("²", "^2").replace("−", "-").replace("·", "*")
                        fh.write(f"{form}\t{pr['digits']}\tnot checked (run ended first)\n")
                f["lines"] = (f.get("lines") or 0) + len(unchecked)
                f["bytes"] = os.path.getsize(f["path"])
            except OSError:
                pass
        unchecked = len(unchecked)
        if run["status"] == "stopped":
            run["stop_note"] = stop_note(run, unchecked)
        if run.get("engine") == "proof" and run["status"] == "finished":
            try:
                apply_proof(run)
            except (OSError, ValueError, KeyError) as e:
                run["error"] = f"The proof finished, but its result could not be written to the run's record ({type(e).__name__})."
        run["phase"] = {"stopped": "", "finished": "Finished.", "failed": "Ended with an error."}[run["status"]]
        save_snapshot(run)
        try:
            os.remove(os.path.join(RUNS, "active.json"))
        except OSError:
            pass
        if current is run:
            current, proc = None, None


def stop_note(run, unchecked):
    """One plain sentence: what a stopped run kept, and what the next run at this size does again."""
    n, eng = len(run["primes"]), run.get("engine")
    kept = ("Stopped by you. No prime had been found yet" if n == 0 else
            f"Stopped by you. The {n:,} prime{'s' if n != 1 else ''} found before the stop {'are' if n != 1 else 'is'} kept in this record")
    if unchecked:
        kept += f" ({unchecked} not yet checked on the processor, marked so)"
    if eng in ("step", "step2", "step_cpu"):
        return kept + ("; the primes listed as proven are proven. The next run at this size goes on after the last candidate tested "
                       "(its block of columns is sieved again first); a find whose proof was cut off is listed as not checked.")
    if eng in ("factory_cpu", "roof_cpu", "proven_cpu", "standard"):
        return kept + "; the next run at this size carries on after the last group of candidates whose answers were in."
    if eng in ("wide_cpu", "space_cpu", "spiral_cpu"):
        return kept + ("; the next run at this size carries on about where this one stopped (the last second or so is tested again)"
                       if eng != "spiral_cpu" else "; if the stop came while candidates were being tested, they are tested again next time")
    if eng == "roof_slot":
        return kept + ("; the batch the graphics card was testing is tested again next time (finished batches are not)."
                       + (" PRST on the processor was stopped too; the standard numbers it had finished are kept, and its next run "
                          "goes on after them." if run.get("device") == "both" else ""))
    if eng == "wheel_cpu":
        return kept + "; a count is not saved part-way, so a new run starts from the beginning."
    if eng == "proof":
        return "Proof stopped by you. The prime stays marked probable; PARI keeps nothing part-way, so a new proof starts from the beginning."
    if eng in ("factory", "proven_small"):
        rest = "; the next run at this size carries on after the numbers already tested."
    elif eng == "deep":
        rest = "; the next run at this size uses a new constant A, so it finds different primes."
    elif eng == "kara":
        rest = "; the batch of 2,048 that was being tested is tested again next time."
    elif eng == "roof_ntt" or (eng == "proven_big" and run["size"] >= 2000):
        rest = ("; the batch that was being tested carries on next time from its last save (saved every 5 minutes), "
                "and anything after that save is done again.")
    elif eng == "proven_big":
        rest = "; the batch that was being tested is started again next time (batches this size are not saved part-way)."
    elif eng == "spiral":
        rest = ("; if the stop came while the graphics card was testing, those candidates are tested again next time; "
                "if it came during the proofs, the next run moves on and the unproven primes stay listed here.")
    elif eng in ("wide", "space"):
        rest = ("; the batch the graphics card was testing is tested again next time (finished batches are not); "
                "if the stop came during the " + ("proofs" if eng == "wide" else "checks on the processor")
                + ", the next run moves on and those primes stay listed here as not checked.")
    else:
        rest = "; nothing else is saved, so a new run starts from the beginning."
    return kept + rest


def start_run(body):
    global current, proc
    est, err = build_estimate(body)
    if err:
        return None, err
    with lock:
        if current is not None:
            return None, "A run is already going. Stop it first, or wait for it to finish."
        if est["long"] and body.get("confirm_long") is not True:
            return None, (f"This run is estimated at about {est['hours']} hours. Tick the box that says you know this, "
                          "then start it again.")
        if est.get("untested") and body.get("confirm_untested") is not True:
            return None, ("This size is untested and may take very long. Tick \"This size is untested and may take very long; "
                          "I can stop it at any time\", then start it again.")
        out = est["output"]
        if out.get("needs_tick") and body.get("confirm_big") is not True:
            return None, (f"The primes file would be {out['size_text']}. Tick the box that says you know this, "
                          "then start it again.")
        rid = new_id()
        batch = est["batch"] or 0
        path = primes_path(rid) if out["keep"] != "count" else None
        args = [sys.executable, "-u", WORKER, "run", est["method"], str(int(est["size"])), str(int(est["amount"])),
                str(int(est["start"])), str(int(batch)), WORK, f"keep={out['keep']}", f"full={int(bool(out['full']))}"]
        if out.get("n"):
            args.append(f"n={int(out['n'])}")
        if out.get("from"):
            args.append(f"from={int(out['from'])}")
        if path:
            args.append(f"out={path}")
        if est.get("untested"):
            args.append("check=1")                         # re-check every prime (and a sample of 'no's) on the processor
        cpu = est.get("device") == "cpu"
        both = est.get("device") == "both"
        if cpu or both:
            args += [f"device={'cpu' if cpu else 'both'}", f"threads={int(est['threads'])}"]
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        kw = {"start_new_session": True} if not WIN else {}
        p = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             text=True, encoding="utf-8", errors="replace", env=env, **kw)
        g = gpu()
        run = {"id": rid, "method": est["method"], "method_name": est["method_name"], "size": est["size"],
               "size_label": est["size_label"], "digits": est["digits"], "amount": est["amount"],
               "amount_kind": est["amount_kind"], "engine": est["engine"], "label": est["label"], "status": "running",
               "started": time.strftime("%Y-%m-%d %H:%M:%S"), "ended": None, "t0": time.time(), "seconds": 0,
               "estimate_seconds": est["seconds"], "estimate_primes": est["primes"], "estimate_text": est["time_text"],
               "primes_text": est["primes_text"], "start": est["start"], "start_text": est["start_text"], "batch": batch,
               "pid": p.pid, "command": ["python", "panel/worker.py"] + args[3:],
               "untested": bool(est.get("untested")), "measured_basis": est.get("notes", [""])[0] if est.get("untested") else None,
               "output": out, "file": ({"path": path, "name": os.path.basename(path), "url": f"/api/file/{rid}",
                                        "lines": 0, "bytes": 0} if path else None),
               "gpu": {k: g.get(k) for k in ("name", "memory_mb")}, "primes": [], "primes_listed": 0, "found_total": 0,
               "tests": 0, "series": [], "log": collections.deque(maxlen=2000), "phase": "Starting", "progress": None,
               "device": "cpu" if cpu else "both" if both else "gpu", "threads": est.get("threads"),
               "cont_key": continue_key(est["method"], est["size"], "cpu" if cpu else "gpu")}
        current, proc = run, p
        write_json(os.path.join(RUNS, "active.json"), {"id": rid, "pid": p.pid})
        save_snapshot(run)
        threading.Thread(target=reader, args=(p, run), daemon=True).start()
    return {"id": rid}, None


ROOF_FORM = re.compile(r"^2\^(\d+) − (\d+)$")
PROVER = os.path.join(HERE, "prover.py")


def proof_target(body):
    """From a run id and the number of a prime in that run's own record, the number to prove. Nothing else is accepted."""
    rid, pid = body.get("run"), body.get("id")
    if not isinstance(rid, str) or not RUN_ID.match(rid):
        return None, "There is no run with that name."
    if isinstance(pid, bool) or not isinstance(pid, int):
        return None, "The prime must be given by its number in the run."
    run = read_json(os.path.join(RUNS, rid + ".json"))
    if not run:
        return None, "There is no run with that name."
    p = next((x for x in run.get("primes", []) if x.get("id") == pid), None)
    if p is None:
        return None, "That run has no prime with that number."
    info = {"run": rid, "id": pid, "formula": p["formula"], "digits": p["digits"], "label": p["label"], "method": run.get("method")}
    if run.get("method") == "space":
        info["already"] = True
        info["text"] = ("Probable prime; no proof is known for this shape. It passed the card's test and GMP's Fermat test and PARI's "
                        "BPSW on the processor. The panel's general prover only rebuilds numbers of the 2D and roof formulas.")
        return info, None
    if run.get("method") == "wide" and p["label"] != "proven":
        info["already"] = True
        info["text"] = ("This prime of the spiral formula (any size) has not been proven by its own curve proof in the run; "
                        "run the spiral proof (formulas/spiral_proof.py, prove_fixed).")
        return info, None
    if str(p["label"]).startswith("proven") or run.get("method") in ("proven", "spiral", "wheel", "standard", "roof_slot"):
        info["already"] = True
        info["text"] = {"proven": "Already proven by Proth's theorem as it was found (the proven shape is built for that).",
                        "standard": "Already proven by PRST (Proth's theorem) as it was found, and checked again with GMP.",
                        "roof_slot": "Already proven by Proth's test as it was found (on the card, then again with GMP on the processor)."
                        if p["label"] == "proven" else "This number did not pass the check on the processor, so it is not counted as prime.",
                        "spiral": "The spiral formula proves its primes on the processor as part of the run (the curve proof)."
                        if p["label"] == "proven" else "This spiral prime has not been proven yet by its own curve proof; run the spiral proof (formulas/spiral_proof.py).",
                        "wheel": "Certain already: a sieve only keeps true primes."}.get(run.get("method"), "Already proven.")
        return info, None
    if p["label"] != "probable":
        return None, f"Only probable primes can be sent to the prover (this one is marked '{p['label']}')."
    m = ROOF_FORM.match(p["formula"])
    if run.get("method") == "two_d" and (run.get("constants") or {}).get("A") and (p.get("details") or {}).get("n"):
        info["args"] = ["quad", str(int(run["constants"]["A"])), str(int(p["details"]["n"]))]
    elif m:
        info["args"] = ["roof", m.group(1), m.group(2)]
    else:
        return None, "The panel cannot rebuild this number from the run's record."
    e = catalog.proof_estimate(p["digits"])
    if e is None:
        return None, "No measured proof times in results/ecpp_time.json, so no estimate can be made."
    info.update(e)
    if e["verdict"] == "impractical":
        info["text"] = f"Not practical on this computer: a proof would take {e['time_text']}."
    return info, None


def start_proof(body):
    global current, proc
    info, err = proof_target(body)
    if err:
        return None, err
    if info.get("already") or info.get("verdict") == "impractical":
        return None, info["text"]
    with lock:
        if current is not None:
            return None, "Only one job at a time: wait until the run that is going has finished, or stop it."
        if info["verdict"] == "tick" and body.get("confirm_long") is not True:
            return None, f"This proof is estimated at {info['time_text']}. Tick the box that says you know this, then start it again."
        rid = new_id()
        cert = os.path.join(RUNS, f"proof_{info['run']}_{info['id']}.txt")
        args = [sys.executable, "-u", PROVER] + info["args"] + [cert]
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        kw = {"start_new_session": True} if not WIN else {}
        p = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             text=True, encoding="utf-8", errors="replace", env=env, **kw)
        run = {"id": rid, "method": "proof", "method_name": "Proof of a probable prime", "size": info["digits"],
               "size_label": f"{info['digits']:,} digits: {info['formula']}", "digits": info["digits"], "amount": None,
               "amount_kind": "none", "engine": "proof", "label": "proven", "status": "running",
               "started": time.strftime("%Y-%m-%d %H:%M:%S"), "ended": None, "t0": time.time(), "seconds": 0,
               "estimate_seconds": info["seconds"], "estimate_primes": 1, "estimate_text": info["time_text"],
               "primes_text": "", "start": 0, "start_text": f"prime {info['id']} of run {info['run']}", "batch": 0,
               "pid": p.pid, "command": ["python", "panel/prover.py"] + info["args"][:1] + ["(the number from the run's record)"],
               "proof_of": {k: info[k] for k in ("run", "id", "formula", "digits")}, "certificate": cert,
               "primes": [], "primes_listed": 0, "found_total": 0, "tests": 0, "series": [],
               "log": collections.deque(maxlen=2000), "phase": "Starting PARI", "progress": None,
               "used": {"text": f"Proving {info['formula']} ({info['digits']:,} digits), prime {info['id']} of run {info['run']}, "
                                "with PARI's primecert (ECPP) on one processor thread, as checks/ecpp_time.py does."}}
        current, proc = run, p
        write_json(os.path.join(RUNS, "active.json"), {"id": rid, "pid": p.pid})
        save_snapshot(run)
        threading.Thread(target=reader, args=(p, run), daemon=True).start()
    return {"id": rid}, None


def apply_proof(run):
    """After a proof job: mark the prime in its own run's record and primes file."""
    res, of = run.get("proof_result"), run.get("proof_of")
    if not res or not of:
        return
    path = os.path.join(RUNS, of["run"] + ".json")
    d = read_json(path)
    if not d:
        return
    verdict = res.get("verdict")
    new = ("proven" if verdict == "PROVEN" else "NOT PRIME (the first test was wrong)" if verdict == "NOT PRIME"
           else None)
    for p in d.get("primes", []):
        if p.get("id") == of["id"] and new:
            p["label"] = new
            p.setdefault("details", {}).update(
                proof="PARI primecert (ECPP)" if verdict == "PROVEN" else "PARI", proof_seconds=round(res.get("seconds", 0), 1),
                certificate=res.get("certificate"), proof_job=run["id"], evidence=res.get("evidence"))
    write_json(path, d)
    f = (d.get("file") or {}).get("path")
    if f and os.path.isfile(f) and new:
        form = of["formula"].replace("²", "^2").replace("−", "-").replace("·", "*")
        if of["formula"].startswith("n²"):                   # 2D lines read "n^2 + n + A, n = 123"
            n = next((p["details"].get("n") for p in d["primes"] if p["id"] == of["id"]), "")
            form = f"n^2 + n + A, n = {n}"
        if os.path.getsize(f) <= 50 * 10 ** 6:               # small files: change the label on the prime's own line
            with open(f, encoding="utf-8") as fh:
                lines = fh.read().split("\n")
            for i, ln in enumerate(lines):
                parts = ln.split("\t")
                if len(parts) >= 3 and parts[0] == form:
                    parts[2] = new
                    lines[i] = "\t".join(parts)
                    break
            with open(f, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("\n".join(lines))
        with open(f, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(f"# {form}: {new} by PARI primecert in {res.get('seconds', 0):.1f} s"
                     + (f"; certificate {res.get('certificate')}" if res.get("certificate") else "") + "\n")


def stop_run():
    with lock:
        run, p = current, proc
        if run is None:
            orphan = read_json(os.path.join(RUNS, "active.json"))
            if orphan and pid_alive(orphan.get("pid")):
                kill_tree(orphan["pid"])
                return {"stopped": orphan["id"]}, None
            return None, "Nothing is running."
        run["stop_requested"] = True
        run["phase"] = "Stopping"
    kill_tree(p.pid)
    try:
        p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        return None, "The run did not stop within 30 seconds. Try again."
    for _ in range(50):
        with lock:
            if current is not run:
                break
        time.sleep(0.1)
    return {"stopped": run["id"]}, None


def status():
    with lock:
        run = current
        if run is None:
            orphan = read_json(os.path.join(RUNS, "active.json"))
            if orphan and pid_alive(orphan.get("pid")):
                return {"running": False, "orphan": orphan,
                        "message": "A run started by an earlier panel is still going, but this panel cannot show it. "
                                   "Use Stop to end it before starting another."}
            return {"running": False}
        el = time.time() - run["t0"]
        f = fraction(run)
        busy = time.time() - run["t_ready"] if run.get("t_ready") else el
        if f > 0.005 and busy > 5:
            left = busy * (1 - f) / f                          # from the live speed
        elif run.get("estimate_seconds") is not None:
            left = max(0.0, run["estimate_seconds"] - el)
        else:
            left = None                                        # untested size: still measuring
        d = {k: v for k, v in run.items() if k not in ("log", "t0", "primes", "series")}
        d.update({"elapsed": round(el, 1), "fraction": round(f, 4), "left": None if left is None else round(left, 1),
                  "primes": run["primes"][-300:], "series": run["series"][-600:], "log": list(run["log"])[-200:],
                  "tests_live": live_tests(run)})
        return {"running": True, "run": d}


def methods_payload():
    g = gpu()
    out = []
    for m, (name, label, text) in catalog.METHOD_TEXT.items():
        sizes = catalog.method_sizes(m, gpu_ok=g.get("found", False))
        cont = read_json(CONTINUE, {})
        for s in sizes:
            if s["engine"] in ("spiral", "proven_big"):
                st, left = start_point(m, s)
                s["left"] = left
        si = dict(catalog.SIZE_INPUT[m])
        if m == "wheel":
            si.update(min=catalog.WHEEL_MIN, max=catalog.WHEEL_MAX)
        elif m == "spiral":
            si.update(min=catalog.spiral_band(16)[0], max=catalog.spiral_band(catalog.SPIRAL_LS[-1])[1])
        elif m == "two_d":
            si.update(min=20, max=catalog.LIMIT_2D)
        elif m in ("step", "step2"):
            si.update(min=catalog.STEP_MIN_DIGITS, max=None)
        elif m in ("wide", "space"):
            si.update(min=catalog.GRID_MIN_DIGITS, max=catalog.grid_max_digits(m))
        elif m == "roof_slot":
            si.update(min=catalog.ROOF_SLOT_MIN_DIGITS,
                      max=catalog.digits_pow2(2 * (catalog.roof_slot_mmax(catalog.ROOF_SLOT_LS[-1]) - catalog.ROOF_SLOT_ROOM)))
        elif m == "standard":
            si.update(min=catalog.STANDARD_MIN_DIGITS, max=None)
        else:
            si.update(min=78, max=None)                        # no upper limit but the card's memory
        out.append({"id": m, "name": name, "label": label, "text": text, "sizes": sizes, "size_input": si,
                    "continue": {k.split(":")[1]: v for k, v in cont.items() if k.startswith(m + ":")},
                    "devices": catalog.devices(m, g.get("found", False))})
    return out


def system_payload():
    g = gpu()
    sc = scale()
    notes = []
    if not g.get("found"):
        notes.append("No NVIDIA graphics card was found (nvidia-smi did not answer). Choose 'Run on: processor': most methods "
                     "can run there, more slowly. The ones that need the card are switched off.")
    elif sc < 0.95:
        notes.append(f"This card has {g['memory_mb'] / 1024:.1f} GB of memory. The large batches were tuned for 12 GB, "
                     f"so they are made smaller in proportion ({sc:.0%} of the usual size). Runs will be slower than the estimates.")
    if g.get("found") and g.get("load", 0) > 30 and current is None:
        notes.append(f"The graphics card is already {g['load']}% busy with something else. A run now would be slower "
                     "than the estimate.")
    return {"gpu": g, "notice": NOTICE, "notes": notes, "scale": round(sc, 3), "app": APP,
            "cpu_threads": catalog.CPU_THREADS, "prst": catalog.prst_ok()}


# ------------------------------------------------------------------ HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "PrimePanel/1"

    def log_message(self, fmt, *args):             # keep the console quiet
        pass

    def send(self, code, data, ctype="application/json; charset=utf-8"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def error(self, code, text):
        self.send(code, dict(text, ok=False) if isinstance(text, dict) else {"ok": False, "error": text})

    def local_only(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            self.error(403, "This panel only answers on 127.0.0.1.")
            return False
        return True

    def do_GET(self):
        if not self.local_only():
            return
        path = self.path.split("?")[0]
        try:
            if path in ("/", "/index.html"):
                with open(PAGE, "rb") as fh:
                    self.send(200, fh.read(), "text/html; charset=utf-8")
            elif path == "/api/ping":
                self.send(200, {"ok": True, "app": APP})
            elif path == "/api/system":
                self.send(200, dict(system_payload(), ok=True))
            elif path == "/api/methods":
                self.send(200, {"ok": True, "methods": methods_payload()})
            elif path == "/api/status":
                self.send(200, dict(status(), ok=True))
            elif path == "/api/runs":
                self.send(200, {"ok": True, "runs": list_runs()})
            elif path.startswith("/api/file/"):
                rid = path[len("/api/file/"):]
                fpath = primes_path(rid) if RUN_ID.match(rid) else None
                if not fpath or not os.path.isfile(fpath):
                    return self.error(404, "This run has no primes file.")
                size = os.path.getsize(fpath)
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(size))
                how = "inline" if size <= 20 * 10 ** 6 else "attachment"      # big files are saved, not shown
                self.send_header("Content-Disposition", f'{how}; filename="{os.path.basename(fpath)}"')
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                with open(fpath, "rb") as fh:
                    shutil.copyfileobj(fh, self.wfile, 1 << 20)
            elif path.startswith("/api/runs/"):
                rid = path[len("/api/runs/"):]
                d = read_json(os.path.join(RUNS, rid + ".json")) if RUN_ID.match(rid) else None
                if d is None:
                    self.error(404, "There is no run with that name.")
                else:
                    self.send(200, {"ok": True, "run": d})
            elif path.startswith("/api/"):
                self.error(404, "Unknown address.")
            else:
                self.error(404, "Not found.")
        except Exception as e:                      # never send a page of Python errors
            self.error(500, f"Something went wrong inside the panel: {type(e).__name__}.")

    def do_POST(self):
        if not self.local_only():
            return
        path = self.path.split("?")[0]
        origin = self.headers.get("Origin")
        if origin and not re.match(r"^http://(127\.0\.0\.1|localhost)(:\d+)?$", origin):
            return self.error(403, "Requests from other web pages are refused.")
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self.error(415, "Send the request as JSON (Content-Type: application/json).")
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > 10000:
            return self.error(400, "The request is too large.")
        raw = self.rfile.read(n) if n else b""
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except (ValueError, UnicodeDecodeError):
            return self.error(400, "The request was not valid JSON.")
        if not isinstance(body, dict):
            return self.error(400, "The request must be a JSON object.")
        try:
            if path == "/api/estimate":
                est, err = build_estimate(body)
                self.send(200, {"ok": True, "estimate": est}) if not err else self.error(400, err)
            elif path == "/api/start":
                res, err = start_run(body)
                self.send(200, dict(res, ok=True)) if not err else self.error(400, err)
            elif path == "/api/stop":
                res, err = stop_run()
                self.send(200, dict(res, ok=True)) if not err else self.error(400, err)
            elif path == "/api/proof-info":
                info, err = proof_target(body)
                if err:
                    return self.error(400, err)
                self.send(200, {"ok": True, "proof": {k: v for k, v in info.items() if k != "args"}})
            elif path == "/api/prove":
                res, err = start_proof(body)
                self.send(200, dict(res, ok=True)) if not err else self.error(400, err)
            elif path == "/api/open-folder":
                if not WIN:                                   # a fixed folder; nothing from the browser is used
                    return self.error(400, f"Open this folder yourself: {RUNS}")
                os.startfile(RUNS)
                self.send(200, {"ok": True, "folder": RUNS})
            else:
                self.error(404, "Unknown address.")
        except Exception as e:
            self.error(500, f"Something went wrong inside the panel: {type(e).__name__}.")

    def do_PUT(self):
        self.error(405, "Not allowed.")

    do_DELETE = do_PATCH = do_PUT


def ours(port):
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=2) as r:
            return json.loads(r.read().decode()).get("app") == APP
    except Exception:
        return False


def tidy_old_runs():
    """Runs left as 'running' by a panel that was closed are marked as interrupted (unless still going)."""
    active = read_json(os.path.join(RUNS, "active.json"))
    alive = active and pid_alive(active.get("pid"))
    for n in os.listdir(RUNS):
        if n.startswith("run_") and n.endswith(".json"):
            d = read_json(os.path.join(RUNS, n))
            if d and d.get("status") == "running" and not (alive and d["id"] == active.get("id")):
                d["status"] = "interrupted"
                d["phase"] = "The panel was closed while this run was going."
                save_run(d)
    if active and not alive:
        os.remove(os.path.join(RUNS, "active.json"))


def main():
    global RUNS, WORK, CONTINUE
    argv = sys.argv[1:]
    ports, separate = PORTS, False
    if "--port" in argv:                                       # for testing beside a panel that is already running
        ports, separate = [int(argv[argv.index("--port") + 1])], True
    if "--runs" in argv:                                       # keep this server's runs in another folder
        RUNS = os.path.abspath(argv[argv.index("--runs") + 1])
        WORK, CONTINUE = os.path.join(RUNS, "work"), os.path.join(RUNS, "continue.json")
    os.makedirs(WORK, exist_ok=True)
    open_browser = "--no-browser" not in argv
    for port in ports:
        if not separate and ours(port):
            print(f"The control panel is already running at http://127.0.0.1:{port}/")
            if open_browser:
                webbrowser.open(f"http://127.0.0.1:{port}/")
            return
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        print(f"No free port among {ports[0]} to {ports[-1]}. Close whatever is using them and try again.")
        sys.exit(1)
    httpd.daemon_threads = True
    tidy_old_runs()
    load_list_info()
    url = f"http://127.0.0.1:{port}/"
    print(f"Prime control panel: {url}")
    print("Keep this window open while you use the panel. Closing it also ends a run in progress.")
    if open_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
