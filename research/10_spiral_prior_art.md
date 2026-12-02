# Prior-art search: norms of z^L − i with a Gaussian base (1 December 2026)

Object checked: N(z) = Norm(z^L − i) = (a² + b²)^L − 2·Im(z^L) + 1, z = a + bi, a ≡ b (mod 2), L = 2^k ≥ 4, with the exponent fixed and the base running over Z[i]. The search also covered the proof, the arithmetic and the siblings in other class-number-one fields.

Method: web searches (standard engine, several phrasings per item), arXiv full-text API queries, OEIS term and keyword searches, Semantic Scholar "cited by" lists, and full reading of the key papers. Full texts actually read: ASSW 2016 (arXiv:1404.0107v3, all 22 pages), Rao (arXiv:2212.04463v2), Ruiz Duarte (arXiv:1710.04887, the sections on p²16^n + 1), Onuki (arXiv:2211.15137v6, HTML), the ANTS X paper (arXiv:1202.3695, via ar5iv). Other sources were read as abstracts or record pages only; these are marked.

Small checks (Python, this session, all values below 10^10):
- Factor law (1): 384 prime factors of N(z) for L = 4 (|a|,|b| ≤ 9) and L = 8 (|a|,|b| ≤ 3). Every one is ≡ 1 (mod 4L), or ≡ −1 (mod 2L) and divides N to at least the second power. No exceptions.
- Point count (3): for every prime N(z) < 60,000 with L = 4 (N = 17, 257, 10193), some twist y² = x³ − kx with k ≤ 11 has exactly (a² + b²)^4 points.
- Identity: N(z) = Norm from Q(ζ_{4L}) to Q of (a + bi − ζ_{4L}). Checked numerically for L = 4; it also follows from z^L − i = ∏(z − ζ) over the ζ with ζ^L = i. So N is a value of an incomplete norm form of the cyclotomic field Q(ζ_{4L}). This is what gives the factor law.

---

## A. The family itself: NOT FOUND (closest pieces are slices of it, listed below)

I found no source that defines Norm(z^(2^k) ± i), or the "generalized Fermat number with a Gaussian base", with the exponent fixed and z running over Z[i]. I also found none that lists such primes.

What exists (each one differs from ours as stated):
- Generalized Fermat numbers a^(2L) + 1 = Norm(a^L − i). This is the b = 0 slice: one variable, rational base. PrimeGrid / Genefer; Dubner & Gallot, Math. Comp. 71 (2002).
- Riesel's two-base generalized Fermat numbers a^(2^n) + b^(2^n) (MathWorld, "GeneralizedFermatNumber"; Björn & Riesel, "Factors of generalized Fermat numbers", Math. Comp. 67 (1998), doi:10.1090/S0025-5718-98-00891-6; OEIS A123646). **This is already a two-dimensional family with a fixed exponent**, with prime factors ≡ 1 (mod 2^(n+1)), and its density per size range is of the same order as ours. It is the norm of a − ζb from the degree-2^n field Q(ζ_{2^(n+1)}), not from a quadratic field. As far as I found, no point-count proof exists for its large members. So claim (2), "a 2-D grid at fixed exponent gives far more primes than a^(2L) + 1", applies equally to this older family. It is not, on its own, a distinguishing feature.
- Gaussian Mersenne norms Norm((1 ± i)^n − 1): base fixed at 1 + i, exponent varies. Prime Pages archivable form "Gaussian Mersenne norm", https://t5k.org/top20/page.php?id=41. Chamberland, "Binary BBP-formulae for logarithms and generalized Gaussian-Mersenne primes", J. Integer Seq. 6 (2003) 03.3.7 (abstract only): the generalisation there is to cyclotomic Φ_m at (1 + i)/2, not to other bases. The Prime Pages entry notes that b^n − 1 in Z[i] forces b − 1 to be a unit, so for the −1 shape the base cannot vary. Our use of the unit i avoids exactly this obstruction.
- OEIS A103329 (T. D. Noe, 2005): exponents m for which (1 + i)^m − i is a Gaussian prime. Same unit i as ours, but the base is fixed and the exponent varies.
- Generalized unique primes Φ_3(−b^(2^n)) = Norm_{Z[ω]}(b^(2^n) + ω). These are the rational-base slice of the Eisenstein sibling (see D). Prime Pages archivable form "Generalized Unique", https://t5k.org/top20/page.php?id=44.

OEIS: the prime values for L = 4 (17, 257, 10193, 65537, 159233), all values for L = 4 (17, 257, 4097, 9809, 10193, 65537) and the prime values for L = 2 (17, 89, 113, 257, 433, 1097, 1217, 1297) all return "no match" (searched 1 Dec 2026).

Queries tried (22):
1. "Gaussian generalized Fermat" primes
2. generalized Fermat numbers over the Gaussian integers norm z^(2^n) + i
3. "generalized Fermat" "Gaussian integers" primes norm
4. primes of the form norm of z^n − 1, Gaussian integer base varies
5. "complex generalized Fermat" OR "Gaussian GFN" primes mersenneforum
6. mersenneforum.org only: Gaussian integer base generalized Fermat norm prime search
7. "a^4+2a^2b^2+b^4" prime "−4ab+1" (the L = 2 form)
8. norm of cyclotomic integer "x − zeta" prime values, binary form, Bateman–Horn
9. Yves Gallot Cyclo, Φ_n(b), Gaussian integer base
10. primes of the form |(a+bi)^n + 1|^2 / "(a+bi)^n" norm prime record
11. "generalized Fermat" primes "quadratic field" OR "number field", algebraic-integer base
12. "Gaussian Fermat numbers" OR "Gaussian Fermat primes"
13. Gaussian primes of form x^(2^n) − i / "z^(2^k) − i"
14. prime divisors ≡ 1 mod 2^(n+2) of the norm of x^(2^n) + i
15. primes a^(2^n) + b^(2^n), two bases
16. t5k.org / primes.utm.edu only: Gaussian integer norm prime archivable form
17. primegrid.com only: Gaussian GFN subproject
18. Chamberland 2003 generalized Gaussian-Mersenne, Gaussian base
19. arXiv API: all:"generalized Fermat" AND all:Gaussian AND all:prime (0 hits)

20–22. OEIS: the three term searches above, plus keyword searches "generalized Fermat" Gaussian and "Gaussian integer" "^8" norm prime (no relevant hits).

Pages followed: Prime Pages Gaussian Mersenne and Generalized Unique pages, the glossary, OEIS A103329, A057429, A182300, and the mersenneforum Gaussian-Mersenne threads (titles only). One forum thread, "Extension of Gaussian-Mersenne and Eisenstein-Mersenne Primes?" (mersenneforum.org/node/1055716), returned HTTP 403 and **was not read**. Its content is unknown and it may be relevant.

Specialist names: "norms of z^(2^k) − i", "Gaussian-base generalized Fermat numbers", or "prime values of an incomplete cyclotomic norm form Norm(x + yi − ζ_{4L})".

## B. The proof: PARTLY (mechanism known; this base-varying family not found)

Covered:
- ASSW 2016 (Abatzoglou, Silverberg, Sutherland, Wong, Math. Comp. 85 (2016) 1462–1483, doi:10.1090/mcom/3001, arXiv:1404.0107).
  - §3.1 defines F_k = N(1 + γ α_1^k1 … α_s^ks) for any imaginary quadratic K. Our N is F with γ = i, α = z, k = L, because z^L − i = −i(1 + i z^L).
  - Theorem 2.3 (a generalisation of Lenstra's Theorem 2) is the O_K-module Goldwasser–Kilian step: a point killed by Λ, with a suitable non-vanishing condition for each prime λ | Λ, proves primality when Norm(Λ) > (r^(1/4) + 1)². That is exactly the mechanism of claim (3).
  - But §4 (Theorems 4.7–4.8) shows that their *deterministic* version (a fixed point P chosen in advance by congruence conditions) only works when every prime dividing α lies over 2 or 3 in the listed cases. For Q(i) that means only λ = 1 + i, and Remark 4.10 says such ramified cases are better handled classically.
  - Remark 4.11 leaves as "an open problem" how to handle the non-abelian case, which "would permit more choices of the α_i".
  - Remark 4.12: they "do not know how to systematically find" π with π − 1 highly factored when the class number is above two.
  - So ASSW discuss varying α only as an obstacle to a *deterministic* test. They do not consider a randomized (Las Vegas) witness search over a family with fixed exponent and varying base.
- Denomme & Savin (J. Number Theory 2008; seen only through citations in ASSW and Ruiz Duarte; **not read**): Fermat numbers via y² = x³ − x, i.e. Norm(2^(2^(n−1)) + i).
- Ruiz Duarte, "Geometric primality tests using curves of genus 1 & 2", arXiv:1710.04887 (2017, read). It tests S = p²·16^n + 1 using the Gaussian factor p·4^n + i and y² = x³ − x, showing #E = p²16^n. Its Corollary 2.10 is our point-count identity in the special case z^L ↦ p·4^n (a real number). The base is fixed at 4, p is a small Proth-like multiplier, and n varies.
- Rao, arXiv:2212.04463 (2022, read): a Las Vegas test with average running time Õ(log² N) for N = Norm(γι^n + b), with ι a fixed prime of O_K and the exponent n varying. It explicitly excludes Q(i) and Q(√−3), and its example is Q(√−17) with (2 + 3√−17)^n + 14.
- Onuki, arXiv:2211.15137 (read): class number 3, Q(√−23) and Q(√−31). The base is fixed with norm 8 and only k varies.
- Chudnovsky & Chudnovsky, Adv. Appl. Math. 7 (1986) 385–434 (**not read**). The zbMATH review by H. Cohn (via MaRDI) says it gives results for n = Norm(α) based on partial factorization of Norm(α ± 1), for general α. ASSW 2012 describe it as covering sequences Norm(1 + α_0 α_1^k). Whether it states the varying-base case explicitly is **unverified**.
- Bosma 1985 (Amsterdam report 85-12; **not accessible**): Lucas-type tests in Z[i] and Z[ζ_3] (secondary description only).

Not covered by anything found: applying the test to a family where the exponent is fixed and the Gaussian base z varies, and the observation that every prime member is then provable in one quasi-quadratic step.

Cited-by trails: Semantic Scholar lists 11 papers citing 1404.0107 and 9 citing 1202.3695 (fetched 1 Dec 2026). I checked every title. None is about a varying base:
- the class-3 paper (Onuki)
- Rao
- "An elliptic curve analogue to the Fermat numbers" (Involve 2019), which is about divisibility sequences
- Silverberg, "Some remarks on primality proving and elliptic curves", Adv. Math. Commun. 8 (2014) 427–436; record and review only, described as a survey
- "Strongly nonzero points and elliptic pseudoprimes"
- the Kummer-surface papers (4m²5^n − 1)
- Ruiz Duarte's genus-2 work
- DeBenedetto–Rouse
- unrelated genus-2 and quartic point-counting papers

**Caveat on claim (3) as worded.** A single point of integer order e = |z^L|² / c(z^L), where c is the largest rational integer dividing z^L, only proves primality if e > (N^(1/4) + 1)². This fails when z is real or is a rational multiple of (1 + i):
- z = 2, L = 4: N = 257, e = 16 < 25.0;
- z = 1 + i, L = 4: N = 17, e = 4 < 9.2.

In those cases the group Z[i]/(z^L) is far from cyclic. The ASSW Theorem 2.3 / Lemma 2.4 form, which uses the O_K-annihilator rather than the integer order, or a classical Pépin/Proth test, covers them. For z = (1 + i)w with w primitive and |z| > √2 the inequality holds (example: z = −3 + i gives e = 2500 against a bound of 122).

Queries tried (16, plus the two cited-by lists):
1. Semantic Scholar citations of arXiv:1404.0107
2. Semantic Scholar citations of arXiv:1202.3695
3. Silverberg "Some remarks on primality proving and elliptic curves"
4. Denomme Savin "Elliptic curve primality tests for Fermat and related primes"
5. elliptic-curve analogue of Pocklington, CM curve, order fully factored, "pi − 1"
6. "elliptic Proth" OR "elliptic curve Proth"
7. y² = x³ − kx quartic twist, Norm(π − unit), certificate
8. Abatzoglou thesis (UC Irvine 2014; cited, not found online)
9. Wong thesis (cited, not found online)
10. Chudnovsky formal groups, Norm(1 + α_0 α_1^k)
11. Koblitz "CM-curves with good cryptographic properties" (record only; garbled scan)
12. Gurevich–Kunyavskiĭ tori and elliptic curves (abstract: generalises Gross and Denomme–Savin; fixed sequences)
13. Silverman–Stange amicable pairs (CM amicable pairs need prime point counts; not the same reciprocity)
14. Bosma 1985 report
15. arXiv API: abs:primality AND abs:"complex multiplication"
16. Wikipedia "Elliptic curve primality" (special-form section covers only 2^k·n − 1, after Tsumura)

Specialist names: "an elliptic (CM) analogue of the N − 1 / Pocklington–Proth test", "a one-step Goldwasser–Kilian / Atkin–Morain certificate with a CM curve of known, fully factored order", or "a Pomerance proof".

## C. The arithmetic: PARTLY (every ingredient has a precedent; the combination was not found)

Covered:
- Wrap-around X^N = i: the "right-angle convolution" in Crandall & Fagin, "Discrete weighted transforms and large-integer arithmetic", Math. Comp. 62 (1994), no. 205 (page numbers from memory: 305–324). The AMS page returned HTTP 403. Only secondary summaries were read, and they say cyclic, negacyclic and right-angle convolutions are treated. **That right-angle convolution means exactly multiplication mod X^N − i is my understanding and is not verified from the paper.** Bernstein's twisted-FFT splitting of x^(2m) − ω² is summarised in arXiv:2211.13546.
- Digits in base b with a negacyclic wrap: Genefer (Gallot; Bethune & Gallot, J. Open Res. Softw. 2015; secondary only). Percival, Math. Comp. 72 (2003) 387–395 (abstract): DWT modulo a ± b with smooth ab.
- Digits = residues nearest 0 modulo a Gaussian modulus: Steidl, "On symmetric radix representation of Gaussian integers", BIT 29 (1989) 563–571 (abstract only; Springer redirected to a login page). It proves a unique symmetric m-radix representation for every m except 1 ± i and 2, and says such representations matter for "residue arithmetic of Z[i]". Kátai–Szabó (1975) canonical number systems in base −m ± i (secondary only).
- Modulus written as a polynomial in a non-power-of-2 base: Solinas generalized Mersenne numbers; Chung & Hasan, "Low-weight polynomial form integers", IEEE Trans. Comput. 56 (2007) 44–57 (abstracts and summaries).
- Arithmetic in Z[i]/(π) ≅ F_p for ECC: Safieh & Freudenberger, Montgomery arithmetic over Gaussian integers (MDPI Cryptography 5 (2021) and Electronics 9 (2020); abstracts only).
- Transforms over Gaussian integers mod a prime: Crandall's "fast Galois transform" over GF((2^61 − 1)²) (described in 1998 Mersenne-list posts; the original paper was not found). Creutzburg & Steidl, NTTs in rings of cyclotomic integers (1988; title only).
- Goldilocks prime: 2^48 is a 4th root of unity (cp4space blog, 2021), hence a square root of −1 mod p.
- How the Gaussian-Mersenne searches multiply: LLR handles Norm((1 ± i)^p − 1) as a factor of 4^p + 1 using ordinary gwnum base-2 transforms (LLR guide). That is not base 1 + i.

Not found: residues modulo Norm(z^L − i) held as length-L strings of Gaussian digits in base z, multiplied by one twisted length-L convolution.

Implementation note (not a contradiction): one F_p word per complex digit via i ↦ 2^48 is only invertible if the convolution coefficients are small enough to be decoded from a single image. The lattice {(x, y) : x + 2^48·y ≡ 0 mod p} has shortest vectors near 2^32, so coefficients must stay below roughly 2^31. Otherwise both embeddings i ↦ ±2^48 are needed. This is worth stating explicitly in the write-up.

Spiizer & Steiner, arXiv:2611.18028 (Nov 2026; first half of the HTML read) reduce rational multiplication to Gaussian multiplication by Toom–Cook. They use a rational split base M and no Gaussian radix.

Queries tried (14, plus one paper read):
1. "right-angle convolution" Crandall discrete weighted transform
2. LLR Gaussian-Mersenne norm implementation / IBDWT
3. complex base / "base 1+i" FFT large-integer arithmetic
4. Goldilocks 2^64 − 2^32 + 1, 2^48, square root of −1, complex NTT
5. Percival "Rapid multiplication modulo the sum and difference…"
6. Z[i]/(π) residue representation, polynomial in a Gaussian base, fast reduction
7. Kátai–Szabó canonical number systems, multiplication
8. NTT over Gaussian integers, square root of −1, packing
9. Crandall "fast Galois transform"
10. Genefer weighted transform x^N + 1, base b
11. ECC Gaussian-integer Montgomery multiplication
12. Chung–Hasan low-weight polynomial form integers
13. Bernstein "twisted FFT" x^n − c
14. Steidl symmetric radix representation of Gaussian integers

Specialist names: "a right-angle (twisted) DWT with Gaussian-integer radix z", or "polynomial-form (Solinas/LWPFI-type) representation of Z[i]/(z^L − i) evaluated at X = z", or "a complex-base generalized-Fermat transform".

## D. The siblings: PARTLY (rational-base and fixed-base cases known; varying quadratic base not found)

Covered:
- Eisenstein Mersenne norms Norm((1 − ω)^p − 1): base fixed. Berrizbeitia & Iskra, "Gaussian Mersenne and Eisenstein Mersenne primes", Math. Comp. 79 (2010) 1779–1791 (AMS page 403; known from citations).
- Φ_3(−b^(2^n)) = Norm_{Z[ω]}(b^(2^n) + ω): the rational-base slice of the Eisenstein sibling ("Generalized Unique", Prime Pages).
- CM frameworks in other fields, all with the base fixed and the exponent varying:
  - ASSW: Q(√−7), Q(√−15), Q(√−2);
  - Onuki: Q(√−23), Q(√−31);
  - Rao: general K, example Q(√−17);
  - the Prime Pages proof-code "x41" (Abatzoglou, Wong, Silverberg, Sutherland) is the record class for these.
- Q(√−163): DeBenedetto & Rouse, "A 60,000 digit prime number of the form x² + x + 41", arXiv:1207.7291 (abstract). These are linear norms Norm(x − θ), proved by N − 1 with x of a special shape. No powers, no CM.
- Palimar & Shankar, arXiv:1205.0371: Mersenne-type primes in real quadratic fields (abstract). The base is fixed.

Not found: Norm(z^L − unit) with z running over Z[ω], or over O_K for other class-number-one K, at a fixed exponent.

Queries tried (12):
1. Eisenstein generalized Fermat (a + bω)^n
2. x² + x + 41 large prime, CM by −163
3. Norm(α^n + 1), class number one, varying α, fixed n
4. Eisenstein Mersenne norm (t5k / mersenneforum)
5. "Extension of Gaussian-Mersenne and Eisenstein-Mersenne Primes"
6. Eisenstein z^n − ω / x^(3^n), cubic twist
7. y² = x³ + k sextic twist, Eisenstein Norm(π), primality
8. "generalized unique" Φ_3(−b^(2^n))
9. arXiv:1205.0371 (fetched)
10. Prime Pages proof-code x41 (fetched)
11. Onuki arXiv:2211.15137 (fetched)
12. Rao arXiv:2212.04463 (fetched)

Specialist names: "Eisenstein / Heegner-field analogues of generalized Fermat numbers", or "fixed-exponent, varying-base CM primality families".

---

## Contradictions with claims (1)–(5)

None found. Points to tighten:
- (2): the two-variable fixed-exponent advantage is shared by Riesel's a^(2^n) + b^(2^n). The claim should be compared with that family, not only with a^(2L) + 1.
- (3): the single-point integer-order wording fails for real z and for z ∈ Q·(1 + i), as computed above. The O_K-annihilator form (ASSW Theorem 2.3) covers these cases.
- (4): the one-word packing needs a coefficient bound.

## Who would know

1. Andrew V. Sutherland (MIT)
2. Alice Silverberg (UC Irvine)
3. François Morain (École polytechnique; ECPP)
4. Yves Gallot (Genefer/Cyclo; reachable via the PrimeGrid and mersenneforum forums)
5. Jeremy Rouse (Wake Forest)

Venues: ANTS proceedings, Math. Comp., and the mersenneforum "Math" and "Prime Search Projects" subforums.

## Not accessed

- AMS pages for Crandall–Fagin 1994 and Berrizbeitia–Iskra 2010 (HTTP 403)
- the mersenneforum "Extension of Gaussian-Mersenne…" thread (403)
- Steidl 1989 (login redirect)
- Bosma 1985; the Chudnovsky 1986 full text; the Denomme–Savin full text; the Koblitz 1991 full text; Silverberg 2014 full text
- the Abatzoglou and Wong theses (not found online)
- Percival full text

## Overall judgement

Every ingredient has a clear precedent:
- the ASSW-type Norm(1 + γα^k) framework and its Q(i) ancestors for the proof;
- generalized Fermat numbers and Riesel's two-base form for the family;
- DWT / right-angle convolution and Gaussian radix representations for the arithmetic.

What I could not find anywhere is the specific combination: fixing the exponent, letting the Gaussian (or Eisenstein or Heegner-field) base vary, and proving every prime member in one CM step with complex-base transform arithmetic. ASSW Remarks 4.11–4.12 treat base choice as an open obstacle for deterministic tests, which suggests it had not been done in that circle by 2014. This is a negative result from public web sources, several of them unreachable. It is not proof of novelty. A short query to Sutherland or Silverberg would settle the question better than further searching.
