# The board

Rule (set by the user, 2026-12-01): keep the **fastest** method, the **richest** method, the **most promising** one, and try **one new idea** each round. Methods that turn out not to be ours are dropped.

## After round 24

| Slot | Method | Best result | Status |
|---|---|---|---|
| **Fastest** | **Roof formula**, N = 2^b − (n² + n + A), on the GPU (`gpu_under.py`) | 7.9 million primes a second at 78 digits, 2.9 million at 106, 230,000 at 184, 34,700 at 309 (2.06, 2.13, 1.46 and 1.52 times the previous champion). **About 250 a second at 1,002 digits** (round 15). At 2,004, 5,010 and 10,019 digits it runs 2,534, 99 and 8.6 tests a second and has found three probable primes of 10,019 digits (round 16, `gpu_big.py`) **Round 17: a deep sieve (to a billion) makes it 1.8 to 2.3 times faster again up to 309 digits (15 million primes a second at 78 digits, 500,000 at 184, 60,600 at 309) and 1.3 times at 1,002. With Karatsuba squaring as well, 10,019-digit probable primes now come one every 30 seconds (round 16: one every 158)** | Measured; sampled primes re-checked. Primes are "probable" except the 1,002-digit sample, which PARI proved. Sizes come in steps of about 9.6 digits. Above about 690 digits it switches to a different squaring method, which is 3 times faster at 1,002 digits |
| **Richest** | **Woven formula** (`woven.py`, `gpu_woven.py`) | 15.77 with 111-digit numbers (four shapes); 14.15 with 68 digits (three shapes); 13.96 with 57 digits; 12.27 with 27 digits; 11.31 with 14 to 18 digits | **All five confirmed by class numbers** (`certify_woven.py`, round 15; GRH assumed, as for published records). Two literature searches found no prior record of the construction, and nothing in print above 7.2 at degree 3 or higher. Not yet seen by a mathematician |
| **Most promising** | Bigger primes with the roof formula | Deep sieve and Karatsuba built and passed in round 17 (`gpu_deep.py`, `gpu_kara.py`): 3.1 times faster squaring at 10,019 digits | Done in rounds 20 to 23 for the proven roof (see the next row), including a sieve to ten trillion and an exact transform squaring that is 3 times faster at 101,108 digits. Still to try: tuning the fold that now takes a quarter of each step; the transform squaring for the roof formula itself |
| **New idea, round 16** | **Proven roof**, N = 2^b − 3m·2^a + 1 with Proth's theorem (`gpu_proven.py`) | Every prime it finds is proven by the test itself. 4.5 million proven primes a second at 78 digits, 23,600 at 309 | Correct (1,200 sampled primes confirmed by PARI). Missed its target: 0.48 to 0.87 of the roof formula's speed, about level with the dropped mirror method. Kept as a tool, not a champion **up to 309 digits. Rounds 20 to 22 (`gpu_proven_big.py`): with the deep sieve and Karatsuba it is as fast as the roof formula at 10,019 digits (28.7 tests a second), so the proof costs nothing there. Four proven primes of 10,019 digits in 142 seconds; two proven primes of 30,209 digits in one 66-minute batch. All six confirmed by GMP, PARI and PARI's general prover** |
| **New idea next round** | To be chosen | | |

## What counts as ours

- **Woven formula:** built here. Two searches found nothing like it in print. The algebra it uses is textbook; the one-constant-at-a-time covering search and the examples are the new part. A specialist would call it worth a short note.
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
- `github_release/`: the folder for the public repository, made by `python make_release.py` (no downloaded papers, no personal paths).

## Round 18: checks, not new methods

- Fair race against GMP on all 12 processor threads: the graphics card is 341, 115, 60 and 26 times faster at 78, 309, 1,002 and 5,010 digits, with identical verdicts on 3.1 million candidates.
- Repeat timings vary by under 2%.
- References checked and corrected; a short search found no earlier use of the roof formula's combination; a possible second route to verifying the 69-digit formula (Bach's bound) needs one more source.
- The paper now covers only the three main methods; the side experiments are in its Appendix F.

## Round 19: the 69-digit 2D formula

- Under the Extended Riemann Hypothesis its richness is between 11.66 and 11.70 (paper scale 5.8325 to 5.8515), from a theorem of Bach as sharpened by te Riele and Williams (`bach_bound.py`). The published record is 11.31 (5.6573), which rests on the same hypothesis. So on equal terms ours is higher. Not yet checked by anyone independent.
- The exact class-number calculation is still running and is left running.

## Rounds 20 to 24: proven primes of 10,000 digits and more

- Round 20: the proven roof with the deep sieve and Karatsuba found four proven primes of 10,019 digits in 142 seconds: 2^33280 − n·2^16640 + 1 for n = 11169, 46473, 129633, 146646.
- Round 21: rebuilt for much longer numbers, with progress saved to disk. Two proven primes of 30,209 digits: 2^100352 − 126231·2^50176 + 1 and 2^100352 − 135546·2^50176 + 1. The batch took 66 minutes against a target of 60, so that test is recorded as a fail on the clock.
- Round 22: tuning only. 1.03 to 1.74 tests a second at 30,209 digits; 0.044 to 0.075 at 101,108 digits (1.70 times).
- Round 23: the sieve carried on from a billion to ten trillion (`gpu_trillion.py`). Prime counts exact at every stage; every strike checked with GMP. A batch of 4,096 sieved candidates of 10,019 digits gave 10 proven primes (round 20's gave 4), six of them new: n = 151959, 175284, 185514, 188625, 195123, 206886.
- Round 24: squaring by an exact transform modulo 2^64 − 2^32 + 1 (`gpu_ntt.py`, wired in by `gpu_proven_ntt.py`). Exact on 6,003 test squares; same verdicts and the same ten primes as before. 0.075 to 0.221 tests a second at 101,108 digits (about 3 times); 1.74 to 2.80 at 30,209 digits.
- A prime of 100,000 digits would now take about 5.9 hours of continuous running on average, sieving included (40 after round 21, 23.5 after round 22, 16.6 after round 23). One batch takes 10.3 hours and has an 85% chance of a prime. **Not started: the user has put it aside for now.** A million digits is out of reach of this program.

## Open

- The 10,019-digit primes of the roof formula itself (ten distinct ones so far) are probable primes; they cannot be proved here. The proven primes above are of the special proven-roof shape.
- The deep sieve is wired into the roof formula and the large proven-roof program; the sieve to ten trillion only into the latter. The 2D and woven programs still use the old sieve.
- All three items of the user's list (tuning, deeper sieve, transform squaring) are done.
- The fold below the roof now takes about a quarter of each step at 101,108 digits and has never been tuned.
- Where the transform squaring overtakes Karatsuba (between 10,000 and 30,000 digits) has not been located.
- The sieve to ten trillion spends nearly all its time making primes; a faster prime sieve (wheel, bit packing) would make it worth going deeper.

- The 69-digit class-number calculation started in round 3 is still running (it would give the exact value; the range above does not depend on it).
- A record attempt on 14- to 16-prime clusters would need days of GPU time; not started.
