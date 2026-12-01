# Prior art for the "woven formula" (direct literature search)

Date: 2026-12-01. Method: web search and reading of freely available PDFs (arXiv, OEIS, a Waterloo preprint). AMS and journal pages were not read in full.

Tags used below:
- **[read]**: I read this in the source text.
- **[snippet]**: seen only in a search-result snippet or a summary of the search results.
- **[inference]**: my own reasoning, not taken from any source.

## Verdict

**(b) Closely related, but no direct match found.** I found no published work that builds prime-rich polynomials as the minimal polynomial of b_1 + m_2 b_2 + ... over several quadratics y^2+y+A_i (that is, a multiquadratic compositum used on purpose). I also found nothing that picks the constants by greedy "complementary inertness", and no published Bateman-Horn constants of about 11 at degree 4 or about 14 at degree 8. The closest works differ as follows:

- They use one quadratic and choose its constant by CRT or a sieve so that the discriminant is a non-residue at many small primes (Jacobson-Williams; Aletheia-Zomlefer-Fukshansky-Garcia).
- Or they search random or small-coefficient polynomials of degree 3 to 8 with no structural construction (Rivin; Dress-Landreau).

This absence comes from a web search, not an exhaustive one. It is not proof of novelty (see "Gaps" below).

## Closest works

1. **I. Rivin, "Some experiments on Bateman-Horn", arXiv:1508.07821 (2015).**
   - [read] He uses exactly the normalisation in our project, C(f) = prod_p (1 - n_p/p)/(1 - 1/p), with no 1/deg factor.
   - [read] He tested 5000 random monic polynomials per degree, coefficients up to 5000. The best values were:
     - degree 4: C = 6.19895, for x^4 - 1065x^3 + 409x^2 - 265x + 817;
     - degree 6: C = 6.86;
     - degree 7: about 5.7.
   - [read] He asks whether C(f) is bounded at fixed degree (Questions 3.1 and 3.2).
   - [read] He remarks that one can "take a polynomial which has no roots for the first k primes (this is easy to do by Chinese remaindering)". He does not use Galois structure or composita.
   - [read] Thanks a MathOverflow question by user "joro" (thread not located).
   - [inference] On this normalisation, the woven degree-4 value (11.34) is about 1.8 times Rivin's best quartic. Rivin's search was a small random one, so this is not a strong baseline.

2. **S. L. Aletheia-Zomlefer, L. Fukshansky, S. R. Garcia, "The Bateman-Horn conjecture: heuristics, history, and applications", Expositiones Math. / arXiv:1807.08899, Section 6.4.**
   - [read] Their construction: choose k by CRT so that 1-4k is a non-residue mod every odd prime up to 547. This gives C(t^2+t+k_100) ≈ 2·5.4972 = 10.9945, with k_100 about 200 digits.
   - [read] They note that "the search for prime-producing polynomials using these sorts of arguments has a long history", citing Bateman-Horn, Fung-Williams and Jacobson-Williams.
   - [inference] This is the quadratic version of the same idea, killing roots mod p through Legendre symbols. It needs one huge constant. The woven construction spreads the non-residue condition over several small constants: a prime only has to be inert in some one factor.

3. **M. J. Jacobson Jr. and H. C. Williams, "New quadratic polynomials with high densities of prime values", Math. Comp. 72 (2003) 499-519.**
   - [read, preprint abstract, CORR 99-32] They use the MSSU sieve to generate discriminants Δ = 1-4A with large C(Δ), and estimate C by class numbers and regulators.
   - [snippet, OEIS A392688] An earlier Jacobson record: C = 10.73416 at A = 3399714628553118047.
   - The 11.31 (2 × 5.657) figure is from the caller's brief. I did not see it in a source.
   - These papers are quadratic only.

Also relevant:

4. **F. Dress and B. Landreau, "Polynômes de degré supérieur à 2 prenant beaucoup de valeurs premières", arXiv:1402.7312.**
   - [read] Degrees 3 to 6, for the "n out of n" and "k out of n" consecutive-value problems. Polynomials have rational or integer coefficients, are sieved by the sum of ω(p)/p, and C(P) "n'est jamais calculée précisément".
   - [read] A grep of the extracted text found no Galois, resultant or "corps" (field) construction. They study the Jacobson-Williams quadratic as a benchmark.
   - The goal is different: short runs near the origin, not the asymptotic constant.

5. **F. Dress and M. Olivier, "Polynômes prenant des valeurs premières", Experimental Math. 8(4) (1999) 319-338.**
   - [snippet] Mainly quadratic, with some numerical results for degrees 3 to 5.

6. **OEIS records by H. Pfoertner, using the same C normalisation.**
   - [read] A331950: x^3+x^2+k, best C = 7.12 at k = 91127.
   - [snippet] Also A331940, A342547-9, A394750 (quadratics and cubics only).
   - [snippet] No quartic or higher record sequence was found.

7. **Other background.**
   - [snippet] Mollin-Williams (Canad. Math. Bull., quadratic non-residues and prime-producing polynomials).
   - [snippet] Boston-Greenwood (Amer. Math. Monthly 102 (1995) 595-599): discriminant a non-square mod many small primes.
   - [snippet] Kurokawa (Proc. Japan Acad. 62 (1986)): Hardy-Littlewood constants as special values of Euler products.
   - [snippet] Least-prime-in-Chebotarev papers (Li, arXiv:1003.5718; Fiori, arXiv:1810.09566): general bounds, not prime-rich polynomials.
   - [snippet] Jones-Zvonkin (block designs, arXiv:2105.03915): quadratics only [read, abstract].

## Searches actually run

The sources used were WebSearch (standard, plus three in extended mode), arXiv abstracts and PDFs, and OEIS.

Queries:
1. quartic polynomial high density of prime values biquadratic field Hardy-Littlewood constant
2. "prime-producing" OR "prime producing" polynomial quartic biquadratic field Hardy-Littlewood constant large
3. mathoverflow polynomial with largest Bateman-Horn constant degree 4
4. polynomials with high density of prime values multiquadratic field compositum quadratic fields Bateman-Horn constant (extended)
5. mathoverflow joro "Bateman-Horn" prime-rich polynomial constant C(f) bounded
6. polynomial no roots modulo small primes splitting field multiquadratic "prime values" density record quartic octic
7. Shanks quartic polynomial prime values Hardy-Littlewood constant "x^4" Euler product biquadratic
8. "prime-generating" quartic polynomial built from two quadratics Euler n^2+n+41 composition resultant
9. Jacobson Williams "New quadratic polynomials with high densities of prime values" pseudosquares sieve
10. least prime splitting completely in a multiquadratic field bound small primes inert in at least one quadratic subfield
11. "cubic polynomials" "high density" prime values Hardy-Littlewood constant cyclic cubic Shanks simplest cubic
12. OEIS Bateman-Horn constant quartic polynomial decimal expansion prime values n^4
13. Rivera prime puzzles prime-generating polynomial high density quartic Hardy-Littlewood constant
14. "sqrt(-163)" "sqrt(-67)" quartic polynomial prime values biquadratic Euler-like
15. Lukes Patterson Williams numerical sieving devices quadratic polynomials prime values Legendre symbol sieve
16. "biquadratic" polynomial "high density of prime values" OR "prime-rich" OR "many prime values" (extended)
17. site:mathoverflow.net polynomial highest asymptotic density of prime values higher degree
18. site:math.stackexchange.com quartic polynomial more primes than Euler Hardy-Littlewood constant
19. polynomial whose roots are sums of roots of quadratics "prime values" multiquadratic Chebotarev ...
20. arXiv prime-rich polynomials large Bateman-Horn constant construction degree 4 8 2023 2024 2025 (extended)
21. Dress Olivier "Polynômes prenant des valeurs premières" Experimental Mathematics 1999
22. Kurokawa "Hardy-Littlewood constants" Euler products Artin L-functions
23. Boston Greenwood "Quadratics representing primes"
24. "Hardy-Littlewood constant" octic OR "degree 8" polynomial prime values record
25. several discriminants covering every small prime quadratic non-residue "prime-producing" polynomial product of quadratic characters sieve

Read in full or in part: arXiv:1402.7312, arXiv:1508.07821, arXiv:1807.08899 (Section 6.4), Jones-Zvonkin (abstract and introduction), the Jacobson-Williams CORR 99-32 abstract, OEIS A331950, the OEIS search for "Hardy-Littlewood constant" records, and the arXiv:2508.02821 abstract (quadratic Heegner family; no composita).

## Gaps

- MathOverflow, math.stackexchange and Rivera's Prime Puzzles pages never came up in the results, so they are effectively unsearched.
- Ribenboim's books and Mollin's monograph were not read.
- The full texts of the Mollin, Boston-Greenwood and Jacobson-Williams papers were not read (AMS returns 403).
- The original MathOverflow thread by "joro" was not found.
- [inference] Because the construction is natural, an unindexed note, thesis or forum post could well contain it.
