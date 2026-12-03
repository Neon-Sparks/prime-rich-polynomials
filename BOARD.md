# The board

Rule (set by the user, 2026-12-01): keep the **fastest** method, the **richest** method, the **most promising** one, and try **one new idea** each round. Methods that turn out not to be ours are dropped.

## After round 48

| Slot | Method | Best result | Status |
|---|---|---|---|
| **Fastest** | Unchanged: the roof formula and, at large sizes, the tuned spiral arithmetic | | |
| **Richest** | Unchanged: the woven formula | | |
| **Most promising, proven primes** | **Spiral formula with two transform words for each digit** (`gpu_spiral_wide.py`, round 43) | Any size from about 15,000 digits up, endless candidates, the same proof. Proven prime of 35,061 digits, abs((19046 + 22i)^4096 − i)², between the old bands. 8.03 tests a second at 24,662 digits against the tuned one-word program's 9.76 (0.82); 3.21 at 35,072 digits | Costs about a fifth of the speed, more at in-between sizes where the slots are part empty. The longest proven prime is still the one-word program's, 44,589 digits. One found where about four were predicted |
| **Step-changing spiral** (`gpu_step.py`, `gpu_step2.py`) | Seven proven primes of 20,551 to 21,032 digits (round 39). Round 45: a published arithmetic (McLaughlin's) with seven short transforms a step is about 1.5 times as fast with the same verdicts | 55D failed its mark of 2 times at 8,224 digits (1.51; 1.48 at 20,354). Not yet used in the hunt |
| **Space spiral** (`space_proof.py`, `gpu_space.py`) | Round 46: no proof by our method, and a search of 4,704 rules tying the two spirals together found none that helps. A 1,958-digit one proven by the general method (ECPP) in 26.5 minutes. A graphics-card program written | On the card: exact, 3.17 tests a second at 35,200 digits, four probable primes of 35,060 to 35,176 digits (56C to 56G passed). Large ones stay probable primes |
| **Tried and not adopted, round 48** | A quadratic multiplier for the proven roof (`gpu_duel.py`), suggested to the user in another chat | 2.3 to 2.6 times the counter with no sieve; level with it from a sieve depth of 1,000 up; behind at 10^9 on very short jobs | Round 14's lesson again. Not measured beyond 10^9 |
| **Round 44** | Lengths 3 × 2^k on the triangular grid (`triangle_transform.py`) | The missing root exists in a field with P³ elements; exact on the processor | Not built for the card; worth at most a third at in-between sizes |

## After round 42

The project is being wrapped up for now. The board after round 32 below still stands for the methods it lists; rounds 33 to 42 added relatives of the spiral formula and a look at pi and patterns.

| Slot | Method | Best result | Status |
|---|---|---|---|
| **Fastest** | Unchanged: the roof formula and, at large sizes, the tuned spiral arithmetic (see the board after round 32) | | |
| **Richest** | Unchanged: the woven formula | | |
| **Most promising, proven primes** | **Spiral formula** with the tuned arithmetic (`gpu_spiral2.py`) | Proven prime of 44,589 digits (round 31); 9.37 tests a second at about 24,000 digits (round 32) | Limited to bands of size and a finite list of candidates per band |
| **New idea, rounds 33 to 36** | **Space spiral**, N = abs(z^L − i·w^L)² (`space_spiral.py`, `space_spiral2.py`, `space_spiral3.py`) | As rich as the spiral formula; thousands of times the candidates; the same fast arithmetic with a carry capped at three passes (no wrong verdict in 4,870 tests); sieve works | Small numbers only, no graphics-card program. No proof: probable primes only (42D). The shape is rigid (thirteen bendings). A Gaussian version of the classical two-base family; not found in one search |
| **New idea, rounds 37 to 39** | **Step-changing spiral**, N = abs(z(z+1)…(z+m−1) − i)² (`step_spiral.py`, `step_proof.py`, `gpu_step.py`) | Dodges the small primes by construction; proof with y² = x³ − x; proven primes of 3,041 and 8,448 digits; on the card 3.4 times GMP after tuning | No fast arithmetic. z = 1 is (m!)² + 1, proven by others past a million digits. 49E (20,000 digits) was running when this was written |
| **Rounds 40 to 42** | Pi, patterns and Riemann's waves (`pi_and_primes.py`, `pattern_hunt.py`, `wave_cost.py`) | Pi from the primes to 9 digits; no pattern among thirteen beats chance; a wave is worth about a quarter of a bit | Classical, checked here; nothing cheaper than testing found |

## After round 32

| Slot | Method | Best result | Status |
|---|---|---|---|
| **Fastest** | **Roof formula**, N = 2^b − (n² + n + A), on the GPU (`gpu_under.py`) | 7.9 million primes a second at 78 digits, 2.9 million at 106, 230,000 at 184, 34,700 at 309 (2.06, 2.13, 1.46 and 1.52 times the previous champion). **About 250 a second at 1,002 digits** (round 15). At 2,004, 5,010 and 10,019 digits it runs 2,534, 99 and 8.6 tests a second and has found three probable primes of 10,019 digits (round 16, `gpu_big.py`) **Round 17: a deep sieve (to a billion) makes it 1.8 to 2.3 times faster again up to 309 digits (15 million primes a second at 78 digits, 500,000 at 184, 60,600 at 309) and 1.3 times at 1,002. With Karatsuba squaring as well, 10,019-digit probable primes now come one every 30 seconds (round 16: one every 158)** | Measured; sampled primes re-checked. Primes are "probable" except the 1,002-digit sample, which PARI proved. Sizes come in steps of about 9.6 digits. Above about 690 digits it switches to a different squaring method, which is 3 times faster at 1,002 digits |
| **Richest** | **Woven formula** (`woven.py`, `gpu_woven.py`) | 15.77 with 111-digit numbers (four shapes); 14.15 with 68 digits (three shapes); 13.96 with 57 digits; 12.27 with 27 digits; 11.31 with 14 to 18 digits | **All five confirmed by class numbers** (`certify_woven.py`, round 15; GRH assumed, as for published records). As polynomials these are generalised Swinnerton-Dyer polynomials (pointed out by an outside review; our two literature searches missed the name). Their use for large Bateman–Horn constants was not found in print, and nothing in print above 7.2 at degree 3 or higher. Not yet seen by a mathematician |
| **Most promising** | Bigger primes with the roof formula | Deep sieve and Karatsuba built and passed in round 17 (`gpu_deep.py`, `gpu_kara.py`): 3.1 times faster squaring at 10,019 digits | Done in rounds 20 to 23 for the proven roof (see the next row), including a sieve to ten trillion and an exact transform squaring that is 3 times faster at 101,108 digits. Round 26 gave the roof formula itself the transform squaring and a sieve stage to 10^12 (`gpu_roof_ntt.py`). Still to try: tuning the fold that now takes a quarter of each step |
| **New idea, round 16** | **Proven roof**, N = 2^b − 3m·2^a + 1 with Proth's theorem (`gpu_proven.py`) | Every prime it finds is proven by the test itself. 4.5 million proven primes a second at 78 digits, 23,600 at 309 | Correct (1,200 sampled primes confirmed by PARI). Missed its target: 0.48 to 0.87 of the roof formula's speed, about level with the dropped mirror method. Kept as a tool, not a champion **up to 309 digits. Rounds 20 to 22 (`gpu_proven_big.py`): with the deep sieve and Karatsuba it is as fast as the roof formula at 10,019 digits (28.7 tests a second), so the proof costs nothing there. Four proven primes of 10,019 digits in 142 seconds; two proven primes of 30,209 digits in one 66-minute batch. All six confirmed by GMP, PARI and PARI's general prover** |
| **New idea, round 27: most promising new idea, small numbers only** | **Spiral formula**, N(z) = abs(z^L − i)² with z = a + bi on the grid (`spiral_lab.py`) | Rich as the factor law predicts; up to 53 digits 101,803 primes, 1,305 times as many as a^16 + 1 but only about twice the older two-base family a^16 + b^16 (52,690; Björn and Riesel 1998), all at equal richness; 300 of 300 primes of 100 to 284 digits proven with a curve whose point count is known; arithmetic in base z carries 19.0 bits per transform word against 12.5 (1.52 times) | Small numbers only: nothing run on the GPU, speed a prediction, no two-dimensional sieve. The first proof step was wrong (36D, 0 of 300); corrected (36D‴). Proof idea known (Abatzoglou, Silverberg, Sutherland and Wong 2016). Deep search (research/10_spiral_prior_art.md): family NOT FOUND, proof, arithmetic and siblings PARTLY; paywalled sources not read; not a claim of novelty. Round 29: the reason it can be proven (the neighbour rule, surely known) works on eight grids, six of them Euler's lucky numbers 2, 3, 5, 11, 17, 41 |
| **Round 30: spiral formula on the graphics card** (`gpu_spiral.py`) | Complex-base arithmetic with one transform of length L, sieve with primes 1 mod 4L, proof on the processor | One batch of 8,192 at L = 4,096 (26.4 minutes): 6 passed, all 6 PROVEN, 23,558 to 24,397 digits. Speed 5.17 tests a second against the roof's 4.23 at the same size: 1.22 times, below the pass mark of 1.3 (39B failed; untuned) | Proofs took 27 to 105 minutes each with random curves (my inefficiency). 39F: the plain curve y² = x³ − x is always right for this family (a consequence of a classical theorem, known in special cases), so no search; (i), (ii) and (iii) passed: the six primes proven again with one curve each (6 curves where the first routine used 33), 4.0 times less processor time |
| **Round 31: about 46,000 digits** | Same program at L = 8,192; proofs with the plain curve | 40A passed (41,388 of 99,720 candidates left, 44,277 to 46,740 digits). 40B passed: one batch of 8,192 took 100.5 minutes and gave one prime, **z = 526 + 24i, 44,589 digits, PROVEN** with one curve in 33 minutes. The longest proven prime of the project | Predicted about 3 in the batch and found 1 (ordinary luck, about one time in five), so the richness at this size rests on one prime |
| **Round 32: the spiral arithmetic, tuned** (`gpu_spiral2.py`) | Three sweeps over the digits folded into their neighbours (packing, unpacking, the multiplication by 3); same mathematics, same verdicts | **9.37 tests a second at about 24,000 digits: 1.82 times the untuned program and 2.26 times the roof formula** (pass marks 1.15 and 1.3). 2.33 against 1.33 at about 46,000 digits | 41A to 41D all passed; the seven proven primes found again. Predicted only 1.2 to 1.35 times. Compared with our own programs only. 39B stays a fail for the program as it then was |
| **New idea next round** | To be chosen | | |

## What counts as ours

- **Woven formula:** built here, but as a polynomial it is a generalised Swinnerton-Dyer polynomial, which our two searches missed. The algebra it uses is textbook; the one-constant-at-a-time covering search and the examples are the new part. A specialist would call it worth a short note.
- **Roof formula:** our combination of a prime-dodging formula with numbers just below a power of two. The cheap arithmetic for such numbers is standard in cryptography. Prior work on the combination has not been searched for.
- **2D formula n² + n + A:** Euler's shape with Lehmer's forcing trick; our constants and GPU code.

## Displaced or dropped

| Method | Why |
|---|---|
| 2D formula + sieve on the GPU | Beaten for speed by the roof formula at every size tested. Still the one to use for an exact size |
| Imaginary mirror method | Dropped by the user: it is the classical Lucas–Lehmer–Riesel test. It worked (proven primes at about 2D's speed) and the code is kept |
| GPU rich-formula search, 3D to 5D | Published families; beaten for richness by the woven formula |
| Constellations on the GPU | Works (2,112 sextuplets of 31 digits a second); not a single-prime method. A record attempt would need days |

## Ideas tried and where they ended up

| Idea | Verdict |
|---|---|
| Rich rows of k·2^n − 1 | More primes per row, no more per test |
| Rich quadratics (2D) | Record-level richness; ties the standard sieve on speed per test |
| Forced small primes | Higher richness at larger sizes; same idea as the 2003 paper, searched much harder |
| Higher dimensions (3D to 6D) | Richness rises with dimension if the shape can dodge every small prime |
| Prime walk | Real pattern (more balanced than chance), no predictive use |
| Constellations | Sieving pays k times over; GPU pipeline about 200 times a CPU sieve |
| Primality test on the GPU | Three orders of magnitude over one CPU core |
| Every dimension on the GPU | 3D ties 2D for speed, 4D is 13% ahead, 5D 13% behind |
| Woven formula | Richest at every size compared; slower than 2D on the GPU |
| Imaginary mirror | The classical record-prime test; proven primes at about 2D's speed; dropped as not new |
| Proven roof | Proofs for free did not quite work: proven primes cost 13% to 52% of the speed |
| FFT squaring with decimals (round 16) | Exact, but 0.03 to 0.31 of schoolbook speed up to 10,019 digits |
| Transform squaring in whole numbers (round 24, `gpu_ntt.py`) | Kept for 30,000 digits and up: 2.3 times faster than the present step at 30,209 digits and 4.1 times at 101,108; whole test 1.6 and 3.0 times faster. Slower at 10,019 digits, where Karatsuba stays |
| Deep sieve (each prime strikes its own multiples, to a billion) | Kept: 1.3 to 2.3 times more primes a second at every size |
| Karatsuba squaring | Kept for 2,000 digits and up: 1.4, 2.7 and 3.1 times faster at 2,004, 5,010 and 10,019 digits |
| Proven roof at large sizes (rounds 20 and 21) | Kept: proven primes of 10,019 and 30,209 digits, at the roof formula's speed |
| Tuning the large-number program (round 22) | Kept: 1.7 times faster at 30,209 and 101,108 digits, mostly from testing 8,192 numbers at once instead of 4,096 |
| Sieve to ten trillion (round 23, `gpu_trillion.py`) | Kept for 30,000 digits and up: removes a further 25% of candidates at a trillion (4 minutes) and 31% at ten trillion (43 minutes); 1.26 times more primes per hour at 30,209 digits, 1.41 at 101,108. Not worth it at 10,019 digits beyond ten billion |
| General proof of a roof prime (round 25, `ecpp_time.py`) | PARI's ECPP on one thread proved roof primes of 309, 617, 1,002 and 2,004 digits, every certificate checked; 2^6656 − 48018522322276049 (2,004 digits) took about 33 minutes. Time grows like digits^3.9, so 10,019 digits would take about 10 to 22 days: not attempted |
| Roof formula at 30,209 digits (round 26, `gpu_roof_ntt.py`) | Kept: the roof formula itself with the transform squaring and a sieve stage from 10^9 to 10^12. 3.22 tests a second at 30,209 digits (the proven shape: 2.80). Correct on 20,000 and 2,000 candidates and against the round 17 program on 4,096 (35A(iii′)); 35A itself failed on the letter because round 17 had tested other candidates. The sieve stage passed its test (35C: no wrong strike, 25.1% removed at 30,209 digits against 25%). The 30,209-digit hunt (35D) was still running when this was written |
| Spiral formula (round 27, `spiral_lab.py`) | Most promising new idea, on small numbers only; see the board above |
| Faster prime maker (round 28, `gpu_wheel.py`) | Wheel on 2, 3, 5 (one byte per 30 numbers), pattern of 7, 11, 13 copied in. Exactly the same primes (37A passed: counts to 10^12 and three slices identical). Fair timing (37B): 3.3 s against 23.2 s for the primes of 10^9 to 10^11, 7.1 times faster (predicted 2 to 3). The roof formula's sieve strikes the same candidates with it (37C). Break-even depths unchanged for a single batch |
| Neighbour rule and sibling grids (round 29, `neighbour_lab.py`) | The curve point counts modulo N = Norm(π) are the norms of π's neighbours (38A, 900 of 900). Factor law on all nine grids (38B). Eight sibling spiral formulas, not nine: on x² + 2y² the formula always factors (38C failed as written); 800 of 800 primes proven on the eight (38C′). Below 10^40 at L = 8: about 31,000 primes on the eight grids against 6,788 on the square one. The rule is surely textbook material |
| Combining rich and cheap | Not built: the sieve test (round 14) says it could not raise primes per test, only shorten the sieve |
| Roof formula | Fastest: cheaper arithmetic from the shape of the numbers |

## Lessons about the GPU (learned the hard way, three times)

- Code with fewer multiplications on paper can be several times slower. What matters most is keeping each thread's working array small and reducing as you go.
- NVIDIA's runtime compiler crashes on one of our sources at exactly one number size; `gpu_factory.py` works round it.
- For very long numbers the working arrays must live in ordinary GPU memory, stored so that neighbouring threads read neighbouring memory; only small pieces (up to 1,600 limbs) go in each thread's private memory (round 21).
- Working out where a prime strikes is nearly free on the card (37.6 billion primes in 8 seconds); making the primes is the cost (round 23).
- Time each setting in a fresh run of the program. Timings taken one after another in the same run disagreed by a factor of two at 101,108 digits (round 22).

## Written up

- `report/Prime_project_paper.docx`: the mathematics paper. `report/Prime_project_plain_summary.docx`: the same story with no mathematics. Rebuild both with `python make_figures.py` then `node build_paper.js` in `report/`.
- `github_release/`: the folder for the public repository, made by `python tools/make_release.py` (no downloaded papers, no personal paths).

## Round 18: checks, not new methods

- Fair race against GMP on all 12 processor threads: the graphics card is 341, 115, 60 and 26 times faster at 78, 309, 1,002 and 5,010 digits, with identical verdicts on 3.1 million candidates.
- Repeat timings vary by under 2%.
- References checked and corrected; a short search found no earlier use of the roof formula's combination; a possible second route to verifying the 69-digit formula (Bach's bound) needs one more source.
- The paper now covers only the three main methods; the side experiments are in its Appendix F.

## Round 19: the 69-digit 2D formula

- Under the Extended Riemann Hypothesis its richness is between 11.66 and 11.70 (paper scale 5.8325 to 5.8515), from a theorem of Bach as sharpened by te Riele and Williams (`bach_bound.py`). The published record is 11.31 (5.6573), which rests on the same hypothesis. So on equal terms ours is higher. Not yet checked by anyone independent.
- The exact class-number calculation is still running and is left running.

## Rounds 20 to 25: proven primes of 10,000 digits and more

- Round 20: the proven roof with the deep sieve and Karatsuba found four proven primes of 10,019 digits in 142 seconds: 2^33280 − n·2^16640 + 1 for n = 11169, 46473, 129633, 146646.
- Round 21: rebuilt for much longer numbers, with progress saved to disk. Two proven primes of 30,209 digits: 2^100352 − 126231·2^50176 + 1 and 2^100352 − 135546·2^50176 + 1. The batch took 66 minutes against a target of 60, so that test is recorded as a fail on the clock.
- Round 22: tuning only. 1.03 to 1.74 tests a second at 30,209 digits; 0.044 to 0.075 at 101,108 digits (1.70 times).
- Round 23: the sieve carried on from a billion to ten trillion (`gpu_trillion.py`). Prime counts exact at every stage; every strike checked with GMP. A batch of 4,096 sieved candidates of 10,019 digits gave 10 proven primes (round 20's gave 4), six of them new: n = 151959, 175284, 185514, 188625, 195123, 206886.
- Round 24: squaring by an exact transform modulo 2^64 − 2^32 + 1 (`gpu_ntt.py`, wired in by `gpu_proven_ntt.py`). Exact on 6,003 test squares; same verdicts and the same ten primes as before. 0.075 to 0.221 tests a second at 101,108 digits (about 3 times); 1.74 to 2.80 at 30,209 digits.
- Round 25: a general proof (ECPP, PARI's `primecert`, one thread) for primes of the roof formula itself, which have no special shape. Proved 2^6656 − 48018522322276049 (2,004 digits) in about 33 minutes; certificates for it and for a 1,002-digit roof prime are in `results/ecpp_cert_6656.json` and `results/ecpp_cert_3328.json`. Extrapolated to 10,019 digits: about 10 to 22 days, above the 7-day mark (34B failed, as predicted). The 10,019-digit proof (34C) was not attempted: the user decided not to wait days for it.
- A prime of 100,000 digits would now take about 5.9 hours of continuous running on average, sieving included (40 after round 21, 23.5 after round 22, 16.6 after round 23). One batch takes 10.3 hours and has an 85% chance of a prime. **Not started: the user has put it aside for now.** A million digits is out of reach of this program.

## Rounds 26 and 27

- Round 26: the roof formula itself at 30,000 digits (`gpu_roof_ntt.py`): the framework of `gpu_proven_big.py` with the roof's own fold, a Fermat test to base 3, the transform squaring and a new sieve stage from 10^9 to 10^12 (64-bit Tonelli–Shanks). 35A failed on the letter (part iii compared different candidates; the mistake was in the test), 35A(iii′) passed: identical verdicts to round 17's program on the same 4,096 candidates, its nine primes pass, eight found and confirmed by PARI. 35B passed: 3.22 tests a second at 30,209 digits. 35C passed. 35D (one batch of 30,209-digit candidates) was still running when this was written.
- Round 27: the spiral formula on small numbers (`spiral_lab.py`). 36A, 36B, 36C and 36E passed; 36D failed (0 of 300: the proof step asked for a point order that cannot exist), 36D′ and 36D″ failed on the letter (299 of 300; the miss is 6912^64 + 1 on the axis), 36D‴ passed (300 of 300, no composite). Literature check: the proof idea is known; the family was not found.

## Rounds 28 and 29, and the deep search

- Round 28: a faster prime maker (`gpu_wheel.py`). 37A, 37B (7.1 times faster) and 37C passed.
- Round 29: the neighbour rule (`neighbour_lab.py`). 38A and 38B passed on all nine grids; 38C failed as written (the grid x² + 2y² has no primes); 38C′ passed on the other eight. 38D measured: the triangular grid is the most productive, x² + xy + 2y² the richest.
- Deep prior-art search for the spiral formula: family not found; proof, arithmetic and siblings partly known. Correction: the two-base family a^16 + b^16 has 52,690 primes in the range where the spiral has 101,803 (36F), so the spiral gives about twice as many, not 1,300 times; what separates it is the proof. The authors of the 2016 paper could settle novelty.
- Outside review: woven polynomials are generalised Swinnerton-Dyer polynomials; the paper and summary now say so.

## Rounds 30 to 32

- Round 30 (`gpu_spiral.py`): 39A passed (arithmetic exact to 23,959 digits; verdicts equal GMP's), 39C passed (sieve at L = 4,096: 86,379 of 199,466 left, share 0.4331 against 0.4334), 39E passed (division-free proof, 300 of 300), 39B FAILED (1.22 times the roof formula's tests per second; pass mark 1.3, predicted 1.5), 39D passed (six proven primes of about 24,000 digits from one batch).
- 39F (`spiral_proof.py`): the curve y² = x³ − x always has (a² + b²)^L points for a prime of the family. (i) 474 of 474 small primes, (ii) 300 of 300 proven with one curve each, no composite; (iii) the six re-proven with one curve each, 4.0 times less processor time. Known in special cases (Ruiz Duarte 2017 for p²·16^n + 1; Denomme and Savin 2008 for Fermat numbers); ours is only noticing that it covers the whole family.
- Round 31: 40A passed (sieve at L = 8,192); 40B passed (one batch of 8,192 in 100.5 minutes: one prime, z = 526 + 24i, 44,589 digits, proven in 33 minutes; about 3 were predicted).
- Round 32 (`gpu_spiral2.py`): 41A passed (800 steps exact), 41B passed (22,000 verdicts equal GMP's), 41C passed (the seven proven primes found again; 320 verdicts equal the untuned routine's), 41D passed (9.37 tests a second against 5.14 untuned and 4.15 for the roof formula).
- 2 December 2026: the programs were sorted into `formulas/`, `gpu/`, `checks/` and `tools/` (see `FILES.md`), and a local control panel was added (`Start control panel.bat`, `panel/`). Program names on this board are bare names; `FILES.md` gives the folder.
- Round 26 finished: 35D passed, six roof probable primes of 30,209 digits in one batch, each confirmed by GMP and BPSW.

## Rounds 33 to 42

- Round 33 (`space_spiral.py`): the space spiral. 42A, 42B, 42B′ passed; 42C failed (carries that never settle), 42C′ failed by one candidate (a carry flipping sign for ever), 42D failed as predicted (no proof).
- Round 34 (`space_spiral2.py`): 43A to 43F passed: a carry capped at three passes, the band up to 0.4 to 0.5, a sieve, the quarter-turn is forced (without it the number always splits), the triangular and four-dimensional grids no richer.
- Round 35 (`triangle_between.py`): 44A failed on the letter (only 226 numbers exist at L = 24), the law held; 44B passed. Needs a different transform prime.
- Round 36 (`space_spiral3.py`): thirteen bendings; 45D, 45E (pi/6), 45G, 45H, 45J passed; the rest failed, among them 45E (pi/5) where I predicted a pass. Pi fits only as the angle.
- Round 37 (`step_spiral.py`): 46A, 46B, 46D, 46F, 46G passed; 46C failed on the letter (my explanation of the dodge was incomplete), 46E failed.
- Round 38 (`step_proof.py`): 48A to 48C passed; proven primes of 3,041 and 8,448 digits.
- Round 39 (`gpu_step_sieve.py`, `gpu_step.py`): 49A to 49C passed; 49D failed as run (1.6 times GMP; 3.4 after changing the batch size); 49E passed (see rounds 43 to 48 below).
- Rounds 40 to 42 (`pi_and_primes.py`, `pattern_hunt.py`, `wave_cost.py`): 50A, 50B, 51A, 51B, 51C, 51D′, 52C passed; 50C, 51D, 51E, 52A, 52B failed. All classical.
- Literature: `research/11_space_spiral_prior_art.md` and `research/12_step_spiral_prior_art.md`. Nothing here is claimed as new.

## Rounds 43 to 48

- Round 43 (`gpu_spiral_wide.py`): 53A to 53E all passed. The spiral formula at any size; a proven prime of 35,061 digits.
- Round 39, finished: 49E, seven proven step-changing primes of 20,551 to 21,032 digits. The program's own flag said FAIL because it timed all seven proofs against three hours; the test asked for one (72 minutes). Corrected by hand, with the program's value kept.
- Round 44 (`triangle_transform.py`): 54A to 54C passed, processor only.
- Round 45 (`mclaughlin.py`, `gpu_step2.py`): 55A to 55C passed; 55D failed (about 1.5 times, where 2 was asked at the smaller size).
- Round 46 (`space_proof.py`, `gpu_space.py`): 56A failed as predicted (no lock gives a proof); 56B passed (ECPP on a 1,958-digit space-spiral prime); 56C to 56G passed: the space spiral on the card is exact, 0.99 of the two-word spiral's speed, and gave four probable primes of 35,060 to 35,176 digits.
- Round 47: an outside review by another AI system. Fixed: the README's mixed scales, two missing files, an uncheckable test count (`TEST_TALLY.md`), and an empty check; 57A (all 4,096 of the 10,019-digit candidates re-tested) passed.
- Round 48 (`gpu_duel.py`): 58A passed; 58B failed on the letter; 58B′ passed; 58C to 58F: the quadratic multiplier is not better than the counter. Two of my own test designs were faulty and were re-run (recorded).

- Round 49 (`roof_fold.py`, `gpu_duel.py`): ideas from three notes written in another chat. 59A passed; 59B and 59C (the speeds claimed there) not reproduced, though the fold is 2.5 times GMP on a processor; 59D (linear CRT wheel) level with the counter, not adopted; 59E (the multiplications by 3) 1.1% of a test, not worth pursuing.
- Round 50 (`bench_established.py`): against PRST and PFGW on this PC's processor. 60A passed (both confirm our primes). 60C failed: our proven roof does 0.45, 0.52 and 0.74 of PRST's rate at 10,019, 30,209 and 101,108 digits. 60D: the tuned spiral is level (1.17), the two-word spiral just behind (0.78). **On speed, for plain proven primes, the established program is the better tool; what we keep is the spiral family and the record of what does not work.**
- Round 51 (`roof_slot.py`, `gpu_roof_slot.py`, `gpu_mulrate.py`): the roof squared like a spiral, with no fold and half the transform work. Exact (61A, 61A′, 61B). About twice the old roof program (61C) and level with PRST (61D); 5 proven primes of about 26,500 digits (61E). Then: card and processor at once give 1.91 times the better alone (61G); a sieve over exponents to 10^11 or 10^12 gives 19% and 31% more primes an hour (61H); seven passes over memory, +6 to 9% (61I); lengths 5 × 2^a exact and 1.4 times at 60,206 digits (61L). Failed: 61F (level, not ahead, at 197,000 and 394,000 digits as the program then stood) and 61M (a 32-bit transform is slower, though the multiplication is 4.5 times faster, 61J).
- Round 52 (going back through everything; first items): 62A, the new roof at 10,019 digits does 49.3 tests a second where the old one does 22.2. 62D′: sorting each batch by multiplier, +5 to 34%, at no cost. **The proven roof now stands at 0.90 at 10,019, 1.07 at 26,551, 1.43 at 101,108, 1.43 at 196,693, 1.38 at 393,989 digits against the established program (PRST = 1): level to 27,000 digits, about 1.4 times from 100,000 to 400,000.** A second batch with everything on found 12 proven primes of about 26,000 digits (a lucky batch; about 21 an hour is the fair figure). 62E: the 5 × 2^a lengths with the folded passes, 1.43 times the next power of two at 60,206 digits (1.29 tests a second). 62H: a whole batch at 60,000 digits gave two proven primes of 60,029 and 60,381 digits, the project's longest. 62I: the faster prime maker of round 27 wired into the deep sieve, a trillion in 128 seconds (336 before). 62J failed by a hair: our own processor program beside the card adds 7.6% (8% asked). The 69-digit class-number job was stopped on 3 December at the user's word. On 3 December the user asked for the public repository and the paper to be cut down to the main results (`tools/make_slim_release.py`, `report/slim/`); this file and the full record stay on the PC and in the tagged version. Open, not started: 62B (deeper sieve for the spiral).

## Open

- The 10,019-digit primes of the roof formula itself (fifteen distinct ones so far, after round 26) are probable primes. With PARI's ECPP on one thread a proof would take about 10 to 22 days (round 25); the largest roof prime proven so far has 2,004 digits. The proven primes above are of the special proven-roof shape.
- The deep sieve is wired into the roof formula and the large proven-roof program; the sieve to ten trillion only into the latter. The 2D and woven programs still use the old sieve.
- All three items of the user's list (tuning, deeper sieve, transform squaring) are done.
- Tune the spiral program (packing, unpacking and carries cost more than the roof's fold) and see whether it reaches 1.3 times the roof formula.
- Ask one of the authors of the 2016 paper whether the spiral family (fixed exponent, base over the grid) is known.
- The fold below the roof now takes about a quarter of each step at 101,108 digits and has never been tuned.
- Where the transform squaring overtakes Karatsuba (between 10,000 and 30,000 digits) has not been located.
- The sieve to ten trillion spends nearly all its time making primes; a faster prime sieve (wheel, bit packing) would make it worth going deeper.

- The 69-digit class-number calculation started in round 3 is still running (it would give the exact value; the range above does not depend on it).
- A record attempt on 14- to 16-prime clusters would need days of GPU time; not started.
