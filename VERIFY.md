# Checks wanted

This work was done outside any institution and has not been refereed. If you can check any part of it, please do, and report what you find by opening an issue at https://github.com/Neon-Sparks/prime-rich-polynomials/issues. A report that something is wrong is as useful as a confirmation.

The claims are listed in order of importance. Section 9 of `report/Prime_project_paper.docx` says the same in more detail.

## 1. The 69-digit quadratic beats the published record (under ERH)

Claim: for A = 103475563514804804043134778389755166858052043658154740914966895410781 and D = 1 − 4A, the Hardy–Littlewood constant of n² + n + A satisfies 5.83247 < C(D) < 5.85146, assuming the Extended Riemann Hypothesis. The largest published value we know of is 5.65726388 (Jacobson and Williams, Math. Comp. 72, 2003).

How it was obtained: the bound of te Riele and Williams (Experiment. Math. 12 (2003) 99–113, formula (3-2)), which sharpens a theorem of Bach, applied with T = 5 × 10^8 (`bach_bound.py`).

To check it:
- **Fastest, about a minute, no graphics card:** run `gp -q verify_bach.gp` (PARI/GP). It reproduces the four values of the paper's Table 1, checks two cases where the exact answer is known, and prints the interval for the 69-digit A with T = 10^7. Expected: about 5.7587 to 5.9271.
- **The mathematics:** is formula (3-2) quoted correctly (the functions G and H are written out in Appendix G of our paper), and does it apply to the Kronecker symbol modulo |D| when |D| is a 70-digit number that need not be prime?
- **Decisive:** compute the class number h(D). Then C(D) = (2/3)·√|D|/(π·h(D)) × ∏ over odd p of (1 − χ(p)/(p−1))/(1 − χ(p)/p). A value outside 5.83247 to 5.85146 would show we made a mistake. `python certify.py A` does this with PARI's general routine, which had not finished after eight hours on a desktop PC; specialised software should do much better.

## 2. Is a larger constant already known?

A reference to any polynomial n² + n + A with a larger established C(D) would settle it.

## 3. Woven polynomials

Claim: explicit polynomials of degree 4, 8 and 16 with Bateman–Horn constants 12.27, 14.15 and 15.77 (the constants are in the paper and in `results/certify_woven.json`).

To check: `python certify_woven.py` recomputes them from the class numbers of the quadratic subfields. Appendix B of the paper lists every discriminant, class number and regulator, so any system with a class-group routine can repeat it. We would also like to know whether the construction is already in the literature.

## 4. The roof formula

Has a polynomial offset below a power of two, N = 2^b − (n² + n + A), chosen so that no small prime divides N, been used before to produce primes quickly?

## 5. The primes

- Fifty 1,002-digit primes, proved with PARI: `results/gpu_under_titanic.json` (each is 2^3328 − c).
- Probable primes of 10,019 digits: 2^33280 − c for the values of c in `results/gpu_big.json` and `results/gpu_kara_find1040.json`. These are not proved. A proof of any one of them would be welcome.
- Proven primes of 10,019 and 30,209 digits: `results/gpu_proven_big1040.json` and `results/gpu_proven_big3136.json`. Each is N = 2^b − n·2^a + 1 with b = 2a, so N − 1 = k·2^a with k = 2^a − n < 2^a, and Proth's theorem applies: N is prime if 3^((N−1)/2) ≡ −1 (mod N). To repeat a proof in PARI/GP, for example for the largest:

  ```
  N = 2^100352 - 126231*2^50176 + 1; Mod(3, N)^((N-1)/2) == -1
  ```

  It should print 1 (true) after a minute or two. The other 30,209-digit prime has n = 135546; those of 10,019 digits are 2^33280 − n·2^16640 + 1 with n = 11169, 46473, 129633, 146646, 151959, 175284, 185514, 188625, 195123, 206886 (the last six are in `results/gpu_proven_big1040_sieved.json`).

## 6. Everything else

`TESTS.md` records every test with its pass mark written before the run. Each program prints PASS or FAIL for its own tests; Appendix D of the paper gives the command for every table.
