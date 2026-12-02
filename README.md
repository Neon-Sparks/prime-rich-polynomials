# Prime-rich polynomials and fast prime generation on one graphics card

A computational project run on a single desktop PC (Intel i5-11400F, 32 GB, NVIDIA RTX 4070). It asks two questions:

1. How often can a polynomial take prime values? (Polynomials with a large Bateman–Horn constant.)
2. How fast can primes of 80 to 30,000 digits be produced on a consumer graphics card?

Author: Malcolm Christopher. Status: working draft, 2 December 2026. **Nothing here has been peer reviewed.**

## Read this first

| Document | For whom |
|---|---|
| `report/Prime_project_plain_summary.docx` | Anyone. No mathematics needed. |
| `report/Prime_project_paper.docx` | Mathematicians and programmers: definitions, propositions, exact polynomials, data, and the commands that reproduce each result. |
| `TEST_TALLY.md` | Every counted test with its verdict, on one page, and what is not counted. |
| `LEDGER.md` | The map: one entry for each line of work, with its finding, standing, tests, programs, data and caveats. |
| `TESTS.md` | The full laboratory record: every test's pass mark and prediction, written before it was run, then the result, including the failures and the mistakes made on the way. |
| `BOARD.md` | Which methods are currently kept, and why the others were dropped. |

## Main results

Two scales are in use, as in the literature. For quadratics the tables quote the Hardy–Littlewood constant C, which is half the Bateman–Horn constant (the richness). The woven polynomials and every comparison between formulas use the Bateman–Horn constant. A quadratic's C must be doubled before it is set beside a woven polynomial's constant.

The results that rest on the least are the proven primes: anyone can repeat the Proth proofs of the 30,209-digit primes with one modular exponentiation (`VERIFY.md`, section 5), check the ECPP certificate of the 2,004-digit roof prime with PARI, and re-run the curve proofs of the spiral primes. The record claims for polynomials rest on more: on the Extended Riemann Hypothesis, on a bound taken from a published table, and on literature searches.

| Result | Value | Status |
|---|---|---|
| Quadratic n² + n + 7973353767905339111 | Hardy–Littlewood constant C = 5.4415815 (10.88 on the Bateman–Horn scale used two rows below) | Certified through its class number (GRH) |
| Quadratic with a 69-digit constant | 5.8325 < C < 5.8515 (11.67 to 11.70 on the Bateman–Horn scale), above the largest published value 5.65726388 | Proved under the Extended Riemann Hypothesis (the published value rests on the same hypothesis) by a bound of Bach, te Riele and Williams. What the bound needs is the Riemann hypothesis for the L-function of one Dirichlet character. A computer-checked (Lean) proof of the Riemann hypothesis, reported to cover Dirichlet L-functions, was released by L. Alpöge on 20 November 2026 and verified by the Lean and Mathlib teams the next day; if it stands, this interval no longer rests on an unproven hypothesis. We have not examined that proof, and no human-readable account of it had been published when this was written (2 December 2026). Exact value not computed. Not independently checked |
| Woven polynomials: degree 4, 8, 16 | Bateman–Horn constants 12.27, 14.15, 15.77. On this scale our best quadratic is 11.68, so the degree-4 polynomial is about 5% richer than it, not twice as rich | Confirmed through class numbers of the quadratic subfields (GRH). As polynomials these are generalised Swinnerton-Dyer polynomials (our literature searches missed the name); no comparable published constants found for degree ≥ 3 |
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
| Spiral formula at any size (`gpu/gpu_spiral_wide.py`) | Each digit carried in two transform words (the two square roots of −1 modulo the transform prime), so a² + b² may be 2^59/L where it was 2^32/L: every size from about 15,000 digits up, with as many candidates as wanted and the same proof. One batch of 8,192 at about 35,000 digits (42.5 minutes) gave one prime of **35,061 digits**, abs((19046 + 22i)^4096 − i)², proven with one curve in 21 minutes: the first between the old bands | 800 steps exact; 21,000 verdicts equal GMP's. 0.82 of the tuned one-word program's speed where both can run (8.03 against 9.76 tests a second), less at in-between sizes. The trick is the Chinese remainder theorem; nothing new is claimed |
| Step-changing spiral (`formulas/step_spiral.py`, `formulas/step_proof.py`, `gpu/gpu_step.py`) | N = abs(z(z+1)…(z+m−1) − i)²: dodges the small primes by construction, and keeps a proof with the curve y² = x³ − x. Proven primes of 3,041 and 8,448 digits, and on the graphics card **seven of 20,551 to 21,032 digits**, each proven in about 20 minutes on 8 processes. Its arithmetic is general Montgomery multiplication (3.4 times GMP on ten processes after tuning); a published variant with seven short transforms a step (McLaughlin's, `gpu/gpu_step2.py`) is about 1.5 times as fast again, which missed our own mark of 2 times | The case z = 1 is the known sequence (m!)² + 1, proven by others to over a million digits with an ordinary method; the moving-start family was not found in one search; the proof is the 2016 framework applied to a product |
| Can the space spiral be proven? (`formulas/space_proof.py`, `gpu/gpu_space.py`) | Not by our method: its curve's point count is one unit away from a difference of two powers, not from a product. A search of 4,704 rules tying the second spiral to the first found none that makes the count factor. A space-spiral prime of 1,958 digits was proven by the general method (PARI's ECPP) in 26.5 minutes; the certificate is in `results/` | On the graphics card (`gpu/gpu_space.py`, locked form z = 3w + 1): exact, verdicts equal GMP's, 3.17 tests a second at 35,200 digits, and **four probable primes of 35,060 to 35,176 digits** from one batch, each confirmed by GMP and PARI's BPSW. Large space-spiral primes are probable primes, not proven ones |
| Lengths with a factor 3 (`formulas/triangle_transform.py`) | On the triangular grid the proven spiral formula can use lengths 3 × 2^k. The transform prime lacks the root this needs, but a field with P³ elements has it, and the transform becomes three ordinary ones of a third the length | Processor only, small sizes; exact in every test. Not built for the graphics card |
| A quadratic multiplier for the proven roof, tested and not adopted (`gpu/gpu_duel.py`) | k = 3(n² + n + A) in place of k = 3(2n + 1), with A built so that no prime from 5 to 47 divides a candidate. With no sieve it gives 2.3 to 2.6 times the proven primes per GPU-hour; from a sieve depth of 1,000 up the two are level; at 10^9 the quadratic is behind on very short jobs | Nine sieve depths at 309 and 1,002 digits with all time counted; 10,019 digits worked out from measured parts. Not measured beyond a sieve depth of 10^9. Round 14's result again |
| **Against established software** (`checks/bench_established.py`) | PRST 14.0 and OpenPFGW 4.1.9, run on this PC's processor, both confirm our 10,019- and 30,209-digit primes and call the 35,061-digit spiral prime a probable prime. Tests a second for the whole PC, ours on the graphics card against PRST's best on ordinary Proth numbers of the same length: proven roof 22.2 against 49.9 at 10,019 digits, 2.83 against 5.47 at 30,209, 0.221 against 0.30 at 101,108 (0.374 when PRST was re-timed with twelve copies in round 51, so 0.59 of its rate, not 0.74); tuned spiral 9.76 against 8.34 at 24,604 digits; two-word spiral 3.21 against 4.10 at 35,072 | **As things stood in round 50, the established program was about twice as fast as our proven roof** (see the next row for what changed). Only the tuned spiral was level with it. We are 2.4 to 2.9 times faster than PFGW. A processor against a graphics card on one PC; nothing about cost or other hardware; other people's graphics-card programs were not tried |
| **The proven roof squared like a spiral** (`formulas/roof_slot.py`, `gpu/gpu_roof_slot.py`; rounds 51 and 52) | N = 2^(2m) − k·2^m + 1 is the norm of 2^m − t, t a root of t² − kt + 1, so it can be squared the way the spiral formula is: four transforms of half the number's length and no fold; 174 multipliers k up to 509 in size. Exact on the card (every step and every verdict equal to GMP's). With seven passes over the card's memory and each batch sorted by multiplier, tests a second against PRST's best on ordinary Proth numbers of the same length, same PC, same day: 0.90 at 10,019, 1.07 at 26,551, 1.43 at 101,108, 1.43 at 196,693, 1.38 at 393,989 digits. A sieve over the exponents carried to 10^11 or 10^12 adds 19% and 31% more primes an hour at 26,500 and 101,000 digits. **17 proven primes of 25,682 to 26,645 digits** from two batches, every one also proved by PRST. The card and the processor running at once give 1.91 times the better alone | **The proven roof went from about half the established program's rate to level with it up to 27,000 digits and about 1.4 times its rate from 100,000 to 400,000.** One graphics card against one six-core processor; PRST given its best case; sizes above 27,000 digits are rates, no batch run to the end; the established route can sieve deeper; nothing new in the mathematics is claimed and the literature was not searched. Lengths of 5 × a power of two fill the gaps between powers of two (1.43 times faster at 60,206 digits than the next power of two). A 32-bit transform was tried and is slower (0.88 of the speed), though the card multiplies 4.5 times faster in 32 bits |
| Ideas from another chat, tested (`checks/roof_fold.py`, `gpu/gpu_duel.py`) | The roof-specific reduction B² ≡ kB − 1 is exact and, on a processor, 2.5 times GMP's exponentiation for a 10,019-digit proof (3.18 times had been claimed); our graphics-card programs have used it since round 16. A linear CRT wheel k = 3(Wn + r) is level with the plain counter from a sieve depth of 100 up. The multiplications by 3 cost 1.1% of a test | Nothing from these ideas changes which method is kept |
| Pi, patterns and Riemann's waves (`formulas/pi_and_primes.py`, `formulas/pattern_hunt.py`, `formulas/wave_cost.py`) | Pi from the primes alone to 9 digits; a fair score for patterns among the survivors of a sieve: none of thirteen patterns beats chance at a trillion; Riemann's waves do, but each is worth about a quarter of a yes-or-no answer, far dearer than testing | Classical mathematics checked on one PC; nothing new is claimed |
| Larger sizes, roof formula | With Karatsuba squaring: 3,395, 258 and 27.5 tests a second at 2,004, 5,010 and 10,019 digits. With the deep sieve as well, one probable prime of 10,019 digits every 30 seconds | Probable primes only. A first FFT squaring is exact but slower than schoolbook squaring up to 10,019 digits |

Of 221 tests with a pass mark, 162 passed and 59 failed; `TEST_TALLY.md` lists every one with its verdict. `LEDGER.md` maps every line of work to its tests, programs and data. Rounds 49 to 52 (ideas from another chat, the comparison with established software, the roof squared like a spiral, and the first of a review of everything) are in `TESTS.md`, the tally and the ledger but not yet in the paper, which is to be rebuilt as one paper for each line of work. The failures are reported in the paper and in `TESTS.md`. An outside review by another AI system (2 December 2026) found four faults in this repository, since fixed; they are listed in `TESTS.md` under round 47.

## What is and is not claimed

- "Certified" means computed from class numbers with PARI's `quadclassunit`, which assumes GRH, as the published records do.
- "Numerical" means a truncated Euler product cross-checked by counting primes.
- Primes from speed runs are probable primes (one Fermat test) unless a proof is stated. The primes of the proven roof are proved by Proth's theorem, and anyone can repeat each proof with one modular exponentiation.
- Early GPU-against-CPU ratios use one core of Python as the baseline. Measured against GMP on all 12 processor threads, on the same candidates, the GPU is 341, 115, 60 and 26 times faster at 78, 309, 1,002 and 5,010 digits.
- Woven polynomials are, up to a change of variable, generalised Swinnerton-Dyer polynomials; an outside review pointed this out after our two limited literature searches had missed it. What is claimed is their use for large Bateman–Horn constants, the covering search, the class-number formula and the examples. No mathematician has reviewed it.
- Nothing in the paper's Sections 9 and 10 (the space spiral, the step-changing spiral, and pi, patterns and waves) has been seen by a mathematician. The pattern hunt found nothing cheaper than testing.
- No new sieving algorithm is claimed. The sieves are standard ones (a segmented sieve of Eratosthenes with a wheel and bit-packing, and formula-specific strike loops) run on a graphics card.
- "Pre-registered" means that each test's pass mark and prediction were written into `TESTS.md` before the program was run, usually minutes or hours before, by the same person and AI assistant who then ran it. Nobody independent registered or witnessed them. All the work was done in a few days at the start of December 2026, at a pace that is only possible with heavy AI assistance and runs made in parallel. `TEST_TALLY.md` lists every counted test with its verdict, so the totals can be checked by hand.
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
python formulas/mclaughlin.py test       # the faster arithmetic for it, in plain Python
python gpu/gpu_step2.py selftest         # the same on the graphics card
python gpu/gpu_spiral_wide.py selftest   # the spiral formula with two transform words for each digit
python formulas/triangle_transform.py exact   # lengths with a factor 3, on the processor
python formulas/space_proof.py locks     # the search for a provable space spiral
python gpu/gpu_duel.py check             # the quadratic multiplier for the proven roof: checks, then `exact 32`, `exact 104`, `verdict4`
python formulas/pi_and_primes.py         # pi from the primes, and the primes from Riemann's waves
python formulas/pattern_hunt.py run      # the fair score for patterns
python formulas/wave_cost.py run         # what one of Riemann's waves is worth
```

Appendix D of the paper lists the command for every table.

## Control panel

For anyone who would rather not type commands: double-click `Start control panel.bat` (Windows), or run `python panel/server.py`. A page opens in the browser (it runs on your own computer only, at http://127.0.0.1:8765/, and needs no internet connection). Pick a method and a size, read the time estimate, start the run, and watch the primes arrive, with graphs of primes found and speed. Every run is kept in `results/panel/`. `panel/README.md` explains each control and what the panel does not do.

The first six methods are the 2D formula, the roof formula, the proven shape, the spiral formula, the step-changing spiral (a product of m neighbouring grid points, minus i; every prime it finds is proven, at any size, though each test is slower because it needs general-purpose arithmetic) and the prime maker. Since 2 December 2026 the panel also has a "Run on" choice (graphics card, processor, or, for the fast roof, both at once: the roof on the card while PRST tests standard numbers of the same size on the processor, which measured 1.91 times the better one alone; the processor by itself is slower for our methods but needs no graphics card), a method "Standard numbers (established program)" that runs PRST on its own kind of number as the yardstick (shown only if PRST is on the PC; it is not part of this repository), and "Proven shape, squared like a spiral", the fast roof of round 51. Three variations that passed their tests were added the same day, each beside its original and not in place of it: the spiral formula at any size (proven primes; rounds 43), the space spiral (probable primes only: no proof is known for that shape; round 46) and the step-changing spiral with the faster arithmetic of round 45 (proven primes, about one and a half times as fast). There are no fixed size limits: any size a program can run is accepted, sizes nobody has timed run without an estimate and have every prime re-checked on the processor, and a probable prime can be clicked to try a proof, with an honest estimate of how long that would take.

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
| `gpu/gpu_spiral_wide.py` | The spiral formula with two transform words for each digit: any size |
| `formulas/triangle_transform.py`, `formulas/mclaughlin.py`, `gpu/gpu_step2.py` | Lengths with a factor 3; McLaughlin's form of Montgomery's method, in Python and on the graphics card |
| `formulas/space_proof.py`, `gpu/gpu_space.py` | The space spiral: the proof question, and its program for the graphics card |
| `gpu/gpu_duel.py` | The proven roof with a counter against a quadratic multiplier and a linear wheel, at nine sieve depths |
| `formulas/roof_slot.py`, `gpu/gpu_roof_slot.py` | The proven roof squared like a spiral: the reference in plain Python, and the card program with its sieve over exponents, lengths 2^a and 5 × 2^a, hunts and timings (rounds 51 and 52) |
| `gpu/gpu_mulrate.py` | Would 32-bit arithmetic pay on the card? The multiplication alone, and a whole transform (tests 61J and 61M) |
| `checks/roof_fold.py`, `checks/bench_established.py` | The roof-specific reduction on a processor; the benchmark against PRST and PFGW (those programs are not included: see the top of the file for where they came from) |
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
- The prepared candidate lists `results/*.npz` for the large sizes. Each program rebuilds its own list, but that needs an NVIDIA graphics card and, for the deepest sieves, up to about an hour. A reviewer without a card can still re-check every reported prime on a processor (`VERIFY.md`).
- `report/check_paper.py` and `report/make_pages.py` turn the paper into pages with Microsoft Word on Windows, so they will not run elsewhere. The two documents themselves are built with Node and need no Word.

## Licence

The programs are released under the GNU General Public License, version 3 or later (GPL-3.0-or-later). The licence text is in `LICENSE`.

The GPL covers the programs. It does not, and cannot, cover the mathematics: anyone may use the formulas and methods described here. What the GPL requires is that anyone who distributes a modified version of these programs publishes their changes under the same licence.

A licence for the two documents and the result files has not been chosen yet.
