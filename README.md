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
| Woven polynomials (ours): degree 4, 8, 16 | Bateman–Horn constants 12.27, 14.15, 15.77 | Confirmed through class numbers of the quadratic subfields (GRH). No comparable published values found for degree ≥ 3; novelty not established |
| Sieve against prime-rich polynomial | After sieving to 100,000 every source has richness 19.2 to 21.3 (theory: 20.5) | A rich polynomial gives no more primes per test. This is the main negative result |
| Roof formula (ours as a combination): N = 2^b − (n² + n + A) | With a sieve to a billion: 15 million probable primes a second at 78 digits, 60,600 at 309, about 300 at 1,002 | 50 of 50 sampled 1,002-digit outputs proved prime by PARI |
| Proven roof: N = 2^b − 3m·2^a + 1 with Proth's theorem | Proven primes at 0.48 to 0.87 of the roof formula's rate up to 309 digits | Correct; missed its speed target |
| Proven roof at large sizes (`gpu_proven_big.py`) | Four proven primes of 10,019 digits in 142 seconds (2^33280 − n·2^16640 + 1, n = 11169, 46473, 129633, 146646), at the roof formula's speed. Two proven primes of 30,209 digits (2^100352 − n·2^50176 + 1, n = 126231, 135546) in one 66-minute batch | Proved by Proth's theorem; each proof repeated on the CPU with GMP and PARI, and PARI's `isprime` agrees. After tuning: 1.74 tests a second at 30,209 digits and 0.075 at 101,108 digits (not attempted) |
| Sieve to ten trillion (`gpu_trillion.py`) | Carries the sieve from 10^9 to 10^13 on the GPU without storing the primes: 4 minutes to 10^12, 43 minutes to 10^13. Removes 24.9% and 30.8% of the remaining candidates (theory 25.0% and 30.8%). Expected time per 101,108-digit prime falls from 23.5 to 16.6 hours, sieve included. A batch of 4,096 sieved candidates of 10,019 digits held 10 proven primes | Prime counts equal π(x) exactly at 10^10, 10^11, 10^12 and 10^13; every strike confirmed with GMP |
| Transform squaring (`gpu_ntt.py`, `gpu_proven_ntt.py`) | Squaring by an exact number-theoretic transform modulo 2^64 − 2^32 + 1, one GPU thread per candidate, five stages per pass. Whole test about 3 times faster at 101,108 digits (0.221 tests a second) and 1.6 times at 30,209; slower at 10,019. With the sieve to 10^13, about 5.9 hours expected per 101,108-digit prime (not attempted) | Exact on 6,003 squares against Python; same verdicts and same primes as the Karatsuba program |
| Larger sizes, roof formula | With Karatsuba squaring: 3,395, 258 and 27.5 tests a second at 2,004, 5,010 and 10,019 digits. With the deep sieve as well, one probable prime of 10,019 digits every 30 seconds | Probable primes only. A first FFT squaring is exact but slower than schoolbook squaring up to 10,019 digits |

Of 79 pre-registered tests, 65 passed and 14 failed. The failures are reported in the paper and in `TESTS.md`.

## What is and is not claimed

- "Certified" means computed from class numbers with PARI's `quadclassunit`, which assumes GRH, as the published records do.
- "Numerical" means a truncated Euler product cross-checked by counting primes.
- Primes from speed runs are probable primes (one Fermat test) unless a proof is stated. The primes of the proven roof are proved by Proth's theorem, and anyone can repeat each proof with one modular exponentiation.
- Early GPU-against-CPU ratios use one core of Python as the baseline. Measured against GMP on all 12 processor threads, on the same candidates, the GPU is 341, 115, 60 and 26 times faster at 78, 309, 1,002 and 5,010 digits.
- The woven construction uses textbook algebra. Two limited literature searches found no earlier use of it for this purpose. No mathematician has reviewed it.
- The programs, the computations and the text were produced with the assistance of an AI system (Claude, Anthropic) working under the author's direction.

## Checks wanted

Nobody independent has checked this work. Please report anything you find, right or wrong, at https://github.com/Neon-Sparks/prime-rich-polynomials/issues. `VERIFY.md` lists the claims that most need checking and how to check each one; the quickest takes about a minute with PARI/GP and no graphics card (`gp -q verify_bach.gp`).

## Running it

Requirements: Windows or Linux, Python 3.13, an NVIDIA graphics card with a current driver.

```
pip install -r requirements.txt
```

Every program checks its own test and prints PASS or FAIL. Results are written to `results/`.

```
python gpu_quadratics.py selftest        # the search engine
python gpu_quadratics.py run 53          # every A below 3.26e19, about 5 minutes
python certify.py 7973353767905339111    # class-number certification
python certify_woven.py                  # woven polynomials through class numbers
python gpu_under.py selftest             # the roof formula
python gpu_under.py find 300 5           # print five 300-digit probable primes
python gpu_proven.py find 300 5          # print five 300-digit proven primes
python gpu_big.py bench                  # 2,004 to 10,019 digits (about 40 minutes, most of it Python re-checking)
python gpu_deep.py find 300 5            # the same with the deep sieve (first run builds a 200 MB list of primes)
python gpu_kara.py find 1040 3           # 10,019-digit probable primes: deep sieve and Karatsuba
python gpu_proven_big.py selftest        # the proven roof at large sizes
python gpu_proven_big.py hunt 1040 3     # proven primes of 10,019 digits (a few minutes)
python gpu_proven_big.py hunt 3136 1 120 # proven primes of 30,209 digits (one batch of 8,192, about 80 minutes)
python gpu_trillion.py selftest          # the sieve beyond a billion: prime count and striking positions
python gpu_trillion.py run 1e12          # sieve three sizes to a trillion (about 5 minutes after start-up)
python gpu_trillion.py hunt 1040         # test one batch of the sieved 10,019-digit candidates
python gpu_ntt.py selftest               # the transform squaring against Python
python gpu_proven_ntt.py selftest        # the proven roof with the transform squaring: same verdicts, same primes
python gpu_proven_ntt.py rate 10496      # tests per second at 101,108 digits (about 2 minutes)
```

Appendix D of the paper lists the command for every table.

To rebuild the two documents (needs Node.js and `npm install` inside `report/`):

```
cd report
python make_figures.py
node build_paper.js
```

## Layout

| Path | Contents |
|---|---|
| `gpu_quadratics.py` | Two-sided (doubly-focused) enumeration on the GPU; forced-prime mode |
| `certify.py`, `bach_bound.py`, `check_constant.py` | Class-number certification for quadratics; the ERH interval; an independent Euler product |
| `verify_bach.gp` | The ERH interval again in plain PARI/GP, for anyone who wants to check it |
| `families.py`, `cubic3d.py`, `gpu_families.py` | Cyclic families of degree 3 to 6 |
| `sixd.py`, `woven.py`, `woven2.py`, `gpu_woven.py`, `certify_woven.py` | Woven polynomials: construction, searches, certification |
| `sieve_compare.py`, `primetool.py` | Sieve against richness; CPU benchmark |
| `gpu_factory.py` | GPU sieve and Fermat test for n² + n + A and other polynomials |
| `gpu_under.py`, `gpu_proven.py`, `gpu_big.py`, `check_big.py` | Roof formula; its proven variant; large sizes and the FFT prototype |
| `gpu_deep.py`, `gpu_kara.py` | Sieve to a billion on the GPU; Karatsuba squaring |
| `gpu_proven_big.py`, `tune_proven.py` | The proven roof at 10,000 digits and more, with checkpoints; the tuning measurements |
| `gpu_trillion.py` | The sieve carried on from a billion to ten trillion |
| `gpu_ntt.py`, `gpu_proven_ntt.py` | Squaring by an exact transform; the proven roof using it |
| `cpu_race.py` | The race against GMP on the CPU; repeat timings |
| `riesel_plane.py`, `primewalk.py`, `tuples.py`, `gpu_mirror.py` | Other experiments |
| `visuals.py`, `woven_visual.py`, `roof_visual.py`, `dashboard_data.py` | Pictures and summary tables |
| `results/` | One JSON file per run, and the pictures |
| `research/` | Notes from the literature searches |
| `report/` | The two documents and the scripts that build them |

## Not included

- The paper of Jacobson and Williams (Math. Comp. 72, 2003), which the project's comparisons rely on, is copyrighted and is not redistributed here. The same goes for te Riele and Williams (Experiment. Math. 12, 2003), from which the bound in `bach_bound.py` is taken.
- `results/riesel_plane.npz` and `results/primes_to_*.npy` (caches that the programs recreate).

## Licence

The programs are released under the GNU General Public License, version 3 or later (GPL-3.0-or-later). The licence text is in `LICENSE`.

The GPL covers the programs. It does not, and cannot, cover the mathematics: anyone may use the formulas and methods described here. What the GPL requires is that anyone who distributes a modified version of these programs publishes their changes under the same licence.

A licence for the two documents and the result files has not been chosen yet.
