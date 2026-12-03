# Other research: a 69-digit constant, and other numbers the project found

Separate from the spiral work; see the paper's Section 10.

## The 69-digit number

The formula is n² + n + A with

    A = 103475563514804804043134778389755166858052043658154740914966895410781

Its Hardy–Littlewood constant, the measure of how rich the formula is in primes, lies between 5.8325 and 5.8515, above the largest published value we know of (5.65726388, Jacobson and Williams, 2003). That is shown on the assumption of the Riemann hypothesis for one Dirichlet L-function, as the published value is. It does not help a prime hunt once candidates are sieved.

## Files

- `verify_bach.gp`: an independent check in plain PARI/GP (`gp -q other_research/verify_bach.gp`, about a minute).
- `bach_bound.json`: the result file the paper quotes for the interval.
- `gpu_forced131_seed0.json`: the result file of the search that found the number, with the 40 best candidates and their scores.

## How the number was found

It was built, not met by chance, and the idea is an old one (Lehmer's; Jacobson and Williams used it for the published value).

1. A formula n² + n + A is rich in primes when its values are never divisible by small primes. For each of the 32 primes up to 131 we picked a remainder of A that makes the formula dodge that prime, and joined the 32 choices into one condition, A = A₀ + L·t. Every such A dodges all 32 primes.
2. Keeping A to at most 69 digits, the graphics card searched the values of t for those that also dodge the next 30 primes, 137 to 293. In ten minutes it went through 3.3 × 10^14 combinations, 28% of all there are; 71 million survived.
3. Each survivor was scored, and the best 40 were scored again more exactly. The number in the paper came first. It dodges every prime below 311.
4. Two checks: 7,428 of its first 100,000 values are probable primes, which agrees with its score to 0.4%; and a second program sharing no code with the search gave the same score.

The search stopped at ten minutes and tried one starting choice only, so a better number of this size very likely exists. A bigger A gives a higher score easily, which is why the comparison is made at a fixed size.

The programs that found the constant (`gpu/gpu_quadratics.py`) and computed the interval (`checks/bach_bound.py`) are in the version of this repository tagged `four-results-2026-12-03`.

## Other numbers the project found

None of these belongs to the spiral family and none is claimed as new mathematics. They are listed so that they can be found and checked.

| Number | What it is | How it was confirmed | Result file |
|---|---|---|---|
| 2^200580 − 111·2^100290 + 1 | Proven prime of 60,381 digits, the longest of this shape | The test 3^((N−1)/2) ≡ −1 (mod N), which is a proof for this shape, on the graphics card and again with GMP; also proved by the established program PRST | `gpu_roof_slot.json` |
| 2^199410 + 399·2^99705 + 1 | Proven prime of 60,029 digits | the same | `gpu_roof_slot.json` |
| 17 more of the shape 2^(2m) − k·2^m + 1 | Proven primes of 25,682 to 26,645 digits | the same | `gpu_roof_slot.json` |
| abs(z(z + 1)⋯(z + 3299) − i)² for seven z | Seven proven primes of 20,551 to 21,032 digits, from a relative of the spiral formula | GMP's Fermat test, PARI's BPSW test and our proof with the curve y² = x³ − x; no separate checker was written for this family | `gpu_step.json` |
| abs(z^4096 − i·w^4096)² with z = 3w + 1, for w = 6424 + 10i, 6348 + 13i, 6558 + 33i and 6462 + 36i | Four probable primes of 35,060 to 35,176 digits, from the space spiral, a second relative of the spiral formula. Not proven | GMP's Fermat test and PARI's BPSW test only; our curve proof does not apply to this family | `gpu_space.json` |
| Woven polynomials of degree 4, 8 and 16 | Richness in primes (Bateman–Horn constant) 12.27, 14.15 and 15.77 | Class numbers of their quadratic subfields, under the generalised Riemann hypothesis | `certify_woven.json` |
| n² + n + A with A of 182 digits (written out below) | Its constant lies between 6.266 and 6.319 | The same bound as the 69-digit A, under the same hypothesis; a bigger A, so not like for like | `bach_bound.json` |

The 182-digit A:

    32168757970967388083407491027557196374669777735806352600851558098322671430803318027519907677861445595224064382678820165097460713296573047747626522665003472397786505717245592571118281

Anyone with PARI/GP can repeat the proof of the first row (several minutes on one core); the answer is 1:

    N = 2^200580 - 111*2^100290 + 1; Mod(3, N)^((N-1)/2) == -1

Primes of the neighbouring shape k·2^n + 1 with millions of digits have been found by large shared projects; ours are small beside those and are recorded only as this project's longest of that shape. The programs are in the tagged versions: `gpu/gpu_roof_slot.py` and `checks/certify_woven.py` in `four-results-2026-12-03`, `gpu/gpu_step.py` and `formulas/step_proof.py`, and for the space spiral `gpu/gpu_space.py`, `formulas/space_spiral.py` and `formulas/space_proof.py`, in `full-record-2026-12-03`.

## The spiral family, in one place

    Spiral formula          N = |z^L − i|²                  proven primes (this repository)
    Step-changing spiral    N = |z(z+1)⋯(z+m−1) − i|²       proven primes, no fast arithmetic
    Space spiral            N = |z^L − i·w^L|²              probable primes only, no proof by our method

z and w are points of the square grid (Gaussian integers), L is a power of two, and |x|² is the real part squared plus the imaginary part squared. With w = 1 the space spiral is the spiral formula.
