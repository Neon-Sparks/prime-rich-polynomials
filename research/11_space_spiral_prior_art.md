# 11. Prior-art search: the two-parameter family Norm(z^L - i*w^L)

Date: 2026-12-02. Literature search only; nothing was computed.

Family: z, w Gaussian integers, coprime, exactly one divisible by 1+i, L a power of two,
N(z, w) = Norm(z^L - i*w^L) = |z^L - i*w^L|^2.

One observation that frames the whole search (it follows from the definition and was not
taken from any source): if z = a and w = b are rational integers, then
N(a, b) = a^(2L) + b^(2L). So the integer-coefficient slice of the family is exactly the
"extended" or two-base generalized Fermat numbers a^(2^n) + b^(2^n). That slice is well
known. The Gaussian (non-real) part of the family is what this search could not find.

The strongest negative used below is "not found in this search". No novelty is claimed.

## What was read and how

- Read in full as web pages (HTML): OEIS A291944 and A253633; the OEIS wiki page
  "Generalized Fermat primes" (a stub); the PrimePages Top Twenty page for generalized Fermat
  primes; the PrimePages biography page for Gallot's GFN search; the arXiv HTML (ar5iv) of
  arXiv:1404.0107, first 100,000 characters of about 123,000; the arXiv HTML of
  arXiv:2505.14150 (Rossi); OEIS search result lists.
- Abstract or search snippet only: Björn and Riesel (1998); Dubner and Gallot (2002) (AMS
  returned 403); Percival (2003) (AMS returned 403; the author's PDF was fetched but could not be
  rendered as text, so only the abstract as reported by the search engine was used);
  Bethune and Gallot (2015, Genefer); Chudnovsky and Chudnovsky (1986); Gurevich and
  Kunyavskii (2012); Rao (arXiv:2212.04463, abstract page); Brunotte, Kirschenhofer and
  Thuswaldner (2011); Kirschenhofer and Thuswaldner survey (arXiv:1312.0386, table of contents
  as reported by snippet); Kirschenhofer, Pethő, Surer and Thuswaldner (2010); Akiyama,
  Frougny and Sakarovitch (2008); Ruiz Duarte (arXiv:1710.04887, snippet only, already known).
- Not reachable by this search: mersenneforum.org threads. Every query with "mersenneforum"
  or `site:mersenneforum.org` returned no forum pages at all, so forum coverage is a real gap.
  PrimeGrid forums and the Lifchitz PRP Top Records search pages were also not reached
  directly.

---

## Question 1. Does the family appear anywhere?

**Verdict: PARTLY.** The rational-integer slice (z, w real) is the classical two-base
generalized Fermat family and is well documented. The Gaussian two-parameter family
Norm(z^L - i*w^L) with non-real z or w, and the phrase "generalized Fermat numbers with
Gaussian integer bases", were not found in this search.

Sources:

1. A. Björn and H. Riesel, "Factors of generalized Fermat numbers", Mathematics of
   Computation 67 (1998), 441-446; erratum Math. Comp. 74 (2005), 2099.
   https://doi.org/10.1090/S0025-5718-98-00891-6 (abstract/snippet only).
   Searches for prime factors k*2^m + 1 of F_n(a, b) = a^(2^n) + b^(2^n) for all coprime
   a, b <= 12; reports that all such numbers with n <= 7 are completely factored. Integer
   bases only.
2. OEIS A291944, "least A such that A^(2^n) + B^(2^n) is prime for some 0 < B < A"
   (J. S. Nielsen, 2018). https://oeis.org/A291944 (read in full).
   Calls these "extended generalized Fermat primes", notation F_n(A, B) or xGF(n, A, B);
   largest listed terms (n = 17, 18, e.g. 200^262144 + 119^262144) point to PRP listings;
   a(14) is stated to be a 38,248-digit PRP. Integer bases only; no proofs for the large terms.
3. OEIS A253633, least b with b^(2^n) + (b-1)^(2^n) prime. https://oeis.org/A253633 (read in
   full). Same "extended generalized Fermat" wording; large terms are PRPs (PARI
   `ispseudoprime`), no proofs.
4. OEIS wiki, "Generalized Fermat primes" (stub) and MathWorld "Generalized Fermat Number".
   https://oeis.org/wiki/Generalized_Fermat_primes ,
   https://mathworld.wolfram.com/GeneralizedFermatNumber.html (snippet for MathWorld).
   Record Riesel's (1994) wider definition a^(2^n) + b^(2^n). Nothing over Z[i].
5. PrimePages Top Twenty "Generalized Fermat", https://t5k.org/top20/page.php?id=12 (read).
   One base only, b^(2^n) + 1. No two-base or Gaussian category.
6. Closest Gaussian-integer prime families that do exist (for orientation, not matches):
   Gaussian Mersenne norms (1 +/- i)^n - 1 on the PrimePages
   (https://t5k.org/top20/page.php?id=41) and P. Berrizbeitia and B. Iskra, "Gaussian
   Mersenne and Eisenstein Mersenne primes", Math. Comp. 79 (2010)
   (https://www.ams.org/journals/mcom/2010-79-271/S0025-5718-10-02324-0, snippet only);
   OEIS A057429 ((1+i)^n - 1 norm prime) and A124112. These have base 1+i and a unit offset,
   not z^L - i*w^L.

Queries tried (all mathematical terms only):
- `generalized Fermat numbers Gaussian integers a^(2^n)+b^(2^n) primes` - integer GFN material only.
- `Gaussian Fermat primes norm (1+i)^n search "Gaussian" generalized Fermat` - Gaussian Mersenne only.
- `"generalized Fermat" "Gaussian integers" primes (a+bi)^(2^n) norm` (extended mode) - nothing on the family.
- `mersenneforum Gaussian integer generalized Fermat norm prime search` - no forum pages.
- `site:mersenneforum.org Gaussian generalized Fermat` - no forum pages returned.
- `mersenneforum "GFN" "a^2^n+b^2^n" OR "x^2^n+y^2^n" probable prime search` - no forum pages.
- `largest known primes of form a^(2^n)+b^(2^n) "generalized Fermat" two bases record PFGW` - one-base records only.
- `Lifchitz PRP records form "a^n+b^n" generalized Fermat two bases search page` - led to A291944.
- `"extended generalized Fermat" primes xGF a^(2^n)+b^(2^n) proof OR program` - OEIS, PFGW xGF notation for divisibility checks.
- OEIS searches: `Gaussian Fermat norm`; `"Gaussian prime" "2^n" + i` - no sequence for norms of z^(2^n) +/- i or of z^L - i*w^L.

---

## Question 2. Is the homogeneous / two-base representation for arithmetic modulo a^n + b^n known?

**Verdict: PARTLY.** Two pieces are known: (a) Gallot's observation that the weighted
transform works on a polynomial in base b, which gives fast arithmetic for b^(2^n) + 1 (one
base), and (b) Percival's extension of the discrete weighted transform to moduli of the form
a +/- b where the primes dividing ab are small, which by its abstract covers two-base
integer numbers such as a^(2^n) + b^(2^n) with small a, b. The specific representation
asked about (digits on the mixed powers z^k*w^(L-1-k), wrap-around z^L = i*w^L, a carry
multiplied by w, scaling by w^(L-1), Gaussian z and w) was not found in this search. Because
Percival's full text could not be read, it is not known whether his construction is the
same homogeneous representation in the integer case; this needs checking against the paper
itself.

Sources:

1. C. Percival, "Rapid multiplication modulo the sum and difference of highly composite
   numbers", Math. Comp. 72 (2003), 387-395.
   https://www.ams.org/mcom/2003-72-241/S0025-5718-02-01419-9/ (abstract via search
   snippet only; AMS page 403, author PDF not renderable here).
   Extends the Crandall-Fagin discrete weighted transform to multiplication modulo any a +/- b
   whose product ab has only small prime factors (e.g. k*2^n +/- 1), and proves rounding-error
   bounds for floating-point FFT multiplication. This is the closest prior art for
   integer two-base moduli; it is the first thing to read in full.
2. H. Dubner and Y. Gallot, "Distribution of generalized Fermat prime numbers", Math. Comp. 71
   (2002), 825-832. https://www.ams.org/journals/mcom/2002-71-238/S0025-5718-01-01350-3
   (abstract/snippet only). Describes a probable-prime test for b^(2^n) + 1 "as fast as"
   testing 2^m - 1. One base.
3. PrimePages biography of Gallot's GFN search, https://t5k.org/bios/page.php?id=753 (read).
   Says the weighted transform is a polynomial operation, so numbers need not be written in
   base 2; implemented in Proth.exe (1999). Covers only b^n + 1.
4. I. A. Bethune and Y. Gallot, "Genefer: Programs for Finding Large Probable Generalized
   Fermat Primes", Journal of Open Research Software 3 (2015).
   https://doi.org/10.5334/jors.ca (abstract page only). PRP (Fermat) tests of b^(2^n) + 1 on
   CPUs and GPUs; no two-base form mentioned.
5. R. Crandall and B. Fagin, "Discrete weighted transforms and large-integer arithmetic",
   Math. Comp. 62 (1994). https://www.ams.org/mcom/1994-62-205/S0025-5718-1994-1185244-1/
   (title/snippet only). The IBDWT origin.
6. Björn and Riesel (1998), as in Q1: factor search only, not an arithmetic method.
7. Related but different: L. Rossi (arXiv:2505.14150, see Q4) writes Gaussian integers in a
   Gaussian rational base alpha = p/q, which is the same "digits with a carry multiplied by the
   denominator" idea as a number system, but not as modular arithmetic modulo a^n + b^n.

Queries tried:
- `primality of a^n+b^n two bases FFT weighted transform "a^n+b^n" program test` - nothing specific.
- `Dubner Gallot "Distribution of generalized Fermat prime numbers" discrete weighted transform test`.
- `genefer "a^2^n+b^2^n" OR "two bases" generalized Fermat program mersenneforum` - nothing.
- `modular multiplication modulo a^n+b^n representation digits a^k b^(n-1-k) homogeneous negacyclic convolution` - only x^n + 1 (negacyclic) material.
- `fast reduction modulo "a^n + b^n" OR "x^n + c" non-unit c weighted convolution large integer arithmetic` - nothing specific.
- `Percival "Rapid multiplication modulo the sum and difference of highly composite numbers"` - found (1).
- `site:mersenneforum.org "a^n+b^n" primality test program two bases gwnum` - no forum pages.
- `Genefer program generalized Fermat b^2^n+1 only form supported transform implementation` - found (4).
- `multiplication modulo "p^n - q^n" OR "p^n + q^n" rational base representation digits carry FFT` - nothing specific.

---

## Question 3. Is there a primality proof for Norm(z^L - u*w^L) with w not a unit?

**Verdict: NOT FOUND in this search.** The existing CM / formal-group frameworks all need
pi - (unit) (equivalently the group order) to have an explicitly known factorisation, of the
shape gamma*alpha_1^k_1*...*alpha_s^k_s with fixed elements. With w = 1, pi = z^L - i gives
pi + i = z^L, which fits; with w a non-unit, pi - u = z^L - i*w^L - u has no such known
factorisation for any unit u, and no source found addresses it. Even for the rational slice
a^(2^n) + b^(2^n) (both > 1), the large known examples are listed only as PRPs (OEIS
A291944, A253633); no proof method specific to two-base GFNs was found.

Sources:

1. A. Abatzoglou, A. Silverberg, A. V. Sutherland, A. Wong, "A framework for deterministic
   primality proving using elliptic curves with complex multiplication", Math. Comp. 85
   (2016); arXiv:1404.0107. https://arxiv.org/abs/1404.0107 (read about 80% of the HTML).
   Tests F_k = Norm(pi_k) with pi_k = 1 + Lambda_k, Lambda_k = gamma*alpha_1^k_1...alpha_s^k_s
   for fixed gamma, alpha_i in an imaginary quadratic order; the factorisation of Lambda_k is
   what makes the test work. Examples are Q(sqrt(-2)) and Q(sqrt(-15)); Q(i) appears only in
   the classification of allowed fields. No example of the form z^L - u*w^L with w non-unit.
2. Same authors, "Deterministic elliptic curve primality proving for a special sequence of
   numbers", ANTS X (2013); arXiv:1202.3695. https://arxiv.org/abs/1202.3695 (snippet only).
   CM by Q(sqrt(-7)); one special sequence.
3. D. V. Chudnovsky and G. V. Chudnovsky, "Sequences of numbers generated by addition in formal
   groups and new primality and factorization tests", Advances in Applied Math. 7 (1986),
   385-434. https://doi.org/10.1016/0196-8858(86)90023-0 (review snippets only).
   Norms of 1 + alpha_0*alpha_1^k in imaginary quadratic fields; also factoring Norm(alpha)
   using a partial factorisation of Norm(alpha +/- 1). Again needs the shifted element factored.
4. A. Gurevich and B. Kunyavskii, "Deterministic primality tests based on tori and elliptic
   curves", Finite Fields Appl. 18 (2012), 222-236; MPIM preprint 2010-91.
   https://archive.mpim-bonn.mpg.de/id/eprint/2235 (abstract only). General group-scheme
   framework recovering Gross and Denomme-Savin; Pocklington-type test made deterministic on
   restricted families.
5. T. Rao, "Extending Lenstra's primality test to CM elliptic curves and a new quasi-quadratic
   Las Vegas algorithm for primality", arXiv:2212.04463 (2022). https://arxiv.org/abs/2212.04463
   (abstract only). Fast certification for N = Norm(gamma*iota^n + b) with small-norm gamma, a
   fixed prime iota and b a root of unity mod iota^n. Two free Gaussian parameters z, w are not
   of this shape.
6. Already known and not re-searched: Denomme and Savin (2008); E. Ruiz Duarte,
   arXiv:1710.04887 (snippet confirms it treats p^2*16^n + 1 via p*4^n + i in Z[i] on
   y^2 = x^3 - x).

Queries tried:
- `Abatzoglou Silverberg Sutherland Wong "deterministic elliptic curve primality proving" CM families`.
- `elliptic curve primality test y^2=x^3-x Gaussian integer norm "complex multiplication" special form primes Gross test generalization`.
- `primality proof "x^n+y^n" or "a^(2^n)+b^(2^n)" N-1 not factored proving generalized Fermat two bases ECPP` - nothing on proofs.
- `PRP top records "a^n+b^n" probable primes Lifchitz largest` - points to PRP lists, no proof method.
- `Gurevich Kunyavskii "deterministic primality tests based on tori and elliptic curves"`.
- `Chudnovsky "Sequences of numbers generated by addition in formal groups and new primality and factorization tests" 1986`.

---

## Question 4. Gaussian-base number systems with a carry multiplied by another Gaussian integer: is non-termination known, and is there a termination condition?

**Verdict: PARTLY (the phenomenon is FOUND; a simple condition is NOT FOUND).**
Digit expansions in a Gaussian rational base alpha = p/q (digits fixed, each step dividing by
alpha so the carry is multiplied by the denominator) are studied, and it is known and shown by
example that the expansion of a Gaussian integer can fail to terminate and run into a cycle.
Termination for all inputs is called the finiteness property; it is equivalent to the
finiteness property of an associated shift radix system and can be decided for a given base
by a witness-set algorithm, but no closed-form criterion in terms of |alpha|, p or q was found.
The modular, wrap-around version (carry leaving the top digit re-enters at the bottom times a
unit, as in arithmetic modulo z^L - i*w^L) was not found in this search.

Sources:

1. L. Rossi, "Digit expansions in rational and algebraic basis", arXiv:2505.14150 (2025).
   https://arxiv.org/abs/2505.14150 (HTML read). Generalises the rational base system to a
   non-real Gaussian rational base alpha with |alpha| > 1 and digit set {0, ..., |a_0| - 1}
   from the minimal polynomial. Gives an explicit example (alpha = (3+2i)/3, N = 6i) whose
   integer expansion never reaches zero (one digit repeats forever); shows the backward
   division map is conjugate to a shift radix system, so the finiteness property of alpha is
   equivalent to that of the SRS, and uses a witness-set algorithm to check it (e.g. for
   alpha = (-1+3i)/2). For negative rational bases a/b with -a > b > 2 it proves termination.
   No simple criterion for Gaussian bases.
2. S. Akiyama, C. Frougny, J. Sakarovitch, "Powers of rationals modulo 1 and rational base
   number systems", Israel J. Math. 168 (2008).
   https://www.irif.fr/~cf/publications/IJM.pdf (snippet only). The p/q system for
   integers p > q > 1; digits computed right to left; base case of all the above.
3. H. Brunotte, P. Kirschenhofer, J. M. Thuswaldner, "Shift radix systems for Gaussian integers
   and Pethő's loudspeaker", Publ. Math. Debrecen 79 (2011), 341-356.
   https://publi.math.unideb.hu/paper/1604/abstract/10_5486_PMD_2011_5137_abstract.pdf
   (abstract/snippet only). Defines Gaussian SRS; finiteness property means all orbits end in
   zero; the parameter region where it holds has a fractal boundary ("Pethő's loudspeaker").
4. P. Kirschenhofer and J. M. Thuswaldner, "Shift radix systems - a survey", arXiv:1312.0386
   (2014). https://arxiv.org/abs/1312.0386 (table of contents via snippet). Sections on
   algorithms deciding the finiteness property, the boundary case, and periodic orbits.
5. P. Kirschenhofer, A. Pethő, P. Surer, J. Thuswaldner, "Finite and periodic orbits of shift
   radix systems", J. Théorie des Nombres de Bordeaux 22 (2010), 421-448 (snippet only).
   Studies exactly the non-zero cycles that stop termination.
6. Standard background (snippet only): Gaussian integer bases -n + i with digits
   {0, ..., n^2} form canonical number systems (attribution to Kátai and Szabó is from
   general knowledge, not from a page read here); this is the integer-base,
   no-denominator case.

Queries tried:
- `rational base number system complex Gaussian integers base p/q generalization Akiyama Frougny Sakarovitch` - core p/q papers, nothing complex.
- `"rational base" number system "algebraic base" or "number field" generalization alpha/beta numeration Gaussian` - found Rossi.
- `Kirschenhofer Thuswaldner "Shift radix systems - a survey" finiteness property periodic orbits`.
- `Gaussian rational base expansion finiteness property cycles "Gaussian integer" numeration non-terminating carry`.
- `"Shift radix systems for Gaussian integers" Pethő loudspeaker Brunotte Kirschenhofer Thuswaldner`.

---

## How thorough this was

About 25 web searches and 12 page fetches, using only mathematical terms. Strong coverage
of journal literature, OEIS and the PrimePages; no coverage of mersenneforum or PrimeGrid
forums (the search engine returned no pages from them), which is where informal two-base or
Gaussian experiments would most likely be posted. Several key papers (Percival 2003,
Dubner-Gallot 2002, Björn-Riesel 1998, Chudnovsky 1986) were seen only as abstracts or
snippets. Next steps if wanted: read Percival (2003) in full to see whether his a +/- b
construction is the homogeneous representation in the integer case; search mersenneforum
directly through its own search page for "xGF", "a^2^n+b^2^n" and "Gaussian".
