# Record of the tests behind these results

Every experiment in this project had a pass mark and a prediction written down before it was run, by the same person and AI assistant who then ran it (nobody independent registered or witnessed them). This page lists the tests behind the four results kept here, with their verdicts, the failures included. The whole project ran more tests than these; the full laboratory record, in the order things happened, is `TESTS.md` in the version of this repository tagged `full-record-2026-12-03`.

**79 tests listed here: 61 passed, 18 failed.**

Test numbers: 2 to 4 and 28, the quadratic with a 69-digit constant; 15 to 21, the woven polynomials and what a sieve does to richness; 36 to 41 and 53, the spiral formula; 60, the comparison with established software; 61 and 62, the proven roof squared like a spiral.

| Test | Question | Verdict | Outcome |
|---|---|---|---|
| 1B | Does that give more primes per test? | Fail | 16.0 against 16.2 primes per 1,000 tests |
| 2A | Does the pattern score predict real primes (quadratics)? | Pass | Rank correlation 0.994 |
| 2B | Do we beat Euler's n² + n + 41? | Pass | 9.27 against 6.64 |
| 2C | Is the CPU search a record? | Fail | C = 4.66 against 5.367 (paper scale) |
| 3A | Is the GPU search correct? | Pass | Matches brute force exactly; rediscovers the 1990 and 2003 formulas |
| 3B | Is it at least 1,000 times faster? | Pass | 10^{17} values of A a second against 4 × 10^{8} |
| 3C | Does it beat C = 5.36708 below 3.26 × 10^{19}? | Pass | C = 5.44145; later certified 5.4415815. 5.36708 was not the highest published value |
| 4A | Is forced-prime mode correct? | Pass | Matches brute force and plain Python to 9 figures |
| 4B | C above 5.70 with A below 10^{70}? | Pass | C = 5.84198 (numerical; certification not finished) |
| 15A | Does the woven score match measured richness within 5%? | Pass | Within 0.3% |
| 15B | Do two woven shapes beat 10.34? | Pass | 11.34 |
| 15C | Are three woven shapes the richest at their size? | Pass | 12.48 at 30 to 36 digits |
| 16A | GPU woven search: score within 1% of measured? | Pass | Within 0.3% |
| 16B | Does the GPU search beat the CPU search? | Pass | 12.28 and 13.93 against 11.34 and 12.48 |
| 19A | Does a harder search beat 13.96 with three shapes? | Pass | 14.16 |
| 19B | Does a GPU-chosen fourth shape beat that? | Pass | 15.76 |
| 19C | Score within 1% of measured richness? | Pass | Within 0.7% |
| 20A | Sieved to 100,000, is every formula within 10% of 20.5? | Pass | 19.2 to 21.3 |
| 20B | Does the sieve add least to the richest formula? | Pass | 1.3 times for four shapes, 10 times for plain numbers |
| 21A | Does our class-number method reproduce 11.312 and 13.962? | Pass | 11.3120 and 13.9620 |
| 21B | Class-number values within 0.5% of the product scores? | Pass | 14.1473 against 14.163; 15.7698 against 15.758. Afterwards, 12.2687 for the 27-digit formula |
| 28A | Is the ERH bound implemented correctly (paper's table reproduced; four exact values inside their intervals)? | Pass | Four table values reproduced to four places; all four known constants inside their intervals |
| 28B | Does the whole ERH interval for the 69-digit quadratic lie above 5.65726388? | Pass | 5.83247 < C < 5.85146 |
| 36A | Spiral formula: does every prime factor below 100,000 obey the factor law? | Pass | 2,820 factors at L = 4, 8, 16; 0 exceptions |
| 36B | At least 100 times as many primes as a^16 + 1, and at least 0.8 of its richness? | Pass | 101,803 against 78 (1,305 times); richness 7.32 against 7.35 |
| 36C | Is (a² + b²)^L always one of the four curve point counts? | Pass | 200 of 200 primes |
| 36D | Does the first proof step prove 300 primes and no composite? | Fail | 0 of 300 proven: it asked for a point order that cannot exist |
| 36D′ | Corrected proof step: all 300 proven within 40 curves, no composite? | Fail | 299 of 300 within 40 curves (6.4 on average); 0 composites proven |
| 36E | Complex-base arithmetic exact, capacity at least 2^16.3 per word, one-word transform exact? | Pass | 1000 of 1,000 products exact; 18.99 bits per word (1.52 times the roof program); 200 of 200 transform products exact |
| 38A | Neighbour rule: are the curve point counts the norms of the neighbours, on all nine grids? | Pass | 900 of 900 |
| 38B | Does the factor law hold on all nine grids? | Pass | 18,599 factors, 0 exceptions |
| 38C | All primes proven and no composite, on all nine grids? | Fail | The grid x² + 2y² has no primes: its formula always factors |
| 38C′ | The same on the eight other grids? | Pass | 800 of 800 proven; 0 of 800 composites proven |
| 39A | Spiral formula on the graphics card: squarings exact, and verdicts equal GMP's? | Pass | 200 of 200 and 200 of 200 squarings exact; 0 of 20,000 and 0 of 2,000 verdicts differ |
| 39B | At least 1.3 times the roof formula's tests per second at about 24,000 digits? | Fail | 5.17 against 4.23: 1.22 times (predicted 1.5) |
| 39C | Is the spiral sieve right at L = 4,096? | Pass | 86,379 of 199,466 left; 0 wrong strikes; share 0.4331 against 0.4334 predicted |
| 39D | Proven primes of about 24,000 digits from one batch? | Pass | 6 found in 8,192 candidates, 6 proven (23,558 to 24,397 digits) |
| 39E | Division-free proof: all 300 primes proven, no composite? | Pass | 300 of 300 proven (6.2 curves on average); 0 composites |
| 39F | The plain curve always right; proofs with at most 1.5 curves on average; the six re-proven with 9 curves or fewer? | Pass | Point counts right for 474 primes; 1.00 curves on average; the six with 6 curves in total |
| 40A | Is the spiral sieve right at L = 8,192? | Pass | 41,388 of 99,720 left (44,277 to 46,740 digits); share 0.4150 against 0.4166 |
| 40B | A proven prime of at least 44,000 digits? | Pass | 1 found in 8,192 candidates, 1 proven |
| 41A | Tuned spiral arithmetic: every step still exact? | Pass | 0 of 800 steps differ from ordinary arithmetic |
| 41B | Tuned spiral arithmetic: verdicts equal GMP's? | Pass | 0 of 20,000 and 0 of 2,000 verdicts differ |
| 41C | Does the tuned routine find the proven primes again? | Pass | all 7 found; 0 of 320 verdicts differ from the untuned routine |
| 41D | Tuned spiral at least 1.15 times the untuned and 1.3 times the roof formula? | Pass | 9.37 tests a second: 1.82 times the untuned, 2.26 times the roof (predicted 1.2 to 1.35 times the untuned) |
| 53A | Spiral with two transform words for each digit: exact? | Pass | 0 of 800 results differ from ordinary arithmetic, up to 57,379 digits |
| 53B | Same verdicts as GMP? | Pass | 0 of 20,000 and 0 of 1,000 differ |
| 53C | A sieve for a window of grid points: right, and as thin as predicted? | Pass | 0 wrong strikes; 0 missed in 1,000; share left 0.428 against 0.433 |
| 53D | At least 0.8 of the tuned spiral's speed at about 24,600 digits? | Pass | 8.03 against 9.76 tests a second, ratio 0.82 |
| 53E | A proven prime of about 35,000 digits, between the old bands? | Pass | 1 passed on the card, 1 proven, largest 35,061 digits |
| 60A | Do PRST and PFGW (established programs) agree that our primes are prime? | Pass | both prove the 10,019- and 30,209-digit primes; both call the 35,061-digit spiral prime a probable prime |
| 60C | Our proven roof at least level (0.8) with the best established rate on this PC? | Fail | ours ÷ PRST: 0.45, 0.52 and 0.74 at 10,019, 30,209 and 101,108 digits |
| 60D | The spiral programs at least level (0.8) with it? | Fail | tuned spiral 1.17 at 24,604 digits; two-word spiral 0.78 at 35,072 |
| 61A | The roof squared like a spiral, with no fold: exact on the processor? | Pass | 0 of 7,200 squarings differ from GMP; 0 of 1,200 verdicts differ; 14 small primes |
| 61A′ | Its scaled form, which allows about 170 multipliers where the plain form allows 4: exact? | Pass | 0 of 18,000 squarings differ; 0 of 1,200 verdicts differ; 174 multipliers up to 509 |
| 61B | The card program: every step and every verdict equal to GMP's, and the sieve exact? | Pass | 0 of 1,008 steps differ; 0 of 6,000 verdicts differ, 0 flagged; sieve: 0 cells differ |
| 61C | At least 1.5 times the present roof program at both sizes? | Pass | 2.10 times at 26,551 digits; 1.82 times at 101,108 digits |
| 61D | At least level (0.8) with PRST's best on ordinary Proth numbers, timed the same day? | Pass | 0.87 at 26,551 digits (the roof before: 0.41); 1.07 at 101,108 digits (the roof before: 0.59) |
| 61E | Does it find proven primes above 25,000 digits, each confirmed by PRST? | Pass | 5 primes of 26,411 to 26,645 digits from 8,192 candidates; PRST proves 5 |
| 61F | Ahead of PRST (1.2) at 197,000 or 394,000 digits, with the program as it stood? | Fail | 1.11 and 1.10: level, not ahead (after 61I and 62D′: 1.43 and 1.38) |
| 61G | Card and processor at once: at least 1.7 times the better alone? | Pass | 0.401 + 0.365 = 0.766 tests a second at 101,108 digits, 1.91 times |
| 61H | A sieve past a billion: every strike true, and at least 5% more primes an hour at 26,500 digits? | Pass | 0 wrong divisors; primes an hour ×1.19 at 26,500 digits, ×1.31 at 101,000 |
| 61I | Seven passes over the card's memory in place of nine: exact, and at least 5% faster at both sizes? | Pass | +5.8% at 26,551 digits, +8.8% at 101,108 |
| 61J | Does the card multiply modulo a 31-bit prime at least 2.2 times as fast as modulo ours? | Pass | 4.53 times (I predicted a fail) |
| 61L | Lengths of 5 × a power of two: exact, and at least 1.3 times faster at 60,206 digits? | Pass | 1.40 times |
| 61M | A whole 32-bit transform in two thirds of the time of ours? | Fail | 1.14 of the time: slower, so no 32-bit rebuild |
| 62A | The new roof at 10,019 digits: at least 1.5 times the present program's 22.2 tests a second? | Pass | 49.3 tests a second, 2.22 times; 0.90 of PRST |
| 62E | Lengths 5 × 2^a with the folded passes: exact, and at least 1.15 times the best power-of-two length at 60,206 digits? | Pass | 1.288 against 0.898 tests a second: 1.43 times |
| 62H | A whole batch at 60,000 digits on a length of 5 × 2^a: at least one proven prime, each proved by PRST, at the measured rate? | Pass | 2 proven primes of 60,029 and 60,381 digits in 109 minutes; 1.25 tests a second |
| 62I | The faster prime maker in the deep sieve: the same candidates left, and a trillion in at most half the time? | Pass | 128 seconds against 336; the same candidates left |
| 62J | Our own processor program beside the card: card unslowed, and at least 8% added? | Fail | card 48.8 against 49.3 alone; the processor adds 7.6% |
| 62D′ | Sorting the batch by multiplier: at least 5% faster at both sizes? | Pass | +22% at 101,108 digits, +16% at 26,551; the roof is then 1.43 of PRST at 101,108 digits |
| 4C | a measurement with no pass mark (no size limit, not like-for-like) |
| 15D | a stretch question with a prediction and no pass mark |
| 20C | a report of rates with no pass mark |
| 38D | a measurement with no pass mark |
| 60B | a measurement with no pass mark (one test on one thread, established programs) |
| 61K | a measurement with no pass mark (the room the coefficients leave) |
| 62D | a probe; its pass mark was for a rebuild that the remedy 62D′ made unnecessary |
