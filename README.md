# Prime-rich polynomials and fast prime generation on one graphics card

A computational project run on a single desktop PC (Intel i5-11400F, 32 GB, NVIDIA RTX 4070). It asks two questions:

1. How often can a polynomial take prime values? (Polynomials with a large Bateman–Horn constant.)
2. How fast can primes of 80 to 30,000 digits be produced on a consumer graphics card?

Author: Malcolm Christopher. Status: working draft, 1 December 2026. **Nothing here has been peer reviewed.**

## Read this first

| Document | For whom |
|---|---|
| `report/Prime_project_plain_summary.docx` | Anyone. No mathematics needed. |
| `report/Prime_project_paper.docx` | Mathematicians and programmers: definitions, propositions, exact polynomials, data, and the commands that reproduce each result. |
| `TESTS.md` | The full laboratory record: every test's pass mark and prediction, written before it was run, then the result, including the failures and the mistakes made on the way. |
| `BOARD.md` | Which methods are currently kept, and why the others were dropped. |

## Main results

| Result | Value | Status |
|---|---|---|
| Quadratic n² + n + 7973353767905339111 | Hardy–Littlewood constant C = 5.4415815 | Certified through its class number (GRH) |
| Quadratic with a 69-digit constant | 5.8325 < C < 5.8515, above the largest published value 5.65726388 | Proved under the Extended Riemann Hypothesis (the published value rests on the same hypothesis) by a bound of Bach, te Riele and Williams. Exact value not computed. Not independently checked |
| Woven polynomials: degree 4, 8, 16 | Bateman–Horn constants 12.27, 14.15, 15.77 | Confirmed through class numbers of the quadratic subfields (GRH). As polynomials these are generalised Swinnerton-Dyer polynomials (our literature searches missed the name); no comparable published constants found for degree ≥ 3 |
| Sieve against prime-rich polynomial | After sieving to 100,000 every source has richness 19.2 to 21.3 (theory: 20.5) | A rich polynomial gives no more primes per test. This is the main negative result |
| Roof formula (ours as a combination): N = 2^b − (n² + n + A) | With a sieve to a billion: 15 million probable primes a second at 78 digits, 60,600 at 309, about 300 at 1,002 | 50 of 50 sampled 1,002-digit outputs proved prime by PARI |
| Proven roof: N = 2^b − 3m·2^a + 1 with Proth's theorem | Proven primes at 0.48 to 0.87 of the roof formula's rate up to 309 digits | Correct; missed its speed target |
| Proven roof at large sizes (`gpu/gpu_proven_big.py`) | Four proven primes of 10,019 digits in 142 seconds (2^33280 − n·2^16640 + 1, n = 11169, 46473, 129633, 146646), at the roof formula's speed. Two proven primes of 30,209 digits (2^100352 − n·2^50176 + 1, n = 126231, 135546) in one 66-minute batch | Proved by Proth's theorem; each proof repeated on the CPU with GMP and PARI, and PARI's `isprime` agrees. After tuning: 1.74 tests a second at 30,209 digits and 0.075 at 101,108 digits (not attempted) |
| Sieve to ten trillion (`gpu/gpu_trillion.py`) | Carries the sieve from 10^9 to 10^13 on the GPU without storing the primes: 4 minutes to 10^12, 43 minutes to 10^13. Removes 24.9% and 30.8% of the remaining candidates (theory 25.0% and 30.8%). Expected time per 101,108-digit prime falls from 23.5 to 16.6 hours, sieve included. A batch of 4,096 sieved candidates of 10,019 digits held 10 proven primes | Prime counts equal π(x) exactly at 10^10, 10^11, 10^12 and 10^13; every strike confirmed with GMP |
| Transform squaring (`gpu/gpu_ntt.py`, `gpu/gpu_proven_ntt.py`) | Squaring by an exact number-theoretic transform modulo 2^64 − 2^32 + 1, one GPU thread per candidate, five stages per pass. Whole test about 3 times faster at 101,108 digits (0.221 tests a second) and 1.6 times at 30,209; slower at 10,019. With the sieve to 10^13, about 5.9 hours expected per 101,108-digit prime (not attempted) | Exact on 6,003 squares against Python; same verdicts and same primes as the Karatsuba program |
| General proof of a roof prime (`checks/ecpp_time.py`) | PARI's ECPP (`primecert`, one thread) proved roof primes of 309, 617, 1,002 and 2,004 digits; the largest, 2^6656 − 48018522322276049, took about 33 minutes. The time grows like digits^3.9, so a 10,019-digit proof would take about 10 to 22 days; it was not attempted | Every certificate accepted by PARI's `primecertisvalid`; the 1,002- and 2,004-digit certificates are in `results/` |
| Roof formula at 30,209 digits (`gpu/gpu_roof_ntt.py`) | The roof formula itself with the transform squaring and a sieve stage from 10^9 to 10^12 (every strike checked; 25.1% of candidates removed at 30,209 digits, theory 25%): 3.22 tests a second at 30,209 digits (the proven shape: 2.80). One batch of 8,192 gave six probable primes of 30,209 digits, each confirmed by GMP's Fermat test and PARI's BPSW test | Same verdicts as the earlier programs on 20,000, 2,000 and 4,096 candidates; probable primes only |
| Spiral formula (`formulas/spiral_lab.py`, small numbers) | N(z) = abs(z^L − i)² with z = a + bi on the grid. Up to 53 digits: 101,803 primes, 1,305 times as many as a^16 + 1, but only about twice the older two-base family a^16 + b^16 of Björn and Riesel (52,690), all at the same richness. 300 of 300 primes of 100 to 284 digits proven with an elliptic curve whose point count is known in advance; complex-base arithmetic carries 1.52 times as much per transform word as the roof program | Tested on small numbers only, nothing on the GPU. The first proof step was wrong and is corrected. The proof idea is known (Abatzoglou, Silverberg, Sutherland and Wong, 2016); the family was not found in two searches, which is not a claim of novelty |
| Neighbour rule and sibling grids (`formulas/neighbour_lab.py`) | Modulo a prime N = Norm(π), the curve point counts are the norms of π's grid neighbours (900 of 900 on nine grids). The spiral trick works on eight grids, six of them Euler's lucky numbers 2, 3, 5, 11, 17, 41; 800 of 800 primes proven | Small numbers only; the rule is surely known to specialists; the ninth grid (x² + 2y²) cannot work |
| Spiral formula on the graphics card (`gpu/gpu_spiral.py`, `formulas/spiral_proof.py`) | One batch of 8,192 candidates at L = 4,096 (26.4 minutes): six primes of 23,558 to 24,397 digits, all six proven. 5.17 tests a second against 4.23 for the roof formula at the same size, 1.22 times, below the pass mark of 1.3 (untuned). For every prime of the family the curve y² = x³ − x has the right number of points, so the proof needs no search (a consequence of a classical theorem, known in special cases). One batch at L = 8,192 (100.5 minutes) gave one prime of **44,589 digits**, z = 526 + 24i, proven with one curve in 33 minutes: the longest proven prime of the project (about 3 were predicted in the batch; 1 is ordinary luck) | Arithmetic exact against GMP; every prime confirmed by GMP, PARI's BPSW and the curve proof |
| Spiral arithmetic, tuned (`gpu/gpu_spiral2.py`) | Three sweeps over the digits folded into their neighbours; same mathematics and verdicts. 9.37 tests a second at about 24,000 digits: 1.82 times the untuned program and 2.26 times the roof formula at the same size; 2.33 against 1.33 at about 46,000 digits | 800 steps exact; 22,000 verdicts equal GMP's; the seven proven primes found again. Compared with our own programs only |
| Space spiral (`formulas/space_spiral.py`, `formulas/space_spiral2.py`, `formulas/space_spiral3.py`) | N(z, w) = abs(z^L − i·w^L)², the user's picture of a spiral turning round a spiral: as rich as the spiral formula (7.3 against 7.2), with thousands of times as many candidates at one size, and the same fast arithmetic once the carry is capped at three passes (no wrong verdict in 4,870 tests). Thirteen ways of bending it: the shape is rigid, and pi enters naturally only as the angle between the spirals | Small numbers on the processor only. Its primes are probable: the curve proof does not carry over (42D). A Gaussian-integer version of the classical two-base generalized Fermat numbers; not found in one search, which is not a claim that it is new |
| Step-changing spiral (`formulas/step_spiral.py`, `formulas/step_proof.py`, `gpu/gpu_step.py`) | N = abs(z(z+1)…(z+m−1) − i)²: dodges the small primes by construction, and keeps a proof with the curve y² = x³ − x. Proven primes of 3,041 and 8,448 digits; on the graphics card a sieve and general arithmetic (3.4 times GMP after tuning). A run for 20,000 digits (49E) was still running when this was written | The case z = 1 is the known sequence (m!)² + 1, proven by others to over a million digits with an ordinary method; the moving-start family was not found in one search; the proof is the 2016 framework applied to a product |
| Pi, patterns and Riemann's waves (`formulas/pi_and_primes.py`, `formulas/pattern_hunt.py`, `formulas/wave_cost.py`) | Pi from the primes alone to 9 digits; a fair score for patterns among the survivors of a sieve: none of thirteen patterns beats chance at a trillion; Riemann's waves do, but each is worth about a quarter of a yes-or-no answer, far dearer than testing | Classical mathematics checked on one PC; nothing new is claimed |
| Larger sizes, roof formula | With Karatsuba squaring: 3,395, 258 and 27.5 tests a second at 2,004, 5,010 and 10,019 digits. With the deep sieve as well, one probable prime of 10,019 digits every 30 seconds | Probable primes only. A first FFT squaring is exact but slower than schoolbook squaring up to 10,019 digits |

Of 167 pre-registered tests, 125 passed and 42 failed. One more (49E, a proven prime of 20,000 digits from the step-changing spiral) was still running when this was written. The failures are reported in the paper and in `TESTS.md`.

## What is and is not claimed

- "Certified" means computed from class numbers with PARI's `quadclassunit`, which assumes GRH, as the published records do.
- "Numerical" means a truncated Euler product cross-checked by counting primes.
- Primes from speed runs are probable primes (one Fermat test) unless a proof is stated. The primes of the proven roof are proved by Proth's theorem, and anyone can repeat each proof with one modular exponentiation.
- Early GPU-against-CPU ratios use one core of Python as the baseline. Measured against GMP on all 12 processor threads, on the same candidates, the GPU is 341, 115, 60 and 26 times faster at 78, 309, 1,002 and 5,010 digits.
- Woven polynomials are, up to a change of variable, generalised Swinnerton-Dyer polynomials; an outside review pointed this out after our two limited literature searches had missed it. What is claimed is their use for large Bateman–Horn constants, the covering search, the class-number formula and the examples. No mathematician has reviewed it.
- Nothing in the paper's Sections 9 and 10 (the space spiral, the step-changing spiral, and pi, patterns and waves) has been seen by a mathematician. The pattern hunt found nothing cheaper than testing.
- The programs, the computations and the text were produced with the assistance of an AI system (Claude, Anthropic) working under the author's direction.

## Checks wanted

Nobody independent has checked this work. Please report anything you find, right or wrong, at https://github.com/Neon-Sparks/prime-rich-polynomials/issues. `VERIFY.md` lists the claims that most need checking and how to check each one; the quickest takes about a minute with PARI/GP and no graphics card (`gp -q checks/verify_bach.gp`).

## Running it

Requirements: Windows or Linux, Python 3.13, an NVIDIA graphics card with a current driver.

```
pip install -r requirements.txt
```

Every program checks its own test and prints PASS or FAIL. Results are written to `results/`.

```
python gpu/gpu_quadratics.py selftest    # the search engine
python gpu/gpu_quadratics.py run 53      # every A below 3.26e19, about 5 minutes
python checks/certify.py 7973353767905339111  # class-number certification
python checks/certify_woven.py           # woven polynomials through class numbers
python gpu/gpu_under.py selftest         # the roof formula
python gpu/gpu_under.py find 300 5       # print five 300-digit probable primes
python gpu/gpu_proven.py find 300 5      # print five 300-digit proven primes
python gpu/gpu_big.py bench              # 2,004 to 10,019 digits (about 40 minutes, most of it Python re-checking)
python gpu/gpu_deep.py find 300 5        # the same with the deep sieve (first run builds a 200 MB list of primes)
python gpu/gpu_kara.py find 1040 3       # 10,019-digit probable primes: deep sieve and Karatsuba
python gpu/gpu_proven_big.py selftest    # the proven roof at large sizes
python gpu/gpu_proven_big.py hunt 1040 3 # proven primes of 10,019 digits (a few minutes)
python gpu/gpu_proven_big.py hunt 3136 1 120 # proven primes of 30,209 digits (one batch of 8,192, about 80 minutes)
python gpu/gpu_trillion.py selftest      # the sieve beyond a billion: prime count and striking positions
python gpu/gpu_trillion.py run 1e12      # sieve three sizes to a trillion (about 5 minutes after start-up)
python gpu/gpu_trillion.py hunt 1040     # test one batch of the sieved 10,019-digit candidates
python gpu/gpu_ntt.py selftest           # the transform squaring against Python
python gpu/gpu_proven_ntt.py selftest    # the proven roof with the transform squaring: same verdicts, same primes
python gpu/gpu_proven_ntt.py rate 10496  # tests per second at 101,108 digits (about 2 minutes)
python checks/ecpp_time.py check 6656    # re-check the ECPP certificate of the 2,004-digit roof prime (needs only the CPU)
python gpu/gpu_roof_ntt.py selftest      # the roof formula with the transform squaring: verdicts at 309, 2,004 and 10,019 digits
python gpu/gpu_roof_ntt.py rate 3136     # tests per second at 30,209 digits
python gpu/gpu_roof_ntt.py hunt 3136     # one batch of 30,209-digit candidates (run 'prepare 3136' first; about 45 minutes)
python formulas/spiral_lab.py all        # the spiral formula on small numbers (CPU only, PARI)
python formulas/neighbour_lab.py all     # the neighbour rule and the eight sibling grids (CPU only, PARI)
python gpu/gpu_spiral.py selftest        # the spiral formula on the graphics card: arithmetic and verdicts against GMP
python gpu/gpu_spiral.py sieve 4096      # sieve the candidates at L = 4,096 (about 24,000 digits)
python gpu/gpu_spiral.py hunt 4096 8192  # one batch of 8,192, then confirmations and proofs on the processor
python formulas/spiral_proof.py count    # the plain curve y^2 = x^3 - x against (a^2 + b^2)^L on small primes
python formulas/spiral_proof.py small    # proofs with no search for the curve on 300 primes and 300 composites
python formulas/spiral_proof.py six      # the six 24,000-digit primes proven again (CPU, about an hour)
python gpu/gpu_wheel.py selftest         # the wheel prime maker: same primes as the round 23 maker
python gpu/gpu_wheel.py time old ; python gpu/gpu_wheel.py time new  # its speed, each in a fresh process
python formulas/space_spiral.py all      # the space spiral on small numbers (CPU only)
python formulas/space_spiral2.py carry   # the carrying rule that always stops
python formulas/space_spiral3.py run     # thirteen ways of bending the space spiral
python formulas/triangle_between.py law  # the triangular grid with a factor 3 in L
python formulas/step_spiral.py dodge     # the step-changing spiral: which small primes can divide it
python formulas/step_proof.py small      # its proof on 300 primes and 300 composites
python formulas/step_proof.py hunt 600 3000   # find and prove a prime of about 3,000 digits (under a minute)
python gpu/gpu_step_sieve.py test        # its sieve on the graphics card
python gpu/gpu_step.py selftest          # general Montgomery arithmetic on the graphics card
python formulas/pi_and_primes.py         # pi from the primes, and the primes from Riemann's waves
python formulas/pattern_hunt.py run      # the fair score for patterns
python formulas/wave_cost.py run         # what one of Riemann's waves is worth
```

Appendix D of the paper lists the command for every table.

## Control panel

For anyone who would rather not type commands: double-click `Start control panel.bat` (Windows), or run `python panel/server.py`. A page opens in the browser (it runs on your own computer only, at http://127.0.0.1:8765/, and needs no internet connection). Pick a method and a size, read the time estimate, start the run, and watch the primes arrive, with graphs of primes found and speed. Every run is kept in `results/panel/`. `panel/README.md` explains each control and what the panel does not do.

The six methods are the 2D formula, the roof formula, the proven shape, the spiral formula, the step-changing spiral (a product of m neighbouring grid points, minus i; every prime it finds is proven, at any size, though each test is slower because it needs general-purpose arithmetic) and the prime maker. There are no fixed size limits: any size a program can run is accepted, sizes nobody has timed run without an estimate and have every prime re-checked on the processor, and a probable prime can be clicked to try a proof, with an honest estimate of how long that would take.

**Tested only on an RTX 4070 (12 GB). Other NVIDIA cards should work but are untested.** On a card with less memory the large batches are made smaller in proportion, and the page says so; without an NVIDIA card the methods are switched off. The largest sizes need the prepared candidate lists (`results/sieved_*.npz`, `results/spiral_sieved_*.npz`), which are not in this repository; make them first with `python gpu/gpu_trillion.py run` and `python gpu/gpu_spiral.py sieve 4096` (and `8192`).

To rebuild the two documents (needs Node.js and `npm install` inside `report/`):

```
python report/make_figures.py
node report/build_report.js
node report/build_paper.js
python report/check_paper.py
```

## Layout

| Path | Contents |
|---|---|
| `gpu/gpu_quadratics.py` | Two-sided (doubly-focused) enumeration on the GPU; forced-prime mode |
| `checks/certify.py`, `checks/bach_bound.py`, `checks/check_constant.py` | Class-number certification for quadratics; the ERH interval; an independent Euler product |
| `checks/verify_bach.gp` | The ERH interval again in plain PARI/GP, for anyone who wants to check it |
| `formulas/families.py`, `formulas/cubic3d.py`, `gpu/gpu_families.py` | Cyclic families of degree 3 to 6 |
| `formulas/sixd.py`, `formulas/woven.py`, `formulas/woven2.py`, `gpu/gpu_woven.py`, `checks/certify_woven.py` | Woven polynomials: construction, searches, certification |
| `checks/sieve_compare.py`, `formulas/primetool.py` | Sieve against richness; CPU benchmark |
| `gpu/gpu_factory.py` | GPU sieve and Fermat test for n² + n + A and other polynomials |
| `gpu/gpu_under.py`, `gpu/gpu_proven.py`, `gpu/gpu_big.py`, `checks/check_big.py` | Roof formula; its proven variant; large sizes and the FFT prototype |
| `gpu/gpu_deep.py`, `gpu/gpu_kara.py` | Sieve to a billion on the GPU; Karatsuba squaring |
| `gpu/gpu_proven_big.py`, `gpu/tune_proven.py` | The proven roof at 10,000 digits and more, with checkpoints; the tuning measurements |
| `gpu/gpu_trillion.py` | The sieve carried on from a billion to ten trillion |
| `gpu/gpu_ntt.py`, `gpu/gpu_proven_ntt.py` | Squaring by an exact transform; the proven roof using it |
| `checks/ecpp_time.py` | General proofs (ECPP) of roof primes; timing and certificate checks |
| `gpu/gpu_roof_ntt.py` | The roof formula itself with the transform squaring and a sieve to 10^12 |
| `formulas/spiral_lab.py` | The spiral formula: tests on small numbers |
| `formulas/neighbour_lab.py` | The neighbour rule and the sibling formulas on the class-number-one grids |
| `gpu/gpu_spiral.py` | The spiral formula on the graphics card: complex-base arithmetic, sieve, hunt |
| `formulas/spiral_proof.py` | The proof with the plain curve y² = x³ − x, no search |
| `formulas/space_spiral.py`, `formulas/space_spiral2.py`, `formulas/space_spiral3.py`, `formulas/space_spiral_picture.py`, `formulas/triangle_between.py` | The space spiral: small-number tests, the capped carry, the sieve, the variations, the bending, the picture, and the triangular grid between the bands |
| `formulas/step_spiral.py`, `formulas/step_proof.py`, `gpu/gpu_step_sieve.py`, `gpu/gpu_step.py` | The step-changing spiral: its dodge, its proof, its sieve and its general arithmetic on the graphics card |
| `formulas/pi_and_primes.py`, `formulas/pattern_hunt.py`, `formulas/wave_cost.py` | Pi and the primes, the pattern hunt, and the cost of Riemann's waves |
| `gpu/gpu_wheel.py` | A faster prime maker (wheel, one bit per number) for the sieve beyond 10^9 |
| `checks/cpu_race.py` | The race against GMP on the CPU; repeat timings |
| `formulas/riesel_plane.py`, `formulas/primewalk.py`, `formulas/tuples.py`, `gpu/gpu_mirror.py` | Other experiments |
| `tools/visuals.py`, `tools/woven_visual.py`, `tools/roof_visual.py`, `tools/dashboard_data.py` | Pictures and summary tables |
| `panel/`, `Start control panel.bat` | The control panel: a local page for starting runs and watching them |
| `FILES.md` | Every program, the folder it is in, and one line on what it does |
| `results/` | One JSON file per run, and the pictures |
| `research/` | Notes from the literature searches |
| `report/` | The two documents and the scripts that build them |

## Not included

- The paper of Jacobson and Williams (Math. Comp. 72, 2003), which the project's comparisons rely on, is copyrighted and is not redistributed here. The same goes for te Riele and Williams (Experiment. Math. 12, 2003), from which the bound in `checks/bach_bound.py` is taken.
- `results/riesel_plane.npz` and `results/primes_to_*.npy` (caches that the programs recreate).

## Licence

The programs are released under the GNU General Public License, version 3 or later (GPL-3.0-or-later). The licence text is in `LICENSE`.

The GPL covers the programs. It does not, and cannot, cover the mathematics: anyone may use the formulas and methods described here. What the GPL requires is that anyone who distributes a modified version of these programs publishes their changes under the same licence.

A licence for the two documents and the result files has not been chosen yet.
