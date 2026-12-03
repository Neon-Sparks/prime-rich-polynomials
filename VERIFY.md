# How to check these results

This work was done outside any institution and has not been refereed. If you can check any part of it, please do, and report what you find by opening an issue at https://github.com/Neon-Sparks/prime-rich-polynomials/issues. A report that something is wrong is as useful as a confirmation.

## 1. The proven roof

- **A prime, in one line, no graphics card.** In PARI/GP: `N = 2^200580 - 111*2^100290 + 1; Mod(3, N)^((N-1)/2) == -1` returns 1. That is Proth's test with base 3, and for this shape it is a proof: it forces every prime factor of N to be 1 modulo 2^m, which leaves no room for a factorisation (the paper, Section 2, gives the argument, including the extra step for negative k). The other primes are listed in `results/gpu_roof_slot.json` under `hunt_26k`, `hunt_26k_best` and `hunt_60k`. Any Proth-prime program checks them too: written as (2^m − k)·2^m + 1 they are Proth numbers when k is positive.
- **The arithmetic, no graphics card.** `python formulas/roof_slot.py test` and `python formulas/roof_slot.py scaled` repeat tests 61A and 61A′ in plain Python against GMP.
- **The card program.** `python gpu/gpu_roof_slot.py selftest`, `selftest merged` and `selftest five_merged` compare every step and every verdict with GMP and the sieve with a plain processor sieve (tests 61B, 61I, 62E).
- **The speeds.** `python gpu/gpu_roof_slot.py rate L M 8192 5 128 merged` with the environment variable `ROOF_SORT_K=1`, in a fresh process, for (L, M) = (1024, 16640), (2048, 44100), (8192, 167936), (16384, 326700), (32768, 654400). The established program was timed with `python gpu/gpu_roof_slot.py prst M COPIES_EACH`; it is not included here (PRST 14.0, github.com/patnashev/prst).

## 2. The spiral formula

- `python formulas/spiral_lab.py all` repeats the small-number tests of the factor law (needs PARI through `cypari`).
- `python formulas/spiral_proof.py small` proves 300 small primes of the family with the curve y² = x³ − x; `python formulas/spiral_proof.py six` proves the six primes of about 24,000 digits again on a processor.
- The prime of 44,589 digits: `python -c "import sys; sys.path.insert(0, 'formulas'); import spiral_proof as sp; print(sp.prove_fixed(526, 24, 8192))"` (about half an hour on one core). The prime of 35,061 digits: the same with `prove_fixed(19046, 22, 4096)`.
- Two questions we cannot settle ourselves: is this family, with L fixed and z running over the grid, already in print? And is the proof proposition in the paper stated correctly?

## 3. Sieving and richness

`python checks/sieve_compare.py` repeats the comparison (it needs the graphics card); `results/sieve_compare.json` holds our figures.

## 4. Prime-rich formulas

- **The 69-digit quadratic, about a minute, no graphics card:** `gp -q checks/verify_bach.gp` (PARI/GP) reproduces the published table the bound is checked against and prints the interval for A = 103475563514804804043134778389755166858052043658154740914966895410781 with a smaller cut-off (expected about 5.7587 to 5.9271; the paper's 5.8325 to 5.8515 uses primes to a billion, `python checks/bach_bound.py`).
- **Decisive:** the class number h(D) for D = 1 − 4A. We tried PARI's general routine (`python checks/certify.py A`) and stopped it after 46 processor-hours; specialised software should do much better. A value of C outside our interval would show a mistake.
- **A reference to any polynomial n² + n + A with a larger established constant** would settle the record claim the other way.
- **Woven polynomials:** `python checks/certify_woven.py` recomputes the constants from class numbers.
