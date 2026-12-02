# The control panel

A page in your browser for starting the prime hunts, watching them run and seeing the primes they find. It runs on this computer only and needs no internet connection.

## Starting it

Double-click **`Start control panel.bat`** in the project folder. A black window opens and the page opens in your browser at `http://127.0.0.1:8765/` (if that port is busy it uses the next free one, up to 8775, and the window says which).

- Keep the black window open while you use the panel. **Closing it also ends a run in progress.**
- Closing the browser does not stop anything. Open the page again (double-click the .bat again, or go to the address) and it shows the run that is going.
- Double-clicking the .bat when the panel is already running just opens the page again; it never starts a second panel.

From a terminal: `python panel/server.py` (add `--no-browser` to start it without opening the browser).

## The page, from top to bottom

**The graphics card line** shows the card's name, memory and how busy it is. Under it, always: *Tested only on an RTX 4070 (12 GB). Other NVIDIA cards should work but are untested.* If the card has less than 12 GB the page says so: the large batches are made smaller in proportion (for example 8,192 candidates become 4,096 on a 6 GB card), and runs will be slower than the estimates. With no NVIDIA card every method is switched off, because they all use the card.

**Choose a run**

- *Method.* Five are offered:
  - **2D formula**: n² + n + A, probable primes of exactly the number of digits you ask for, any number of digits from 20 to 300.
  - **Roof formula**: 2^b minus a small amount; probable primes. 78 to 1,002 digits in steps of about 9.6 digits, then 2,004, 5,010 and 10,019 digits, then 24,044 and 30,209 digits (these two in batches of 8,192 candidates, about 45 minutes each).
  - **Proven shape**: 2^b − n·2^a + 1; every prime it finds is proven. 78 to 309 digits in steps of about 9.6 digits, then 10,019 digits (batches of 4,096, a few minutes), 30,209 digits (batches of 8,192, about 50 minutes) and 101,108 digits (batches of 8,192, **about 10 hours each**).
  - **Spiral formula**: |z^L − i|² with z = a + bi; at L = 4,096 (about 24,000 digits) or L = 8,192 (about 46,000 digits). You choose how many candidates to test (64 to 8,192). Each prime found is then proven on the processor, which takes about 15 minutes (L = 4,096) or 35 minutes (L = 8,192), several at once.
  - **Prime maker**: counts every prime up to the number you choose (any number from 1,000 to 10¹³) and shows the largest five. This is the only method that takes "up to a number"; the others hunt primes of a chosen size.
- *Size.* Type the number of digits you want (for the prime maker, the "up to" number, written in full like 1000000000 or as 1e9). Straight underneath, the page says which size will really be used. The 2D formula uses exactly the number you type (20 to 300). The roof formula and the proven shape work in steps of about 9.6 digits up to 1,002 and 309 digits, and above that only at a few sizes, which are shown as buttons beside the box; the spiral formula has only two sizes. A size in between is moved to the nearest one the method can do ("This method works in steps: the nearest size it can do is 30,209 digits"). A size outside what the method can do is refused with its smallest and largest size, and Start stays off. The server checks and moves the size itself; it never takes the page's word for it.
- *How many.* For the quick methods, how many primes to find (the run stops when it has them). For the big sizes, how many batches. For the spiral formula, how many candidates.
- *Estimate.* How long the run should take and roughly how many primes to expect, worked out from the speeds measured earlier and stored in `results/*.json`. It is an estimate: finding primes is partly luck. If the same run was done before, the page also says how long it took then.
- *The tick box.* A run estimated at over an hour can only start once you tick "I know this will take about N hours".
- *Start the run.* Only one run at a time.

**This run** shows the method and size, what the program is doing now, and the *time line*: a bar that fills as time passes, a dashed line where the estimate ends, and an upright mark for each prime at the moment it was found (green for proven, amber for probable). Below it: how much is done, time so far, time left (roughly), numbers tested a second, and primes found. For the big sizes the "done" figure comes from the program's own lines ("…% of the squarings done"), which it prints every 15 seconds (every 60 seconds at 2,004 to 10,019 digits of the roof formula).

**Stop the run** sits next to Start the run and is always there: greyed out with "nothing is running" when idle, red while a run is going (also while it is starting up and while the processor is proving primes). It ends the run and every process it started, and nothing else. Everything found before the stop is kept: the primes stay in the table, in the run's file and in the list of past runs (marked "stopped"), and one sentence says what will be done again next time:
- 2D formula and proven shape up to 309 digits: the next run carries on after the numbers already tested.
- Roof formula up to 1,002 digits: the next run uses a new constant A.
- Roof formula at 2,004 to 10,019 digits: the batch of 2,048 being tested is tested again.
- 24,044 digits and up: the batch carries on from its last save (every 5 minutes).
- Proven shape at 10,019 digits: that batch (4,096 candidates, about 3 minutes) is started again.
- Spiral formula: the candidates are tested again if the stop came on the graphics card; if it came during the proofs, the primes stay listed as not checked.
- Prime maker: nothing is saved; it starts again.

**Primes found in this run**: each prime by its formula (never written out in full when it is long), its number of digits, and its kind exactly as the program reports it: *proven*, *probable*, *checking* (found by the graphics card, being confirmed on the processor), *not confirmed*, or *not checked (run ended first)*.

**Graphs**: primes found over time, and speed over time (numbers tested a second).

**What the program is printing**: the raw output, for when something goes wrong.

**Past runs**: every panel run, newest first. Click one to see its primes and graphs.

## Where things are kept

- `results/panel/run_DATE_TIME.json`: one file per run: what was asked, the estimate, the times, every prime with its formula and kind, the progress and speed over time, and the last 300 lines the program printed.
- `results/panel/continue.json`: where each method and size stopped, so that the next panel run at the same size goes on from there instead of finding the same primes again. The first panel run at each size starts where the program itself starts, so it may find primes that are already known (for example the ten 10,019-digit proven primes of round 23). The spiral formula starts after the first 8,192 candidates of its list, which were tested in rounds 30 to 32. The roof formula up to 1,002 digits uses a new constant A for each run instead.
- `results/panel/work/`: the saved state of a stopped batch (24,044 digits and up).

The panel never changes any other file in `results/`. It calls the programs' own classes (the same ones their `find` and `hunt` commands use) from `panel/worker.py`, because those commands write their results to fixed files in `results/`. The first time any roof run is made on a computer, `gpu/gpu_deep.py` builds its list of the primes up to a billion (`results/primes_to_1000000000.npy`, 200 MB) as it always does.

## What it does not do

- It does not offer the woven formula. There is no command that produces primes from the best woven formula (only `gpu_factory.py bench-woven`, a timing that writes a fixed results file, and `gpu_woven.py`, which searches for constants, not primes), so it is left out rather than invented here.
- It does not run the checks and tests (`selftest`, `bench`, `rate`), prepare the candidate lists (`gpu_trillion.py run`, `gpu_spiral.py sieve`, `gpu_roof_ntt.py prepare`) or prove roof primes with ECPP. Use the commands in the main README for those.
- It does not run two things at once, and it cannot be reached from another computer.
- It does not install or download anything, and the page loads nothing from the internet.
- It cannot show the progress of a run started by an earlier panel window (one closed while a run kept going); it says so and offers to stop it.

## For programmers

`server.py` (standard library only) serves `index.html` and a small JSON interface: `GET /api/system`, `/api/methods`, `/api/status`, `/api/runs`, `/api/runs/ID`; `POST /api/estimate`, `/api/start` (`{"method", "size", "amount", "confirm_long"}`), `/api/stop`. It answers on 127.0.0.1 only, refuses requests from other web pages, checks every value against the fixed list in `catalog.py`, and starts `worker.py` with a fixed argument list (no shell). Stop uses `taskkill /PID <run> /T /F` on the run's own process only.
