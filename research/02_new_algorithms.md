# 02: New algorithms for finding n^2 + n + A with a large Hardy-Littlewood constant C

Written 2026-12-01. CPU-only sanity checks, none longer than about 25 seconds. The GPU was not used.

Tags used throughout:
- **[S]**: taken from a source (listed at the end).
- **[O]**: my own reasoning or my own CPU check. Scripts are listed in section 6.
- **[M]**: from memory of the literature and not re-checked today. Verify these before quoting them.

---

## 0. Summary and ranking

| Rank | Idea | What it buys | Effort | Risk |
|---|---|---|---|---|
| 1 | **Forced mode with a digit cap, tuned L, a 64-bit t-search with the existing engine, and a bignum refine** | Predicted best C ≈ **5.87 at ≤70 digits** (published ≈5.65), ≈6.0 at 100 digits, ≈6.4 at 200, in about the current 5-minute budget | Low to medium (forced mode is already being written) | The model may be ~2–3% optimistic. "Record" only makes sense per digit cap. |
| 2 | **Exact C from the class number** (the erfc series for h(D) on the GPU, BSGS on the CPU, or PARI) | Turns "numerical C" into C **proved to about 8 digits, unconditionally**, for 19–21-digit A. Same accuracy under GRH at 70 digits via PARI. | Low | Almost none. Checked on 4 discriminants. |
| 3 | **Weighted tolerant sieve**: bit-sliced "≤1 defect" counters, defects allowed only at mid-size primes | **+0.5–1% C** at the same compute (Monte Carlo: the true best is thrown away by the hard filter 35–50% of the time) | Low (about 15 lines of kernel) | Survivor count grows ×5–10, so the scoring cost grows with it |
| 4 | Windowed doubly-focused enumeration (modulus M ≫ range H, binary-search merge; how Bernstein and Sorenson actually use it) | 2–5× speed at 20 digits, more at higher ranges, ≈ +0.5–1% C | Medium | Memory for list-2 masks; gain is modest at today's range |
| 5 | **Cyclic higher-degree families** (Shanks simplest cubic, simplest quartic) using the same engine | Per-prime survival rises from 1/2 to 2/3 or 3/4, so 1.7–2.4× more "good" primes per unit of compute. A new record category with no known competition. | Low to medium | Not comparable with quadratic records. Bateman-Horn normalisation must be stated carefully. |
| 6 | Positive discriminants (A < 0) | ×2 search space ≈ +0.3–0.5% C | Trivial | Usually listed as a separate category |
| 7 | Wagner k-tree ("generalized birthday") for digit-capped searches | Possibly +0–2% C over forced mode at a fixed digit cap | High | Unproven here. Speculative. |
| 8 | Bach-weighted Euler products and GRH error bars for large-digit refines | Accuracy (5–6 digits instead of 3–4), not a larger C | Low | None |
| 9 | GPU micro-optimisation (mask order by kill rate, 32-bit lanes, L2-resident masks, persistent blocks) | 1.3–2× ≈ +0.2–0.4% C | Low to medium | Diminishing returns |

**Most original (risky) idea: #5.** The n^2+n+A problem is the degree-2 case of a general principle. For a family of polynomials whose splitting field is cyclic of degree ℓ, a polynomial has no root mod p unless p splits completely, so the "good" probability is 1 − 1/ℓ instead of 1/2. The same CRT/bit-mask engine then builds high Bateman-Horn constants much faster. Checked: a < 2×10^6 already gives a Shanks cubic with C_f = 9.64 (section 3.5). **Runner-up:** Wagner's k-tree algorithm from cryptanalysis (#7) as the many-list generalisation of doubly-focused enumeration.

---

## 1. Framing facts that decide what is worth doing

1. **C ≈ (constant)/L(1, χ_D).** [O, derived and checked] Write 1 − χ/(p−1) = (1 − χ/p)·g_p with g_p = 1 − χ/((p−1)(p−χ)). This gives exactly
   **C = √|D| · ∏_{p odd} g_p / (π · h(D) · (1 − χ(2)/2))** for fundamental D < −4.
   ∏ g_p converges absolutely, with terms 1 + O(1/p²). Checked against counted class numbers (h = 1, 24, 380, 2): A = 41 gives 3.319773 (published 3.3197732 [S: JW, OEIS]). See section 6.

2. **Compute law.** [O, Monte Carlo] Among candidates that are already inert to 53, the expected best log-score grows by about 0.0095–0.011 for each ×4 in candidate count at log2 N = 10…20. That is roughly **+0.4–0.6% C per doubling of compute**, shrinking slowly. Check against the real runs: level 47 → level 53 (×26 pairings, larger range) went 5.2766 → 5.4415 (+3.1%), which fits. **So a 10× speed-up is worth only about 1.5–2% in C.** Speed-ups alone will not reach 5.65 at 20 digits.
   - This matches the extreme-value theory of L(1, χ_d). The proportion of d with L(1,χ_d) < ζ(2)/(e^γ τ) decays doubly exponentially in τ [S/M: Granville–Soundararajan 2003; Montgomery–Vaughan 1999; Littlewood 1928]. So the best C among N candidates grows like log log N + log log log N.

3. **Longest run versus full score.** [O, Monte Carlo] Picking the longest leading inert run instead of the best full score loses 6.65% on average (20 trials). This independently reproduces the "+6%" observation.

4. **C is unbounded as A grows, and it is cheap to make it big.** [O] Choosing A mod p# so that every p ≤ y is inert gives C ≳ ∏_{3≤p≤y} p/(p−1) ≈ (e^γ/2)·ln y for every A in that class. This needs about 0.434·y digits:

   | y | 139 | 179 | 300 | 500 | 1000 | 2300 | 5000 |
   |---|---|---|---|---|---|---|---|
   | ∏_{3≤p≤y} p/(p−1) | 4.49 | 4.69 | 5.13 | 5.58 | 6.18 | 6.91 | 7.60 |
   | digits of y# | 55 | 71 | 120 | 206 | 415 | 972 | 2133 |

   **Consequence:** "largest C" without a size cap is a construction exercise. A 1000-digit A with C ≈ 7.5 takes minutes. What limits it is *certifying* C, not finding A. Jacobson & Williams stopped near 70 digits because that is where class-number and regulator computation was feasible, not because the search ran out [S: JW abstract: "even for values of Δ with as many as 70 decimal digits"]. **Any claimed record should therefore state its digit cap and how C was evaluated** (a truncated product, a GRH bound, or an exact class number).

5. **The current refine cut is safe.** [O, Monte Carlo] The spread of the score from primes 139..3000 is 0.033; the tail above 3000 is 0.006. Among 10^7 survivors, the candidate that is best by the full product ranked 1–10 by the 3000-prime score in all 10 trials. Keeping the top 20,000 loses nothing, so it is not worth changing.

6. **The record A = 7,973,353,767,905,339,111 is split at 163.** [O] Its first non-inert primes are 163, 191, 227, 233, 331. The 2003 record's are 229, 239, 269, 277. So the new best already wins through the full score, not through run length. This supports idea #3.

---

## 2. The ideas, in the requested format

### Idea 1: Forced mode with a digit cap, tuned L, and a t-search on the existing engine (RANK 1)
- **What:** A = A0 + L·t with L = P_L#. A0 makes every prime ≤ P_L inert. Pick P_L as the largest prime with L ≤ 10^cap / T, where T ≈ 2^64 is the t range. Then run the *existing* two-group CRT plus bit-mask engine on t. Its residue tables for a prime q ∤ L are the allowed classes of t (t ≡ (a − A0)·L⁻¹ mod q for each inert a). Its CRT groups are the first primes after P_L, with M_t < 2^63. Search both signs of A (idea 6). Refine with a bignum-aware chisum kernel that reduces A mod p from 64-bit limbs.
- **Tried?** Jacobson and Williams' sieve-generated discriminants of up to about 70 digits are the closest precedent [S: JW abstract]. I could not read the body of the paper, so I do not know their exact construction. Fixing residues for small primes by CRT is standard in sieving for pseudosquares and similar objects [S: Sorenson 2010].
- **Why it beats plain enumeration:** Each prime in L costs digits, not compute. Every candidate is inert to all p ≤ P_L for free, and the t-search then adds the usual ~log2 N more.
- **Gain** [O, model calibrated so that 20 digits without forcing gives 5.44]:

  | digit cap | 25 | 30 | 40 | 50 | **70** | 100 | 150 | 200 | 300 |
  |---|---|---|---|---|---|---|---|---|---|
  | L | 13# | 29# | 53# | 73# | **127#** | 197# | 317# | 439# | 661# |
  | predicted best C (≈5 GPU-min) | 5.52 | 5.58 | 5.67 | 5.74 | **5.87** | 6.02 | 6.22 | 6.37 | 6.62 |

  The model may be 1–3% optimistic above 100 digits, because the "full score" bonus shrinks as the tail variance shrinks.
- **Main risk:** Credibility, not computation. A truncated product to 1e8 on a 70-digit D is a heuristic estimate. The GRH-explicit error is roughly 10^-3, so certify with idea 2 (PARI `quadclassunit` under GRH works for 70 digits [M]). Bignum refine kernel: about 30 lines.
- **First experiment:** cap = 70 digits, L = 127#, t < M_t (about 8 CRT primes from 131 to about 160), mask primes up to about 250, 10 GPU-minutes. **PASS** if some A < 10^70 has C (product to 1e8) > 5.65, the products to 1e7 and 1e8 agree within 0.1%, and a plain-Python product to 10^6 matches the GPU to 1e-6. **FAIL** if the best is < 5.65 (that would mean the model is wrong by more than 4%).

### Idea 2: Exact C via the class number (RANK 2)
- **What:** Use the identity in section 1.1. h(D) is an integer, so computing L(1,χ) to better than half an integer's worth gives h exactly, and C follows to ~1/x precision from ∏_{p≤x} g_p. The tail bound is Σ_{p>x} ~1.1/p², which is rigorous and unconditional. Three ways to get h:
  - (a) **GPU erfc series.** [S/M: Cohen, *A Course in Computational Algebraic Number Theory*, §5.3] For D < −4 fundamental:
    h(D) = Σ_{n≥1} χ(n)·[erfc(n√(π/|D|)) + (√|D|/(πn))·e^{−πn²/|D|}].
    Checked: it gives exactly 1, 24 and 380 for D = −163, −111763 and −4000011 [O]. Terms are needed up to about 3√|D| ≈ 1.7×10^10 for a 19-digit A. That is one Kronecker symbol each, or χ(p) at primes plus multiplicativity through a segmented smallest-prime-factor sieve: ~1e12 simple operations, roughly 0.5–2 minutes on a 4070 (estimate). **Unconditional.**
  - (b) Shanks baby-step giant-step on binary quadratic forms, seeded with the 1e8 Euler product: about |D|^{1/4} ≈ 10^5 operations, seconds even in Python. Conditional on GRH unless a generating set is proved.
  - (c) PARI/GP `qfbclassno` / `quadclassunit`, if it is ever available. Do not install it for this.
- **Tried?** This is exactly how JW evaluated C [S: abstract, "a technique of Bach … given the class number"]. Its use on our 19-digit finds is new.
- **Why it helps:** It does not raise C. It turns "C = 5.44145 (numerical)" into a theorem-grade value and removes the main objection to any record claim. For square factors (D not fundamental), factor D first; 20 digits is trivial with Pollard rho.
- **Risk:** Very low. It needs a squarefree check and double-precision summation with Kahan or pairwise addition (~1e10 terms, error ≪ 0.5).
- **First experiment (CPU, now, under a minute, via route b or a small route a):** compute h for D = 1 − 4·3399714628553118047. **PASS** if the resulting C equals JW's published 5.36708 to all printed digits and our product-to-1e8 value 5.36707 to 2e-5. Then do the same for 7973353767905339111 and publish C to 8 digits.

### Idea 3: Weighted tolerant sieve (RANK 3)
- **What:** Keep two bit-vectors per thread: v0 (no defects so far) and v1 (at most one defect, allowed only at "tolerant" primes). Per mask prime with mask m:
  - tolerant prime: `v1 = (v1 & m) | v0; v0 &= m;`
  - strict prime: `v0 &= m; v1 &= m;`
  - exit early on `v1 == 0`.

  Emit v1. Score as now. Choose the tolerant set by weight, not by position: a defect (split) at q costs a factor (q−2)/q, which is 3.4% at 59, 2.1% at 97, 1.4% at 139 and 1.0% at 199 [O]. So tolerate only q ≥ ~97, and extend `mask_to` a little to keep the survivor count down. Generalising to v2 (two defects) is the "bit-sliced counter" proper.
- **Tried?** Allowing a bounded number of failures in a sieve is common in lattice and smoothness sieving. For this problem I found no source; JW and Fung–Williams used strict sieving devices [S: JW abstract; M].
- **Why:** Monte Carlo [O] at log2 N = 18 with the filter on the first K mask primes. The true best was discarded in 30% (K=5), 35% (K=7), 40% (K=9) and 50% (K=11) of trials. Mean C loss was 0.54%, 0.64%, 0.77% and 1.06%. The production engine filters 19 of ~47 "bits" (K/log2N ≈ 0.4, like K = 7–9 here). **Expected gain ≈ +0.6–0.8% C at the same range.** That is worth about 3 doublings of compute.
- **Risk:** Survivors grow by about ×(1 + number of tolerant primes)/2, so ×5–10, and the 3000-prime scoring time grows with them (today it is a small part of the 322 s). The output buffer cap (2^23 per batch) may overflow, so raise it or shrink the batch.
- **First experiment:** level 47 (36 s) and level 53 (322 s), tolerant set = mask primes ≥ 97, one defect. **PASS** if level 53 gives a best C (to 1e8) ≥ 5.44145 × 1.003 (> 5.4578) with wall time ≤ 1.5×. Repeat on 4 disjoint quarters of the level-47 range: PASS needs at least 3 of 4 quarters improving. **FAIL** if all improvements are < 0.1%.

### Idea 4: Windowed doubly-focused enumeration (M ≫ H)
- **What:** In real doubly-focused enumeration, the CRT modulus M = M1·M2 is made *much larger* than the search bound H. List 2 (sorted by u2/M2) stays in memory. For each u1, one binary search finds the contiguous run of u2 with frac(u1/M1 + u2/M2) < H/M, i.e. the A < H. Cost ≈ n1·log n2 + outputs, instead of n1·n2. Today's engine has M = H exactly, so every pairing is a real A < H and the window trick is unused. Crucially, the matching u2 form a **contiguous run** in sorted list 2. So if the mask rows are built in that sorted order, the existing 64-wide AND kernel still applies to the run.
- **Tried?** Yes, for pseudosquares and pseudocubes: x = t_p·M_n − t_n·M_p over moduli whose product exceeds the interval, with sorted arrays and binary search [S: Sorenson 2010, via Bernstein 2004]. Their record runs took months on clusters [S].
- **Why:** More primes become CRT-free. My cost model [O] has G up to 71 or 73 at H = 3e19…1e22, n2 = 5e8, binary search at 2e9/s, run processing at 1e10–1e11/s. It gives **≈1–2.5× at 3.3e19, rising to 3–10× at 1e23–1e24**. Most valuable inside the forced t-search, where it can make another 3–5 primes free.
- **Gain:** +0.5–1% C at today's range, more at larger ranges.
- **Risk:** Run lengths (average outputs per u1 ≈ 30 at G ≤ 71) are below 64, so many words are only partly used. Masks for list 2 cost Σq·n2/8 bytes, which caps n2 at ~2–3×10^7 on 12 GB unless residues are stored as bytes.
- **First experiment:** on the "small" and "47" levels, implement the window version with G extended by 2 primes. **PASS:** identical survivor set to the current engine (exact match, as in test 3A(i)), and level 53 ≥ 2× faster. **FAIL** if < 1.3× faster.

### Idea 5: Cyclic higher-degree families (most original)
- **What:** For a family whose splitting field is cyclic of degree ℓ, an unramified p gives either ℓ roots (Frobenius trivial, probability ≈ 1/ℓ) or 0 roots. So "no root mod p", which gives the best Bateman-Horn factor p/(p−1), happens with probability ≈ 1 − 1/ℓ instead of ≈ 1/2. Families:
  - Shanks simplest cubic x³ − a x² − (a+3)x − 1 (ℓ = 3)
  - simplest quartic x⁴ − a x³ − 6x² + a x + 1 (ℓ = 4)
  - Lehmer quintics and simplest sextics (ℓ = 5, 6)

  The engine is unchanged: per prime, the allowed set of a mod p replaces `dodges(p)`, and the score table becomes log((1 − ω(a mod p)/p)/(1 − 1/p)).
- **Checks [O]:** mean fraction of a mod p with no root over 7 ≤ p ≤ 400 is 0.493 (n²+n+A), **0.666** (Shanks cubic) and **0.752** (simplest quartic). A brute-force CPU scan of a < 2×10^6 gave the Shanks cubic a = 380143 with C_f = 9.64 (Bateman-Horn product over all p ≤ 2000, including the factor 2 at p = 2). For comparison, quadratics only reach C ≈ 10.9 on the same doubled scale at 19 digits.
- **Tried?** I found no record lists for cyclic families. One paper ranks prime-rich polynomials by degree [S: arXiv 1508.07821, not read in detail]. Bateman-Horn for cubics is unproven even for a single cubic [S: arXiv 1807.08899].
- **Why:** The good-prime run grows like log N / log(ℓ/(ℓ−1)): 1.71× (ℓ=3) or 2.41× (ℓ=4) longer than for quadratics at equal compute.
- **Honest limits:**
  - (i) Primes per n follow C_f/deg (Bateman-Horn), so a cubic needs C_f 1.5× larger than a quadratic to be richer per n. These are records *in a new category*, not quadratic records.
  - (ii) A defect (p splits completely) costs about (1 − ℓ/p)/(1 − 1/p), roughly ℓ−1 times a quadratic defect.
  - (iii) The coefficients grow with a, so the values are larger at each n.
- **First experiment (CPU now, GPU later):** run the "tiny" and "small" levels with the cubic tables and check against brute force, then level 47 on a < 6e17. **PASS:** brute-force agreement, plus a direct prime count of f(n) for n < 10^5 within 3% of C_f/3·Σ1/ln f(n). Report the best C_f for a < 6e17.

### Idea 6: Positive discriminants (A < 0)
- **What:** The same Euler product applies to D = 1 − 4A > 0. Each CRT class gives both A and A − M. Scoring A − M needs only the wrap offset that the kernels already handle.
- **Tried?** Yes. JW computed regulators for exactly this case [S: abstract]. Records are usually kept separately.
- **Gain:** a ×2 candidate pool, ≈ +0.3–0.5% C [O], or a second record table.
- **Risk:** Category confusion. **Experiment:** level 47 over (−M, 0]. **PASS** if the best C is within ±2% of the positive side's 5.2766 (a consistency check), and the union best is reported per category.

### Idea 7: Wagner k-tree / generalized birthday for digit-capped searches
- **What:** For a cap X, A = Σ_g x_g mod M with x_g from group lists L_g (the CRT images of each group's inert classes). Finding sums in [0, X) is a *k-list modular sum problem*. Doubly-focused enumeration is k = 2. Wagner's tree merges pairs level by level, keeping partial sums in shrinking windows around 0 mod M. One solution costs ~k·(M/X)^{1/(1+log2 k)} instead of (M/X)^{1/2} [S/M: Wagner, CRYPTO 2002]. This lets M (the forced primes) exceed X by ~log10 ℓ digits per tree level.
- **Tried?** Not for pseudosquares or this problem, as far as I can find. Pseudosquare work uses k = 2 [S: Sorenson 2010].
- **Gain [O, rough]:** at 70 digits with ℓ = 10^9 and k = 8, every A found is inert to all p ≤ ~250 (vs ~210 for forced + DFE), but outputs are slower per item. Net +0 to +8 primes, so **0–2% C**. It only pays when compute per output is comparable to today's.
- **Risk:** High implementation cost. The gain may vanish against the very fast bit-sliced engine. It also finds *some* solutions, not all, which is fine for records.
- **Experiment:** CPU, cap 10^30, equal operation budget. **PASS** if k = 8 reaches ≥ 4 more consecutive inert primes than k = 2 (forced + DFE).

### Idea 8: Bach-weighted Euler products with GRH error bars
- **What:** A weighted average of truncated products over x…2x converges much faster than the plain truncation, with explicit GRH error bounds [S/M: Bach, Math. Comp. 1995]. JW used this technique [S: abstract].
- **Gain:** accuracy for 70–300-digit refines (5–6 digits instead of 3–4), where class numbers are expensive. No change in C.
- **Experiment:** on the 19-digit finds, compare the Bach-weighted 1e7 value with the exact class-number value from idea 2. **PASS** if the error is < 1e-6 relative (versus about 1e-4 for the plain truncation).

### Idea 9: GPU micro-optimisation
- Ideas: order mask primes by kill rate per byte (most killing first); use 32-bit mask words so a warp covers 1024 classes with coalesced loads; keep the hottest mask rows in L2 (the 4070 has 36 MB); persistent blocks to avoid tail effects; build `a1` on the fly.
- **Gain** [O, guess]: 1.3–2× ≈ +0.2–0.4% C. **PASS** if level 53 runs ≤ 220 s with identical survivors.

---

## 3. Top 3 specified for implementation

### 3.1 Forced mode with a digit cap (idea 1)
1. Inputs: `cap_digits`, `sign ∈ {+1, −1}`. Compute P_L = the largest prime with digits(P_L#) ≤ cap − 19.5. At 70 digits P_L = 127 (127# ≈ 10^50.6).
2. A0: for each odd p ≤ P_L pick any a_p with (1 − 4a_p | p) = −1; for p = 2 take a_2 = 1. A0 = CRT(a_p) mod L. Keep it as a Python int.
3. Map to t: for a prime q ∤ L, the allowed t mod q = {(a − A0)·L⁻¹ mod q : a inert mod q}. Build a `dodges_t(q)` table from this and feed it unchanged to `classes()`, `build_masks`, `sieve` and `score`. Those code paths only see residue tables.
4. Groups for t: g2, g1 = the first ~8–9 primes after P_L, split so that M_t = M1·M2 < 2^63 and n2·Σq/8 fits in memory. Mask primes: the next ~18 primes (all < 256 today; raise the `uint8` residue type to `uint16` if mask primes go past 255).
5. Score kernel: unchanged, since it works on t. The table entries are the A-residues looked up via (A0 + L·t) mod p = (A0 mod p) + (L mod p)·(t mod p). Precompute A0 mod p and L mod p per scoring prime and fold them into `tab`, i.e. re-index the table, so the kernel stays the same.
6. Refine: `chisum` with A mod p = (A0 mod p + (L mod p)·(t mod p)) mod p. That is still 64-bit, so no bignum is needed in the kernel. Only the final A is a bignum.
7. Output: A as a decimal string, digits, C to 1e6/1e7/1e8, first non-inert primes, sign.
8. Then certify with PARI under GRH (idea 2c) or Bach bounds (idea 8).

### 3.2 Exact C (idea 2), CPU route b today, GPU route a later
1. Factor D = 1 − 4A (trial division plus Pollard rho). If p² | D, use the fundamental D0 and adjust the Euler factors at those p.
2. Approximate L(1,χ) from the existing product to 1e8 (relative error ~1e-5) to get h_approx = √|D|·L/π and an interval [h_approx(1 − 1e-4), h_approx(1 + 1e-4)], about 10^5 wide for h ~ 10^9.
3. Pick a form f = (ℓ, b, c) of small prime norm ℓ. Run BSGS on the interval to find the multiples m with f^m = 1, intersect over several forms, and take h as the unique multiple in the interval. This is GRH-conditional unless the forms generate the class group (Bach bound ℓ ≤ 6 ln²|D| [M]).
4. Unconditional alternative: the erfc series (route a) on the GPU. Accumulate per block in double with Kahan summation; round to the nearest integer and require the distance from that integer < 0.01.
5. C = √|D| · ∏_{p ≤ 1e8, odd} g_p / (π·h·(1 − χ(2)/2)), error ≤ ~1.1e-8 relative.

### 3.3 Tolerant sieve (idea 3)
1. In `sieve`, add `const unsigned char* tol` (per mask prime). Replace each `v &= m` with the v0/v1 update from section 2, and exit early on `!v1`. The three wrap branches each need it. Emit v1.
2. Python: `tol[k] = qs[k] >= 97`; raise `mask_to` by about 6 primes to offset survivor growth; raise `cap` to 2^25 or halve `batch`.
3. Selftest: with `tol` all 0, survivors must match the current engine bit for bit. With `tol` on, check against a brute force on the "small" level that counts defects.
4. Optional v2 ("≤ 2 defects"): `v2 = (v2 & m) | v1; v1 = (v1 & m) | v0; v0 &= m`.

---

## 4. Dead ends (with reasons)

- **LLL/BKZ or lattice reduction.** [O] The condition is "D mod p lies in a set of (p−1)/2 non-residue classes". That is neither a linear congruence nor a box. Fixing one residue per prime gives a single CRT value with no shortness to exploit. The only coupling between primes is the size bound, which makes this a modular k-sum, and DFE or Wagner (ideas 4 and 7) is the right tool for that.
- **Simulated annealing, genetic algorithms, beam search over A.** [O] χ_D(q) for q ∤ δ is pseudo-random under A → A + δ, so there is no landscape to climb. Moves with δ a multiple of L just reproduce forced mode, and an exhaustive sieve already sees every candidate. Branch-and-bound on the partial product has a weak bound (Σ1/p diverges, so ~0.3 in log-score is always still possible). Its probabilistic version is the tolerant sieve (idea 3).
- **Machine-learning pre-filter.** [O] χ_D(q) depends only on D mod q, through a quadratic-residue test. The exact test is a single table lookup, which is cheaper than any model. Legendre-symbol sequences are believed pseudo-random strongly enough to serve as a PRF candidate [S/M: Damgård 1988, the "Legendre PRF"]. Nothing to learn.
- **SAT / CP / MIP solvers.** [O] Per-prime constraints are independent apart from the size bound. Propagation adds nothing over CRT enumeration, and the solvers' overhead is orders of magnitude above 2.5e11 checks per second.
- **FFT or convolution counting.** [O] Counts of inert classes are known in closed form (X·∏(p−1)/(2p)). Counting does not locate the maximum.
- **Error-correcting codes and covering designs for residue choice.** [O] Every inert residue choice at p is equivalent for C. The choice only matters through the size of the CRT value, which is DFE or Wagner again.
- **Three-way (k-way) splits for exhaustive search.** [O] An exhaustive search must touch every survivor. A third group only re-partitions the same pairings (no asymptotic gain) and costs memory traffic. Its value appears only in "find some" mode (Wagner).
- **General ax² + bx + c (non-monic).** [O] If p | a and p | b with p ∤ c, then ω(p) = 0, so f = M(x² + x) + c has Bateman-Horn constant ∏_{p|M} p/(p−1) × (the same tail). That is trivially unbounded, and the values grow like M n², so primes per n fall by √M. Monic forms x² + bx + c are just shifts of n² + n + A or of x² + c. Nothing new.
- **Generic higher-degree polynomials.** [O] The probability of no root mod p is about 1/3 (cubic), 3/8 (quartic) and → 1/e for random polynomials, all *worse* than 1/2. Only the cyclic families (idea 5) beat quadratics.
- **Siegel zeros or exceptionally small class numbers as a construction.** [O/M] No construction of exceptional L(1,χ) is known; finding one would contradict deep conjectures. Small h with large |D| is exactly the target, not a route to it.
- **Rabinowitsch / Euler long initial prime runs.** [S/M] n² + n + A is prime for n = 0..A−2 only when h(1 − 4A) = 1, which means A ≤ 41 (Heegner–Stark). That is finite and finished.
- **Class number or approximate functional equation as a search scorer.** [O] It costs √|D| terms per candidate, against ~400 table lookups. Use it only to certify (idea 2).
- **Extending the 3000-prime first-pass score.** [O] Not a problem: the true best ranks ≤ 10 (section 1.5).
- **Bloom filters or probabilistic structures.** [O] Nothing in the pipeline is a membership query on a large set.

---

## 5. Suggested order of work

1. Idea 2 on the CPU (minutes): certify the 5.44145 and 5.36708 values.
2. Idea 3 (small kernel change): rerun level 53 and check the +0.3% gate.
3. Idea 1 at 30, 50, 70 and 100 digits, with idea 6 folded in. This is the most likely route to a C above the published 5.65, with an honest per-digit-cap claim.
4. Idea 5 as a side line for a new category.
5. Ideas 4 and 7 only if 1–3 leave a clear target that needs more speed.

---

## 6. Sanity checks run (CPU only, scratchpad)

Scripts are in `(a temporary folder, not kept)`:
- `a.py`: inert runs of the known A; the ∏ p/(p−1) table.
- `b.py`: windowed-DFE cost model.
- `mc2.py`, `mc3.py`: hard-filter loss and C-versus-N law.
- `mc4.py`: safety of the refine cut.
- `cnf.py`: class-number formula for C against counted h.
- `erfc.py`: erfc series for h(D).
- `cyc.py`: cyclic families.
- `forced.py`: digit-cap model.

Key outputs:
- C by class number: A=41 → 3.319773. A=27941 (h=24) → 3.632000 vs product to 2e5 3.628897.
- erfc series: h(−163)=1.000000, h(−111763)=24.000000, h(−4000011)=380.000000.
- First non-inert primes: 7973353767905339111 → 163, 191, 227…; 3399714628553118047 → 229, 239, 269…; 132874279528931 → 181, 191, 223….
- Cyclic families: no-root fractions 0.493 / 0.666 / 0.752; best Shanks cubic for a < 2e6: a = 380143, C_f = 9.64.

## Sources
- Jacobson & Williams, "New quadratic polynomials with high densities of prime values", Math. Comp. 72 (2003) 499–519: https://www.ams.org/mcom/2003-72-241/S0025-5718-02-01418-7/ (abstract, via the CORR 99-32 preprint: https://uwaterloo.ca/combinatorics-and-optimization/sites/default/files/uploads/documents/1999_32.pdf; only page 1 was readable).
- OEIS A331940: https://oeis.org/A331940
- Sorenson, "Sieving for pseudosquares and pseudocubes in parallel using doubly-focused enumeration and wheel datastructures" (ANTS 2010): https://arxiv.org/abs/1001.3316
- Bernstein, doubly focused enumeration (2004) and pseudosquare tables: cr.yp.to/focus.html [M, cited via Sorenson]
- Bateman–Horn survey: https://arxiv.org/pdf/1807.08899 ; "Some experiments on Bateman-Horn": https://arxiv.org/pdf/1508.07821
- [M] Granville & Soundararajan, "The distribution of values of L(1, χ_d)", GAFA 13 (2003). Montgomery & Vaughan, "Extreme values of Dirichlet L-functions at 1" (1999). Littlewood (1928). Bach, "Improved approximations for Euler products" (1995). Cohen, *A Course in Computational Algebraic Number Theory* (1993), §5.3. Wagner, "A generalized birthday problem", CRYPTO 2002. Shanks, "The simplest cubic fields", Math. Comp. 1974.
