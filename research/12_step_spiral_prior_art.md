# 12. Prior-art search: Gaussian rising-factorial primes and their y^2 = x^3 - x proof

Date: 2026-12-02. Literature and web search only. Nothing was computed.
"Not found in this search" is the strongest negative used. Nothing here claims novelty.

The family: N(z, m) = Norm(z(z+1)...(z+m-1) - i), with z a Gaussian integer and m >= 8. With z = 1 this is (m!)^2 + 1.
The proof: P = z(z+1)...(z+m-1) is divisible by 4, so pi = P - i is congruent to -i mod 4. The curve y^2 = x^3 - x modulo the prime N then has Norm(P) points, a number already split into small known primes. One Pocklington / Goldwasser-Kilian check on that single curve proves N prime.

## How the sources were read

All pages were read through an automated fetch-and-summarise tool, so even "read in full" means I saw a faithful summary of the whole page, not every line myself.
- **Read in full (HTML):**
  - OEIS A046029, its internal format, the attached Primeform digest (a046029.txt) and its b-file
  - OEIS A020549, A051739, A106377, A106381
  - Two OEIS keyword searches
  - PrimePages: Factorial top-20 page, a database search and the entry page for rank 1365
  - Wikipedia "Elliptic curve primality"
  - ar5iv full text of arXiv:1710.04887 (Ruiz Duarte)
  - ar5iv full text of arXiv:1404.0107 (Abatzoglou-Silverberg-Sutherland-Wong). Only the first 100,000 of about 123,000 characters were read; the unread tail is mostly the algorithms, examples and references.
- **Abstract page only:** arXiv:0912.2116 (Tsumura), arXiv:2212.04463 (Rao), arXiv:1710.04887 (abstract also read).
- **Search snippets or other papers' descriptions only, not opened:**
  - Denomme-Savin (2008)
  - Gross (2005)
  - Chudnovsky and Chudnovsky (1986)
  - Bosma's 1985 Amsterdam report
  - Bosma-van der Hulst (1990)
  - Berrizbeitia-Berry (2004)
  - Berrizbeitia-Iskra (2010)
  - Atkin-Morain (1993)
  - Crandall-Pomerance
  - PrimeGrid forum pages
- **Not opened:** No PDFs, following the no-downloads rule. The academia.edu copy of Bosma-van der Hulst returned HTTP 403. I did not reach the Primeform group's archive on Yahoo or groups.io; only the OEIS-hosted digest.

---

## Q1. "Gaussian factorial / primorial primes": what they are. Verdict: FOUND (for z = 1 and for Gaussian primorials)

- **OEIS A046029, "Numbers k such that (k!)^2 + 1 is prime"** (https://oeis.org/A046029). Terms: 0, 1, 2, 3, 4, 5, 9, 10, 11, 13, 24, 65, 76, 127162.
  - a(14) = 127162 was added by Ryan Propper on 25 Jun 2025, with a comment that a(15) > 150000.
  - Earlier search bounds: R. Stephan (2002), G. Cunningham (2004), C. Greathouse (2006), R. Price (2011, a(14) > 16000).
  - Links: Mike Oakes, "Re: Gaussian primorial and factorial primes", Primeform Yahoo group message 10881, 21 Dec 2010; and a digest of 7 messages by Oakes, Andrew Walker and David Broadhurst, 20-21 Dec 2010 (https://oeis.org/A046029/a046029.txt).
- **The digest itself, read in full.** Despite the thread title, the 7 messages define no Gaussian factorial or primorial and mention neither norms in Z[i] nor y^2 = x^3 - x.
  - Forms discussed: (n!)^2 + 1, (n!)^2 + n! + 1, (n!)^2 - n! + 1, and Phi_5(n!).
  - Proofs discussed: classical N-1 / N+1 (Brillhart-Lehmer-Selfridge, BLS), PRP tests, a "CHG" proof (left undefined in the thread), and ECM factoring to help the proofs.
  - Sizes: Oakes ran PFGW on (n!)^2 + 1 to about n = 10,632 (largest prime index 76). Broadhurst proved Phi_5(244!) with CHG and reported Phi_5(2415!) as a 28,493-digit PRP.
  - My own reading, not stated in the digest: the "Gaussian" label fits because (n!)^2 + 1 = Norm(n! + i), and (n!)^2 -/+ n! + 1 are norms of n! +/- omega in the Eisenstein integers.
  - The earlier thread messages before 20 Dec 2010 were not reached, so I cannot say whether a true Gaussian primorial was defined there.
- **PrimePages entry 127162!^2 + 1** (https://t5k.org/primes/page.php?rank=1365). It has 1,187,715 digits, was submitted June 2025 (code p450: Propper, OpenPFGW) and is listed as proven.
  - The log shows a PFGW N-1 BLS proof with "factored part 33.97%", run time about 25.4 h.
  - It is the largest of 9 PrimePages entries containing "!^2". The others are (n!)^2 +/- n! + 1 primes of 13,599-48,341 digits from 1999-2002.
- **OEIS A020549 ((n!)^2 + 1)** and **A051739 (primes of that form)** (https://oeis.org/A020549, https://oeis.org/A051739). These are plain data plus the classical "infinitely many primes 4k+1" remark. Neither mentions Gaussian structure.
- **OEIS A106377, A106379, A106381, A106383** (Sven Simon, 2005; extended by Amiram Eldar, 2025). These are the true "Gaussian primorial primes": products of first-quadrant Gaussian primes ordered by norm, plus or minus 1 or i, tested for Gaussian primality.
  - A106377 has 17 terms; norms checked to 5,700 (Mathar).
  - The entries give no primality-proof method and only small sizes.
- **OEIS "Gaussian integer factorials"**: A204043 (circle), A204041 (square), A204044 (lozenge). These are products of all nonzero Gaussian integers in a region, seen in search snippets only.
  - An OEIS search for "Gaussian factorial" returned only A216919 and A275880, which are the unrelated integer "Gauss factorial".
- **Queries tried:**
  - "Gaussian primorial" primes
  - "Gaussian factorial" OEIS product Gaussian integers norm
  - (127162!)^2+1 prime
  - primeform "Gaussian primorial and factorial primes"
  - OEIS searches "Gaussian factorial" and "Gaussian primorial"
  - PrimePages description searches "127162" and "!^2"

## Q2. The general family with a moving start z. Verdict: NOT FOUND in this search (z = 1 FOUND; real-integer cousins PARTLY)

- I found no record of Norm(z(z+1)...(z+m-1) - unit) for non-real z, by any name: Gaussian rising factorial, Gaussian Pochhammer, or product of consecutive Gaussian integers.
- **The z = 1 case is A046029** (Q1).
- **Real-integer analogues exist:**
  - **OEIS A083521** (https://oeis.org/A083521): smallest prime equal to a product of n consecutive integers + 1. It notes that four consecutive integers + 1 is always a square.
  - **OEIS A073688**: groupings of consecutive integers whose products + 1 are prime.
  - **OEIS A265609**: array of rising factorials, with no primality content.
  - **Standard factorial-family primes**, seen in snippets: n! +/- 1 (Q4), multifactorials such as 525806!7 + 1 on PrimePages, and (n!)^2 +/- n! + 1.
- **Queries tried, none of which hit the Gaussian moving-start family:**
  - primes of the form x(x+1)(x+2)...(x+k)+1
  - "Pochhammer" / "rising factorial" primes +1 OEIS
  - Gaussian integers product consecutive "a+bi" norm prime factorial analog
  - "consecutive Gaussian integers" product prime norm
  - OEIS (n!)^2+1 generalization rising factorial squared plus one
  - OEIS search "Gaussian integers" consecutive prime product (returned only A000129 and A001481)

## Q3. Is the proof method known? Verdict: PARTLY. The ingredients are classical and published; this exact use was not found.

The ingredients and their sources:
- **Point count on y^2 = x^3 - Dx with Frobenius a primary Gaussian prime.** This is a classical textbook theorem (Gauss; e.g. Ireland-Rosen ch. 18). I cite it from background knowledge; I did not read it in this search.
- **Primality tests that use the CM curve y^2 = x^3 - x and its Z[i] structure for special sequences:**
  - **Denomme and Savin**, "Elliptic curve primality tests for Fermat and related primes", J. Number Theory (2008), snippets only. Tests for 2^(2^k) + 1 and 3^(2^k) - 3^(2^(k-1)) + 1, using y^2 = x^3 - x and the degree-2 endomorphism 1+i.
  - **Tsumura**, "Primality tests for Fermat numbers and 2^(2k+1) +/- 2^(k+1) + 1", arXiv:0912.2116 (2009), abstract only. A different elliptic-curve test; these numbers are norms of Gaussian Mersennes.
  - **Gross**, "An elliptic curve test for Mersenne primes", J. Number Theory 110 (2005) 114-119, snippets only. Uses CM by Q(i), on y^2 = x^3 - 12x.
  - **Ruiz Duarte**, "Geometric primality tests using curves of genus 1 & 2", arXiv:1710.04887 (2017), read in full via ar5iv. Uses y^2 = x^3 - x with CM by Z[i] for p^2 16^n + 1 = Norm(p 4^n + i). The groups there have order a power of 2 or 5, not an arbitrary factored order.
- **A general "known factored order from CM" framework:** Abatzoglou, Silverberg, Sutherland, Wong, "A framework for deterministic primality proving using elliptic curves with complex multiplication", arXiv:1404.0107; Math. Comp. 85 (2016). Read in full (first 100k characters). Earlier paper on the Q(sqrt(-7)) case: arXiv:1202.3695, ANTS X (2013), not opened.
  - They take N = Norm(pi) with pi = 1 + gamma alpha_1^k_1 ... alpha_s^k_s. So pi - 1 has a known factorisation, and CM makes the group order a known product.
  - Their Theorem 3.5/3.6 is a Pocklington-style check: multiply by the known order, then check each prime cofactor.
  - Q(i) with lambda = 1+i is allowed in their Theorem 4.8, but is not their focus.
  - Their alpha_i are fixed in advance. Remark 4.12 says they do not know how to systematically find primes where pi - 1 is highly factored.
  - **This is the closest published match.** The idea of the method is there. The step that is not, as far as I read, is a product of many different consecutive elements (z+j) on the Q(i) curve with a unit shift.
- **Older roots, snippets only:**
  - Chudnovsky and Chudnovsky, Adv. Appl. Math. 7 (1986) 385-434: a general CM method for special sequences.
  - Bosma, "Primality testing using elliptic curves", Univ. Amsterdam Report 85-12 (1985): Lucas-type analogues for elements of Z[i] and Z[zeta_3] using CM by Q(i) and Q(sqrt(-3)).
  - Bosma-van der Hulst (Eurocrypt '89): about Jacobi sums. Not this method.
  - Rao, arXiv:2212.04463 (2022), abstract only: Lenstra-type test on CM curves for integers of a norm form.
  - Berrizbeitia-Berry, Math. Comp. 73 (2004), and Berrizbeitia-Iskra, Math. Comp. 79 (2010), citations only: Gaussian-integer Lucasian tests, including for Gaussian Mersenne norms.
- **General ECPP:**
  - Wikipedia, read in full: states the Goldwasser-Kilian criterion and Atkin-Morain's choice of D, and says D = -3, -4 are "much more easily done". It gives no explicit D = -4 orders.
  - The fact that for N = a^2 + b^2 the D = -4 curves have the orders N + 1 +/- 2a and N + 1 +/- 2b (one of which equals Norm(pi - unit)) is, to my knowledge, standard in Atkin-Morain (1993) and Crandall-Pomerance. I could not open those texts to confirm the exact wording.
  - I found no source or forum thread using the names "Gaussian N-1 test" or "Gaussian Pocklington", and none on software (PFGW, Primo, Enge's CM, PARI) that special-cases such forms.
- **Queries tried:**
  - ASSW arXiv 1404.0107
  - Denomme Savin "Elliptic curve primality tests for Fermat and related primes"
  - Denomme Savin Journal of Number Theory 2008
  - primality test y^2=x^3-x Gaussian integer "pi - 1" CM by Z[i] norm prime fully factored group order
  - Morain ECPP special form discriminant -4 y^2=x^3-ax order known
  - Chudnovsky 1986 formal groups
  - Gross Mersenne 2005
  - ECPP discriminant -4 possible orders p+1-2a Atkin Morain Crandall Pomerance
  - Gaussian Mersenne primes proof norm Lucas test
  - Bosma 1985 primality testing using elliptic curves
  - Bosma van der Hulst faster primality testing
  - Berrizbeitia Berry biquadratic reciprocity Gaussian Pocklington
  - mersenneforum elliptic curve primality proof y^2=x^3-x known group order (no forum hit)

**Important for the comparison: the z = 1 case does not need the curve.** For (n!)^2 + 1, N - 1 = (n!)^2 is already factored, and PFGW proves it with an ordinary N-1 test (the 127162 log above). The curve is only needed when z is not real, where N - 1 is not factored but Norm(pi + i) = Norm(P) is.

## Q4. How factorial-type primes are tested and proven, and the records. Verdict: FOUND

- **PrimePages Factorial top 20** (https://t5k.org/top20/page.php?id=30), read in full.
  - Largest: 632760! - 1 (3,395,992 digits, Oct 2024), then 422429! + 1 (2,193,027 digits, Feb 2022), 308084! + 1 and 288465! + 1.
  - The page says both forms were searched to n = 10000 by Caldwell-Gallot (2002).
- **How they are proven.** n! +/- 1 have N -/+ 1 = n! fully factored, so the proof is a classical N-1 or N+1 (BLS) test in PFGW.
  - Search snippets of PrimePages logs show "N-1 ... Brillhart-Lehmer-Selfridge with factored part 33.75%" for 288465! + 1, and an N+1 BLS proof for 632760! - 1.
  - PrimeGrid's Factorial Prime Search sieves with Fpsieve and tests and proves with PFGW. These are snippets from the PrimeGrid forum and project pages, which I did not read in full.
- **Record for (n!)^2 + 1:** 127162!^2 + 1, 1,187,715 digits, proven June 2025 by PFGW N-1 (BLS), about 25.4 hours (details in Q1).
- **Special arithmetic.** No source I read describes special fast arithmetic for factorial forms. PFGW runs on George Woltman's GWNUM FFT library with generic modular reduction, because n! is not of the k*b^n +/- c shape that GWNUM reduces specially; that last point is my background knowledge, not from a page read here. The only special parts are the sieves (Fpsieve, fsieve, psieve) and the free N -/+ 1 factorisation.
- **Queries tried:**
  - t5k "!^2 + 1" factorial prime 127162
  - PrimeGrid factorial prime search PFGW proof n!+1 N-1 test sieve fsieve
  - "127162!^2+1" Propper (no hit)
  - PrimePages database searches

---

## Bottom line for a non-specialist

- **The z = 1 member is well known.** (n!)^2 + 1 primes are in OEIS, and one with 1.19 million digits was proven in 2025. That case does not need the curve, because ordinary N-1 proofs already work.
- **The proof idea is known.** Using a Gaussian-integer curve whose point count is a known product, then a Pocklington-style check, is published for special sequences (Bosma 1985, Chudnovskys 1986, Gross 2005, Denomme-Savin 2008, and above all Abatzoglou-Silverberg-Sutherland-Wong 2014/2016).
- **What I did not find** is the specific family Norm(z(z+1)...(z+m-1) - i) with non-real z, or anyone applying that method to it. That is a "not found in this search", not a proof of novelty.
- **Gaps that could hide prior art:**
  - Atkin-Morain and Crandall-Pomerance were not opened.
  - The full Primeform archive was not reached.
  - zbMATH/MathSciNet and mersenneforum were not searched directly.
