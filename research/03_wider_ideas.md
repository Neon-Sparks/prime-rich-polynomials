# Wider ideas: where one RTX 4070 can find primes faster, or find something new

Written 2026-12-01. Desk research only: no GPU use, no software installed, no data sets downloaded.

**How claims are marked**
- **[S]** comes from a source, linked in the same line or in the source list at the end.
- **[S, secondary]** comes from a forum, a blog or a Wikipedia table that I could not trace to a primary paper.
- **[M]** is from my own memory of the literature. I believe it is right but did not re-check it in this session.
- **[R]** is my own reasoning or arithmetic. Treat it as an estimate.

All odds are rough. Where I could not find a published rate, I say so and show how the figure was derived.

---

## 0. The lens used throughout

Round 1 (TESTS.md, test 1B) showed that sieving patterns tell you *where candidates are*, not *which candidates are prime*. So a "better way to find primes" can only come from one of these three places:

1. **Cheaper tests per candidate.** Arithmetic speed, batching, or using a special form so that a fast proof exists.
2. **Problems where the sieve is the whole job.** Here the hard part is *finding the rare places where many patterns line up at once*, and the final checks are cheap. Prime-rich quadratics, pseudosquares, Cunningham chains, prime k-tuplets, high-merit gaps and arithmetic progressions are all of this kind. This is where the two-sided GPU engine is a real advantage, and round 2 already showed it.
3. **Choosing a target where competition is thin**, so that being first is realistic.

Most of the "unusual" ideas in section 4 fail because they offer none of these three.

---

## 1. Large primes on one GPU today

### 1.1 Entry bars [S]
- **Top 5000 list:** a prime needs **947,796 digits** to enter (t5k.org "How big is big enough?", database dated 28 Nov 2026). The bar rises by about 50,000 digits a year. [S]
- **Per-form "Top 20" lists** have their own bars. Examples: Generalized Fermat 3,897,618 digits, Mersenne 258,716, Sophie Germain 53,081, Cullen 272,770. Some lists are marked "1000(*)", meaning fewer than 20 are known, so any qualifying prime enters. [S]
- Smaller primes stay on the main list only if they rank in the top 5 or top 20 of an "archivable form" (Cunningham chain, arithmetic progression, k-tuplet and so on). [S] **This side door is how a modest machine gets a named list entry.**

### 1.2 PrimeGrid Generalized Fermat (GFN, b^(2^n)+1): the best GPU route to a named big prime
Leading edges from PrimeGrid's GFN statistics page [S]. The digit counts are my arithmetic [R].

| n | Exponent 2^n | Leading b | Digits at leading edge [R] | Primes found [S] | Top 5000? [R] |
|---|---|---|---|---|---|
| 16 | 65,536 | 6.31e8 | about 580,000 | 5,639 | No |
| 17 Mega | 131,072 | 5.22e8 | about 1,143,000 | 2,093 | **Yes** |
| 18 | 262,144 | 9.99e7 | about 2,097,000 | 263 | Yes |
| 19 | 524,288 | 3.02e7 | about 3,930,000 | 49 | Yes; at the GFN Top 20 bar |
| 20 | 1,048,576 | 7.84e6 | about 7,200,000 | 7 | Yes |
| 21 / 22 / 23 (DYFL) | ... | ... | 13M / 24M / 43M | 1 / 0 / 0 | Record class |

- **Odds per test, GFN-17 Mega:** about 1 in 29,400 candidates. This is a community forum calculation, not an official figure. [S, secondary] I cross-checked it [R]. The Mega range runs from b ≈ 4.3e7 (1M digits) to 5.2e8, which is about 2.4e8 even values of b. That range has produced 2,093 primes, so about one prime per 115,000 even b. A GFN sieve to roughly 1e17 leaves about a quarter to a third of the b values. That gives roughly one prime per 30,000 to 40,000 tests, which agrees with the forum figure.
- **Time per test on a 4070:** I found no published figure. For comparison, a GTX 1080 Ti did a GFN-17 *Low* task in 5.5 minutes, and an RTX 4090 did GFN-20 in 26 minutes. [S, secondary] Genefer has an integer-NTT path written by Yves Gallot, so the 4070's weak FP64 (1/64 of its FP32 rate) does not cripple it. [S] My guess for GFN-17 Mega on a 4070 is **5 to 15 minutes per test** [R]. Run 10 tasks before believing it.
- **Expected waiting time [R]:** 30,000 tests × 5 to 15 minutes ≈ 2,500 to 7,500 GPU-hours. That is **about 0.3 to 1 year of continuous running per prime**, with a large random spread: a Poisson wait can easily be three times the mean. Each prime found would be a 1.1-million-digit Top 5000 "mega prime", credited to the finder by name.
- GFN-16 is cheaper per prime but now too small for the Top 5000. GFN-18 and above have much worse odds per hour on this card. **GFN-17 Mega is the sweet spot.** [R]

### 1.3 Other PrimeGrid routes
- **Proth/Riesel LLR (PPS-Mega, 321, Woodall and similar)** run on the CPU only at PrimeGrid. [S] Rough estimate for PPS at about 1.1M digits: a candidate sieved to about 2^50 is prime with probability about e^γ·ln(P)/(n·ln 2) ≈ 1/40,000 [R]. At roughly an hour per test on 6 cores, that is years per prime [R]. **Worse than GFN-17 on the GPU.**
- **Sieving subprojects** (Proth, Riesel, factorial) on GPU earn credit but never a named prime. [S] They make other people's searches cheaper.
- **AP27 search** (GPU-enabled) [S]. PrimeGrid has found several AP27s; Wikipedia lists one from 2026 by Kai Presler. [S, secondary] AP27 finds are named records, but the project-wide rate is small, perhaps one a year (my reading of the scattered announcements [R]). A single 4070's share of that is a long shot.

### 1.4 GIMPS on a 4070
- **PRP on the GPU:** PRPLL's integer NTT (combining the Mersenne primes 2^31−1 and 2^61−1) takes 923 µs per iteration at exponent 1.4e8 on an RTX 4070 *Super*. [S] For a plain 4070 I estimate about 1.1 ms [R], so roughly **43 hours per wavefront test** [R].
- **Odds:** after trial factoring to about 2^77, the chance a given test finds a Mersenne prime is roughly 1.78·77/p ≈ **1 in 1 million** [R, from the Wagstaff heuristic as GIMPS uses it, M]. **Expected time per discovery on one 4070 is thousands of years.** This route is a lottery ticket and nothing more.
- **Trial factoring (mfaktc)** suits consumer GPUs because it uses integer units. [S] It finds *factors*, not primes, and earns credit only.

### 1.5 Verdict for area 1 [R]
**GFN-17 Mega at PrimeGrid gives the best chance of a named Top 5000 prime per 4070-hour**, at about one prime per 0.3 to 1 year of continuous running. All the other big-prime options are 10 to 1000 times worse on this card. None of it uses the owner's engine or ideas. It is reliable-ish background work, not research.

---

## 2. Record categories where clever search beats raw power

The engine's key property: it enumerates *only* the residue classes that dodge every small prime. It does this as a two-sided pairing (CRT of two lists) plus 64-bit masks, at about 2.5e11 pairings per second. This is close kin to **D. J. Bernstein's "doubly-focused enumeration"**, which has been the state of the art for pseudosquares since about 2004. [S] (cr.yp.to/focus.html; Sorenson, ANTS 2010, arXiv:1001.3316.)

### 2.1 Arithmetic progressions of primes (AP-k)
- **Record [S, secondary]:** AP-27. The newest listed is (4361612620 + 174505864·n)·23# + 184607939, 19 digits, found in 2026 by Kai Presler (PrimeGrid). No AP-28 is known. A University of Illinois student project tuned Wróblewski's algorithm for AP-28 and reports about an 8× gain. [S]
- **Method:** the AP26 program by Wróblewski and Reynolds fixes the common difference as a multiple of 23# and sieves start values. It runs on CPU and CUDA at PrimeGrid, split into about 1.3e8 segments. [S]
- **"Largest AP-k" records** (for example AP-10 at 512 digits, Luhn 2024; AP-20 at 30 digits, Luhn 2025) are found by first producing primes c·p#+1 and then looking for progressions among the c values. [S]
- **Chance for a 4070 [R]:** an AP-28 needs far more compute than one card can supply. Joining PrimeGrid AP27 gives a small chance of a named AP-27. Mid-k "largest AP-k" records are realistic for a skilled hobbyist, but Batalov and Luhn work this area intensively and with mature code. **Low to moderate.**

### 2.2 Consecutive primes in AP (CPAP-k)
- **Records [S, secondary]:** almost all held by Serge Batalov, many from 2026 (for example CPAP-10 at 174 digits). No CPAP-11 is known; the estimate is that it would be vastly harder than CPAP-10. [S]
- **Chance [R]:** a CPAP-11 is out of reach. Size records compete directly with Batalov. **Low.**

### 2.3 Cunningham chains
- **Records [S, secondary; Wikipedia table "as of 28 October 2026"]:** the longest known chain is **length 20** (both kinds), found by John Armitage in 2026, with 25 to 26 digit starting primes. Length 19 is held by Chermoni & Wróblewski, length 18 by Mićić (2026). Most medium-length size records (k = 4 to 17) are Batalov's, from 2025 to 2026.
- **Fit to the engine [R]:** very good. A first-kind chain needs p, 2p+1, 4p+3, … all prime. For each small prime q, that knocks out up to k residue classes of p. Finding p that dodges every q up to some bound is exactly a two-sided intersection. The surviving candidates are 26 to 28 digits, which needs 128-bit modular arithmetic on the GPU (a few 64-bit limbs; Montgomery multiplication handles that fine).
- **First-ever target:** a **CC-21 (length 21)**. Heuristically, each extra link costs roughly a factor ln N divided by the sieve gain, about 20 to 50 times the work of a CC-20 [R]. Armitage's method and hardware are not documented in what I found. **Chance: low but real.** It would be a clean, checkable first.

### 2.4 Prime k-tuplets and constellations
- **Largest-known records:** the twin prime record of 388,342 digits (PrimeGrid, 2016 [M]), the triplet at 20,008 digits (Wikipedia [S, secondary]), and longer patterns from 100-plus digits upward, many by Norman Luhn and Peter Kaiser [S]. **"Smallest k-tuplet" and Skewes-number tables:** for example Pfoertner and Luhn, 2021, for 8-tuples. [S]
- **Method:** wheel sieves; Sorenson & Webster (Math. Comp. 2020) give provable bounds of n/(log log n)^k for listing all k-tuplets up to n. [S]
- **Chance [R]:** size records for k = 5 to 9 at a few hundred digits are within reach of a sieve plus a GPU Fermat pipeline, but the incumbents have years of tuning. **Low to moderate.**

### 2.5 Prime gaps
- **Merit record [S, secondary]:** 42.5192 (gap 59,724 after a 611-digit prime, Mario Vojvoda, 2026). The earlier record was Gapcoin's 41.939 from 2017.
- **Largest "maximal" gap:** 1854 (Robert Smith using Brian Kehrig's code, before May 2026). [S, secondary] Exhaustive searches only go to 2^64 [S]. Gaps above 2^64 are therefore "first known", not proved maximal; Wikipedia's wording is looser than it should be [R].
- **Method:** Troisi's "combined sieve" (arXiv:2012.03771) sieves many intervals m·P#/d around a primorial at once, with a 30 to 70% speedup. While testing, it found two gaps with merit above 37, at a time when only 30 gaps above merit 35 were known. [S]
- **Fit [R]:** good. A high-merit gap is the mirror image of the owner's intuition: an interval where *every* cell is hit by some pattern. The primorial offset deliberately pre-covers the interval. The **Prime Gap List** (primegap-list-project on GitHub) accepts entries gap size by gap size, which is a steady stream of small named "firsts" [S for the list's existence; M for how entries are replaced]. **Chance of some list entries: high. Chance of the overall merit record: low.**

### 2.6 Prime-generating polynomials (n² + n + A)
- **Where you stand:** round 2 found C = 5.44145 at A = 7.97e18. That beats the 19-digit Jacobson–Williams formula (5.36708). TESTS.md already notes that Jacobson & Williams reported a larger value, about 5.65 on this scale, for much bigger discriminants. [S, TESTS.md]
- **Jacobson & Williams' method:** they estimate C(Δ) through the class number of the imaginary quadratic order, using Bach's method. [S] (Math. Comp. 72, 2003, abstract.) So "quadratic forms and class groups" is not a fringe angle here: it is *the* rigorous tool.
- **Important point [R]:** "highest C ever" is not a well-posed record unless size is controlled. By CRT you can build an A that dodges every prime up to, say, 400, so A has about 170 digits. Its partial product would then exceed every published value; heuristically C grows like log of the largest dodged prime. But such a value is only numerical, and nobody can compute h(Δ) for 170-digit Δ to make it rigorous. **The meaningful records are (a) the smallest A reaching each new C (OEIS A331940) and (b) the best C per digit size, with C cross-checked by class number.**
- **A331940 status [S]:** extended to a(34) by J. H. Glickman (14 Nov 2026), using an RTX 4090 for 62.8 hours up to A ≈ 4.15e12 (per TESTS.md). This is the closest competitor, and he is active right now.
- **Chance [R]:** extending A331940 past Glickman is plausible, because round 2's engine covers about 1e17 A per second on survivors. The catch is that an *exhaustive* claim must cover A that do not dodge every small prime (see project 1). **Moderate to good.**

### 2.7 Pseudosquares, least non-residues, strong pseudoprimes: the best engine fit
- **Pseudosquares L_p** are the smallest non-square x ≡ 1 (mod 8) that are quadratic residues modulo every odd prime up to p. **Known through p = 373. For p = 379 only the lower bound L_379 > 10^25 is known**, from Sorenson's run that finished on 1 January 2010 after about 6 months on a cluster. [S] OEIS A002189's b-file reaches n = 73, which is p = 373 [S]. I found **no later value or bound** [S: searches found none; this is not proof that none exists].
- **Why it matters:** pseudosquares power the Lukes–Patterson–Williams primality test, so better tables mean faster *proofs* of primality for integers up to that size [S].
- **Fit [R]:** "a quadratic residue mod every p up to 379" is the intersection of 74 half-density patterns. That is the same shape as the quadratic search, with Legendre conditions instead of dodging conditions. Bernstein's doubly-focused enumeration *is* the two-sided method. A 2026 GPU doing about 1e11 to 1e12 filtered candidates per second should outrun a 2009 cluster by a large factor, but that has to be measured.
- **Heuristic size [R]:** L_p has grown roughly like 2^π(p) times a slowly varying factor. Going from 373 to 379 adds one prime, so L_379 is plausibly between 1e25 and 1e26. **A search to 1e26 has a real chance of finding L_379 itself.** That would be a genuine first-ever value, checkable by anyone in seconds (74 Legendre symbols plus a square test). The minimality claim rests on the search being right, which is the same standard Sorenson's work was held to.
- **Strong pseudoprimes to the first k prime bases (ψ_k, OEIS A014233):** known through ψ_13 (Sorenson & Webster, 2015/2017). **ψ_14 is open.** Zhang has a conjectured value of about 6e27, and a prize for a smaller one. [S] Proving ψ_14 needs an exhaustive search about 2000 times beyond ψ_13's range [R]. **Long shot.**
- **Least quadratic non-residue / "negative pseudosquares"** (discriminants Δ with (Δ/p) = −1 for all p ≤ P) are exactly the prime-rich-quadratic search in another form [R]. They are worth tabulating as a by-product of project 1.

### 2.8 OEIS "more terms" sequences that are sieve-shaped
A useful generic target: OEIS sequences with the keyword `more` whose definitions are "smallest x such that a pattern of small-prime conditions holds", for example smallest k-tuplets, smallest CPAP-k, smallest Cunningham chain of length k, and A331940-style records [R]. The search engine on oeis.org supports `keyword:more` plus text queries, so finding candidates is a 10-minute job for the owner. I did not scrape it, per the rules for this task. The catch is that A007350 (the mod 4 prime race) is marked "nonn,easy" and not "more" [S]: the tag does not reliably flag what is open.

---

## 3. Algorithmic speed: what is and is not under-used

| Idea | State of play | Value for this machine |
|---|---|---|
| **Integer NTT instead of FP64 FFT** | Consumer Ada GPUs run FP64 at 1/64 of FP32. Gallot's rule of thumb is that NTT wins once the FP64:INT32 ratio is 1:16 or worse. PRPLL and Genefer now ship M31×M61 NTTs. [S] | Already used by the best tools. Re-implementing it gains nothing for big numbers [R]. |
| **IBDWT** (weighted transform for 2^p−1 and k·2^n±1) | Standard in GIMPS and LLR since the 1990s [M]; GPU Lucas-Lehmer by Thall [S]. | Mature; nothing to gain. |
| **32-bit vs 64-bit limbs** | On Ada, 32-bit integer multiply-add runs at full rate and 64-bit multiplies are emulated [M]. For 64 to 256-bit numbers, 32-bit limbs with Montgomery multiplication are typically fastest. NVIDIA's CGBN library does warp-cooperative bignums [M]. | **Relevant for projects 2, 4 and 5**, which test 25 to 600 digit numbers in huge batches. |
| **Batched medium-size Fermat tests on GPU** | I found no 2020-onward paper with throughput figures; older CUDA papers report 45× over CPU for 20-digit numbers [S]. Practitioners run a base-2 Fermat test on the GPU and confirm on the CPU [S, secondary]. | **The key missing piece** for constellations, chains and gaps. It is easy to build in CuPy with 32-bit limbs [R]. |
| **Sieve and Fermat in one pipeline** | The combined sieve for gaps [S]; Primecoin miners did this on GPUs for Cunningham chains [S for Primecoin records; M for GPU miners]. | Do it: sieve on GPU, keep survivors in device memory, Fermat-test them there, and copy back only the hits [R]. |
| **Proth/Pocklington certificates** | k·2^n+1 is proved prime by one modular exponentiation (Proth's theorem). N−1 or N+1 factorisations prove other forms (BLS) [M]. Gerbicz error checks and Pietrzak VDF proofs let GIMPS and PrimeGrid skip double checks [M]. | Choose target forms that have cheap proofs: chains and constellations built as c·p#±1 do (N∓1 is smooth) [R]. |
| **Constructing primes (Maurer; Shawe-Taylor in FIPS 186-4)** | These produce *provable* random primes quickly by building N = 2·R·q + 1 from a smaller proven prime q [M]. | Useful for crypto. **Useless for records**, because records ask for primes with a prescribed form or position, and construction gives up control of exactly that [R]. |
| **Recent GPU prime-search work (2020 onwards)** | PRPLL CUDA/OpenCL with M31×M61 NTT (2025–26) [S]; Genefer NTT by Gallot [S]; Troisi combined sieve (2020) [S]; Luke Durant's M136279841 (2024), found on cloud GPUs [S]. | Confirms that **the frontier is engineering on mature codes**. A hobbyist's speed advantage has to come from a better choice of problem, not from faster multiplication. |

**Area 3 verdict [R]:** for big primes, nothing is left lying around. For 20 to 600 digit numbers, **a fused GPU pipeline (two-sided sieve, then batched 32-bit-limb Montgomery Fermat test on the survivors) is under-exploited in hobby code** and is the right thing to build next.

---

## 4. Unusual angles, with honest verdicts

| Angle | What is known | Verdict |
|---|---|---|
| **Quadratic forms and class groups** | C(Δ) for n²+n+A is tied to L(1, χ_Δ) and so to the class number h(Δ). Jacobson & Williams used this to certify densities [S]. | **Live and directly useful.** It gives rigorous C values for project 1. Fast for 20 to 40 digit Δ with standard software (PARI's quadclassunit [M]), but installing that needs the owner's say-so. |
| **Lattice methods** | Used to find unusually small values of polynomials (for example Elkies' work on Hall's conjecture) and in Coppersmith-type factoring [M]. | **Not useful.** Residue intersections are already handled exactly by CRT. Lattices help when you need x small *and* f(x) small at once, which is not this problem [R]. |
| **Random-matrix statistics and zeta zeros** | Zero spacings follow GUE statistics (Montgomery, Odlyzko [M]). Counts of primes in short intervals look Poisson-like [S]. | **Dead end for searching.** These describe averages and give no pointer to any particular location [R]. |
| **Explicit formula to locate prime-rich intervals** | Zeros were used to *locate* rare sign changes: Bays & Hudson for prime races, and Saouter–Demichel / te Riele for where π(x) > li(x) near 1.397e316 [S for Bays–Hudson via OEIS A007350; M for the others]. | **Real but narrow.** The size of the explicit-formula oscillation relative to x/ln x is about x^(−1/2)·log² x. At 10²⁰ that is far smaller than the singular-series effects your sieve already captures [R]. So it cannot find prime-rich *short* intervals. It **can** pinpoint where a *race* changes leader. Project idea: verify the next sign-change zone of the mod 4 race (A007350 lists 8 zones, up to about 9.5e12, from the Shchebetovs [S]). Feasibility depends on where the 9th zone is predicted to be; I did not establish that. |
| **Chebyshev bias and prime races** | Rubinstein–Sarnak density δ(4;3,1) ≈ 0.9959 [S]. Mod 3 first crossover 608,981,813,029 (Bays–Hudson) [S]. | Checkable firsts exist (first crossovers for untested moduli or k-way races [R]), but they need π(x; q, a) computed exactly far out. That is a different engine: a segmented sieve, or combinatorial prime counting in progressions. **Moderate effort, low to moderate payoff.** |
| **Dynamical systems / cellular automata view of sieves** | A sieve *is* a product of periodic automata. Wheel data structures (Sorenson) are the efficient form [S]. | **No speed gain** beyond what the wheel and the two-sided enumeration already do. Good for *pictures*, which suit the owner's visual style, but not for records [R]. |
| **Machine learning on residues** | Kolpakov & Rocke (PLOS ONE 2024): XGBoost primality prediction on 24-bit integers reached a true positive rate of 2.2%, falling with size; they argue the prime indicator is algorithmically random [S, via a 2026 follow-up's summary]. A 2026 preprint gets good results only on *residue-structured* tasks [S]. | **Known negative result.** ML can at best relearn the sieve and singular series, which you can already compute exactly. **Dead end** for finding primes [R]. |
| **AI-assisted proofs** (context, not search) | Bounded gaps fell from 246 to 240 (Stadlmann, Aug 2026), then 212 (Axiom) and 186 (OpenAI) within days [S]. | Shows where AI is moving the field, which is theory and not search. Not a route for this machine [R]. |

---

## 5. Dead ends (don't spend time on these)

1. **Picking "good" rows or classes and expecting each candidate to be likelier prime.** Shown false in test 1B. Sieving only removes candidates. [TESTS.md]
2. **Hunting record Mersenne primes on one 4070**: about 1 in a million per 43-hour test [R].
3. **Re-implementing FFT or NTT multiplication for big numbers.** Genefer and PRPLL already use the right algorithms for Ada [S].
4. **Machine-learning prediction of primality**: known negative results [S].
5. **Explicit formula or zeta zeros to find prime-dense short intervals**: the effect is many orders of magnitude too small [R]. They are useful only for locating race sign changes.
6. **Random-matrix statistics as a search tool**: they describe averages and do not locate anything [R].
7. **Maurer or Shawe-Taylor construction for records**: it gives up the control a record needs [R].
8. **Claiming "highest C ever" for n²+n+A by making A huge**: trivially possible numerically, unverifiable, and not a recognised record [R].
9. **AP-28, CPAP-11, ψ_14 or the overall merit record as primary goals**: each needs far more compute than one card, or an exhaustive search far beyond reach [R].
10. **GPU sieving subprojects as a way to get a named discovery**: useful credit, never a named prime [S].

---

## 6. Ranked shortlist: five projects for this machine

The ranking uses expected value of a *checkable first-ever result*, weighted by how much of round 2's engine carries over.

### #1. Extend the prime-rich quadratic records (OEIS A331940, plus a best-C-per-digit-size table)
- **Goal:** new terms of A331940 (the smallest A reaching each new record C) beyond Glickman's frontier of about 4.15e12, and a published table of the best C for A of 13 to 21 digits. Both are cross-checked by class number.
- **Why feasible:** the engine already exists, is verified (3A pass) and runs about 1e17 A per second on survivors. Glickman's search used a 4090 for 62.8 hours to reach 4.15e12. The open question is whether you may restrict to A that dodge small primes.
- **What counts as success:** at least one new A331940 term, accepted by OEIS editors, with C confirmed two ways: the product to 1e8 and a direct prime count, plus a class-number check if the owner approves installing PARI.
- **First experiment (CPU only, under 1 minute):** take the 34 known terms in Glickman's b-file, which the owner downloads (not me). For each term, find the smallest prime q such that x²+x+A has a root mod q.
  - **Pass:** every term from a(15) onward dodges all primes up to 23. That would justify a dodger-only search and suggests a provable cutoff: a non-dodger's maximum possible C is below the current record.
  - **Fail:** any late term has a root mod a prime ≤ 23. Then the engine needs a "dodge all but one prime" mode before any exhaustive claim.
- **Expected running time:** about 1 minute for the check. Then hours to a day of GPU time to pass 1e14, extrapolating from round 2's speed [R].
- **Chance in plain words:** **better than even** that the engine can produce new terms, **if** Glickman has not already pushed further. He was active two weeks ago, so contact or check first. Tie or lose is a real risk.

### #2. Find the pseudosquare L_379 with GPU doubly-focused enumeration
- **Goal:** the smallest non-square x ≡ 1 (mod 8) that is a quadratic residue mod every odd prime up to 379, which has been unknown since 2010 (known only to be > 10^25). Failing that, a new lower bound such as > 10^26.
- **Why feasible:** it has the same structure as the engine: half-density patterns intersected two-sidedly. The 2010 record took a cluster 6 months, and a 2026 consumer GPU with focused enumeration plausibly does 5e24 to 1e26 in days to weeks [R, unmeasured]. The answer is trivially checkable (74 Legendre symbols).
- **What counts as success:** L_379 found, with a reproducible search log, or a lower bound ten times the old one. The value would also extend the Lukes–Patterson–Williams primality test's range.
- **First experiment:** rediscover L_367 and L_373 (values in Sorenson 2010 and the OEIS A002189 b-file) and time the run.
  - **Pass:** both found exactly, no false hits after the full Legendre check, and the measured rate projects 1e25 to 1e26 in **≤ 14 days** of GPU time.
  - **Fail:** the projection is over 60 days. Then stop, or settle for a bound.
- **Expected running time:** about 1 to 2 days to build and validate. The rediscovery run should take minutes to hours [R].
- **Chance in plain words:** **moderate** for a new lower bound, **maybe one in three** for the exact L_379 [R]. The big unknowns are whether someone already did it unpublicised, and how large L_379 really is.

### #3. GFN-17 Mega on PrimeGrid (background named-prime ticket)
- **Goal:** a 1.1-million-digit generalized Fermat prime on the Top 5000 list, credited by name.
- **Why feasible:** a mature GPU app with an integer NTT, about 1 prime per 30,000 tests [S, secondary], and no double check needed thanks to fast proofs [S]. Zero development.
- **What counts as success:** a prime credited to the owner's account.
- **First experiment (once the long run finishes):** run 10 GFN-17 Mega tasks.
  - **Pass:** median time ≤ 15 minutes, giving about ≥ 1 expected prime per year of continuous running.
  - **Fail:** median > 30 minutes. Then the odds drop to roughly one in two years or worse, so run it only as idle-time filler.
- **Expected running time:** 10 tasks take about 1 to 3 hours. Discovery then takes months of continuous running.
- **Chance in plain words:** **roughly a coin flip, or somewhat better, per year of 24/7 running** [R]. This is the only option with a near-guaranteed eventual payoff, but it teaches nothing new.

### #4. Fused GPU sieve-plus-Fermat pipeline for prime gaps (Prime Gap List entries)
- **Goal:** new per-gap-size entries on the Prime Gap List (merit 25 to 35 at 100 to 300 digits), and possibly a top-20 merit gap.
- **Why feasible:** the combined-sieve method is public [S]. Gaps are "every cell is hit" intersections, the mirror of the owner's intuition. It needs project 2's batched Fermat test as a building block (32-bit-limb Montgomery arithmetic on 300 to 1000-bit numbers).
- **What counts as success:** at least one entry accepted into the Prime Gap List repository.
- **First experiment:** write a GPU base-2 Fermat test for 256 to 1024-bit numbers and check it against Python's `pow` on 1e5 random inputs.
  - **Pass:** zero mismatches, and ≥ 1e6 Fermat tests per second on 300-bit inputs. That threshold is my own estimate of what makes the pipeline worth having; adjust it after measuring.
- **Expected running time:** a few days to build. Days of search to produce first entries [R].
- **Chance in plain words:** **likely** to produce some list entries, **unlikely** to beat the 42.52 merit record.

### #5. A first Cunningham chain of length 21
- **Goal:** the first known CC-21 (either kind).
- **Why feasible:** the engine's two-sided dodging extends naturally: 21 linked patterns per small prime, with 26 to 28 digit survivors tested by a batched 128-bit Fermat test.
- **What counts as success:** a CC-21 whose 21 members are each proved prime. That is easy at this size: deterministic Miller–Rabin with the first 13 prime bases is a proof below ψ_13 ≈ 3.3e24 [S], and for 26 to 28 digits use BPSW plus an N−1 proof.
- **First experiment:** run the pipeline at a scale where results are known. Count chains of length ≥ 10 below 1e15 and compare with the Bateman–Horn prediction.
  - **Pass:** the count is within ±20% of the prediction, and the measured rate projects the expected time to a CC-20 at ≤ 30 days. Then a CC-21 at about 30× that is a stretch but plausible over a year of part-time running.
  - **Fail:** the projected CC-20 time is over 6 months. Then drop it.
- **Expected running time:** about a week to build. The test-scale check takes under an hour.
- **Chance in plain words:** **low**, perhaps one in ten over a year [R], and competitors found CC-18 to CC-20 just this year.

### Where I would start
**Start with #1's first experiment.** It costs one minute of CPU, reuses a verified engine, and settles whether "first-ever OEIS terms" is within immediate reach. Then build the focused-enumeration upgrade that #2 needs. That upgrade also lets #1 go past 10^20, so the two projects share their main piece of new code. Run #3 only in idle GPU time.

---

## Sources
- t5k.org, "How big is big enough?" (Top 5000 entry bar, Top 20 bars): https://t5k.org/top20/sizes.php
- PrimeGrid home (subprojects, recent primes): https://www.primegrid.com/ ; GFN statistics: https://www.primegrid.com/stats_genefer.php
- AnandTech PrimeGrid challenge threads (GFN timings, 1-in-29,400 estimate; secondary): https://forums.anandtech.com/threads/primegrid-challenges-2025.2624853/post-41452787
- NVIDIA forum, integer NTT on RTX 40xx (PRPLL timings, FP64 ratio, Gallot's rule of thumb): https://forums.developer.nvidia.com/t/integer-ntt-on-rtx-20xx-a100-vs-rtx-30xx-40xx-50xx/350124 ; PRPLL CUDA: https://forums.developer.nvidia.com/t/prpll-ntt-now-supports-both-cuda-and-opencl/367918
- Genefer (Gallot): https://t5k.org/bios/page.php?id=2740 ; PPAM Genefer paper: https://ibethune.github.io/files/PPAM_Genefer.pdf
- Primes in arithmetic progression (records tables): https://en.wikipedia.org/wiki/Primes_in_arithmetic_progression ; IML AP28 report: https://ravif.web.illinois.edu/PrimeGrid/IML_AP28_report.pdf
- Cunningham chain records: https://en.wikipedia.org/wiki/Cunningham_chain
- Prime k-tuple and Skewes numbers: https://en.wikipedia.org/wiki/Prime_k-tuple ; Sorenson & Webster, "Two algorithms to find primes in patterns", Math. Comp. 2020: https://arxiv.org/abs/1807.08777
- Prime gaps: https://en.wikipedia.org/wiki/Prime_gap ; Troisi, "Combined Sieve Algorithm for Prime Gaps": https://arxiv.org/abs/2012.03771 ; Prime Gap List project: https://primegap-list-project.github.io/about ; Maximal gaps table: https://t5k.org/notes/GapsTable.html
- Jacobson & Williams 2003 (abstract): https://www.ams.org/mcom/2003-72-241/S0025-5718-02-01418-7/ ; OEIS A331940: https://oeis.org/A331940
- Pseudosquares: Sorenson, arXiv:1001.3316: https://arxiv.org/abs/1001.3316 ; Bernstein, doubly-focused enumeration: https://cr.yp.to/focus.html ; OEIS A002189: https://oeis.org/A002189
- Strong pseudoprimes: OEIS A014233: https://oeis.org/A014233 ; Sorenson & Webster, arXiv:1509.00864: https://arxiv.org/abs/1509.00864 ; Zhang's conjectures page: https://math-zhangzhx.ahnu.edu.cn/ConjectureOnSPSP.htm
- Prime races: OEIS A007350: https://oeis.org/A007350 ; Chebyshev's bias: https://en.wikipedia.org/wiki/Chebyshev%27s_bias ; Martin, arXiv:math/0010086
- ML negative results: Kolpakov & Rocke, arXiv:2403.12588 (PLOS ONE 2024): https://arxiv.org/abs/2403.12588 ; follow-up arXiv:2604.02383
- Bounded gaps and AI (context): https://www.sciencenews.org/article/human-math-record-twin-primes-openai
- GPU primality, older work: Thall, "Fast Mersenne prime testing on the GPU": https://ece.northeastern.edu/groups/nucar/GPGPU4/files/thall.pdf
