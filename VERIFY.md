# How to check this work

This work was done outside any institution and has not been refereed. If you can check any part of it, please do, and report what you find by opening an issue at https://github.com/Neon-Sparks/prime-rich-polynomials/issues. A report that something is wrong is as useful as a confirmation.

## 1. One prime, with PARI/GP and nothing of ours but one script

The certificates are in `results/spiral_certificates.json`: four numbers a, b, L, x for each prime. In PARI/GP, from the top folder:

    \r spiral/verify_spiral.gp
    verify_spiral(793, 9, 4096, 4)

The answer is 1 for "proven prime" and 0 for a refusal, with one line saying why. This one takes about ten minutes; the largest ones take over an hour. The script is about 220 lines and states at its top exactly which theorem it relies on. It does not use PARI's built-in curve arithmetic, and its header says why.

What the script checks: it rebuilds N = |(a + bi)^L − i|², takes the curve Y² = X³ − w²X with w = x³ − x and the point (wx, w²), and shows that the point has so many multiples modulo every prime factor of N that every prime factor must exceed the square root of N. On the axes and diagonals, where that argument cannot work, it uses the classical N − 1 proof.

## 2. The same check from Python

    python -m spiral check 793 9 4096 4

(needs `cypari`). And our own proof, which uses a different, faster criterion:

    python -m spiral prove 793 9 4096

A prime found with a multiplier c = c1 + c2·i has a certificate of six numbers and its own script, `spiral/verify_spiral_c.gp`:

    \r spiral/verify_spiral_c.gp
    verify_spiral_c(a, b, L, c1, c2, x)

or `python -m spiral check A B L X --multiplier C1,C2`.

## 3. The program's own tests (needs an NVIDIA card and CuPy)

    python -m spiral selftest       every squaring and every verdict against ordinary arithmetic (GMP), both sieves against a plain check
    python -m spiral resume-test    a run killed twice and resumed gives the same answers as an unbroken run
    python -m spiral bigstep        the arithmetic at half a million and a million digits, and the planner's table
    python -m spiral choices-test   the mirror target on the processor only: the identity, and proofs of 60 small mirror primes

## 4. The whole path

    python -m spiral hunt --digits 12000 --batch 2048

finds, proves, certifies and checks a few primes of 12,000 digits in under ten minutes on our PC. `python -m spiral panel` starts the same hunt from a page in the browser; with the panel running, `python tools/check_round57.py 67A 8795` compares its plans with the command line's and `python tools/check_round57.py 67D 8795` tries what it must refuse (that one starts a small hunt and stops it).

## 5. Two questions we cannot settle ourselves

- Is this family, with L fixed and z running over the grid, already in print?
- Are Propositions 5.2 and 5.3 of the paper stated and proved correctly?

## 6. Other research: the 69-digit quadratic

`gp -q other_research/verify_bach.gp` (PARI/GP, about a minute) reproduces the published table the bound is checked against and prints the interval for A = 103475563514804804043134778389755166858052043658154740914966895410781 with a smaller cut-off (expected about 5.7587 to 5.9271; the paper's 5.8325 to 5.8515 uses primes to a billion). Decisive would be the class number h(1 − 4A), or a reference to a quadratic n² + n + A with a larger established constant.
