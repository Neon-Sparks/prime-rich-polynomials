# The board

Rule (set by the user, 2026-12-01): keep the **fastest** method, the **richest** method, the **most promising** one, and try **one new idea** each round. Methods that turn out not to be ours are dropped.

## After round 19

| Slot | Method | Best result | Status |
|---|---|---|---|
| **Fastest** | **Roof formula**, N = 2^b − (n² + n + A), on the GPU (`gpu_under.py`) | 7.9 million primes a second at 78 digits, 2.9 million at 106, 230,000 at 184, 34,700 at 309 (2.06, 2.13, 1.46 and 1.52 times the previous champion). **About 250 a second at 1,002 digits** (round 15). At 2,004, 5,010 and 10,019 digits it runs 2,534, 99 and 8.6 tests a second and has found three probable primes of 10,019 digits (round 16, `gpu_big.py`) **Round 17: a deep sieve (to a billion) makes it 1.8 to 2.3 times faster again up to 309 digits (15 million primes a second at 78 digits, 500,000 at 184, 60,600 at 309) and 1.3 times at 1,002. With Karatsuba squaring as well, 10,019-digit probable primes now come one every 30 seconds (round 16: one every 158)** | Measured; sampled primes re-checked. Primes are "probable" except the 1,002-digit sample, which PARI proved. Sizes come in steps of about 9.6 digits. Above about 690 digits it switches to a different squaring method, which is 3 times faster at 1,002 digits |
| **Richest** | **Woven formula** (`woven.py`, `gpu_woven.py`) | 15.77 with 111-digit numbers (four shapes); 14.15 with 68 digits (three shapes); 13.96 with 57 digits; 12.27 with 27 digits; 11.31 with 14 to 18 digits | **All five confirmed by class numbers** (`certify_woven.py`, round 15; GRH assumed, as for published records). Two literature searches found no prior record of the construction, and nothing in print above 7.2 at degree 3 or higher. Not yet seen by a mathematician |
| **Most promising** | Bigger primes with the roof formula | Deep sieve and Karatsuba built and passed in round 17 (`gpu_deep.py`, `gpu_kara.py`): 3.1 times faster squaring at 10,019 digits | Next: 20,000 to 30,000 digits with the same tools, then an FFT squaring written as one fast routine for sizes above that |
| **New idea, round 16** | **Proven roof**, N = 2^b − 3m·2^a + 1 with Proth's theorem (`gpu_proven.py`) | Every prime it finds is proven by the test itself. 4.5 million proven primes a second at 78 digits, 23,600 at 309 | Correct (1,200 sampled primes confirmed by PARI). Missed its target: 0.48 to 0.87 of the roof formula's speed, about level with the dropped mirror method. Kept as a tool, not a champion |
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
| FFT squaring | Exact, but 0.03 to 0.31 of schoolbook speed up to 10,019 digits |
| Deep sieve (each prime strikes its own multiples, to a billion) | Kept: 1.3 to 2.3 times more primes a second at every size |
| Karatsuba squaring | Kept for 2,000 digits and up: 1.4, 2.7 and 3.1 times faster at 2,004, 5,010 and 10,019 digits |
| Combining rich and cheap | Not built: the sieve test (round 14) says it could not raise primes per test, only shorten the sieve |
| Roof formula | Fastest: cheaper arithmetic from the shape of the numbers |

## Lessons about the GPU (learned the hard way, three times)

- Code with fewer multiplications on paper can be several times slower. What matters most is keeping each thread's working array small and reducing as you go.
- NVIDIA's runtime compiler crashes on one of our sources at exactly one number size; `gpu_factory.py` works round it.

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

## Open

- The 10,019-digit primes (ten distinct ones so far) are probable primes; they cannot be proved here.
- The deep sieve is only wired into the roof formula. The 2D, woven and proven-roof programs still use the old sieve.
- The new idea for the next round has not been chosen.

- The 69-digit class-number calculation started in round 3 is still running (it would give the exact value; the range above does not depend on it).
- A record attempt on 14- to 16-prime clusters would need days of GPU time; not started.
