# Prior work on prime-dense quadratics n^2 + n + A (large Hardy-Littlewood C)

Written 2026-12-01. Scale used throughout: C(D) = prod over odd p of (1 - chi_D(p)/(p-1)), D = 1 - 4A, on which Euler's A = 41 gives 3.3197732. OEIS A331940 / A392688 and Wikipedia use twice this.

Tags: **[READ]** = I read it in the named source. **[SNIPPET]** = only seen in a search-engine summary, not in the source itself. **[COMPUTED]** = I calculated it here (Python, primes to 10^7, under a minute). **[INFERENCE]** = my reasoning, not stated anywhere.

---

## Headline

1. **The highest published C is about 5.6576, not 5.36708, and it belongs to a negative A (positive discriminant).** The polynomial is
   x^2 + x - 33251810980696878103150085257129508857312847751498190349983874538507313
   (A has 71 digits; D = 1 + 4|A| = 133007243922787512412600341028518035429251391005992761399935498154029253, 72 digits).
   - [READ] P. Hough, "A lower bound for biases amongst products of two primes", arXiv:1610.01943 (Res. Number Theory 3 (2017) 19), section 5. It quotes Jacobson & Williams as saying this polynomial "has the highest asymptotic density of prime values for any polynomial of this type currently know[n]", gives A as "-33251810980696878103150085257129508857312847751498190349983874538507313", and gives the conductor d (the 72-digit number above) with L(1, chi_d) = 0.144.
   - [COMPUTED] Product to 10^7 for D = 1 + 4|A|: **C = 5.65760**. (With the sign the other way, D = 1 - 4|A|, it is 0.716, so the minus sign is correct.)
   - [SNIPPET] A search-engine summary of the AMS paper gave "approximately 5.65726388 for a 72-digit discriminant". I could not find that number on any page, so it is unconfirmed, but it agrees with my 5.65760 to the accuracy a 10^7 product gives.
   - [INFERENCE] Wikipedia's "about 11.3" (Ulam spiral article, citing JW 2003 and Guy, UPINT 3rd ed. p. 8) is 2 x 5.657 = 11.31 on the doubled scale. So Wikipedia's record is this negative-A polynomial, not an n^2 + n + A with A > 0.
2. **For A > 0 (negative discriminant, which is what our search covers), the best published value I could find is still 5.36708 at A = 3399714628553118047** (19 digits; D has 20 digits). Sources: OEIS A331940 and A392688 [READ]. A392688 calls it "the record value of the Hardy-Littlewood constant from Jacobson (1995)", i.e. the master's thesis. [COMPUTED] 5.367084 at 10^7.
3. I could not read the full JW 2003 paper, so I cannot rule out that its tables hold a larger negative-discriminant value at 21-70 digits. See Q1.

---

## Q1. Jacobson & Williams 2003: exact best C, its A, size, and how they found it

What I could read:
- **CORR 99-32 (Waterloo preprint)**, https://uwaterloo.ca/combinatorics-and-optimization/sites/default/files/uploads/documents/1999_32.pdf. [READ] The file opens, but it is a single page: the title, the authors (M. J. Jacobson, Jr. and H. C. Williams) and the abstract only (PDF dated 19 Aug 1999). The abstract says:
  - Bach's technique "allows one to estimate accurately C(Δ) for any Δ < 0 given the class number".
  - The Manitoba Scalable Sieve Unit (MSSU) was used "to rapidly generate many discriminants Δ" for which C is potentially large.
  - New class-number and regulator methods give "accurate estimates of C(Δ) ... even for values of Δ with as many as 70 decimal digits".
  - They found "a number of discriminants" with C larger than any previously known.
  - It gives no numbers.
- **The best value and its A** come from Hough (above). 5.6576 is [COMPUTED]; ~5.65726388 is [SNIPPET]. A has 71 digits, D has 72 digits, and D > 0. The abstract's "as many as 70 decimal digits" is loose wording or refers to something slightly different (the abstract does not say which).
- **A 19-digit positive-discriminant JW value** [READ, Dress & Landreau, arXiv:1402.7312, section 3.2]: x^2 + x - 1231847748861730729, C(P) = 5.24376, described as "le polynôme de Jacobson et Williams record pour C(P) en discriminant positif". [COMPUTED] 5.24424 at 10^7. Dress & Landreau also found 17 consecutive prime values from x0 = 1925947321, and 399 primes out of 1000 from x0 = 1109886131, for that polynomial.
- **Negative-discriminant JW value**: 5.36708 at A = 3399714628553118047 (OEIS, as above). [READ, OEIS A392688] Stamm-Wilbrandt counted primes up to x = 10^11 and got the empirical ratio 10.71697 (doubled scale), which needed that much counting just to match the first decimal digit.

What I could **not** obtain:
- The full JW tables: the largest negative-discriminant value at 21-70 digits, which primes were forced by CRT, the MSSU sieve bounds, the candidate counts and the sieve rate. No source I reached states them.
- What I tried:
  - AMS full text (https://www.ams.org/journals/mcom/2003-72-241/S0025-5718-02-01418-7/S0025-5718-02-01418-7.pdf): HTTP 403.
  - CORR 99-32: abstract page only.
  - Searches for the paper on CiteSeerX, Semantic Scholar and ResearchGate: none returned a copy.
  - "Manitoba Scalable Sieve Unit" + sieve rate: nothing.
  - Guy's UPINT A1: no text found online.
  - Jacobson's 1995 thesis: not found by title. A University of Manitoba MSpace PDF (https://mspace.lib.umanitoba.ca/bitstreams/52cecc58-f8a3-48d4-83cc-fce16263823d/download) came up for the MSSU search, but it is over 10 MB and the fetch tool refused it. I did not download it, because downloading needs your go-ahead. I also do not know whether it is the thesis.
- [INFERENCE, general knowledge, not read here] MSSU-type sieves of the Lehmer / Williams school produce the D for which chi_D(p) = -1 for every p up to a bound. That is the pseudosquare-style condition, with CRT forcing D mod 8 and a few small primes. Treat this as background only.
- **Next step if you want the exact tables**: get the AMS PDF by hand in a browser (the paper is open access on the AMS site; only automated fetches are blocked), or approve a download of the MSpace file.

## Q2. Computing or certifying C for large D, and whether our 5.44145 can be certified on a desktop

What the sources say:
- **Cohen, "High precision computation of Hardy-Littlewood constants"** (preprint 1998; PDF cached on OEIS: https://oeis.org/A221712/a221712.pdf). [READ]
  - Method: write log C as a rapidly convergent combination of log L(k, chi_D) and log zeta(k) at integers k >= 2 (Möbius-type weights), plus an explicit Euler product over small primes.
  - Example: H(X^2+X+41) = 3.319773177471421665... .
  - The limit is computing L(N, chi) by its functional equation, which needs about |D|^(1/2) terms. Cohen says discriminants around 10^13-10^14 took "several hours if not days of CPU time", and for D around 10^25 he sees no reasonable method apart from the direct Euler product.
  - So for our |D| = 3.19 x 10^19, **the Cohen / Belabas-Cohen script (HardyLittlewood2, https://oeis.org/A221712/a221712.gp.txt, usage HardyLittlewood2(x^2+x+A)/2) is the wrong tool**. [INFERENCE from Cohen's stated cost: about 5.6 x 10^9 terms per L-value.]
- **Bach / Jacobson-Williams route (class number)** [READ: abstract above; worked out and checked here]. For D < 0 fundamental, the class number formula gives L(1, chi_D) = pi h(D) / sqrt|D|. Then
  C = [1/L(1,chi_D)] / (1 - chi_D(2)/2) x prod over odd p of (1 - chi_D(p)/(p-1)) / (1 - chi_D(p)/p).
  - The correction factor is 1 - 1/(p-1)^2 when chi = +1 and p^2/(p^2 - 1) when chi = -1, so the product converges like sum 1/p^2. Stopping at P leaves a tail error below about 1/(P ln P), roughly 6 x 10^-9 at P = 10^7.
  - For A odd, D ≡ 5 (mod 8), so chi_D(2) = -1 and the 2-factor is 1/1.5.
  - [COMPUTED] Check on A = 41 (h(-163) = 1) with P = 10^6 gives 3.31977317768, against Cohen's 3.31977317747.
  - So **once h(D) is known exactly, C is known to about 8-9 digits from a few seconds of Euler product**, instead of the 4-digit agreement a raw product to 10^8 gives.
- **Recipe for our A = 7973353767905339111** (D = -31893415071621356443; no square factor below 2 x 10^5 [COMPUTED]; confirm with `coredisc(D)==D`). PARI/GP is **not installed** on this machine, so this is untested here:
  ```
  D = -31893415071621356443;
  h = quadclassunit(D).no;        \\ GRH-conditional; cross-check with qfbclassno(D)
  L1 = Pi*h/sqrt(-D);
  C = (1/L1)/(1 - kronecker(D,2)/2) * prodeuler(p=3, 10^7, (1-kronecker(D,p)/(p-1))/(1-kronecker(D,p)/p))
  ```
  - [INFERENCE] quadclassunit on a 20-digit discriminant should take well under a second, and prodeuler to 10^7 a few seconds.
  - Sanity check: h = sqrt|D| x L(1,chi) / pi, with L(1,chi) about 0.15 here [INFERENCE: so h should be around 2-3 x 10^8; let PARI decide].
- **Rigour levels**:
  - [INFERENCE] quadclassunit is correct under GRH. qfbclassno (Shanks baby-step giant-step) agreeing with it is strong evidence.
  - Glickman's A331940 work [READ, github.com/jhg023/first-knowns] proves record status unconditionally in another way. It shows "the class number of the discriminant 1 - 4k is too large for a record", using a class-group lower bound or an exact count of reduced forms. A lower bound on h is an upper bound on C, so that is how you prove a candidate is *not* a record unconditionally.
  - An unconditional exact h for a 20-digit D is harder: it needs an unconditional bound on L(1, chi) good enough to pin h inside a range where the divisor structure of the group order forces a unique value. That is doable in principle, but I found no ready-made tool.
  - Whether JW's own values are GRH-conditional appears only as a [SNIPPET] ("under the assumption of the Extended Riemann Hypothesis"), so it is unconfirmed.

## Q3. Work since 2003

- **Larger C than 5.6576**: none found in any source I reached (searched specifically for this). [READ] Hough (2016) still treats the JW 72-digit polynomial as the best known, and Wikipedia still cites JW.
- **Negative A / positive discriminant**:
  - The overall JW record is itself in this family (Q1).
  - OEIS A394750 (N. Sakai, Mar 2026) [READ] lists record k for x^2 + x - k up to k = 501229, with candidates 752293 and 1354363. That is a small range; it uses PARI prodeuler to 30000 and the Belabas-Cohen script.
  - Dress & Olivier (Exp. Math. 1999) and Dress & Landreau (arXiv 1402.7312) [READ] study "k primes out of n consecutive values". Example: x^2 + x - 1354363 gives 698 primes out of 1000.
- **Other shapes** [READ unless marked]:
  - OEIS A331947/A331948: k x^2 - 1 records [SNIPPET]. A331950: x^3 + x^2 + k records [SNIPPET].
  - Cohen's paper treats cubic (cyclic and S3) Bateman-Horn constants via Artin L-functions.
  - Dress & Landreau, degrees 3-6: n-out-of-n records up to 58 consecutive primes (degree 6, rational coefficients). They search up to about 10^17 polynomials for degree 2 and up to 6.4 x 10^23 for degree 6, with C-based sieving by sum omega(p)/p.
- **Doubly-focused enumeration and relatives**:
  - It was introduced by D. J. Bernstein for pseudosquares [READ that this is what the papers below attribute it to].
  - Wooding & Williams, "Doubly-focused enumeration of pseudosquares and pseudocubes", ANTS VII (2006), LNCS 4076 [SNIPPET: pseudosquare bound for p = 367 above about 2.216 x 10^24].
  - Sorenson, "Sieving for pseudosquares and pseudocubes in parallel using doubly-focused enumeration and wheel datastructures", ANTS IX (2010), arXiv:1001.3316 [SNIPPET: L_379 > 10^25, about 6 months on a cluster].
  - Lukes, Patterson & Williams (pseudosquares, Math. Comp. 1996) predates this and used sieve hardware [not fetched].
  - **The pseudosquare condition, chi_D(p) = -1 for all p up to a bound, is exactly the condition that makes C large**, so these searches and ours are the same problem with different scoring [INFERENCE].
- **GPUs**: the only GPU use on this problem I found is Glickman's A331940 search (an RTX 4090 for 62.8 h up to k = 4.15 x 10^12, per our existing notes; the repository README confirms "settled on the GPU"). I found no GPU doubly-focused enumeration for pseudosquares or for C.

## Q4. Do our 15 formulas with C > 5.36708 below 3.26 x 10^19 look new?

- No published table I could read covers A > 0 between 3.4 x 10^18 and 3.26 x 10^19 with C above 5.36708:
  - OEIS A331940 stops at about 4.15 x 10^12 (exhaustive).
  - A392688 holds only the single JW/Jacobson-1995 value.
  - Hough, Dress-Landreau and Wikipedia mention only 5.36708 (A > 0) and the negative-A values.
- **Caveat 1 (the real gap)**: I could not read the JW 2003 tables.
  - [INFERENCE] JW 2003 extended Jacobson's 1995 search to discriminants of up to about 70 digits. If they listed the best negative D at each size, a 20-digit entry could exist.
  - But the only negative-D JW value anyone quotes is 5.36708, whose D (-1.36 x 10^19) has the same 20 digits as ours (-3.19 x 10^19). If JW had a larger 20-digit value, OEIS A331940/A392688 would very likely cite it instead.
  - MSSU searches were typically bounded by a sieve limit rather than exhaustive in |D|, which fits our finding that every one of our 15 has A > 7.6 x 10^18, just past 2.2x their A.
  - So: **probably new as values of n^2 + n + A, A > 0, at this size, but not as the highest known C overall** (5.6576 at 72 digits, negative A, is higher).
- **Caveat 2**: by size alone, our C = 5.44145 is beaten by a published value (5.6576). Any claim should be worded as "largest known C for n^2 + n + A with A > 0 below 3.26 x 10^19 (exhaustive search of A dodging all primes up to 139)", not "largest known C".
- **Suggested check before claiming**: open the AMS PDF by hand and look at the negative-discriminant table for entries of 20-21 digits. Then certify our top values with the class-number recipe in Q2 (GRH-conditional, 8+ digits).

## Sources
- CORR 99-32 abstract: https://uwaterloo.ca/combinatorics-and-optimization/sites/default/files/uploads/documents/1999_32.pdf
- JW 2003 (AMS, 403 to automated fetch): https://www.ams.org/mcom/2003-72-241/S0025-5718-02-01418-7/
- Hough, arXiv:1610.01943: https://arxiv.org/pdf/1610.01943
- Dress & Landreau, arXiv:1402.7312: https://arxiv.org/pdf/1402.7312
- DeBenedetto & Rouse, arXiv:1207.7291 (cites JW only for the existence of large C; no values)
- Cohen, High precision computation of HL constants: https://oeis.org/A221712/a221712.pdf ; Belabas-Cohen script: https://oeis.org/A221712/a221712.gp.txt
- OEIS A331940, A392688, A394750, A221712
- Wikipedia, Ulam spiral (11.3 claim, citing JW 2003 and Guy UPINT 3rd ed. p. 8)
- Glickman, https://github.com/jhg023/first-knowns (hl-records)
- Sorenson ANTS IX: https://arxiv.org/abs/1001.3316
