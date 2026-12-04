# The spiral formula: large primes from |z^L − i|², each with a proof anyone can check

By Malcolm Christopher, December 2026, working with an AI assistant (Claude, Anthropic). One desktop PC, one consumer graphics card. Not peer reviewed; no new mathematics is claimed. If you can check any part of it, please do: `VERIFY.md` says how, and a report that something is wrong is as useful as a confirmation.

## The formula

Take a point of the square grid, z = a + bi, with a and b both odd or both even, and a power of two L. The number is

    N(z) = |z^L − i|²

Its odd prime factors are either 1 more than a multiple of 4L, or they appear squared. So most small primes can never divide it, and the family is rich in primes. Every grid point gives a candidate, so there is a whole plane of them at each size. And every prime in the family can be **proven** prime with one fixed curve, y² = x³ − x, because the number of points on that curve is known in advance (the method is published: Abatzoglou, Silverberg, Sutherland and Wong, 2016).

## Read this first

| File | For whom |
|---|---|
| `paper/Spiral_formula_plain_summary.pdf` | Anyone. Three pages, no mathematics needed. |
| `paper/Spiral_formula_paper.pdf` | Mathematicians and programmers. |
| `spiral/README.md` | Anyone who wants to run the program. |
| `VERIFY.md` | How to check a prime, or the program, yourself. |
| `RECORD.md` | The 64 tests behind this work, each with the verdict it got, failures included. |

## The proven primes

Each prime has a certificate of four small numbers: a, b, L and a witness x. The proof program is ours; the certificate is then checked by a separate program (`spiral/verify_spiral.gp`, PARI/GP), written apart from ours and using an older form of the proof.

| Prime | Digits | Certificate (a, b, L, x) | Proof, minutes | Separate checker |
|---|---|---|---|---|
| \|(4891 + 5i)^8192 − i\|² | 60,448 | 4891, 5, 8192, 4 | 44 | accepted |
| \|(4789 + 33i)^8192 − i\|² | 60,298 | 4789, 33, 8192, 6 | 44 | accepted |
| \|(4629 + 77i)^8192 − i\|² | 60,057 | 4629, 77, 8192, 4 | 44 | accepted |
| \|(21 + 711i)^8192 − i\|² | 46,729 | 21, 711, 8192, 2 | 19 | accepted |
| \|(306 + 598i)^8192 − i\|² | 46,321 | 306, 598, 8192, 4 | 18 | accepted |
| \|(526 + 24i)^8192 − i\|² | 44,589 | 526, 24, 8192, 4 | 25 | accepted |
| \|(19046 + 22i)^4096 − i\|² | 35,061 | 19046, 22, 4096, 6 | 18 | accepted |
| \|(949 + 59i)^4096 − i\|² | 24,397 | 949, 59, 4096, 4 | 8 | accepted |
| \|(866 + 76i)^4096 − i\|² | 24,078 | 866, 76, 4096, 4 | 8 | accepted |
| \|(793 + 9i)^4096 − i\|² | 23,752 | 793, 9, 4096, 4 | 6 | accepted |
| \|(755 + 91i)^4096 − i\|² | 23,602 | 755, 91, 4096, 4 | 6 | accepted |
| \|(750 + 106i)^4096 − i\|² | 23,588 | 750, 106, 4096, 4 | 6 | accepted |
| \|(747 + 77i)^4096 − i\|² | 23,558 | 747, 77, 4096, 4 | 6 | accepted |

All of them are in `results/spiral_certificates.json`.

## The program

`spiral/` is one program for this family and nothing else. It plans a hunt from the number of digits wanted, sieves, tests on the graphics card with a checkpoint file (a run of days can be stopped and resumed), proves every number that passes, writes its certificate and runs the separate checker.

    python -m spiral plan --digits 100000
    python -m spiral hunt --digits 12000 --batch 2048
    python -m spiral prove 793 9 4096
    python -m spiral check 793 9 4096 4

Left alone, a hunt for a given number of digits always tests the same numbers. Four options take it somewhere else, so that what you find is not what we or anyone else running the same command found:

    python -m spiral hunt --digits 12000 --start 500            begin at row 500 of the grid
    python -m spiral hunt --digits 12000 --target minus-i       hunt |z^L + i|², the mirror half of the family
    python -m spiral hunt --digits 12000 --length 1024          another length L for the same number of digits
    python -m spiral hunt --digits 12000 --multiplier 1,1       hunt |c·z^L − i|² with c = 1 + i, a family of its own
    python -m spiral hunt --digits 12000 --default              back to the standard hunt

`spiral/README.md` says what each does and what it costs. With a multiplier the proof still works, but the rule about which primes can divide is lost, so the sieve is weaker; and only 1 + i and its powers keep the card's speed (`python -m spiral multipliers --length 2048` lists them). Each option was tried once at 12,000 digits: the first three gave 10 proven primes the standard hunt does not test, and the multiplier 1 + i gave 2; all were accepted by the separate checker. They are listed in `results/spiral_choices.json`.

If you would rather click than type, `python -m spiral panel` (or a double click on `Start spiral panel.bat` in Windows) opens a control panel in your browser: digits in, the plan and a time estimate out, the four options with a button back to the standard hunt, Start, Stop and Resume, progress, and every number found marked as passed on the card, PROVEN or ACCEPTED. It only starts the commands above and shows which one it started; it is served on your own computer only (127.0.0.1) and needs nothing beyond Python.

It is written for sizes far beyond what one PC can hunt: its arithmetic has been checked against ordinary arithmetic at lengths of half a million and a million digits. Nothing above the sizes in the table has been hunted here. If you have more hardware than we do, this is the part we hope you will use.

What was measured on our PC (RTX 4070, i5-11400F): the proof with the curve's quarter-turn map is 1.69 and 1.67 times as fast as the older whole-number proof on two primes of about 24,000 digits, side by side. A second, deeper sieve on the graphics card (to 10^12) removes a further 5,036 of 25,535 candidates in 6 seconds.

## What is not claimed

- Nothing here is new mathematics. The point count of the curve is classical, the proof method is published (2016, and earlier for special cases), the fast multiplication is a known technique. What is ours: the family as a hunting ground, the programs, the measurements and the certificates.
- The numbers are not a new kind. N = |z^L − i|² is the norm of 1 + i·z^L, an "elliptic Mersenne" number in the sense of D. V. and G. V. Chudnovsky (Adv. in Appl. Math. 7, 1986) and F. Morain ("Easy numbers for the Elliptic Curve Primality Proving algorithm", ISSAC '92, §3.1), who also explain why such numbers are easy to prove: the curve's order is built already factored. In their examples the base is fixed and the exponent varies; what is different here is only the search, with L fixed (a power of two) and z running over a grid, and the sizes reached. We did not find that arrangement in print; that is not a claim that it is new. On the axis (b = 0) it is the well-known generalised Fermat numbers. We thank Andrew Sutherland (MIT) for pointing us to these references.
- The primes have not been submitted to any list of large primes.
- Our predictions of how many primes a batch holds have run high (see the paper).
- No part of the work has been reviewed by a mathematician.

## Other research

The project also found a quadratic n² + n + A, with the 69-digit number

    A = 103475563514804804043134778389755166858052043658154740914966895410781

whose Hardy–Littlewood constant lies between 5.8325 and 5.8515, above the largest published value we know of, on the assumption of the Riemann hypothesis for one Dirichlet L-function. It is separate from the spiral work and does not help a prime hunt. It was built, not met by chance: A was first made to avoid every prime up to 131 by construction (an old idea, not ours), and the graphics card then searched what was left for ten minutes and kept the best. The paper's Section 10 and `other_research/README.md` give the steps; `other_research/` also holds the independent check.

Other numbers from the project are listed there too. It proved two primes of another shape: 2^200580 − 111·2^100290 + 1 (60,381 digits) and 2^199410 + 399·2^99705 + 1 (60,029 digits), found with our own program and also proved by an established one. There are 17 more of that shape near 26,000 digits, seven proven primes of about 21,000 digits from a relative of the spiral formula, four probable primes of about 35,000 digits from a second relative that has no proof, and formulas of degree 4, 8 and 16 that are richer in primes than the quadratic.

## Earlier versions

Until 3 December 2026 this repository held four results (a fast proven-prime test for another shape of number, the spiral formula, a finding about sieves, and prime-rich formulas). That version, with the round-by-round programs that produced the result files kept here, is tagged `four-results-2026-12-03`: https://github.com/Neon-Sparks/prime-rich-polynomials/tree/four-results-2026-12-03

The full laboratory record (over 220 registered tests, every path that was set aside) is tagged `full-record-2026-12-03`: https://github.com/Neon-Sparks/prime-rich-polynomials/tree/full-record-2026-12-03

## Licence

Programs: GPL-3.0-or-later (see `LICENSE`).
