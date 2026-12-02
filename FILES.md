# Where the programs are

From 2 December 2026 the programs no longer sit loose in the top folder. They are sorted into four folders:

| Folder | What is in it |
|---|---|
| `formulas/` | The formulas themselves and the small experiments that found and measured them (run on the processor). |
| `gpu/` | The programs that run on the graphics card, mostly the large searches and the big-prime hunts. |
| `checks/` | Independent checks of the results: proofs, the density constants, timings against the processor. |
| `tools/` | Helpers that draw pictures, fill the results dashboard and build the public copy of the project. |

Everything else stays where it was: results in `results/`, the paper in `report/`, notes in `research/`.

**How to run a program.** Open a terminal in the project folder and put the folder name in front of the program's name. An old command such as `python gpu_spiral.py selftest` becomes `python gpu/gpu_spiral.py selftest`. The programs still read and write the same `results/` folder as before, and they work from any starting folder. The record of tests (`TESTS.md`) keeps the old commands as they were run on the day; this page, or `report/file_map.json`, gives the new place for each one.

**The small file `_paths.py`.** Each of the four folders, and `panel/`, has an identical copy. It lets the programs find each other across folders; it does no calculation.

## formulas/

| Program | What it does |
|---|---|
| `quadratics.py` | Test 2: prime-rich quadratics n^2 + n + A (Ulam spiral diagonals). |
| `families.py` | Round 5: the dimension ladder. One cyclic polynomial family per dimension, 2D to 6D. |
| `cubic3d.py` | Round 4: the "third dimension", prime-rich cyclic cubics (Shanks family). |
| `sixd.py` | Round 6, test 8: a 6D shape made by intersecting a 2D and a 3D shape. |
| `woven.py` | Round 10: the woven formula. |
| `woven2.py` | Round 10, pursuit: tightens the woven-formula numbers and improves the search cheaply. |
| `tuples.py` | Round 7: prime constellations (k-tuplets) with the two-sided graphics-card engine. |
| `primetool.py` | Prime-finding tool and speed benchmark (round 6, test 9). Other programs borrow its results folder setting. |
| `primewalk.py` | Round 6, test 10: the prime walk picture. |
| `riesel_plane.py` | Test 1: the Riesel plane, numbers k*2^n - 1. |
| `spiral_lab.py` | Round 27: the spiral formula on small numbers. |
| `neighbour_lab.py` | Round 29: the neighbour rule and the nine grids (the imaginary quadratic fields of class number one). |
| `spiral_proof.py` | Round 30 (test 39F): the curve proof for the spiral formula, with no search for the curve. |
| `space_spiral.py` | Round 33: the space spiral, N = abs(z^L − i·w^L)², on small numbers (tests 42A to 42D). |
| `space_spiral2.py` | Round 34: the space spiral's capped carry, its sieve and its variations (tests 43A to 43F); draws `fig_space_variations.png`. |
| `space_spiral3.py` | Round 36: thirteen ways of bending the space spiral (tests 45A to 45L); draws `fig_space_bending.png`. |
| `space_spiral_picture.py` | Draws the space spiral: two spirals rising through a stack of grids (`fig_space_spiral.png`). |
| `triangle_between.py` | Round 35: the spiral formula on the triangular grid with a factor 3 in L (tests 44A, 44B). |
| `step_spiral.py` | Round 37: neighbours, locked spirals and the step-changing spiral on small numbers (tests 46A to 46G); draws three figures. |
| `step_proof.py` | Round 38: the proof for the step-changing spiral, and the hunts for primes of 3,000 and 8,000 digits (tests 48A to 48C). |
| `pi_and_primes.py` | Round 40: pi from the primes, and the primes from Riemann's waves (tests 50A to 50C); draws `fig_pi_primes.png`. |
| `pattern_hunt.py` | Round 41: a fair score for any pattern among the survivors of a sieve (tests 51A to 51E); draws `fig_pattern_hunt.png`. |
| `wave_cost.py` | Round 42: what one of Riemann's waves is worth (tests 52A to 52C; the sums run on the graphics card); draws `fig_wave_cost.png`. |
| `triangle_transform.py` | Round 44: a transform for lengths 3 x 2^k on the triangular grid, through the field with P^3 elements; processor only (tests 54A to 54C). |
| `mclaughlin.py` | Round 45: Montgomery's method with B^n - 1 and B^n + 1 (McLaughlin's form) in ordinary Python; the reference for `gpu/gpu_step2.py` (test 55A). |
| `roof_slot.py` | Round 51: the proven roof squared like a spiral, in plain Python: the plain form and the scaled form (tests 61A and 61A′). The reference for `gpu/gpu_roof_slot.py`. |
| `space_proof.py` | Round 46: can the space spiral's primes be proven? A search over locks (56A) and a general proof of a small one (56B). |

## gpu/

| Program | What it does |
|---|---|
| `gpu_quadratics.py` | Graphics-card search for prime-rich quadratics n^2 + n + A. |
| `gpu_families.py` | Graphics-card search for prime-rich formulas in 3D, 4D and 5D (cyclic cubic, quartic, quintic families). |
| `gpu_factory.py` | Round 8: the 2D speed champion (formula plus sieve), with sieve and primality test on the graphics card. |
| `gpu_woven.py` | Round 11, test 16: graphics-card search for the last constant of a woven formula. |
| `gpu_mirror.py` | Round 11, test 17: the "imaginary mirror" method on the graphics card. |
| `gpu_under.py` | Round 12: the roof formula, N(n) = 2^b - (n^2 + n + A), on the graphics card. |
| `gpu_big.py` | Round 16, test 23: first step towards big primes, the roof formula at 2,004 to 10,019 digits. |
| `gpu_proven.py` | Round 16, test 24: the proven roof, N(m) = 2^b - 3m*2^a + 1, on the graphics card. |
| `gpu_deep.py` | Round 17, test 25: a deep sieve for the roof formula. |
| `gpu_kara.py` | Round 17, test 26: Karatsuba squaring for the roof formula at 2,000 digits and more. |
| `gpu_proven_big.py` | Rounds 20 and 21: proven primes of 10,000 digits and more. |
| `tune_proven.py` | Round 22, test 31: tuning the large-number program (`gpu_proven_big.py`). |
| `gpu_trillion.py` | Round 23: a sieve to a trillion for the large proven roof. |
| `gpu_ntt.py` | Round 24: squaring huge numbers with an exact transform (a number-theoretic transform), as one graphics-card routine. |
| `gpu_proven_ntt.py` | Round 24: the large proven roof with the transform squaring of `gpu_ntt.py`. |
| `gpu_roof_ntt.py` | Round 26: the roof formula itself, N(n) = 2^b - (n^2 + n + A), at 30,000 digits and more. |
| `gpu_wheel.py` | Round 28: a faster prime maker for the sieve beyond 10^9 (wheel and bit-packing). |
| `gpu_spiral.py` | Round 30: the spiral formula on the graphics card. |
| `gpu_spiral2.py` | Round 32: the spiral formula's arithmetic, tuned. Same mathematics as `gpu_spiral.py`, less traffic through memory. |
| `gpu_spiral_wide.py` | Round 43: the spiral formula with two transform words for each digit, so it reaches any size from about 15,000 digits up (tests 53A to 53E). |
| `gpu_step_sieve.py` | Round 39: a sieve for the step-changing spiral on the graphics card (tests 49A, 49B). |
| `gpu_step.py` | Round 39: general Montgomery arithmetic on the graphics card for the step-changing spiral, and its hunt (tests 49C to 49E). |
| `gpu_step2.py` | Round 45: the step-changing spiral's test with McLaughlin's arithmetic, seven short transforms a step (tests 55B to 55D). |
| `gpu_space.py` | Round 46: the space spiral on the graphics card in its locked form z = 3w + 1; probable primes only (tests 56C to 56G). |
| `gpu_duel.py` | Round 48: the proven roof with a plain counter against a quadratic multiplier (random and CRT-built constants), at nine sieve depths with all time counted (tests 58A to 58F); draws `fig_duel*.png`. |
| `gpu_roof_slot.py` | Rounds 51 and 52: the proven roof N = 2^(2m) − k·2^m + 1 squared like a spiral (weighted transform over the field of P² elements, no fold), lengths 2^a and 5 × 2^a, seven-pass build, sieve over exponents to 10^12, hunts, timings and pictures (tests 61B to 61L, 62A, 62D). |
| `gpu_mulrate.py` | Round 51: would 32-bit arithmetic pay? The multiplication alone and a whole transform, 31-bit prime against our 64-bit prime (tests 61J and 61M). |

## checks/

| Program | What it does |
|---|---|
| `certify.py` | Certifies the density constant C of n^2 + n + A (A > 0) through the class number. |
| `certify_woven.py` | Confirms a woven formula's richness through class numbers (round 15, test 21). |
| `check_big.py` | Round 16, an extra check on test 23: did the graphics card miss any primes at 5,010 and 10,019 digits? |
| `check_constant.py` | Independent check of a formula's density constant C in plain Python (no graphics-card code). |
| `bach_bound.py` | Round 19, test 28: an interval for C(D) of n^2 + n + A from the primes below 2T, valid under ERH. |
| `verify_bach.gp` | The same ERH interval again in plain PARI/GP, sharing nothing with `bach_bound.py`. Run with `gp -q checks/verify_bach.gp`. |
| `cpu_race.py` | Round 18: a fair race against the processor (test 27), and repeat timings. |
| `ecpp_time.py` | Round 25: times PARI's general primality prover (ECPP) on roof-formula primes. |
| `sieve_compare.py` | Round 14: what the Sieve of Eratosthenes adds to each of our formulas. |

## tools/

| Program | What it does |
|---|---|
| `visuals.py` | Pictures for the first two tests (Ulam spiral, Riesel plane). |
| `roof_visual.py` | Picture of the roof formula, N(n) = 2^b - (n^2 + n + A). |
| `woven_visual.py` | Picture of the woven method: which thread blocks which prime, and what the cloth lets through. |
| `dashboard_data.py` | Collects every result file into small tables for the results dashboard. |
| `make_release.py` | Collects everything that belongs in the public repository into the folder `github_release/`. |

## panel/

The control panel: double-click `Start control panel.bat` in the project folder, and a page opens in the browser where you pick a method and a size, see a time estimate, start a run, watch it and see the primes it finds. `panel/README.md` explains every control. Panel runs are kept in `results/panel/`, one file per run.

| Program | What it does |
|---|---|
| `server.py` | The small local web server (on this computer only, 127.0.0.1). Starts one run at a time and keeps its record. |
| `index.html` | The page itself: controls, progress, the primes found, graphs and past runs. Works offline. |
| `catalog.py` | The methods and sizes on offer, the checks on what the page sends, and the time estimates from the measured speeds. |
| `prover.py` | Proves one probable prime from a panel run with PARI's general prover (`primecert`), as `checks/ecpp_time.py` does, and saves the certificate. |
| `worker.py` | Runs one method by calling the programs' own classes (the same ones their `find` and `hunt` commands use) and reports progress to the server. |
