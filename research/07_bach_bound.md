# A second route to the 69-digit constant: Bach's bound (search of 1 December 2026)

The class-number certification of the 69-digit quadratic has not finished. There is a standard alternative that needs no class group.

**The method (Bach 1995, as restated by te Riele and Williams, Experimental Math. 12 (2003) 99–113, section 3; read from the CWI copy).** For a non-principal character χ let B(x) be the Euler product of (1 − χ(q)/q)^−1 over primes q < x. With weights a_i = (T+i)·log(T+i) / Σ_{j<T} (T+j)·log(T+j), the weighted average Σ_{i<T} a_i·log B(T+i), which uses the primes below 2T, approximates log L(1, χ). Under the Extended Riemann Hypothesis the error is below (A·log m + B) / (√T · log T), where m is the conductor and A, B are constants tabulated in Bach's paper (Table 3). te Riele and Williams give a bound about 22% sharper.

**What is missing.** The exact constants. Bach's paper was not opened, and the formulas on page 105 of te Riele–Williams came through too garbled to copy. From the two rows of their Table 1 at T = 1,000 one can back out roughly A ≈ 6.9 and B ≈ 21, but that is our own arithmetic, not a quoted statement, and must not be used in a paper.

**Why it matters.** If constants of that size hold, primes below 10^8 (T = 5 × 10^7) would pin log L(1, χ) for our 70-digit discriminant to within about 0.9%, which would put C between about 5.79 and 5.90 under ERH. The published maximum is 5.657. That would be a result of the same standing as the published one (which also rests on ERH), obtained without the class group.

**Next step.** Get the exact statement, either from Bach, "Improved approximations for Euler products", Number Theory (CMS Conf. Proc. 15), 1995, pp. 13–28, or from page 105 of te Riele–Williams; then compute the weighted average (a few minutes on the GPU) and state the interval.
