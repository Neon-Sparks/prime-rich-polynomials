# Ledger of findings

Kept for the rewrite of the paper. One entry for each line of work: what was found, how sure it is, which tests back it, where the data and programs are, and what must be said with it. `TESTS.md` is the full record in the order things happened; `TEST_TALLY.md` lists every test with its verdict; this file is the map. Started 2 December 2026, after round 48; kept up to date after every round.

How to read "Standing": **Kept** = in use and on the control panel. **Kept, not on the panel yet** = passed its tests, waiting to be added. **Result** = a finding, not a method. **Not adopted** = tested, no gain. **Dropped** = removed (not ours, or beaten). **Open** = unfinished.

## A. Prime-rich polynomials (rounds 1 to 15, 18, 19)

| Line | Finding | Standing | Tests | Programs and data | Must be said with it |
|---|---|---|---|---|---|
| A1. Quadratics n² + n + A | 19-digit A with C = 5.4415815 (certified); 69-digit A with 5.8325 < C < 5.8515, above the published 5.65726388 | Result | 2, 3, 4, 28; `checks/verify_bach.gp` | `gpu/gpu_quadratics.py`, `checks/certify.py`, `checks/bach_bound.py`; `results/bach_bound.json` | Under ERH; a bound copied from te Riele and Williams, its source (Bach 1995) not read; exact class number still running (36 processor-hours); record claims rest on literature searches; C grows with size, so a record needs a size cap. Two scales: C(D) is half the Bateman–Horn constant |
| A2. Cyclic families, degree 3 to 6 | Best constant rises with degree when no small prime is forced | Result (side) | 5 to 8 | `formulas/families.py`, `gpu/gpu_families.py`, `formulas/sixd.py` | Numerical only |
| A3. Woven polynomials | Bateman–Horn constants 12.27, 14.15, 15.77 at degree 4, 8, 16 (class-number confirmed) | Result; richest formula | 15, 16, 19, 21 | `formulas/woven.py`, `woven2.py`, `gpu/gpu_woven.py`, `checks/certify_woven.py` | They are generalised Swinnerton-Dyer polynomials (an outside review found the name); what may be ours is their use for large constants and the covering search |
| A4. Sieving and richness are one resource | After a sieve to 100,000 every formula has richness 19.2 to 21.3 (theory 20.5): a rich formula gives no more primes per test | **Main negative result** | 1B, 20, and again 58B to 58F | `checks/sieve_compare.py`; `results/sieve_compare.json`, `results/gpu_duel.json` | The outside review called this the best science in the repository |

## B. Fast primes on a graphics card: roof formula and proven roof (rounds 8, 12, 16 to 26, 28, 47 to 49)

| Line | Finding | Standing | Tests | Programs and data | Must be said with it |
|---|---|---|---|---|---|
| B1. Roof formula N = 2^b − (n² + n + A) | 15 million probable primes a second at 78 digits, 60,600 at 309, about 300 at 1,002; six of 30,209 digits | Kept (fastest; panel) | 18, 22, 23, 25, 26, 27, 34, 35, 57A | `gpu/gpu_under.py`, `gpu_deep.py`, `gpu_kara.py`, `gpu_big.py`, `gpu_roof_ntt.py` | Probable primes. A general proof (ECPP) took 33 minutes at 2,004 digits and would take 10 to 22 days at 10,019. Speed compared only with our own programs and GMP |
| B2. Proven roof N = 2^b − 3m·2^(b/2) + 1 | Every pass is a proof (Proth's theorem, base 3). Ten proven primes of 10,019 digits, two of 30,209; 0.22 tests a second at 101,108 digits (about 5.9 hours a prime, not run) | Kept (panel: "proven shape") | 24, 29, 30, 31, 58A | `gpu/gpu_proven.py`, `gpu_proven_big.py`, `gpu_proven_ntt.py`, `gpu_trillion.py` | A subset of ordinary Proth numbers; nothing new claimed. `gpu_proven.py` stops without a message at 104 limbs (use `gpu_proven_big.py`). The 100,000-digit run needs the user's yes |
| B3. Sieve to 10^13 and the faster prime maker | Counts equal π(x) exactly; removes 24.9% and 30.8% of what a sieve to 10^9 leaves | Kept | 32, 37 | `gpu/gpu_trillion.py`, `gpu_wheel.py` | A standard segmented sieve on a card; no new sieving algorithm |
| B4. Exact transform squaring | About 3 times faster at 101,108 digits | Kept | 33 | `gpu/gpu_ntt.py` | The fold after it takes 30 of 110 ms a step at 101,108 digits and is untuned (candidate improvement) |
| B5. Quadratic multiplier for the proven roof (methods A, B, C) | CRT quadratic: 2.3 to 2.6 times with no sieve; level from a sieve depth of 1,000 up (a real edge of about 2% at 309 digits); 27% behind at 10^9 on half-second jobs | **Not adopted** | 58A to 58F, three runs side by side | `gpu/gpu_duel.py`; `results/gpu_duel.json`; fig_duel.png, fig_duel_ratio.png, fig_duel_three.png, fig_duel_exact.png | Suggested in another chat. Not measured beyond a sieve depth of 10^9 or by direct count at 10,019 digits. Two of my own test designs were faulty and re-run |
| B6. Roof-specific reduction on a processor | Exact; 2.53 times GMP's exponentiation for a 10,019-digit proof, 3.21 times GMP's square-and-divide at 33,280 bits | Result (already in our card programs since round 16) | 59A to 59C | `checks/roof_fold.py`; `results/roof_fold.json` | The figures claimed for it in the other chat (4.37 and 3.18 times) were not reproduced, the second by a hair |
| B7. Linear CRT wheel; cost of the multiplications by 3 | Open | 59D, 59E registered | `gpu/gpu_duel.py` | |
| B8. Against established software (PRST 14.0, OpenPFGW 4.1.9) on this PC's processor | Both confirm our 10,019- and 30,209-digit primes, and call the 35,061-digit spiral prime a probable prime. Tests a second, ours on the card against PRST's best: proven roof 22.2 against 49.9 at 10,019 digits (0.45), 2.83 against 5.47 at 30,209 (0.52), 0.221 against 0.30 at 101,108 (0.74); tuned spiral 9.76 against 8.34 at 24,604 (1.17, level); two-word spiral 3.21 against 4.10 at 35,072 (0.78). We are 2.4 to 2.9 times PFGW's rate | **Result: for plain proven primes we are behind the established program by about a factor of two; the tuned spiral is level** | 60A to 60D | `checks/bench_established.py`; `results/bench_established.json`; fig_established.png | A processor against a graphics card, on one PC; nothing about cost or other hardware; graphics-card programs written by others were not tried; the programs are in `downloads/`, not in the repository |

## C. The spiral family (rounds 27 to 39, 43 to 46)

| Line | Finding | Standing | Tests | Programs and data | Must be said with it |
|---|---|---|---|---|---|
| C1. Spiral formula N = abs(z^L − i)², z on the square grid | Rich by a factor law; one curve proves every prime; arithmetic with one transform. Proven primes: six of about 24,000 digits, one of 44,589 (the project's longest proven prime). Tuned program 9.37 tests a second at 24,600 digits | Kept (most promising; panel) | 36, 38 to 41 | `formulas/spiral_lab.py`, `neighbour_lab.py`, `spiral_proof.py`, `gpu/gpu_spiral.py`, `gpu_spiral2.py` | Proof method is published (Abatzoglou, Silverberg, Sutherland, Wong 2016); the family itself was not found in two searches, which is not a claim of novelty. Tuning gain (1.82 times) is more than the byte count allows (1.43); cause unmeasured |
| C2. The same with two transform words a digit | Any size from about 15,000 digits, endless candidates, same proof. Proven prime of 35,061 digits, abs((19046 + 22i)^4096 − i)². 0.82 of the tuned speed at 24,600 digits; 3.21 tests a second at 35,072 | **Kept, not on the panel yet** | 53A to 53E | `gpu/gpu_spiral_wide.py`; `results/gpu_spiral_wide.json`; fig_wide_spiral.png | The trick is the Chinese remainder theorem. In-between sizes cost up to about twice as much per digit. One prime where four were predicted |
| C3. Space spiral N = abs(z^L − i·w^L)² (the user's idea) | As rich as C1, thousands of times the candidates, same arithmetic with a capped carry. No proof: its curve count is one unit from a difference, not a product; 4,704 locks searched, none helps. A 1,958-digit one proven by ECPP. Card program exact (56C, 56D) | Probable primes only. Card program: tests 56E to 56G running | 42 to 46B, 56A to 56G | `formulas/space_spiral*.py`, `space_proof.py`, `gpu/gpu_space.py`; fig_space_*.png, fig_proof_neighbours.png | Gaussian version of the classical two-base generalized Fermat numbers; not found in one search |
| C4. Step-changing spiral N = abs(z(z+1)···(z+m−1) − i)² | Dodges small primes by construction; proof at any size. Proven primes of 3,041, 8,448 and seven of 20,551 to 21,032 digits. Arithmetic: general Montgomery; McLaughlin's form is 1.5 times faster | Kept (panel). New arithmetic: **kept, not on the panel yet** | 46 to 49, 55A to 55D | `formulas/step_spiral.py`, `step_proof.py`, `mclaughlin.py`, `gpu/gpu_step_sieve.py`, `gpu_step.py`, `gpu_step2.py` | z = 1 is (m!)² + 1, proven by others to over a million digits. 55D failed its mark of 2 times. McLaughlin's paper not read; pages cited from memory |
| C5. Lengths 3 × 2^k on the triangular grid | The missing root exists in a field with P³ elements; exact on the processor | Result; no card program | 44, 54A to 54C | `formulas/triangle_between.py`, `triangle_transform.py` | Worth at most a third at in-between sizes now that C2 exists |

## D. Pi, patterns and waves (rounds 40 to 42)

| Line | Finding | Standing | Tests | Programs and data | Must be said with it |
|---|---|---|---|---|---|
| D1. Pi from the primes; primes from Riemann's waves | Classical results checked here | Result | 50 | `formulas/pi_and_primes.py` | Nothing ours |
| D2. A fair score for any pattern | Thirteen patterns tried; only Riemann's waves beat chance, and each wave is worth about a quarter of a yes-or-no answer | Result (negative) | 51, 52 | `formulas/pattern_hunt.py`, `wave_cost.py` | Classical in substance. No pattern cheaper than testing was found |

## E. Dropped or side lines

Mirror method (Lucas–Lehmer–Riesel; not ours, dropped at the user's word). Constellations (k-tuples; pipeline works, no record run). Prime walk, row weights of k·2^n − 1 (no predictive value). Colab (a T4 does 3.72 tests a second against 9.37 at home).

## F. Checks from outside

Round 47: another AI system reviewed the public repository. Reported agreement on every number it re-ran without a graphics card (we cannot confirm its runs). Four faults fixed (README scales, two missing files, test tally, an empty recheck now run in full as 57A). Still open from that review: the 69-digit class number; a mathematician's eye on the spiral propositions; the unexplained tuning gain.

## G. What the control panel holds, and what is waiting

On the panel now: 2D formula, roof formula, proven shape, spiral formula, step-changing spiral, prime maker. Waiting to be added, each beside its original and not in place of it: C2 (spiral at any size); C4's faster arithmetic; C3 on the card if 56E to 56G pass (marked "probable primes"). Not to be added: B5 (no gain).

## H. For the rewrite

The user's view (2 December 2026): the paper follows too many paths at once; wait until the paths from the three notes and the space spiral's tests are finished and checked, then rebuild it so that a reader can follow each line without the others. My proposal, for the user to settle: one short overview, then one paper for each of A, B and C (D as a short note), all built from the same result files, with the plain-language summary kept as the front door. Every figure and table in the present paper is generated from `results/*.json` by `report/make_figures.py`, `build_report.js` and `build_paper.js`, so nothing has to be retyped.
