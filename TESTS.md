# Pass/fail tests, written before running anything

Date written: 2026-12-01. Results get added underneath each test afterwards; the criteria above them do not change.

Note added 2026-12-02: from 2 December 2026 the programs live in four folders (`formulas/`, `gpu/`, `checks/`, `tools/`). The commands below are kept exactly as they were run; to repeat one today, put the program's folder in front of its name, so `python gpu_spiral.py selftest` becomes `python gpu/gpu_spiral.py selftest`. `FILES.md` (and `report/file_map.json`) gives the folder of every program.

Machine: i5-11400F (12 threads), 32 GB RAM, RTX 4070 12 GB. Round 1 runs on the CPU with only Python + numpy, so nothing has to be installed.

## Test 1: the Riesel plane (numbers k·2^n − 1, k across, n down)

Idea: every small prime knocks out a repeating pattern of cells. Rows (values of k) that dodge most of those patterns should hold more primes.

Setup
- Rows: every odd k below 6000.
- Pattern score ("weight") of a row: how many n in 2000..5999 survive knocking out by all primes below 2000. This uses no primality testing at all, and a different range of n from the one we test on.
- Real primes: test every surviving cell for n in 300..1499. Split into a first half (300..899) and a held-back half (900..1499).

**1A. Do pattern-rich rows really hold more primes?**
PASS if, on the held-back half, the rank correlation between weight and prime count is above 0.3 and the top tenth of rows by weight has at least 2× the primes of the bottom tenth.
Prediction: pass. This is the known "Nash weight" effect.

**1B. Does that make the search faster?** (the one that matters)
A full test costs the same whichever row it is in. So the real question is primes found per test run, after the cheap knock-out step.
PASS if the top tenth of rows gives at least 15% more primes per test than the average row, and the gap is more than 3 standard errors.
Prediction: fail. I expect rich rows to have more candidates, not luckier candidates.

**1C. Does a row's first half predict its second half?**
PASS if rank correlation between first-half and held-back prime counts is above 0.3.

## Test 2: prime-rich quadratics (the diagonals of the Ulam spiral)

Idea: n² + n + A. For each small prime p, some values of A make the formula never divisible by p. Intersect those allowed sets across many primes and you get formulas that dodge every small prime at once.

Setup
- Search odd A up to 10^10. Keep only A that dodge every prime up to 23, then score the rest with the standard density estimate (Hardy–Littlewood constant) from primes below 2000, refined on the best with primes below 100,000. No primality testing in this stage.
- Held-back check: for the top 20 by score, plus Euler's A = 41, plus 20 random odd A as controls, count actual primes for n from 0 to 99,999. "Richness" = actual primes ÷ the number expected for random integers of the same size.

**2A. Does the pattern score predict real primes?**
PASS if rank correlation between score and measured richness across the 41 formulas is above 0.5.
Prediction: pass.

**2B. Do we beat Euler's formula?**
PASS if at least one found formula has measured richness higher than n² + n + 41.
Prediction: pass (formulas like A = 27941 have been known since the 1930s).

**2C. Is it a record?**
PASS if any formula scores above 5.37, the best published value I remember (Jacobson & Williams, 2003; to be checked before claiming anything).
Prediction: fail at this search size.

## Results (round 1, CPU only, 2026-12-01)

### Test 1: Riesel plane
3,000 rows × 1,200 values of n = 3,600,000 cells. The knock-out step removed 85.2% in 4.6 seconds. The remaining 531,080 cells each got a full test (253 seconds on 12 threads) and 13,724 were prime. Largest: 1959·2^1499 − 1 (455 digits).

Held-back half, rows grouped into tenths from lowest weight to highest:

| Weight | Primes per row | Tests run | Primes | Primes per 1000 tests |
|---|---|---|---|---|
| 55–223 | 0.39 | 7,206 | 116 | 16.1 ± 1.5 |
| 224–305 | 0.64 | 11,954 | 192 | 16.1 ± 1.2 |
| 306–387 | 0.90 | 15,544 | 271 | 17.4 ± 1.1 |
| 387–467 | 0.96 | 18,934 | 288 | 15.2 ± 0.9 |
| 467–546 | 1.33 | 22,757 | 399 | 17.5 ± 0.9 |
| 546–628 | 1.27 | 26,467 | 380 | 14.4 ± 0.7 |
| 628–729 | 1.69 | 30,348 | 507 | 16.7 ± 0.7 |
| 729–861 | 1.84 | 35,525 | 553 | 15.6 ± 0.7 |
| 862–1026 | 2.44 | 42,127 | 731 | 17.4 ± 0.6 |
| 1029–1880 | 2.92 | 54,616 | 875 | 16.0 ± 0.5 |

- **1A: PASS.** Rank correlation 0.53. The top tenth of rows holds 7.5× the primes of the bottom tenth.
- **1B: FAIL.** Top tenth: 16.0 primes per 1000 tests. Average: 16.2. Difference −1.4%, well inside noise. Rich rows have more candidates, and each candidate is exactly as likely to be prime as anywhere else.
- **1C: PASS.** Rank correlation 0.38 between a row's first half and its held-back half.

### Test 2: prime-rich quadratics
Out of every 510,510 values of A, only 1,440 dodge all primes up to 17 (0.28%). Up to 10^10 that left 28.2 million candidates, 6.4 million after also dodging 19 and 23. Scoring took 54 seconds, the held-back count 31 seconds.

- **2A: PASS.** Rank correlation 0.994 between the pattern score and measured richness. The score was within about 2% of the measured value for every formula.
- **2B: PASS.** Best found: n² + n + 5,384,581,877. 40,598 of its first 100,000 values are prime, at 10 to 11 digits each. That is 9.27× the rate for random integers of the same size. Euler's n² + n + 41 measures 6.64×. All 20 found formulas beat Euler (8.95× to 9.27×). The 20 random controls ranged from 0.59× to 4.24×.
- **2C: FAIL.** On the published scale the best is C = 4.66 (Euler 3.32). The record is C = 5.36708 for A = 3,399,714,628,553,118,047 (Jacobson & Williams, Math. Comp. 72, 2003; value confirmed from OEIS A331940).

Correction made during the run: the first version of the script printed PASS for 2C. Its score is on a scale exactly twice the published one (it compares against integers of the same size; the published constant compares against 1/ln n). I noticed because Euler's formula scored 6.64 instead of the known 3.32, fixed the comparison, and re-ran. The criterion itself did not change.

### What round 1 shows
Pattern intersection works exactly as hoped for finding where primes are dense: both 1A and 2A/2B pass strongly, on data the patterns never saw. But 1B says the knock-out patterns do not make a surviving candidate any more likely to be prime. All of their value is already collected by the cheap knock-out step.

## Round 2: GPU search for record prime-rich quadratics (written 2026-12-01, before running)

Installed for this round, with the user's go-ahead: CuPy 14.2 and NVIDIA's CUDA runtime libraries (pip).

Target: the published record for n² + n + A is C = 5.36708 at A = 3,399,714,628,553,118,047 (Jacobson & Williams 2003). The earlier record was C = 5.0870883 at A = 132,874,279,528,931 (Fung & Williams 1990). I checked both before designing the search: the first dodges every prime up to 179, the second every prime up to 227.

New method (pattern intersection done two-sided)
- Split the small primes into two groups. For each group, list every residue class of A that dodges all its primes.
- Every pairing of one class from each group is exactly one A that dodges all of those primes. So the search only ever visits survivors, never the dead cells in between.
- For the next primes up (to 139), precompute a bit pattern per residue. One GPU operation then checks 64 candidates at once.
- Whatever survives is scored with primes up to 3000, the best are refined with primes up to 10^6, and the top few up to 10^8.

**3A. Is the GPU search correct?**
PASS only if all of: (i) on two small cases the GPU's survivor list equals a brute-force list exactly; (ii) its C for Euler's A = 41 and for the 1990 formula match the published 3.3197732 and 5.0870883 to 4 significant figures; (iii) the full runs rediscover the 1990 formula and the 2003 record on their own.

**3B. Is it faster?**
Round 1 covered A up to 10^10 in 24 seconds (4 × 10^8 values of A per second).
PASS if round 2 covers at least 1000× more values of A per second.
Prediction: pass, by a wide margin. Most of the gain should come from the two-sided method, not from the GPU itself.

**3C. Do we beat the record?**
Search every A below 3.26 × 10^19 (about ten times past the record formula) that dodges all primes up to 139.
PASS if any A has C above 5.36708 with the product taken to 10^8, and a direct count of its primes for n below 100,000 agrees within 2%.
Prediction: uncertain, lean fail. I do not know how far past their record Jacobson and Williams searched. If they covered this range, the best we can do is tie.

### Round 2 results (RTX 4070, 2026-12-01)

| Run | Range of A | Pairings checked | Time | Best C found |
|---|---|---|---|---|
| Level 47 | below 6.15 × 10^17 | 5.2 × 10^12 | 36 s | 5.27655 |
| Level 53 | below 3.26 × 10^19 | 1.35 × 10^14 | 322 s | 5.44145 |

- **3A: PASS.** (i) GPU survivor lists equal brute force exactly on both small cases (17 of 17 and 7,749 of 7,749). (ii) Euler's A = 41 came out 3.31977 (published 3.3197732) and the 1990 formula 5.08711 (published 5.0870883). (iii) Level 53 found both published formulas on its own, and gave the 2003 one C = 5.36707 (published 5.36708).
- **3B: PASS.** Level 53 covered 1.0 × 10^17 values of A per second. Round 1 managed 4 × 10^8. That is about 240 million times faster.
- **3C: PASS as written, with a caveat that matters.** 15 formulas below 3.26 × 10^19 score above 5.36708. The best:

  **n² + n + 7,973,353,767,905,339,111, C = 5.44145** (product over primes below 10^8; 5.44107 at 10^6 and 5.44189 at 10^7).

  Direct count: 25,273 of its first 100,000 values are prime, which gives C = 5.50 (within 1.1% of the product). A separate plain-Python calculation of the product to 10^6 gives 5.44107, identical to the GPU.

  All 15 have A above 7.6 × 10^18. Below that, the 2003 formula is still the best one the search sees, which fits it having been the limit of the earlier search.

Caveat found while the run was going: 5.36708 is not the highest C ever published. Wikipedia's Ulam spiral article credits Jacobson and Williams with a value of about 11.3 on the doubled scale, so about 5.65 on this one, for a much larger A (their paper mentions discriminants up to about 70 digits). I could not open the paper itself (the publisher's site refused the request), so I do not have the exact figure or the A. So what we have is the best known formula at 19 to 20 digits that I can find, not the highest C overall. Our C values are also numerical (product to 10^8), not proved.

Also learned: OEIS A331940 lists the smallest A reaching each new record. It was extended in November 2026 by J. H. Glickman using an RTX 4090 for 62.8 hours, up to A = 4.15 × 10^12, with proofs. All of round 1's finds fall inside that range, and four of them (854,032,997; 1,616,420,411; 1,655,941,871; 3,860,549,081) are on that list, which is an independent confirmation that the scoring is right.

## Round 3: going after the highest published C, about 5.65 (written 2026-12-01, before running)

Idea: C does not depend on how big A is. So write A = A0 + L·t, where L is the product of every prime up to some bound and A0 is picked so that all of those primes are dodged automatically. The GPU then searches t with the same two-sided method, starting from the primes above the bound. Every candidate gets all the small primes for free, and the cost is a bigger A.

Target: Wikipedia gives the highest known value as "about 11.3" on the doubled scale (about 5.65 here), by Jacobson and Williams, whose paper mentions discriminants up to about 70 digits. I have not been able to read the exact figure, so the bar is set a little above it.

**4A. Is the new mode correct?**
PASS if on two small cases the GPU's survivor list equals a brute-force list exactly and its scores match plain Python, and the round 2 self-tests still pass unchanged.

**4B. Like-for-like: beat 5.65 with A of at most 70 digits.**
PASS if some A below 10^70 has C above 5.70 with the product taken to 10^8, the product is stable (10^6, 10^7 and 10^8 agree within 0.1%), and a direct count of primes among its first 100,000 values agrees within 3%.
Prediction: pass, at roughly 5.75 to 5.85. Round 2's best was inert for about as many primes as log2(candidates examined), and picking on full score added about 6%.

**4C. No size limit: how high can we push it?**
Not pass/fail. Report the best C for a larger A (a few hundred digits), clearly labelled as not like-for-like, since anyone can raise C by making A bigger.

What none of this changes: these are numerical values, not proofs, and a prime-rich formula is equivalent to numbers already cleared of small factors. It does not speed up the primality test itself.

### Round 3 results (RTX 4070, 2026-12-01)

Correction to the target, found by a research agent while the run was going: the published 5.65 belongs to a formula with a **negative** A, n² + n − 33251810980696878103150085257129508857312847751498190349983874538507313 (71 digits, Jacobson & Williams 2003, quoted in Hough, arXiv:1610.01943). My plain-Python product for it gives 5.65697 to 10^6. (At this point I also wrote that 5.36708 was the best published value for positive A. That was wrong: the paper lists 5.53388912 for a 70-digit positive A. See "What the 2003 paper says" below.)

- **4A: PASS.** Both new small cases match brute force exactly (252 of 252 and 78,303 of 78,303), scores and refined constants match plain Python to 9 figures, and all round 2 checks still pass.
- **4B: PASS.** Every prime up to 131 forced, A at most 69 digits, 10 minutes of GPU time (3.3 × 10^14 pairings at 5.5 × 10^11 per second, 28% of that progression). Twelve formulas came out above 5.70. The best:

  **n² + n + 103475563514804804043134778389755166858052043658154740914966895410781** (69 digits)
  **C = 5.84198** (5.84168 to 10^6, 5.84233 to 10^7, 5.84198 to 10^8)

  It dodges every prime below 311. Direct count: 7,428 of its first 100,000 values are probable primes, giving C = 5.816 (0.4% from the product). `check_constant.py`, which shares no code with the GPU search, gives 5.84168 to 10^6, identical.

- **4C (no size limit, not like-for-like).** Every prime up to 401 forced, 10 minutes of GPU time: a 182-digit A with **C = 6.29257** (6.29270 / 6.29202 / 6.29257 at 10^6 / 10^7 / 10^8). It dodges every prime below 599. Direct count: 2,990 of its first 100,000 values are probable primes (C = 6.25 from the count). The full A is in `results/gpu_forced401_seed0.json`. This confirms that C can be pushed up simply by letting A grow, which is why a record only means something with a size cap.

What this is and is not:
- It is a higher C than both published 70-digit records: 5.84198 against 5.65726388 (negative A, 71 digits) and 5.53388912 (positive A, 70 digits). Ours is 69 digits and took 10 minutes.
- It is numerical. The published values were established with class numbers, verified under the extended Riemann hypothesis. Ours agrees with that method wherever we can compare, but has not been certified yet. The route is PARI's class group routine on the 69-digit discriminant.
- The method is not new. Forcing the small primes by construction is Lehmer's idea, and it is exactly what Jacobson and Williams did. The difference is how many candidates get looked at: they scored the first 40 or 500 solutions per sieve job; our run scored 71 million survivors of 3.3 × 10^14 pairings and kept the best.
- The 2003 paper has now been read in full (see below). I have not checked for work after 2003 beyond two literature searches, which found nothing higher.

### Certification (PARI 2.15.4 via the cypari package, installed 2026-12-01 with the user's go-ahead)

Method: C = (2/3)/L(1,χ) × a fast-converging product, with L(1,χ) = π·h/√|D| and h the class number of D = 1 − 4A. `certify.py`.

| A | Class number h | C from class number | Published |
|---|---|---|---|
| 41 | 1 | 3.3197732 | 3.3197732 |
| 132,874,279,528,931 | 1,185,668 | 5.0870883 | 5.0870883 |
| 3,399,714,628,553,118,047 | 179,800,672 | 5.3670819 | 5.36708 |
| **7,973,353,767,905,339,111** (ours) | 271,570,852 | **5.4415815** | new |

Two independent class-number algorithms in PARI (class group and Shanks) agree on every row, and the method reproduces all three published values to every published digit. So round 2's formula is certified: C = 5.4415815. That is the highest value I know of for a positive A of 30 digits or fewer, not the highest for positive A overall (see below).

### What the 2003 paper says (read in full on 2026-12-01 from the copy the user saved in this folder)

Jacobson & Williams, Math. Comp. 72 (2003) 499-519. Same scale as ours (Euler's 41 = 3.3197732).

| Their result | C | Size of discriminant |
|---|---|---|
| Highest overall, negative A (Table 6.3) | 5.65726388 | 72 digits |
| Highest for positive A (Table 6.2) | 5.53388912 | 70 digits |
| Other positive A (Table 5.4) | 5.48239469, 5.46609410, 5.41351382 | 59, 40, 70 digits |
| Positive A, 30 digits (Tables 5.4, 5.5) | 5.24106505, 5.07451231 | 30 digits |
| Best from their exhaustive small search | 5.3670819 | 20 digits |

- Their exhaustive search covered every discriminant between −2 × 10^19 and 10^19 that dodges all primes up to 199. For positive A that is A below 5 × 10^18. All 15 of our round 2 finds have A above 7.6 × 10^18, so they lie outside that range, and our best also fails to dodge 163, so it is outside their family as well.
- Their sieve machine (the MSSU) ran at over 4 × 10^12 raw candidates per second. Finding 500 solutions for the 70-digit job took just over 4 days.
- Their 70-digit class numbers took about 6 CPU days each on a 296 MHz machine. Ours may take hours on this PC, or longer: PARI's routine is not the specialised one they used.
- Their class number for the 20-digit formula is 179,800,672, the same as `certify.py` gives.

Where that leaves our results:

| Ours | C | Status | Compared with the paper |
|---|---|---|---|
| 19 digits, positive A | 5.4415815 | certified | above their 5.3670819 (20 digits) and their 30-digit values; below their 40-digit 5.46609410 |
| 69 digits, positive A | 5.84198 | numerical, certification running | above 5.53388912 and 5.65726388 |
| 182 digits, positive A | 6.29257 | numerical, cannot be certified this way | not comparable: bigger A |

The 69-digit formula's certification was started the same day and was still running after 11 minutes of CPU time when this was written; its class group is a far heavier calculation. Its result will be added here. Until then C = 5.84198 for that formula remains numerical. The 182-digit formula is out of reach for this method.

## Round 4: the third dimension, cubic formulas (written 2026-12-01, before running)

The user's idea: we have been working on flat patterns; what happens in 3D or 4D? The closest real mathematics is the degree of the formula. n² + n + A belongs to a 2-dimensional number system (a quadratic field). A cubic formula belongs to a 3-dimensional one. For the special "cyclic" cubics, a formula dodges each prime about 2 times in 3, where a quadratic manages only 1 in 2, so far more formulas dodge long runs of primes. (A research agent suggested the same family independently.)

Family: Shanks' cubics, f(n) = n³ − a·n² − (a+3)·n − 1.

Setup: score every a up to 10^7 by its small-prime pattern (primes below 300, the best 2,000 re-scored with primes below 2,000). No primality testing. Then count real primes among |f(n)| for n = 1..30,000 for the top 20, plus 20 random a as controls. "Richness" = primes found ÷ the number expected for random integers of the same size, which is the same scale as the doubled C of the quadratics.

**5A. Does the pattern score work in 3D?**
PASS if rank correlation between score and measured richness across the 40 cubics is above 0.5.

**5B. Does 3D beat 2D at the same search size?**
The best quadratic with A up to 10^7 is n² + n + 247,757 (richness about 8.25).
PASS if the best cubic with a up to 10^7 has measured richness higher than that quadratic measured the same way.
Prediction: pass, at around 9.5.

Caveat stated in advance: cubic values grow faster than quadratic ones, so at the same n they are bigger numbers and fewer of them are prime in absolute terms. Richness compares each against random numbers of its own size.

### Round 4 results (CPU, 2026-12-01)

Scoring all ten million cubics took 10 seconds.

- **5A: PASS.** Rank correlation 0.904 between pattern score and measured richness.
- **5B: PASS.** Best cubic: a = 8,225,035, richness 9.90 (score 9.76). The best quadratic of the same search size, n² + n + 247,757, measures 8.30 the same way. All 20 cubics found beat it (9.44 to 9.90). Random cubics ranged from 1.08 to 5.75.

The caveat stated in advance does show up: the quadratic gave 13,483 primes in its first 30,000 values and the best cubic 8,629, because the cubic's values are much larger numbers. Richness is the like-for-like measure; raw count is not.

What it means: at the same search effort, the 3D family reaches a density that took the quadratics a search about a million times larger (quadratics first reach richness 9.9 somewhere between A = 3 × 10^12 and 1.3 × 10^14). The GPU engine has not been pointed at cubics yet.

## Round 5: the dimension ladder, 2D to 6D (written 2026-12-01, before running)

The Malcolm–Christopher hypothesis, as a testable claim: **at the same search effort, each extra dimension reaches a richer formula**, because a "cyclic" formula of degree d dodges each prime about (d−1) times in d.

Families, one per dimension, each with one parameter searched up to 10^7:
- 2D: n² + n + A
- 3D: Shanks cubic, n³ − a·n² − (a+3)·n − 1
- 4D: Washington quartic, n⁴ − t²·n³ − (t³+2t²+4t+2)·n² − t²·n + 1
- 4D contrast: Gras quartic, n⁴ − a·n³ − 6n² + a·n + 1
- 5D: Lehmer quintic, n⁵ + a²n⁴ − (2a³+6a²+10a+10)n³ + (a⁴+5a³+11a²+15a+5)n² + (a³+4a²+10a+10)n + 1
- 6D: Gras sextic, n⁶ − 2a·n⁵ − (5a+15)n⁴ − 20n³ + 5a·n² + (2a+6)n + 1

I wrote the 4D, 5D and 6D formulas from memory, so the first test checks them.

**6A. Are the formulas what I think they are?**
For 5 parameter values per family and every prime below 5,000: PASS for a family if at least 98% of primes have either no roots or exactly d roots, and the share of primes with no roots is within 0.04 of (d−1)/d. A family that fails is dropped and reported as dropped.

**6B. Does richness rise from 2D to 3D to 4D?**
Same method as round 4: score every parameter up to 10^7 by pattern only, then count real primes among the first 30,000 values for the 10 best of each family.
PASS if best measured richness is higher for 4D (Washington) than 3D, and higher for 3D than 2D.
Prediction: pass. About 8.3, 9.9, 10.5.

**6C. Does it keep rising to 5D and 6D?**
PASS if 5D beats 4D and 6D beats 5D.
Prediction: pass but with shrinking steps, about 11 and 11.5. Less sure of this one: higher-degree families have more ways to go wrong at tiny primes.

**6D. Contrast case.**
Prediction: the Gras quartic comes out well below the cubic (around 5), because every one of its formulas is even for odd n, so it can never dodge the prime 2. If so, the lesson is that the shape matters as well as the dimension.

Caveat stated in advance, as in round 4: higher-degree values are much bigger numbers, so the raw count of primes falls even as richness rises.

**GPU part (7).** Extend the GPU engine to 3D and 4D, then sweep much further than 10^7.
- 7A: PASS if the GPU's survivor lists match brute force exactly on small cases for both families, and its root counts match plain brute force for every prime below 3,000 on random parameters.
- 7B: report the best 3D and 4D richness found by the GPU, and compare with the best quadratic of similar size (certified 10.88 at 19 digits, on this doubled scale). PASS if either beats it at 19 digits or fewer.

### Round 5 results (2026-12-01)

**Dimension ladder (CPU, every parameter up to 10^7, about 20 seconds per family)**

| Family | Dodges each prime | Best richness (measured) | Pattern score | Primes in first 30,000 values | Size of those values |
|---|---|---|---|---|---|
| 2D quadratic | 1 in 2 | 8.30 | 8.26 | 13,483 | 9 digits |
| 3D Shanks cubic | 2 in 3 | 9.90 | 9.76 | 8,629 | 16 digits |
| 4D Washington quartic | 3 in 4 | 10.34 | 10.49 | 4,708 | 30 digits |
| 5D Lehmer quintic | 4 in 5 | 11.48 | 11.15 | 4,162 | 37 digits |
| 6D Gras sextic | 5 in 6 | 7.73 | 7.51 | 3,736 | 30 digits |
| 4D Gras quartic (contrast) | 3 in 4 | 5.36 | 5.26 | 3,687 | 21 digits |

- **6A: PASS for all six.** Every formula I wrote from memory behaves as a cyclic family should: roots are all-or-nothing at 99.5% or more of primes, and the no-root share is within 0.01 of (d−1)/d in every case.
- **6B: PASS.** 2D 8.30 < 3D 9.90 < 4D 10.34.
- **6C: FAIL.** 5D beats 4D (11.48), but 6D drops to 7.73.
- **6D: as predicted.** The Gras quartic scores 5.36.

Why 6D fell, found after the fact: the Gras sextic equals −27 at n = 1 for every value of a, so every one of its formulas is divisible by 3 whenever n leaves remainder 1 on division by 3. It can never dodge the prime 3, which costs a factor of 1.5. (My prediction of 11.5, divided by 1.5, is 7.7.) The Gras quartic has the same problem with the prime 2: it equals −4 at n = 1.

So the hypothesis needs a second clause. **Richness rises with dimension, provided the shape is free to dodge every small prime.** With that condition it held from 2D to 5D. A 6D shape that dodges 3 has not been tested.

The caveat stated in advance shows clearly: raw prime counts fall as dimension rises (13,483 down to 4,162), because the values grow from 9 digits to 37.

**GPU sweeps (RTX 4070, `gpu_families.py`)**

- **7A: PASS.** For 3D, 4D and 5D (and 2D as a cross-check) the GPU's survivor lists equal brute force exactly, and its root counts match brute force at every one of 430 primes for 23 parameters each: zero mismatches in about 40,000 comparisons. The original quadratic self-test still passes.
- **7B: PASS.** Complete sweeps, nothing skipped:

| Family | Parameter range swept | Pairings | Time | Best richness (primes to 10^8) | From a direct count | Best parameter |
|---|---|---|---|---|---|---|
| 3D Shanks cubic | below 1.3 × 10^16 | 7.1 × 10^13 | 245 s | 11.850 | 11.73 | 7,719,478,819,646,615 |
| 4D Washington quartic | below 1.3 × 10^16 | 7.6 × 10^12 | 67 s | 12.262 | 12.28 | 122,090,569,277,057 |
| 5D Lehmer quintic | below 3.0 × 10^14 | 1.8 × 10^13 | 179 s | 12.798 | 12.41 | 288,811,946,178,199 |

For comparison, on the same scale the quadratics reached 10.88 (19 digits, certified), 11.68 (69 digits) and 12.59 (182 digits). The published quadratic record is 11.31.

Fair comparison by the size of the numbers the formula produces, since the parameter alone understates it:

| Formula | Its values have about | Richness |
|---|---|---|
| 2D, 19-digit A | 19 digits | 10.88 |
| 3D cubic above | 17 to 25 digits | 11.85 |
| 4D quartic above | 43 to 52 digits | 12.26 |
| 5D quintic above | 58 to 67 digits | 12.80 |
| 2D, 69-digit A | 69 digits | 11.68 |
| 2D, 182-digit A | 182 digits | 12.59 |

So at about the same size of number, the 3D formula beats the 2D one by roughly 1.0, and the 5D formula beats the 69-digit 2D one by roughly 1.1. The 5D formula at under 70 digits is richer than the 2D one at 182 digits.

What these numbers are:
- Numerical (products over primes up to 10^8), not certified. The direct counts agree within about 3%, which is all a count of 2,500 to 6,400 primes can show.
- A different category from the published quadratic record. One research agent found no existing record list for these families, so there is nothing published to compare against and nothing to claim a record over.
- Not a faster primality test. A richness of 12.8 means the formula's values are as likely to be prime as random numbers already cleared of every prime factor up to about 1,300. The formula gets you that without doing the divisions.

## Round 5 notes for next time
- Untested: a 6D shape that can dodge 3; forced-prime mode for 3D to 5D; certification of these values (needs class numbers of cubic, quartic and quintic fields, which PARI can do for small conductors only).

## Round 6: a 6D shape, the speed tool, and the prime walk (written 2026-12-01, before running)

### Test 8: a 6D shape built by intersecting two shapes

The standard 6D formula is stuck on the prime 3. A different way to get six dimensions is to combine a 2D shape and a 3D shape: take the quadratic n² + n + A and the Shanks cubic with parameter a, and form the degree-6 formula whose roots are every (quadratic root) + (cubic root). Number theory says a prime divides a value of this formula only when it hits **both** patterns at once, so the formula dodges a prime whenever either shape does: about 5 times in 6. It has two parameters instead of one.

**8A. Is that true?** PASS if, for 5 parameter pairs and every prime below 2,000, the number of roots of the 6D formula equals (roots of the quadratic) × (roots of the cubic), with no exceptions.

**8B. Does it beat 5D at the same search size?** Search 10^7 pairs (a from 1 to 3,162, odd A from 1 to 6,323), score by pattern, count real primes among the first 30,000 values for the 10 best.
PASS if the best measured richness is above 5D's 11.48.
Prediction: pass narrowly, at about 11.7.

### Test 9: which method actually finds primes fastest?

A tool, `primetool.py`, that produces primes of a requested size by several methods. Every method uses the same primality test, and the clock includes all of a method's own overheads.

Methods:
- **Random**: random odd numbers.
- **Standard sieve**: a block of consecutive odd numbers with multiples of small primes struck out first (the textbook method). The sieve depth is tuned per size and the best one reported.
- **Formula**: the values of a prime-rich formula, tested directly with no sieving.
- **Formula + sieve**: the formula's values with multiples of further small primes struck out first.

Formulas: our found ones at their natural sizes (2D at 19, 69 and 182 digits, 3D, 4D, 5D), plus a 2D formula built on the spot for any requested size by forcing small primes (no GPU search).

Reported for each: primes per second, and primes per 1,000 full tests (which does not depend on the programming language or the PC).

**9A.** PASS if every formula beats Random by at least 4× in primes per second.
Prediction: pass.

**9B. The one that matters.** PASS if any formula method is at least 20% faster than the best Standard sieve at any size of 50 digits or more.
Prediction: fail. I expect Formula alone to lose to a deep sieve by up to 2× at large sizes, and Formula + sieve to tie with Standard. If this fails, richness is a property worth having for its own sake but not a faster way to find primes.

### Test 10: the prime walk

The user's idea: a line that moves through space and changes direction at every prime.

Rule tested: step forward once per whole number. At each prime, turn left if the prime leaves remainder 1 when divided by 4, right if it leaves remainder 3. Run to 10^8.

Controls: 200 walks with the same primes but each turn chosen by a coin flip.

**10A. Is the real walk different from chance?** Statistic: the largest imbalance between left and right turns reached at any point.
PASS if the real walk's value falls outside the middle 99% of the controls.
Prediction: pass, and in a particular direction: the real walk stays far more balanced than coin flips would. That is what the Riemann hypothesis (in its generalised form) says should happen.

**10B. Does it help find primes?** PASS if the next turn can be predicted better than chance from the walk so far: predict the direction that is behind, check on the held-back second half (5 × 10^7 to 10^8), and beat 50% by more than 3 standard errors.
Prediction: fail, or a real but useless effect far below 1%.

### Round 6 results (2026-12-01)

**Test 8, the combined 6D shape (`sixd.py`)**
- **8A: FAIL as written.** In 1,506 of 1,515 cases the 6D formula's root count equals quadratic roots × cubic roots. In the other 9 it has 5 roots where the product says 6, because two of the six sums happen to coincide. My "no exceptions" was too strong. The part the idea rests on did hold in all 1,515 cases: the 6D formula dodges a prime exactly when either of its two shapes does.
- **8B: PASS, narrowly.** Best measured richness 11.57 (a = 1,929, A = 587, values of about 27 digits) against 5D's 11.48. I predicted about 11.7.

So the ladder does keep climbing at 6D once the shape can dodge 3, but the step is small (+0.09), as expected.

**Test 9, the speed tool (`primetool.py bench`)**

Primes per second, one CPU core, Python, same primality test for every method. Standard sieve is the best of four depths (it was always the deepest, 1,000,000).

| Formula | Digits | Formula alone | Formula + sieve | Standard sieve | Random |
|---|---|---|---|---|---|
| 2D, 19-digit | 19 | 27,372 | 65,337 | 68,627 | 5,240 |
| 3D cubic | 26 | 17,413 | 25,879 | 34,261 | 2,961 |
| 4D quartic | 51 | 2,867 | 3,852 | 5,823 | 463 |
| 5D quintic | 67 | 1,284 | 1,813 | 2,468 | 188 |
| 2D, 69-digit | 69 | 1,168 | 2,503 | 2,429 | 197 |
| 2D, 100-digit, built on the spot | 100 | 318 | 748 | 689 | 42 |
| 2D, 182-digit | 182 | 45 | 95 | 96 | 6 |
| 2D, 200-digit, built on the spot | 200 | 33 | 79 | 72 | 4 |
| 2D, 300-digit, built on the spot | 300 | 8 | 16 | 16 | 1 |

All 6,026 sampled primes were confirmed by PARI's BPSW test.

- **9A: PASS.** Every formula alone is 5.2 to 7.8 times faster than random numbers.
- **9B: FAIL, as predicted.** The best formula method reached 1.10 times the standard sieve (200 digits), and across the 2D cases formula + sieve ranged from 0.95 to 1.10. That is a tie within measuring noise. Formula alone runs at about half the standard sieve's rate.
- The 3D to 5D formulas with a sieve reached only 0.66 to 0.76, but that is my tool's limit, not theirs: their sieve only went to 20,000 while the standard one went to 1,000,000.

Why: what decides speed is how rich the candidates are when they reach the full test. A formula alone delivers richness 11 to 12.6. A sieve to 1,000,000 delivers 24.6 from plain consecutive numbers. Sieving a formula's values as deeply gets it to the same 24.6, no further. Richness and sieving are the same resource reached two ways.

Correction made during the run: the first benchmark showed formula + sieve no better than formula alone. The sieve was being lined up against the wrong values (a bug in my code). Fixed and re-run; the table above is the corrected run. Counts at 300 digits are small (about 100 to 220 primes per method), so those figures are good to about 10%.

**Test 10, the prime walk (`primewalk.py`, 5,761,454 primes below 10^8)**
- **10A: PASS.** The largest left/right imbalance the real walk ever reaches is 1,012. Coin-flip walks reach between 1,208 and 6,884 (middle 99%, median 2,745). The primes are far more evenly balanced than chance. The walk also sits on the "right turn" side for essentially its whole length, a known effect called Chebyshev's bias.
- **10B: FAIL, as predicted.** Betting on the side that is behind was right 49.996% of the time over 2,760,321 held-back primes.

So the walk shows a real pattern, and it is the one the Riemann hypothesis describes: primes are spread between the two kinds as evenly as they possibly could be. That evenness is the opposite of a shortcut. It means there is no lopsidedness to exploit.

## Round 7: prime constellations (written 2026-12-01, before running)

A constellation (prime k-tuplet) is the tightest possible cluster of k primes. Example, k = 6: n, n+4, n+6, n+10, n+12, n+16 all prime. Every one of the k numbers has to dodge every small prime at once, so each prime knocks out up to k residue classes instead of one, and the benefit of sieving multiplies k times over.

Method: the same two-sided GPU engine, with a new pattern table (n is allowed mod p only if none of the k numbers is divisible by p). Survivors get a second GPU sieve with further primes, then the CPU tests each cluster member in turn and stops at the first failure.

Current records (pzktupel.de, updated 28 November 2026): the largest known clusters of 14, 15 and 16 primes have 50, 40 and 35 digits (found 2013, 2017, 2016).

**11A. Is it correct?**
PASS if on a small case the GPU pipeline finds exactly the same sextuplets as testing every candidate one by one, and every cluster reported in the timed runs has all its members confirmed prime by PARI's proof routine.

**11B. Is it faster than a CPU sieve?**
Target: sextuplets of about 31 digits. Baseline: a standard wheel sieve in numpy with the same six-way pattern, on the same number of CPU processes, with the same test.
PASS if the GPU pipeline finds at least 10 times as many sextuplets per second.
Prediction: pass, at 20 to 40 times. In this first version the CPU test step will be the bottleneck, not the GPU. Caveat stated in advance: the baseline is my own numpy code; the best existing CPU programs would be faster than it.

**11C. Is a record within reach?**
Not pass/fail yet. From the measured speed, estimate how long a 14-, 15- or 16-prime cluster one digit longer than the record would take. If it is hours rather than years, propose a record attempt as its own run.

### Round 7 results, first version (2026-12-01)

- **11A: PASS.** On the small case the GPU pipeline found 131 sextuplets and one-by-one testing found the same 131. In the timed run PARI proved all 6 members prime for 400 of 400 clusters checked.
- **11B: FAIL.** Sextuplets of 31 digits: GPU pipeline 50.3 per second (3,127 in 62 s), best CPU sieve 10.43 per second. That is 5 times, and I required 10 and predicted 20 to 40. My estimate of the GPU side was right (I expected about 50 per second). My estimate of the CPU baseline was wrong: the plain numpy sieve was about four times faster than I assumed.

Why only 5 times: the GPU handled 2 × 10^7 pairings per second, a fraction of a percent of what it can do, because it had to wait for the CPU to test 240,000 candidates a second. The sieve is not the bottleneck any more. The primality test is.

### Test 12: put the primality test on the GPU too (written before running)

New tool: our own big-number Fermat test as a GPU kernel (numbers up to 256 bits, Montgomery arithmetic on 32-bit pieces), so candidates never leave the graphics card until a whole cluster has passed.

**12A. Is the GPU test correct?** PASS if its verdict equals Python's on every one of 20,000 candidates at each of three sizes (31, 36 and 51 digits), and the full pipeline again matches one-by-one testing exactly on the small case.

**12B. Is it now at least 10 times faster than the CPU sieve?** Same target and baseline as 11B.
Prediction: pass, at about 30 times (around 300 sextuplets per second).

### Test 12 results (2026-12-01)

- **12A: PASS.** The GPU Fermat test agreed with Python on 20,000 of 20,000 candidates at each of 31 digits (128-bit arithmetic), 37 digits (128-bit) and 51 digits (192-bit). The pipeline with the test on the GPU found the same 131 sextuplets as one-by-one testing.
- **12B: PASS.** 126,793 sextuplets of 31 digits in 60 seconds: 2,112 per second, against 10.43 per second for the best CPU sieve. That is about 200 times, and 42 times the first version. I predicted about 30 times, so this prediction was too low. The GPU tested 22 million candidates a second. PARI proved all 6 members prime for 400 of 400 clusters checked.

| Sextuplets of 31 digits | Per second |
|---|---|
| CPU sieve (numpy, 10 processes, best depth) | 10.4 |
| GPU sieve, CPU test (first version) | 50.3 |
| GPU sieve, GPU test | 2,112 |

The baseline caveat stands: it is my own numpy sieve, and a tuned CPU program would be faster than it, perhaps by 10 to 50 times. Even so the gap is large.

**11C. Is a record within reach?** Measured for 90 seconds each, one digit past each record, with the predicted chance per candidate (the same prediction was within 12% of the measured sextuplet rate):

| Cluster | Record | Target | Candidates tested per second | Chance per candidate | Expected wait for one |
|---|---|---|---|---|---|
| 16 primes | 35 digits (2016) | 37 digits | 1.64 million | 9.0 × 10^-13 | about 8 days |
| 15 primes | 40 digits (2017) | 41 digits | 2.50 million | 1.06 × 10^-12 | about 4.4 days |
| 14 primes | 50 digits (2013) | 51 digits | 3.96 million | 2.73 × 10^-13 | about 11 days |

So days of continuous GPU time, not hours and not years. None was found in the 90-second probes, as expected. The pipeline is tuned for sextuplets and has not been tuned for long clusters, so these waits can probably be cut. A record would also need a proof of primality for every member (PARI does that in a moment at these sizes) and acceptance by the site's maintainer.

## Round 8: the 2D speed champion on the GPU (written 2026-12-01, before running)

The speed benchmark (test 9) used one CPU core and Python. Round 7 showed the primality test is where the time goes, and gave us a GPU test. This round moves the champion, 2D formula + sieve, onto the GPU: `gpu_factory.py`.

How it works: build n² + n + A for the requested size so it dodges the small primes by construction. The GPU strikes out values hit by further primes, then runs our Fermat test on the survivors. The GPU test is extended from 256 bits to 1,024 bits so it reaches 300-digit numbers.

**13A. Is it correct?** PASS if the GPU test's verdict equals Python's on every one of 20,000 candidates at 100 digits and at 300 digits, and every one of 300 sampled primes at each size passes PARI's BPSW test.

**13B. Is it faster?** Sizes 19, 31, 69, 100, 182 and 300 digits. Baseline: the champion as measured in test 9 (one CPU core).
PASS if the GPU version produces at least 10 times as many primes per second at every size.
Prediction: pass. About 100 times at small sizes, falling to roughly 30 to 60 times at 300 digits, because the cost of the GPU test grows with the square of the number's length.

Stated in advance: this is a hardware gain, not a mathematical one. It makes the same method run on a faster machine. Against all 12 CPU threads the gain would be roughly 8 times smaller.

### Round 8 results (2026-12-01)

- **13A: PASS.** GPU verdicts equal Python's on 20,000 of 20,000 candidates at 100 digits (352-bit arithmetic) and at 300 digits (1,024-bit). All 300 sampled primes at each size pass PARI's BPSW test, and sieved and unsieved runs find the same primes.
- **13B: PASS, by far more than predicted.**

| Digits | GPU primes per second | GPU tests per second | Sieve depth chosen | One-core CPU champion | Times faster |
|---|---|---|---|---|---|
| 19 | 131,278,121 | 466 million | 1,000 | 64,256 | 2,043 |
| 31 | 66,239,567 | 372 million | 1,000 | 22,306 | 2,970 |
| 69 | 5,934,487 | 57 million | 10,000 | 2,569 | 2,310 |
| 100 | 1,782,117 | 25 million | 10,000 | 725 | 2,457 |
| 182 | 190,404 | 3.9 million | 100,000 | 95 | 1,994 |
| 300 | 24,433 | 823,000 | 100,000 | 17 | 1,400 |

All 1,800 sampled primes (300 per size) pass PARI's BPSW test. The hit rate is what theory says it should be: at 300 digits 2.97% of tested candidates were prime, and a sieve to 100,000 predicts 2.97%.

I predicted about 100 times at small sizes and 30 to 60 times at 300 digits. The real figures are 20 to 40 times higher than that. Two reasons: the GPU test is faster than I estimated (823,000 tests a second on 1,024-bit numbers), and the baseline is slower than a good CPU program would be.

**How much of this is the baseline being slow?** The CPU champion runs in Python on one core. I timed the same test in optimised C (PARI) on one core: it is 4.5, 5.9 and 3.8 times faster than Python at 31, 100 and 300 digits. A well-written program on all 12 CPU threads would therefore be roughly 30 to 50 times faster than our baseline. Against that, the GPU version is still about 45 to 80 times faster. That last figure is an estimate from two measurements, not a direct race.

What this is: the same method on faster hardware, plus a tool we wrote ourselves. It is not a mathematical shortcut. Each prime still needs a full test; the graphics card runs hundreds of thousands to hundreds of millions of them a second.

## Round 9: 5D (and 3D, 4D) on the GPU for speed (written 2026-12-01, before running)

In the CPU benchmark the 5D formula managed 1,813 primes a second with a shallow sieve, 0.73 of the standard sieve. This round gives the 3D, 4D and 5D formulas the same GPU treatment 2D got in round 8: the GPU works out each formula value as a big number, strikes out values hit by small primes, and runs our Fermat test.

Formulas: the best found in round 5 (3D a = 7,719,478,819,646,615; 4D t = 122,090,569,277,057; 5D a = 288,811,946,178,199).

**14A. Is it correct?** PASS if, for each of the three formulas, the GPU's verdict equals Python's for n = 1 to 20,000, a sieved batch finds the same primes as an unsieved one, and 300 sampled primes pass PARI's BPSW test.

**14B. Is 5D greatly faster than before?** PASS if 5D on the GPU produces at least 100 times its CPU rate of 1,813 primes a second.
Prediction: pass, at roughly 2,000 to 3,000 times.

**14C. Does 5D beat 2D on the GPU at the same size of prime?** PASS if 5D's primes per second is at least equal to the 2D GPU champion's at the same number of digits.
Prediction: close to a tie, and I lean towards a narrow loss. 5D starts richer, which helps when the sieve is shallow, but its numbers need slightly wider arithmetic and working out a degree-5 value costs more than a degree-2 one.

### Round 9 results (2026-12-01)

- **14A: PASS.** For 3D, 4D and 5D the GPU's verdict equals Python's on 20,000 of 20,000 values each (128-, 224- and 288-bit arithmetic), a sieved batch finds the same primes as an unsieved one, and 300 of 300 sampled primes per formula pass PARI's BPSW test.
- **14B: PASS.** 5D on the GPU: 4,412,726 primes a second, 2,434 times its CPU rate of 1,813.
- **14C: FAIL, as I leaned.** At the same size (75 digits) 2D on the GPU makes 5,072,906 primes a second, so 5D runs at 0.87 of 2D.

| Formula | Size of primes | GPU primes per second | GPU tests per second | Its own CPU version | Times faster | Against 2D on the GPU, same size |
|---|---|---|---|---|---|---|
| 3D cubic | 35 digits | 53,523,577 | 324 million | 25,879 | 2,068 | 1.00 (tie) |
| 4D quartic | 60 digits | 9,782,191 | 80 million | 3,852 | 2,539 | 1.13 (4D ahead) |
| 5D quintic | 75 digits | 4,412,726 | 46 million | 1,813 | 2,434 | 0.87 (2D ahead) |

Notes:
- The CPU figures were measured in test 9 on somewhat smaller values (26, 51 and 67 digits), because the GPU gets through so many values that the formula's numbers grow as it runs. That makes the "times faster" column slightly conservative.
- 4D is the only higher dimension that beats 2D for speed, by 13%. Its formula starts richer than a 2D one built on the spot and only one prime in four needs checking in its sieve. 5D loses because its values need wider arithmetic and take longer to work out.
- The same baseline caveat as round 8 applies: the CPU versions are one core of Python.
- A formula's values grow as n grows, so a 3D, 4D or 5D formula cannot hold one exact size the way a 2D formula built on the spot can. For "give me primes of exactly this size", 2D remains the practical choice.

## Round 10: a formula of our own, the woven formula (written 2026-12-01, before running)

The user asked for a formula we invent ourselves, not one of the named families from the literature (Shanks, Washington, Lehmer, Gras), tested cheaply first.

**The idea.** Round 6 showed that a formula built from two shapes dodges a prime whenever either shape does. Push that as far as it goes, using only the simplest shape there is, n² + n + A:

- Take several of them, with constants A1, A2, A3, ...
- Weave them into one formula whose roots are every sum (root of the first) + m2·(root of the second) + m3·(root of the third) + ... The m's are small whole-number multipliers. Two shapes give a degree-4 formula, three give degree 8, four give degree 16.
- A prime can only divide a value if it hits every one of the woven shapes at once. With three shapes that is about 1 prime in 8.

**The search method, which is the new part.** The constants are chosen one at a time, each to cover the gaps the earlier ones left: A2 is picked to dodge exactly the primes A1 fails on, A3 to dodge the primes both miss, and so on. Each step is a small search over one constant (10 million candidates, CPU only), scored with exact root counts.

I worked this out here from first principles. Combining number systems this way is textbook algebra, and I cannot rule out that someone has published prime-rich formulas built like this, so "our own" means built by us, not proven new.

Why it might beat what we have: every extra shape adds a free constant to tune, and the constants stay small, so the numbers the formula produces should be much smaller than those of the 4D and 5D families at the same richness.

**15A. Does the scoring hold up?** PASS if, for the best woven formula of each size, measured richness (real primes among the first 30,000 values) is within 5% of the score.

**15B. Two shapes (4D).** Search: A1 from a short list of good single constants, A2 over 10 million candidates.
PASS if measured richness beats 10.34, the best published-family 4D formula at the same search size.
Prediction: pass, around 10.5 to 11, with much smaller numbers (under 20 digits against 30).

**15C. Three shapes (8D).** One more search of 10 million.
PASS if it is richer than every formula we have whose numbers are the same size or smaller.
Prediction: pass, at about 12.5, with numbers of roughly 30 to 36 digits. Our richest formula of that size or smaller is 3D at 11.85.

**15D. Stretch.** Does a woven formula found on the CPU with tens of millions of candidates beat 12.80, the richest formula we have (5D, found by the GPU from 18 trillion pairings)?
Prediction: a coin flip with three shapes; likely with four, though four shapes make much bigger numbers.

Rule for this round: no big runs. If two shapes fail 15B, stop and say so.

### Round 10 results (2026-12-01, CPU only: `woven.py`, `woven2.py`)

Figures below are the tightened ones: score from exact root counts for every prime below 10^6, and real primes counted among the first 300,000 values.

| Woven shapes | Degree | Constants (multipliers) | Score | Measured richness | Numbers in the first 30,000 | Dodges every prime below | Candidates searched |
|---|---|---|---|---|---|---|---|
| 2 | 4 | 247757, 9928954 (1, 1) | 11.315 | 11.341 | 14 to 18 digits | 367 | 90 million |
| 3 | 8 | 247757, 9928954, 1350 (1, 1, 2) | 12.306 | 12.280 | 28 to 36 digits | 347 | 150 million |
| 3, re-tuned | 8 | 247757, 8869960, 9355837 (1, 1, 2) | 12.508 | 12.480 | 30 to 36 digits | 1,051 | 210 million |
| 4 | 16 | 247757, 9928954, 1350, 669 (1, 1, 2, 6) | 13.317 | 13.277 | 56 to 72 digits | 353 | 180 million |

The two-shape formula written out: n⁴ + 4n³ + 20,353,427n² + 40,706,846n + 93,725,595,706,231. Of its first 300,000 values, 73,695 are prime.

- **15A: PASS.** Score and measured richness agree within 0.3% for every row.
- **15B: PASS.** Two shapes: 11.34, against 10.34 for the best published-family 4D formula at comparable effort, and with numbers of 14 to 18 digits against 30.
- **15C: PASS.** Three shapes, re-tuned: 12.48 with numbers of 30 to 36 digits. Our richest formula of that size or smaller was 3D at 11.85.
- **15D: as predicted.** Three shapes do not beat 12.80. Four shapes do: 13.28, with numbers of 56 to 72 digits, about the size of the 5D champion's (58 to 67 digits, 12.80).

Against what we had, at the same or smaller size of number:

| Size of numbers | Before | Woven formula |
|---|---|---|
| under 20 digits | 2D certified, 10.88 (19 digits; GPU, 135 trillion pairings) | 11.34 (14 to 18 digits; CPU, 90 million) |
| 30 to 50 digits | 4D, 12.26 (43 to 52 digits; GPU, 7.6 trillion pairings) | 12.48 (30 to 36 digits; CPU, 210 million) |
| 55 to 75 digits | 5D, 12.80 (58 to 67 digits; GPU, 18 trillion pairings) | 13.28 (56 to 72 digits; CPU, 180 million) |

Re-tuning (holding the other constants fixed and searching one again) improved three shapes from 12.28 to 12.48 and found nothing better for two shapes.

**Speed on the GPU (`gpu_factory.py bench-woven`).** The woven formulas are not faster than 2D at the same size of prime: 0.71 for two shapes (36 digits), 0.92 for three (68 digits), 0.53 for four (122 digits). The GPU's verdict matched Python on 20,000 of 20,000 values for each and all sampled primes passed BPSW. So this is a richness result, not a speed result: once a sieve is used, extra richness adds nothing, and higher-degree values cost more to work out.

Limits of the claim:
- Numerical, not certified. Certifying these would need class numbers of degree-4, 8 and 16 number systems.
- "Our own" means built here from first principles. Weaving number systems together is textbook algebra, and I have not searched the literature for prime-rich formulas built this way, so I cannot say it is new.
- It is a different category from the published quadratic record. For what it is worth, the two-shape score of 11.315 happens to equal that record (5.65726 on the paper's scale, 11.315 on this one), reached with 15-digit numbers instead of 72-digit ones.
- The constants were searched on the CPU only. The GPU engine has not been pointed at this yet.

## Round 11 (written 2026-12-01, before running)

### Test 16: GPU search for the woven constants

Round 10 searched each woven constant over 10 million candidates on the CPU. This points the two-sided GPU engine at the same job: fix the earlier constants, and let the GPU search the last one over a range millions of times larger, with exact root-count tables as before.

- Two shapes: A1 = 247,757 fixed, GPU searches A2.
- Three shapes: A1 = 247,757 and A2 = 9,928,954 fixed, GPU searches A3.

**16A.** PASS if the GPU run's best formula has measured richness (real primes in 300,000 values) within 1% of its score.
**16B.** PASS if each GPU-searched formula is richer than the CPU-searched one with the same number of shapes (11.34 and 12.48).
Prediction: pass, at roughly 12.2 for two shapes and 13.3 for three. Stated in advance: the bigger constants make bigger numbers, so the fair comparison is against other formulas of the same size, and I expect the gain at equal size to be small.

### Test 17: the user's "imaginary mirror" idea

The idea as given: an imaginary mirror method, where the result is fed back into the number and reflected onto a mirror at the angle set as pi.

What I make of it, piece by piece:
- **Imaginary**: work with numbers of the form a + b·i, where i is the square root of −1.
- **Mirror**: every such number has a mirror image, a − b·i. Dividing a number by its mirror image gives a point on a circle.
- **Fed back into the number**: take that point and square it, then square the result, again and again. Each squaring doubles its angle round the circle.
- **The angle set as pi**: pi is half a turn, the point exactly opposite the start (the number −1).

Put together: for a number N of the special shape k·2^m − 1, start from a point on the circle, feed it back into itself the right number of times, and see whether it lands exactly at the half-turn mark. Number theory says: if it does, N is a prime, **with certainty**. If N is prime, it always does.

This is not new mathematics. It is the test (Lucas, Lehmer, Riesel) that has verified the largest primes ever found, including every Mersenne record. The user arrived at its picture without knowing it. What is ours is building it on the GPU and racing it.

Why it could beat the 2D speed champion: numbers shaped k·2^m − 1 are mostly a long run of 1s in binary, which makes the arithmetic much cheaper (about a third to a half of the multiplications), and each test costs about the same number of steps as the Fermat test we use now. And its primes come out proven, where the champion's are only "probable".

**17A. Is it correct?** PASS if the GPU mirror test's verdict equals PARI's primality proof on every one of 20,000 candidates at each of three sizes, in both directions (no prime missed, no composite passed).

**17B. Is it faster than the 2D champion?** Same sizes as round 8 where the proof applies (69, 100, 182 and 300 digits). Compare primes per second against 2D on the GPU.
PASS if the mirror method produces more primes per second at every one of those sizes.
Prediction: pass at 100 digits and above, by 1.5 to 3 times. Uncertain at 69 digits.

Limits stated in advance: it only makes primes of the shape k·2^m − 1, not arbitrary ones; and part of any gain is better arithmetic that the 2D method could also borrow in part.

### Round 11 results (2026-12-01)

**Test 16, GPU search for the woven constants (`gpu_woven.py`)**

| Shapes | Constants | Score | Measured richness | Numbers | Dodges every prime below | GPU sieve |
|---|---|---|---|---|---|---|
| 2 | 247757, 25753675366636 | 12.274 | 12.279 | 27 digits | 643 | 33 s, 6.0 × 10^11 pairings |
| 3 | 247757, 9928954, 25953312847774 | 13.968 | 13.927 | 57 digits | 1,789 | 9 s, 1.2 × 10^12 pairings |
| 3 | 247757, 9928954, 859932617259 | 13.834 | 13.822 | 51 digits | 1,747 | same run |

- **16A: PASS.** Score and measured richness agree within 0.3%.
- **16B: PASS.** 12.28 against the CPU's 11.34 for two shapes, 13.93 against 12.48 for three.
- As stated in advance, the bigger constants make bigger numbers. At equal size the gain is real but modest: three shapes by GPU give 13.93 at 57 digits, where four shapes by CPU gave 13.28 at 56 to 72 digits and 5D gave 12.80 at 58 to 67.
- The runs were small (about a trillion pairings each). The search stopped there because the next step up would have exceeded the budget I set, not because it ran out of road.

**13.93 is now our richest formula.** It is numerical, not certified.

**Test 17, the imaginary mirror method (`gpu_mirror.py`)**

- **17A: PASS.** At three sizes (61, 92 and 292 digits), 20,000 candidates each: the GPU mirror test passed every one of the 517 true primes (each proved by PARI) and no composite. It also matched a plain-Python version of the same test on 9,000 candidates. About 1 candidate in 2,000 had no usable starting point among the twelve I allow and is skipped.
- **17B: FAIL.** It is not faster than 2D at every size:

| Digits | Mirror: proven primes per second | 2D on the GPU: probable primes per second | Mirror / 2D |
|---|---|---|---|
| 70 | 2,965,998 | 5,587,186 | 0.53 |
| 101 | 1,509,622 | 1,486,209 | 1.02 |
| 183 | 262,486 | 154,416 | 1.70 |
| 301 | 24,906 | 25,052 | 0.99 |

I predicted 1.5 to 3 times from 100 digits up. It is faster only at 183 digits and level at 101 and 301.

What the numbers say:
- Per test the mirror method is quicker than 2D from 100 digits up (at 183 digits, 6.7 million tests a second against 3.2 million). It loses that lead in the sieve: numbers of the shape k·2^m − 1 dodge no primes for free, and my GPU sieve for them is the simple kind.
- Its primes are **proven**. 2D's are "probable" (they pass one Fermat test). At equal speed that is a real advantage.
- Two things I have not done would each speed it up: forcing k to dodge small primes the way the 2D formula does, and using the squaring shortcut in the multiply.

Things that went wrong on the way, all fixed before the figures above:
1. My first GPU version was 5 times slower than 2D at 69 digits. Array positions were being worked out while running; fixing them at compile time helped.
2. It was still 4 to 5 times slower above 150 digits. Each GPU thread was using about twice the working memory of the 2D test. Rewriting the multiply to reduce as it goes halved the memory and made it 9 times faster at 183 digits.
3. The race crashed at 100 digits. The cause was NVIDIA's runtime compiler crashing on the 2D finder's source at exactly one number size (11 pieces of 32 bits), after I had added the 3D to 5D code in round 9. It crashes at no other size from 4 to 34. The 2D finder now uses 12 pieces for those numbers, which is why its 101-digit figure here (1.49 million) is lower than round 8's 1.78 million at 100 digits.

## Round 12: a faster shape, the roof formula (written 2026-12-01, before running)

The user asked for a better shape than Euler's and a faster formula.

**Where speed can come from.** Every benchmark so far says the same thing: after sieving, all formulas deliver candidates that are equally likely to be prime. So a faster formula cannot come from richness. It has to make each primality test cheaper. A test is a few hundred to a thousand big multiplications, each followed by a "reduce" step, and for an ordinary number the reduce step costs as much as the multiplication.

**The idea.** Put the formula's values just under a power of two:

    N(n) = 2^b − (n² + n + A)

In binary such a number is a long run of 1s with a small disturbance at the bottom. For numbers like that the reduce step almost disappears: instead of a full row of multiplications per piece, it needs two. I also use the squaring shortcut (each cross product worked out once instead of twice). Together that should cut the multiplications per test to roughly a quarter to a half.

It is still a formula in n, and A is still chosen so the values dodge the small primes (here every prime up to 47, the most that fits, since A must stay small). The sieve works as for 2D.

Honest label: numbers just below a power of two are well known in cryptography for exactly this cheap arithmetic. Putting a prime-dodging formula there and running it on a GPU is our combination; I am not claiming the ingredients are new, and I have not searched for prior work on the combination.

**18A. Is it correct?** PASS if the GPU's verdict equals Python's (a base-3 Fermat test) on every one of 20,000 candidates at each of three sizes, and 300 sampled primes at each benchmark size pass PARI's BPSW test.

**18B. Is it faster than the 2D champion?** Sizes 78, 106, 184 and 309 digits (the roof formula's sizes come in steps). Compare primes per second with 2D on the GPU at the same number of digits.
PASS if the roof formula is at least 1.5 times faster at every size from 106 digits up.
Prediction: pass. About 1.5 times at 106 digits, 2 to 3 times at 184 and 309. Uncertain at 78.

After the mirror result I am less sure of my speed predictions than I was: twice now the GPU has punished code that looked cheaper on paper.

### Round 12 results (2026-12-01, `gpu_under.py`)

- **18A: PASS.** GPU verdicts equal Python's on 20,000 of 20,000 candidates at 78, 116 and 309 digits; sieved and unsieved runs find the same primes; all 2,400 sampled primes in the race (roof and 2D together) pass PARI's BPSW test.
- **18B: FAIL as written, by a hair.** I required at least 1.5 times at every size from 100 digits up. At 184 digits it is 1.46.

| Digits | Roof formula: primes per second | 2D on the GPU: primes per second | Roof / 2D | Tests per second, roof against 2D |
|---|---|---|---|---|
| 78 | 7,898,704 | 3,830,125 | 2.06 | 112 million against 42 million |
| 106 | 2,909,426 | 1,365,197 | 2.13 | 43 million against 20 million |
| 184 | 229,843 | 157,373 | 1.46 | 4.7 million against 3.2 million |
| 309 | 34,703 | 22,768 | 1.52 | 1.2 million against 0.8 million |

So the roof formula is faster than the 2D champion at every size tested, by 1.5 to 2.1 times, and is the new speed champion. It missed my own bar at one size.

How it got there (three versions):
1. First version: 2.1 times faster at 78 and 106 digits, but 0.39 and 0.44 at 184 and 309. Same failure as the mirror test: working out the whole product and then reducing it is slow on the GPU for large numbers.
2. Multiplying one row at a time and folding the overflow immediately: 1.26 and 1.30 at the large sizes.
3. Stopping each carry as soon as it dies out: 1.46 and 1.52. I stopped here so as not to keep tuning until the test passed.

What it is and is not:
- The gain is cheaper arithmetic from the shape of the numbers, as intended. Both methods use one Fermat test per candidate (base 3 for roof, base 2 for 2D) and both produce "probable" primes.
- The roof formula's primes all sit just below a power of two, and its sizes come in steps of about 9.6 digits (32 bits). 2D can be built for any exact size.
- Its formula dodges primes only up to 43 for free (A has to stay below 2^61), against several hundred for 2D. The sieve makes up the difference.
- Not done: the squaring shortcut at large sizes, and a deeper sieve. Both should add speed.
- Numbers just below a power of two are standard in cryptography. I have not searched for prior work on putting a prime-dodging formula there.

### Literature check on the woven formula (2026-12-01)

Two independent searches, reports in `research/04_woven_prior_art_direct.md` and `research/05_woven_theory_check.md`.

**Verdict from both: a natural construction that neither could find recorded anywhere.** That is weaker than "new": it rests on about 25 web searches and the papers that could be read, with MathOverflow, math.stackexchange and several books effectively unsearched.

Closest published work found:
- Rivin, "Some experiments on Bateman-Horn" (arXiv:1508.07821, 2015): same scale as ours. Best degree-4 value from random search: 6.199. Ours is 11.3 at degree 4.
- Aletheia-Zomlefer, Fukshansky & Garcia, survey (arXiv:1807.08899): one quadratic with a 200-digit constant, C about 10.99.
- Dress & Landreau (arXiv:1402.7312): degrees 3 to 6, aimed at runs of consecutive primes, no exact constants.
- OEIS: best listed cubic 7.12; no record list for degree 4.
- Fiori (2019): bounds on a closely related question, by a different method. Our first constant, 247,757, is in his table as a known extreme case.

Independent recomputation: the second researcher worked out both constants from class numbers, the method published records use: **11.312** for the two-shape formula and **13.962** for the three-shape one. Our figures (11.315 and 13.968 by product; 11.34 and 13.93 by counting primes) agree. The class-number figures are the ones to quote.

Things we had not stated clearly, from the second report:
- **Richness is fair for one question only**: how much likelier a value is to be prime than a random number of the same size. On that question a woven formula should beat a quadratic, and it does.
- **It is not fair for "how many primes does the formula give".** A degree-8 formula has only about ten million values of 57 digits; a quadratic has about 10^28 values at that size. The standard prime count divides richness by the degree: 13.96 ÷ 8 = 1.75 for the woven formula against 11.31 ÷ 2 = 5.66 for the record quadratic.
- Comparing the woven formula with the quadratic record crosses categories. Quadratics are limited by search effort, not by theory.
- Their assessment of its worth: enough for a short computational note, not a research paper. The parts of interest are the one-constant-at-a-time covering search and the explicit examples.

## Round 13: make our own formula the best there is (written 2026-12-01, before running)

The user's aim: a formula of our own that is better than anything that already exists.

Where that can be measured: the richest known formula of each degree. The published values found by two literature searches are 11.31 for degree 2 (Jacobson & Williams 2003), 7.12 for degree 3 (OEIS A331950) and 6.20 for degree 4 (Rivin 2015). Nothing was found for higher degrees. The woven formula already stands at 11.31 (degree 4) and 13.96 (degree 8), but from GPU searches of only about a trillion candidates.

**19A. Search the third constant a hundred times harder.**
PASS if the three-shape formula beats 13.96.
Prediction: pass, at about 14.3.

**19B. Let the GPU choose a fourth constant** (the best three-shape formula fixed, multiplier 2).
PASS if the four-shape formula beats both the three-shape record and the CPU's four-shape 13.28.
Prediction: pass, at about 15, with numbers of more than 100 digits.

**19C.** Score and measured richness (real primes in 300,000 values) agree within 1% for each.

### Round 13 results (2026-12-01, `gpu_woven.py`)

| Shapes (degree) | Last constant found by GPU | Score | Measured richness | Numbers | Dodges every prime below | Search |
|---|---|---|---|---|---|---|
| 3 (degree 8) | 20,077,299,627,544,233 | 14.163 | 14.221 | 68 digits | 1,439 | 4.2 × 10^14 pairings, 16.5 min |
| 4 (degree 16) | 10,225,837,932,040 | 15.758 | 15.799 | 111 digits | 4,507 | 8.3 × 10^11 pairings, 2.3 min of sieving after 8 min of table building |

- **19A: PASS.** Three shapes: 14.16, up from 13.96. I predicted about 14.3. A search 350 times larger bought 0.2, at the cost of numbers 11 digits longer.
- **19B: PASS.** Four shapes by GPU: 15.76, against 14.16 for three shapes and 13.28 for the CPU's four shapes. I predicted about 15 with numbers over 100 digits.
- **19C: PASS.** Score and measured richness agree within 0.7% in both.

At 111 digits, 18,646 of the four-shape formula's first 300,000 values are prime: about 1 in 16, where a random number of that size is prime about 1 time in 255.

Things that went wrong: my first attempt at a larger three-shape search ran the same size as before (the budget I gave fell just short of the next step). The first four-shape attempt overflowed a buffer, and the second spent 19 minutes building tables for primes up to 12,000 before I stopped it and halved the range.

**Our formulas against every published value the two literature searches found** (same scale throughout):

| Degree | Best published value found | Ours | How ours was found |
|---|---|---|---|
| 2 | 11.31 (Jacobson & Williams 2003; certified) | 11.68 at 69 digits, uncertified; 10.88 certified at 19 digits | Forced primes + GPU search |
| 3 | 7.12 (OEIS A331950) | 11.85 | Shanks family, GPU search |
| 4 | 6.20 (Rivin 2015, random search) | 12.28 woven; 11.31 confirmed by class numbers | Woven, two shapes |
| 5 | none found | 12.80 | Lehmer family, GPU search |
| 6 | none found | 11.57 | Quadratic woven with a cubic |
| 8 | none found | 14.16; 13.96 confirmed by class numbers | Woven, three shapes |
| 16 | none found | 15.76 | Woven, four shapes |

How to read this honestly:
- At degree 3 and above, ours are far ahead of anything found in print. But the published figures there were not attempts at a maximum (one is a random search, one is a list of smallest constants), so nobody seems to have tried hard. Being first to try is different from beating a field of competitors.
- At degree 2, where people did try hard for decades, we are ahead only numerically and only at larger sizes; the certified record is still theirs.
- Richness measures how likely one value is to be prime against a random number of its size. It is not speed, and higher-degree formulas give fewer values of any one size.

## Round 14: the Sieve of Eratosthenes on our own formulas (written 2026-12-01, before running)

The user asked to apply the sieve to our formulas and measure the difference.

Each kept formula is run on the GPU four ways: no sieve, then with every value that has a factor below 1,000, 10,000 or 100,000 struck out before the primality test. Formulas: the roof formula and the 2D formula at 97 digits, and the woven formula with two, three and four shapes. For reference, plain consecutive odd numbers with the same sieve (CPU, hit rate only).

Measured: primes per 1,000 tests, the richness of what reaches the test (that rate times the natural log of the number), and primes per second.

**20A.** PASS if, with the sieve at 100,000, every formula's richness at the test is within 10% of 20.5 (the value theory gives for any numbers sieved that deep), whatever it started at.
Prediction: pass.

**20B.** PASS if the sieve adds least to the richest formula: the gain from no sieve to 100,000 is smallest for four woven shapes and largest for plain numbers.
Prediction: pass.

**20C.** Report primes per second with and without the sieve. Prediction: the sieve helps every formula at these sizes, but by much less than the gain in hit rate suggests for the woven formulas, because their sieve has to check up to 16 positions per prime.

### Round 14 results (2026-12-01, `sieve_compare.py`)

Richness of what reaches the primality test:

| Formula | Size | No sieve | Sieve to 1,000 | Sieve to 10,000 | Sieve to 100,000 | Times more |
|---|---|---|---|---|---|---|
| Plain odd numbers | 97 digits | 1.90 | 11.77 | 16.72 | 19.22 | 10.1 |
| Roof formula | 97 digits | 7.18 | 12.59 | 16.49 | 20.63 | 2.9 |
| 2D formula | 97 digits | 10.33 | 12.40 | 16.51 | 20.65 | 2.0 |
| Woven, two shapes | about 35 digits | 11.77 | 12.91 | 16.78 | 21.29 | 1.8 |
| Woven, three shapes | 68 digits | 14.20 | 14.19 | 16.47 | 20.59 | 1.45 |
| Woven, four shapes | 116 digits | 15.83 | 15.83 | 16.61 | 20.64 | 1.3 |

- **20A: PASS.** Sieved to 100,000, every formula lands between 19.2 and 21.3, whatever it started at. Theory says 20.5.
- **20B: PASS.** The sieve adds least to the richest formula (1.3 times for four woven shapes) and most to plain numbers (10 times).
- A sieve to 1,000 does nothing at all for three or four woven shapes: they already dodge every prime below 1,439 and 4,507.

Primes per second (GPU), and which sieve depth was fastest:

| Formula | No sieve | Best | At sieve depth | Speed gain from sieving |
|---|---|---|---|---|
| Roof formula, 97 digits | 2,071,603 | 3,884,882 | 10,000 | 1.9 |
| 2D formula, 97 digits | 1,064,986 | 1,604,221 | 10,000 | 1.5 |
| Woven, two shapes, 35 digits | 35,994,349 | 35,994,349 | none | none |
| Woven, three shapes, 68 digits | 4,748,639 | 5,417,225 | 10,000 | 1.14 |
| Woven, four shapes, 116 digits | 432,506 | 502,603 | 100,000 | 1.16 |

- **20C, as predicted.** The sieve nearly doubles the roof formula's speed and helps 2D by half, but adds only 14 to 16% to the woven formulas and nothing to the two-shape one. A deeper sieve is not always faster: for roof and 2D, 100,000 is slower than 10,000, because my GPU sieve checks each candidate against each prime.

What this shows: the sieve and a rich formula do the same job. A rich formula has done part of the sieving in advance, for free. Whichever route is taken, the candidates end up equally likely to be prime.

## Round 15 (written 2026-12-01, before running)

### Test 21: confirm the newest woven values by class numbers

Method (`certify_woven.py`): the woven formula's richness equals the product of 1/L(1, χ) over the quadratic characters of its number system (3 of them for two shapes, 7 for three, 15 for four), times a correction product that converges quickly. Each L(1, χ) comes from a class number (and a regulator when the discriminant is positive), computed by PARI assuming GRH. The correction uses exact root counts for every prime below 10^6.

**21A.** PASS if the method reproduces the two values already confirmed by an independent researcher: 11.312 (two shapes) and 13.962 (three shapes, 57 digits), to 3 decimal places.
**21B.** PASS if the class-number values for the 68-digit three-shape formula and the four-shape formula are within 0.5% of their product scores (14.163 and 15.758).
Prediction: both pass. The four-shape one involves discriminants of about 40 digits, some of them positive, which may be slow or fail to finish; if so I will say so.

### Test 22: the roof formula at 1,000 digits

**22A.** PASS if the GPU's verdict equals Python's on 2,000 candidates of 1,002 digits, and every prime in a sample of 50 is proved prime by PARI.
**22B.** Report primes per second at 1,002 digits. Prediction: 200 to 500.
**22C.** Try the squaring shortcut for large sizes. PASS if it makes the roof formula at least 15% faster at 309 digits with verdicts unchanged. Prediction: unsure; the last two "cheaper on paper" changes were slower on the GPU at first.

### Round 15 results (2026-12-01)

**Test 21, woven values by class numbers (`certify_woven.py`, about 20 seconds in all)**

| Formula | Fields used | Richness from class numbers | Product to 10^6 | Earlier independent value |
|---|---|---|---|---|
| Two shapes, 14 to 18 digits | 3 | 11.3120 | 11.3149 | 11.312 |
| Three shapes, 57 digits | 7 | 13.9620 | 13.9679 | 13.962 |
| Three shapes, 68 digits | 7 | 14.1473 | 14.1627 | none |
| Four shapes, 111 digits | 15 | 15.7698 | 15.7580 | none |

- **21A: PASS.** 11.3120 and 13.9620, against 11.312 and 13.962.
- **21B: PASS.** 14.1473 is 0.11% below its product score and 15.7698 is 0.08% above its own. I had expected the four-shape case to be slow; the largest discriminant has 39 digits and is positive, and PARI finished all 15 fields in 14 seconds.
- Done afterwards, outside the test as written: the 27-digit two-shape formula (second constant 25,753,675,366,636) gives 12.2687 from class numbers (product 12.2735). So every woven value we quote is now confirmed this way. The two runners-up of each GPU search were also checked and are lower than the formulas reported: 15.7401 and 15.7176 for four shapes (one of them had measured higher by counting primes, 15.84, which shows how much noise a count of 18,000 primes carries), and 14.1092 and 14.1177 for three.
- The class-number values are the ones to quote: 11.31, 12.27, 13.96, 14.15 and 15.77. Every class number and regulator is in `results/certify_woven.json`. They assume GRH, as PARI's routine does.

**Test 22, the roof formula at 1,002 digits (`gpu_under.py titanic`)**

- **22A: PASS.** At 1,002 digits (3,328 bits) the GPU's verdict equals Python's on 2,000 of 2,000 candidates. Only 1 of those 2,000 was prime, which is a weak check of the "prime" side, so I added a second check that was not in the test as written: 3,000 candidates already sieved to 100,000, of which 23 were prime. All 3,000 agree. PARI then **proved** 50 of 50 sampled primes (16 minutes on 10 processor threads, about 100 seconds each on one), and all 50 pass BPSW.
- **22B: 252 primes a second** (24,000 tests a second, sieve to 1,000,000). I predicted 200 to 500. The first run gave only 30 a second, and the reason turned out to be 22C.
- **22C: FAIL as written, and the most useful result of the round.** The pass mark was 15% faster at 309 digits. There the squaring shortcut is slower (0.72). But the picture changes completely with size:

| Digits | Row method, tests per second | Squaring shortcut, tests per second | Shortcut / row |
|---|---|---|---|
| 184 | 5,822,658 | 3,264,518 | 0.56 |
| 309 | 1,213,839 | 876,061 | 0.72 |
| 617 | 114,223 | 112,886 | 0.99 |
| 771 | 49,130 | 57,929 | 1.18 |
| 1,002 | 7,950 | 23,793 | 2.99 |

  All verdicts were unchanged (500 checked against Python at every size, no mismatches). The row method falls away above about 600 digits and the shortcut takes over. `gpu_under.py` now picks by size: row method below 72 pieces (about 690 digits), shortcut above, and it sends the card bigger batches at those sizes (up to 0.75 seconds a launch instead of 0.3). In the first run the launches were capped at 1,024 candidates, which was far too few for numbers this long and made the gap look even bigger (5.9 times).

What went wrong on the way: the first 1,002-digit run sat for minutes without printing anything, because a "batch" sized for 300-digit numbers was millions of 1,002-digit tests. Batches are now sized from how long the last one took. And my prediction for 22C was "unsure", which was right for the wrong reason: I expected the shortcut either to help at 309 digits or not at all.

The largest prime from this run: 2^3328 − 48,018,522,323,314,757 (1,002 digits), proved prime by PARI. All 50 proved primes are listed in `results/gpu_under_titanic.json`.

## Round 16 (written 2026-12-01, before running)

### Test 23: first step towards big primes

Up to now every squaring has been done the schoolbook way, where the work grows with the square of the number's length. Record-size primes use FFT multiplication, where it grows only a little faster than the length itself. The question for this round is where the changeover point is **on this graphics card**, because that decides how the next programs should be built.

Two things are built and measured at 2,004, 5,010 and 10,019 digits:
- the roof formula's existing program, simply compiled for those sizes;
- a new FFT squaring for roof numbers (`gpu_fft.py`): many candidates at once, each squaring one transform forward and one back on the GPU (double precision, 16-bit pieces), then the same "fold" as before.

**23A. Correct at these sizes?** PASS if the roof program's verdict equals Python's on 200 sieved candidates at each of the three sizes, and the FFT squaring gives exactly Python's answer for 200 random numbers at each size.

**23B. How fast is the existing program?** Report tests per second and primes per second at each size (sieve to 1,000,000).
Prediction: if the cost of a test grows with the cube of the size from the 24,000 tests a second measured at 1,002 digits, that gives 3,000, 190 and 24. I expect less than that: about 2,000, 100 and 8.

**23C. Is FFT squaring faster yet?** Compare the time for one squaring per candidate, both ways, at each size.
PASS if the FFT version is faster at 10,019 digits.
Prediction: fail. Consumer graphics cards are weak at the double-precision arithmetic FFT needs, and on processors the changeover is at tens of thousands of digits. I expect FFT to lose at all three sizes and the changeover to lie somewhere between 20,000 and 100,000 digits. If so, the next step for big primes is an in-between method (Karatsuba) or whole-number transforms, not this FFT.

**23D. Stretch, not pass/fail.** Find one probable prime of 10,019 digits with our own formula and program, and check it with PARI's BPSW test. At these sizes we cannot prove it.

### Test 24: a new idea, the proven roof

Our fast primes are only "probable". The mirror method gave proven primes but was the classical test and was dropped. The idea here is to change the roof formula's shape slightly so that every prime it finds is **proven** by the test itself, at no extra cost.

The shape: N(n) = 2^b − n·2^a + 1, with a = b/2.
- Still just under a power of two, so the arithmetic stays cheap: 2^b can be replaced by n·2^a − 1, which is a shift, one small multiplication and a subtraction.
- N − 1 is divisible by 2^a, and 2^a is bigger than what is left. For numbers like that a theorem of Proth (1878) applies: if 3 raised to the power (N−1)/2 leaves remainder −1 on division by N, then N is prime, with certainty. We only use values of n that make N leave remainder 2 on division by 3, and for those the converse also holds: every prime passes.
- The cost is the same as the probable-prime test we run now: one long chain of squarings.

Honest label: Proth's theorem is classical and is used by large public prime searches; numbers with a few binary digits set (Solinas primes) are standard in cryptography. Using them together, as a formula in n run on a graphics card, is our combination. I have not searched for earlier work on it. The formula is linear in n, so it dodges no primes by itself; the sieve does all of that work.

**24A. Correct?** PASS if the GPU's verdict equals Python's (the same Proth test) on 20,000 candidates at each of three sizes, and every one of 300 sampled primes at each benchmark size is proved prime by PARI's independent routine.

**24B. Are proven primes as fast as probable ones?** Sizes 78, 106, 184 and 309 digits. Compare proven primes per second with the roof formula's probable primes per second on the same card.
PASS if the proven roof reaches at least 0.8 of the roof formula's rate at every size.
Prediction: pass, at 0.8 to 1.0. Less sure at 78 digits, where the fold is a bigger share of the work.

For reference, the mirror method's proven primes ran at 0.38, 0.52, 1.14 and 0.72 of the roof formula's rate at about those sizes.

### Round 16 results (2026-12-01)

**Test 23, first step towards big primes (`gpu_big.py`)**

At these sizes one whole test cannot be done in a single GPU launch (it would run for minutes, and Windows stops launches that long), so the test is now run in slices: each launch does a few dozen squarings for every candidate and leaves the numbers in the card's memory.

| Digits | Candidates tested | Time | Tests per second | Probable primes found | First 200 verdicts against Python | GPU "prime" verdicts confirmed by Python |
|---|---|---|---|---|---|---|
| 2,004 | 16,384 | 6 s | 2,534 | 83 | 200 of 200 agree (none of them prime) | 40 of 40 |
| 5,010 | 8,192 | 83 s | 98.8 | 10 | 200 of 200 agree (1 prime) | 10 of 10 |
| 10,019 | 4,096 | 474 s | 8.6 | 3 | 200 of 200 agree (none of them prime) | 3 of 3 |

| Digits | FFT squaring: exact against Python | Microseconds per squaring per candidate, FFT | The same, schoolbook | FFT speed as a share of schoolbook |
|---|---|---|---|---|
| 2,004 | 200 of 200 | 2.23 | 0.059 | 0.03 |
| 5,010 | 200 of 200 | 5.40 | 0.61 | 0.11 |
| 10,019 | 200 of 200 | 11.26 | 3.48 | 0.31 |

- **23A: PASS.** Verdicts agree with Python at all three sizes, every GPU "prime" checked was confirmed by Python, and the FFT squaring is exact (also after 23 squarings in a row; the largest rounding error seen was 0.0001, where 0.5 would be a failure).
- **23B.** 2,534, 98.8 and 8.6 tests a second. My guess written beforehand was about 2,000, 100 and 8, and plain cube-law growth would have given 3,000, 190 and 24. With a sieve to 1,000,000 that is about 13 probable primes a second at 2,004 digits, one every 8 seconds at 5,010 and one every two and a half minutes or so at 10,019.
- **23C: FAIL, as predicted.** FFT squaring is slower at every size: 0.03, 0.11 and 0.31 of the schoolbook speed. The gap closes by a factor of about 2.8 each time the size doubles, which puts the changeover for this prototype at roughly 20,000 to 25,000 digits. I had said somewhere between 20,000 and 100,000. A properly fused kernel would move it lower, but not below 10,000.
- **23D.** Three probable primes of 10,019 digits, the largest numbers the project has produced:
  - 2^33280 − 51,781,096,440,058,839
  - 2^33280 − 51,781,096,504,039,683
  - 2^33280 − 51,781,096,592,584,733

  Each passed our test on the GPU and the same test in Python. The first also passes PARI's BPSW test. They are not proven, and proving numbers this long is out of reach here.

What this settles for the next step: FFT is not the tool for the 10,000-digit range on this card. The schoolbook squaring still wins there, but its cost is now growing faster than the cube of the size (5.7 times per doubling between 5,010 and 10,019 digits, where 4 would be the plain square law per squaring). The sensible next moves are a middle method (Karatsuba), a much deeper sieve (each test now costs a tenth of a second, so sieving to a billion would pay), and only then an FFT built as a single kernel for 20,000 digits and beyond.

Something I got badly wrong: I allowed about a minute for Python to double-check 200 verdicts at 10,019 digits. One such check takes 85 seconds in Python, so the 200 took 28 minutes. PARI does the same check many times faster and is used for the extra check below.

**Extra check, added after the run (`check_big.py`).** The comparison with Python covered only 200 verdicts at each size, and hardly any of those were primes, so a program that sometimes missed a prime could have passed. I therefore re-tested, on the processor with PARI, all 8,192 candidates of the 5,010-digit run and the first 1,024 of the 10,019-digit run. At 5,010 digits PARI found 10 primes, the same 10 the GPU had reported: none missed, none extra. Among the 1,024 at 10,019 digits there were no primes, and the GPU had reported none. (The 5,010-digit run gave 10 primes where about 17 were expected. That turned out to be chance, not a fault.)

**Test 24, the proven roof (`gpu_proven.py`)**

- **24A: PASS.** The GPU's verdict equals Python's on 20,000 of 20,000 candidates at 78, 116 and 309 digits, and on a further 5,000 at each size with n close to its upper limit (added when I widened n, see below). Sieved and unsieved runs find the same primes. PARI's own proof routine confirmed 300 of 300 sampled primes at each of the four benchmark sizes: 1,200 in all, none failed.
- **24B: FAIL.** I required 0.8 of the roof formula's rate at every size and predicted 0.8 to 1.0.

| Digits | Proven roof: proven primes per second | Roof formula: probable primes per second | Proven / roof | Tests per second, proven against roof | Sieve depth chosen, proven and roof |
|---|---|---|---|---|---|
| 78 | 4,546,172 | 7,775,610 | 0.58 | 65.3 million against 110.0 million | 1,000 and 1,000 |
| 106 | 1,386,331 | 2,876,266 | 0.48 | 27.4 million against 42.7 million | 1,000 and 10,000 |
| 184 | 186,977 | 215,479 | 0.87 | 4.79 million against 4.43 million | 10,000 and 100,000 |
| 309 | 23,572 | 34,362 | 0.69 | 0.81 million against 1.19 million | 100,000 and 100,000 |

So the idea works and is correct: every prime this formula finds is proven by the test that finds it. But in this first version the proof is not free. It costs between 13% and 52% of the speed.

Against the other way we have of making proven primes, the mirror method (round 11: 2,965,998, 1,509,622, 262,486 and 24,906 a second at 70, 101, 183 and 301 digits), the proven roof is 1.5 times faster at the smallest size and 0.9, 0.7 and 0.95 of its rate at the others. So it is not a clear improvement on that either.

What explains the gap, as far as I can tell without more tuning:
- At 78 and 106 digits the roof formula uses a different squaring routine (whole product, then fold), which is the faster one for short numbers. The proven roof only has the row-at-a-time routine.
- Its fold does a little more work: a four-piece addition half-way up the number and a subtraction at the bottom, where the roof formula does one addition at the bottom.
- At 184 digits the proven roof actually runs more tests a second than the roof formula; it lost there because the short tuning run picked a shallower sieve for it.

I stopped here so as not to tune until the test passed. One thing went wrong on the way: the first version allowed n only up to 2^32, and at 78 digits the card used up every candidate in a few seconds. n now goes up to 2^63.

Where it leaves the idea: correct, ours as a combination, but not kept as a champion. It would be worth a second look only if we want proven primes badly enough to give the short-number squaring routine and the sieve tuning another pass.

## Round 17 (written 2026-12-01, before running)

Two improvements for bigger numbers, both picked from what round 16 measured.

### Test 25: a much deeper sieve

Our GPU sieve checks every candidate against every small prime, so its work grows with (candidates × primes) and it stops paying at about 100,000 to 1,000,000. The classical sieve works the other way round: each prime walks along the list and strikes out only its own multiples, so a prime near a billion costs almost nothing, because it hardly ever lands in the block being sieved.

New program `gpu_deep.py`, for the roof formula:
- all primes up to a billion (about 51 million of them), made once and kept;
- a GPU routine that works out, for every one of those primes, the two values of n at which it divides the formula;
- a GPU routine in which each prime strikes out its own hits in a block of 16 million values of n.

Theory says candidates sieved to a billion are prime 36.9 times as often as random numbers, against 20.5 for 100,000 and 24.6 for a million.

**25A. Is it correct?** PASS if all of: (i) with the depth set to 100,000 it leaves exactly the same candidates as the present sieve on a million values of n; (ii) for 2,000 primes chosen at random the two values of n it computes really are divisible by that prime, and for 2,000 primes it says never divide, Python agrees; (iii) on the same stretch of n at 309 digits, the run sieved to a billion finds exactly the same primes as the run sieved to 100,000 (a sieve must never throw away a prime).

**25B. Is it faster?** Primes per second for the roof formula with the deep sieve (best depth) against the present program (best depth), at 309 and 1,002 digits.
PASS if it is at least 1.3 times faster at both sizes.
Prediction: pass. About 1.7 times at 309 digits and 1.45 times at 1,002. Also reported, without a pass mark: 78 and 184 digits, where the tests are so quick that the sieve itself may become the hold-up.

### Test 26: Karatsuba squaring

The schoolbook way of squaring a number in L pieces takes about L²/2 small multiplications. Karatsuba's trick splits the number into a top half and a bottom half and gets the answer from three half-size squarings instead of four half-size products, and the trick can be applied again to each half. Each level cuts the multiplications by a quarter at the price of some extra additions.

New program `gpu_kara.py`: the roof formula's test with Karatsuba on top of the present squaring, splitting until the pieces are below a threshold. The threshold is chosen by a short timing run at 5,010 digits and then left alone.

**26A. Is it correct?** PASS if its verdict equals the present program's on 2,000 sieved candidates at 2,004 digits and on 1,000 at 5,010 digits, and PARI confirms every "prime" verdict among them.

**26B. Is it faster?** Tests per second against the present program at 2,004, 5,010 and 10,019 digits.
PASS if it is at least 1.3 times faster at both 5,010 and 10,019 digits.
Prediction: about level at 2,004, 1.5 times at 5,010, 2 times at 10,019. My GPU speed predictions have been wrong about half the time, in both directions, so this is a weak forecast.

**26C. Both together, not pass/fail.** Report the rate of 10,019-digit probable primes with the deep sieve and the faster squaring, against round 16's one every 158 seconds.

### Round 17 results (2026-12-01)

**Test 25, the deep sieve (`gpu_deep.py`)**

The list of all 50,847,533 odd primes up to a billion is made once and kept in `results/primes_to_1000000000.npy`. For each new constant A the GPU works out where each of those primes divides the formula; 25,424,464 of them, half as expected, divide some value.

- **25A: PASS.** (i) Set to a depth of 100,000 it leaves exactly the same 378,563 candidates out of 1,048,576 as the old sieve. (ii) 2,000 pairs of computed positions were all correct, and all 2,000 primes it said never divide were confirmed by Python. (iii) At 309 digits over the same 1,048,576 values of n, the run sieved to a billion and the run sieved to 100,000 found exactly the same 10,917 primes.
- **25B: PASS.**

| Digits | Old sieve: primes per second (best depth) | Deep sieve: primes per second (best depth) | Times faster | Primes per 1,000 tests, old | Primes per 1,000 tests, deep |
|---|---|---|---|---|---|
| 78 | 7,733,645 (to 1,000) | 14,905,791 (to 100,000,000) | 1.93 | 70.7 | 184.9 |
| 184 | 219,844 (to 100,000) | 499,629 (to 1,000,000,000) | 2.27 | 48.7 | 87.6 |
| 309 | 33,871 (to 100,000) | 60,584 (to 1,000,000,000) | 1.79 | 29.0 | 52.0 |
| 1,002 | 224 (to 1,000,000) | 296 (to 100,000,000) | 1.32 | 10.4 | 13.8 |

  I predicted 1.7 times at 309 digits and 1.45 at 1,002; the results are 1.79 and 1.32. The surprise is at the small sizes, where I thought the sieve would become the hold-up: it is nearly twice as fast at 78 digits and 2.3 times at 184. The roof formula now makes about 15 million primes a second at 78 digits, 500,000 at 184 and 60,600 at 309.
- At 1,002 digits the short tuning run chose a depth of 100 million, not a billion. With only a few hundred primes a second a three-second trial is too noisy to choose well, so 1.32 is probably an underestimate: a billion should give about 16 primes per 1,000 tests where 100 million gave 13.8.

Why it works where the old sieve did not: the old one asked "does any of these primes divide this candidate?" for every candidate, so doubling the primes doubled the work. The new one lets each prime visit only its own multiples. A prime near a billion lands in a block of 16 million values about once in thirty blocks.

**Test 26, Karatsuba squaring (`gpu_kara.py`)**

The short timing run at 5,010 digits (2,048 candidates) gave 2.19, 2.31 and 1.84 times the present speed when the splitting stops at pieces of 65, 130 and 260 limbs. The threshold was set to 130 and left alone. At 10,019 digits that means three levels of splitting.

| Digits | Candidates | Present squaring, tests per second | Karatsuba, tests per second | Times faster | Verdicts that differ | PARI on the first candidates |
|---|---|---|---|---|---|---|
| 2,004 | 16,384 | 2,459.8 | 3,395.4 | 1.38 | 0 | 0 mismatches in 2,000 (8 primes) |
| 5,010 | 8,192 | 95.7 | 258.0 | 2.70 | 0 | 0 mismatches in 1,000 (1 primes) |
| 10,019 | 4,096 | 8.8 | 27.5 | 3.14 | 0 | not run at this size |

- **26A: PASS.** Not one verdict differs from the present program's, on 28,672 candidates in all, and PARI agrees on all 3,000 it re-tested.
- **26B: PASS.** 2.70 times faster at 5,010 digits and 3.14 times at 10,019. I predicted 1.5 and 2, and "about level" at 2,004, where it is 1.38. So this forecast was too cautious at every size. The likely reason is the one round 16 pointed at: the present squaring was slowing down faster than it should above 5,000 digits (probably because each thread's working array had grown so large), and Karatsuba works on arrays an eighth of the size for most of its time.

**26C, both together (`gpu_kara.py find 1040 8`).** With the deep sieve (to a billion) and Karatsuba squaring, 4,096 candidates of 10,019 digits took 269 seconds and gave **9 probable primes, one every 30 seconds**. Round 16 managed one every 158 seconds, so the two changes together are worth about 5 times. PARI confirmed all 9 with its own test. Two of them are primes round 16 had already found, which is a useful cross-check: a different sieve and a different squaring routine arrive at the same numbers. This run used batches of 2,048, which do not fill the card (15 tests a second, against 27.5 with batches of 4,096), so there is more to come from simply using bigger batches.

The nine, each 2^33280 − c: c = 51781096440058839, 51781096504039683, 51781101128262317, 51781101169365249, 51781101561662627, 51781101576007527, 51781101723031149, 51781101784205987, 51781102117357529. They are probable primes, not proven.

Where this leaves the big-prime work: the roof formula at 10,000 digits is now about 5 times faster than a round ago. The same two tools should carry it to 20,000 or 30,000 digits. Beyond that, the round 16 measurement says FFT squaring starts to win, and it would need to be rebuilt as a single fast routine.

## Round 18 (written 2026-12-01, before running)

No new method this round. Two measurements a reader of the paper would ask for.

### Test 27: a fair race against the processor

Every "times faster than the CPU" figure so far used one core of Python as the baseline, and I estimated that against a well-written program on all 12 threads the graphics card would be 45 to 80 times faster. This test measures it.

The CPU side: GMP, the standard fast big-number library (through the `gmpy2` package, installed for this test), running the same base-3 test on all 12 processor threads. It is given, free of charge, the same deep-sieved candidates the graphics card tests, so the comparison is test against test and slightly favours the CPU. GMP does not use the special shape of the roof formula's numbers; that is part of what is being measured.

Sizes: 78, 309, 1,002 and 5,010 digits. The GPU side is the roof formula as it now stands (Karatsuba at 5,010 digits).

**27A.** PASS if GMP and the GPU give the same verdict on every candidate tested by both.
**27B.** Report GPU tests per second ÷ CPU tests per second at each size.
PASS if the GPU is at least 20 times faster at 309 digits.
Prediction: pass, at about 50 times at 309 digits; more at 78 digits, less at 5,010 (perhaps 10 to 20 times), because GMP switches to cleverer multiplication for long numbers and our program has only just started to.

### Repeat timings (a measurement, not a test)

Each headline speed was measured once. Here each is run five times: the roof formula with the deep sieve at 78, 309 and 1,002 digits (10 seconds a run), and Karatsuba at 5,010 digits (2,048 candidates a run). Reported: the average, the lowest and the highest. Expectation: the spread is under 5% except at 1,002 digits, where few primes are found in 10 seconds and the count itself is noisy.

### Round 18 results (2026-12-01)

**Test 27, the fair race (`cpu_race.py race`).** Installed for it: `gmpy2` 2.3.2 (GMP 6.3.0).

| Digits | GPU, tests per second | GMP on 12 processes, tests per second | GPU is this many times faster | Verdicts that differ |
|---|---|---|---|---|
| 78 | 109,638,704 | 321,499.8 | 341.0 | 0 of 3,000,000 (624,406 primes) |
| 309 | 1,262,664 | 11,028.4 | 114.5 | 0 of 120,000 (6,244 primes) |
| 1,002 | 24,173 | 406.2 | 59.5 | 0 of 8,000 (120 primes) |
| 5,010 | 178 | 6.8 | 26.3 | 0 of 240 (1 primes) |

- **27A: PASS.** GMP and the graphics card agree on every one of 3,128,240 candidates, about 630,000 of them primes.
- **27B: PASS.** 114.5 times at 309 digits. I had estimated 45 to 80 and predicted "about 50", so the estimate I had been quoting was too low at small and medium sizes: 341 times at 78 digits. It falls to 60 at 1,002 digits and 26 at 5,010, as predicted in direction, because GMP changes to cleverer multiplication for long numbers.
- Fairness notes: GMP was handed the already-sieved candidates for free; GMP does not exploit the special shape of the roof formula's numbers (that is part of our advantage, not a handicap we imposed); one of the 12 processor threads was busy with the 69-digit certification during the race, which costs the CPU side a few percent.

**Repeat timings (`cpu_race.py repeat`), five runs each.**

| What | Digits | Average | Lowest | Highest | Spread |
|---|---|---|---|---|---|
| roof formula with deep sieve | 78 | 14,793,041.9 | 14,588,174.2 | 14,850,084.1 | 1.8% |
| roof formula with deep sieve | 309 | 63,292.2 | 63,218.9 | 63,468.7 | 0.4% |
| roof formula with deep sieve | 1,002 | 310.7 | 308.6 | 312.0 | 1.1% |
| Karatsuba squaring | 5,010 | 90.8 | 90.7 | 90.8 | 0.1% |

All four vary by less than 2% from run to run, including the 1,002-digit one I expected to be noisy. With the sieve depth fixed at a billion the 1,002-digit rate is 311 primes a second, not the 296 that round 17's tuning run settled on.

**Three literature checks (reports in `research/06`, `07`, `08`).**
- References: 22 checked against publisher and arXiv records. Five needed corrections (a title, three sets of page numbers, one article number), now made. Two could not be confirmed from a primary source (Cohen's 1998 preprint; the volume and page of Proth's 1878 note, where sources disagree).
- Earlier work on the roof formula: every ingredient is well documented, but nothing was found that combines a prime-dodging formula for the offset with GPU batch testing. The search was shallow (about nine queries), so this is "not found", not "new".
- The 69-digit formula: there is a standard way to pin down its richness without the stuck class-group calculation, a theorem of Bach (1995) used by the same authors who hold the record. The search found the form of the theorem but not its exact constants. If they are of the size they appear to be, the primes below 10^8 would already put our value between about 5.79 and 5.90, above the published 5.657, under the same hypothesis the published record rests on. Not claimed until the exact statement has been read.

## Round 19 (written 2026-12-01, before running)

### Test 28: a second way to pin down the 69-digit formula's richness

The class-number calculation for the 69-digit formula has run for more than eight hours without finishing. There is a standard alternative that needs no class group, used by the same authors who hold the published record: te Riele and Williams, "New computations concerning the Cohen–Lenstra heuristics", Experimental Mathematics 12 (2003), section 3, which sharpens a theorem of Bach (1995). I downloaded the paper (open access, CWI library) with the user's go-ahead and read the statement directly.

The statement. Assume the Extended Riemann Hypothesis. For a character χ modulo m (not the trivial one), let B(x) be the product of q/(q − χ(q)) over primes q below x, and take the weighted average of log B(T), log B(T+1), …, log B(2T−1) with weights proportional to (T+i)·log(T+i). Then that average differs from log L(1, χ) by less than A(T, m) = c(m)·G(T) + H(T), where c(m) = (2/3)(log m + 5/3) and G, H are explicit expressions given on page 105 of the paper. Since a formula's richness is a fixed, quickly computed number divided by L(1, χ), this turns the primes below 2T into a guaranteed interval for the richness.

What it gives and what it does not: an interval that is certain **if ERH is true**. The published records rest on the same hypothesis (their class numbers were verified under ERH). It is an interval, not an exact value: the class number would give all the digits.

New program `bach_bound.py`, using the primes below a billion already on disk (T = 500 million).

**28A. Is the method implemented correctly?** PASS if both: (i) my formula for A(T, m) reproduces the four values printed in the paper's Table 1 (3.5820, 0.6450, 0.2224, 0.7136) to four decimal places; (ii) for the four formulas whose richness we know exactly from class numbers (A = 41; 132,874,279,528,931; 3,399,714,628,553,118,047; and our 7,973,353,767,905,339,111), the interval contains the exact value.

**28B. Is the 69-digit formula above the published record?** PASS if the whole interval for our 69-digit formula lies above 5.65726388.
Prediction: pass. By my arithmetic the interval's half-width is about 0.17%, so it should come out near 5.832 to 5.852.

Also reported without a pass mark: the same interval for the 182-digit formula.

### Round 19 results (2026-12-01, `bach_bound.py`, 23 seconds)

The paper was downloaded from the CWI library (`downloads/`, not for redistribution) and the statement read from its pages 103 to 105. T = 500,000,000, using all 50,847,533 odd primes below a billion.

- **28A: PASS.** (i) My formula gives 3.5820, 0.6450, 0.2224 and 0.7136 for the four cases in the paper's Table 1, exactly as printed. (ii) For all four formulas whose richness we know exactly, the interval contains the exact value:

| A | Interval, low end | Interval, high end | Exact, from the class number | Inside? |
|---|---|---|---|---|
| 41 | 3.319486 | 3.320054 | 3.3197732 | yes |
| 132,874,279,528,931 | 5.085127 | 5.088950 | 5.0870883 | yes |
| 3,399,714,628,553,118,047 | 5.364526 | 5.369657 | 5.3670819 | yes |
| 7,973,353,767,905,339,111 | 5.438917 | 5.444212 | 5.4415815 | yes |

- **28B: PASS.** For our 69-digit formula the interval is **5.83247 to 5.85146** (half-width 0.163%; I predicted 5.832 to 5.852). The published record is 5.65726388. The whole interval is above it, by more than 3%.
- For the 182-digit formula: 6.26588 to 6.31945.
- The centre of each interval agrees with our ordinary product to five figures (5.84196 against 5.84197 for the 69-digit formula), so the numbers we have been quoting were right; what is new is the guarantee.

What this means, stated carefully:
- **If the Extended Riemann Hypothesis is true**, the formula n² + n + A with our 69-digit A has a higher richness than any formula of this kind with a published value that our searches found. On the doubled scale that is 11.66 to 11.70 against 11.31.
- The published record rests on the same hypothesis (its class number was verified under ERH). So this is a like-for-like statement, except that theirs is an exact value and ours is a range.
- It depends on a theorem whose proof is only sketched in the paper I read (it refers back to Bach 1995, which I have not read), on my copying of two long formulas from a scanned page (checked against the paper's own table), and on my program (checked against four exact values). Nobody independent has looked at it.
- The class-number calculation is still running (8.2 hours of processor time, still using a full core). It has been left running, as the user asked. If it finishes it will give the exact value, which must fall inside the interval above.

### A second, separate program for the same bound (written before running it)

So that anyone can check the 69-digit result without our GPU code, `verify_bach.gp` does the whole calculation in about forty lines of PARI/GP, sharing nothing with `bach_bound.py`. It uses a much smaller T (ten million, so it runs in about a minute on any computer), which makes the interval wider.

Expectation written beforehand: with T = 10,000,000 the half-width should be about 1.4%, giving an interval of roughly 5.76 to 5.93, still wholly above 5.65726388, and its centre should agree with the GPU program's 5.8420 to about four figures. If the two programs disagree, one of them is wrong and the result is withdrawn until that is resolved.

**Result.** The GP program reproduces the paper's four table values (3.5820, 0.6450, 0.2224, 0.7136). With T = 1,000,000 its intervals for A = 41 and for our 19-digit formula are 3.3102 to 3.3306 and 5.3536 to 5.5301, each containing the exact value. For the 69-digit formula with T = 10,000,000 it gives **5.7587 to 5.9271**, centre 5.8423, in 54 seconds for everything. That matches the expectation (5.76 to 5.93), agrees with the GPU program's centre of 5.8420 to four figures, and is wholly above 5.65726388. I ran it through the PARI library inside Python (the stand-alone `gp` program is not installed here), so the file has been tested as a set of functions, not as a script started from the command line.

At the user's request the paper now carries a section asking readers to check the work, saying exactly what to check and what answer would confirm or refute each claim; the same list is in `VERIFY.md` for the repository.

**MathOverflow check (asked for by the user after publication).** A partial search of MathOverflow found nothing that beats our values and nothing describing the woven or roof constructions. The largest values mentioned there are a cubic at about 6.9 and unspecified quadratics "higher than 9". It also confirmed two things our paper already says: the constant can be made as large as you like by letting the numbers grow, so records only mean something at a fixed size, and a rich formula is "hidden sieving". Details and limits in `research/09_mathoverflow_check.md`.

## Round 20 (written 2026-12-01, before running)

### Test 29: a proven prime of 10,000 digits

Our 10,019-digit primes are only "probable". The proven-roof formula of round 16, N = 2^b − 3m·2^a + 1, gives primes that are proven by Proth's theorem, but its program only reached 309 digits. This round gives it the three tools built since then: the test run in slices (round 16), the deep sieve (round 17) and Karatsuba squaring (round 17). New program: `gpu_proven_big.py`.

What "proven" will mean here. Proth's theorem says: if N = k·2^a + 1 with k smaller than 2^a, and 3 raised to the power (N−1)/2 leaves remainder N−1 on division by N, then N is prime. That one calculation is the whole proof, and anyone can repeat it. So for every prime the graphics card reports, the calculation is repeated on the processor by two unrelated programs (GMP and PARI), and the conditions of the theorem are checked with ordinary whole-number arithmetic. A prime counts as proven only if both agree. The graphics card finds it; the proof does not rest on our GPU code.

**29A. Is the new program correct?** PASS if its verdict equals the round 16 program's on 20,000 candidates at 309 digits, and equals PARI's on 2,000 sieved candidates at 2,004 digits.

**29B. A proven prime of 10,019 digits.** PASS if, within 30 minutes of GPU time, the program finds at least one number of 10,019 digits that passes, and GMP and PARI both confirm the Proth calculation for it.
Prediction: pass. The formula is prime about as often as the roof formula after the same sieve (about 1 candidate in 625), and I expect 15 to 25 tests a second, so roughly one prime every 25 to 40 seconds. The squaring is the same; the fold is a little heavier.

Also reported: tests per second against the roof formula's 27.5 at this size.

### Round 20 results (2026-12-01, `gpu_proven_big.py`)

- **29A: PASS.** The new program gives the same verdict as the round 16 program on all 20,000 candidates at 309 digits (97 primes) and on 4,000 more with n near its upper limit, and the same verdict as PARI on all 2,000 sieved candidates at 2,004 digits (9 primes).
- **29B: PASS, in 142 seconds.** One batch of 4,096 candidates of 10,019 digits gave four that pass on the graphics card:
  - 2^33280 − 11169·2^16640 + 1
  - 2^33280 − 46473·2^16640 + 1
  - 2^33280 − 129633·2^16640 + 1
  - 2^33280 − 146646·2^16640 + 1

  For each, the shape required by Proth's theorem was checked, and the calculation 3^((N−1)/2) = −1 was confirmed on the processor by GMP and again by PARI (7 seconds each). As a third check, PARI's own general primality prover (`isprime`, which uses a different criterion) was run on them and also says prime (about 28 seconds each). **These are proven primes of 10,019 digits, the largest proven primes the project has produced** (the previous largest proven were 1,002 digits).
- Speed: 28.7 tests a second, slightly faster than the roof formula's 27.5 at this size. I predicted 15 to 25. So at 10,000 digits the proof now costs nothing: one proven prime every 35 seconds, where the roof formula gives one probable prime every 30.
- Why this differs from round 16, where the proven roof was up to twice as slow: at this size nearly all the time goes into the squaring, which is identical in both, and the heavier fold no longer matters.

## Round 21 (written 2026-12-01, before running)

### Test 30: towards a proven prime of 100,000 digits

The user asked for a 100,000-digit prime. Sizing, before anything is run: at ten times the length each test needs ten times as many squarings and each squaring costs about 32 times as much with Karatsuba, so about 325 times the work, and primes are ten times rarer. From 28.7 tests a second at 10,019 digits that is about 0.09 tests a second and about 6,300 tests per prime: **roughly 20 hours of continuous GPU time for one prime, give or take a factor of two either way**, because finding a prime is luck. It is not a minutes job.

The present program cannot run at that size at all: each GPU thread keeps its working numbers in private memory, and at 100,000 digits that would need more memory than the card has. So the program is rebuilt to keep all working numbers in ordinary GPU memory, one block per candidate, and to save its state to disk every few minutes so that a crash or restart does not lose a day's work.

Sizes are chosen so the number of pieces is a power of two times a small number, which suits Karatsuba: 3,136 pieces (30,209 digits) and 10,496 pieces (101,108 digits).

**30A. Is the rebuilt program correct?** PASS if it gives the same verdict as PARI on 2,000 sieved candidates at 2,004 digits, and finds exactly the same four primes as round 20 among the same 4,096 candidates at 10,019 digits.

**30B. A proven prime of 30,209 digits.** PASS if one is found within 60 minutes of GPU time and confirmed by GMP and PARI as in test 29.
Prediction: pass, but this one depends on luck. I expect about 1.9 tests a second and one prime per 1,900 tests, so one every 17 minutes on average; the chance of none in an hour is a few percent.

**30C. Measure, do not guess, the 100,000-digit rate.** Run a few hundred squarings on a batch at 101,108 digits and report tests per second and the expected time per prime.
Prediction: 0.05 to 0.09 tests a second, so 20 to 35 hours per prime on average.

The long run itself is not started in this round. It needs the user's go-ahead, because it ties up the graphics card for a day or more.

### Round 21 results (2026-12-01, `gpu_proven_big.py`, rebuilt)

- **30A: PASS.** The rebuilt program agrees with the round 16 program on 20,000 candidates at 309 digits, with PARI on 2,000 sieved candidates at 2,004 digits, and finds exactly the same four primes as round 20 among the same 4,096 candidates at 10,019 digits.
- What it cost: moving the working numbers out of each thread's private memory made the program slower, and it took three attempts to get most of the speed back. Storing each candidate's numbers in one block gave 7.7 tests a second at 10,019 digits, against 28.7 before. Storing them the other way round (the same piece of every candidate side by side, which is how the card's private memory is laid out) gave 14.8. Doing the innermost squarings in private memory again, for pieces of at most 1,312 limbs, and only the top levels in shared memory, gave 23.3. So the rebuilt program is about 20% slower than round 20's at 10,019 digits, but it has no size limit other than the card's memory.
- **30C: measured.** At 101,108 digits:

| Candidates at once | Seconds per squaring step | Tests per second | One batch takes | Chance the batch holds a prime | Expected time per prime |
|---|---|---|---|---|---|
| 2,048 | 0.241 | 0.0253 | 22.5 hours | 28% | 69 hours |
| 4,096 | 0.277 | 0.0440 | 25.9 hours | 48% | 40 hours |

  I predicted 0.05 to 0.09 tests a second and 20 to 35 hours per prime. The measured 0.044 is just below that range, so the honest figure is **about 40 hours of continuous running per 100,000-digit prime on average**, and it is luck whether a given day-long batch contains one. A million digits is out of reach of this program altogether: the same arithmetic gives years.

- **30B: FAIL on the clock, though the primes were found.** I allowed 60 minutes. One batch of 4,096 candidates of 30,209 digits took 65.7 minutes (1.04 tests a second; I had predicted about 1.9) and contained two that passed. Both were then confirmed on the processor by GMP and PARI, about 85 seconds each:
  - 2^100352 - 126231*2^50176 + 1
  - 2^100352 - 135546*2^50176 + 1

  **These are proven primes of 30,209 digits, now the largest proven primes of the project.** The miss on time comes from my speed estimate, which was nearly twice too high: at this size the program is doing more of its work in the slower shared memory than I allowed for. That is what round 22 looks at.

## Round 22 (written 2026-12-01, before running)

### Test 31: tuning what we already have

No new method. The large-number program (`gpu_proven_big.py`) has four settings that were chosen once, at other sizes, and never revisited:
- how many candidates are tested at once (4,096);
- the size at which Karatsuba stops splitting and the plain squaring takes over (pieces of 130 limbs or fewer, chosen in round 17 at 5,010 digits);
- the size below which a piece is squared in each thread's private memory (1,312 limbs, set in round 21 without measuring alternatives);
- how many threads the card runs in one block (128).

Method: short timing runs (a minute each, no test is finished), first at 30,209 digits, changing one setting at a time from the present values, then the best combination; then the same at 101,108 digits, which is the size that matters. Results in `results/tune_proven.json`.

**31A.** PASS if, with the settings finally chosen, the program still agrees with PARI on 2,000 candidates at 2,004 digits and still finds the same four primes at 10,019 digits.

**31B.** PASS if the chosen settings give at least 1.3 times the present 0.044 tests a second at 101,108 digits.
Prediction: pass, at 1.3 to 1.8 times, nearly all of it from testing more candidates at once, since going from 2,048 to 4,096 raised the rate 1.74 times. I expect the other three settings to be worth 10% or less each.

One thing a bigger batch cannot fix, stated in advance: every candidate in a batch finishes at the same moment, so a bigger batch means a longer wait before anything comes out. What matters for a hunt is the expected wait for the first prime, which is the batch time divided by the chance that the batch contains a prime. That figure is reported for each batch size.

### Round 22 results (2026-12-01, `tune_proven.py`)

A lesson first. The first pass measured the settings one after another inside one run of the program, and at 101,108 digits it gave nonsense: the same settings came out at 0.049 and then 0.028 tests a second. A setting that needs a lot of private memory had left the card short of memory for everything measured after it. So every figure below comes from a second pass in which each setting was measured in a fresh run, for 90 seconds. Those repeat exactly (0.0442 twice, 0.0493 twice).

| Digits | Candidates at once | Karatsuba stops at | Private memory up to | Tests per second | Hours per batch | Chance the batch holds a prime | Expected hours per prime |
|---|---|---|---|---|---|---|---|
| 30,209 | 4,096 | 130 | 1,312 | 1.0306 | 1.1 | 89% | 0.5 |
| 30,209 | 4,096 | 196 | 1,568 | 1.2524 | 0.9 | 89% | 0.4 |
| 30,209 | 8,192 | 196 | 1,568 | 1.7384 | 1.3 | 99% | 0.3 |
| 30,209 | 16,384 | 196 | 1,568 | 1.6403 | 2.8 | 100% | 0.3 |
| 101,108 | 2,048 | 164 | 1,312 | 0.0273 | 20.9 | 28% | 64.3 |
| 101,108 | 4,096 | 130 | 1,312 | 0.0442 | 25.7 | 48% | 39.6 |
| 101,108 | 4,096 | 164 | 1,312 | 0.0493 | 23.1 | 48% | 35.6 |
| 101,108 | 4,096 | 328 | 1,312 | 0.0475 | 24.0 | 48% | 36.9 |
| 101,108 | 8,192 | 164 | 1,312 | 0.0747 | 30.4 | 73% | 23.4 |
| 101,108 | 12,288 | 164 | 1,312 | 0.0575 | 59.4 | 86% | 30.5 |
| 101,108 | 16,384 | 164 | 1,312 | 0.0643 | 70.8 | 93% | 27.3 |

(The piece sizes shown are the ones actually used: Karatsuba halves the number until a piece is at or below its threshold.)

What the measurements say:
- **Candidates at once** is the big one, as predicted: 8,192 is about 1.5 times faster than 4,096 at both sizes. More than that is slower at 101,108 digits (12,288 and 16,384 both fall back), so 8,192 is the peak, not just a step on the way up.
- **Where Karatsuba stops**: pieces of 164 to 196 limbs are about 11% better than the 82 to 98 the old threshold gave, and 328 is slightly worse again. The threshold is now 200.
- **Private memory**: pieces up to 1,568 limbs are 8% better than 784 at 30,209 digits. At 101,108 digits 1,312 beats 656, and 2,624 was far slower in the first pass. The threshold is now 1,600.
- **Threads per block**: 128 was already the best; 64 changed nothing and 256 was slower.

- **31A: PASS.** With the new settings the program agrees with the round 16 program on 20,000 candidates, with PARI on 2,000, and finds the same four primes at 10,019 digits.
- **31B: PASS.** 0.0747 tests a second at 101,108 digits against 0.0440 before: **1.70 times faster.** I predicted 1.3 to 1.8, nearly all from the batch size; in fact about 1.5 came from the batch and 1.1 from the Karatsuba threshold.

What it means for a 100,000-digit prime: the expected cost falls from about 40 hours to **about 23.5 hours per prime**. A batch of 8,192 takes 30.5 hours and has a 73% chance of containing at least one. At 30,209 digits the rate is 1.74 tests a second, so a batch of 8,192 takes about 80 minutes and is almost certain (99%) to contain a prime.

Also done this round: PARI's general prover was run on the two 30,209-digit primes of round 21 as a third check, and reports both prime.

## Round 23 (written 2026-12-01, before running)

Item 2 of the user's list: **a deeper sieve, to a trillion**, for the large proven-roof program (`gpu_proven_big.py`). New program: `gpu_trillion.py`. Nothing existing is replaced.

The idea in plain words. Before the expensive test, we throw out every candidate that a small prime divides. At present "small" means up to a billion. Every candidate thrown out saves a whole test, and at 100,000 digits a test costs about 13 seconds of the graphics card's time, so it is worth working much harder to throw candidates out. Going from a billion to a trillion should remove a further quarter of them (theory: the share left after sieving to y shrinks like 1/ln y, and ln 10^9 / ln 10^12 = 9/12).

How. There are 37.6 billion primes below a trillion, too many to store, so the program makes them in slices on the graphics card (an ordinary Sieve of Eratosthenes on each slice of 134 million numbers), and for each prime p works out the one value of m in every p at which p divides N(m) = 2^b - 3m*2^a + 1, namely m = (2^(b-a) + 2^(-a)) / 3 mod p. Nearly all primes miss our window of candidates; the few that hit strike a candidate out.

**32A. Are the primes right?** PASS if the number of primes the program makes between 10^9 and 10^10 is exactly 404,204,977, and between 10^9 and 10^12 exactly 37,557,064,484 (the known counts: 50,847,534 primes below 10^9, 455,052,511 below 10^10, 37,607,912,018 below 10^12).
Prediction: pass.

**32B. Is the striking position right?** PASS if, for 20,000 primes near each of 10^9, 10^11 and 10^12, and for number sizes of 33, 1,040 and 10,496 limbs, the position worked out on the graphics card equals the one worked out in Python, with no difference at all.
Prediction: pass.

**32C. Does it only throw out composites, and keep the primes?** PASS if, at 10,019 digits, every candidate struck out is exactly divisible by the prime recorded against it (checked with GMP on the full 10,019-digit number), and the four proven primes of round 20 and the two of round 21 are still there.
Prediction: pass.

**32D. Does it remove a quarter?** PASS if, of at least 50,000 candidates left by the sieve to a billion, the sieve to a trillion removes between 23% and 27%.
Prediction: 25.0%, and about 10% at 10^10 and 18% at 10^11 on the way.

**32E. Is it worth the time?** The sieve itself takes time. Count it honestly: expected hours per prime = (sieve time + time to test the batch) / (primes expected in the batch). PASS if at 101,108 digits, with the whole sieve time charged to a single batch of 8,192 candidates, this falls by at least 15% from round 22's 23.5 hours. The tests per second are unchanged by the sieve, so no 30-hour run is needed to measure this: only the sieve is run, to the end.
Prediction: pass. I expect the sieve to a trillion to take 15 to 40 minutes, giving about 18 hours per prime (24% better). At 30,209 digits I expect only a few percent if one batch pays for the whole sieve, and about 20% if the sieve is shared between ten batches (it costs the same however many candidates it covers). At 10,019 digits I expect it not to be worth it at all. I will report where it stops paying at each size.

**32F (added 2026-12-01 after the first speed measurement, before any full run).** The first timing surprised me: a slice of 134 million numbers takes about 35 thousandths of a second, so the whole pass to a trillion should take about 5 minutes, not the 15 to 40 I predicted above. That makes going ten times further affordable (about 45 minutes), so I am adding one test. **To ten trillion (10^13).** PASS if the number of primes made between 10^9 and 10^13 is exactly 346,014,689,305 (346,065,536,839 known below 10^13), every strike again checks out with GMP, and at 101,108 digits the hours per prime, with one batch paying for the whole sieve, come out lower than with the sieve stopped at a trillion.
Prediction: pass. The share removed should rise from 25.0% to 30.8% (1 - 9/13), and the hours per prime at 101,108 digits should fall by about another 5%. At 30,209 digits I expect ten trillion to be worse than one trillion when a single batch pays, and better when ten batches share it.

**32G (added 2026-12-01 while the pass to ten trillion was running, before any test on the new candidates).** An end-to-end check that the deeper sieve really gives more primes per test, not just fewer candidates. One batch of 4,096 candidates of 10,019 digits is tested, taken from the list the deeper sieve leaves. PASS if (a) every number that passes on the graphics card is confirmed by GMP and PARI as before, (b) the four primes of round 20 are among those found (they lie inside the range this batch covers), and (c) more than four are found.
Prediction: pass, with 9 or 10 primes where round 20's batch of the same size held 4 (expected 9.5 if the list is sieved to ten trillion, 8.7 if to one trillion; it is luck, give or take 3). Round 20's batch was itself on the unlucky side: 6.6 were expected.

### Round 23 results (2026-12-01, `gpu_trillion.py`)

All of test 32 passed, and the sieve turned out far cheaper than I predicted: the whole pass from a billion to a trillion took **about 4 minutes**, not 15 to 40. The time goes almost entirely on making the primes (225 seconds); working out where each of the 37.6 billion primes strikes took 8 seconds.

| Sieved to | Primes made | Known count | Seconds so far (one size) | Removed at 10,019 digits | at 30,209 | at 101,108 | Theory |
|---|---|---|---|---|---|---|---|
| 10^10 | 404,204,977 | 404,204,977 | 2 | 10.09% | 10.03% | 9.78% | 10.00% |
| 10^11 | 4,067,207,279 | 4,067,207,279 | 25 | 18.25% | 18.16% | 17.94% | 18.18% |
| 10^12 | 37,557,064,484 | 37,557,064,484 | 247 | 25.09% | 24.88% | 24.93% | 25.00% |

- **32A: PASS.** The number of primes made matches the known count exactly at every stage, all 37,557,064,484 of them between a billion and a trillion.
- **32B: PASS.** 180,000 striking positions (three sizes of number, primes near 10^9, 10^11 and 10^12) all equal Python's; 6,000 sampled "primes" are all prime according to PARI.
- **32C: PASS.** About 15,000 candidates were struck out at each size. For every one of them GMP confirms that the recorded prime divides the full number exactly (10,019, 30,209 and 101,108 digits). The four proven primes of round 20 and the two of round 21 are all still in the list.
- **32D: PASS.** 24.93% removed at 101,108 digits; theory says 25.00%.
- **32E: PASS.** Hours per prime, with the sieve's own time included and one batch paying for all of it:

| Digits | Sieve to 10^9 (before) | to 10^10 | to 10^11 | to 10^12 |
|---|---|---|---|---|
| 10,019 | 0.4 min | 0.4 min (1.10×) | 0.4 min (1.07×) | 0.8 min (0.56×) |
| 30,209 | 18.1 min | 16.3 min (1.11×) | 14.9 min (1.22×) | 14.3 min (1.26×) |
| 101,108 | 23.46 h | 21.17 h (1.11×) | 19.26 h (1.22×) | 17.65 h (1.33×) |

  At 101,108 digits the expected time per prime falls from 23.5 hours to **17.7 hours (1.33 times better)**. I predicted about 18. At 30,209 digits I predicted only a few percent for a single batch and was wrong in the good direction: 1.26 times, because the sieve is so much cheaper than I thought. At 10,019 digits the prediction held: a trillion is too deep (the four-minute sieve costs more than the tests it saves, 0.56 times), but stopping at ten billion gives 1.10 times.

- **32F: PASS.** The pass to ten trillion took 43 minutes for one size (45 minutes for the three sizes together). Primes made between 10^9 and 10^13: 346,014,689,305, exactly the known count. Removed: 30.74%, 30.63% and 30.79% at the three sizes (theory 30.77%). Every one of the 18,000-odd strikes at each size checked out with GMP, and the six known primes are still in the lists.

| Digits | Sieve to 10^12, one batch pays | Sieve to 10^13, one batch pays |
|---|---|---|
| 10,019 | 0.8 min (0.55×; shared by ten batches 1.17×) | 4.8 min (0.09×; shared by ten batches 0.59×) |
| 30,209 | 14.3 min (1.26×; shared by ten batches 1.32×) | 19.3 min (0.93×; shared by ten batches 1.37×) |
| 101,108 | 17.65 h (1.33×; shared by ten batches 1.33×) | 16.62 h (1.41×; shared by ten batches 1.44×) |

  At 101,108 digits the expected time per prime is now **16.6 hours** (it was 23.5 after round 22 and about 40 after round 21): 1.41 times better than the sieve to a billion, and 6% better than stopping at a trillion; I predicted about 5%. At 30,209 digits the prediction also held: ten trillion is worse than one trillion if a single batch has to pay for it, and better if ten batches share it.

  **Where it stops paying** (one batch paying for its own sieve): about 10^10 at 10,019 digits, about 10^12 at 30,209 digits, about 10^13 at 101,108 digits. Each ten times deeper costs ten times as long and removes a smaller slice, so there is no point going to 10^14 on this card unless many batches share it.

- **32G: PASS.** One batch of 4,096 candidates of 10,019 digits from the list sieved to ten trillion, tested in 174 seconds: **10 proven primes**, where round 20's batch of 4,096 held 4. All 10 confirmed by GMP and PARI; the four from round 20 are among them. I predicted 9 or 10. They are 2^33280 − n·2^16640 + 1 for n = 11169, 46473, 129633, 146646, 151959, 175284, 185514, 188625, 195123, 206886. The gain here is partly luck (round 20's batch was unlucky: 6.6 expected, 4 found; this one had 9.5 expected), which is why the fair measure is the share removed (32D), not this count.

What round 23 means in plain words: the same hours of testing now give about 1.3 to 1.4 times as many primes at the large sizes, for a few minutes (or, at 100,000 digits, three quarters of an hour) of extra sieving first. Nothing about the test itself changed. The lists of surviving candidates are kept in `results/sieved_1040.npz`, `sieved_3136.npz` and `sieved_10496.npz`, and `python gpu_trillion.py hunt NL` runs a hunt on them. The 100,000-digit run itself has still not been started.

What I got wrong: the cost. I expected 15 to 40 minutes to a trillion and it took 4. Working out where 37.6 billion primes strike takes the card only 8 seconds; nearly all the time is the plain Sieve of Eratosthenes that makes the primes. That part could be made faster still (a wheel, bit packing), which would move every break-even point deeper.

## Round 24 (written 2026-12-01, before running)

Item 1 of the user's list: **a transform ("FFT") multiplication written as one routine.** New program: `gpu_ntt.py`. Nothing existing is replaced unless it wins.

Background. Squaring a huge number is nearly all of the work in every test. The present method (Karatsuba) splits the number in halves again and again. The transform method instead treats the number as a wave, squares every frequency separately, and turns it back; for long enough numbers it needs far fewer steps. Round 16 tried this with NVIDIA's ready-made floating-point transform and it was slow (0.03 to 0.31 of the plain method up to 10,019 digits), because it was stitched together from many separate calls and used decimals that have to be rounded.

What is different this time. Round 23 showed that this graphics card does exact 64-bit modular multiplications astonishingly fast (37.6 billion primes, about 40 multiplications each, in 8 seconds). So the new routine uses the exact whole-number version of the transform (a "number-theoretic transform" modulo the prime 2^64 - 2^32 + 1): no decimals, no rounding, and the whole squaring for one candidate happens inside one routine. To keep memory traffic down it does four transform stages at a time on sixteen values held in registers.

**33A. Is it exact?** PASS if, for 2,000 random numbers and the worst case (all bits set) at each of 1,040, 3,136 and 10,496 limbs (10,019, 30,209 and 101,108 digits), the square it gives equals Python's, bit for bit.
Prediction: pass.

**33B. Is it faster where it matters?** Time per squaring step for a full batch, against the whole step of the present program (squaring plus the fold back below the roof, which is the cheap part): 0.327 seconds for 8,192 candidates at 101,108 digits, 0.0470 seconds for 8,192 at 30,209 digits, 0.00522 seconds for 4,096 at 10,019 digits. PASS if the new squaring alone takes at most two thirds of the present step at 101,108 digits (so that wiring it in would give at least about 1.4 times).
Prediction: honestly uncertain; I lean to pass at 101,108 digits (somewhere between 1.5 and 2.5 times), about level at 30,209 and slower at 10,019. My estimate is that it will be limited by how fast the card can move memory, not by arithmetic.

**33C. Only if 33B passes: wired into the proven-roof program.** PASS if the program with the new squaring gives the same verdicts as the present one on 2,000 candidates at 2,004 digits and finds the same ten primes among the first 4,096 sieved candidates at 10,019 digits, and its measured tests per second at 101,108 digits is at least 1.3 times the present 0.0747.

### Round 24 results (2026-12-01, `gpu_ntt.py`, `gpu_proven_ntt.py`)

- **33A: PASS.** 2,001 squares at each of 10,019, 30,209 and 101,108 digits (random numbers and the all-bits-set worst case): every one equals Python's, bit for bit. It was exact at the first attempt.
- **33B: PASS.** Time for one squaring of a whole batch, against the whole step of the present program:

| Digits | Candidates at once | New squaring (ms) | Present step (ms) | Times faster |
|---|---|---|---|---|
| 10,019 | 4,096 | 6.0 | 5.2 | 0.87 |
| 30,209 | 8,192 | 20.1 | 47.0 | 2.34 |
| 101,108 | 8,192 | 79.7 | 327.0 | 4.10 |

  Doing five transform stages at a time (32 values in registers) was best; four was 20% slower and three 50% slower. The number of threads per block made no difference. I predicted 1.5 to 2.5 times at 101,108 digits, level at 30,209 and slower at 10,019. It did better than that at the two large sizes.
- **33C: PASS.** Wired into the proven-roof program (`gpu_proven_ntt.py`; only the squaring is replaced): the same verdict as the present program on all 2,000 candidates at 2,004 digits (9 primes), and the same ten primes among the first 4,096 sieved candidates at 10,019 digits. Whole-test speed, each measured in a fresh run:

| Digits | Candidates at once | Tests per second, new | Tests per second, present | Times faster |
|---|---|---|---|---|
| 10,019 | 4,096 | 16.1 | 23.5 | 0.69 |
| 30,209 | 8,192 | 2.80 | 1.74 | 1.61 |
| 101,108 | 4,096 | 0.1466 | 0.0493 | 2.97 |
| 101,108 | 8,192 | 0.2207 | 0.0747 | 2.95 |
| 101,108 | 16,384 | 0.2199 | 0.0643 | 3.42 |

  The 10,019-digit row was timed over a whole batch of 4,096. A separate 30-second rate measurement at that size, made afterwards so the paper's graph has a recorded figure (`python gpu_proven_ntt.py rate 1040 4096 30`), gave 15.9 tests a second against 23.2: the same ratio, 0.69.

  The pass mark was 1.3 times at 101,108 digits; it is **2.95 times**. At 10,019 digits the new squaring is slower, so the present method (Karatsuba) stays in use there; the changeover is somewhere between 10,000 and 30,000 digits and has not been located.

What it means. With the transform squaring and the sieve to ten trillion together, a prime of 101,108 digits is now expected about every **5.9 hours** of running, sieving included (6.0 if the sieve stops at a trillion). A batch of 8,192 takes 10.3 hours and has a 85% chance of holding at least one. The figure was about 40 hours after round 21, 23.5 after round 22 and 16.6 after round 23. **The run itself has still not been started**; that is the user's decision.

What is left on the table: the squaring now takes 80 of the 111 milliseconds of a step at 101,108 digits. The rest is the fold below the roof and the copying around it, which nobody has tuned because it used to be negligible. And testing 16,384 at once is no faster than 8,192, so the card is now limited by how fast it can move memory, as predicted.

Why the attempt in round 16 failed and this one worked: that one used decimals (which forces small digits and rounding checks) and a dozen separate library calls per squaring. This one is whole-number arithmetic modulo 2^64 - 2^32 + 1, in a single routine per candidate.

## Round 25: a full proof for a prime of the "hard" kind (written 2026-12-01, before any run)

Why. Our largest proven primes (30,209 digits) have a special shape, N = 2^b − n·2^a + 1, chosen so that one calculation proves them. The roof formula's own primes, 2^b − c with c a 17-digit number, have no such shape: nothing useful is known about N − 1 or N + 1, so the only proof is a general one (ECPP, elliptic curve primality proving). Our largest of that kind, nine numbers of 10,019 digits from round 17, are probable primes only. The largest we have actually proven of that kind have 1,002 digits. The user was told that the first kind is "easy" and the second "harder", which is correct, and asked for a real proof of one of the 10,019-digit ones.

What is already installed: PARI 2.15.4 has an ECPP prover (`primecert`) and a checker (`primecertisvalid`). In our setup it uses one processor thread. Published figures for comparison (Enge, "FastECPP over MPI", 2024, first prime after 10^n on a 128-core machine, wall-clock minutes): PARI 0.30, 3.6, 41, 92 and 820 at 1,000, 2,000, 4,000, 5,000 and 10,000 digits; the CM program 5.2, 15, 47, 51 and 220 with all cores, and 0.80, 15, 210 and 510 on one core up to 5,000 digits.

**34A. Does the installed prover work on roof primes?** Run `primecert` on one roof prime 2^b − c at each of 309, 617 and 1,002 digits, and at 2,004 digits if the first three suggest it will finish within about two hours. PASS if every certificate is accepted by `primecertisvalid`.

**34B. Is a 10,019-digit proof within reach of the installed prover?** Fit time = constant × digits^k to the measured times and extrapolate to 10,019 digits. PASS if the extrapolated time is at most 7 days on one processor thread (the same kind of background job as the class-number calculation). Prediction: k close to 4 and an extrapolated time of some weeks, so I expect this to FAIL, which would mean the proof needs either PARI with several threads or the CM program. Both would have to be downloaded, and that is the user's decision.

**34C. The proof itself (only once the tool is settled).** PASS if one of the nine 10,019-digit roof primes 2^33280 − c of round 17 gets a complete ECPP certificate, and the certificate is accepted by a checker (`primecertisvalid`; if CM makes the certificate, the checker is then a different program from the prover). The wall-clock time is to be recorded. FAIL if the run cannot be completed, or if the certificate does not check.

### Round 25 results (2026-12-01, `ecpp_time.py`)

- **34A: PASS.** PARI's ECPP proved a roof prime at each size, and `primecertisvalid` accepted every certificate:

| Roof prime | Digits | Time to prove | Steps in the certificate | Certificate valid |
|---|---|---|---|---|
| 2^1024 − 48018522322176963 | 309 | 1.4 s | 44 | yes |
| 2^2048 − 48018522322192467 | 617 | 12.1 s | 87 | yes |
| 2^3328 − 48018522323314757 | 1,002 | 102 s | 134 | yes |
| 2^6656 − 48018522322276049 | 2,004 | 1,859 s (31 minutes) | 205 | yes |

  So **2^6656 − 48018522322276049 is a proven prime of 2,004 digits of the "hard" kind**, twice the length of the largest we had proven of that kind (1,002 digits). The first run did not keep the certificates; the two largest proofs were repeated afterwards with the certificates saved in `results/ecpp_cert_3328.json` and `results/ecpp_cert_6656.json` (`python ecpp_time.py check BITS` re-checks one). The repeat's timings replace the first run's in `results/ecpp_time.json` and can differ a little.
- **34B: FAIL, as predicted.** The time grows like digits^3.9 over the four sizes and digits^4.2 between the last two. Extrapolated to 10,019 digits that is 10 to 18 days on one processor thread, against a pass mark of 7 days. I had said "some weeks", which was a little pessimistic.
- **34C: not attempted.** The user decided not to wait days for a proof (2026-12-01), so nothing was downloaded or installed. If it is taken up again: the CM program (Enge) is the faster route, an estimated one to two days on this PC from its published timings, unmeasured; it needs Linux, which this PC does not have installed.

- *Repeat with certificates saved.* 1,002 digits in 101.9 s and 2,004 digits in 1,966 s (the PC was busy with other jobs); both saved certificates re-check as valid and as belonging to the numbers named. With the repeat's timings the extrapolation to 10,019 digits is 10.5 to 21.9 days. The verdicts are unchanged.

What it means. Finding a roof prime and proving it are very different jobs. At 2,004 digits the graphics card tests about 3,400 candidates a second, and a proof of one prime takes half an hour of processor time. The proven primes of rounds 20 to 24 avoid that cost by their shape, which is exactly why that shape counts as "easy".

## Round 26: the roof formula itself at 30,000 digits (written 2026-12-01, before any run)

Why. The transform squaring (round 24) and the sieve beyond a billion (round 23) were built only for the proven shape. The roof formula proper, N = 2^b − (n² + n + A), still stops at 10,019 digits with Karatsuba squaring. Its primes are of the "hard" kind (no shortcut proof), and the user asked for larger probable primes, faster. New program: `gpu_roof_ntt.py`, the framework of `gpu_proven_big.py` (shared memory, slices, checkpoints) with the roof's own fold (2^b ≡ c), a Fermat test to base 3, the round 17 sieve to 10^9, and a new sieve stage from 10^9 to 10^12 that needs square roots modulo 64-bit primes.

**35A. Is it correct?** PASS if all three hold: (i) at 309 digits the verdicts on 20,000 unsieved values of n equal those of the round 12 program (`gpu_under.py`); (ii) at 2,004 digits the verdicts on 2,000 candidates sieved to 10^9 equal PARI's Fermat test to base 3; (iii) at 10,019 digits it finds, among the first 4,096 sieved candidates, exactly the nine probable primes of round 17 (`results/gpu_kara_find1040.json`).

*Amendment to 35A, written 2026-12-01 after the first run and before the replacement check.* Parts (i) and (ii) passed (0 of 20,000 and 0 of 2,000 verdicts differ). Part (iii) failed as written: the new program found 8 probable primes among the first 4,096 sieved candidates, and only two of them are among round 17's nine. The cause is my test, not the program: round 17 did not test the first 4,096 survivors. Its second batch started further along (seven of its nine primes have n between 68,584 and 75,451, beyond the first 8,000 survivors), so the two programs tested different candidates. The failure stands in the record. The check that should have been written is **35A(iii′)**: PASS if (a) on the same first 4,096 candidates the new program's verdicts are identical to those of the round 17 Karatsuba program, (b) all nine primes of round 17 pass the new program, and (c) PARI's Fermat test to base 3 confirms every one of the 8 found.

**35B. Is it as fast as the proven shape?** Tests per second at 30,209 digits with 8,192 candidates at once, timed in a fresh run. PASS if at least 2.5 (the proven shape with the same squaring runs 2.80). Prediction: 2.8 to 3.2, since the roof's fold is simpler.

**35C. Is the new sieve stage right?** PASS if all hold: (i) for the primes of a short stretch just above 10^9, the set of candidates struck equals the set computed on the CPU with Python; (ii) every strike of the sieve from 10^9 to 10^12 is a true divisor (2^b − c ≡ 0 modulo the recorded prime), at 10,019 and at 30,209 digits; (iii) the share of candidates removed is within 2 points of the predicted 25%; (iv) none of the nine known 10,019-digit probable primes is struck.

**35D. A roof prime of 30,209 digits.** One batch of 8,192 candidates sieved to 10^12 (about 50 minutes). PASS if it contains at least one probable prime that the CPU confirms twice: GMP's Fermat test to base 3 and PARI's stronger BPSW test. Prediction: 5 or 6 in the batch. These would be probable primes, three times the length of our largest of this kind; no proof is attempted (round 25).

### Round 26 results (2026-12-01, `gpu_roof_ntt.py`)

- **35A: FAIL as written; the replacement check passes.** (i) 309 digits: 0 of 20,000 verdicts differ from the round 12 program (199 primes). (ii) 2,004 digits: 0 of 2,000 differ from PARI (17 primes). (iii) failed for the reason in the amendment. **35A(iii′): PASS**: on the same first 4,096 candidates of 10,019 digits the verdicts are identical to the round 17 Karatsuba program's (8 probable primes each), all nine of round 17's primes pass, and PARI confirms all 8. Six of the 8 are not among round 17's nine, because its second batch had skipped that stretch; one of the six had been found in round 16, so five are new to us (fifteen distinct 10,019-digit roof probable primes in all).
- **35B: PASS.** 30,209 digits, 8,192 at once, fresh run: 25.3 ms per squaring step, **3.22 tests a second** (pass mark 2.5; the proven shape runs 2.80; predicted 2.8 to 3.2). At that rate a roof prime of 30,209 digits is expected every 9.7 minutes with the sieve to 10^9 and every 7.3 minutes with a sieve to 10^12.

- **35C: PASS.** (i) For the 192,878 primes just above 10^9 and 2^24 values of n, the graphics card struck 3,344 candidates and Python the same 3,344. (ii) to (iv) Sieving 20,000 candidates from 10^9 to 10^12: at 10,019 digits 5,017 struck (25.09%; predicted 25.00%), at 30,209 digits 5,024 (25.12%), every recorded prime a true divisor, and none of the nine known 10,019-digit primes struck. The stage took 373 s and 422 s, against about 256 s for the proven shape: the roof needs a square root modulo each prime.
- **35D: PASS.** One batch of 8,192 candidates of 30,209 digits sieved to 10^12, 42.4 minutes, 3.22 tests a second: **6 probable primes** (predicted 5 or 6), each confirmed on the processor by GMP's Fermat test to base 3 and by PARI's BPSW test (about 4 minutes each). They are 2^100352 − c for c = 44852151724782387, 44852151762434379, 44852151776609759, 44852152142345927, 44852152452964997 and 44852154841576617. These are our largest primes of the "hard" kind, three times the length of the previous ones (10,019 digits). They are probable primes: no proof exists or was attempted (round 25).

## Round 27: a new shape, tried on small numbers first (written 2026-12-01, before any run)

Why. The user asked for new concepts of our own, "complex math ideas and shapes", tested on small numbers and built on only while they hold. The wish list for a prime-finding shape has four items that have so far pulled against each other: **plentiful** (thousands of candidates at any size), **rich** (few small primes can divide them), **cheap** (the multiplication fits the transform with nothing wasted) and **certain** (a found prime can be proven quickly). The roof formula is plentiful and fairly cheap; the proven roof adds certainty; neither is rich, and both waste half of the transform.

The idea (provisional name: the **spiral formula**). Take a point of the square grid, z = a + bi, as a complex number. Raise it to a power-of-two power L (its powers wind outwards in a spiral), subtract i, and take the squared size:

    N(z) = |z^L − i|²  =  (a² + b²)^L − 2·Im(z^L) + 1,     L = 4, 8, 16, …,   a ≡ b (mod 2).

Four claims, each derived here on paper and each to be tested on small numbers before anything is built on it:

1. *Rich.* If a prime p divides N(z), then z has order exactly 4L in the complex numbers modulo p, which forces p ≡ 1 (mod 4L); the only other possibility is p ≡ −1 (mod 2L) with p² dividing N.
2. *Plentiful.* The candidates of a given size fill a quarter-disc of the grid, not a line, so there are far more of them than of the one-variable shape a^(2L) + 1 (which is the special case b = 0).
3. *Certain.* For a prime N(z), one of the four curves y² = x³ − kx has exactly (a² + b²)^L points modulo N. That number is completely factored as soon as a² + b² is, so one calculation on that curve proves N prime (a point whose order is the whole of (a² + b²)^L leaves no room for a factor of N below √N).
4. *Cheap.* Arithmetic modulo N can be done on strings of L "digits" in the complex base z, where multiplying is a single wrap-around transform of length L with no zero half and no fold.

I have not searched the literature before writing this; the user asked that it be built from nothing. The ingredients are classical (numbers of the form a^(2^k) + 1; elliptic-curve primality proofs), so some or all of this may be known. A literature check comes after the tests, and its outcome will be reported whatever it is.

**36A. The factor law.** For L = 4, 8 and 16 and every admissible z with 1 ≤ a ≤ 40, 0 ≤ b ≤ 40: find all prime factors below 100,000 of N(z). PASS if every one satisfies p ≡ 1 (mod 4L), or p ≡ −1 (mod 2L) with p² dividing N. One exception fails it.

**36B. Plentiful and equally rich.** For L = 8 and all admissible z with a² + b² ≤ 2,000², count the probable primes N(z); do the same for the one-variable shape a^16 + 1 with even a ≤ 2,000 (the same range of sizes). PASS if the spiral gives at least 100 times as many primes, and its richness (primes found divided by the number expected of ordinary numbers of the same sizes) is at least 0.8 of the one-variable shape's. Because a ≤ 2,000 gives only a few dozen one-variable primes, the richness of the one-variable shape is measured on the larger sample of even a ≤ 200,000 (richness does not depend on size). Prediction: about 1,000 times as many, and equal richness within noise.

**36C. The curve count.** For 200 primes N(z) below 10^30 (L = 4 and 8), compute with PARI the number of points on y² = x³ − kx modulo N for k = 1, 2, 3, … until all four possible counts have appeared. PASS if (a² + b²)^L is among them every time.

**36D. Certainty.** A proof procedure of our own: pick a random point and the curve y² = x³ − kx through it, multiply the point by (a² + b²)^L and by that number with each prime of a² + b² removed in turn; PROVEN if the first gives the point at infinity and none of the others shares a factor with N. PASS if (a) for 300 probable primes N(z) of 100 to 300 digits it returns PROVEN within 40 curves each, and PARI's `isprime` agrees on every one; (b) for 300 composite N(z) of the same sizes it never returns PROVEN.

**36E. The cheap arithmetic.** (a) Multiply in the complex base: digit strings of length L, a wrap-around product with the twist X^L = i, carries in base z. PASS if for 1,000 random pairs (L from 16 to 1,024) the result equals the ordinary product modulo N, and if a Fermat test run entirely in digit strings gives the same verdict as the ordinary one on 300 candidates. (b) Capacity: with digits kept inside |d|² ≤ |z|²/2, the largest coefficient a product can produce at L = 8,192 must stay below 2^31 in each component (what one 64-bit transform word can carry for a complex digit). PASS if that allows a² + b² of at least 2^16.3, which is 1.3 times the bits per transform word that the roof program carries now (12.5). Prediction: 2^19, about 1.5 times. (c) One transform word per complex digit: a prototype transform modulo 2^64 − 2^32 + 1, in which i is the number 2^48 (its square is −1 there), must reproduce the exact twisted product on 200 random pairs at L = 64 and 256 with a² + b² near the capacity limit for that L. PASS if every coefficient is recovered exactly.

*Amendment to 36D, written 2026-12-01 after its first run and before the replacement.* 36D failed outright: 0 of 300 probable primes were PROVEN. The failure stands. The cause is an error in my proof step, found by checking against PARI's own curve arithmetic on small cases: the curve really does have (a² + b²)^L points (36C), and multiplying any of its points by that number does give the point at infinity, but no point has that number as its exact order. The points form a group shaped like the whole numbers of the complex plane modulo z^L, and because a ≡ b (mod 2) makes z divisible by 1 + i, that group is "square" in its 2-part: the largest order any point can have is e = (a² + b²)^L divided by the largest whole number that divides z^L (for a, b odd and coprime, e = (a² + b²)^L / 2^(L/2)). My procedure demanded a point that cannot exist. **36D′**, the corrected procedure: with u + vi = z^L and e = (u² + v²)/gcd(u, v), PROVEN if e > (N^(1/4) + 1)², the point times e is the point at infinity, and the point times e/q shares no factor with N for every prime q dividing e. Pass marks as for 36D: (a) all 300 probable primes PROVEN within 40 curves each, with PARI's `isprime` agreeing; (b) none of the 300 composites PROVEN.

*Follow-up to 36D′, written after its first line of output (299 of 300 PROVEN within 40 curves, 6.4 curves on average) and before running the follow-up.* One prime was not proven within 40 curves, so 36D′ part (a) fails on the letter. Whether a curve works is partly luck (about one random curve in four is the right one, and then the random point must have the full order), so a fixed limit of 40 was a poor pass mark: with a success chance of about 0.15 a try, roughly one prime in a few hundred is expected to need more than 40. **36D″**: the same 300 probable primes with up to 400 curves each. PASS if all 300 are PROVEN; the number of curves the worst one needed is to be recorded.

*Second note, written before running 36D″.* A diagnostic on the same 300 primes showed that my explanation in the follow-up was wrong: the one unproven prime is not bad luck. It is z = 6912 + 0i, L = 32, that is N = 6912^64 + 1, a number of the old one-variable shape. On the axis b = 0 (and on the diagonal a = b) z^L is an ordinary whole number, the largest order of a point is only about √N, and the curve proof cannot work. Those numbers do not need it: N − 1 is a perfect power of a small number, so the classical test (Pocklington) proves them. So 36D″ will also fail on the letter, 299 of 300, whatever the number of curves; it is run as registered for the record. **36D‴**, the complete procedure: the curve proof of 36D′ with up to 400 curves, and, only when z^L is a whole number, the classical proof from the complete factorisation of N − 1 = (a² + b²)^L. PASS if all 300 probable primes are PROVEN and none of the 300 composites is.

What would count as worth building on: all five passing. What would kill it: an exception to 36A or 36C (the theory is wrong), a composite PROVEN in 36D, or a capacity in 36E(b) no better than the roof's.

### Round 27 results (2026-12-01, `spiral_lab.py`)

- **36A: PASS.** 820 values of z at each of L = 4, 8 and 16. Of the prime factors below 100,000 found, 1,107, 812 and 793 are ≡ 1 (mod 4L) and 86, 9 and 13 are ≡ −1 (mod 2L) dividing twice. Exceptions: none.
- **36B: PASS.** L = 8, a² + b² ≤ 2,000² (values up to 53 digits): 1,570,806 spiral candidates, of which **101,803 are prime**; the one-variable shape a^16 + 1 in the same range has 1,000 candidates and 78 primes. That is 1,305 times as many (I predicted about 1,000). Richness 7.32 for the spiral against 7.35 for the one-variable shape measured on 100,000 candidates: ratio 1.00.
- **36C: PASS.** For 200 of 200 primes N(z) below 10^30, (a² + b²)^L is one of the four point counts of the curves y² = x³ − kx.
- **36D: FAIL.** 0 of 300 probable primes PROVEN (PARI's `isprime` says all 300 are prime; no composite was PROVEN either). My proof step was wrong; see the amendment above. The count of points is right, the demand for a point of that exact order was not.
- **36D′: FAIL on the letter.** With the corrected proof step, 299 of 300 probable primes PROVEN within 40 curves (6.4 curves on average), PARI's `isprime` agreeing on all 300, and none of 300 composites PROVEN. The pass mark was all 300.
- **36D″: FAIL on the letter**, as the second note said it would: 299 of 300 with up to 400 curves. The exception is 6912^64 + 1, on the axis.
- **36D‴: PASS.** The complete procedure (curve proof off the axis and diagonal, classical proof on them): **300 of 300 probable primes PROVEN**, the hardest needing 39 curves, and none of 300 composites PROVEN. (The agreement with PARI's `isprime`, 300 of 300, is the check made in the 36D′ run on the same numbers.)
- **36E: PASS.** (a) 1,000 of 1,000 random products in the complex base (L from 16 to 1,024, numbers of up to 6,135 digits) equal the ordinary product modulo N; a Fermat test run entirely in digit strings gave the same verdict as the ordinary one on 300 of 300 candidates (150 of them probable primes). (b) At L = 8,192 the largest coefficient stays below 2^31 for a² + b² up to 2^18.99, the bound being reached exactly by the worst case: 19.0 bits per transform word against 12.5 now, 1.52 times (predicted 1.5). (c) A transform modulo 2^64 − 2^32 + 1 with one word per complex digit reproduced the exact product on 200 of 200 pairs.

What it means. On small numbers the spiral formula does all four things at once. It is rich in the way the theory says (36A), it has about 1,300 times as many primes as the one-variable shape in the same size range (36B), every prime it produced was proven by one short calculation that needs no factoring beyond a² + b² (36C, 36D‴), and its arithmetic fits a transform with nothing wasted, carrying 1.5 times as much per step as the roof program (36E). Three things went wrong on the way and are recorded above: my first proof step was mathematically wrong, my explanation of the one remaining miss was wrong, and two pass marks failed on the letter. None of them touches the four claims as now stated.

What has NOT been shown. Nothing has been run on the graphics card, so the speed is a prediction: about 1.5 times the roof program's tests per second at equal size, before counting a cheaper sieve. The largest primes proven here have 284 digits. The proof costs several curve multiplications (each roughly ten times a primality test), paid only for numbers that have already passed the test. A sieve for a two-dimensional family has not been written.

Literature check (2026-12-01, after the tests, as promised; five web searches and one paper read in part). The *proof idea is known*. Primality proofs from elliptic curves with complex multiplication go back to Bosma, Chudnovsky and Chudnovsky, and Gross, with tests for particular sequences by Denomme and Savin, Tsumura, and Gurevich and Kunyavskiĭ; Abatzoglou, Silverberg, Sutherland and Wong (Math. Comp. 85, 2016; arXiv:1404.0107) give a general framework for numbers of the form Norm(1 + γ·α^k) and used it to prove a prime of 419,110 digits. Our N(z) is exactly of that form, with γ = i, α = z and k = L. What they do is fix α and let the exponent k run. They do not fix the exponent and let the base run over the grid, and they do not use a complex-base transform. *The family and its arithmetic were not found*: two targeted searches for norms of z^(2^n) ± i with a general Gaussian base, or "Gaussian generalised Fermat" numbers, returned nothing relevant; the nearest things are Gaussian Mersenne primes ((1 + i)^n − 1) and the ordinary generalised Fermat numbers a^(2^n) + 1, which are our axis b = 0. That is weak evidence from a short search. It is not a claim that the spiral formula is new, and a specialist may well recognise it.

## Round 28: a faster prime maker (written 2026-12-01, before any run)

Why. The user asked for this to be added to the round's ideas: rebuild the round 23 prime maker in the best-known form of the sieve, with a wheel (skipping multiples of 2, 3, 5 and 7) and one bit per number where it now uses one byte. In round 23 making the primes took 234.5 of the 256.5 seconds of a sieve from 10^9 to 10^12 (packing them 14.3 s, the striking of our candidates 7.7 s), so this is the part worth speeding up.

What is built (`gpu_wheel.py`). Only numbers with no factor 2, 3 or 5 are stored, 8 of every 30, so that one byte holds a block of 30 numbers. The primes 7, 11 and 13 are not struck at all: their combined pattern repeats every 1,001 bytes and is copied in. That does the work of a wheel on 2, 3, 5 and 7 and a little more. Primes from 17 up to a few thousand are struck by threads that each own a piece of the slice; larger primes by one thread each, which must clear bits "atomically" because several threads can touch the same word. The primes are then counted and written out in the same form as before, so nothing downstream changes.

What I expect, said before measuring: about a third as many strikes as now, on a block of memory fifteen times smaller, so the prime making should be 2 to 3 times faster. What that buys is modest: the sieve to 10^13 is 43 minutes of an 11-hour batch at 101,108 digits, and the sieve to 10^12 is 4 minutes of a 42-minute batch at 30,209 digits. I do NOT expect it to make a sieve to 10^12 pay at 10,019 digits for a single batch (that would need about 16 times), only when several batches share one sieve.

**37A. Exactly the same primes.** PASS if (i) the numbers of primes it makes in (10^9, 10^10], (10^10, 10^11] and (10^11, 10^12] equal the known counts, and (ii) on three slices (starting at 10^9, at 10^11 and just below 10^12) the list of primes is identical to the present prime maker's.

**37B. Faster.** Time to make and pack the primes of (10^9, 10^11], present maker and new one, each in a fresh process with nothing else on the graphics card. PASS if the new one is at least 1.5 times faster. Prediction: 2 to 3 times.

**37C. Nothing changes downstream.** PASS if the roof formula's deeper sieve (`gpu_roof_ntt.py`, 20,000 candidates of 10,019 digits, from 10^9 to 10^11) strikes exactly the same candidates with the new prime maker as with the present one.

After the tests: the break-even depths of round 23 recomputed with the measured cost, reported whether or not they move.

## Round 29: the neighbour rule and the eight sibling grids (written 2026-12-01, before any run)

Why. The user asked for the next unique ideas and suspects a relationship we are missing. Looking again at why the spiral formula can be proven, the reason is not special to the square grid. Stated here before testing:

*The neighbour rule.* On the number line a number N has two neighbours, N − 1 and N + 1, and the classical proofs (Proth, Pocklington, Lucas) work when one of them is completely factored. A number that is the "size" (norm) of a point π of a special grid has more neighbours: the grid points next to π. The claim is that the numbers of points on the special curve belonging to that grid, counted modulo a prime N = Norm(π), are exactly the norms of the neighbours of π. So N is provable whenever one grid neighbour of π is completely factored. The spiral formula is the case where the neighbour z^L is a perfect power.

*The nine grids.* There are exactly nine grids for which the curve is an ordinary curve with whole-number coefficients (the nine imaginary quadratic fields of class number one). Seven of them have the norm x² + xy + m·y² with m = 1, 2, 3, 5, 11, 17, 41, and six of those seven values are Euler's "lucky numbers", the constants A for which n² + n + A is prime for every n from 0 to A − 2 (the formula this project started from; m = 1 is the triangular grid). The other two are the square grid (x² + y², the spiral formula) and x² + 2y². So each of Euler's formulas should carry a spiral formula of its own:

    N(z) = Norm(z^L + 1),  z = x + y·τ,  τ² = τ − m,  Norm(x + yτ) = x² + xy + m·y²      (m = 2, 3, 5, 11, 17, 41; also x² + 2y²)
    N(z) = Norm(z^L + ω)   on the triangular grid (m = 1; ω a cube root of 1, six neighbours)
    N(z) = Norm(z^L − i)   on the square grid (four neighbours; round 27)

None of this has been checked against the literature by me; the deep search started today covers it. The neighbour rule is, I believe, the principle behind the general proof method ECPP, which looks for a grid in which a given number has a helpful neighbour; here the numbers are built with one.

**38A. The neighbour rule.** For each of the nine grids, 100 random grid points π whose norm N is prime (12 to 20 digits). With PARI, count the points on the grid's curve and its twists modulo N. PASS if in all 900 cases the set of counts equals the set of norms of π's neighbours (2 neighbours, 4 on the square grid, 6 on the triangular one).

**38B. The factor law in every grid.** For L = 4 and 8 and all z in a small box, every prime factor p from 5 to 100,000 of N(z) (taking only N coprime to 6) must satisfy p ≡ 1 (mod w·L), or p² dividing N with w·L dividing p² − 1, where w = 2, 4 or 6 is the number of neighbours. PASS if there is no exception in any of the nine grids.

**38C. Certainty in every grid.** For each of the nine grids, 100 probable primes N(z) of 60 to 230 digits (L = 16 and 32). The proof is that of round 27 (third revision): a point of the largest possible order on a twist of the grid's curve, with up to 400 curves, and the classical proof in the rare case where z^L is a whole number. PASS if all 900 are PROVEN and none of 900 composites (100 per grid, 10 curves each) is.

**38D. A measurement, no pass mark.** For each grid, the number of candidates and of primes with N below 10^40 at L = 8, and the richness, to see which grids are the most productive.

What would kill it: one failure in 38A (the rule is wrong), or a composite PROVEN in 38C.

*Amendment to 38C, written 2026-12-01 after its first run stalled and before the rerun.* 38A and 38B passed for all nine grids, and 38C proved 100 of 100 on the square and triangular grids. It then stalled on the grid x² + 2y²: no prime N(z) at all in 200,000 tries. The claim "nine grids" was wrong for the formulas as I wrote them. In that grid x⁴ + 1 splits into (x² + √−2·x − 1)(x² − √−2·x − 1), so z^L + 1 is never prime there once L is 4 or more, and N(z) is always a product of two smaller numbers. (The square grid has the same split, which is why its formula uses z^L − i.) So there are **eight** sibling formulas of this shape, not nine; the neighbour rule itself (38A) is unaffected. 38C fails as written. **38C′**: the same test on the other eight grids, with a cap of 400,000 tries when looking for primes so that it cannot stall. PASS if all 800 probable primes are PROVEN and no composite is.

### Deep prior-art search for the spiral formula (2026-12-01; full report in `research/10_spiral_prior_art.md`)

The user asked for a deeper search by a separate agent. Its verdicts, each with the queries and sources tried:

- **The family (base running over the grid, exponent fixed): NOT FOUND.** Only slices of it are in print: a^(2L) + 1 (the axis), Gaussian Mersenne numbers and OEIS A103329 (base fixed at 1 + i, exponent varying), and Φ₃(−b^(2^n)) (the rational-base slice of the triangular-grid sibling). The OEIS has no entry matching our small prime values.
- **The proof: PARTLY.** The mechanism is Theorem 2.3 of Abatzoglou, Silverberg, Sutherland and Wong (2016), with our N as their Norm(1 + γα^k). Their deterministic version restricts the base, and their Remarks 4.11 and 4.12 call the choice of base an open obstacle. No paper citing them was found that varies the base.
- **The arithmetic: PARTLY.** Each ingredient has a precedent (right-angle convolution, nearest-to-zero Gaussian digits, polynomial-form moduli, 2^48 as a square root of −1 modulo 2^64 − 2^32 + 1); the combination was not found.
- **The siblings: PARTLY.** The known cases all have a rational or a fixed base.

Three corrections to how I had put things, all accepted:
1. *Plentiful is not unique to us.* Riesel's two-base numbers a^(2^n) + b^(2^n) (Björn and Riesel, Math. Comp. 67, 1998) are an older two-variable family at fixed exponent with the same advantage over a^(2L) + 1. Our comparison in 36B was only against the one-variable shape. What that older family does not have, as far as the search found, is a proof for its large members.
2. *The proof needs its exceptions stated.* The "point of order e" form fails for z a whole number or a whole multiple of 1 + i (our axis and diagonal, found the hard way in 36D). The form in the 2016 paper covers those too.
3. *One word per complex digit needs the coefficient bound* (ours: below 2^31), which 36E(b) states.

Not reached by the search: several full texts behind paywalls or login, two theses, and one forum thread whose title suggests it may be relevant. Overall, in the agent's words, this is a negative result from public web sources and not proof of novelty; a short question to one of the authors of the 2016 paper would settle it better than more searching.

**36F (measurement, written before running).** To put correction 1 in numbers: count the primes a^16 + b^16 (a > b ≥ 1, one even and one odd, no common factor) with values up to 2,000^16, the same size range as 36B, and compare with the spiral's 101,803.

**36F result.** The two-base family a^16 + b^16 has 805,680 candidates and **52,690 primes** in that range, richness 7.39. The spiral formula has 1,570,806 candidates and 101,803 primes, richness 7.32. So the spiral gives about twice as many primes as the older two-variable family, with the same richness: the same order of size, not a thousand times. The "1,305 times" of 36B is true only against the one-variable shape. What separates the spiral from the two-base family is the proof, not the number of candidates.

### Round 29 results (2026-12-01, `neighbour_lab.py`)

- **38A: PASS.** In every one of the nine grids, for 100 of 100 primes N = Norm(π), the numbers of points on the grid's curve and its twists modulo N are exactly the norms of π's neighbours (4 on the square grid, 6 on the triangular one, 2 on the rest). 900 of 900.
- **38B: PASS.** No exception to the factor law in any of the nine grids (about 16,500 factors that are 1 mod w·L and 2,100 that divide twice).
- **38C: FAIL as written** (the grid x² + 2y² produces no primes; see the amendment). **38C′: PASS.** On the other eight grids all 800 probable primes of 69 to 230 digits were PROVEN and none of 800 composites was. Curves needed on average: 5.9 (square), 6.9 (triangular), and 2.2 to 3.4 on the six grids with two neighbours, where every second random curve is the right one.
- **38D (measurement).** Primes N(z) below 10^40 at L = 8, and richness:

| Grid (norm) | Odd candidates | Primes | Richness |
|---|---|---|---|
| square, x² + y² | 78,385 | 6,788 | 7.20 |
| triangular, x² + xy + y² | 135,730 | 12,064 | 7.39 |
| x² + 2y² | 55,378 | 0 | (always factors) |
| x² + xy + 2y² | 29,535 | 2,880 | 8.11 |
| x² + xy + 3y² | 70,877 | 4,726 | 5.54 |
| x² + xy + 5y² | 53,894 | 1,964 | 3.03 |
| x² + xy + 11y² | 35,764 | 778 | 1.81 |
| x² + xy + 17y² | 28,635 | 736 | 2.14 |
| x² + xy + 41y² | 18,308 | 1,334 | 6.06 |

What it means. The reason the spiral formula can be proven is general: a prime that is the norm of a grid point is provable whenever one grid neighbour of that point is completely factored, and the formula simply arranges for a neighbour to be a perfect power. That works on eight grids, six of which belong to Euler's lucky numbers 2, 3, 5, 11, 17 and 41. Together the eight give about 31,000 primes below 10^40 at L = 8 where the square grid alone gives 6,800 and the one-variable shape a handful. The triangular grid is the most productive and x² + xy + 2y² the richest. What went wrong: I claimed nine grids and one of them cannot work. Not shown: anything at large size, any arithmetic for the grids other than the square one, and whether any of this is new (the deep search is not back yet; I expect the neighbour rule to be textbook material for specialists, since it is the principle the general proof method ECPP runs on).

## Round 30: the spiral formula on the graphics card (written 2026-12-01, before any run)

Why. The user chose this as the next step: nothing about the spiral formula has run at real size, and that is where it will hold or break. First version (`gpu_spiral.py`), square grid only:

- A candidate is z = a + bi with a ≡ b (mod 2). Its number N(z) = |z^L − i|² is never written out on the graphics card: a residue is a string of L complex digits in base z, squared by ONE transform of length L (no zero half, no fold) modulo 2^64 − 2^32 + 1, each complex digit packed into one word and recovered by rounding to the nearest point of a lattice, then carried in base z with the top carry coming back in multiplied by i.
- The test is Fermat's to base 3. The exponent N − 1 is worked out on the processor and sent over as bits. The verdict needs no big number either: the result is 1 exactly when, after subtracting 1 and carrying fully, every digit is zero (a normalised string is smaller in size than z^L − i, so it can only be a multiple of it by being zero).
- Capacity: L·(a² + b²)/2 must stay below 2^31 with a margin, so a² + b² < 2^20 at L = 4,096 (numbers of about 24,000 digits) and < 2^19 at L = 8,192 (about 46,000 digits). The candidates at one L are therefore a finite set, a quarter-ring of the grid: about 200,000 at L = 4,096.
- Sieve: only primes p ≡ 1 (mod 4L) can divide N. For each such prime below 4 × 10^9 and each of the 2L roots r of r^(4L) = 1 with r^(2L) = −1, the candidates on the line a + b·J ≡ r (mod p) are struck, J being r^L.
- Proof: on the processor, for each probable prime found, the curve proof of round 27 (third revision), in a form without divisions so that it is fast at this size.

**39A. Is it correct?** PASS if all hold: (i) at L = 256 and L = 4,096, 200 random squarings each, the graphics card's result maps to the same number modulo N as the ordinary square of the input; (ii) at L = 16, the verdicts on 20,000 candidates equal the ordinary Fermat test's (GMP), and there are primes among them; (iii) at L = 256 (numbers of about 1,400 digits), the verdicts on 2,000 sieved candidates equal GMP's.

**39B. Is it faster than the roof formula at the same size?** Tests per second at L = 4,096 with 8,192 candidates at once, against the roof program (`gpu_roof_ntt.py rate 2496`, numbers of the same 24,000 digits), each in a fresh run. PASS if at least 1.3 times. Prediction: about 1.5 times (the roof needs a transform twice as long at this size).

**39C. Is the sieve right?** PASS if (i) every strike is a true divisor of N(z), checked on the processor; (ii) for 2,000 candidates left standing, no prime ≡ 1 (mod 4L) below the sieve bound divides N; (iii) the share left standing is within a tenth of the product over those primes of (1 − 2L/p) predicted by the factor law.

**39D. Proven primes of about 24,000 digits.** One batch of 8,192 sieved candidates at L = 4,096. PASS if at least one passes on the graphics card AND is then confirmed three ways on the processor: GMP's Fermat test to base 3, PARI's BPSW test, and the curve proof (PROVEN). Prediction: 5 or 6 in the batch. FAIL if none is found, or if one that passes cannot be proven.

**39E. The fast proof routine.** The curve proof rewritten without divisions (projective coordinates; the last short stage with explicit checks so that an exceptional case cannot fake a proof). PASS if on the 300 probable primes and 300 composites of round 27 it gives PROVEN for all 300 primes (classical proof on the axis) and for no composite.

What would kill it: verdicts that disagree with GMP in 39A, or a speed in 39B no better than the roof's.

### Round 28 results (2026-12-01, `gpu_wheel.py`)

- **37A: PASS.** (i) Primes made in (10^9, 10^10], (10^10, 10^11] and (10^11, 10^12]: 404,204,977, 3,663,002,302 and 33,489,857,205, each equal to the known count. (ii) On three stretches of 10^8 numbers (at 10^9, at 10^11, just below 10^12) the lists of primes are identical to the present maker's. It was right at the first attempt.
- **37B: PASS.** Primes of (10^9, 10^11], each maker in a fresh process with the card to itself: present maker 23.2 s (sieve 21.8, pack 1.4), new maker 3.3 s (sieve 3.0, pack 0.3). **7.1 times faster.** The pass mark was 1.5 and I predicted 2 to 3, so my prediction was far too low: I had counted strikes and not allowed for how much faster a block of memory fifteen times smaller is to work on.
- **37C: PASS.** The roof formula's deeper sieve on 20,000 candidates of 10,019 digits from 10^9 to 10^11 strikes the same 3,651 candidates with either maker. The whole sieve took 36 s with the present maker and 17 s with the new one; what is left is now mostly the square roots for the roof's quadratic, not the prime making.

Break-even depths, recomputed (one batch pays for the whole sieve; "pays" means the tests saved take longer than the sieve step costs). Prime making now costs about 3.3 s per 10^11 at the low end and scales with the range, so 10^11 to 10^12 costs roughly 35 s and 10^12 to 10^13 roughly 350 s for the proven shape, whose striking positions are cheap; for the roof formula proper the square roots about double that.
- 10,019 digits (a batch of 4,096 takes about 3 minutes): the step from 10^11 to 10^12 saves 8.3% of that, 15 s, and costs about 35 s. Still does not pay for one batch, as predicted; it pays from three batches sharing a sieve.
- 30,209 digits (8,192 at 3.2 a second, 42 minutes): the step from 10^12 to 10^13 saves 7.7%, 195 s, and costs about 350 s (more for the roof formula). Does not pay for one batch; pays for two.
- 101,108 digits (8,192 in about 10 hours): the step from 10^13 to 10^14 would save 7.1%, about 44 minutes, and cost about an hour. Not worth it; 10^13 remains the depth, but it now costs about 7 minutes where it cost 43.
So the break-even depths do not move for a single batch. The gain is the cost: about 36 minutes saved on every 101,108-digit batch and about 3 on every 30,209-digit batch. These figures are estimates from the measured rate, not separate runs.

### Round 30 results so far (2026-12-01, `gpu_spiral.py`)

- **39A: PASS.** (i) 200 of 200 squarings on the graphics card map to the ordinary square modulo N, at L = 256 (numbers of up to 1,587 digits) and at L = 4,096 (up to 23,959 digits); no carry failed to settle. (ii) L = 16: 0 of 20,000 verdicts differ from GMP (601 primes). (iii) L = 256: 0 of 2,000 verdicts on sieved candidates of about 1,770 digits differ from GMP (20 primes). The first run stopped on a test point for which my checking formula does not apply (a z where Im(z^L) − 1 shares a factor with N); such points are now skipped in the check. That was a fault in the test harness, not in the program.
- **39E: PASS.** The division-free proof routine: 300 of 300 probable primes of round 27 PROVEN (6.2 curves on average, at most 29), none of 300 composites, in 12 seconds for all 600.
- **39C: PASS.** L = 4,096: 199,466 candidates with a² + b² between 507,904 and 1,015,808 (numbers of 23,408 to 24,604 digits). The 23,103 primes ≡ 1 (mod 16,384) below 4 × 10^9 struck 113,087 of them, every strike a true divisor; none of 2,000 candidates left standing has such a factor; and the share left, 0.4331, matches the 0.4334 the factor law predicts. 86,379 candidates remain, each with no prime factor at all below 4 × 10^9. (My first run of this test crashed in its own checking code, on a function name that does not exist; fixed and rerun.)
- **39B: FAIL.** L = 4,096 with 8,192 at once: 19.4 ms per squaring step, **5.17 tests a second** at 24,604 digits. The roof program at 24,044 digits, same batch, fresh run: 24.2 ms, 4.23 tests a second. That is **1.22 times**, below the pass mark of 1.3 and well below my prediction of 1.5. The transform is half as long, as planned, but the work around it (packing and unpacking the complex digits, and the carries in base z, both with floating-point steps) costs more than the roof's fold. Nothing has been tuned; whether tuning would reach 1.3 is not known.
- **39D: PASS.** One batch of 8,192 sieved candidates at L = 4,096 took 26.4 minutes on the graphics card (5.17 tests a second). **Six passed, and all six are PROVEN prime**, each also confirmed by GMP's Fermat test to base 3 and PARI's BPSW test. The prediction was 5 or 6. They are N = |z^4096 − i|² for z = 793 + 9i (23,752 digits), 949 + 59i (24,397 digits), 866 + 76i (24,078), 747 + 77i (23,558), 755 + 91i (23,602) and 750 + 106i (23,588). No carry failed to settle. The proofs were the slow part: 2, 3, 4, 6, 7 and 11 curves were tried before the right one turned up, 27 to 105 minutes each on one processor core (run side by side, about 1 hour 45 minutes in all), four times as long as the search that found them. Record: `results/gpu_spiral4096.json`.

### Round 30, an addition: no search for the curve (39F, written 2026-12-02, before any run)

Why. The proof tries curves y² = x³ − kx with k at random until one has the right number of points; one in four does, and each try costs 10 minutes at this size. Looking at why one in four: a classical theorem (the point count of y² = x³ − Dx in terms of the fourth-power character of D; Ireland and Rosen, chapter 18) says the count is Norm(π′ − u), where π′ is the "primary" multiple of the grid point π = z^L − i and u is the fourth-power character of D. Because a ≡ b (mod 2) and L ≥ 4, z^L is a multiple of 4, so π ≡ −i (mod 4) and π′ = iπ always. Then D a fourth power (u = 1) gives Norm(iπ − 1) = Norm(π + i) = Norm(z^L) = (a² + b²)^L. If I have this right, **the plain curve y² = x³ − x always has the right number of points for every prime of the family**, and no search is needed. I got the group structure wrong in round 27, so this is tested on small numbers first.

The routine, if (i) holds: pick x at random until w = x³ − x has Jacobi symbol +1 modulo N; the point (wx, w²) lies on Y² = X³ − w²X, which is the plain curve in disguise when N is prime (no square root needed). Second change: a point need not be good for every prime q dividing a² + b². The primes q for which [e/q]P is a true point are collected, and the proof stands if their full powers in e multiply to more than (N^(1/4) + 1)². The soundness argument is the usual one and does not depend on how the curve was chosen: modulo any prime factor p of N the point's order is a multiple of that product, which cannot exceed (√p + 1)².

**39F.** PASS if all hold: (i) for every prime of the family with L = 4, 8 or 16 among the first 3,000 admissible z per L in a fixed random sample, PARI's point count of y² = x³ − x modulo N equals (a² + b²)^L exactly; (ii) on the 300 probable primes and 300 composites of 39E the new routine gives PROVEN for all 300 primes and for no composite, using 1.5 curves or fewer on average (it was 6.2); (iii) on the six primes of 39D it gives PROVEN for all six with 9 curves or fewer in total (it was 33). Prediction: one curve each almost always; about 10 to 12 minutes per prime at 24,000 digits. If (i) fails the idea is wrong and the old routine stays.

**39F results (2026-12-02, `spiral_proof.py`): PASS.**
- (i) PASS. Of 3,000 sampled z per L, 221 (L = 4), 172 (L = 8) and 81 (L = 16) give primes; for all 474 the curve y² = x³ − x has exactly (a² + b²)^L points (PARI's count).
- (ii) PASS. 300 of 300 probable primes PROVEN with exactly one curve each (1.00 on average; the old routine needed 6.2 and up to 29); none of 300 composites; 7 seconds for all 600.
- (iii) PASS. The six primes of 39D proven again, one curve each: 6 curves in total where the old routine used 33. Each took 807 to 917 seconds (about 14 minutes; I predicted 10 to 12, and the processor was shared with the 46,000-digit hunt and a paper rebuild at the time). Side by side: 15.3 minutes against 1 hour 45 minutes. Processor time in total: 5,204 seconds against 20,844, **4.0 times less**.

What it means. The spiral formula's proof is now one curve multiplication of fixed cost, with no luck involved, and takes about half as long as the search that finds the primes rather than four times as long. This is not a new theorem: it is the classical point count for y² = x³ − Dx applied to our family, and it is in print for special cases (Ruiz Duarte 2017 for p²·16^n + 1; Denomme and Savin 2008 for Fermat numbers). The random curve search of rounds 27 to 30 was my inefficiency; I should have asked which twist is the right one when the neighbour rule was written down in round 29.

## Round 31: a proven prime of about 46,000 digits from the spiral formula (written 2026-12-01, before any run)

Why. The user said to continue in order; this is the step after the first spiral hunt. At L = 8,192 the capacity limit is a² + b² ≤ 507,904, so the numbers have 44,000 to 47,000 digits: longer than our largest proven prime (30,209 digits, of the easy shape) and of the new kind. Same program, `gpu_spiral.py`, nothing changed.

**40A. The sieve at L = 8,192.** The same three checks as 39C (true divisors; nothing missed in a sample of 2,000; share left within a tenth of the factor law's prediction). PASS if all hold.

**40B. A proven prime of at least 44,000 digits.** One batch of 8,192 sieved candidates at L = 8,192, expected to take a little under two hours on the graphics card. PASS if at least one passes and every one that passes is confirmed by GMP's Fermat test to base 3, by PARI's BPSW test, and PROVEN by the curve proof. Prediction: about 3 in the batch (one candidate in about 2,700), so roughly a 1 in 20 chance of none at all, which would be a FAIL by bad luck and would be reported as such. A candidate that passes but cannot be proven is a FAIL of the method.

Amendment (2026-12-02, before the hunt started). "Nothing changed" no longer holds for the processor stage. The first hunt's proofs took 27 to 105 minutes each at 24,000 digits, which at 46,000 digits would be several hours each. The hunt now (a) writes the graphics card's finds to `results/gpu_spiral8192_found.json` before any proof starts, and (b) proves with the routine of 39F (`spiral_proof.prove_fixed`: the plain curve, no search). The search on the graphics card and the sieve are unchanged. When this was written 39F (i) and (ii) had passed and (iii) was still running; if (iii) fails, the finds will be proven again with the old routine and that will be said here. (It passed, about a quarter of an hour after the hunt started.) The first start of this run, with the old routine, was stopped by me one minute in (during the sieve) for this reason; nothing had been found or tested.

### Round 31 results (2026-12-02)

- **40A: PASS.** L = 8,192: 99,720 candidates with a² + b² between 253,952 and 507,904 (numbers of 44,277 to 46,740 digits). The 11,598 primes ≡ 1 (mod 32,768) below 4 × 10^9 struck 58,332 of them, every strike a true divisor; none of 2,000 left standing has such a factor; the share left, 0.4150, matches the predicted 0.4166. 41,388 candidates remain.

- **40B: PASS.** One batch of 8,192 candidates took 100.5 minutes on the graphics card (1.36 tests a second; no unsettled carries). One passed: z = 526 + 24i, N = |z^8192 − i|², **44,589 digits**. GMP's Fermat test to base 3 and PARI's BPSW test both agree, and the curve proof returned PROVEN with one curve in 1,974 seconds (33 minutes). It is the longest proven prime of this project (the previous longest was 30,209 digits, of the easy shape) and the longest from the spiral formula.

  What did not match the prediction. I predicted about 3 primes in the batch and there was 1. With 3 expected, 1 or none turns up about one time in five, so this is within ordinary luck and not evidence that the count is off, but one batch cannot settle it either way: the richness of the formula at this size is measured by one prime only. The time on the graphics card matched ("a little under two hours": 1 hour 40). Record: `results/gpu_spiral8192.json`.

## Round 32: tuning the spiral arithmetic (written 2026-12-02, before any change to the program or any run)

Why. Test 39B failed: the spiral program ran at 1.22 times the roof formula's tests per second, against a pass mark of 1.3 and my prediction of 1.5. The program was never tuned. The user's order puts tuning next.

What I think is wasting time. Counting how many bytes each squaring moves through the card's memory per digit: packing the digits into words (16), six transform passes (96), unpacking (16), carrying (16), and on about half the steps a multiplication by 3 followed by a second carry (32, so 16 on average): about 160 bytes. At the measured speed that is roughly 270 GB a second, about half of what the card's memory can move at all, so memory traffic is probably the limit and not the arithmetic. Three changes, none of which alters the mathematics:

1. Pack the digits inside the first transform pass instead of in a pass of their own.
2. Unpack inside the last pass of the inverse transform.
3. Multiply by 3 inside the carry pass that follows the squaring, so the extra pass and the second carry go.

That brings the count to about 112 bytes per digit. The new routine goes in a new file, `gpu_spiral2.py`; `gpu_spiral.py` stays as it is so that rounds 30 and 31 can be repeated.

**41A. Exact.** At L = 256 and L = 4,096, 200 random digit strings each: one squaring, and one squaring followed by the multiplication by 3, both compared with ordinary arithmetic modulo N. PASS if none differs and no carry is left unsettled.

**41B. Same verdicts as GMP.** The same samples as 39A: 20,000 candidates at L = 16 and 2,000 sieved candidates at L = 256. PASS if no verdict differs from GMP's Fermat test to base 3.

**41C. It finds the proven primes again.** At L = 4,096: the six proven primes of 39D mixed with 250 other sieved candidates. At L = 8,192: the proven prime z = 526 + 24i with 63 other sieved candidates. PASS if every proven prime passes and the tuned routine's verdicts equal the untuned routine's on all 320.

**41D. Faster.** L = 4,096, 8,192 candidates at once, 90 seconds each after a warm-up, each program in a fresh process, all three on the same day: the untuned spiral, the tuned spiral, and the roof formula at the same size (2,496 limbs). PASS if the tuned spiral reaches at least 1.15 times the untuned one AND at least 1.3 times the roof formula (the mark 39B missed). Prediction: 1.2 to 1.35 times the untuned (about 6.2 to 7.0 tests a second). My speed predictions in this project have missed in both directions (1.22 where I said 1.5; 7.1 where I said 2 to 3), so this one is a guess from the byte count. The rate at L = 8,192 is measured too, for information, with no pass mark.

If 41A, 41B or 41C fails, the tuned routine is not used for anything. If only 41D fails, it is recorded as a fail and the faster of the two routines is used from then on. 39B stays a FAIL in the record whatever happens here.

### Round 32 results (2026-12-02)

- **41A: PASS.** L = 256 and L = 4,096, 200 digit strings each: 0 squarings and 0 squarings-then-times-3 differ from ordinary arithmetic modulo N; no carry left unsettled. Largest digit after a step: 1,405 at L = 256 and 660 at L = 4,096, the same size as with the untuned routine.
- **41B: PASS.** L = 16: 20,000 candidates, 0 verdicts differ from GMP (601 primes). L = 256: 2,000 sieved candidates, 0 differ (20 primes). Both are the same counts as 39A.
- **41C: PASS.** L = 4,096: 256 candidates holding the six proven primes of 39D; exactly those six pass, and no verdict differs from the untuned routine. L = 8,192: 64 candidates holding z = 526 + 24i; it alone passes, and no verdict differs. (The runs took 549 s untuned against 326 s tuned, and 2,126 s against 1,401 s. These are small batches with start-up time included, so they are not the speed test; 41D is.)
- **41D: PASS.** L = 4,096, 8,192 candidates at once, 90 seconds each after a warm-up, each in a fresh process, one after another: untuned spiral 5.137 tests a second (19.51 ms per squaring step), tuned spiral **9.365** (10.70 ms), roof formula 4.151 (24.71 ms). The tuned routine is **1.82 times** the untuned (pass mark 1.15) and **2.26 times** the roof formula (pass mark 1.3, the mark 39B missed). For information, at L = 8,192 (about 46,000 digits): 2.330 tests a second tuned against 1.334 untuned, 1.75 times.

  Where my prediction was wrong. I said 1.2 to 1.35 times; it is 1.82. The count of bytes moved fell by about 30%, which on its own allows at most 1.43 times, so the three passes that went were costing more than their share of bytes. I have not measured why (the likely suspects are that each was a separate sweep over memory spread across 8,192 candidates, and that the times-3 step ran a whole extra carry pass); the gain is measured, the explanation is not.

  What it means. A batch of 8,192 candidates of about 24,000 digits now takes about 15 minutes where it took 26, and at 46,000 digits about 59 minutes where it took 100. Nothing about the mathematics or the verdicts changed. This is a comparison with our own programs only, as always. `gpu_spiral2.py` is the routine to use from now on; `gpu_spiral.py` is unchanged. Record: `results/gpu_spiral2.json`.

## What would count as a real speed-up

Only something that raises primes per unit of computing at a fixed size of number. More primes per row, or per formula, is not enough on its own if the same computing spent elsewhere finds just as many.
