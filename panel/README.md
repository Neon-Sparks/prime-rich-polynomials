# The control panel

A page in your browser for starting the prime hunts, watching them run and seeing the primes they find. It runs on this computer only and needs no internet connection.

## Starting it

Double-click **`Start control panel.bat`** in the project folder. A black window opens and the page opens in your browser at `http://127.0.0.1:8765/` (if that port is busy it uses the next free one, up to 8775, and the window says which).

- Keep the black window open while you use the panel. **Closing it also ends a run in progress.**
- Closing the browser does not stop anything. Open the page again (double-click the .bat again, or go to the address) and it shows the run that is going.
- Double-clicking the .bat when the panel is already running just opens the page again; it never starts a second panel.

From a terminal: `python panel/server.py` (add `--no-browser` to start it without opening the browser).

## The page, from top to bottom

**The graphics card line** shows the card's name, memory and how busy it is. Under it, always: *Tested only on an RTX 4070 (12 GB). Other NVIDIA cards should work but are untested.* If the card has less than 12 GB the page says so: the large batches are made smaller in proportion (for example 8,192 candidates become 4,096 on a 6 GB card), and runs will be slower than the estimates. With no NVIDIA card the page starts on "Run on: processor" (see below); the methods that need the card are switched off.

**Run on** (graphics card or processor) is the first choice under "Choose a run". See "Run on: graphics card or processor" below.

**Choose a run**

- *Method.* Eleven are offered: the ones below, the step-changing spiral, three newer ones (spiral formula, any size; space spiral; step-changing spiral, faster arithmetic), and two added on 2 December 2026 (proven shape, squared like a spiral; standard numbers with the established program PRST), each described in its own section further down:
  - **2D formula**: n² + n + A, probable primes of exactly the number of digits you ask for, any number of digits from 20 to 327 (the program's own limit).
  - **Roof formula**: 2^b minus a small amount; probable primes. Any size from 78 digits up, in steps of about 9.6 digits. Timed sizes: 78 to 1,002 digits, 2,004, 5,010, 10,019, then 24,044 and 30,209 digits (these two in batches of 8,192 candidates, about 45 minutes each).
  - **Proven shape**: 2^b − n·2^a + 1; every prime it finds is proven. Any size from 78 digits up. Timed sizes: 78 to 309 digits, 10,019 digits (batches of 4,096, a few minutes), 30,209 digits (batches of 8,192, about 50 minutes) and 101,108 digits (batches of 8,192, **about 10 hours each**).
  - **Spiral formula**: |z^L − i|² with z = a + bi, L a power of two; timed at L = 4,096 (about 24,000 digits) and L = 8,192 (about 45,000 digits). You choose how many candidates to test. Each prime found is then proven on the processor, which takes about 15 minutes (L = 4,096) or 35 minutes (L = 8,192), several at once.
  - **Prime maker**: counts every prime up to the number you choose (any number from 10 to 10¹⁸) and shows the largest five. This is the only method that takes "up to a number"; the others hunt primes of a chosen size.
- *Size.* Type the number of digits you want (for the prime maker, the "up to" number, written in full like 1000000000 or as 1e9). Straight underneath, the page says which size will really be used. The 2D formula uses exactly the number you type. The roof formula and the proven shape work in steps of about 9.6 digits; the spiral formula in powers of two of L. A size in between is moved to the nearest one the method can do ("This method works in steps: the nearest size it can do is 30,209 digits"). Timed sizes are shown as buttons beside the box. The server checks and moves the size itself; it never takes the page's word for it. See "No fixed limits" below.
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
- Spiral formula, any size, and space spiral: the batch being tested on the card is tested again; finished batches are not. A stop during the checks or proofs leaves those primes listed as not checked.
- Step-changing spiral (both kinds): the next run goes on after the last candidate tested.
- Prime maker: nothing is saved; it starts again.

**Big numbers** are written the same way everywhere on the page: below a million exactly (987,654), from a million up with three figures and a word (1.78 million, 27.8 billion, 10 trillion). Point at one to see the exact value; the run's record keeps exact values. Where exactness is the point, the prime maker shows its count once in full: "Exact count: 346,065,536,839 (matches the known count)".

**What the run used**: the box says, in plain words, the formula with its real values: for the 2D formula A and the range of n; for the roof formula b, A and the range of n; for the proven shape b, a and the range of m (n = 3m); for the spiral formula L and which part of the candidate list; for the prime maker the limit and what is kept. A long constant (such as the 2D formula's A) is shown in a box with a Copy button; above 120 digits only its first and last digits are shown, but Copy still copies all of it.

**The primes file**: every run that finds primes writes `results/panel/primes_<run id>.txt`, written as the run goes (so a stopped run keeps what it had). The page shows its full path, how many lines and how big, an "Open the folder" button and a link to view or download it; past runs link to theirs.
- Formula methods: one line per prime: the formula with its numbers, the number of digits, and probable or proven, separated by tabs; lines starting with # say what the columns are and give the constants. *Keep*: the number of primes asked for, or every prime the run finds (a step often finds far more than asked: one 100-digit 2D run found 196,177 when 10 were asked). *Also write each number out in full*: on by default up to 1,000 digits; above that it is off, with a note of how much each number adds.
- Prime maker: plain digits, one prime per line, and *What to keep*: only the count; the largest N primes below the limit (default 1,000, at most 10 million; written when the count finishes); or every prime from a starting value up to the limit (written as it goes). The estimate says roughly how many lines and how big the file will be. One run never writes more than 2 GB (or more than the free disk space); above 200 MB a tick box is needed, as for long runs. The count always covers the whole range.

**Try to prove it**: click a prime in the table (in this run or a past one). For a probable prime the panel explains what a proof is, how it is done (PARI's general prover, `primecert`, an elliptic-curve proof, as `checks/ecpp_time.py` does), and how long it should take here, worked out from the proofs timed in round 25 (`results/ecpp_time.json`: the time grows like digits^3.9; off by a factor of two or three either way). Up to an hour: a "Prove it" button. An hour to a day: the button and a tick box. More than a day: no button, only "Not practical on this computer: a proof would take about 10 days" (10,019 digits). Primes of the proven shape, the spiral formula (once its own proof is done) and the prime maker are already certain, and it says so. A proof is a job like a run: only one job at a time, Stop ends it, and PARI gives no progress, so the page shows time passed against the estimate, not a percentage. When it succeeds the prime becomes *proven* in the table, the run's record and the primes file, and the certificate is saved as `results/panel/proof_<run id>_<number>.txt`. If PARI finds the number is not prime, the page says so in red and the evidence is kept with the prime. The page sends only the run and the prime's number; the server rebuilds the number from its own record.

**Primes found in this run**: each prime by its formula (never written out in full when it is long), its number of digits, and its kind exactly as the program reports it: *proven*, *probable*, *checking* (found by the graphics card, being confirmed on the processor), *not confirmed*, or *not checked (run ended first)*.

**Graphs**: primes found over time, and speed over time (numbers tested a second).

**What the program is printing**: the raw output, for when something goes wrong.

**Past runs**: every panel run, newest first. Click one to see its primes and graphs.

## The step-changing spiral

N(z, m) = |z·(z+1)·(z+2)···(z+m−1) − i|², with z = a + bi a grid point (b ≥ 1) and m steps (at least 8). Every prime it finds is proven, at any size (`formulas/step_proof.py`). It is slower per test than the spiral formula because it needs general-purpose arithmetic (`gpu/gpu_step.py`).

- *Size*: type the digits; the panel picks the fewest steps m whose smallest candidate (z = i) has at least that many digits, and shows m and the real digit range. It starts at about 300 digits; above that the only limits are the card's memory and the exact transform (about 180 million digits).
- *How many*: proven primes to find (default 1).
- *Candidates*: columns a0 to a0 + min(400, m) − 1, rows 1 to 40. When a block is used up the run sieves the next block of columns.
- *Phases*: (1) the sieve on the card (primes 1 mod 4 up to 10 million below 5,000 digits, 100 million above); (2) the test: on the card from 2,000 digits (with progress lines and tests a second), with GMP on the processor below that, where the card is not worth starting; (3) each find is confirmed with GMP and PARI's BPSW and proven with `step_proof.prove` on up to 8 processor threads. The proof gives no progress of its own, so the page shows the time against an estimate from the measured proofs (3,000 digits: 7 s on 8 threads; 8,400 digits: 111 s); a busy processor makes it slower.
- A find whose proof does not finish ("not proven", "too small") is listed as "probable (proof did not finish)", never as proven. A failed confirmation or a proof that finds a factor stops the run in red.
- Timed sizes: 1,500 steps (about 8,200 digits) and 3,300 steps (about 20,300 digits). Every other size is untested: no estimate at first, the speed is measured live.
- Stop works in every phase and keeps what was proven; the next run at the size starts again at the batch that was cut off.

## Spiral formula, any size

The same numbers as the spiral formula, |z^L − i|² with z = a + bi, but tested with roomier arithmetic (`gpu/gpu_spiral_wide.py`, round 43): each digit is carried in two words instead of one, so z can be much larger. That means any number of digits, not only the fixed bands of the spiral formula, and an endless supply of candidates. Every prime it finds is proven by the same curve proof (`formulas/spiral_proof.py`).

- *Size*: type the digits (300 or more). The panel picks L, a power of two: the smallest one for which the grid points needed (a² + b² about 10^(digits / L)) still fit the program's arithmetic (a² + b² up to 2^59 / L, with a quarter to spare). A smaller L with fuller numbers is faster. The page says which L it chose, for example "Uses 3,000 digits with L = 256".
- *How many*: how many candidates to test (default 1,024). Up to 8,192 go to the card at once; more go in several batches, and the batch is made smaller if the card's memory is short.
- *Candidates*: a patch of the grid 400 columns by 120 rows, starting near the needed size, sieved on the card (the primes 1 mod 4L below 4 billion; below 100 million when L is under 256, where listing those primes takes long). When a patch is used up, the next one to the right is sieved. The next run at the same size carries on where the last one stopped.
- *Phases*: listing the sieve primes, the sieve, the test on the card (with "% of the squarings done"), then each find is checked with GMP and PARI's BPSW and proven on the processor, several at once.
- Timed sizes: 24,662 digits (L = 2,048, 8.0 tests a second) and 35,072 digits (L = 4,096, 3.2 tests a second). Every other size is untested: no estimate at first, every prime re-checked with GMP, and the measured speed is saved. At 3,000 digits a batch of 1,000 takes under half a minute and found 5 proven primes in the panel's test run.

## Space spiral

|z^L − i·w^L|², with w = c + di a grid point and z = 3w + 1 (`gpu/gpu_space.py`, round 46). **Its primes are probable primes: no proof is known for this shape.** The page, the table, the primes file and the end of the run all say so.

- *Size*, *how many* and *candidates*: as for the spiral formula, any size (the room here is a bit smaller: up to 2^58 / L).
- *Checks*: each candidate the card passes is checked again on the processor with GMP's Fermat test to base 3 and PARI's BPSW; only then is it listed as probable. The card can also flag a candidate whose carry did not settle; that is not a verdict, so it is re-tested with GMP and kept only if GMP passes it.
- Timed size: 35,222 digits (L = 4,096, 3.2 tests a second). Other sizes are untested.
- Clicking one of its primes says that no proof is known for the shape; the panel does not offer a proof for it.

## Step-changing spiral, faster arithmetic

The same numbers, the same sieve, the same checks and the same proof as the step-changing spiral; only the test on the card is different. It uses `gpu/gpu_step2.py` (round 45: Montgomery's method with McLaughlin's moduli), which needs shorter transforms and is about 1.5 times as fast (10.6 against 7.0 tests a second at about 8,200 digits; 1.9 against 1.3 at about 20,300). The original step-changing spiral is still offered as it was.

- If a carry does not settle on the card for some candidate, that candidate is re-tested with GMP on the processor. A number that shares a factor with the method's modulus gets the program's own verdict. The program's log line says how many of each there were.
- Below 2,000 digits the candidates are tested on the processor with GMP, exactly as in the step-changing spiral.
- Timed sizes: 1,500 steps and 3,300 steps. At 600 steps (about 2,800 to 3,400 digits) the panel's test run found and proved one prime in about half a minute.

## Proven shape, squared like a spiral

Numbers N = 2^(2m) − k·2^m + 1 with k a multiple of 3 between −509 and 509 (174 values of k), from `gpu/gpu_roof_slot.py` (round 51). The card squares them the way it squares the spiral formula, about twice as fast as the proven shape's own program at the same size. It sits beside the proven shape; the proven shape is still offered as it was. **Graphics card only.**

- *Size*: 6,000 to about 394,000 digits. The panel picks the exponent m from the digits, and the shortest length L that carries it exactly, among the powers of two from 1,024 to 32,768 and five times a power of two from 1,280 to 20,480 (for example 5,120 for about 60,000 digits); the largest size is about 394,000 digits (the largest exponent each L carries exactly is `RoofSlot.mmax`: 45,056, 86,016 and 172,032).
- *How many*: batches of 8,192 candidates. Each batch gets one window of exponents from m upward, as wide as needed for its survivors to fill the batch (as `batch_window` does, wider for a deeper sieve). The window is sieved on the card to a billion and then carried on with `RoofSlot.deepen`, every strike checked on the processor: to 10^10 below 15,000 digits, 10^11 from there to 60,000, 10^12 above (making those primes takes about 3, 31 and 302 seconds a batch; worth +19% primes an hour at 26,500 digits and +31% at 101,000). The survivors are taken in order of m, sorted by multiplier, tested on the card (Proth's test with base 3), and every pass is confirmed with GMP on the processor. A candidate the card flags is decided by GMP. The next run carries on after the last batch finished (start point m × 1000 + position among that exponent's survivors). The estimate and the run's description say the depth and the sieve seconds.
- *Both at once* (a third "Run on" choice, offered only for this method and only where PRST is installed): while the card tests these numbers, the processor runs PRST on standard numbers k·2^n + 1 of the same digits, one copy per thread except one (the last thread feeds the card). Primes from both are listed in the one run: the card's as "proven", PRST's as "proven (PRST, Proth's theorem)", each marked with where it was found. The run ends when the card's batches end; PRST is stopped then and its finished tests are kept (PRST's start point is shared with the Standard numbers method). Stop stops both. Measured at 101,108 digits: the two together give 1.91 times the better one alone, and neither slows the other.
- Panel test runs, 2 December 2026, about 8,000 digits (L = 1,024, sieved to 10^10 in 3 s): card only, one batch: 11 proven primes in 165 s; both at once (6 PRST copies), one batch: 18 from the card and 9 from PRST in 196 s; both at once stopped after 60 s: 2 PRST primes kept, nothing left running.
- Every prime is proven: N − 1 = 2^m (2^m − k), and 3 is not a square modulo N because 3 divides k.
- Timed sizes (round 51, 8,192 at once): 26,551 digits (L = 2,048, 7.0 tests a second, about 20 minutes a batch) and 101,108 digits (L = 8,192, 0.40 a second, about 5.7 hours a batch). Other sizes are untested. The sieve before each batch is not timed yet and is not in the estimate.

## Standard numbers (established program)

Ordinary Proth numbers k·2^n + 1 with odd k from 9,001 upward, the kind established software is built for; n is chosen from the digits asked for. The panel sieves k on the processor with the primes up to a million and gives the survivors to **PRST 14.0** (`downloads/prst/PRST.exe`), one copy per processor thread with one thread each (its fastest arrangement at these sizes), in batch mode (`PRST.exe -batch batch.txt -t 1`, each copy in its own folder under `results/panel/work/`). Each prime PRST reports is proven by Proth's theorem; the panel checks it again with GMP (Proth's test with a base whose Jacobi symbol is −1). Finds are labelled "proven (PRST, Proth's theorem)". This is the yardstick our own methods are compared with.

- Always runs on the processor, whichever "Run on" is chosen.
- PRST is not part of the public release. Where `downloads/prst/PRST.exe` is missing, the method is shown as not available, with the reason.
- Estimates come only from PRST's speeds measured on this computer (rounds 50 and 51: about 50 tests a second at 10,019 digits, 8 at 26,551, 5.5 at 30,209, 0.37 at 101,108 with twelve copies; 6-copy and one-thread timings too). Between measured sizes the speed is read off the line between them; outside 10,019 to 101,108 digits there is no estimate until the panel has measured one.
- Test run (2 December 2026, 3,000 digits, 6 copies): 3 proven primes in about 6 and 10 seconds.

## Run on: graphics card or processor

The first choice under "Choose a run". **Graphics card** is how the panel always worked. **Processor** runs our methods without the card, so the panel can find primes on a computer with no NVIDIA card. It is much slower, and the estimate and its notes say so. A box sets how many processor threads to use (1 to all of them; default all).

| Method | On the processor |
|---|---|
| 2D formula | Same A as the card; n sieved with the primes up to a million; GMP Fermat test to base 2; PARI BPSW on each listed prime. |
| Roof formula | Its own constant A (the numbers differ from a card run, their size does not); sieved to a million; GMP Fermat to base 3; PARI BPSW on each find. |
| Proven shape | m sieved to a million (or the list sieved to 10 trillion where it exists); tested by PRST where installed, each find confirmed with GMP; without PRST, GMP's Proth test with base 3 (a proof for this shape). |
| Proven shape, squared like a spiral | No: graphics card only (its point is the card's squaring). Use the proven shape. |
| Spiral formula | Only where the prepared candidate list exists (L = 4,096 and 8,192, or lists the panel built); GMP Fermat to base 3, then PARI BPSW and the curve proof as after a card run. Building a new list needs the card. |
| Step-changing spiral (both) | No card sieve: every candidate of the block is trial-divided (primes below 20,000) and tested with GMP; confirmed and proven as on the card. The faster card arithmetic does not apply, so both entries do the same here. |
| Spiral formula, any size; space spiral | The same patches of the grid; each point trial-divided (primes below 100,000) and tested with GMP; then PARI BPSW, and for the wide spiral the curve proof. Space spiral primes stay probable. |
| Prime maker | A numpy sieve in slices of 100 million, one thread. |
| Standard numbers | Always the processor (PRST). |

- Estimates on the processor come only from speeds measured on this computer: PRST's for the standard numbers and for the proven shape at 10,019, 30,209 and 101,108 digits (PRST's one-thread speed on our shape, scaled by the gain measured for ordinary numbers). Everything else starts as "untested on the processor: no time estimate"; the panel measures the speed during the run and uses it next time (`speeds.json`, with the number of threads).
- Runs on the processor keep their own start points (`method@cpu:size` in `continue.json`), so they never mix with the card's.
- Test runs on 2 December 2026 (6 threads; card not used): proven shape, 2,996 digits: 2 proven primes in 11 s (PRST); spiral formula, any size, about 2,000 digits: 600 candidates, 4 proven primes in 10 s; step-changing spiral, about 1,500 digits: stopped after 15 s with 1 proven prime; 2D formula, 100 digits: 20 primes in 1 s; roof formula, 1,002 digits: 2 in 3 s; space spiral, 1,500 digits: 2 probable in 3 s; prime maker to 10⁹: 50,847,534 primes in 5 s (the known count); spiral formula, L = 4,096: 6 candidates in 50 s, none prime.

## No fixed limits

The panel lets you try any size the programs can run, so you can see how high this computer can reach. It refuses a size only for one of two real reasons, and then says exactly why:

- **The 2D formula's program stops at 327 digits.** Its arithmetic was written for numbers up to 1,088 bits. Above that, the page explains this and offers a button, "Use the roof formula at this size": the roof formula is the same n² + n + A pattern counted down from a power of two, which is what makes big sizes affordable.
- **The graphics card's memory.** For each run the panel works out roughly how much card memory it needs from the size and the batch, and compares that with the card's free memory (from nvidia-smi). If it does not fit, the batch is halved until it does, and the page says so. If even a small batch does not fit, the size is refused with the numbers ("needs about 14 GB on the graphics card; the card has 11 GB free"). The prime maker's arithmetic stops at 10¹⁸ (its stored primes reach 10⁹, the square root of 10¹⁸).

Everything else is allowed:
- Roof formula: any size from 78 digits up (the small program to 1,002 digits, then Karatsuba to about 19,000 digits, then the transform program).
- Proven shape: any size from 78 digits up. Where no candidate list sieved to 10 trillion exists (it exists only at 10,019, 30,209 and 101,108 digits), the program's own sieve to a billion is used and the page says that this sieve is shallower, so fewer candidates are primes.
- Spiral formula: any power of two L from 16 up; the typed digits are moved to the nearest L. If no candidate list exists for that L, the run first builds one (the program's own sieve, shown as "Stage 1") and keeps it in `results/panel/work/spiral_sieved_L.npz`.
- Prime maker: any number up to 10¹⁸; known counts are stored up to 10¹⁶, and above that the page says that none is stored.
- Amounts (how many primes, batches or candidates) and the primes file have no fixed caps either. The file needs a tick above 200 MB, and is refused only if it would not fit on the disk.

**Tested and untested sizes.** A tested size is one whose speed was measured in the project (the sizes in the round results); it shows a time estimate as before. Any other size is labelled "Untested size: no time estimate". Starting it needs a tick, "This size is untested and may take very long; I can stop it at any time". The panel measures the speed as the run goes and shows the time left from the live speed. At the end it saves the measured speed in `results/panel/speeds.json`, and the next estimate at that size (or within 10% of its digits) uses it, labelled "Speed measured on this computer on <date>".

**The processor re-check at untested sizes.** Results at sizes nobody has checked are not taken on faith. Every listed prime is re-checked on the processor with GMP before it is listed (25 Miller-Rabin rounds up to 2,000 digits, a strong test to base 3 up to 20,000 digits, a Fermat test to base 3 above that) and marked "double-checked on the processor". In the first batch, a sample of 8 candidates the card called composite (2 above 20,000 digits, where each check takes minutes) is re-checked too, to catch a wrong "no". If any re-check disagrees, the run stops and says so in red. Tested sizes are not re-checked this way (the proven shape and spiral formula always confirm their primes on the processor anyway).

## Where things are kept

- `results/panel/run_DATE_TIME.json`: one file per run: what was asked, the estimate, the times, every prime with its formula and kind, the progress and speed over time, and the last 300 lines the program printed.
- `results/panel/continue.json`: where each method and size stopped, so that the next panel run at the same size goes on from there instead of finding the same primes again. The first panel run at each size starts where the program itself starts, so it may find primes that are already known (for example the ten 10,019-digit proven primes of round 23). The spiral formula starts after the first 8,192 candidates of its list, which were tested in rounds 30 to 32. The roof formula up to 1,002 digits uses a new constant A for each run instead.
- `results/panel/work/`: the saved state of a stopped batch (24,044 digits and up).
- `results/panel/primes_<run id>.txt`: the primes of each run; `results/panel/proof_<run id>_<number>.txt`: proof certificates.

The panel never changes any other file in `results/`. It calls the programs' own classes (the same ones their `find` and `hunt` commands use) from `panel/worker.py`, because those commands write their results to fixed files in `results/`. The first time any roof run is made on a computer, `gpu/gpu_deep.py` builds its list of the primes up to a billion (`results/primes_to_1000000000.npy`, 200 MB) as it always does.

## What it does not do

- It does not offer the woven formula. There is no command that produces primes from the best woven formula (only `gpu_factory.py bench-woven`, a timing that writes a fixed results file, and `gpu_woven.py`, which searches for constants, not primes), so it is left out rather than invented here.
- It does not run the checks and tests (`selftest`, `bench`, `rate`) or prepare the candidate lists (`gpu_trillion.py run`, `gpu_spiral.py sieve`, `gpu_roof_ntt.py prepare`). Use the commands in the main README for those.
- It does not run two things at once, and it cannot be reached from another computer.
- It does not install or download anything, and the page loads nothing from the internet.
- It cannot show the progress of a run started by an earlier panel window (one closed while a run kept going); it says so and offers to stop it.

## For programmers

`server.py` (standard library only) serves `index.html` and a small JSON interface: `GET /api/system`, `/api/methods`, `/api/status`, `/api/runs`, `/api/runs/ID`, `/api/file/ID` (the primes file); `POST /api/estimate`, `/api/start` (`{"method", "digits" or "up_to", "amount", "keep", "keep_n", "keep_from", "full", "confirm_long", "confirm_big"}`, plus `"device": "cpu"` and `"threads"` for the processor; leaving `device` out means the graphics card, exactly as before), `/api/stop`, `/api/proof-info` and `/api/prove` (`{"run", "id"}`), `/api/open-folder`. `prover.py` is the proof job. For testing beside a panel that is already running: `python panel/server.py --no-browser --port 8790 --runs SOME_FOLDER` keeps that server's runs in another folder. It answers on 127.0.0.1 only, refuses requests from other web pages, checks every value against the fixed list in `catalog.py`, and starts `worker.py` with a fixed argument list (no shell). Stop uses `taskkill /PID <run> /T /F` on the run's own process only.
