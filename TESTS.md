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

## Round 33: the space spiral (written 2026-12-02, before any program was written or run)

The user's idea, in their words: "imagine you start at the bottom and spiral out and there is another spiral going around that one and numbers are on a 3D plane; as the spiral flies through, whole numbers are on flat planes." They asked whether it can be turned into mathematics and tested.

My reading of the picture, which is a choice and could be wrong:

- **The flat planes.** Stack copies of the square grid of whole points (the Gaussian integers), one for each whole number k: level 0 at the bottom, level 1 above it, and so on. That is the third dimension.
- **The first spiral.** For a grid point z, the points z^0, z^1, z^2, ... turn and grow from level to level. Joined up they make a spiral rising from the bottom and widening; it passes through level k exactly at the whole point z^k.
- **The second spiral.** A second grid point w, smaller than z, gives a second, tighter spiral i·w^k, a quarter-turn ahead of the first.
- **The number.** At level L, measure the square of the distance between the two spirals:

      N(z, w) = |z^L − i·w^L|²,   L a power of two, z and w with no common factor, exactly one of them "even" (a + b even).

With w = 1 the second spiral stands still and this is the spiral formula of round 27. So the space spiral contains the old formula and adds two more whole numbers to choose (the coordinates of w), which is what makes it a shape in more dimensions.

Why it might matter. At a fixed L the old formula has a finite list of candidates (the quarter-ring), and the list shrinks as L grows: about 10,000 at L = 32,768. Two more free numbers would make the list practically endless at every size. The questions are whether the good properties survive.

**42A. The factor law.** Claim: every odd prime p dividing N(z, w) is ≡ 1 (mod 4L), or is ≡ −1 (mod 2L) with p² dividing N; the same law as the old formula. Test: 1,000 random admissible pairs (z, w) with w not a unit at each of L = 4, 8, 16, numbers of at most 45 digits, factored completely. PASS if there is no exception. Prediction: pass (I believe this is a theorem: z/w has order exactly 4L modulo any prime factor).

**42B. As rich as the old formula, with far more candidates.** At L = 8, numbers between 10^30 and 10^40. (i) The share of primes among 100,000 random admissible pairs with w not a unit is within 15% of the share among the old formula's candidates (w = 1) in the same range. (ii) The number of admissible pairs in that range, estimated from the sample, is at least 1,000 times the number of old candidates. PASS if both hold. Prediction: pass both; the share should be about equal because the factor law is the same.

**42C. The same fast arithmetic.** Claim: a number modulo N can be written as L digits (each a grid point reduced modulo z) attached to the mixed powers z^k·w^(L−1−k), and two such strings multiply by exactly the same wrap-around product as in the old program (wrap X^L = i); only the carry changes, a carry out of one place entering the next multiplied by w. Tests, in exact Python integers, no graphics card: (i) at L = 8 and L = 16, 200 random pairs of digit strings each, the product computed this way equals the ordinary product modulo N; (ii) a Fermat test to base 3 built on this arithmetic gives the same verdict as GMP on 2,000 candidates at L = 8; (iii) the largest coefficient before carrying, as a multiple of L·|z|², is at most 2 (so the capacity limit is the same as the old program's). PASS if all three hold. Prediction: (i) and (ii) pass; (iii) I am less sure of, because the carry now multiplies by w, and it may only hold when w is much smaller than z.

**42D. Does the proof survive?** The old proof works because the curve y² = x³ − x has (a² + b²)^L points, a number whose factors are known. For the space spiral the four curves y² = x³ − Dx have Norm(π − ε) points with π = z^L − i·w^L and ε = 1, −1, i, −i. Test: 300 primes N(z, w) with w not a unit, 100 to 300 digits. For each, compute the four point counts with PARI and take, in each, the part made of primes dividing (a² + b²)·(c² + d²)·|z − w|²·|z + w|²·|z − iw|²·|z + iw|² (every number we can factor for free). PASS if for every prime at least one of the four counts has such a part larger than (N^(1/4) + 1)². Prediction: FAIL, for nearly all of them: π − ε is not a pure power unless w is a unit, so I expect the proof to be lost and the space spiral to give probable primes only. This test is here to find out, not to pass.

What would make it worth building on: 42A, 42B and 42C(i)(ii) passing. Then the space spiral is the old formula's arithmetic with an endless supply of candidates, and the next step is the graphics card (a small change to the carry in `gpu_spiral2.py`), where the tuned program already tests 2.26 times as fast as the roof formula. If 42D fails as predicted, its primes are probable, not proven, and it competes with the roof formula for the "fastest" slot, not with the proven spiral. What would kill it: an exception in 42A, a prime share clearly below the old formula's, or arithmetic that does not multiply correctly.

Amendment to 42D (2026-12-02, before the program was run). Counting the points of a curve modulo a 300-digit prime with PARI takes minutes per curve, so 1,200 counts are out of reach in one sitting. Instead the four counts are taken from the classical formula (they are N + 1 ± 2P and N + 1 ± 2Q, where π = P + Qi), and that formula is first checked against PARI's own count on 40 smaller primes of the family (about 20 to 40 digits, all four curves each). If that check fails, 42D is not run and that is reported.

### Round 33 results, first part (2026-12-02)

- **42A: PASS.** 1,000 pairs at each of L = 4, 8 and 16, numbers of up to 45 digits, factored completely. Prime factors ≡ 1 (mod 4L): 3,549, 3,184 and 3,023. Prime factors ≡ −1 (mod 2L) dividing twice: 101, 18 and 25. Exceptions: none.
- **42B: PASS.** L = 8, numbers of 10^30 to 10^40. Old formula: 3,147 primes among all 37,064 candidates, share 0.0849 (7.22 times a random number of the same size). Space spiral: 8,315 primes among 100,000 sampled pairs, share 0.0832 (7.31 times); ratio of shares 0.979, inside the 15% allowed. About 1.35 billion admissible pairs fall in the range, 36,465 times as many as the old formula's candidates (pass mark 1,000).
- **42C: FAIL.** (i) Every product whose carry settled was right: 0 of the products at L = 8 and L = 16 differ from ordinary arithmetic. But the carry never settled for 41 of 200 pairs at L = 8 and 26 of 200 at L = 16. (ii) 1,382 of 2,000 Fermat tests did not finish for the same reason. (iii) held: the largest coefficient before carrying was 0.21 × L·|z|², well inside the old program's limit.

  What went wrong. I had flagged the carry as the uncertain part and it is. A carry leaves one place and enters the next multiplied by w/z. When w is small compared with z it shrinks and dies. When w is more than about a third of z it does not shrink fast enough and goes round the ring for ever. A breakdown by size (3,000 more candidates, run as a diagnosis, not a test): no test failed to finish with |w|/|z| below 0.3; 5% did between 0.3 and 0.4; 37% between 0.4 and 0.5; all of them above 0.9. There was not one wrong verdict among the tests that finished, in either direction. So the arithmetic is sound and the carrying rule, as I wrote it, only works for a small second spiral.

**42C′ and 42B′ (written 2026-12-02 after 42C failed and before either was run; the limit 0.2 was chosen from the failure data above, which is why these use fresh random numbers).** Restrict the second spiral to |w| ≤ 0.2·|z|. 42C′: the same three checks as 42C. PASS if all three hold with no carry left unsettled. 42B′: the same two checks as 42B on pairs with |w| ≤ 0.2·|z|. PASS if the share of primes is within 15% of the old formula's and the number of such pairs in the range is still at least 1,000 times the old candidates. Prediction: both pass; the count should be about 4% of the 36,465 found above, so roughly 1,500 times. A better carrying rule (one that tolerates a slightly larger digit instead of passing a carry on) might lift the limit; that is not tested here.

### Round 33 results, second part (2026-12-02)

- **42B′: PASS.** With |w| ≤ 0.2·|z|: 8,276 primes among 100,000 sampled pairs, share 0.0828 against the old formula's 0.0849 (ratio 0.975). About 54 million such pairs in the range, 1,462 times the old formula's candidates.
- **42C′: FAIL, by one candidate.** (i) 0 of 800 products wrong and every carry settled, in at most 3 passes. (iii) held (0.20 × L·|z|²). (ii) 1 of 2,000 Fermat tests did not finish: z = 101 + 43i, w = 3 + 20i (|w|/|z| = 0.18), at squaring 47 of 109. Replayed by hand: after the second pass the carries are all of size 1 and they flip sign on every pass, for ever. The value is right at every moment (each carry step is an exact identity); what fails is my stopping rule, which waits for the carries to become exactly zero. No verdict was wrong.
- **42D: FAIL, as predicted.** The formula for the four point counts agreed with PARI on 40 of 40 smaller primes. For 300 primes of 121 to 284 digits, none has a point count whose freely factorable part is large enough for a proof: that part is N^0.028 at the median and N^0.065 at best, where N^0.5 is needed. The old formula's proof does not carry over.

What round 33 shows so far. Three things about the user's space spiral hold on small numbers: it obeys the same factor law as the old spiral formula (42A), it is just as rich in primes (42B), and it has thousands of times as many candidates at a given size, even when the second spiral is kept small (42B′). Its multiplication is the old program's multiplication, exactly (42C(i), 42C′(i)). Two things do not hold. The carrying rule I wrote does not always stop, more often the larger the second spiral is, and once in 2,000 tests even when it is small (42C, 42C′); that looks repairable, because the numbers are never wrong, only the stopping rule. And the proof is lost (42D), which I think is not repairable: the primes of the space spiral would be probable primes. So it is not a second proven family. It is a candidate for a faster search for probable primes, at sizes where the old spiral runs out of candidates.

Next test, to be written before it is run: a carrying rule with a fixed number of passes (leaving a slightly larger digit instead of chasing a carry for ever), with the final answer flagged for a processor re-check if it has not settled; pass marks on verdicts at L up to about 1,000 and on how many answers get flagged.

## Round 34: the space spiral, repairs and variations (written 2026-12-02, before the program was written or run)

The user asked to work on the space spiral and look for improvements and variations. Six tests, all on small numbers on the processor. Throughout, "richness" means: primes found, divided by the number a random number of the same sizes would give (the sum of 1/ln N over the candidates).

**43A. A carrying rule that always stops.** New rule: at most 3 carry passes after each multiplication; a carry still pending after the third pass is added to the next place and left there (a slightly larger digit, same value). At the very end, after subtracting 1, up to 8 passes; the verdict is "probable prime" if the carries settled and every digit is zero, "composite" if they settled and some digit is not zero, and "flagged" if they did not settle. A flagged number is handed to the processor for an ordinary test. With |w| ≤ 0.2·|z|: 2,000 candidates at L = 8, 300 at L = 64, 60 at L = 256, compared with GMP's Fermat test to base 3. PASS if no unflagged verdict differs from GMP at any L, at most 1% are flagged at each L, and at least one probable prime is found at each L. Prediction: pass. The risk I see: flags may grow with L, because a longer ring has more places for the flip-flop to start.

**43B. How large can the second spiral be?** The same rule at L = 8 (3,000 candidates) and L = 64 (500), with |w|/|z| anywhere from 0 to 0.9, sorted into bands of width 0.1. This is a measurement with one pass mark: PASS if there is a band at or above 0.4 in which no unflagged verdict is wrong and at most 5% are flagged, at both values of L. Prediction: uncertain. I expect wrong "composite" verdicts to appear above about 0.3, because there a string of small digits can stand for zero in more than one way.

**43C. A sieve for a fixed second spiral.** For a prime p ≡ 1 (mod 4L) and a fixed w, p divides N(z, w) exactly when z lies on one of 2L lines modulo p: a + b·J ≡ r·(c + d·J), where r runs over the roots of r^(2L) = −1 and J = r^L. Test at L = 8 with w = 2 + i, every admissible z with 1 ≤ a ≤ 300 and 0 ≤ b ≤ 300 and |w| ≤ 0.2·|z|, and every prime p ≡ 1 (mod 32) below 100,000. PASS if (i) every candidate the sieve strikes is divisible by the prime that struck it, (ii) no candidate left standing has a prime factor ≡ 1 (mod 32) below 100,000 (all of them checked), and (iii) the share left standing is within 10% of the product over those primes of 1 − (2Lp − L²)/p², the same prediction as for the old formula. Prediction: pass.

**43D. Is the quarter-turn the right twist?** The same shape without the i: N = |z^L + w^L|². Its factor law should be weaker (p ≡ 1 modulo 2L instead of 4L), so it should be poorer. Test at L = 8, numbers of 10^30 to 10^40, 100,000 random admissible pairs with |w| ≤ 0.2·|z|. PASS (meaning the quarter-turn is the right choice) if the richness of the plain version is at most 0.8 times the richness of the space spiral measured the same way. Prediction: pass, by a wide margin.

**43E. The triangular grid.** The same idea on the grid of Eisenstein integers (points a + b·ω with ω a cube root of 1, a honeycomb pattern), with a sixth of a turn in place of the quarter-turn: N = Norm(z^L − ζ·w^L), ζ = 1 + ω (a sixth root of 1), L a power of two. Claimed factor law: p ≡ 1 (mod 6L), or p ≡ −1 (mod 3L)-type primes dividing twice. Tests at L = 8: (i) 1,000 random pairs with numbers of at most 45 digits, factored completely: every prime factor p > 3 satisfies p ≡ 1 (mod 6L), or divides N at least twice; (ii) richness on 100,000 random pairs with numbers of 10^30 to 10^40 and |w| ≤ 0.2·|z|. PASS if (i) has no exception and the richness in (ii) is within 15% of the square grid's. Prediction: pass; I expect the two grids to be about equally rich, because the same share of all primes is allowed in each.

**43F. Four dimensions: two spirals turning in two planes at once.** The eighth roots of unity give a grid with four coordinates (numbers a + b·θ + c·θ² + d·θ³ with θ⁴ = −1). A point of it turns in two planes at once when it is raised to powers, which is the closest thing in mathematics to a spiral winding round a spiral. N = Norm(α^L − θ), a whole number of degree 4L in the four coordinates; claimed factor law p ≡ 1 (mod 8L) for primes dividing once. Tests at L = 4 (so the numbers have the same degree as the square grid's at L = 8): (i) 1,000 random α with numbers of at most 45 digits, factored completely: every prime factor dividing N exactly once is ≡ 1 (mod 32); (ii) richness on up to 100,000 random α with N between 10^30 and 10^40. PASS if (i) has no exception and the richness in (ii) is at least 0.85 times the square grid's at L = 8. Prediction: pass on both, with richness about equal; and I expect its arithmetic to be worse (four coordinates must share one transform word), which is not tested here.

Note on the samples for 43A and 43B (written with the tests, before any run). Primes are rare at L = 64 and L = 256 (a few in a hundred), so a plain random sample could hold none and the test would say nothing about missed primes. At L = 64 and L = 256 the sample is therefore built to contain known primes: candidates are drawn at random, GMP is asked about each, and drawing continues until the sample holds at least 10 probable primes at L = 64 (among 300) and at least 5 at L = 256 (among 60); the rest are composites in the order drawn. For 43B the bands are filled evenly (the same number of candidates in each band), again with at least 3 probable primes in each band at L = 64.

What would be worth building on: 43A passing (then the graphics-card version is a small change to the tuned program) together with 43C (then it has a sieve). 43B decides how many times more candidates there are. 43D to 43F are a map of the neighbourhood: they say whether a different twist or a different grid is richer than what we have.

### Round 34 results (2026-12-02)

- **43A: PASS.** With the capped carry and |w| ≤ 0.2·|z|: L = 8, 2,000 candidates (214 probable primes); L = 64, 300 candidates (10 primes); L = 256, 60 candidates (5 primes, numbers of about 900 digits). Wrong verdicts: 0 at every L. Flagged: 0 at every L. The flip-flop that broke 42C′ no longer matters, because the rule stops after three passes and the value is unchanged.
- **43B: PASS.** No wrong verdict in any band at either L, in either direction (2,006 candidates at L = 8 and 504 at L = 64). Flagged at L = 8: none up to 0.4; 3 of 334 from 0.4 to 0.5; 24 from 0.5 to 0.6; 40 from 0.6 to 0.7; 267 from 0.7 to 0.8; all 334 from 0.8 to 0.9. At L = 64: none up to 0.5, then 2, 2, 3 and 3 of 56. So the band 0.4 to 0.5 works at both sizes, and below 0.4 nothing was flagged at all. One change to the test program after its first run: with w nearly as large as z the digits grew past what the test's arithmetic can hold and it crashed; I made it count that as "flagged" and ran the whole test again. Where my prediction was wrong: I expected wrong "composite" verdicts above 0.3. There were none; the rule fails safe, by flagging.
- **43C: PASS.** L = 8, w = 2 + i: 36,081 candidates, 599 primes ≡ 1 (mod 32) below 100,000. 22,951 struck, none with a wrong factor; 13,130 left, none with a missed factor; share left 0.3639 against 0.3623 predicted.
- **43D: PASS on its mark, but for a reason I had wrong.** With the quarter-turn: 8,382 primes in 100,000, richness 7.38. Without it: 0 primes in 100,000. Not "poorer": never prime. z^L + w^L always splits as (z^(L/2) + i·w^(L/2))·(z^(L/2) − i·w^(L/2)) on this grid, because −1 is a square there, so the number is always a product of two space-spiral numbers of half the power. I predicted a weaker factor law; the truth is simpler and I should have seen it before running anything. It does settle the question: the quarter-turn is not a choice, it is the only version that can be prime.
- **43E: PASS.** Triangular grid, L = 8: factor law with no exception in 1,000 fully factored numbers (3,074 prime factors ≡ 1 (mod 48); 58 others, each dividing at least twice). Richness 7.29 against the square grid's 7.38, ratio 0.99.
- **43F: PASS.** Four dimensions, L = 4: every prime factor dividing once is ≡ 1 (mod 32), no exception in 1,000 fully factored numbers. Richness 7.14 against 7.22 for the square grid at L = 8, ratio 0.99.

What round 34 shows. The space spiral's arithmetic now works: with a carry that stops after three passes there was no wrong answer in 4,870 tests, and nothing even needed a second look while the second spiral is under 0.4 of the first (43A, 43B). It has a sieve that behaves exactly like the old one (43C). With |w| up to 0.4·|z| it has roughly 6,000 times as many candidates as the old formula at the same size (0.16 of the 36,465 measured in 42B). The variations are a flat landscape: the triangular grid and the four-dimensional grid are as rich as the square grid to within 1%, no better and no worse, so there is no reason to leave the square grid, whose program already exists. And the quarter-turn turned out to be forced.

What has not been shown: anything on the graphics card, anything above about 900 digits, and whether any of this is new (a literature search is running). The proof is still lost (42D), so these would be probable primes.

## Round 35: sizes between the bands, on the triangular grid (written 2026-12-02, before any run)

Why. The proven spiral formula only exists where L is a power of two, which is why its sizes come in separate bands (about 24,000 digits, then about 46,000, with nothing between). On the square grid that is forced: with a factor 3 in L the number always splits. On the triangular grid the turn is a sixth, and I think a factor 3 in L is then allowed. If so, L = 3·2^k gives proven primes at the sizes between the bands (for instance L = 6,144, about 35,000 digits).

One spiral only (w = 1), so that the proof can survive: N(z) = Norm(z^L − ζ), z on the triangular grid, ζ a sixth root of 1, L = 6, 12 or 24.

**44A. The factor law with a 3 in L.** 1,000 random z at each of L = 6, 12, 24, numbers of at most 45 digits, factored completely. PASS if every prime factor above 3 is ≡ 1 (mod 6L), or divides N at least twice, and at least 20 of the 3,000 numbers are prime (so the shape does not always split). Prediction: pass.

**44B. The proof with a 3 in L.** For 40 primes N(z) at L = 6 and 40 at L = 12, of 15 to 40 digits: count the points of the six curves y² = x³ + D (D running over the six classes) with PARI. PASS if for every prime one of the six counts is exactly Norm(z)^L, the number whose factors we know. Prediction: pass.

Already known to me before running, and not tested here: the program's transform cannot do this as it stands. A length with a factor 3 and a sixth-turn needs a root of unity of order 9·2^k, and the prime our transforms use (2^64 − 2^32 + 1) has only one factor 3 in p − 1. So even if both tests pass, the graphics-card version needs either a different transform prime or a product of twice the length. This round only asks whether the mathematics allows the in-between sizes.

### Round 35 results (2026-12-02)

- **44A: FAIL on the letter; the law itself held.** L = 6: 1,000 numbers, 3,426 prime factors ≡ 1 (mod 36), 29 others each dividing at least twice, no exception; 47 primes. L = 12: 1,000 numbers, 2,975 factors ≡ 1 (mod 72), 61 others dividing at least twice, no exception; 90 primes. L = 24: only 226 numbers exist below 45 digits (the grid points have to be tiny), so the 1,000 the test asked for could not be drawn; on those 226 there was no exception (694 factors ≡ 1 (mod 144)) and 18 are prime. The fail is my test design: I asked for more numbers at L = 24 than there are. No exception in 2,226 numbers, and 155 primes, so the shape does not split.
- **44B: PASS.** 40 of 40 primes at L = 6 and 40 of 40 at L = 12 have one of the six curves with exactly Norm(z)^L points.

What it means. On small numbers the mathematics allows it: on the triangular grid the proven spiral formula works with a factor 3 in L, with the same kind of factor law and the same kind of proof. That would put proven primes at the sizes between the bands (about 18,000, 35,000, 69,000 digits). What stands in the way is the program, as noted above: our transform's prime cannot do a length with a factor 3 and a sixth-turn, so this needs a different transform prime or a product of twice the length. Nothing here has been run on the graphics card, and the triangular grid has no graphics-card program at all yet.

## Round 36: bending the space spiral (written 2026-12-02, before the program was written or run)

The user asked for three kinds of change: (1) adjust the spiral curves, (2) put pi into the equation at different points, (3) make the curve of one spiral change relative to other things. Each idea below is one concrete reading; there are others.

One measure for all of them, at numbers of 10^30 to 10^40 and power 8 (or the nearest equivalent): **richness**, primes found divided by what random numbers of the same sizes would give. The space spiral scores about 7.4. Each variation is also checked for the factor law: the share of its numbers that have a prime factor below 1,000 breaking the law (dividing exactly once and not of the allowed kind). For the space spiral that share is 0.

**The one pass mark, for every variation: PASS if its richness is at least 0.85 times the space spiral's measured the same way, and no number in its sample breaks the factor law.** A pass means the change costs nothing; a fail means the change damages the shape. Up to 100,000 numbers each, fewer where the variation does not have that many in the range. My prediction is given for each, before any run.

Group 1, adjusting the curves.
- **45A. Unequal heights.** The second spiral stops at half the height: N = |z^8 − i·w^4|². Prediction: FAIL, richness between 1 and 3. The factor law comes from z/w having an exact order; with different powers there is no such thing.
- **45B. One spiral moved sideways.** N = |z^8 − i·w^8 − 1|². Prediction: FAIL, the same way.
- **45C. A turn that is not a whole fraction of a circle.** Turn the second spiral by the angle of (2 + i)/(2 − i), about 53°: N = Norm((2 − i)·z^8 − (2 + i)·w^8). Prediction: FAIL.
- **45D. Does the direction of the first spiral matter?** The space spiral itself, sorted by the direction of z into six equal fans between 0° and 90°. PASS if every fan's richness is within 15% of the whole. Prediction: pass (no direction is special).

Group 2, pi.
- **45E. Pi as the angle.** A turn of pi/2 radians is the quarter-turn we already use; pi/3 is the triangular grid (43E), pi/4 the four-dimensional grid (43F), and a turn of pi itself is the version that always splits (43D). Two new ones: a turn of pi/6 (twelfth roots of 1, a four-coordinate grid) and of pi/5 (tenth roots of 1, another four-coordinate grid), each with power 4 so that the numbers have the same degree. Their own factor laws: allowed primes ≡ 1 (mod 48) and ≡ 1 (mod 40). Prediction: PASS for both, richness about 7.
- **45F. Pi as a multiplier.** N = the whole part of pi × |z^8 − i·w^8|². Prediction: FAIL, richness about 1: rounding throws the structure away.
- **45G. Grid points read from the digits of pi.** z = (digits 1 to 3) + (digits 4 to 6)·i, w = (digits 7, 8) + (digits 9, 10)·i, then the same starting one digit later, and so on through the first three million digits, keeping the admissible pairs with |w| ≤ 0.4·|z| in the size range. Prediction: PASS, richness about 7.4: the digits of pi are just a way of picking points, and the shape does the work.
- **45H. The second spiral is the first, shrunk by pi.** w = z/pi rounded to the nearest grid point. Prediction: PASS, about 7.4; it is a slice of the space spiral with the second spiral always about 0.32 of the first.

Group 3, one curve changing relative to another.
- **45I. The second spiral is the mirror image of the first.** w = the reflection of z (a − bi). Prediction: FAIL with no primes at all: I work it out as N = 2·(u − v)², where z^8 = u + vi, always twice a square.
- **45J. The second spiral starts at the neighbouring grid point.** w = z + 1. Prediction: PASS, about 7.4 (it obeys the factor law), but useless for the fast arithmetic, which needs w well under half of z.
- **45K. A spiral whose step changes at every level.** Replace z^8 by z·(z+1)·(z+2)···(z+7), second spiral standing still: N = |z(z+1)···(z+7) − i|². Prediction: FAIL, richness between 1 and 3.
- **45L. The same for the second spiral.** N = |z^8 − i·w(w+1)···(w+7)|². Prediction: FAIL.

Added after the first run and before running it (2026-12-02): **45B′. One spiral moved sideways, done properly.** 45B gave no primes at all, for a trivial reason I should have seen: moving by 1 makes every number even. The fair version moves by 1 + i, which keeps the numbers odd: N = |z^8 − i·w^8 − (1 + i)|². Same pass mark. Prediction: FAIL, richness between 1 and 3.

### Round 36 results (2026-12-02)

The space spiral itself, measured the same way: 5,448 primes in 65,004 numbers, richness 7.38, none breaking the factor law.

| Test | Change | Richness | Share of the space spiral | Break the factor law | Verdict | I predicted |
|---|---|---|---|---|---|---|
| 45A | Unequal heights | 4.30 | 0.58 | 44,711 of 100,000 | FAIL | FAIL, but 1 to 3 |
| 45B | Moved sideways by 1 | 0 | 0 | all | FAIL | FAIL |
| 45B′ | Moved sideways by 1 + i | 2.52 | 0.34 | 46,937 of 64,633 | FAIL | FAIL |
| 45C | A turn of about 53° | 2.51 | 0.34 | 32,294 of 43,202 | FAIL | FAIL |
| 45D | Direction of the first spiral | 6.97 to 7.65 across six fans (7.40 together) | | none | PASS | PASS |
| 45E | A turn of pi/6 | 6.31 | 0.86 | none | PASS | PASS |
| 45E | A turn of pi/5 | 5.88 | 0.80 | none | FAIL | PASS |
| 45F | Multiplied by pi, rounded down | 1.04 | 0.14 | 54,185 of 60,781 | FAIL | FAIL |
| 45G | Grid points from the digits of pi | 7.26 | 0.98 | none | PASS | PASS |
| 45H | Second spiral = first shrunk by pi | 7.22 | 0.98 | none | PASS | PASS |
| 45I | Second spiral = mirror image | 0 | 0 | all | FAIL | FAIL |
| 45J | Second spiral at the neighbouring point | 7.35 | 1.00 | none | PASS | PASS |
| 45K | First spiral's step changes every level | 6.16 | 0.83 | 32,672 of 73,276 | FAIL | FAIL, but 1 to 3 |
| 45L | Second spiral's step changes every level | 1.45 | 0.20 | 53,124 of 64,898 | FAIL | FAIL |

Where I was wrong, and what I had not seen.
- **45A (unequal heights) is richer than I said, 4.30, and I gave the wrong reason.** z^8 − i·w^4 is (z²)^4 − i·w^4: a space spiral of power 4 whose first point happens to be a square. So it does have a factor law, the weaker one of power 4, and the richness of power 4. Unequal heights do not destroy the shape; they drop it to the lower of the two heights.
- **45B was a badly made test.** Moving by 1 makes every number even, so "no primes" says nothing. 45B′ is the fair version and fails in the ordinary way (2.52).
- **45E, a turn of pi/5, fails where I predicted a pass (5.88, 0.80 of the space spiral), and a turn of pi/6 only just passes (6.31).** Both obey their factor laws with no exception. They are poorer because their smallest allowed primes are smaller (41 is allowed at pi/5; the square grid's smallest is 97). With the earlier rounds the picture for "pi as the angle" is: pi/2 gives 7.4, pi/3 gives 7.3, pi/4 gives 7.1, pi/6 gives 6.3, pi/5 gives 5.9, and a turn of pi itself always splits.
- **45K (a step that changes every level) is much richer than I predicted, 6.16 against "1 to 3", though it has no factor law.** A product of eight neighbouring grid points is divisible by every small prime, so that product minus i is divisible by none of them. That is a different source of richness from the space spiral's: it dodges the small primes by construction, the way "a product of consecutive numbers, plus one" does. It misses the pass mark narrowly (0.83) and breaks the factor-law condition, so it is a FAIL as written, but it is the one result of this round I did not expect.
- **45L's low figure is partly an artefact:** a product of consecutive grid points is always "even", so half of its numbers are even.

What round 36 shows. The shape is rigid. Changes that keep the two spirals as exact powers of whole grid points, with the same height and a turn that is a whole fraction of a circle, keep everything (45D, 45G, 45H, 45J); it does not matter how the points are chosen, by direction, from the digits of pi, or by tying one spiral to the other. Changes that break that exactness lose the factor law and most of the richness (45B′, 45C, 45F, 45L). Pi has exactly one natural place in the equation: as the angle between the spirals. The quarter-turn is pi/2, and each other whole fraction of pi is another grid, none richer than the square one. Anywhere else pi has to be rounded, and rounding gives ordinary numbers (45F).

## Round 37: two threads from round 36 (written 2026-12-02, before the program was written or run)

The user picked two of round 36's variations to explore: the second spiral starting at the neighbouring point, and the first spiral whose step changes every level, and asked how the second one works.

**Thread 1: neighbours.**

- **46A. All four neighbours.** w = z + 1, z − 1, z + i, z − i. Every grid point z then gives four numbers, each admissible without any condition. At power 8, numbers of 10^30 to 10^40, for each of the four: PASS if richness is within 15% of the space spiral's (7.38) and no number breaks the factor law. Prediction: pass for all four.
- **46B. Locked spirals: the first starts next to three times the second.** z = 3w + 1. The second spiral is then always about a third of the first, small enough for the fast arithmetic, and I claim every grid point w gives an admissible pair. PASS if (i) every w with 1 ≤ a ≤ 100, 0 ≤ b ≤ 100 gives an admissible pair, (ii) richness at power 8 is within 15% of 7.38 with no number breaking the factor law, and (iii) with the capped carry of 43A, no verdict differs from GMP and at most 1% are flagged, on 2,000 candidates at power 8 and 300 at power 64 (built to hold at least 10 probable primes). Prediction: (i) and (ii) pass; (iii) probably, a ratio of one third is inside the clean zone found in 43B.

**Thread 2: the step-changing spiral.** N = |z·(z+1)·(z+2)···(z+m−1) − i|², m steps.

How I think it works, to be tested: among any m neighbouring grid points in a row, one is a multiple of each small prime (of 1 + i, of the two primes above 5, and so on, whenever the row is long enough to cover every remainder). So the product is a multiple of that prime, and the product minus i is not. The number dodges those primes by construction.

- **46C. The dodge.** 100,000 numbers with 8 steps, 10^30 to 10^40. PASS if none is divisible by 2 or by 5, and for each of 3, 7, 13 and 17 the share divisible is lower than among plain sums of two squares a² + b² of the same sizes. Prediction: pass.
- **46D. More steps, more dodging.** Richness for 2, 4, 8, 12 and 16 steps (sizes chosen so each has at least 1,500 numbers; the exact ranges are in the program). PASS if richness rises at every stage from 2 to 16 steps. Prediction: pass; I expect about 2, 4, 6, 7, 8.
- **46E. A patch instead of a row.** Nine points in a 3 by 3 block around z instead of nine in a row. A block covers every remainder modulo 3 as well, which a row does not. PASS if the block's richness is at least 1.1 times the row's. Prediction: pass.
- **46F. A proof for free?** For the space spiral with two spirals the proof was lost. Here the product itself is a number whose factors are all small and known, and one of the four curves y² = x³ − Dx should have exactly Norm(product) points. Test: 100 primes with 8 steps, 15 to 40 digits; count the points of the four curves with PARI. PASS if for every prime one of the four counts equals Norm(z)·Norm(z+1)···Norm(z+7). Prediction: pass. If it does, the step-changing spiral has what the two-spiral version lacks, a proof costing one curve multiplication, and lacks what that one has, the fast multiplication.
- **46G. A known corner.** Starting at z = 1 the product is an ordinary factorial and N = (m!)² + 1. PASS if the m ≤ 80 for which this is prime are exactly the ones in the published list (OEIS A046029, to be read from the OEIS page, not from my memory). Also listed, with no pass mark: the same for the starting points 1 + i and 2 + i.

### Round 37 results (2026-12-02)

Thread 1, neighbours.
- **46A: PASS.** Richness 7.35, 7.38, 7.37 and 7.35 for w = z + 1, z − 1, z + i, z − i (about 5,900 primes in 68,000 numbers each); none breaks the factor law. Every grid point gives four candidates with no condition to meet.
- **46B: PASS.** (i) All 10,100 grid points w give an admissible pair with z = 3w + 1. (ii) Richness 7.18 (693 primes in 8,211), none breaking the factor law. (iii) With the capped carry: 2,000 candidates at power 8 (178 probable primes) and 300 at power 64 (10 probable primes): no wrong verdict, none flagged.

Thread 2, the step-changing spiral.
- **46C: FAIL on the letter, and the dodge is stronger than I said.** Of 100,000 numbers with 8 steps, none is divisible by 2, 3, 5, 7, 11, 13, 19, 23, 29 or 41. I had predicted "none" only for 2 and 5 and "fewer" for the others. The fail: 17 divides 11.8% of them, against 11.5% of plain sums of two squares, so not fewer; and 37 divides 10.5%, twice the plain rate. My explanation (a row of neighbours always contains a multiple of the prime) is the whole story only for 2 and 5. For the others the true reason is finer: the equation "product = i" has no solution at all modulo 3, 7, 11, 13, 19, 23, 29, 41, and where it does have solutions (17, 37) it has several. The primes that can divide are few but each bites harder.
- **46D: PASS.** Richness 2.93, 4.55, 6.29, 6.69 and 9.03 for 2, 4, 8, 12 and 16 steps (the last from 238 primes in 2,590 numbers, so good to about ±7%). With 16 steps it is above the space spiral's 7.38 at power 8, but that is not like for like: 16 steps makes a number of twice the degree.
- **46E: FAIL.** Nine in a row: 5.58. Nine in a 3 by 3 block: 5.96. Ratio 1.07, below the 1.1 asked. The block does cover 3, but it lets 7, 11 and 23 divide, which the row never does.
- **46F: PASS.** For 100 of 100 primes (18 to 36 digits), one of the four curves y² = x³ − Dx has exactly Norm(z)·Norm(z+1)···Norm(z+7) points. So the number of points is a product of small numbers that are known in advance, which is what a proof needs.
- **46G: PASS.** Starting at 1 the primes come at m = 0, 1, 2, 3, 4, 5, 9, 10, 11, 13, 24, 65, 76, exactly the published list (OEIS A046029, read from the page). Starting at 1 + i: m = 0, 2, 4, 56, 69. Starting at 2 + i: m = 0, 2, 4, 11, 30, 46, 48.

What round 37 shows.
- The neighbour idea is sound but its natural form is the locked one. With z = 3w + 1 there is a single free grid point, every point gives a candidate, the richness is the space spiral's, and the fast arithmetic works with nothing flagged. That is the form to take to the graphics card.
- The step-changing spiral is a different animal. It has no factor law, yet no prime below 17 ever divides it, its richness grows with the number of steps, and it has a proof for free, the thing the two-spiral version lost. What it lacks is the fast multiplication: it would have to be tested with general-purpose arithmetic, as factorial primes are.
- It is partly known ground. Starting at 1 it is the published sequence (m!)² + 1, and the OEIS page for that sequence links a discussion titled "Gaussian primorial and factorial primes" (Oakes, Walker and Broadhurst), which I have not read. So products of neighbouring grid points have been looked at before; whether in this exact form, with a moving start and the curve proof, I do not know.

## Round 38: a proof for the step-changing spiral (written 2026-12-02, before the program was written or run)

The user asked for the proof to be built. N = |z·(z+1)···(z+m−1) − i|², with m at least 8.

The argument. Call the product P. Among 8 neighbouring grid points enough are "even" that P is a multiple of 4, so π = P − i leaves −i on division by 4, exactly as z^L − i does in the spiral formula. By the same classical theorem as in round 30, if N is prime the plain curve y² = x³ − x then has exactly Norm(P) = Norm(z)·Norm(z+1)···Norm(z+m−1) points. Every factor of that is a small number we can factor at once. So: take a point on the curve, check that multiplying it by the known order gives the zero point, and that for enough of the prime factors q of the order, multiplying by (order ÷ q) does not, with the "does not" checked against every possible factor of N at once (a greatest common divisor equal to 1). When the prime powers that pass multiply to more than (N^(1/4) + 1)², N is prime. No curve has to be searched for and nothing hard has to be factored. Because there can be thousands of prime factors q, they are checked together by splitting them into halves again and again, so the cost is a dozen or so curve multiplications, not thousands.

One limit seen in advance: the order that a single point can show is Norm(P) divided by the largest whole number dividing P. When z is an ordinary whole number (z = 1 gives factorials) that leaves just under the amount the theorem needs, so the routine will answer "too small" there. With z off the real line there is room to spare.

**48A. Right on small numbers.** 300 primes N(z, m) of 100 to 300 digits with m = 8, 16 or 24, and 300 composites of the same shape and sizes. PASS if all 300 primes are PROVEN, no composite is, and PARI's own general proof (`isprime`) agrees on 30 of the primes taken at random. Prediction: pass.

**48B. A proven prime of at least 3,000 digits.** m = 600 steps, z over small grid points off the real line, candidates tested with GMP on the processor. PASS if a number is found that passes GMP's Fermat test to base 3 and PARI's BPSW test and is PROVEN by the routine. Prediction: pass, in a few minutes.

**48C. A proven prime of at least 8,000 digits.** m = 1,500 steps. PASS if one is found and PROVEN using at most one hour of wall-clock time on this PC's processor (10 processes for the search). Prediction: pass; I expect about one candidate in 1,300 to be prime and the proof to take 5 to 15 minutes.

What cannot be checked here: a second, independent proof of the big ones. General provers take days at these sizes, which is the reason a built-in proof is worth having. The independent evidence for 48B and 48C is the two probable-prime tests.

### Round 38 results (2026-12-02)

- **48A: PASS.** 300 of 300 primes of 100 to 300 digits PROVEN, each at the first attempt; 0 of 300 composites PROVEN; PARI's general proof agrees on 30 of 30. (The first run stopped inside PARI for lack of memory at 300 digits; I gave PARI more memory and ran the whole test again. The proof routine was not changed.)
- **48B: PASS.** With 600 steps the numbers starting in column 0 have only about 2,800 digits, so the search starts at the first column that gives 3,000 (a = 60 onwards); that is still "small grid points off the real line", but it is a detail I had not worked out when writing the test. After 821 candidates (26 seconds on 10 processes): z = 87 + 21i, **N = |z(z+1)···(z+599) − i|², 3,041 digits**, passes GMP's Fermat test to base 3 and PARI's BPSW test, and is PROVEN at the first attempt in 21 seconds: 399 of the 400 prime powers in the order were shown, amounting to N^0.689 where N^0.5 is needed. (One display bug fixed between the first and second run: my progress line tried to take an ordinary logarithm of a 2,000-digit number. The search found the same prime both times.)
- **48C: PASS.** 1,500 steps. After 2,355 candidates (16.6 minutes on 10 processes): z = 58 + 35i, **N = |z(z+1)···(z+1499) − i|², 8,448 digits**, passes GMP's Fermat test and PARI's BPSW test, and is PROVEN at the first attempt in 334 seconds (1,029 of 1,031 prime powers shown, N^0.741). Total 22.3 minutes, inside the hour. I predicted one prime in about 1,300 candidates; it took 2,355, within ordinary luck but on the slow side.

Literature search for rounds 37 and 38 (2026-12-02; a separate agent; report in `research/12_step_spiral_prior_art.md`; about 30 searches, OEIS and PrimePages read, several papers seen only as abstracts or snippets, forums not reached).
- The corner z = 1 is well known: (m!)² + 1, OEIS A046029, proven up to 1,187,715 digits (m = 127,162, 2025) by the ordinary N − 1 method, which needs no curve there because N − 1 = (m!)² is already factored.
- A correction to round 37: the "Gaussian primorial and factorial primes" digest linked from that OEIS page (Oakes, Walker, Broadhurst, 2010) contains no Gaussian integers; it is about (n!)² + 1 and relatives. I had not read it and wrote that products of neighbouring grid points "have been looked at before" on the strength of its title. What does exist is a small set of Gaussian primorial primes (OEIS A106377 and neighbours, 2005: a product of Gaussian primes ± 1 or ± i), with no proof method given.
- The family with a moving start off the real line, Norm(z(z+1)···(z+m−1) − i): NOT FOUND in this search.
- The proof method: PARTLY known. Proving N = Norm(π) prime from a full factorisation of π − 1 with a curve having complex multiplication is the framework of Abatzoglou, Silverberg, Sutherland and Wong (2016); the curve y² = x³ − x is used for special sequences in Gross (2005), Denomme and Savin (2008), Tsumura and Ruiz Duarte; the idea goes back to Bosma (1985) and the Chudnovskys (1986). Those cover fixed forms (powers of 2 or 5). The agent reports that the 2016 authors say they know no systematic way of producing numbers with π − 1 highly factored; I have not checked that sentence in the paper myself.
- What this supports: the parts are known; this combination was not found. That is not a claim that it is new.

## Round 39: pushing the step-changing spiral (written 2026-12-02, before the programs were written or run)

The user asked whether a graphics-card program can be made for the step-changing spiral, and to improve, speed up and tune it and see how far it goes.

What limits it today. Each candidate is tested by GMP on the processor, and nothing is sieved beyond trial division by the primes below 20,000. Two things can change that.

**49A. A sieve on the graphics card.** For a prime p ≡ 1 (mod 4) and J a square root of −1 modulo p, p divides N(z, m) exactly when the product of the m neighbouring points, taken modulo p with i replaced by J, equals J. All the windows in a block of starting columns share most of their factors, so one pass along each row finds every hit. Test on the candidates of 48B (600 steps, columns 60 to 459, rows 1 to 40: 16,000 candidates), with every prime ≡ 1 (mod 4) below 10^7. PASS if (i) every candidate struck is divisible by the prime that struck it, (ii) no candidate left standing has a prime factor ≡ 1 (mod 4) below 10^7, checked on all of them, and (iii) the known prime z = 87 + 21i is left standing. Prediction: pass.

**49B. What the sieve is worth.** Same candidates. PASS if the number left standing after sieving to 10^7 is at most 0.7 of the number left by trial division to 20,000 (the search of 48B), so that at least 3 in 10 Fermat tests are saved. Prediction: about 0.6, from the usual rule that the survivors thin out like 1/ln(depth). Also recorded, no pass mark: the share left at 10^8.

**49C. General arithmetic on the graphics card.** The number has no special shape to exploit, so the test needs ordinary modular multiplication for an arbitrary odd number: Montgomery's method with our exact transform for the three big products in each step. This is a new kernel. PASS if (i) for 200 random odd numbers of about 3,000 digits and 200 of about 8,000, one Montgomery squaring on the card equals the same thing computed with ordinary whole numbers; and (ii) a Fermat test to base 3 on the card gives the same verdict as GMP on 500 sieved step-changing candidates of about 3,000 digits, at least 2 of them probable primes. Prediction: pass, after some debugging.

**49D. Is the card faster than the processor?** Sieved candidates of about 8,000 digits (1,500 steps). Tests per second on the card, against GMP on 10 processes, each timed for at least 60 seconds. PASS if the card is at least 3 times as fast. Prediction: 4 to 8 times, from the roof program's speed at this size divided by three (three big products per step in place of one). This is a guess; the roof program at this size uses a different multiplication.

**49E. How far.** With whatever passes above: a proven prime of at least 20,000 digits. PASS if one is found, passes GMP's Fermat test and PARI's BPSW test, and is PROVEN, within 3 hours of wall-clock time in total. Prediction: pass if 49C and 49D pass; on the processor alone it would take about an hour and a half of search.

Seen while planning this, not tested here: a different route to the same goal. The old spiral formula has the proof and the fast arithmetic and is limited only by how big a grid point fits in one transform word. Carrying each digit in two words (one for each square root of −1 modulo the transform prime) would let the grid point be about 30,000 times larger at the same cost per digit, which would give the proven spiral an endless supply of candidates and any size, not just bands. That is a separate round.

### Round 39 results (2026-12-02)

- **49A: PASS.** 16,000 candidates, 332,180 primes ≡ 1 (mod 4) below 10^7, 17 seconds on the card (`gpu/gpu_step_sieve.py`). 8,683 struck, none with a wrong factor; 7,317 left, none with a missed factor; the known prime z = 87 + 21i is left standing.
- **49B: PASS.** Trial division to 20,000 leaves 11,714 of the 16,000; the sieve to 10^7 brings that to 7,180, ratio 0.61 (I predicted 0.6). To 10^8 (2.9 million primes, 46 seconds): 6,284, ratio 0.54.
- **49C: PASS, at the first attempt.** `gpu/gpu_step.py`: 200 Montgomery squarings at about 3,000 digits and 200 at about 8,000 digits, none different from ordinary arithmetic. 500 sieved candidates of about 3,000 digits, 3 of them probable primes by GMP: no verdict differs.
- **49D: FAIL as run; a pass after one change of setting.** As first run, with 1,024 candidates at once: card 3.29 tests a second, GMP on 10 processes 2.05, ratio 1.6 against the 3 asked. The test did not name a batch size and I had picked 1,024 without thought. Timed afterwards, as tuning and not as the test: 4,096 at once gives 7.05 tests a second (3.4 times GMP), 8,149 at once gives 6.44, and 256 threads per block is slower than 128. My prediction of 4 to 8 times was too high even so. One reason is visible: at this size the number just misses fitting a transform of length 2,048 and has to use 4,096 with half-empty digits, so it pays for twice the length it needs.
- Also done, for the proof: the halves of the product tree are independent, so they now run on 8 processes. The 8,448-digit proof takes 111 seconds, where it took 334. Test 48A was run again after the change and still passes (300 of 300, no composite, PARI agrees on 30 of 30).
- **49E: PASS on its mark; six more proofs still running when this was written.** 3,300 steps. The sieve to 10^8 took 95 seconds and left 7,968 of 16,000 candidates. One batch of 4,096 took 55 minutes on the card and 7 passed, where about 3 were expected. The first, z = 38 + 40i, **N = |z(z+1)···(z+3299) − i|², 20,551 digits**, passes GMP's Fermat test and PARI's BPSW test and is PROVEN at the first attempt in 1,034 seconds on 8 processes (all 2,153 prime powers shown, N^0.734): a proven prime of over 20,000 digits about 75 minutes after starting, inside the 3 hours allowed. The program goes on to prove the other six one after another, about 17 minutes each, which will take the whole run past 3 hours; the test asked for one. The full record will be in `results/gpu_step.json` under 49E when they finish.
- **49E, the finished run: all 7 PROVEN.** z = 38 + 40i (20,551 digits), 82 + 11i (20,691), 95 + 7i (20,731), 123 + 11i (20,816), 165 + 13i (20,932), 188 + 27i (20,992) and 204 + 19i (**21,032 digits**, the largest). Every one passes GMP's Fermat test and PARI's BPSW test and is proven at the first attempt, 17 to 21 minutes each, with between N^0.71 and N^0.76 of the curve's order shown where N^0.5 is needed. The whole run took 204 minutes. A mistake in my program, recorded here: it timed the whole run, seven proofs and all, against the 3 hours and so printed FAIL and wrote False, although the test asks for one proven prime in 3 hours and the first arrived after about 72 minutes. I corrected the stored flag by hand, kept the program's own value beside it (`flag_as_run`) with a note, and changed `gpu/gpu_step.py` to stop its clock at the first proof.

## Round 40: pi and the primes, the links that are already proven (written 2026-12-02, before any run)

The user's view: the secret of the primes is tied to pi, a piece is missing, and there must be a way to predict every prime. Before looking for anything new, this round checks on this PC the three places where pi and the primes are known, with proof, to meet. These are textbook results (Euler, about 1740; Riemann, 1859; von Mangoldt, 1895), not ours.

**50A. Pi from the primes, by squares.** Euler: the product over all primes of 1/(1 − 1/p²) equals pi²/6. Take every prime below 10^8, form the product, and work back to pi. PASS if the pi obtained agrees with the true one to 7 decimal places.

**50B. Pi from the primes, by which side of 4 they fall on.** Euler again: multiply, over the odd primes, p/(p − 1) when p leaves 1 on division by 4 and p/(p + 1) when it leaves 3; the product is pi/4. This is the rule behind our own square grid: the primes that leave 1 are exactly those that split there. PASS if the pi obtained from the primes below 10^8 agrees to 3 decimal places. It is known to converge slowly.

**50C. The primes from waves.** The exact formula: the staircase that climbs by ln p at every prime p (and at every power of a prime) equals x − (a sum of waves, one for each zero of Riemann's zeta function) − ln(2·pi) − a small correction. Pi sits in it explicitly. Take every zero up to height 500 from PARI and evaluate the formula at the 98 half-way points x = 2.5, 3.5, ..., 99.5. PASS if the average error is below 0.2 and at least 95 of every 100 points are within 0.35 (half the smallest step, ln 2 = 0.69, so the formula puts every step in the right place). Prediction: pass on all three.

### Round 40 results (2026-12-02)

- **50A: PASS.** From the 5,761,455 primes below 10^8: pi = 3.1415926528, against the true 3.1415926536. Error 8 parts in ten billion.
- **50B: PASS.** pi = 3.1416137, error 0.00002. Slower, as expected.
- **50C: FAIL, narrowly.** With the 269 zeros up to height 500 the average error at the 98 half-way points is 0.109 (pass mark 0.2), but only 92 of the 98 are within 0.35 where 94 were needed, and the largest error is 0.53. The formula is exact only with all the zeros; 269 of them place most steps but not every one. I set the mark without first working out how many zeros it needed.

What it means. These are other people's theorems; all this round adds is that they come out as stated on this PC, with a picture. They do show that the link between pi and the primes is real and proven in at least two forms: pi can be computed from the primes alone, and the exact formula for the primes has pi written in it. They also show where the difficulty sits: the exact formula needs every one of infinitely many zeros, and each zero costs work to find, so it is not a shortcut to the next prime.

## Round 41: the pattern hunt (written 2026-12-02, before the program was written or run)

The user's aim: find the pattern that predicts the primes, so that one could name a place and be given the prime there without testing candidate after candidate. This round does not assume there is one or that there is not. It sets up one fair way of scoring any proposed pattern and runs the first batch of candidates through it.

The question, made exact. Sieving is not in dispute: it removes numbers with a small factor cheaply, and every method uses it. So take the numbers that survive sieving by every prime below 1,000 (the "survivors"). Among them some are prime and some are not. **A pattern is anything, other than more dividing, that says which survivors are more likely to be prime.** If a pattern is real, the survivors it ranks highest will be prime more often than survivors in general.

The score. Rank the survivors by the pattern. Lift = (share of primes among the top tenth) ÷ (share of primes among all). Also the bottom tenth, since a pattern might point the wrong way round. Every pattern is scored on survivors it was not tuned on. **A pattern counts as found if its lift (top or bottom tenth) differs from 1 by at least 0.02 and by at least 5 standard errors.**

**51A. Is the scoring fair?** (i) A ranking by random numbers must not count as a pattern. (ii) A ranking that cheats by looking at divisibility by the primes from 1,009 to 5,000 must count as one. PASS if both hold; otherwise nothing below means anything.

**51B. Patterns in the number itself.** Survivors between 10^12 and 10^12 + 2×10^7 (about 1.6 million of them). Each of these is a ranking: the fractional part of n × pi; of n ÷ pi; of n × the golden ratio; the cosine of 14.134725 × ln n (the first of Riemann's waves); the number of 1s when n is written in binary; the last six decimal digits; and a rule fitted by the computer on the first half of the survivors from all 40 binary digits and the four numbers above, scored on the second half. Prediction: none counts as a pattern.

**51C. Patterns in the neighbourhood.** Same survivors. Rankings: how many survivors lie within 30 either side; whether n − 2 or n + 2 is prime; the distance back to the previous prime; the size of the gap before that. Prediction: none counts as a pattern. (Primes do cluster in pairs and the like, but the standard theory says that comes entirely from small factors, which the sieve has already used up.)

**51D. Riemann's waves, the user's own lead.** The exact formula says the primes are a sum of waves, one per zero. Use every zero up to height 10,000 (about 10,000 of them, found by our own program and counted against the known formula for how many there should be) to compute, for each survivor n, the height of the summed waves at n. Rank survivors by it, in four ranges: 1,000 to 10,000; 10^4 to 10^5; 10^5 to 10^6; 10^6 to 10^7 (sieve by primes below 30 here, since the numbers are small). Predictions: in the first range the waves pick out the primes almost perfectly (lift above 1.5: PASS mark for "the waves really do see the primes"); the lift falls in each later range; in the last it is below 1.05. If so, the waves are a true pattern that fades: to see the primes near n you need a number of waves that grows in step with n, which costs more than testing.

Added after 51D was run and before these were (2026-12-02). 51D's pass mark was badly posed: where nearly all survivors are prime the lift cannot exceed 1 ÷ (share prime), so "above 1.5" was impossible in the first range and the lifts could not fall steadily. A measure that does not saturate: **separation** = (share of primes in the top tenth) − (share in the bottom tenth), from 0 (blind) to 1 (perfect).
- **51D′. The fade, measured properly.** Separation in six ranges, the four of 51D and 10^7 to 10^8 and 10^8 to 10^9 (200,000 survivors sampled where there are more). PASS if the separation falls at every stage and is below 0.02 in the last. Prediction: pass.
- **51E. The price of sight.** If what matters is waves per number, then 1,000 waves looking at 10^4 to 10^5 should see as well as 10,000 waves looking at 10^5 to 10^6, and 100 waves at 1,000 to 10,000 the same again. PASS if the three separations agree to within 0.08. Prediction: pass. If so, keeping the primes in sight costs a number of waves that grows in step with the numbers themselves.

What would count as a discovery: any ranking in 51B or 51C counting as a pattern, or the waves of 51D holding their lift as n grows. Either would be new and would be checked again on fresh numbers before anything was said about it.

### Round 41 results (2026-12-02)

The survivors: 1,618,996 numbers between 10^12 and 10^12 + 2×10^7 with no factor below 1,000; 723,063 of them (44.7%) are prime.

- **51A: PASS.** Random ranking: lift 1.005 and 1.001, no pattern. The cheat that looks at factors from 1,009 to 5,000: lift 1.229 at the top (59 standard errors) and 0 at the bottom, a pattern. The scoring can tell the difference.
- **51B: no pattern, as predicted.** Top-tenth lifts: n × pi 1.001; n ÷ pi 1.003; n × golden ratio 0.997; the first Riemann wave 0.999; 1s in binary 0.999; last six digits 1.004; the rule fitted by the computer 1.007. None is 2 standard errors from 1.
- **51C: no pattern, as predicted.** Survivors nearby 1.002; a prime 2 away 1.008 (2.0 standard errors); distance back to the previous prime 0.990 (2.5 standard errors the other way); the gap before that 1.005. None reaches the mark of 0.02 and 5 standard errors. The two largest are worth a second look on fresh numbers, because 2 to 2.5 standard errors is what chance gives once in a batch of this size, not evidence.
- **51D: FAIL as written; the waves do see the primes.** Our program found 10,142 zeros up to height 10,000, the published count exactly (the first three come out as 14.1372, 21.0244, 25.0184 against the true 14.1347, 21.0220, 25.0109: the simple formula used is least accurate at the very start). Lifts 1.33, 1.57, 1.30, 1.11 in the four ranges. The test failed three ways: the first range cannot exceed 1.33 (three in four survivors there are prime, and the top tenth were all prime); so the lifts do not fall steadily; and the last is 1.11, not below 1.05. The pass mark was badly made, and my prediction that the waves would be blind by ten million was wrong.
- **51D′: PASS.** Separation with the same 10,142 waves: 1.000 at 1,000 to 10,000 (the top tenth all prime, the bottom tenth all composite); 0.794; 0.298; 0.077; 0.019; 0.006 at 10^8 to 10^9. It falls at every stage.
- **51E: FAIL.** 29 waves at 1,000 to 10,000: separation 0.113. 649 waves at 10^4 to 10^5: 0.259. 10,142 waves at 10^5 to 10^6: 0.298. Not equal: at a fixed ratio of height to number the waves see better as the numbers grow. So "the number of waves must grow in step with the numbers" is too strong; the growth needed is somewhat slower than that. I do not have the right law, only that it grows.

What round 41 shows. There is now a fair test for any pattern, and it can tell a real one from a false one. Nothing about the number itself (its digits, its relation to pi or the golden ratio) and nothing about its neighbours says which survivors are prime, at a trillion. Riemann's waves are a real pattern: at small numbers they pick the primes out perfectly, and they still carry a little information at a hundred million. But they are not free. Each wave is a zero that has to be computed, and the same waves go blind as the numbers grow, so more are needed. With today's knowledge that costs far more than testing the number. The user's aim, restated in these terms: a pattern that passes this test and whose cost does not grow with the size of the number.

## Round 42: can Riemann's waves be had more cheaply? (written 2026-12-02, before the program was written or run)

The user asked to try improving the waves so that their information comes more cheaply, and whether the method has been done before. (It has: see the note after the results.)

Measure for this round: **AUC**, the chance that a prime survivor is ranked above a composite survivor. 0.5 is blind, 1 is perfect. Unlike lift and separation it does not depend on how many survivors are prime. And **information**: how many yes/no answers' worth (bits) the waves' ranking gives about a whole range, estimated by sorting the survivors into 30 equal groups by wave height and seeing how far each group's share of primes is from the average.

**52A. A better way of adding the same waves.** Round 41 weighted the waves so that the high ones count less (a standard choice to avoid ringing). Other weightings of the same 10,142 waves: all equal; a smooth bell-shaped taper; high waves counting more; and weights fitted by the computer in 20 bands on half the survivors and scored on the other half. Ranges 10^5 to 10^6 and 10^6 to 10^7. PASS (a cheaper way found) if some weighting beats round 41's by at least 0.02 in AUC in both ranges. Prediction: a small gain from letting the high waves count fully, perhaps enough to pass.

**52B. What is one wave worth?** A guess that would explain round 41: the waves carry a fixed amount of information, about one yes/no answer each, and it does not matter where it is spent. If so, the total information in each tenfold range should be about the same, and about equal to the number of waves. Ranges 10^4 to 10^5, 10^5 to 10^6, 10^6 to 10^7, 10^7 to 10^8, with round 41's weighting. PASS if the four totals are within a factor 2 of one another and each is between 0.3 and 3 bits per wave. Prediction: pass, though this is my own guess from six numbers and could easily be wrong.

**52C. Half the waves, half the answers.** The same with only the waves below height 5,000 (about 4,500 of them). PASS if bits per wave, in each of the four ranges, is within 30% of its value with all the waves. Prediction: pass if 52B does.

What it would mean. If 52B and 52C pass, the cost of the waves is settled by counting: to learn which of X survivors are prime you need on the order of X waves, however cleverly they are added, and the only way to make that cheaper is to make each wave cheaper. The program will also time how long our own zero-finder takes per wave, to set beside the sieve, which answers the same question directly.

### Round 42 results (2026-12-02)

- **52A: FAIL. No cheaper way of adding found.** AUC at 10^5 to 10^6: round 41's weighting 0.573; all waves equal 0.584; bell-shaped taper 0.568; high waves counting more 0.574; fitted by the computer 0.584. At 10^6 to 10^7: 0.520, 0.523, 0.518, 0.520, 0.522. The best, all waves equal, gains 0.011 and 0.003, short of the 0.02 asked, and the computer's own fitted weights do no better than plain equal ones. How the waves are added hardly matters.
- **52B: FAIL on my guess of the size; the pattern I guessed is there.** Information in each range with all 10,142 waves: 2,684 bits (10^4 to 10^5), 2,923 (10^5 to 10^6), 2,463 (10^6 to 10^7), 1,617 (10^7 to 10^8). Per wave: 0.26, 0.29, 0.24, 0.16. They are within a factor 2 of one another, while the number of survivors grows a thousandfold from the first range to the last. But I said "about one bit per wave, between 0.3 and 3", and it is about a quarter, so the test fails. (The estimate sorts survivors into only 30 groups, which loses some information, so a quarter is a floor, not an exact value.)
- **52C: PASS.** With the 4,520 waves below height 5,000: 0.30, 0.30, 0.26, 0.19 bits per wave. Half the waves, half the answers, in every range.
- Timing: our zero-finder produced the 10,142 zeros in 3 seconds on one processor thread, about 3,100 a second (each takes longer the higher it is).

What it means. The waves hold a fixed stock of information, roughly a quarter of a yes/no answer each, and it is the same stock wherever it is spent: spread over 14,000 survivors it nearly settles them, spread over 14 million it barely shifts the odds. Adding them more cleverly does not create more (52A); halving them halves it (52C). So the price of the waves is set by counting, and the only way down is a cheaper wave. At 3,100 waves a second that is under a thousand answers a second, against the sieve on the graphics card, which settles 28.8 billion numbers a second: tens of millions of times dearer, and the waves get dearer with height while the sieve does not.

Has this been done before? Yes, all of it in substance; what follows is from memory and was not looked up today. The waves spiking at the primes are Riemann's explicit formula (1859, proved by von Mangoldt in 1895); Landau (1911) showed that the sum over zeros picks out the primes exactly as in our picture, and the same plot appears in modern popular accounts (Mazur and Stein's book on the Riemann hypothesis, 2016). Using the zeros to count primes is the analytic method of Lagarias and Odlyzko (1987), which balances waves against a short sieve and costs about the square root of x; it has been carried to x around 10^24 and beyond (Platt and others). Zeros have been computed in bulk since Odlyzko and Schönhage (1988), to more than ten trillion of them. That a sum of T waves can only resolve detail down to about x/T is standard Fourier reasoning. I have not seen the bookkeeping of 52B and 52C (a constant fraction of a bit per zero, measured) written this way, but it is what that reasoning predicts and I would not call it new.

## Round 43: the wide spiral, two transform words for each digit (written 2026-12-02, before the program was written or run)

Why. The spiral formula N(z) = |z^L − i|² has the proof and the fast arithmetic. Its limits, the fixed bands of size and the short candidate lists, come from one place: each digit (a grid point reduced modulo z) is packed into a single transform word as "real part + imaginary part × I", where I is a square root of −1 modulo the transform prime. That leaves about 32 bits for each coordinate of a product, so a² + b² may not exceed about 2^32 ÷ L.

The idea. The transform prime has two square roots of −1, I and −I. Carry every digit twice: once as real + imaginary × I and once as real − imaginary × I, and transform both. Afterwards the real part is half the sum of the two results and the imaginary part is half the difference divided by I, each known to the full 64 bits. Then a² + b² may go up to about 2^60 ÷ L: at L = 4,096 that is 2^48 where it was 2^20. Two transforms where there was one, but each digit carries up to two and a half times as many bits, so the cost per digit of the number should be about the same.

What that would buy, if it works: with z free over a range some 250 million times wider, the candidates at any L are endless; and because the size of the number is L × (the length of a² + b²), sliding a² + b² gives every size between the old bands. The proof needs nothing new (a² + b² still has to be factored, and at 2^48 that is instant).

`gpu/gpu_spiral.py`, `gpu/gpu_spiral2.py` and `formulas/spiral_proof.py` are not changed. The new program is `gpu/gpu_spiral_wide.py`.

**53A. Exact.** One squaring, and one squaring followed by the multiplication by 3, against ordinary arithmetic modulo N: 200 random digit strings at L = 256 with a² + b² near 2^40, and 200 at L = 4,096 with a² + b² near 2^47. PASS if none differs and no carry is left unsettled.

**53B. Same verdicts as GMP.** 20,000 candidates at L = 16 with coordinates up to a million (numbers of about 190 digits), and 1,000 sieved candidates at L = 256 with a² + b² near 2^40 (about 3,000 digits), each set containing probable primes. PASS if no verdict differs from GMP's Fermat test to base 3.

**53C. A sieve for a window.** The old sieve covers the whole quarter-plane, which is now far too big, so the new one sieves a window of grid points (columns A to A + W, rows 1 to H) with the same primes ≡ 1 (mod 4L) below 4 × 10^9. At L = 4,096 with a² + b² near 3.5 × 10^8 (numbers of about 35,000 digits): PASS if every strike is a true divisor, no candidate in a sample of 1,000 left standing has such a factor, and the share left is within a tenth of the factor law's prediction.

**53D. As fast as the tuned spiral.** At about 24,600 digits, where both programs can run: the wide spiral at L = 2,048 with a² + b² near 2^40, against the tuned spiral at L = 4,096 (9.37 tests a second in round 32), 8,192 candidates at once, each timed for 90 seconds in a fresh process. PASS if the wide spiral reaches at least 0.8 of the tuned spiral's rate. Prediction: between 0.8 and 1.2. Also timed, no pass mark: about 35,000 digits (L = 4,096), a size the old programs cannot do at all.

**53E. A proven prime between the bands.** One batch of 8,192 sieved candidates of about 35,000 digits (L = 4,096, a² + b² near 3.5 × 10^8). PASS if at least one passes and every one that passes is confirmed by GMP's Fermat test and PARI's BPSW test and PROVEN by `spiral_proof.prove_fixed`. Prediction: about 4 in the batch; under an hour on the card, then about 20 minutes a proof.

What would kill it: a wrong squaring or verdict (53A, 53B), or a speed far below the tuned spiral's (53D), in which case the bands can be filled but at a price. What it would mean if all five pass: the proven spiral family at any size from about 15,000 digits up, with as many candidates as wanted, at the tuned program's speed.

### Round 43 results (2026-12-02)

- **53A: PASS.** `gpu/gpu_spiral_wide.py`. L = 256 with a² + b² near 2^40 (3,071 digits): 200 squarings and 200 squarings followed by the multiplication by 3, none different from ordinary arithmetic; the largest slot value seen is 852,812. L = 4,096 with a² + b² near 2^47 (57,379 digits): 200 and 200, none different; largest slot value 7,943,299. No carry left unsettled.
- **53B: PASS.** L = 16, coordinates up to a million: 20,000 candidates, no verdict differs from GMP (357 probable primes). L = 256, a² + b² near 2^40 (3,083 digits): 1,000 sieved candidates, no verdict differs (8 probable primes).
- **53C: PASS.** L = 4,096, a² + b² near 3.5 × 10^8: 20,000 candidates of about 34,997 digits in the window; 8,560 left by the sieve to 4 × 10^9; no strike with a wrong divisor; none of 1,000 sampled survivors has a missed factor; share left 0.4280 against 0.4334 predicted.
- **53D: PASS, at the bottom of what I predicted.** Timed one after the other on the same day, each in a fresh process, 8,192 at once, 90 seconds after a 20-second warm-up: the wide spiral at L = 2,048 with a² + b² near 2^40 (24,662 digits) does 8.03 tests a second; the tuned spiral at L = 4,096 (24,604 digits) does 9.76 today (9.37 in round 32). Ratio 0.82 against the 0.8 asked; I predicted 0.8 to 1.2. So two transform words for each digit is not free: it costs about a fifth. (The processor was busy with a proof from round 39 during both timings; the card does the work, and the tuned program was no slower than in round 32, so I do not think it mattered.)
- Also timed, no pass mark: L = 4,096 with a² + b² near 3.5 × 10^8 (35,072 digits), **3.21 tests a second**. That is a size no earlier program of ours could reach with the spiral formula. It is slower than a straight line between the old bands would give (about 4.8), and the reason is the same one as in 49D: at this size the slots are only about 60% full (28 bits used of the 47 there is room for), and the next shorter length, 2,048, would need a² + b² near 2^57, which does not fit. So the sizes in between are reachable but dearer; the wide spiral is at its best when a² + b² is near the top of what its length allows.
- **53E: PASS.** One batch of 8,192 sieved candidates (columns from 18,726, rows 1 to 120; 10,326 of 24,000 left by the sieve) took 42.5 minutes on the card, 3.21 tests a second. One passed, where I predicted about 4: z = 19046 + 22i, **N = |z^4096 − i|², 35,061 digits**. It passes GMP's Fermat test and PARI's BPSW test and is PROVEN by `spiral_proof.prove_fixed` with one curve in 21 minutes. No carry was left unsettled. It is the project's first proven prime between the old bands of the spiral formula (about 24,600 and 46,700 digits). One where four were expected is poor luck of the ordinary kind (a chance of about 1 in 11 of one or none), the same as in round 31; two batches are too few to call the prediction wrong, but it has now come in low twice.

## Round 44: a way round the missing root, for lengths with a factor 3 (written 2026-12-02, before the program was written or run)

Why. Round 35 showed that on the triangular grid the proven spiral formula also works when the length L has a factor 3, which would give lengths between the powers of two (1,536, 3,072, 6,144). What blocked it was the program: our transform works modulo the prime P = 2^64 − 2^32 + 1, a length-L transform with a sixth-turn needs a root of unity of order 6L, and for L = 3 × 2^k that order has a factor 9, which P − 1 does not. Round 35 said this needs "a different transform prime or a product of twice the length". Since then round 43 has made every size reachable on the square grid, so what is left to gain is efficiency at the sizes in between, where the slots are now only partly full (at most about a third faster, by my count). That is small, so this round is small: it checks on the processor whether the obstacle can be removed cheaply, and stops there.

The idea. Write L = 3M with M a power of two, and cut the L digits into three blocks of M. Put Y = X^M. The rule X^L = ζ becomes Y³ = ζ, and modulo P the image of ζ has no cube root, so the numbers a + bY + cY² form a field with P³ elements, in which the missing root does exist. I think it has a very simple form: (a number modulo P) × (a power of Y). If so, the transform for length 3M is: for each position, rotate the three blocks' entries by 0, 1 or 2 places and multiply by a number; run three ordinary transforms of length M, one on each block; square each triple with the rule Y³ = ζ; and undo the steps. That is the same amount of work for each digit as a power-of-two length, with no new prime and no doubled length. This is ordinary algebra (a mixed-radix transform done through an extension field) and I do not claim it as new.

The program is `formulas/triangle_transform.py`. Ordinary Python whole numbers, no graphics card.

**54A. The three-block transform squares exactly.** Random strings of L digits on the triangular grid (each digit x + yω with x and y up to 2^22 in size), squared in Z[ω][X]/(X^L − ζ) two ways: by the schoolbook rule with exact whole numbers, and by the three-block transform modulo P with each digit carried twice (once for each cube root of 1 modulo P, as in round 43). 100 strings at each of L = 6, 12, 48 and 96, 20 at L = 768 and 3 at L = 3,072. PASS if every coefficient of every result agrees. Prediction: pass, perhaps after correcting the root.

**54B. The whole step, with the carry, agrees with ordinary arithmetic.** For 100 random grid points z at L = 12 and 100 at L = 48 (z with coordinates up to 2,000, numbers of up to about 320 digits): take a random digit string, square it by the three-block transform, carry so that every digit is reduced modulo z, and compare the number it stands for modulo N(z) = Norm(z^L − ζ) with the square of the number the string stood for. PASS if all 200 agree and no carry is left unsettled after 8 passes.

**54C. A full test gives GMP's verdict.** At L = 12, for 300 grid points z with coordinates up to 300 (numbers of up to about 60 digits): the Fermat test to base 3 done entirely with this arithmetic, against GMP's. PASS if no verdict differs and at least 5 of the 300 are probable primes.

Counted, no pass mark: multiplications modulo P for each digit in one squaring, for L = 3,072 by this route and for L = 4,096 by the ordinary one.

What would kill it: a disagreement in 54A that survives checking the root, which would mean the simple form of the root is wrong and the trick costs more than I think. What a pass means: the obstacle of round 35 is gone on paper and in a slow program. It would still need a graphics-card program for the triangular grid (carry, sieve and proof with the curves y² = x³ + D), for a gain of at most about a third at the in-between sizes. Whether that is worth building is a separate decision, and my present view is that ideas 3 and 4 come first.

### Round 44 results (2026-12-02)

- **54A: PASS, at the first attempt.** `formulas/triangle_transform.py exact`. 100 strings each at L = 6, 12, 48 and 96, 20 at L = 768 and 3 at L = 3,072: no coefficient differs from the schoolbook rule (coefficients of up to 52 bits). The root has the simple form I guessed: ψ = ρ × Y^(10e), with ρ^M = −1 modulo P and e the inverse of M modulo 9. (Control, not part of the test: the ordinary transform at L = 16 and 64 on the same grid, 40 strings, none differs.)
- **54B: PASS.** L = 12 (numbers of up to 84 digits) and L = 48 (up to 338 digits), 100 grid points each: the squared and carried string stands for the square of the number in all 200 cases; no carry unsettled, never more than 2 passes.
- **54C: PASS.** L = 12, 300 grid points, numbers of up to 65 digits: no verdict differs from GMP's; 12 probable primes.
- Counted: one squaring at L = 3,072 by this route costs 90,112 multiplications modulo P (both copies of each digit), 29.3 for each digit; the ordinary route at L = 4,096 costs 122,880, 30.0 for each digit. So a length with a factor 3 costs the same for each digit as a power of two, and a number that fits 3,072 digits but had to use 4,096 would be squared with 0.73 of the work.

What it means. The obstacle of round 35 is gone: lengths 3 × 2^k need no new transform prime and no doubled length, only three transforms of a third the length and a small rule for triples. What it is worth is modest. Since round 43 the square grid already reaches every size; this would make the sizes in between cheaper by up to about a third (0.73 of the work at the worst spot), and it would do so on the triangular grid, which has no graphics-card program at all (it needs its own carry, sieve and proof). I have not built that. The same trick, lengths with a factor 3, would also help any of our programs whose number just misses a power-of-two length, the step-changing spiral's among them (49D), and there it needs no extension field at all, because for plain whole-number multiplication the prime P does have the roots.

## Round 45: faster arithmetic for the step-changing spiral (written 2026-12-02, before the program was written or run)

Why. The step-changing spiral's numbers have no special shape, so each step of its test is Montgomery's method with three big products (round 39): the square, the square's low half times a constant, and that times N. Each is done with a transform long enough to hold a full double-length product, six transforms of the long length in all. The other formulas need two transforms of the short length. That is why this shape is the slow one.

The idea, which is a published one (McLaughlin, "New frameworks for Montgomery's modular multiplication method", Mathematics of Computation, 2004; from memory, not looked up today): do Montgomery's method with the two numbers Q = B^n − 1 and R = B^n + 1 in place of a power of two, where B^n is just above N. Multiplying modulo Q is a wrap-around product and modulo R a wrap-around product with a sign change, and each needs a transform of only n digits, half the length, with no room left empty. One step x → x²/Q (mod N) becomes:

1. u = x² modulo Q, then m = u × N′ modulo Q, where N′ = −1/N modulo Q is fixed (two forward and two inverse transforms of length n);
2. s = x² + m × N modulo R (two forward transforms, the two results added before one inverse);
3. the answer is the exact quotient t = (x² + mN)/Q, which is below 2N, and because Q = −2 modulo R it is found from s alone: 2t = −s modulo R.

Seven transforms of length n where there were six of length 2n or, when the number just missed a length, 4n. My count: about 1.7 times less work at sizes that fill their length, and up to 4 times at sizes that just missed one, such as the 8,448-digit numbers of 49D (length 1,024 with 26-bit digits where the old program had to use 4,096).

The old program `gpu/gpu_step.py` is not changed. New: `formulas/mclaughlin.py` (the method in ordinary Python whole numbers, as the reference) and `gpu/gpu_step2.py` (the graphics-card program).

**55A. The method is right, on the processor.** 2,000 random odd N of 200 to 3,000 bits with random x below N, written in digits of 13 to 26 bits: one step by the three points above, using only wrap-around products of n digits. PASS if every result equals x² × (1/Q) modulo N and is below 2N before the last correction.

**55B. Exact on the graphics card.** As 49C(i): 200 random odd numbers of about 3,000 digits and 200 of about 8,000, random x: one step on the card against ordinary arithmetic. PASS if none differs.

**55C. Same verdicts as GMP.** As 49C(ii): 500 sieved step-changing candidates of about 3,000 digits (600 steps), at least 2 of them probable primes by GMP. PASS if no verdict differs. Also: the seven proven primes of 49E (20,551 to 21,032 digits) among 64 sieved candidates of that size must all pass, and no verdict may differ from the old program's on those 64.

**55D. Faster than the old program.** Sieved candidates, 4,096 at once, each program timed for 60 seconds after a warm-up in a fresh process on the same day. (i) About 8,448 digits (1,500 steps): PASS if the new program does at least 2 times the old one's tests a second; prediction 2.5 to 4. (ii) About 20,500 digits (3,300 steps): PASS if at least 1.4 times; prediction 1.6 to 1.9. Both must pass.

### Round 45, first result (2026-12-02)

- **55A: PASS.** `formulas/mclaughlin.py test`. 2,000 random odd numbers of 200 to 3,000 bits in 1,246 different shapes of digits: none wrong, every result below 2N before the last correction, no carry unsettled. Also, not asked: whole Fermat tests on 400-bit numbers by this method agree with Python's own in every case.
- **55B: PASS, at the first attempt.** `gpu/gpu_step2.py selftest`. 200 steps at about 3,000 digits (length 512, 20-bit digits) and 200 at about 8,000 digits (length 1,024, 26-bit digits): none differs from ordinary arithmetic, no carry unsettled.
- **55C: PASS.** 500 sieved candidates of about 2,987 digits, 3 of them probable primes by GMP: no verdict differs. Among 64 candidates of about 20,551 digits, the seven proven primes of 49E all pass, nothing else passes, and no verdict differs from the old program's.
- **55D: FAIL. Faster, by about one and a half times at both sizes; I had asked for 2 times at the smaller.** 4,096 candidates at once, 60 seconds each after a warm-up, each in a fresh process, one after the other. (i) 1,500 steps, about 8,224 digits: new 10.58 tests a second (length 2,048, 13.3 ms a step), old 7.02 (length 4,096, 20.1 ms): 1.51 times, against the 2 asked. (ii) 3,300 steps, about 20,354 digits: new 1.94 (length 4,096, 30.3 ms), old 1.31 (length 8,192, 44.7 ms): 1.48 times, against the 1.4 asked. Both had to pass, so the test fails. Where I was wrong: twice. First the size, as noted in the next point before the run. Second the count itself: seven transforms of half the length should be 12/7 = 1.7 times less work, and the measured gain is 1.5, so the parts I left out of the count (three carries in each step, the two sign-change twists, the final halving and comparison) cost about a seventh of the step. A full test of the round 39 hunt's batch (4,096 candidates of 20,000 digits) would now take about 35 minutes where it took 55. (The processor was running test 57A on 6 processes during these timings; both programs were timed under the same load.)
- Seen before 55D was run, and written here so that the mark cannot move: my count for 55D(i) used numbers of exactly 8,000 digits (26,575 bits), which just fit length 1,024 with 26-bit digits. The 1,500-step candidates the test names are a little longer, about 8,300 digits (27,500 bits), and do not fit: the new program will use length 2,048 with 14-bit digits there, against the old program's 4,096. That makes my own count about 1.7 to 1.9 times, below the 2 times I set and far below the 2.5 to 4 I predicted. The pass mark stays at 2; if it fails for this reason the cure would be a length between the two (1,536, the factor-3 lengths of round 44), which is not built.

What would kill it: a wrong step (55A, 55B), or a gain below the marks, which would mean that the carries and corrections, which the count above ignores, cost more than I think. What a pass means: the step-changing spiral, the shape with a proof at any size, tested about twice as fast; it would still be slower than the spiral formula at the same size, which needs two transforms a step.

## Round 46: back to the space spiral. Can its primes be proven? (written 2026-12-02, before any run)

The user's request: put the space spiral N(z, w) = |z^L − i·w^L|² back on the list, improve it, and see whether there is a way to get it to prove primes.

Where the proof went. Every proof we have for this family works the same way: for a prime N = Norm(π), the curve y² = x³ − x has Norm(π − u) points for one of the four units u = 1, −1, i, −i, and the proof needs most of that count factored. For the old spiral π = z^L − i, so π + i = z^L, a product whose factors we know. For the step-changing spiral π + i = z(z + 1)···(z + m − 1), again a product. For the space spiral π − u = z^L − i·w^L − u, which is one step away from a difference of two powers, not from a product, and in round 33 (42D) none of the four counts had factors we could find. So the rule seems to be: provable by our method means one unit step away from a product of grid points.

**56A (the off-beat one). Is there a lock that brings a product back?** In round 37 the second spiral was tied to the first by a rule (w = z + 1, z = 3w + 1). With such a lock π − u becomes a polynomial in one variable, and for some lucky rule it might split into small pieces whose values are easy to factor. A search, by computer algebra (PARI), with no primes involved: every lock z = k·w + c and every lock w = k·z + c, with k and c grid points whose coordinates run from −3 to 3 (k not 0), for each of the four units u and for L = 4, 8 and 16. Left out: locks for which π itself always splits (those give no primes). For each case, factor the polynomial π − u over the Gaussian rationals and add up the degrees of its factors of degree 1 or 2, counted as often as they occur. A LEAD is a case where they make up at least half of the degree L, at all three L; then the count would be mostly factored for every candidate and a proof could be built. PASS if at least one lead is found. Prediction: none. I expect a few cases with one or two small factors and nothing near a half.

**56B. A general proof at a small size.** Any prime can be proven by the general method (ECPP), only slowly: round 25 measured about 33 minutes for 2,004 digits on one thread, growing like the fourth power of the length. Find a locked space-spiral prime (z = 3w + 1) of about 2,000 digits on the processor and prove it with PARI's `primecert`, checking the certificate with `primecertisvalid`. PASS if the proof is found and the certificate is valid within 90 minutes. Prediction: about 35 minutes.

The graphics-card program for the space spiral gets its own tests, to be written below before it is run.

**The graphics-card program (written 2026-12-02, before the program was written or run).** `gpu/gpu_space.py`: the space spiral in its locked form z = 3w + 1 (always admissible, round 37), so one grid point w names a candidate; each digit carried in two transform words as in round 43, so w can be large and the size is free; the capped carry of round 34 (a carry enters the next place multiplied by w; three passes; what is still travelling is left in the bottom place; the last carry gets eight passes and the candidate is flagged if it has not settled). A flagged candidate is not a verdict: it is handed to GMP.

**56C. Exact.** One squaring, and one squaring followed by the multiplication by 3, for 200 random digit strings at L = 256 (|w| near 30,000) and 50 at L = 4,096 (numbers of about 35,000 digits): the number the result stands for, worked out on the processor, against the square (times 3) of the number the string stood for, modulo N. PASS if none differs. A carry left in the bottom place is allowed (it does not change the number); how often that happens is recorded.

**56D. Same verdicts as GMP.** 20,000 candidates at L = 16 with |w| up to a million, and 1,000 sieved candidates at L = 256 of about 3,000 digits, each set containing probable primes. PASS if no verdict (prime or composite) differs from GMP's Fermat test to base 3, and fewer than 1 in 100 are flagged.

**56E. The sieve for the locked form.** The primes p ≡ 1 (mod 4L) below 4 × 10^9 strike a window of w. At L = 4,096 and about 35,000 digits, 20,000 candidates: PASS if every strike is a true divisor, no candidate in a sample of 1,000 left standing has such a factor, and the share left is within a tenth of the factor law's prediction (the same law as the spiral formula's, 42A).

**56F. As fast as the wide spiral.** At L = 4,096 and about 35,000 digits, 8,192 at once, 90 seconds after a warm-up, in a fresh process: PASS if at least 0.9 of the wide spiral's rate at the same size (3.21 tests a second in round 43, timed again the same day). Prediction: 0.95 to 1.0, since only the carry differs.

**56G. Large probable primes.** One batch of 8,192 sieved candidates of about 35,000 digits. PASS if at least one passes on the card and every one that passes is confirmed by GMP's Fermat test and PARI's BPSW test. Prediction: about 4. These would be probable primes, not proven ones; no proof is known for them (42D, 56A).

### Round 46 results (2026-12-02)

- **56A: FAIL, as predicted: no lock brings a product back.** `formulas/space_proof.py locks`, 16 seconds. 4,704 locks tried; 96 left out because π itself always splits; 18,432 cases judged (a lock with a unit). In 768 of them π − u has one small factor at L = 16, and never more than one: always a single factor of degree 1, at L = 4, 8 and 16 alike, where 2, 4 and 8 were needed. The single factors are the obvious ones (for instance, with z = k(w + 1) and u = −i, the value w = −1 makes π + i vanish, so w + 1 divides it). Nothing near half the degree. So tying the two spirals together by a simple rule does not give a count we can factor.
- **56C: PASS, at the first attempt.** `gpu/gpu_space.py selftest`. L = 256 (2,572 digits): 200 squarings and 200 squarings followed by the multiplication by 3, none different from ordinary arithmetic. L = 4,096 (35,806 digits): 50 and 50, none different. No carry was left in the bottom place and nothing was flagged: with z = 3w + 1 the carries always died out inside the three passes.
- **56D: PASS.** L = 16, |w| up to a million: 20,000 candidates, no verdict differs from GMP's, none flagged (295 probable primes). L = 256 (3,001 digits): 1,000 sieved candidates, no verdict differs, none flagged (5 probable primes).
- **56E: PASS.** L = 4,096, 20,000 candidates of about 35,001 digits: 11,289 struck, none with a wrong factor; none of 1,000 sampled survivors has a missed factor; share left 0.4355 against 0.4334 predicted.
- **56F: PASS.** L = 4,096 and about 35,000 digits, 8,192 at once, each in a fresh process, one after the other: the space spiral 3.168 tests a second (22.10 ms a step), the wide spiral 3.213 (21.88 ms): ratio 0.99, against the 0.9 asked; I predicted 0.95 to 1.0.
- **56G: PASS. Four probable primes of about 35,100 digits from the user's shape.** One batch of 8,192 sieved candidates (columns from 6,243, rows 1 to 120; 20,732 of 48,000 left by the sieve) took 43.0 minutes on the card, 3.18 tests a second. Four passed, as predicted (about 4), and none was flagged: w = 6424 + 10i (35,103 digits), 6348 + 13i (35,060), 6558 + 33i (**35,176 digits**, the largest) and 6462 + 36i (35,124), each N = |z^4096 − i·w^4096|² with z = 3w + 1. All four pass GMP's Fermat test to base 3 and PARI's BPSW test on the processor. They are probable primes, not proven ones: no proof is known for this shape (42D, 56A), and the general method that proved the 1,958-digit one would take far too long here. Recorded in `results/gpu_space.json` under 56G.
- **56B: PASS.** `formulas/space_proof.py ecpp`. The locked space-spiral number with L = 256, w = 2218 + 136i and z = 3w + 1, of 1,958 digits, was a probable prime at the 84th try. PARI's ECPP proved it in 26.5 minutes on one thread (I predicted about 35; the mark was 90), and `primecertisvalid` accepts the certificate (39 seconds). It is the first space-spiral prime of any size with a proof, and the certificate is in `results/space_proof_certificate.json`. This is the general method, which does not use the number's shape at all and grows roughly as the fourth power of the length: weeks at 10,000 digits. It does not make the large ones provable.

## Round 47: points from an outside review (written 2026-12-02, before any run)

The user gave the public repository (as pushed after round 42) to another AI system and asked for a straight review. It re-ran what it could without a graphics card and reported agreement on the numbers it checked. It also found faults. Those that hold up, checked here against the files:

- The extra check of round 16 (`check_big.py`) is empty at 10,019 digits: it re-tested the first 1,024 of the 4,096 candidates, and none of the three primes the card reported lies among them (0 found by the processor, 0 by the card). "The card missed nothing" was therefore shown at 5,010 digits (10 of 10) and not at 10,019. That is my mistake: I wrote the result up without saying that the sample held no primes.
- The README set the quadratic's constant C = 5.44 beside the woven polynomials' 12.27, 14.15 and 15.77, which are on a scale twice as large. On one scale the best quadratic is 11.68 and the degree-4 woven polynomial is about 5% richer, not 2.3 times. The paper had it right; the README did not say so.
- `tools/make_release.py` and `report/file_map.json` are named in the repository's own files but were not in it.
- The count of tests (167, 125 passed, 42 failed) could not be checked from `TESTS.md`: the reviewer's own count of numbered items was 146. The count is of tests with a pass mark that were run, with re-runs under a new mark counted separately; `TESTS.md` also numbers twelve items that are measurements or were not attempted.
- "Pre-registered" means hours ahead, by the same hands, and all of it in a few days. True, and now said in the README.

Fixed without a test: the README (scales, what is and is not claimed, what the firmest results are), the release script (it now ships itself and the folder map), and a new file `TEST_TALLY.md`, written by the report builder, that lists every counted test with its verdict and the twelve uncounted items with the reason.

Not a fault of the repository: the reviewer's opening correction that "there is no new sieve in this repo". None is claimed; the README now says so in words.

Left open, as the reviewer says: the 69-digit class number (still running, about 35 hours of processor time so far); the gain of round 32 (1.82 times) being more than my count of bytes allows (1.43), cause not measured; novelty resting on searches; nothing reviewed by a mathematician.

**57A. The 10,019-digit check, done properly.** All 4,096 candidates of round 16's 10,019-digit run (`gpu_big.py`, the same list rebuilt), each re-tested on the processor with GMP's Fermat test to base 3. PASS if the processor's passes are exactly the three numbers the card reported: none missed, none extra. `python checks/check_big.py full`. About 40 minutes on 10 processes.

**57A: PASS.** All 4,096 candidates re-tested with GMP (70 minutes on 6 processes, kept to 6 so as not to disturb timings on the card): the processor finds 3 primes, the same three the card reported in round 16; none missed, none extra. So "the card missed nothing" now holds at 10,019 digits on a sample that contains primes. Recorded in `results/check_big.json` under `full_10019`.

## Round 48: a quadratic multiplier for the proven shape, head to head (written 2026-12-02, before the program was written or run)

Where it comes from. The user brought a suggestion from another chat: our proven shape is N = 2^b − k·2^a + 1 with a = b/2 and k = 3m, m a plain counter. Replace the counter by the roof formula's quadratic, with its constant built so that small primes can never divide N, and keep the proof. The other chat's own words: the formula is valid, its advantage is unverified. The user asked for it to be run, with the coefficient changed so that base 3 still proves every prime, at several sieve depths and not only the deepest, counting total computing time, with graphs: "the quadratic method might lose at extreme sieve depths but win at shallower depths when total computation time is considered."

The two shapes. Both are N = 2^b − 3m·2^a + 1, tested by the same program (`gpu_proven.py`, `gpu_proven_big.py`), so one test costs the same for both and every pass is a proof by Proth's theorem with base 3.
- Counter: m = B + j, j = 0, 1, 2, …
- Quadratic: m = B + 3t² + 3t, t = 0, 1, 2, … This is k = n² + n + A with n = 3t + 1 and A = 3B − 2, which keeps k a multiple of 3 for every t, so base 3 still works. B is built by the Chinese remainder method so that for each prime p from 5 to 47 the equation 3t² + 3t + B ≡ r_p (mod p) has no solution, where r_p is the one value of m at which p divides N. Then no prime up to 47 divides any candidate. (2 and 3 never divide either shape.)
The same B starts both, so the multipliers are the same size.

The sieve. One new program, `gpu/gpu_duel.py`, sieves both shapes the same way on the card: for each prime p up to the depth it works out where p strikes (one place in every p for the counter; two places or none for the quadratic, which needs a square root modulo p) and strikes a window of candidates. Depths: none, 100, 1,000, 10^4, 10^5, 10^6, 10^7, 10^8, 10^9. Time is counted in full for a job of a stated size: working out the strikes, striking, and testing every survivor.

**58A. Is everything right?** (i) For 100,000 quadratic candidates at 1,002 digits, no prime from 5 to 47 divides any, and every N is 2 modulo 3. (ii) For each shape, a window of 100,000 candidates at 1,002 digits sieved to 10^6: a candidate is struck exactly when it shares a factor with the product of all primes below 10^6 (checked with GMP, both ways). (iii) For each shape, every one of 20,000 survivors at 309 digits re-tested on the processor with GMP: the set of passes equals the card's exactly, and it holds at least 100 primes. PASS if all three hold.

**58B. Primes per test.** At 309 digits, about 1,000,000 survivors of each shape at each depth; at 1,002 digits about 300,000. Predictions: with no sieve the quadratic has about 2.3 times the counter's primes per test (the product of p/(p − 1) over the primes 5 to 47); at every depth from 1,000 up the two agree. PASS (for my prediction) if, at each size, the ratio with no sieve is between 2.0 and 2.6, and at every depth from 1,000 up the two differ by less than 3 standard errors, and pooled over those depths by less than 3%.

**58C. The user's question: total time.** Primes per second, everything counted, at each depth, at 309 and at 1,002 digits. The suggestion is SUPPORTED if at either size the quadratic's best rate over all depths beats the counter's best rate over all depths by at least 5%, or if at some depth of 1,000 or more it beats the counter at the same depth by at least 5% and by more than 3 standard errors. Otherwise NOT SUPPORTED. Prediction: not supported. I expect the quadratic to win clearly only where there is no sieve at all or a sieve to 100; to tie from 1,000 up; and to fall slightly behind at the deepest depths, because working out its strikes costs a square root for each prime (my guess: 1.5 to 3 times the counter's cost for that step). Also reported, no pass mark: the same comparison when the strikes are worked out once and reused over many windows (a long run), where that extra cost disappears.

**58D. At 10,019 digits.** Too few primes can be counted here to compare the shapes directly (about 13 in a batch of 8,192), so this is measured in parts: the sieve's time for each shape at each depth with this size's b, one test rate (the same program for both), and the survivors left; primes per hour are then worked out with the law checked in 58B. One batch of 4,096 survivors of each shape at depth 10^9 is run as a sanity check, and every prime it gives is confirmed with GMP. PASS (for the suggestion) on the same 5% rule, on the worked-out rates. Prediction: the two within 2% at every depth from 1,000 up. Beyond 10^9 nothing is measured: our sieve to 10^13 exists only for the counter, and I will say only what the measured per-prime costs imply.

### Round 48 results, as first run (2026-12-02)

`gpu/gpu_duel.py`; results in `results/gpu_duel.json`. One change of tool, made before any number was seen: `gpu_proven.py` stops without a message at 1,002 digits, so that size was tested with `gpu_proven_big.py` (15,000 tests a second), the same program for both shapes.

- **58A: PASS.** (i) 100,000 quadratic candidates of 1,002 digits: none divisible by a prime from 5 to 47, all 2 modulo 3. (ii) 100,000 candidates of each shape sieved to a million (12,308 of the counter's left, 29,285 of the quadratic's): none struck without a factor below a million, none left with one. (iii) 20,000 survivors of each shape at 309 digits: GMP finds 685 and 755 primes, the card the same ones; no verdict differs.
- **58B at 309 digits: FAIL on the letter, by the edge of my band; the substance held.** Primes per 1,000 tests, counter and quadratic: no sieve 4.22 and 11.03 (2.61 times; my band was 2.0 to 2.6); depth 100: 11.74 and 12.37; 1,000: 17.39 and 17.56; 10^4: 23.15 and 23.22; 10^5: 28.91 and 28.95; 10^6: 34.68 and 34.68; 10^7: 40.40 and 40.36; 10^8: 46.22 and 46.18; 10^9: 51.90 and 52.02. From 1,000 up every pair is within 1 standard error and the pooled ratio is 1.002. At depth 100 the quadratic is still 5% ahead (4 standard errors): its edge over the counter does not stop at 47, because which larger primes can divide it is a matter of luck in the constant, and that luck is used up only gradually.
- **58C at 309 digits: NOT SUPPORTED.** Best rate with everything counted: counter 54,976 proven primes a second (depth 10^9), quadratic 50,240 (depth 10^8), ratio 0.914. Depth by depth, quadratic over counter: 3.41 with no sieve; 1.05 at 100; 1.02, 1.02, 1.01, 1.03, 1.02 from 1,000 to 10^7; 1.00 at 10^8; 0.82 at 10^9. So the user's guess about the shape of the curve is right: ahead at shallow depths, behind at the deepest. But the lead from 1,000 up is 1 to 3%, under the 5% asked. It is real (3 standard errors at some depths) and its cause is visible: the quadratic needs a window 2.4 times smaller for the same number of survivors, so there is less to strike and gather. At 10^9 it loses because working out its strikes takes 0.30 seconds against 0.03 (10 times, where I guessed 1.5 to 3), in a job whose testing takes one second. If the strikes are worked out once and reused over many windows, the quadratic is 2 to 3% ahead at every depth from 1,000 up, the deepest included.
- **58B and 58C at 1,002 digits: not usable as run; my design was at fault twice.** (1) The time to test the same number of candidates with the same program came out anywhere from 18.5 to 23.0 seconds from one run to the next, in two clumps near 19.3 and 22.5, whichever shape was being tested (the processor was busy with test 57A). That swing of a sixth is far larger than anything being measured, so the depth-by-depth rates are noise: the rule as written even calls the suggestion SUPPORTED, on a depth (10^7) where the quadratic's tests happened to fall in the fast clump and the counter's in the slow one. That cannot be a property of the shape and I do not count it. (2) The quadratic shows 2 to 7% fewer primes per test at every depth from 100 up (pooled 0.961, a FAIL of the 3% mark), but the nine depths reuse the same candidates, one inside the next, so that is one sample of about 4,800 primes seen nine times, and by itself it is 1 standard error low. Pooling it as if it were nine samples was wrong.
- **58D as first worked out: NOT SUPPORTED, but my working was wrong.** I took "primes per candidate" for the quadratic from the 1,002-digit run and used it at 10,019 digits. It is not a constant of the shape: each size has its own constant B, and the 10,019-digit one happens to be richer (its sieve leaves 2.54 times the counter's share, the 1,002-digit one's 2.39). That error made the quadratic look 9% worse at every depth. Measured parts, which stand: the test rate is 22.2 a second; a job of 8,192 tests takes 368 seconds; the whole sieve to 10^9 takes 0.08 seconds for the counter and 0.30 for the quadratic. Sanity batches of 4,096 at depth 10^9: 12 proven primes for the counter and 7 for the quadratic, all 19 confirmed by GMP; 6.6 were expected in each, and such counts are too small to compare, as said beforehand.

**Re-run, registered before it was run (2026-12-02).** Same shapes, same program, three changes of design:
- Fresh candidates: places from 10,000,000 on, beyond every window used above, so the sample is new.
- The two shapes' survivors are tested together in one batch at each depth, and the testing time is shared out by the number of candidates. One test costs the same for both shapes (same program, same size), so this removes the swing without favouring either.
- The density question gets one large sample of its own in place of nine nested ones.

**58B′.** At 1,002 digits and depth 10^6, 1,500,000 survivors of each shape from places 50,000,000 on. PASS if the quadratic's primes per test are within 3% of the counter's and within 3 standard errors. Prediction: pass.

**58C′.** At 1,002 digits, all nine depths, 300,000 survivors of each shape, tested together as above. SUPPORTED on the same rule as 58C (best against best by 5%, or 5% and 3 standard errors at some depth from 1,000 up). Prediction: not supported; the picture of 309 digits again, with the quadratic 0 to 2% ahead from 1,000 to 10^8 and the loss at 10^9 smaller than at 309 digits (0.3 seconds in a job of 20).

**58D′.** At 10,019 digits, worked out again with the right rule: from depth 1,000 up both shapes get the same primes per test (which is what 58B and 58B′ test), namely the counter's, e^γ × ln(depth) ÷ ln N; with no sieve and at depth 100 the quadratic gets its own measured share advantage. Same 5% rule. Prediction: the two within 0.1% at every depth from 1,000 up, because the sieve is under a thousandth of the job.

### Round 48 results, the re-run (2026-12-02)

`python gpu/gpu_duel.py rerun`, `shares`, `verdict`, `picture`. The sieve with a window that starts elsewhere was checked first (20,000 places of each shape from place 10,012,345, sieved to a million, against GMP: none wrong either way).

- **58B′: PASS.** 1,002 digits, depth 10^6, fresh candidates: the counter gives 16,297 proven primes in 1,530,902 tests (10.645 per 1,000), the quadratic 16,501 in 1,524,596 (10.823). Ratio 1.017, 1.5 standard errors. So the 4% deficit of the first run was the luck of one sample, as suspected: on a new and larger sample the quadratic is, if anything, slightly ahead, and within noise either way.
- **58C′: NOT SUPPORTED.** 1,002 digits, 300,000 survivors of each shape at each depth, tested together. Best rate with everything counted: counter 217.9 proven primes a second, quadratic 218.5, both at depth 10^9: ratio 1.003. Depth by depth, quadratic over counter: 2.23 with no sieve; 0.95 at 100; 1.00 at 1,000; 1.03, 1.02, 1.02, 1.03, 1.02 from 10^4 to 10^8; 1.00 at 10^9. Each of those from 1,000 up has a standard error of 2 to 3.5%, so none is a win by the rule (5% and 3 standard errors), and none is a loss. Working out the strikes costs the quadratic 0.30 seconds against 0.03 at 10^9, as at 309 digits, but here the job tests for 22 seconds and it hardly shows.
- **58D′: NOT SUPPORTED.** 10,019 digits, a job of 8,192 tests (368 seconds at 22.2 tests a second). On a window of 4,000,000 the sieve to 10^9 leaves 0.0814 of the counter's candidates and 0.2049 of the quadratic's. Worked-out proven primes an hour, counter and quadratic: no sieve 10.4 and 26.2 (2.52 times); depth 100: 28.9 and 30.8 (1.07); from 1,000 up the same to four figures (42.9, 57.0, 71.1, 85.3, 99.5, 113.7, 127.9), the quadratic 0.06% behind at 10^9 because of its 0.3 seconds. This panel is arithmetic on measured parts plus the rule that both shapes have the same primes per test from depth 1,000 up; that rule is what 58B (309 digits, to 0.6%) and 58B′ (1,002 digits, to 1.1%) tested, and it is not tested at this size.

**What round 48 says.** The suggestion is correct mathematics and it works: every prime it gives is proven, and with no sieve at all it finds 2.2 to 3.4 times as many primes a second as the counter. The user's guess about the shape of the comparison was right as well: the quadratic is ahead at shallow depths and loses its lead as the sieve deepens. But the crossover comes very early. A sieve to 1,000 costs a few thousandths of a second and already removes the whole advantage, to within a few per cent; from there to 10^8 the two are level (at 309 digits the quadratic keeps a real edge of 1 to 3%, because it has fewer candidates to strike; at 1,002 digits the same 1 to 3% is inside the noise); at 10^9 the quadratic's dearer strikes cost it 18% on a one-second job and nothing measurable on a longer one. So by the 5% rule fixed beforehand it is NOT SUPPORTED at any of the three sizes, and the reason is round 14's again: richness built into the formula and richness bought by sieving are the same thing, and the sieve is nearly free. Nobody would run either shape without a sieve.

Where I was wrong: I predicted the cost of working out the quadratic's strikes at 1.5 to 3 times the counter's; it is 10 times at depth 10^9. I predicted the two would agree from depth 1,000 up and they do, but I did not expect the quadratic to be still 5% ahead at depth 100 at 309 digits; the constant's luck with the primes just above 47 lasts that far. My first design at 1,002 digits could not answer the question (above), and my first working at 10,019 digits was wrong (above).

Not measured: depths beyond 10^9. Our sieve to 10^13 exists only for the counter. If the quadratic's strikes stay about ten times as dear to work out for each prime, then at 10^13, where that step took the counter 71 seconds of a 43-minute sieve, it would add about ten minutes to the quadratic's sieve; on a 100,000-digit batch of ten hours that is under 2%. That is arithmetic from one measured ratio, not a measurement.

### Round 48, a third method (written 2026-12-02, before it was run)

The user asked for three methods to be compared: A, the existing linear method; B, the quadratic method; C, the CRT-optimised quadratic method. The table they pasted lost its formulas (they were pictures), so the coefficients are my reading of the names, stated here so it can be corrected:
- **A, linear:** m = B₀ + j. The counter above.
- **B, quadratic, constant not optimised:** m = B′ + 3t² + 3t with B′ a number of the same size drawn at random, with no attention to small primes. One draw can be lucky or unlucky, so three are run (seeds 1, 2, 3), each reported by itself.
- **C, CRT-optimised quadratic:** m = B₀ + 3t² + 3t with B₀ built so that no prime from 5 to 47 divides any candidate. The quadratic above.
All three are N = 2^b − 3m·2^a + 1, so base 3 proves every prime and the test program is the same.

**58E.** At 309 digits (500,000 survivors of each of the five sequences at each depth) and at 1,002 digits (150,000 of each), fresh candidates (places from 100,000,000 on), all nine depths, and at each depth all five tested together in one batch with the testing time shared out by number, as in 58C′. Reported: primes per 1,000 tests and proven primes a second with everything counted, for each. Judged on the same rule as before, each quadratic against A: it counts as better if its best rate over all depths beats A's best by at least 5%, or if at some depth from 1,000 up it beats A at that depth by at least 5% and 3 standard errors.

Predictions. With no sieve: C about 2.2 to 2.6 times A. The three B's scattered around A, each somewhere between 0.6 and 1.6 times A, because for a constant drawn at random each small prime either never divides the candidates or divides twice as many, by the toss of a coin. From depth 1,000 up: all five level, within noise. At depth 10^9: both kinds of quadratic behind A at 309 digits by about the same amount as before (their strikes cost the same to work out); level at 1,002 digits. Verdict I expect: neither B nor C counts as better than A.

**58E, result: neither quadratic counts as better than the linear method.** `python gpu/gpu_duel.py three 32`, `three 104`, `verdict3`; picture `report/figures/fig_duel_three.png`. Speed with everything counted, as a multiple of A's at the same depth (primes per test, as a multiple of A's, in brackets):

| Depth | B, draw 1 | B, draw 2 | B, draw 3 | C |
|---|---|---|---|---|
| 309 digits, no sieve | 0.46 (0.46) | 0.98 (0.98) | 0.69 (0.69) | 2.64 (2.64) |
| 100 | 0.88 (0.90) | 1.02 (1.03) | 1.02 (1.03) | 1.09 (1.08) |
| 1,000 | 0.97 (1.01) | 1.02 (1.03) | 0.99 (1.01) | 1.03 (1.02) |
| 10^4 to 10^7 | 0.91 to 0.95 (1.00) | 0.97 to 0.99 (1.00) | 0.96 to 0.99 (1.01 to 1.02) | 1.02 to 1.04 (1.00) |
| 10^8 | 0.86 (1.01) | 0.92 (1.01) | 0.91 (1.02) | 0.99 (1.01) |
| 10^9 | 0.61 (1.01) | 0.64 (1.01) | 0.63 (1.01) | 0.68 (1.01) |
| 1,002 digits, no sieve | 0.60 (0.60) | 0.62 (0.62) | 1.23 (1.23) | 2.44 (2.44) |
| 100 | 1.03 | 1.04 | 1.06 | 1.02 |
| 1,000 to 10^8 | 1.02 to 1.06 | 1.02 to 1.04 | 1.00 to 1.02 | 1.01 to 1.04 |
| 10^9 | 1.01 (1.03) | 1.02 (1.04) | 1.01 (1.03) | 1.02 (1.05) |

Best rate over all depths against A's best: at 309 digits B 0.81, 0.87 and 0.86, C 0.93; at 1,002 digits B 1.02, 1.03 and 1.01, C 1.04. No quadratic beats A by 5% and 3 standard errors at any depth from 1,000 up. Verdict by the rule: B not better, C not better.

What the three-way adds to the two-way:
- **B without a sieve is a lottery.** A constant drawn at random gave 0.46, 0.98, 0.69, 0.60, 0.62 and 1.23 times the linear method's primes per test. That is the whole reason for the CRT construction: C takes the lottery out and gets 2.4 to 2.6 times, every time.
- **From a sieve depth of 1,000 up it makes no difference which of the three is used.** Primes per test agree within noise for all five sequences at both sizes.
- **B is the worst of the three when sieving matters.** It pays the quadratic's dearer strikes and, unlike C, gets no smaller window in return. At 309 digits it runs 1 to 9% behind A from 10^4 to 10^7 where C runs 2 to 4% ahead.
- At 1,002 digits all four quadratic sequences sit 1 to 4% above A at every depth. They share one sample of A's candidates (the depths are nested), so this is one draw of A that came out about one standard error low, counted four times; it is not evidence that quadratics are better. The large separate sample of 58B′ put C at 1.017 ± 0.011 of A.

Where my predictions missed: I said each B would fall between 0.6 and 1.6 times A with no sieve; two of the six fell below (0.46 and 0.597). I said the quadratics would be behind at 10^9 at 309 digits "by about the same amount as before" (0.82); they were at 0.61 to 0.68, because this job was half the size of the earlier one (500,000 tests, under half a second of testing), so the fixed 0.3 seconds of working out strikes weighs twice as much. That makes the point about the deepest sieves sharper: how much the quadratic loses there depends entirely on how long the job is: 32 to 39% on a half-second job, 18% on a one-second job, 1 to 2% or nothing on a job of twenty seconds or more.

### Round 48, the three methods with their exact coefficients (written 2026-12-02, before it was run)

The user then sent the table as a picture, so the coefficients are now known. N = 2^b − k·2^a + 1 with:
- **A, existing linear method:** k = 3(2n + 1)
- **B, quadratic method:** k = 3(n² + n + A)
- **C, CRT-optimised quadratic method:** k = 3(n² + n + A_CRT)

The same source asks for: sieve time, candidates surviving, proven primes per 1,000 tests, total time, and proven primes per GPU-hour, with size, hardware, proof and sieve depth the same for all three, and treats a difference below 5% as a tie. That is the rule already used here.

How 58E differs from this, so nobody has to guess: its A stepped through every m where this A takes only the odd ones; its quadratics were 3t² + 3t + constant (n² + n + constant with n = 3t + 1) where these are n² + n + constant with every n, the factor 3 being put in outright. I expect none of that to matter, since in each case a prime p still strikes one place in p (linear) or two places or none (quadratic), but it is cheap to run them exactly as written and not argue.

**58F.** The three formulas exactly as above, m = k/3, in the same program. A_CRT is built so that n² + n + A_CRT never takes the value r_p modulo p for any prime p from 5 to 47; A is drawn at random of the same size, three draws. Sizes 309 digits (500,000 survivors of each sequence at each depth) and 1,002 digits (150,000), places from 100,000,000 on, the nine depths, all sequences tested together in one batch at each depth. A check first: 20,000 places of each sequence sieved to a million against GMP, struck exactly when there is a factor below a million. Reported for each: the five measures above. Same rule: a quadratic counts as better than A if its best rate beats A's best by 5%, or it beats A at some depth from 1,000 up by 5% and 3 standard errors.

Predictions: as 58E. With no sieve C about 2.2 to 2.7 times A, the B draws scattered between about 0.45 and 1.6; all level from depth 1,000 up; at 10^9 the quadratics behind at 309 digits (0.6 to 0.7 on this half-second job) and level at 1,002 digits. Verdict I expect: neither B nor C better than A. Not possible here, and said so: the comparison at depth 10^13 that the same source mentions (our sieve beyond 10^9 exists only for the linear method) and a direct count at 10,019 digits or above (a 5% difference would need about a million tests of each, some fifteen hours).

**58F, result: with the exact coefficients, neither B nor C is better than A.** `python gpu/gpu_duel.py exactcheck`, `exact 32`, `exact 104`, `verdict4`; picture `report/figures/fig_duel_exact.png`. The check passed for all five sequences (20,000 places each: none struck without a factor below a million, none left with one; none of C's candidates divisible by a prime from 5 to 47).

The five measures at three depths (all nine are in `results/gpu_duel.json`):

| Size, depth | Method | Survivors of candidates | Sieve time | Proven primes per 1,000 tests | Total time | Proven primes per GPU-hour |
|---|---|---|---|---|---|---|
| 309 digits, none | A | 510,000 of 510,000 | 0 | 4.10 | 0.45 s | 16.7 million |
| | B (three draws) | all | 0 | 3.13, 3.08, 5.40 | 0.45 s | 12.8, 12.5, 22.0 million |
| | C | all | 0 | 10.80 | 0.45 s | 44.1 million |
| 309 digits, 10^6 | A | 508,972 of 4,176,049 | 0.01 s | 34.48 | 0.46 s | 137.2 million |
| | B | about 507,000 of 5.7, 5.7 and 3.3 million | 0.03, 0.03, 0.01 s | 34.70, 34.65, 34.45 | 0.48, 0.48, 0.46 s | 132.6, 132.4, 136.9 million |
| | C | 508,511 of 1,608,198 | under 0.01 s | 34.44 | 0.45 s | 140.6 million |
| 309 digits, 10^9 | A | 505,412 of 6,218,753 | 0.07 s | 51.78 | 0.51 s | 184.2 million |
| | B | about 508,000 of 8.6, 8.6 and 5.0 million | 0.34, 0.34, 0.31 s | 52.06, 51.56, 51.70 | 0.79, 0.79, 0.76 s | 120.5, 119.9, 124.0 million |
| | C | 512,405 of 2,429,670 | 0.30 s | 52.02 | 0.75 s | 128.6 million |
| 1,002 digits, none | A | 153,000 of 153,000 | 0 | 1.57 | 9.55 s | 90,480 |
| | B | all | 0 | 1.03, 1.96, 1.52 | 9.55 s | 59,566; 113,100; 87,841 |
| | C | all | 0 | 3.58 | 9.55 s | 206,596 |
| 1,002 digits, 10^9 | A | 153,121 of 1,888,306 | 0.06 s | 16.20 | 9.74 s | 916,984 |
| | B | about 153,000 of 2.4, 1.3 and 1.6 million | 0.31, 0.30, 0.31 s | 16.04, 15.96, 16.13 | 10.0 s | 884,745; 880,848; 889,907 |
| | C | 153,197 of 692,589 | 0.30 s | 16.63 | 9.99 s | 918,466 |

Primes per GPU-hour as a multiple of A's, depth by depth. 309 digits: C 2.64 with no sieve, 1.08 at 100, 1.01 to 1.03 from 1,000 to 10^7, 0.99 at 10^8, 0.70 at 10^9; the three B's 0.76, 0.75, 1.32 with no sieve, 0.95 to 1.01 from 1,000 to 10^7, 0.90 to 0.95 at 10^8, 0.65 to 0.67 at 10^9. 1,002 digits: C 2.28 with no sieve, 0.99 to 1.03 from 1,000 up, 1.00 at 10^9; the B's 0.66, 1.25, 0.97 with no sieve, 0.92 to 1.01 from 1,000 up. Best against best: at 309 digits C 0.96 and B 0.88 to 0.93 of A; at 1,002 digits C 1.00 and B 0.96 to 0.97. No win by the rule at any depth from 1,000 up. So it is the same picture as 58E with the formulas written the other way, as expected; my predictions held this time (C with no sieve inside 2.2 to 2.7; the B draws inside 0.45 to 1.6; the quadratics at 0.65 to 0.70 at 10^9 on the half-second job).

One thing the two runs show side by side: in 58E all four quadratic sequences at 1,002 digits sat 1 to 4% above A, in 58F the three B's sit 2 to 4% below A and C level with it. Each run has its own sample of A's candidates, shared by every comparison in that run, and it came out a little low in one and a little high in the other. That is the size of the noise at 150,000 tests, and neither is a real difference.

**The three runs side by side (added 2026-12-02; arithmetic on the saved results, no new run).** The source of the suggestion also asks for more than one run and proposes bands: under 5% a tie, 5 to 10% modest, 10 to 25% meaningful, 25 to 50% substantial, above 50% a strong reason to look further. C against A was measured three times on separate candidates (58C or 58C′, 58E, 58F). Proven primes per second with all time counted, C as a multiple of A:

| Sieve depth | 309 digits, three runs | Mean | Band | 1,002 digits, three runs | Mean | Band |
|---|---|---|---|---|---|---|
| none | 3.41, 2.64, 2.64 | 2.89 | above 50% | 2.23, 2.44, 2.28 | 2.32 | above 50% |
| 100 | 1.05, 1.09, 1.08 | 1.07 | modest | 0.95, 1.02, 1.03 | 1.00 | tie |
| 1,000 | 1.02, 1.03, 1.02 | 1.02 | tie | 1.00, 1.01, 0.99 | 1.00 | tie |
| 10^4 | 1.02, 1.02, 1.01 | 1.02 | tie | 1.03, 1.03, 1.00 | 1.02 | tie |
| 10^5 | 1.01, 1.02, 1.02 | 1.02 | tie | 1.02, 1.04, 1.00 | 1.02 | tie |
| 10^6 | 1.03, 1.03, 1.03 | 1.03 | tie | 1.02, 1.01, 1.02 | 1.02 | tie |
| 10^7 | 1.02, 1.04, 1.03 | 1.03 | tie | 1.03, 1.03, 1.03 | 1.03 | tie |
| 10^8 | 1.00, 0.99, 0.99 | 0.99 | tie | 1.02, 1.04, 1.02 | 1.03 | tie |
| 10^9 | 0.82, 0.68, 0.70 | 0.73 | 27% behind | 1.00, 1.02, 1.00 | 1.01 | tie |
| best against best | 0.91, 0.93, 0.96 | 0.94 | 6% behind | 1.00, 1.04, 1.00 | 1.02 | tie |

Each single figure has a standard error of about 1% at 309 digits and 3 to 5% at 1,002 digits. Read together the three runs say something a single run could not: from a depth of 1,000 to 10^7 at 309 digits the CRT quadratic is ahead every time, by 1 to 4%, and that is beyond chance (three runs, each about 1% uncertain, all between 1.01 and 1.04). At 1,002 digits the same depths give 0.99 to 1.04, about 2% ahead on average, which at that size is inside the noise. So there is a small real edge, about 2%, and its cause is the one seen in 58C: fewer candidates to strike for the same number of survivors. It is well inside the tie band, and it turns into a loss at the deepest sieve on short jobs. The only depths outside the tie band are no sieve (far above 50%, but nobody runs without a sieve), a sieve to 100 at 309 digits (7%, modest), and 10^9 at 309 digits (27% behind).

What a result would mean. Supported: the quadratic becomes the proven shape's multiplier. Not supported: it is one more case of round 14's finding, that built-in richness and sieving are the same resource, now shown for proven primes with the time counted.

## Round 49: ideas from three notes written in another chat (written 2026-12-02, before any run)

The user brought three short notes ("research handoffs") from another chat, all about the proven roof N = 2^(2m) − k·2^m + 1. The notes say themselves that their benchmark figures were claimed in that chat with no code or logs and must be reproduced. The user's instruction: try the ideas; where an idea already exists, use it as a benchmark; keep any variation worth keeping, add it to the control panel beside the original, and keep track of everything for the rewrite of the paper.

Sorted first, by what our own files show:

| Idea in the notes | Where it stands here |
|---|---|
| Roof-specific reduction, B² ≡ kB − 1 with B = 2^m | **Already ours since round 16.** It is the `fold` in `gpu_proven.py` and `gpu_proven_big.py` ("2^b = n·2^a − 1 … folded back with one small multiplication and one subtraction"). The notes' claimed speeds for it on a processor (4.37 times GMP's squaring at 33,280 bits; a whole proof 3.18 times faster) are testable: 59A to 59C below. |
| Direct proof with base 3 | **Already ours** (round 16). |
| Adaptive sieve depth: stop when sieving a candidate out costs more than testing it | **Done in substance in round 23** (break-even depth about 10^10 at 10,019 digits, 10^12 at 30,209, 10^13 at 101,108) and visible again in round 48's curves. Not built as an automatic rule. |
| Linear CRT wheel, k = 3(Wn + r) | Not tried. The note's own (unverified) figures have it losing. By round 48 I expect it to equal the CRT quadratic's small edge without the quadratic's dear strikes. Cheap to test in round 48's harness: 59D. |
| A sister formula N = 2^m − k | **That is the roof formula** (round 12). The note's question, whether restricting k gives a cheap proof, has the answer "yes, and the restriction is the proven roof": N − 1 needs a known factor of about a third of its length, which forces k + 1 to be a multiple of a large power of two. |
| Low-weight coefficients k = 2^a + 2^b + 1 | Not tried, and not planned: our fold already multiplies by k with one word multiplication for each limb, so shifts would save almost nothing, while the supply of such k is tiny. Said here so it is on record as a judgment, not a test. |
| Signed-digit exponents | In our programs a set bit of the exponent costs one multiplication by 3, a cheap pass over the number, not a full multiplication. What that pass costs can be measured: 59E. |
| Search several roof exponents with one sieve | Plausible and unbuilt: our sieve beyond 10^9 spends nearly all its time making the primes (43 minutes to 10^13, of which working out the strikes is 71 seconds), so one pass could serve several sizes at once. Worth it only when several sizes are wanted. Noted, not tested. |
| Reciprocal symmetry, B + 1/B ≡ k, and Lucas sequences | No test proposed. A proof already costs one exponentiation, the least possible, so a Lucas-type test could at best equal it. Left as a question for a mathematician. |
| A graphics-card engine specialised to this one modulus | **That is what `gpu_proven_big.py` and `gpu_proven_ntt.py` are.** One known soft spot remains from round 24: at 101,108 digits the fold takes 30 of every 110 milliseconds. Tuning it is a real candidate (up to about 1.3 times), noted for later with its own test. |
| Faster than LLR or PFGW (the established programs)? | **Not tested, and it is the comparison this project lacks.** It needs those programs downloaded, so it waits for the user's yes. |

**59A. The fold is exact, on the processor.** `checks/roof_fold.py`: squaring modulo N = B² − kB + 1 by the notes' identity (cut the square into four pieces a, b, c, d to the base B; x² ≡ (a − c − kd) + (b + kc + (k² − 1)d)B; fold again while needed; one final correction), against GMP's x·x mod N. For m = 128, 1,024 and 16,640 and 200 random odd multiples of 3 for k at each (up to 2^61), 50 random x each plus the edge values 0, 1, 2, B − 1, B, B + 1, N − 2, N − 1. PASS if every result agrees.

**59B. The notes' squaring speeds.** Their claim: against "GMP squaring and reduction", 0.36 times at 256 bits, 2.14 times at 2,048 bits, 4.37 times at 33,280 bits. Measured here with gmpy2 on one thread: the folded squaring against x·x mod N, best of five repeats of 2,000 squarings (200 at 33,280 bits). The claim counts as REPRODUCED at a size if our ratio is within a fifth of theirs (0.29 to 0.43; 1.71 to 2.57; 3.50 to 5.24). Prediction: slower than GMP at 256 bits; about 1.5 to 2.5 at 2,048 bits; 2 to 3.5 at 33,280 bits, so I expect the last one not to be reproduced.

**59C. The notes' whole-proof speed.** Their claim: the proof of 2^33280 − 11169·2^16640 + 1 in 5.331 seconds with GMP's modular exponentiation and 1.678 seconds with the fold, 3.18 times. Measured here: gmpy2.powmod(3, (N − 1)/2, N) against the same exponentiation done with the folded squaring, both required to return N − 1; best of three. REPRODUCED if our ratio is at least 2.54 (within a fifth). Prediction: 1.3 to 2.2, because GMP's exponentiation does not divide at each step (it uses Montgomery's method), so there is less to save than in 59B.

**59D. The linear CRT wheel, in round 48's harness.** m = r + W·n with W = 5 × 7 × … × 47 and r chosen so that no prime from 5 to 47 ever divides a candidate; k = 3m. Against method A (k = 3(2n + 1)) and method C (the CRT quadratic), all three tested in one batch at each of the nine depths, at 309 digits (500,000 survivors each) and 1,002 digits (150,000). Same rule: better if best against best is 5% up, or 5% and 3 standard errors at some depth from 1,000. Prediction: the wheel matches C wherever C is ahead (2.3 to 2.7 times with no sieve, 1 to 3% from 1,000 to 10^7) and does not share C's loss at 10^9, because its strikes are as cheap to work out as A's. Not better than A by the rule, but the best of the three.

**59E. What the multiplications by 3 cost.** In this shape the exponent (2^m − k)·2^(m−1) has a set bit at every step of its first half (all but the lowest 64 bits of 2^m − k are ones) and none in its second half. So the two halves of one test differ by exactly the multiplication by 3. At 10,019 digits with `gpu_proven_big.py`, 2,048 candidates: time 60 seconds of steps from the start of the first half, and 60 seconds of steps from the start of the second half, after a warm-up, twice each in turn. PASS (worth pursuing) if a first-half step is more than 5% slower than a second-half step. Prediction: 2 to 6%. (Written after I noticed, before any run, that my first wording of this test, choosing multipliers with few set bits, is impossible for this shape.)

### Round 49 results so far (2026-12-02)

- **59A: PASS.** `python checks/roof_fold.py exact`. 34,800 squarings at m = 128, 1,024 and 16,640, edge values included: none differs from GMP's x·x mod N. The notes' identity is exact, as it had to be: it is the fold our card programs already use.
- **59B: the claimed squaring speeds are NOT REPRODUCED at any of the three sizes, though at the large size the fold is much faster than dividing.** One thread, gmpy2 (GMP 6.3): at 256 bits the fold is 0.16 times GMP's speed (claimed 0.36); at 2,048 bits 0.76 times (claimed 2.14); at 33,280 bits **3.21 times** (claimed 4.37; 3.50 was needed to count). At the two small sizes my fold is a dozen calls from Python for each squaring and that overhead swamps it; a version written in C would do better there, so those two figures say little about the idea. The large one is fair, and matches my prediction (2 to 3.5).
- **59C: NOT REPRODUCED by a hair, and in substance about right; my own prediction was too low.** The whole proof of 2^33280 − 11169·2^16640 + 1: GMP's modular exponentiation 3.379 seconds, the folded version 1.335 seconds, **2.53 times** (claimed 3.18, from 5.331 and 1.678 seconds; 2.54 was needed to count as reproduced). Both return N − 1, so both prove it. I predicted 1.3 to 2.2 and was wrong: the fold saves more against GMP's Montgomery reduction than I expected. So on a processor the roof-specific reduction is worth about two and a half times at this size, which is real. It is not new to this project: our card programs have used it since round 16 and do 22 to 28 of these proofs a second at this size, against under one a second here on one processor thread. One use for the processor version: re-checking proven primes about two and a half times faster than with GMP's general routine.
- **59D: the linear CRT wheel is not better than A by the rule, and it is the best-behaved of the three.** `python gpu/gpu_duel.py wheel 32`, `wheel 104`, `verdict5`; picture `fig_duel_wheel.png`. None of 20,000 wheel candidates at either size is divisible by a prime from 5 to 31. Proven primes per GPU-hour as a multiple of A's, wheel then CRT quadratic: at 309 digits, no sieve 2.14 and 2.47; depth 100: 0.99 and 1.03; 1,000 to 10^7: 0.98 to 1.01 and 0.97 to 1.01; 10^8: 1.02 and 0.97; 10^9: **1.01 and 0.69**. At 1,002 digits, no sieve 2.15 and 2.61; 1,000 to 10^8: 0.99 to 1.01 and 0.94 to 0.96; 10^9: 0.99 and 0.92. Best against best: wheel 1.01 at both sizes, C 0.94 and 0.95. So the wheel gives the head start with no sieve (2.1 times, as predicted), is level with A everywhere from depth 100 up, and, as predicted, does not share the quadratic's loss at the deepest sieve, because its strikes are as cheap to work out as A's. It is not 5% better anywhere that matters, so it is not adopted either; but if a built-in head start were ever wanted, this is the form to use, not the quadratic. (In this run C sits 4 to 6% below A at 1,002 digits and the wheel level with it: again one sample of A's candidates, a little high this time.) The other chat's own unverified figures had the wheel losing slightly to the plain sieve at every depth; here it ties.
- **59E: FAIL, not worth pursuing.** `python gpu/gpu_duel.py times3`. At 10,019 digits, 2,048 candidates, two runs each: a step with the multiplication by 3 takes 4.694 ms, a step without it 4.590 ms, the same both times. That is 2.3% more for those steps and 1.1% of a whole test (I predicted 2 to 6% for the steps). Signed-digit exponents or cleverer chains could save at most that 1.1%.

**What round 49 says.** Of the ideas in the three notes: the central one, the roof-specific reduction, is real (2.5 times GMP on a processor) and was already in our programs; the wheel and the quadratic are head starts that a sieve makes worthless; the multiplications by 3 are too cheap to matter; and the comparison with established software, which the notes themselves called the open question, has now been made in round 50 and went against us for plain proven primes. Nothing from the notes changes which of our methods is kept.
- **A change to 59D, made before it was run.** As registered, the wheel was W = 5 × 7 × … × 47, about 10^17. Our test program holds the multiplier 3m in 63 bits, so m = r + W·n would pass its limit after about thirty candidates. The wheel is therefore W = 5 × 7 × … × 31 (about 3.3 × 10^10), which leaves room for ten million candidates. It builds in a little less than method C does (the product of p/(p − 1) over 5 to 31 is 2.18, over 5 to 47 it is 2.29), so my prediction with no sieve becomes about 2.1 to 2.5 times A. All three sequences are taken from place 0, which is fresh for these formulas. The rest stands.

## Round 50: against established software (written 2026-12-02, before anything was downloaded or run)

Why. Every speed in this project has been compared only with our own programs and with GMP. Both outside reviews said the comparison that matters is with the programs the large prime searches use. The user asked "so our method is the best?", was told that it has never been tested, and said to download those programs and run them.

Downloaded with the user's yes, from the projects' own pages: PRST 14.0 (`prst-14.0-win64.7z`, 2.2 MB, github.com/patnashev/prst; the tester written by PrimeGrid's developer on the gwnum library) and OpenPFGW 4.1.9 (`pfgw_win_4.1.9.7z`, 2.2 MB, sourceforge.net/projects/openpfgw). They are kept in `downloads/`, outside the public repository. They run on the processor (Intel i5-11400F, 6 cores); ours run on the graphics card (RTX 4070). So this is one home PC's processor against the same PC's graphics card, not like against like, and it says nothing about cost or electricity.

**60A. Do they agree our proven primes are prime?** 2^33280 − 11169·2^16640 + 1 (10,019 digits) and 2^100352 − 126231·2^50176 + 1 (30,209 digits), given to each program as written, and the spiral prime abs((19046 + 22i)^4096 − i)² of 35,061 digits given to PFGW as a whole number (a probable-prime test only: neither program has a proof for that shape). PASS if every program that accepts a number calls it prime (or probable prime, for the spiral one).

**60B. One test, one thread, same size.** For 10,019, 30,209 and 101,108 digits: the time each program takes on one thread for (i) our shape, 2^(2m) − k·2^m + 1 with a small k, and (ii) an ordinary Proth number k·2^n + 1 of the same length with a small k, the kind those programs are built for. Reported, no pass mark.

**60C. Tests a second for the whole PC, same size.** The best total rate each established program reaches on this processor (one copy on each of the 6 cores at once, each on one thread; also 12 copies), on ordinary Proth numbers of 10,019 and 30,209 digits, against our card program's rate for proven-roof candidates of the same length (22.2 tests a second at 10,019 digits measured today; 2.80 at 30,209 digits in round 24), and at 101,108 digits one copy with all threads against our 0.221. Both kinds of candidate are proven by the same theorem and, sieved equally deep, have the same chance of being prime, so tests a second is the fair measure. Verdict at each size: our program is AHEAD if it does at least 1.2 times the established best, LEVEL within a fifth either way, BEHIND below 0.8. Prediction, honestly: BEHIND at 10,019 digits (0.4 to 0.9), LEVEL or BEHIND at 30,209 (0.6 to 1.2), LEVEL or BEHIND at 101,108 (0.5 to 1.2). These programs have had decades of tuning and this processor has the wide vector instructions they use.

**60D. The spiral formula against the same yardstick.** Our tuned spiral does 9.76 tests a second at 24,604 digits and the two-word spiral 3.21 at 35,072 digits (each followed by a 15 to 20 minute proof on one processor core for the few that pass). Against the established best total rate on ordinary Proth numbers of those two lengths, same bands. Prediction: LEVEL or AHEAD (0.9 to 2).

What a result would mean. BEHIND: for plain proven primes of a given size, a home PC is better used running the established programs, and what this project has to offer is its formulas, its record of what does not work, and the spiral family, not raw speed. AHEAD at any size: worth saying, with the caveat above about unlike hardware.

### Round 50 results (2026-12-02)

`python checks/bench_established.py agree`, `single`, `whole`, `verdict`; results in `results/bench_established.json`. Both downloads arrived intact (PRST's checksum equals the one GitHub publishes; PFGW's size equals SourceForge's listing). The processor was not idle during the timings: our own space-spiral hunt was feeding the graphics card (one thread) and the class-number job was running (one thread). That can only have slowed the established programs, so it does not help us.

- **60A: PASS. Established software confirms our primes.** PRST and PFGW each prove 2^33280 − 11169·2^16640 + 1 prime (0.5 and 0.6 seconds) and 2^100352 − 126231·2^50176 + 1 prime (3.2 and 5.2 seconds). Given the 35,061-digit spiral prime of round 43 as a plain number, both call it a probable prime (4.5 and 4.1 seconds); neither has a proof for that shape, ours does. This is the first time programs written by other people have been run on our results on this PC.
- **60B. One test on one thread.** Seconds for each test, ordinary Proth number with a small multiplier, then our shape (a multiplier of half the length): at 10,019 digits PRST 0.073 and 0.44, PFGW 0.11 and 0.60; at 30,209 digits PRST 0.69 and 3.1, PFGW 1.1 and 5.2; at 101,108 digits PRST 13 and 36, PFGW 14 and 61. So these programs are 3 to 6 times slower on our shape than on the numbers they are built for: the special arithmetic they have for small multipliers does not apply to ours. It makes no difference to the comparison below, which gives them their best case.
- **60C: BEHIND at all three sizes.** Tests a second for the whole PC, their best arrangement against our card:

| Digits | Our proven roof on the card | PRST on the processor (best) | PFGW (6 at once) | Ours ÷ best | Verdict |
|---|---|---|---|---|---|
| 10,019 | 22.2 | 49.9 (12 at once) | 9.1 | 0.45 | BEHIND |
| 30,209 | 2.83 | 5.47 (12 at once) | 0.99 | 0.52 | BEHIND |
| 101,108 | 0.221 | 0.30 (6 at once) | 0.09 | 0.74 | BEHIND |

At 10,019 digits our best older figure is 28.7 tests a second (round 20); with it the ratio is 0.57, still behind. One copy of PRST with 6 threads is far slower than six copies with one thread each (14.5 against 43.9 at 10,019 digits), so the right way to use it at these sizes is one number to a core.
- **60D: the tuned spiral is LEVEL; the two-word spiral is just BEHIND.** At 24,604 digits our tuned spiral does 9.76 tests a second against PRST's 8.34 on ordinary Proth numbers of that length: 1.17. At 35,072 digits the two-word spiral does 3.21 against 4.10: 0.78, a hair under the 0.8 that would have counted as level.

**What round 50 says, plainly.** For proven primes of an ordinary kind at 10,000 to 100,000 digits, the established program on this PC's six-core processor tests about twice as many candidates a second as our programs do on its graphics card. My prediction was BEHIND at 10,019 digits and LEVEL or BEHIND at the others, and that is what happened; I thought the gap would close more at 101,108 digits than it did. Only the tuned spiral holds level, and it is a different family whose primes then need a proof of a quarter of an hour each. So the answer to "is our method the best?" is no: on speed, for plain proven primes, a home PC is better used running PRST. PFGW, the other established program, is slower than ours at every size (ours is 2.4 to 2.9 times PFGW's rate), which shows how much of PRST's lead is its arithmetic for small multipliers and its use of the processor's wide vector instructions.

Why, as far as I can tell without measuring inside either program: PRST squares a 33,000-bit number in about 2.2 millionths of a second on one core, using floating-point transforms on the processor's 512-bit vectors; our card program, with exact 64-bit whole-number transforms and one thread to a candidate, manages one squaring every 1.4 millionths of a second for the whole card. Six cores at 2.2 beat one card at 1.4. Graphics cards are known to win at millions of digits, where one number fills the card; at these sizes many small numbers on processor cores are hard to beat.

What is not shown: anything about cost, electricity, or other hardware; a comparison with graphics-card programs written by others for Proth numbers (they exist; none was downloaded); sizes above 101,108 digits, where the balance may shift toward the card.

## Round 51: the roof treated as a spiral (written 2026-12-02, before the program was written or run)

Why. Round 50 found our proven roof at 0.45 to 0.74 of the established program's rate, and the spiral level with it. The user asked whether our own shape can be made faster. The difference between the two families is the remainder step: the spiral's is free (it is built into the transform), while the roof forms a product of double length and then folds it back. At 101,108 digits the fold is 30 of the 110 milliseconds of a step, and the transform has 32,768 points for a number that fills 16,384.

The idea. N = 2^(2m) − k·2^m + 1 = (2^m − t)(2^m − t′), where t and t′ are the two roots of t² − k·t + 1 (so t·t′ = 1). N is the norm of 2^m − t, just as a spiral number is the norm of z^L − i, with the unit t in place of i. Write a number with 2L digits, digit j starting at bit ceil(j·m/L) (digits of two widths, the weighted transform of Crandall and Fagin, 1994). Arithmetic modulo N is then arithmetic of polynomials modulo Y^(2L) − k·Y^L + 1 with Y^L = 2^m. When k² − 4 is not a square modulo the transform prime P = 2^64 − 2^32 + 1, the numbers u + v·t form a field of P² elements, and a polynomial is fixed by its remainder modulo Y^L − t alone: the pair of digits (j, j + L) is one element c_j + c_(j+L)·t. Multiply it by a power of an L-th root of t, transform the two halves (two transforms of length L), square point by point, and come back the same way. Nothing of double length is formed and there is no fold: four transforms of length L against two of length 4L, so about half the transform work.

The price. The coefficients grow by about k(k + 2), so k must be small: the bound is L·k(k + 2)·2^(2w − 1) < P/2 with w = ceil(m/L). The candidates of one batch therefore differ in the exponent m and not in the multiplier k (today's roof is the other way round: one m, many k), their sizes differ by two bits a step, and the sieve changes: a prime p divides N exactly when 2^m is a root of x² − k·x + 1 modulo p. The proof is unchanged (Proth's theorem with base 3, which needs 3 to divide k). Multiples of 3 up to 30 with k² − 4 not a square modulo P: 12, 15, 21 and 30.

Not new. The weighted transform is Crandall and Fagin's; splitting by the factors of the modulus is the same step as round 43's two transform words; programs for numbers such as b^(2n) − b^n + 1 very probably work the same way. No search was made.

**61A. Is it exact? (run now, on the processor, in ordinary Python: `formulas/roof_slot.py`)** For L = 8, 32 and 128, each with three exponents m that are not multiples of L, and k = 12, 15, 21, 30: (i) 200 squarings of random numbers below N, each compared, as a whole number, with GMP's x² mod N; (ii) for L = 8 and 32 the coefficients before carrying compared one for one with those from schoolbook multiplication of the polynomials; (iii) the largest coefficient seen against the bound above; (iv) for L = 16, every m from 100 to 399 with each of the four k (1,200 numbers of 61 to 241 digits; the bound on the coefficients allows no larger m at this L): Proth's test with base 3 run through this arithmetic, its verdict compared with GMP's own exponentiation, and every number called prime checked with gmpy2's is_prime. PASS if there is no difference in (i), (ii) or (iv), no coefficient above the bound in (iii), and (iv) finds at least one prime (so that the verdicts are not all "composite"). Prediction: PASS.

Marks fixed now for the tests that need a graphics-card program, none of them run until the user says to go on:

**61B. The card program: every step equal to GMP's, and the same verdicts** on at least 2,000 candidates, fewer than 1 in 100 flagged for a re-test. PASS on no difference.

**61C. Faster than the present roof program?** Tests a second at about 101,108 digits (L = 8,192, m near 167,936) against the present 0.221, and at about 27,000 digits (L = 2,048, m near 45,000) against the present program's rate at that length measured the same day. PASS if at least 1.5 times at both. Prediction: 1.8 to 2.5 times at the larger size; less sure at the smaller.

**61D. Against the established program.** The same rates against PRST's best total rate on ordinary Proth numbers of the same length, timed the same day, with round 50's bands (AHEAD from 1.2, LEVEL within a fifth, BEHIND under 0.8). Prediction: LEVEL or AHEAD at 101,108 digits.

**61E. Does it find proven primes?** One hunt above 25,000 digits. PASS if it finds at least one prime, each one confirmed prime by PRST. Proven primes an hour, sieve included, are reported beside the present roof's figure, with no pass mark: tests a second alone do not settle which is the better way to find primes, because the two sieve differently.

What a result would mean. 61C passing would say the roof's handicap was the remainder step and can be removed for small k. 61C failing would say our transform itself, not the shape, is what holds the roof back.

### Round 51, first result (2026-12-02)

`python formulas/roof_slot.py test`; results in `results/roof_slot.json`. Two things were changed after the round was first drafted and before it was registered or run: the verdict test was moved from L = 8 with m up to 463 to L = 16 with m from 100 to 399, and one exponent at L = 32 from 777 to 707, because the bound on the coefficients does not allow the larger exponents at those lengths (my first draft had overlooked its own bound).

- **61A: PASS. The arithmetic is exact.** 36 combinations of length, exponent and k (L = 8, 32, 128; k = 12, 15, 21, 30; numbers up to 1,765 digits), 200 squarings each: 0 of 7,200 differ from GMP's x² mod N. At L = 8 and 32 the coefficients before carrying equal the schoolbook ones in all 4,800 squarings compared. The largest coefficient seen was always 1 to 5 bits under the bound (2^59 against 2^62 in the tightest case, L = 128 with 23-bit digits and k = 30). Verdicts: Proth's test with base 3 through this arithmetic agrees with GMP on all 1,200 numbers (L = 16, m from 100 to 399); it calls 14 of them prime and gmpy2 agrees on every one: (m, k) = (100, 21), (101, 21), (106, 12), (111, 12), (114, 12), (122, 30), (166, 12), (175, 21), (188, 21), (221, 12), (230, 12), (238, 15), (258, 15), (275, 12).

What this shows and what it does not. The roof can be squared with four transforms of half the number's length and no fold, for k = 12, 15, 21 or 30. That is a statement about correctness on a processor, at sizes up to 1,765 digits, in ordinary Python. It says nothing yet about speed: the factor of about two in transform work is arithmetic on paper until 61C is run on the card. Tests 61B to 61E are not run.

### Round 51, a change of plan before the card program (written 2026-12-02, before it was run)

While laying out the card program I found the plain form too tight. With only four multipliers (12, 15, 21, 30), a batch of 8,192 sieved candidates would need some 75,000 exponents for each, a spread of a fifth in size; and at 101,108 digits with 21-bit digits the bound leaves no room for k = 30 or for the multiplication by 3.

The scaled form. Divide every product by 2^m = Y^L, which costs nothing (multiply each point value by 1/t = k − t). The product's exponents then run from −L to 3L − 2 and each end is reduced once, so no coefficient is multiplied by k twice: the growth is k + 2 where the plain form's is k(k + 2), and the bound becomes L·(|k| + 2)·2^(2w − 1) < P/2. Numbers are kept as x·2^m (Montgomery's form with R = 2^m; the test starts from a 3 in place L and ends by comparing with minus a 1 in place L). That allows |k| up to about 500, of either sign, at both sizes of interest: about 170 multipliers, so a batch needs under 2,000 exponents for each and its sizes differ by about one part in a hundred.

**61A′. Is the scaled form exact?** (`python formulas/roof_slot.py scaled`.) As 61A, with ten multipliers spread over −509 to 509 (the two smallest, the middle one and the two largest of each sign): (i) for L = 8, 32, 128 and the same nine exponents, 200 squarings for each multiplier, each compared with GMP's x²·2^(−m) mod N; (ii) for L = 8 and 32 the coefficients compared one for one with schoolbook multiplication reduced the same way; (iii) no coefficient above the new bound; (iv) for L = 16 and m from 100 to 399, with the smallest and largest multiplier of each sign (1,200 numbers), Proth's test run in the scaled form against GMP's verdict, every prime checked with gmpy2. PASS on no difference, nothing above the bound, and at least one prime. Prediction: PASS.

61B to 61E stand as registered, for the scaled form. Added to 61B before any card program exists: the sieve over exponents must strike only true divisors (every strike of a sample checked) and, limited to primes below 100,000, must leave exactly the candidates a plain processor sieve leaves.

### Round 51, two more questions from the user (written 2026-12-02, before they were run; 61E was still running)

The user asked whether the roof finds larger primes faster, and whether the work can be shared out differently.

**61F. Does the card pull ahead at larger sizes?** The new roof program's rate (`python gpu/gpu_roof_slot.py rate`, plain settings, 8,192 at once if the card's memory allows, otherwise the largest batch that fits) at about 197,000 digits (L = 16,384, exponents near 326,700) and about 394,000 digits (L = 32,768, exponents near 654,400), against PRST's best total rate the same day on ordinary Proth numbers of the same length (six and twelve copies, one thread each). Round 50's bands. PASS if AHEAD (at least 1.2) at one of the two sizes. Prediction: the ratio rises with size (0.87 at 26,551 digits, 1.07 at 101,108): LEVEL to AHEAD at 197,000 digits, AHEAD at 394,000. This is a rate without finishing a test: a whole batch at these sizes would take a day or more and is not run.

**61G. Card and processor at the same time.** At 101,108 digits: the new roof program on the card (8,192 at once) while PRST runs eleven copies on the processor, one thread each, the twelfth thread left to feed the card; both timed over the same minutes. PASS if the two rates added are at least 1.7 times the better of the two measured alone today (0.402 and 0.374 tests a second, so at least 0.68). Prediction: PASS, about 0.72. Why it matters: if the two are level, the fastest way to find proven primes on this PC is to run both, and the control panel should offer that.

### Round 51, the sieve and the other ways to speed it up (written 2026-12-02, before any of it was written or run; 61E was still running)

The user, told that the new roof is level with the established program on tests a second but behind on sieving: "We need to then improve the sieve then, and explore the other options". Four tests, in the order of what I expect them to be worth.

**61H. A deeper sieve over the exponents.** The sieve of `gpu_roof_slot.py` stops at a billion because its primes are 32-bit numbers from a stored list. Above that the primes are made in slices on the card as in round 23 (`gpu_trillion.Slices`), and the strike uses 64-bit arithmetic. (a) Exact: every strike above a billion is checked on the processor (the divisor recorded must divide N), all of them, not a sample, and a candidate is thrown out only if its divisor is confirmed; and the share struck between 10^9 and 10^10 must be within three standard deviations of the predicted tenth. (b) Worth: seconds to reach 10^10, 10^11 and 10^12 for a batch's window at about 26,500 and about 101,000 digits. A depth is worth having when its seconds are fewer than the testing it saves. PASS if (a) holds and, at 26,500 digits, the best depth raises the predicted proven primes an hour, sieve time included, by at least 5% over the sieve to a billion. Prediction: PASS, about a sixth more at 26,500 digits (sieve to 10^11) and about a quarter more at 101,000 digits (to 10^12). (c) One more batch at about 26,500 digits with the deeper sieve; primes found against the prediction, reported, no pass mark (one batch gives about five primes, too few to judge a sixth).

**61I. Fewer passes over the card's memory.** By my arithmetic a step at 101,108 digits moves about 19 gigabytes through the card's memory in 60 milliseconds, some two thirds of what the card can move, so the step is probably held back by memory traffic and not by arithmetic. The program now makes nine passes over the work arrays: load and twist, three forward, the squaring, three back, carry. Change: the two halves are transformed in one loop, the load and twist are folded into the first forward pass and the squaring into the last, leaving seven. PASS if the self-test of 61B passes again unchanged and the rate rises by at least 5% at both sizes of 61C. Prediction: 5 to 20%; if the gain is under 5% the step is not memory-bound and my arithmetic above is wrong.

**61J. Would 32-bit arithmetic pay?** Graphics cards multiply 32-bit numbers faster than 64-bit ones. Two primes of 31 bits carry what one 64-bit word carries now, so a 32-bit transform has to do two modular multiplications in the time of one of ours just to draw level. A trial of the multiplication alone, in registers, with no memory traffic: long chains of products modulo P = 2^64 − 2^32 + 1 (as now) against Montgomery products modulo a 31-bit prime, the same number of threads. PASS (worth building a 32-bit transform) if the 31-bit rate is at least 2.2 times ours. Prediction: FAIL, 1.2 to 1.8 times: our prime's reduction needs no multiplication at all, which is why it was chosen. If 61I shows the step is memory-bound, 32-bit words would not help in any case, since they carry no more per byte.

**61K. How much room do the coefficients really leave?** (A measurement, no pass mark.) The digit size is set by a bound that holds even in the worst case, and it uses about a third of each 64-bit word. The largest coefficient actually met over at least 2,000 steps of a real batch, at L = 2,048 and L = 8,192, against that bound. Every two bits of room would allow one more bit in each digit, if a running error check (Gerbicz's, as the established programs use) were added to catch the rare overflow. Prediction: 8 to 10 bits of room, so digits of 25 bits where 21 are used now, which would stretch each transform length to numbers about a fifth longer; it would not speed up a size that already fits its length.

Looked at on paper only, not built. Lengths that are not powers of two would halve the cost at in-between sizes: the transform prime allows lengths 5 × 2^a (and 17 × 2^a), and the weights need 2 to have an L-th root, which it has for those but not for 3 × 2^a (checked by arithmetic below, before anything else). Many card threads working on one number, the layout of the programs for million-digit numbers: not tried; with 8,192 numbers at once the card is already full (16,384 at once was no faster in 61C).

### Round 51, lengths of 5 × a power of two (written 2026-12-02, before it was built or run)

I had set this aside as "looked at on paper only". The user asked why it was not built and tested. There was no good reason: the sizes timed so far happen to fit their lengths, so it would not have changed those figures, and I let that decide. It is on the list now.

What it is. The transform length L has been a power of two, so a number just too long for one length pays for the next, twice as long. With L = 5 × 2^a allowed, the lengths run 4,096, 5,120, 8,192, 10,240, …: a number in the lower part of a gap (between 2^a and 1.25 × 2^a digits pairs) gets a length 1.6 times shorter; one in the upper part gains nothing. (I wrote "halve the cost at in-between sizes"; 1.6 times at best, for about a quarter of all sizes, is the accurate statement.) How: one stage that splits the length-5M wrap-around product into five of length M (the Chinese remainder theorem for Z^(5M) − 1, with the fifth roots of unity modulo P), then the present power-of-two transform on each fifth. The weights need an L-th root of 2 and the twist an L-th root of t; both exist for L = 5 × 2^a (checked above), not for 3 × 2^a.

**61L.** (a) Exact: the self-test of 61B (steps against GMP, whole verdicts against GMP on at least 2,000 sieved candidates) at L = 5 × 2^a, for one small and one large a. (b) Worth: at about 60,000 digits (exponents near 100,000), which needs L = 8,192 among powers of two but fits L = 5,120, the rate with L = 5,120 against the rate with L = 8,192, both 8,192 candidates at once, the same day. PASS if (a) holds and the L = 5,120 rate is at least 1.3 times the other. Prediction: 1.4 to 1.55 times (1.6 from the length, less the cost of the extra stage).

### Round 51, a fairer 32-bit trial (written 2026-12-02, after 61J and before this was written or run)

61J passed where I predicted a fail: this card multiplies modulo a 31-bit prime 4.5 to 4.8 times as fast as modulo our 64-bit prime. But a real step runs at about a fifth of that bare multiplying speed (about 4 × 10^10 products a second against 2 × 10^11), so most of a step is moving data, and 61I's gain of 6 to 9% from two passes fewer says the same. Whether a 32-bit transform would pay is therefore still open.

**61M. A whole transform, 32-bit against 64-bit.** The same layout, length and batch as the roof's step at 101,108 digits (length 8,192, 8,192 candidates at once): (i) our forward and inverse transform of two 64-bit work arrays, as a step does now; (ii) the same for four 32-bit arrays, each modulo a 31-bit prime, which carry the same number of bits and take the same memory. Only the transforms are timed, no carrying. Exactness first: each 32-bit transform followed by its inverse must return its input, and a wrap-around square must equal Python's for 20 candidates. PASS (worth rebuilding the step on 32-bit primes) if (ii) takes at most two thirds of the time of (i). Prediction: between 0.6 and 0.9 of the time; I do not know which side of two thirds, which is why it is being measured.

## Round 52: going back through everything for what was missed (written 2026-12-02, before any of it was run)

The user: "go back through everything in all our work to see if there are things we have missed that we can go back and improve and test again." A first list from reading the ledger, in the order I expect them to matter. Each gets its pass mark here before it is run; more may be added, each written down before its run.

**62A. The new roof at 10,019 digits.** The present program there squares by Karatsuba's method (22.2 tests a second today; PRST 49.9 in round 50). The new roof program at length 1,024, exponents near 16,640, nine-pass and seven-pass builds, and PRST re-timed the same day on ordinary Proth numbers of that length. PASS if the better build does at least 1.5 times 22.2. Prediction: 40 to 60 tests a second, LEVEL with PRST or just behind.

**62B. The deeper sieve for the spiral formula.** Its sieve stops at four billion. The same gain is on offer (about a ninth more primes for each further factor of ten). Not built yet; to be registered in detail before it is.

**62C. The 69-digit formula's assumption.** Its interval for the richness is "under ERH". The bound used (te Riele and Williams, formula 3-2) assumes the Riemann hypothesis for the L-function of one Dirichlet character, which is the kind a computer-checked proof released on 20 November 2026 is reported to cover. No test: the wording in README, the ledger and the paper is to say exactly that, with the two cautions (that proof has no journal account yet; the class-number routine in PARI assumes a different, unproven version).

### Round 51 results: the scaled form and the card program (2026-12-02)

`python formulas/roof_slot.py scaled`; `python gpu/gpu_roof_slot.py selftest`, `rate`, `present`, `prst`, `verdict`, `hunt 2048 44100 hunt_26k`, `confirm hunt_26k`, `picture`. Results in `results/roof_slot.json` and `results/gpu_roof_slot.json`; picture `report/figures/fig_roof_slot.png`.

- **61A′: PASS.** 174 multipliers are usable up to 509 in size (87 of each sign). With ten of them: 0 of 18,000 squarings differ from GMP's x²·2^(−m) mod N; the coefficients equal the schoolbook ones in all 12,000 squarings compared; none above the bound; 0 of 1,200 verdicts differ from GMP, 11 primes, all confirmed.
- **61B: PASS. The card program is exact.** Steps x → x²/2^m and x → 3x²/2^m on 252 digit strings each (two of them extreme: every digit at its largest, and alternating signs) at about 3,191 digits (L = 256) and about 50,574 digits (L = 4,096): 0 of 1,008 differ from GMP, none flagged, no digit out of its range. The sieve over exponents, with the primes below 100,000, on 87,000 cells (500 exponents, 174 multipliers): 12,821 left, exactly the cells a plain processor sieve leaves, and 0 of 400 strikes checked have a wrong factor. Whole verdicts: 4,000 sieved candidates of 603 to 698 digits, 0 differ from GMP, 0 flagged, 63 primes; 2,000 of 3,011 to 3,056 digits, 0 differ, 0 flagged, 3 primes.
- **61C: PASS. About twice the present roof program.** Plain settings (5 transform stages a pass, 128 threads a block, 8,192 candidates at once), each timing in a fresh process, the present program (`gpu_proven_ntt.py`) re-timed the same day:

| Digits | New (tests a second) | Present program | Times faster |
|---|---|---|---|
| 26,551 | 7.01 | 3.34 | 2.10 |
| 101,108 | 0.402 | 0.221 | 1.82 |

  The smaller size was timed at exponents near 44,100, not 45,000 as registered: the largest exponent this length carries exactly is 45,056 and the timing spreads 900 either side. My prediction at the larger size was 1.8 to 2.5 times; it came in at the bottom of that. Tuning trials at 101,108 digits (40 seconds each; stages a pass / threads a block): 4/128 0.367, 5/64 0.399, 5/256 0.423, 3/128 0.319, 6/256 0.424 tests a second; 5/512 was refused by the card. The best is 5% above the plain settings, inside what counts as a tie in this project, so the plain settings stand.
- **61D: LEVEL at both sizes.** PRST re-timed the same day on ordinary Proth numbers of the same length, six and twelve copies at once: 8.07 tests a second at 26,551 digits and 0.374 at 101,108 (both with twelve copies). New roof ÷ PRST: **0.87 and 1.07**. The present roof program against the same figures: 0.41 and 0.59. Prediction (LEVEL or AHEAD at 101,108 digits): LEVEL.
- **A correction to round 50.** Round 50 timed PRST at 101,108 digits with six copies and with one copy on 6 or 12 threads, and took 0.30 tests a second as its best. Twelve copies, one thread each, give 0.374. So the present roof's standing at that size was 0.59 of PRST, not 0.74: round 50 flattered us there.
- **61E: PASS.** One batch: exponents 43,782 to 44,418 with all 174 multipliers, 110,838 cells, sieved by the primes to a billion in 0.2 seconds, 9,192 left (0.083); the 8,192 nearest the middle tested in 20.6 minutes (6.64 a second). 0 flagged. 5 passed on the card (about 4.9 predicted), each confirmed by GMP's own exponentiation (Proth's test with base 3, which is a proof) and each proved prime by PRST (5 of 5, 12 seconds): 2^87734 − (93)·2^43867 + 1 (26,411 digits); 2^87786 − (-417)·2^43893 + 1 (26,427 digits); 2^87848 − (186)·2^43924 + 1 (26,445 digits); 2^87922 − (-423)·2^43961 + 1 (26,468 digits); 2^88510 − (-219)·2^44255 + 1 (26,645 digits). All counted (tables, sieve, test, GMP check): 14.0 proven primes an hour at about 26,500 digits.

**What round 51 says, plainly.** The roof was slow because of its remainder step, not because of the graphics card or the language. Treated as a spiral, it needs no fold and half the transform work; the card program is exact, about twice as fast as the one it replaces, and level with the established program at 26,551 and 101,108 digits, where the roof stood at 0.41 and 0.59 of it. It found 5 proven primes of 26,411 to 26,645 digits in one batch.

What is not shown at this point. (1) Primes an hour against the established route. Tests a second are level, but candidates for the established programs can be sieved far deeper than a billion with existing sieves, and each factor of ten in sieve depth is worth about a ninth more primes at this depth; in 61A to 61E our sieve over exponents stops at a billion (61H, below, takes it further). The present roof, sieved to ten trillion, would give about 10 primes an hour at this size on paper (its sieve not counted); that figure is arithmetic, not a run. (2) The 10,019-digit size, where the present roof uses a different squaring (62A). (3) Whether the method is in print: not searched. (4) Other people's graphics-card programs: still not tried.

A correction to the program's own note. It said a pass is a proof "by Proth's theorem" because 2^m is above the square root of N. That is true for k > 0 only. For k < 0, 2^m is just below the square root (the panel helper noticed this). The proof stands by a short extra step: every prime factor of N is 1 modulo 2^m, and if N = (a·2^m + 1)(b·2^m + 1) then ab·2^m + a + b = 2^m + |k|, which forces ab = 1 and |k| = 2, impossible for |k| of 12 or more (the case s = 0 of the theorem of Brillhart, Lehmer and Selfridge). Three of the five primes of 61E have k < 0; PRST proved those too.

Where I was wrong. My first design (61A as registered) allowed four multipliers and could not have carried the multiplication by 3 at 101,108 digits; I found that only when laying out the card program. I had told the user "it only works for a few small multipliers (12, 15, 21 and 30)": true of the plain form, not of the scaled form that was built.

### Round 52, one more item, from what 61M showed (written 2026-12-02, before it was run)

61M (result below) found that the transforms are only half of a step: 29.7 of 60.7 milliseconds at 101,108 digits, and at 2.5 milliseconds for each pass over an array they move data at about the card's full speed. The other half is the loading, squaring and carrying passes, which by my count of bytes should take about 14 milliseconds and take about 31. One thing those passes do that the transforms do not: they read, for every digit of every candidate, three numbers from a table of twists (one row of the table for each of the 174 multipliers, 68 megabytes in all at this length, more than the card's cache) and one from the table of weights. That would double their memory traffic.

**62D. Do the twist tables hold the step back?** A probe first: the rate at 101,108 digits with the candidates of a batch drawn from 8 multipliers, so that the rows in use (3 megabytes) stay in the card's cache, against the rate with all 174, same build, same day, each in a fresh process. If the 8-multiplier rate is at least 5% higher, the tables matter, and the step is to be rebuilt so that twists and weights are worked out as the loop goes (a few more multiplications, which 61J showed are cheap) with nothing read from a large table; that build then has to pass 61B's self-test and is PASS if it is at least 5% faster than the seven-pass build with all 174 multipliers. If the probe shows under 5%, my count is wrong and nothing is rebuilt. Prediction: the probe shows 5 to 15%.

### Round 52, 62D: the probe, and a cheaper remedy tried first (written 2026-12-02, after the probe and before the remedy was run)

The probe: with 8 multipliers in the batch the seven-pass build does 0.531 tests a second at 101,108 digits, against 0.4375 with all 174 timed minutes before: 21% more, above the 5 to 15% I predicted. So the twist tables do hold the step back.

Before rebuilding the step, a remedy that costs nothing. In a batch the candidates stand in order of exponent, so neighbouring card threads use different multipliers and each reads its own row of the table. If the batch is sorted by multiplier, about 47 neighbouring threads share a row and read the same entries at the same moment, which the card's cache should serve.

**62D′.** The rate at 101,108 digits and at 26,551 digits, seven-pass build, all 174 multipliers, with the batch sorted by multiplier against the batch in random order, each in a fresh process the same day. PASS if sorting gives at least 5% at both sizes. Prediction: 10 to 20% at 101,108 digits, less at 26,551. If it passes, hunts sort their batches, and the rebuild with twists worked out on the fly is kept in reserve for whatever gap to the 8-multiplier figure remains.

### Round 51 results, continued: 61F to 61M (2026-12-02)

All timings: 8,192 candidates at once unless said, each in a fresh process, one job on the card at a time; PRST timed with the card idle. Results in `results/gpu_roof_slot.json` and `results/gpu_mulrate.json`; logs in `results/round51_queue.log`, `round51_queue_b.log`, `round52_queue_c.log`.

- **61F: FAIL as registered; my prediction was wrong.** With the program as it stood when 61F was written (nine passes, batch in random order): 0.1042 tests a second at 196,693 digits and 0.0263 at 393,989. PRST, best of six and twelve copies (twelve both times): 0.0937 and 0.0238. Ratios 1.11 and 1.10: LEVEL at both, AHEAD at neither. The card does not pull further away as the numbers grow; the step time simply doubles with the length (60.7, 120.3, 238.0 milliseconds). (With the two later improvements, 61I and 62D′, the ratios at these sizes are 1.43 and 1.38; that is a result of those tests, not a rescue of this one.)
- **61G: PASS.** At 101,108 digits, the card and the processor over the same minute: the roof on the card 0.401 tests a second (alone 0.402); PRST with eleven copies 0.365 (alone, twelve copies, 0.374). Together 0.766, which is 1.91 times the better of the two alone (1.7 asked; I predicted about 0.72 and it is 0.77). Neither slows the other to speak of. The fastest way measured so far to find big proven primes on this PC is both at once.
- **61H: PASS.** (a) Every strike above a billion was checked on the processor: 2,301 at 26,500 digits and 2,306 at 101,000, none with a wrong divisor; the numbers struck in each decade are as predicted (first decade 941 and 937 against 919 and 928). (b) Worth, for one batch's window, with the rate of 61C:

  About 26,500 digits (exponents 43,782 to 44,418):

| Sieve to | Left | Seconds so far | Primes an hour, one batch | Ten batches from one window |
|---|---|---|---|---|
| 10^9 | 9,192 | 0.2 | 1.00 | 1.00 |
| 10^10 | 8,251 | 3 | 1.11 | 1.11 |
| 10^11 | 7,505 | 34 | 1.19 | 1.22 |
| 10^12 | 6,891 | 336 | 0.99 | 1.29 |

  About 101,000 digits (exponents 167,612 to 168,259):

| Sieve to | Left | Seconds so far | Primes an hour, one batch | Ten batches from one window |
|---|---|---|---|---|
| 10^9 | 9,284 | 0.2 | 1.00 | 1.00 |
| 10^10 | 8,347 | 3 | 1.11 | 1.11 |
| 10^11 | 7,592 | 34 | 1.22 | 1.22 |
| 10^12 | 6,978 | 336 | 1.31 | 1.33 |

  Nearly all the time goes on making the primes (336 of 336 seconds to 10^12); the striking is almost free, so the cost does not grow with the number of candidates and a deep sieve pays best when one window serves many batches. Best for one batch: 10^11 at 26,500 digits (+19%, a sixth predicted) and 10^12 at 101,000 (+31%, a quarter predicted). (c) One more batch, with everything on (sieve to 10^11, seven passes, batch sorted by multiplier): exponents 42,625 to 43,375, 8,192 candidates tested in 15.7 minutes (8.71 a second), 0 flagged, 12 passed, 12 confirmed by GMP (about 6.2 predicted), PRST proves 12 of 12: 2^85988 − (-486)·2^42994 + 1 (25,885 digits); 2^85316 − (-450)·2^42658 + 1 (25,683 digits); 2^85736 − (-429)·2^42868 + 1 (25,810 digits); 2^85672 − (-306)·2^42836 + 1 (25,790 digits); 2^86162 − (-126)·2^43081 + 1 (25,938 digits); 2^86684 − (186)·2^43342 + 1 (26,095 digits); 2^85312 − (219)·2^42656 + 1 (25,682 digits); 2^86656 − (219)·2^43328 + 1 (26,087 digits); 2^85372 − (225)·2^42686 + 1 (25,700 digits); 2^85542 − (339)·2^42771 + 1 (25,751 digits); 2^85938 − (369)·2^42969 + 1 (25,870 digits); 2^85488 − (501)·2^42744 + 1 (25,735 digits). All counted, 40.0 proven primes an hour, against 14.0 for the first batch of 61E. Twelve where about six were predicted is a lucky batch (chance gives twelve or more about one time in forty); the fair figure for this set-up is the predicted 6.2 primes in 18.0 minutes, about 21 proven primes an hour, one and a half times the first batch's rate.
- **61I: PASS, at the bottom of my range.** The seven-pass build passes 61B's self-test unchanged (0 of 1,008 steps and 0 of 6,000 verdicts differ from GMP). Same settings, same day: 7.42 against 7.01 tests a second at 26,551 digits (+5.8%) and 0.4375 against 0.4021 at 101,108 (+8.8%); I predicted 5 to 20%. With four stages a pass it is no better than before (0.400). At the two largest sizes, in random batch order, it was no faster than nine passes (0.1022 against 0.1042, and 0.0244 against 0.0263); 62D found why.
- **61J: PASS, where I predicted a fail.** Products a second, in registers: 1.98e+11 modulo our 64-bit prime, 8.96e+11 modulo a 31-bit prime (4.53 times), 9.52e+11 in pairs (4.81 times). I predicted 1.2 to 1.8. Both chains were checked against Python first.
- **61K (a measurement).** Largest coefficient met: 2^58 at L = 2,048 with 22-bit digits (2,326 steps, 4,096 candidates), 2^57 at L = 8,192 with 21-bit digits, against a limit of 2^63: 5 and 6 bits of room, where I predicted 8 to 10. The larger run covered only 530 steps, not the 2,000 registered (it stopped at its ten-minute cap). So an error check would buy two or three bits a digit, about a tenth in length at in-between sizes: not worth a new error-checking scheme while 61L covers the same ground.
- **61L: PASS.** (a) Lengths 5 × 2^a are exact: 0 of 1,008 steps differ from GMP at L = 320 and L = 5,120 (about 3,974 and 63,217 digits), the sieve exact, 0 of 6,000 whole verdicts differ at L = 80 and 320. (b) At 60,206 digits: L = 5,120 does 0.941 tests a second, L = 8,192 0.673: 1.40 times (1.3 asked, 1.4 to 1.55 predicted). A caution found afterwards: the 5 × 2^a build has neither the seven passes nor any gain from sorting (0.943 sorted), so against a power-of-two length with both improvements its lead at this size would be about 1.05 times. It needs the same treatment before it is worth using (62E).
- **61M: FAIL.** The 32-bit transform is exact (there and back, and wrap-around squares against Python). Forward and inverse at length 8,192 for 8,192 candidates: two 64-bit arrays 29.7 milliseconds, four 32-bit arrays 33.8: 1.14 of the time, where two thirds or less was asked. The multiplication is 4.5 times faster and the transform is slower: a transform is limited by moving data, not by arithmetic. A 32-bit rebuild would not pay. The same figure shows that the transforms are only half of a step (29.7 of 60.7 milliseconds), which led to 62D.

### Round 52 results so far (2026-12-02)

- **62A: PASS.** At 10,019 digits (L = 1,024): 38.7 tests a second with nine passes, 45.9 with seven, 49.3 with seven passes, 16,384 at once and the batch sorted; the present program 22.2. So 2.22 times (1.5 asked; 40 to 60 tests a second predicted). PRST the same day: 55.0. Ratio 0.90: LEVEL, just behind.
- **62D, the probe: the twist tables do hold the step back.** 8 multipliers in the batch: 0.531 tests a second at 101,108 digits against 0.4375 with 174 (+21%; 5 to 15% predicted).
- **62D′: PASS. Sorting the batch by multiplier recovers all of it, at no cost.** All 174 multipliers, seven passes: 0.535 sorted against 0.4375 at 101,108 digits (+22%) and 8.63 against 7.42 at 26,551 (+16%). The sorted figure equals the 8-multiplier one, so the rebuild held in reserve is not needed. Hunts and the control panel now sort their batches. At the other sizes, sorted, seven passes: 48.0 at 10,019 digits, 0.1341 at 196,693, 0.0328 at 393,989 (nine passes sorted: 0.1174 and 0.0294, so once the tables are out of the way seven passes win there too).

**Where the proven roof stands after rounds 51 and 52**, tests a second, our card against PRST's best on ordinary Proth numbers of the same length on this PC's processor, all timed 2 December 2026 (`python gpu/gpu_roof_slot.py sizes`; picture `report/figures/fig_roof_slot_sizes.png`):

| Digits | Roof before round 51 | Roof now | PRST | Now ÷ PRST | Before ÷ PRST |
|---|---|---|---|---|---|
| 10,019 | 22.2 | 49.3 | 55.0 | 0.90 | 0.40 |
| 26,551 | 3.34 | 8.63 | 8.07 | 1.07 | 0.41 |
| 101,108 | 0.221 | 0.535 | 0.374 | 1.43 | 0.59 |
| 196,693 | not timed | 0.1341 | 0.0937 | 1.43 | |
| 393,989 | not timed | 0.0328 | 0.0238 | 1.38 | |

Said plainly: this morning the roof ran at about half the established program's rate. It is now level with it at 10,000 and 26,500 digits and about 1.4 times its rate from 100,000 to 400,000 digits. Four changes did it: squaring the roof like a spiral (about 2 times), seven passes (6 to 18%), sorting the batch (5 to 34%, more at larger sizes), and, for primes an hour, the deeper sieve (19 to 31%).

What this does not show. It is one graphics card (RTX 4070) against one six-core processor in the same PC; nothing about cost, electricity or other hardware. PRST is given its best case (its own kind of number, twelve copies). The established route can still sieve its candidates deeper than ours (ours now reaches 10^12 in five minutes; theirs commonly goes further). Graphics-card programs written by others have not been tried. No batch above 27,000 digits has been run to the end: the larger sizes are rates, and a 100,000-digit batch (about 4.3 hours) waits for the user's yes.

Where I was wrong in rounds 51 and 52: the plain form (four multipliers); "halve the cost" for the 5 × 2^a lengths (1.6 at best); 61F (the card does not pull away with size by itself); 61J (I predicted the 32-bit multiply would not be twice as fast; it is 4.5 times); 61K (5 to 6 bits of room, not 8 to 10); the program's note calling the proof "Proth's theorem" for negative k; and I had set the 5 × 2^a lengths aside without a reason until the user asked.

### Round 52, 62E: the 5 × 2^a lengths with the later improvements (written 2026-12-02, before it was built or run)

61L's build makes eleven passes over the work arrays (the nine of the first program and two for the split into five), and sorting the batch did nothing for it (0.943 against 0.941 tests a second at 60,206 digits). A power-of-two length with seven passes and a sorted batch would do about 0.90 at that size, so the lead of the 5 × 2^a length is nearly gone. Change: the load, the twist and the split into five in one pass; the two halves transformed together with the squaring folded into the last pass, as in 61I; the recombination of the five in one pass for both halves. Nine passes where there were eleven, and the table rows read in step by neighbouring threads once the batch is sorted.

**62E.** (a) The self-test of 61L again (lengths 80, 320 and 5,120), unchanged, must pass. (b) At 60,206 digits (exponents near 100,000), 8,192 at once, batch sorted by multiplier, the same day: L = 5,120 with the new build against L = 8,192 with seven passes. PASS if (a) holds and L = 5,120 is at least 1.15 times faster. Prediction: 1.2 to 1.35 times.

### Round 52, 62E result (2026-12-02)

- **62E: PASS, better than predicted.** (a) The folded build passes 61L's self-test unchanged at lengths 80, 320 and 5,120: 0 of 1,008 steps and 0 of 6,000 verdicts differ from GMP, the sieve exact. (b) At 60,206 digits, 8,192 at once, batches sorted, timed one after the other: L = 5,120 does 1.288 tests a second, L = 8,192 with seven passes 0.898: 1.43 times (1.15 asked, 1.2 to 1.35 predicted). With four stages a pass 1.201. Against 61L's first build (0.941) the folding and the sorting together are worth 1.37 times. The folded build is now the default for these lengths, and the control panel chooses among 2^a and 5 × 2^a.

### Round 52, 62C done (2026-12-02)

No test; a correction of wording. On 2 December the user said "Riemann's is proven". I had been treating it as open. A web check that day found a proof formalised in Lean, released by L. Alpöge on 20 November 2026 and verified by the Lean FRO and the Mathlib Initiative on 21 November, reported to cover the classical hypothesis and the one for Dirichlet L-functions, with no human-readable account published yet (sources: the Wikipedia article on the proof and an Al Jazeera explainer of 21 November; I have not read the proof). The 69-digit formula's interval (test 28) uses te Riele and Williams's formula (3-2), which assumes the hypothesis for the L-function of one Dirichlet character: the kind covered. README and the ledger now say so, with the cautions. Two things are unchanged: Bach's original paper has still not been read, and the exact class number (still running) comes from a PARI routine that assumes a different version of the hypothesis, for which no proof is reported.

### Round 52, 62H: a whole batch at 60,000 digits (written 2026-12-02, before it was run)

Every figure above 27,000 digits so far is a rate: no batch has been run to the end there, and the 5 × 2^a lengths have never carried a whole test at a large size outside the self-test. One batch settles both. It is under two hours, so it is not one of the long runs the user asked to be consulted about (the 100,000-digit batch still is).

**62H.** `python gpu/gpu_roof_slot.py hunt 5120 100000 hunt_60k 8192 1e12`, then `confirm hunt_60k`: 8,192 candidates of about 60,000 digits, exponents near 100,000, length 5,120, sieve to 10^12, batch sorted. PASS if it finds at least one prime, none of the card's passes is refused by GMP, PRST proves every one, and the card's rate over the whole batch is within a tenth of the 1.29 tests a second measured in 62E. Prediction: about 3 primes (the chance of none is about 1 in 18), in about 1.8 hours. If it passes, these are the project's longest proven primes (the longest now has 44,589 digits).

### Round 52: what the review looked at and set aside (2026-12-02; nothing here was run)

Going through the ledger line by line for things tonight's lessons might improve:

- **The spiral programs (two-word spiral, space spiral).** Their step makes eight passes over each work array; loading inside the first transform pass, as 61I did for the roof, would save one, worth perhaps 6 to 10% by the roof's experience. Sorting does not apply (their tables are the same for every candidate). Not built: the roof is now faster than either at the same size (8.6 tests a second at 26,551 digits against 8.0 for the two-word spiral at 24,662) and its test is its own proof, where each spiral prime costs a further quarter of an hour on the processor. To be done if the spiral family is wanted for its own sake. (62F, not registered as a test.)
- **62B, a deeper sieve for the spiral.** Still open, for the same reason: about a fifth fewer tests for the same primes, on a family that is no longer the fastest.
- **The roof formula (probable primes) at large sizes.** 4.2 tests a second at 24,000 digits and only probable primes; the new proven roof does twice that and proves. Above about 10,000 digits it is superseded; it remains the fastest at small sizes. The panel's description of it ("the one that reaches the biggest sizes") is out of date and is to be reworded.
- **The step-changing spiral.** General-purpose arithmetic (seven transforms a step); nothing from tonight applies directly. Not looked at further.
- **The polynomial results and the pattern rounds.** Not about speed; only the wording of 62C changed.
- **The transform itself.** By 61M's figures the transform passes move data at about the card's full rate, so the step is close to what this design can do on this card. What is left is outside the step: sieve depth, and using the processor at the same time (61G).

### Round 52, 62I: what stops us sieving deeper (written 2026-12-03, before anything was changed or run)

The user asked what stops us sieving deeper. Nothing in principle: the strike kernel takes primes up to 2^63. Two practical things do. (1) Time: 61H showed that nearly all of the sieve's time is making the primes (3, 31 and 302 seconds to 10^10, 10^11, 10^12; ten times longer for each further factor of ten), while each further factor of ten removes only about a thirteenth of the candidates. (2) I had overlooked that the faster prime maker of round 27 (`gpu_wheel.WheelSlices`, built to the same interface) was never wired into this sieve: the deep sieve still uses round 23's slower one. That was on my own list of leftovers.

**62I.** `deepen` given `WheelSlices` in place of `gpu_trillion.Slices`. (a) Same result: for the 26,500-digit window of 61H, sieved from a billion to 10^11 with each prime maker, exactly the same candidates left. (b) Faster: seconds to reach 10^12, same window, each in a fresh process. PASS if (a) holds and the wheel takes at most half the time. Prediction: a third to a seventh of the time (it was about 7 times faster as a prime counter). (c) If it passes: the time to 10^13 at 101,000 digits, and what that depth is then worth for one batch (it did not pay with the slower maker: about 50 minutes for a thirteenth fewer tests). Reported, no pass mark.

The second remedy needs no test: one sieved window can serve many batches, since the cost does not grow with the number of candidates (61H's last column); it only needs the survivors of a wide window to be kept on disk between batches, which is how the old roof's sieve to ten trillion already works.

### The 69-digit class-number job, stopped (2026-12-03)

`python checks/certify.py` on the 69-digit A had run since 1 December 02:37 and used 46.5 processor-hours without printing anything; PARI's routine reports no progress. The user: "That 69 number is taking ages." To estimate it, the same routine (`quadclassunit`) was timed on two random A of each size, on one thread while the card was busy: 30 digits 1.0 s, 34 digits 3.4 s, 38 digits 18.8 s, 42 digits 77 s, 46 digits 228 s. The time grows by about 3.9 times for every four digits (between 3.0 and 5.6 from step to step), which put the 69-digit job at about 160 hours in all, with a range from "should already be done" to several weeks. The user then said to stop it, and it was stopped (nothing is saved from it: the routine has no checkpoint).

What is lost and what is not. Lost: the exact value of C for the 69-digit formula. Not lost: the claim, which rests on the interval 5.8325 < C < 5.8515 (test 28), all of it above the published 5.65726388. The exact value would in any case have carried PARI's own assumption (a Riemann-type hypothesis of a kind not reported proven).

### Round 52, 62J: the card and the processor together, with our own programs only (written 2026-12-03, before it was run)

The user, on running the established program beside our card program (61G): "We need to use our own methods else we have not achieved anything." So PRST is a yardstick only from here on, and the question becomes what our own processor program adds. It is `checks/roof_fold.py` (the roof's own reduction on GMP's multiplication; 1.34 seconds for one test at 10,019 digits on one thread in 59C, where PRST takes 0.073). By that figure all twelve threads would manage about 6 tests a second against the card's 49.

**62J.** At 10,019 digits: the card program (16,384 at once, sorted) timed for a minute while eleven processes run `roof_fold.Roof(m, k).proth3()` on candidates of the same size, each process counting the tests it finishes in that minute. PASS if the card keeps at least 95% of its rate alone (49.3) and the processor adds at least 8% to it. Prediction: the card is not slowed; the processor adds 8 to 12% (4 to 6 tests a second). At larger sizes it will add less, since the card's lead over GMP grows with size; not measured.

What a result would mean. A pass says our own two programs can share the PC at no cost, for about a tenth more. It does not make the processor side competitive: that would need arithmetic of our own for the processor, written the way the card's was. That is a large piece of work which the user has not asked for.

### Round 52, 62H result (2026-12-03)

- **62H: PASS. Two proven primes of about 60,000 digits, the project's longest.** Exponents 99,581 to 100,418 with 174 multipliers, 145,812 cells, sieved to 10^12 in 363 seconds, 8,923 left; 8,192 tested at L = 5,120 in 109.2 minutes, 1.25 tests a second over the whole batch (1.29 measured in 62E; within a tenth). 0 flagged. 2 passed on the card, 2 confirmed by GMP (about 2.9 predicted), PRST proves 2 of 2 in 24 seconds: 2^199410 − (-399)·2^99705 + 1 (60,029 digits); 2^200580 − (111)·2^100290 + 1 (60,381 digits). All counted, 1.01 proven primes an hour at this size. The longest proven prime before this had 44,589 digits (the spiral formula, round 31). This is the first whole batch above 27,000 digits and the first whole test run on a length of 5 × 2^a outside the self-test.

### Round 52, 62I and 62J results (2026-12-03)

- **62I: PASS, a little short of my prediction.** (a) The 26,500-digit window sieved from a billion to 10^11 leaves exactly the same candidates with either maker of primes (fingerprint 42e087f2be31e7a2 both times; 7,505 left). (b) To 10^12, same window: 128 seconds with the wheel against 336 with the slices of round 23, 0.38 of the time (half or less was asked; I predicted a third to a seventh). Every strike confirmed on the processor, none wrong. (c) At 101,000 digits the wheel reaches 10^13 in 1230 seconds in all (1099 for the last factor of ten), leaving 6,405 of 9,284. For one batch that is worth 1.314 times the sieve to a billion, the same as stopping at 10^12 (1.317): it neither pays nor costs. For ten batches from one window it is worth 1.435 against 1.329. So what stops us sieving deeper is now only this: a depth beyond 10^12 has to be shared among several batches to pay.
- **62J: FAIL, by a hair.** At 10,019 digits the card kept its rate with eleven processor processes busy (48.85 tests a second against 49.26 alone, 99.2%), and our own processor program did 3.72 tests a second on those eleven processes: 7.6% of the card's rate, where 8% was asked. So our own two programs share the PC without getting in each other's way, and the processor adds about a thirteenth. The established program adds twelve times as much from the same processor (55 tests a second); the difference is its arithmetic, written for the processor over many years, against ours, which leans on a general-purpose library. A processor program of our own to match would be a project in itself; it was not started.

**Where the round ends (3 December 2026).** The user's instruction: finish and test this round, summarise everything, cut the public repository and the paper down to what is worth keeping, and stop pushing unless a last test is worth pursuing. Nothing in 62H to 62J calls for more: the 60,000-digit batch confirmed the rates, the faster prime maker is in, and our own processor program adds too little to change the picture. Ideas left on the table, none started: arithmetic of our own for the processor; a comparison with graphics-card programs written by others; one sieved window kept on disk for many batches; a batch at 100,000 digits (about 4.3 hours; needs the user's yes).

Not checked: whether this family is already known. Two-base generalized Fermat numbers a^L + b^L in ordinary whole numbers are classical (Björn and Riesel); a version in the Gaussian integers may well be in print. A search comes before any claim.

Literature search (2026-12-02, after rounds 33 and 34; a separate agent, report in `research/11_space_spiral_prior_art.md`; about 25 searches, 12 pages read, forums not covered). The family itself: PARTLY known. For ordinary whole numbers it is the classical two-base generalized Fermat family a^(2L) + b^(2L) (Björn and Riesel 1998; OEIS A291944, A253633); no version with Gaussian integers was found. Fast two-base arithmetic: PARTLY known. Percival (Math. Comp. 2003) extends the weighted transform to moduli a ± b with ab smooth, which covers the whole-number case; only the abstract was read, so whether it is the same mixed-power digits is not known. A proof when w is not a unit: NOT FOUND, for Gaussian or for ordinary two-base numbers, in agreement with 42D. Carries that never end: PARTLY known; number systems with a Gaussian rational base have expansions that never end (Rossi, arXiv:2505.14150, 2025; shift radix systems), with no simple test. "Not found in this search" is the strongest statement this supports; it is not a claim that anything here is new.

## What would count as a real speed-up

Only something that raises primes per unit of computing at a fixed size of number. More primes per row, or per formula, is not enough on its own if the same computing spent elsewhere finds just as many.
