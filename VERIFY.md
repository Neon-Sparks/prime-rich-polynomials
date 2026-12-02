# Checks wanted

This work was done outside any institution and has not been refereed. If you can check any part of it, please do, and report what you find by opening an issue at https://github.com/Neon-Sparks/prime-rich-polynomials/issues. A report that something is wrong is as useful as a confirmation.

The claims are listed in order of importance. Section 9 of `report/Prime_project_paper.docx` says the same in more detail.

## 1. The 69-digit quadratic beats the published record (under ERH)

Claim: for A = 103475563514804804043134778389755166858052043658154740914966895410781 and D = 1 − 4A, the Hardy–Littlewood constant of n² + n + A satisfies 5.83247 < C(D) < 5.85146, assuming the Extended Riemann Hypothesis. The largest published value we know of is 5.65726388 (Jacobson and Williams, Math. Comp. 72, 2003).

How it was obtained: the bound of te Riele and Williams (Experiment. Math. 12 (2003) 99–113, formula (3-2)), which sharpens a theorem of Bach, applied with T = 5 × 10^8 (`bach_bound.py`).

To check it:
- **Fastest, about a minute, no graphics card:** run `gp -q checks/verify_bach.gp` (PARI/GP). It reproduces the four values of the paper's Table 1, checks two cases where the exact answer is known, and prints the interval for the 69-digit A with T = 10^7. Expected: about 5.7587 to 5.9271.
- **The mathematics:** is formula (3-2) quoted correctly (the functions G and H are written out in Appendix G of our paper), and does it apply to the Kronecker symbol modulo |D| when |D| is a 70-digit number that need not be prime?
- **Decisive:** compute the class number h(D). Then C(D) = (2/3)·√|D|/(π·h(D)) × ∏ over odd p of (1 − χ(p)/(p−1))/(1 − χ(p)/p). A value outside 5.83247 to 5.85146 would show we made a mistake. `python checks/certify.py A` does this with PARI's general routine, which had not finished after eight hours on a desktop PC; specialised software should do much better.

## 2. Is a larger constant already known?

A reference to any polynomial n² + n + A with a larger established C(D) would settle it.

## 3. Woven polynomials

Claim: explicit polynomials of degree 4, 8 and 16 with Bateman–Horn constants 12.27, 14.15 and 15.77 (the constants are in the paper and in `results/certify_woven.json`).

To check: `python checks/certify_woven.py` recomputes them from the class numbers of the quadratic subfields. Appendix B of the paper lists every discriminant, class number and regulator, so any system with a class-group routine can repeat it. We would also like to know whether the construction has been used before for large Bateman–Horn constants. As polynomials, woven polynomials are generalised Swinnerton-Dyer polynomials (minimal polynomials of signed sums of square roots), which an outside review pointed out and our searches had missed.

## 4. The roof formula

Has a polynomial offset below a power of two, N = 2^b − (n² + n + A), chosen so that no small prime divides N, been used before to produce primes quickly?

## 5. The primes

- Fifty 1,002-digit primes, proved with PARI: `results/gpu_under_titanic.json` (each is 2^3328 − c).
- The 2,004-digit roof prime 2^6656 − 48018522322276049 is proven by ECPP (PARI's `primecert`). Its certificate is in `results/ecpp_cert_6656.json`; check it with `python checks/ecpp_time.py check 6656`, or in PARI/GP with `primecertisvalid` applied to the certificate (it should give 1). A certificate for the 1,002-digit roof prime 2^3328 − 48018522323314757 is in `results/ecpp_cert_3328.json`.
- Probable primes of 10,019 digits: 2^33280 − c for the values of c in `results/gpu_big.json` and `results/gpu_kara_find1040.json`. These are not proved. A proof of any one of them would be welcome.
- Proven primes of 10,019 and 30,209 digits: `results/gpu_proven_big1040.json` and `results/gpu_proven_big3136.json`. Each is N = 2^b − n·2^a + 1 with b = 2a, so N − 1 = k·2^a with k = 2^a − n < 2^a, and Proth's theorem applies: N is prime if 3^((N−1)/2) ≡ −1 (mod N). To repeat a proof in PARI/GP, for example for the largest:

  ```
  N = 2^100352 - 126231*2^50176 + 1; Mod(3, N)^((N-1)/2) == -1
  ```

  It should print 1 (true) after a minute or two. The other 30,209-digit prime has n = 135546; those of 10,019 digits are 2^33280 − n·2^16640 + 1 with n = 11169, 46473, 129633, 146646, 151959, 175284, 185514, 188625, 195123, 206886 (the last six are in `results/gpu_proven_big1040_sieved.json`).

## 6. The spiral formula

The spiral formula is N(z) = |z^L − i|² = (a² + b²)^L − 2·Im(z^L) + 1, with z = a + bi, L a power of two at least 4, and a ≡ b (mod 2); the paper's Section 8 states and proves the factor law and gives a proof of primality from the curves y² = x³ − kx. Two questions:

- Is this family, with L fixed and the base z running over the Gaussian integers, already known? The proof idea is known (Abatzoglou, Silverberg, Sutherland and Wong, Math. Comp. 85, 2016, arXiv:1404.0107, where the base is fixed and the exponent varies); two short searches did not find the family itself.
- Is the proof proposition (Proposition 8.5 of the paper) correct as stated, and is Remark 8.6 right that no point can have order (a² + b²)^L?

- The neighbour rule (paper, Section 8.5): modulo a prime N = Norm(π) in one of the nine class-number-one grids, the point counts of the grid's curve and its twists are the norms of π's neighbours π − u, u a unit. It is surely known; is it stated correctly, and is the list of eight working sibling formulas right (x² + 2y² cannot work because x⁴ + 1 factors there)?

- The plain curve (paper, Proposition 8.9): for every prime N(z) of the family the curve y² = x³ − x has exactly (a² + b²)^L points, so the proof needs no search for the curve. It follows from a classical theorem and is known in special cases; is the derivation right? `python formulas/spiral_proof.py count` checks it on small primes and `python formulas/spiral_proof.py small` proves 300 primes with it.
- The six proven primes of about 24,000 digits (paper, Table 29): N(z) = |z^4096 − i|² for z = 793 + 9i, 949 + 59i, 866 + 76i, 747 + 77i, 755 + 91i, 750 + 106i (`results/gpu_spiral4096.json`). `python formulas/spiral_proof.py six` proves them again on a CPU.
- The proven prime of 44,589 digits (paper, Section 8.8): N(z) = |z^8192 − i|² for z = 526 + 24i (`results/gpu_spiral8192.json`). To prove it again on a CPU (about half an hour): `python -c "import sys; sys.path.insert(0, 'formulas'); import spiral_proof as sp; print(sp.prove_fixed(526, 24, 8192))"`. PARI's `ispseudoprime` on the number is an independent check that it is at least a probable prime. The proof prints nothing until it ends, and half an hour is on one core of a 2021 desktop processor with GMP; on a slower machine allow several hours. For a quick look at the same routine use a smaller prime first: `python formulas/spiral_proof.py small` proves 300 small primes (and refuses 300 composites) in a few seconds, and `python -c "import sys; sys.path.insert(0, 'formulas'); import spiral_proof as sp; print(sp.prove_fixed(793, 9, 4096))"` proves one of the 24,000-digit primes in about a quarter of an hour here.
- The tuned arithmetic (paper, Section 8.9): `python gpu/gpu_spiral2.py selftest` and `python gpu/gpu_spiral2.py again` repeat tests 41A to 41C; `python gpu/gpu_spiral2.py rate old 4096`, `rate new 4096` and `rate roof 4096`, each in a fresh run, then `python gpu/gpu_spiral2.py verdict`, repeat 41D.

- The spiral formula at any size (paper, Section 8.10): `python gpu/gpu_spiral_wide.py selftest` and `sievetest` repeat tests 53A to 53C. The proven prime of 35,061 digits is N(z) = |z^4096 − i|² for z = 19046 + 22i (`results/gpu_spiral_wide.json`); to prove it again on a CPU (about 20 minutes here): `python -c "import sys; sys.path.insert(0, 'formulas'); import spiral_proof as sp; print(sp.prove_fixed(19046, 22, 4096))"`.

To repeat the small-number tests (CPU only, needs PARI through `cypari`): `python formulas/spiral_lab.py all` and `python formulas/neighbour_lab.py all`. The runs on the graphics card are `python gpu/gpu_spiral.py selftest`, `python gpu/gpu_spiral.py sieve 4096` and `python gpu/gpu_spiral.py hunt 4096 8192`. Results go to `results/spiral_lab.json` and `results/neighbour_lab.json`.

## 7. The space spiral and the step-changing spiral (paper, Section 9)

- Is the Gaussian two-base family N(z, w) = |z^L − i·w^L|² in print? In ordinary whole numbers it is the classical two-base generalized Fermat family a^(2L) + b^(2L) (Björn and Riesel, 1998); one search did not find the Gaussian version. `python formulas/space_spiral.py all` repeats the small-number tests; `python formulas/space_spiral2.py carry` the carrying rule that stops; `python formulas/space_spiral3.py run` the thirteen bendings.
- Is the family N(z, m) = |z(z + 1)⋯(z + m − 1) − i|² with a moving start in print? Its case z = 1 is (m!)² + 1 (OEIS A046029), proven by others far beyond anything here. Is the argument of the paper's Section 9.7, that for m ≥ 8 the curve y² = x³ − x has exactly Norm(z)·Norm(z + 1)⋯Norm(z + m − 1) points modulo a prime N, right as stated? `python formulas/step_spiral.py proof` checks it on 100 small primes, `python formulas/step_proof.py small` proves 300 primes and rejects 300 composites, and `python formulas/step_proof.py hunt 600 3000` finds and proves a prime of about 3,000 digits (z = 87 + 21i, 3,041 digits, in `results/step_proof.json`).

- The seven proven step-changing primes of 20,551 to 21,032 digits (paper, Section 9.8) are N(z, 3300) for z = 38 + 40i, 82 + 11i, 95 + 7i, 123 + 11i, 165 + 13i, 188 + 27i and 204 + 19i (`results/gpu_step.json`). `python formulas/step_proof.py small` repeats the proof routine's own test; each large proof takes about 20 minutes on 8 processes.
- The space-spiral prime proven by ECPP (Section 9.10): the certificate in `results/space_proof_certificate.json` can be checked in PARI/GP with `primecertisvalid`. Is there a proof for space-spiral primes that uses their shape? We found none, and `python formulas/space_proof.py locks` repeats the search of 4,704 locks.
- The faster arithmetic of Section 9.8 is our reconstruction of McLaughlin's method (Math. Comp. 2004), whose paper we did not read: `python formulas/mclaughlin.py test` checks it against ordinary arithmetic. Is it his algorithm, and is the reference right?

## 8. Pi, patterns and Riemann's waves (paper, Section 10)

All classical; what is worth checking is the scoring. Is the pattern score of Section 10.2 fair, and is there a pattern it should be tried on? `python formulas/pi_and_primes.py`, `python formulas/pattern_hunt.py run` and `python formulas/wave_cost.py run` repeat the three rounds (the last needs the graphics card for its sums).

## 9. A suggestion tested and not adopted (paper, Section 7.13)

A quadratic multiplier for the proven roof, k = 3(n² + n + A_CRT), against the plain k = 3(2n + 1): `python gpu/gpu_duel.py check`, `exactcheck`, `exact 32`, `exact 104`, `verdict4` repeat tests 58A and 58F (a graphics card is needed). Worth checking: is the comparison fair (same test program, same sieve depth, all time counted, both tested in one batch), and would a sieve beyond 10^9, which we could not run for the quadratic, change the answer?

## 10. Everything else

`TEST_TALLY.md` lists every counted test with its verdict; it is written by `report/build_report.js` from the result files.

`TESTS.md` records every test with its pass mark written before the run. Each program prints PASS or FAIL for its own tests; Appendix D of the paper gives the command for every table.
