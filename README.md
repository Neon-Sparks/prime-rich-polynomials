# Four results from a prime-hunting project

By Malcolm Christopher, December 2026, working with an AI assistant (Claude, Anthropic). One desktop PC, one consumer graphics card. Not peer reviewed; no new mathematics is claimed. If you can check any part of it, please do: `VERIFY.md` says how, and a report that something is wrong is as useful as a confirmation.

## Read this first

| File | For whom |
|---|---|
| `paper/Prime_methods_plain_summary.pdf` | Anyone. Three pages, no mathematics needed. |
| `paper/Prime_methods_paper.pdf` | Mathematicians and programmers. Eleven pages. |
| `RECORD.md` | The 79 tests behind these results, each with the verdict it got, failures included. |
| `VERIFY.md` | How to check each result yourself. |

## The results

**1. A fast way to find proven primes on a graphics card** (`gpu/gpu_roof_slot.py`, `formulas/roof_slot.py`). The numbers are N = 2^(2m) − k·2^m + 1 with a small k. N is the norm of 2^m − t, where t is a root of t² − kt + 1, so it can be squared the way our spiral formula is: four transforms of half the number's length and no separate remainder step. The test is its own proof (Proth's theorem; one extra step when k is negative). Tests a second on the same PC, the same day, ours on an RTX 4070 against the established program PRST 14.0 on a six-core i5-11400F, PRST given its own kind of number and twelve copies at once:

| Digits | Ours | PRST | Ours ÷ PRST | Our program before this work ÷ PRST |
|---|---|---|---|---|
| 10,019 | 49.26 | 55 | 0.90 | 0.40 |
| 26,551 | 8.626 | 8.071 | 1.07 | 0.41 |
| 101,108 | 0.535 | 0.3743 | 1.43 | 0.59 |
| 196,693 | 0.1341 | 0.09374 | 1.43 | not timed |
| 393,989 | 0.03278 | 0.02381 | 1.38 | not timed |

19 proven primes found with it, each one also proved by PRST; the longest are 2^200580 − 111·2^100290 + 1 (60,381 digits) and 2^199410 + 399·2^99705 + 1 (60,029 digits).

**2. The spiral formula** N(z) = |z^L − i|², z a point of the square grid, L a power of two (`formulas/spiral_lab.py`, `formulas/spiral_proof.py`, `gpu/gpu_spiral*.py`). Our own family of numbers. Its prime factors obey a simple law, which makes it rich in primes, and every prime it gives can be proven with the one curve y² = x³ − x (the proof method is published: Abatzoglou, Silverberg, Sutherland and Wong, 2016). Proven primes of 44,589 digits, |(526 + 24i)^8192 − i|², and 35,061 digits, |(19046 + 22i)^4096 − i|².

**3. Sieving and richness are one resource** (`checks/sieve_compare.py`). The honest negative result of the project: after a sieve to 100,000, every formula we tried, rich or plain, gives candidates of the same richness (19.2 to 21.3; theory says 20.5). A prime-rich formula gives no more primes per test once any sieve is used. That is why result 1 looks for speed in the test and not in the formula.

**4. Prime-rich formulas** (`checks/bach_bound.py`, `checks/verify_bach.gp`, `checks/certify_woven.py`). A quadratic n² + n + A with a 69-digit A whose Hardy–Littlewood constant lies between 5.8325 and 5.8515, above the largest published value 5.65726388, by a bound that assumes the Riemann hypothesis for one Dirichlet L-function (the paper states this with its cautions). And "woven" polynomials of degree 4, 8 and 16 with Bateman–Horn constants 12.27, 14.15 and 15.77, confirmed through class numbers.

## What is not claimed

- Nothing here is new mathematics: the proof theorems, the transforms and the bounds are other people's, named in the paper. What is ours is the choice of shapes, the programs and the measurements.
- The speed comparison is one graphics card against one processor in one PC. It says nothing about cost or other hardware, the established program is given its best case, and graphics-card programs written by other people were not tried.
- Above 60,500 digits the speeds are rates measured over a minute, not finished batches.
- The record claim in result 4 rests on literature searches and on the hypothesis named there.
- No part of the work has been reviewed by a mathematician.

## Layout

| Folder | What is in it |
|---|---|
| `paper/` | The short paper and the plain summary, as PDF and Word. |
| `formulas/`, `gpu/`, `checks/` | The programs behind the four results and the files they import. `gpu/` needs an NVIDIA card and CuPy; `formulas/` and most of `checks/` run on any PC. |
| `results/` | The result files the programs wrote and the paper quotes. |
| `figures/` | The figures used in the paper. |

Run programs from the top folder, for example `python formulas/roof_slot.py scaled` (no graphics card needed) or `python gpu/gpu_roof_slot.py selftest`. `requirements.txt` lists the Python packages.

## The full record

This repository was cut down on 3 December 2026 to the results worth keeping. Everything else the project tried (over 220 registered tests, the paths that were set aside, the long version of the paper, a control panel) is in the version tagged `full-record-2026-12-03`: https://github.com/Neon-Sparks/prime-rich-polynomials/tree/full-record-2026-12-03

## Licence

Programs: GPL-3.0-or-later (see `LICENSE`).
