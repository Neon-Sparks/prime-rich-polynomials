# MathOverflow check (1 December 2026)

Question asked: does anything on MathOverflow beat our results, or show that our constructions are already known?

**Answer: nothing found that beats them, and nothing found describing the woven construction or the roof formula.** The check was partial; see the limits below.

## How it was done

MathOverflow's own search asked for a human-verification check after one query, and the site blocks the web-search tool, so the check went through the public tag listings instead: questions tagged `prime-numbers` together with `polynomials`, `algebraic-number-theory` or `computational-number-theory`, sorted by votes, filtered by title for the relevant words (rich, dense, Bateman, Hardy–Littlewood, Euler, prime values, prime-generating, split completely, least prime, record, and so on). Six threads were then read in full.

## Threads read

- "Unexpectedly prime rich cubic polynomial" (question 214704, 2015). A cubic with Bateman–Horn constant C/3 = 1.6235, that is richness 4.87. An answer mentions n^3 + n^2 − 349 with richness about 6.89 and says the writer has found "dozens of quadratic equations with densities higher than 9", with no details. Ours: 11.85 (cubic, numerical), 10.88 certified and 11.66 to 11.70 under ERH (quadratic).
- "Bateman–Horn conjecture, continued" (214873) and "Polynomials dense with primes" (298402): about convergence of the product and the definition of density. No record values. They point to Rivin's preprint arXiv:1508.07821, which our paper already cites.
- "Methods for searching for prime generating polynomials" (230126, 2016). States the known fact that the constant can be made as large as one likes by letting the coefficients grow (for example primorial·x^2 + primorial·x ± 1), and calls the linear version "hidden sieving". Both points agree with our paper: a record only means something at bounded size, and a rich polynomial is a sieve done in advance.
- "Quadratic progressions with very high prime density" (375133, 2020). Sequences q·x^2 ± 1 such as 398x^2 − 1 (414 primes among its first 1,000 values); the answer points to OEIS A331947 and its cross-references, the same family of sequences our paper cites.
- "High-prime-density quadratic polynomials and Heegner numbers" (508965, 2026, closed). About shifts of Euler's polynomial; nothing new.

## Limits

- Only titles were filtered, in three tag combinations (about 300 questions). The `prime-numbers` tag alone has several thousand questions.
- Nothing was found under "split completely", "least prime", "multiquadratic", "power of two" or "Proth" that relates to our constructions, but those were title matches only.
- math.stackexchange.com was not searched.
