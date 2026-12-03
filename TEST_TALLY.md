# Tally of the tests

Made by `report/build_report.js` from the result files, at the same time as the two documents. It lists every test that had a pass mark and was run, with its verdict. The pass marks themselves, written before each run, and the full results are in `TESTS.md` under the same numbers.

**224 tests: 164 passed, 60 failed.**

How to read the count:

- A test that was run again under a new, separately registered pass mark has its own row, marked with a prime (35A′, 42B′, 51D′ and so on). The first run keeps its own verdict.
- 36D has four rows (one for each size at which it was run) and 45E has two (two angles).
- A test whose result missed the letter of its pass mark is counted as failed, even where the thing tested turned out to hold; `TESTS.md` says so in each case.
- "Written before the run" means written into `TESTS.md` before the program was run, usually minutes or hours before, by the same person and AI assistant who then ran it. Nobody independent registered or witnessed the pass marks.
- Tests whose runs had not finished when this file was made are not in the list.

| Test | Question | Verdict | Outcome |
|---|---|---|---|
| 1A | Do pattern-rich rows of k·2^{n} − 1 hold more primes? | Pass | Rank correlation 0.53; top tenth of rows has 7.5 times the primes of the bottom tenth |
| 1B | Does that give more primes per test? | Fail | 16.0 against 16.2 primes per 1,000 tests |
| 1C | Does a row's first half predict its held-back half? | Pass | Rank correlation 0.38 |
| 2A | Does the pattern score predict real primes (quadratics)? | Pass | Rank correlation 0.994 |
| 2B | Do we beat Euler's n² + n + 41? | Pass | 9.27 against 6.64 |
| 2C | Is the CPU search a record? | Fail | C = 4.66 against 5.367 (paper scale) |
| 3A | Is the GPU search correct? | Pass | Matches brute force exactly; rediscovers the 1990 and 2003 formulas |
| 3B | Is it at least 1,000 times faster? | Pass | 10^{17} values of A a second against 4 × 10^{8} |
| 3C | Does it beat C = 5.36708 below 3.26 × 10^{19}? | Pass | C = 5.44145; later certified 5.4415815. 5.36708 was not the highest published value |
| 4A | Is forced-prime mode correct? | Pass | Matches brute force and plain Python to 9 figures |
| 4B | C above 5.70 with A below 10^{70}? | Pass | C = 5.84198 (numerical; certification not finished) |
| 5A | Does the pattern score work for cubics? | Pass | Rank correlation 0.904 |
| 5B | Does 3D beat 2D at the same search size? | Pass | 9.90 against 8.30 |
| 6A | Are the six families cyclic as claimed? | Pass | All-or-nothing roots at 99.5% of primes or more |
| 6B | Does richness rise 2D to 3D to 4D? | Pass | 8.30, 9.90, 10.34 |
| 6C | Does it keep rising to 5D and 6D? | Fail | 5D 11.48, but the 6D Gras family 7.73 (cannot dodge 3) |
| 7A | Are the 3D to 5D GPU searches correct? | Pass | Zero mismatches in about 40,000 root-count comparisons |
| 7B | Do 3D or 4D beat the certified 2D value at 19 digits or fewer? | Pass | 3D: 11.85 |
| 8A | 6D roots = quadratic roots × cubic roots, no exceptions? | Fail | 9 exceptions in 1,515 cases (coinciding sums); the dodging rule held in all |
| 8B | Does the combined 6D shape beat 5D? | Pass | 11.57 against 11.48 |
| 9A | Is every formula at least 4 times faster than random numbers? | Pass | 5.2 to 7.8 times |
| 9B | Is any formula method 20% faster than the standard sieve? | Fail | 0.95 to 1.10 times: a tie |
| 10A | Is the prime walk different from chance? | Pass | Largest imbalance 1,012; coin flips 1,208 to 6,884 |
| 10B | Can the walk predict the next turn? | Fail | 49.996% right |
| 11A | Is the constellation pipeline correct? | Pass | 131 of 131 sextuplets; 400 of 400 clusters proved |
| 11B | Is it 10 times a CPU sieve (CPU test)? | Fail | 5 times |
| 12A | Is the GPU Fermat test correct? | Pass | 20,000 of 20,000 at three sizes |
| 12B | Is the pipeline now 10 times a CPU sieve? | Pass | About 200 times: 2,112 sextuplets a second |
| 13A | Is the GPU prime factory correct at 100 and 300 digits? | Pass | 20,000 of 20,000; 300 of 300 pass BPSW |
| 13B | Is it 10 times the one-core champion at every size? | Pass | 1,400 to 2,970 times |
| 14A | Are 3D to 5D correct on the GPU? | Pass | 20,000 of 20,000 each |
| 14B | Is 5D 100 times its CPU rate? | Pass | 2,434 times |
| 14C | Does 5D beat 2D on the GPU at the same size? | Fail | 0.87 of 2D |
| 15A | Does the woven score match measured richness within 5%? | Pass | Within 0.3% |
| 15B | Do two woven shapes beat 10.34? | Pass | 11.34 |
| 15C | Are three woven shapes the richest at their size? | Pass | 12.48 at 30 to 36 digits |
| 16A | GPU woven search: score within 1% of measured? | Pass | Within 0.3% |
| 16B | Does the GPU search beat the CPU search? | Pass | 12.28 and 13.93 against 11.34 and 12.48 |
| 17A | Is the mirror (LLR) test correct? | Pass | 517 of 517 primes, no composite passed |
| 17B | Is it faster than 2D at every size? | Fail | 0.53, 1.02, 1.70, 0.99 |
| 18A | Is the roof formula's test correct? | Pass | 20,000 of 20,000 at three sizes |
| 18B | Is it at least 1.5 times 2D from 100 digits up? | Fail | 2.13, 1.46, 1.52: missed at one size by 0.04 |
| 19A | Does a harder search beat 13.96 with three shapes? | Pass | 14.16 |
| 19B | Does a GPU-chosen fourth shape beat that? | Pass | 15.76 |
| 19C | Score within 1% of measured richness? | Pass | Within 0.7% |
| 20A | Sieved to 100,000, is every formula within 10% of 20.5? | Pass | 19.2 to 21.3 |
| 20B | Does the sieve add least to the richest formula? | Pass | 1.3 times for four shapes, 10 times for plain numbers |
| 21A | Does our class-number method reproduce 11.312 and 13.962? | Pass | 11.3120 and 13.9620 |
| 21B | Class-number values within 0.5% of the product scores? | Pass | 14.1473 against 14.163; 15.7698 against 15.758. Afterwards, 12.2687 for the 27-digit formula |
| 22A | Roof formula at 1,002 digits: verdicts equal Python's, and 50 sampled primes proved? | Pass | 2,000 of 2,000 verdicts agree (plus 3,000 of 3,000 sieved); 50 of 50 proved by PARI, 50 of 50 pass BPSW |
| 22C | Does the squaring shortcut add 15% at 309 digits? | Fail | 184 digits: 0.56 times; 309 digits: 0.72 times; 617 digits: 0.99 times; 771 digits: 1.18 times; 1002 digits: 2.99 times. Slower at the size the test named, much faster at the largest sizes |
| 23A | Roof program and FFT squaring correct at 2,004, 5,010 and 10,019 digits? | Pass | 200, 200, 200 of 200 verdicts agree; Python confirms 40 of 40, 10 of 10, 3 of 3 GPU primes; FFT exact on 200, 200, 200 of 200 |
| 23C | Is FFT squaring faster than schoolbook at 10,019 digits? | Fail | 2,004 digits: 0.03 of schoolbook speed; 5,010 digits: 0.11 of schoolbook speed; 10,019 digits: 0.31 of schoolbook speed |
| 24A | Is the proven roof correct, and are its primes confirmed independently? | Pass | 20,000 of 20,000 verdicts at three sizes; PARI proved 1200 of 1200 sampled primes |
| 24B | Are proven primes at least 0.8 as fast as the roof formula's probable ones? | Fail | 0.58, 0.48, 0.87, 0.69 at 78, 106, 184, 309 digits |
| 25A | Is the deep sieve correct (same survivors, right positions, no prime lost)? | Pass | Identical to the old sieve at equal depth; 4,000 positions checked; the same 10,917 primes at 309 digits |
| 25B | Is the deep sieve 1.3 times faster at 309 and 1,002 digits? | Pass | 78 digits: 1.93 times; 184 digits: 2.27 times; 309 digits: 1.79 times; 1,002 digits: 1.32 times |
| 26A | Does Karatsuba squaring give the same verdicts, confirmed by PARI? | Pass | 2,004 digits: 0 of 16,384 differ; 5,010 digits: 0 of 8,192 differ; 10,019 digits: 0 of 4,096 differ |
| 26B | Is Karatsuba 1.3 times faster at 5,010 and 10,019 digits? | Pass | 2,004 digits: 1.38 times; 5,010 digits: 2.70 times; 10,019 digits: 3.14 times |
| 27A | Do GMP on the CPU and the GPU give the same verdicts? | Pass | 0 of 3,000,000 differ at 78 digits; 0 of 120,000 differ at 309 digits; 0 of 8,000 differ at 1,002 digits; 0 of 240 differ at 5,010 digits |
| 27B | Is the GPU at least 20 times faster than GMP on 12 threads at 309 digits? | Pass | 78 digits: 341.0 times; 309 digits: 114.5 times; 1,002 digits: 59.5 times; 5,010 digits: 26.3 times |
| 28A | Is the ERH bound implemented correctly (paper's table reproduced; four exact values inside their intervals)? | Pass | Four table values reproduced to four places; all four known constants inside their intervals |
| 28B | Does the whole ERH interval for the 69-digit quadratic lie above 5.65726388? | Pass | 5.83247 < C < 5.85146 |
| 29A | Is the large proven-roof program correct? | Pass | Same verdicts as the round 16 program on 24,000 candidates and as PARI on 2,000 |
| 29B | A proven prime of 10,019 digits within 30 minutes? | Pass | 4 found in 142 seconds; each confirmed by GMP, by PARI, and by PARI's general prover |
| 30A | Is the rebuilt program (shared memory, checkpoints) correct? | Pass | Same verdicts as PARI on 2,000 candidates; the same four primes at 10,019 digits |
| 30B | A proven prime of 30,209 digits within 60 minutes? | Fail | 2 found in 66 minutes, confirmed by GMP and PARI |
| 31A | Is the tuned large-number program still correct? | Pass | Same verdicts as the round 16 program on 20,000 candidates and as PARI on 2,000; the same four primes at 10,019 digits |
| 31B | Does tuning give at least 1.3 times the speed at 101,108 digits? | Pass | 1.70 times: 0.0747 tests a second against 0.0440 |
| 32A | Does the deeper sieve make exactly the known number of primes? | Pass | 346,014,689,305 primes between 10^9 and 10^13, equal to the known count |
| 32B | Are its striking positions right? | Pass | 180,000 positions equal Python's; 6,000 sampled primes confirmed by PARI |
| 32C | Does it strike only composites and keep the known primes? | Pass | 18,472 strikes at 101,108 digits and as many at two other sizes, every factor confirmed by GMP; six known primes kept |
| 32D | Does a sieve to a trillion remove a quarter of the candidates? | Pass | 24.93% removed (theory 25.00%) |
| 32E | At least 15% fewer hours per prime at 101,108 digits, sieve time included? | Pass | 23.5 hours to 17.7 |
| 32F | Is a sieve to ten trillion better still at 101,108 digits? | Pass | 16.6 hours against 17.7 |
| 32G | Do the sieved candidates give more proven primes in a batch? | Pass | 10 proven primes of 10,019 digits in a batch of 4,096, against 4 before |
| 33A | Is the transform squaring exact? | Pass | 6,003 squares at 10,019, 30,209 and 101,108 digits all equal Python's |
| 33B | Does it take at most two thirds of the present step at 101,108 digits? | Pass | 4.1 times faster at 101,108 digits, 2.3 at 30,209, 0.87 at 10,019 |
| 33C | Wired in: same verdicts, and at least 1.3 times the tests per second at 101,108 digits? | Pass | Same verdicts on 2,000 candidates and the same ten primes; 0.221 tests a second against 0.075 (2.96 times) |
| 34A | Does PARI's general prover (ECPP) prove roof primes, with certificates that check? | Pass | 309, 617, 1,002, 2,004 digits proved; 4 of 4 certificates accepted by `primecertisvalid`; the largest took 33 minutes |
| 34B | Is a 10,019-digit proof extrapolated to take at most 7 days on one thread? | Fail | Time grows like digits^3.9 (digits^4.3 between the last two sizes); 10.5 to 21.9 days extrapolated |
| 35A | Roof formula with the transform squaring: right at 309 and 2,004 digits, and round 17's nine primes among the first 4,096 at 10,019? | Fail | 0 of 20,000 and 0 of 2,000 verdicts differ; at 10,019 digits 8 primes found, not round 17's nine: round 17 had tested other candidates |
| 35A′ | On the same 4,096 candidates: same verdicts as round 17's program, its nine primes pass, PARI confirms the finds? | Pass | 0 verdicts differ; 9 of 9 pass; PARI confirms 8 of 8 |
| 35B | At least 2.5 tests a second at 30,209 digits? | Pass | 3.22 tests a second (the proven shape: 2.80) |
| 35C | Is the sieve stage from 10^9 to 10^12 right? | Pass | Same strikes as Python: yes; wrong factors 0 and 0; removed 25.1% and 25.1% (theory 25%); known primes lost: 0 |
| 35D | A roof prime of 30,209 digits, confirmed by GMP and by BPSW? | Pass | 6 confirmed of 6 found among 8,192 candidates |
| 36A | Spiral formula: does every prime factor below 100,000 obey the factor law? | Pass | 2,820 factors at L = 4, 8, 16; 0 exceptions |
| 36B | At least 100 times as many primes as a^16 + 1, and at least 0.8 of its richness? | Pass | 101,803 against 78 (1,305 times); richness 7.32 against 7.35 |
| 36C | Is (a² + b²)^L always one of the four curve point counts? | Pass | 200 of 200 primes |
| 36D | Does the first proof step prove 300 primes and no composite? | Fail | 0 of 300 proven: it asked for a point order that cannot exist |
| 36D′ | Corrected proof step: all 300 proven within 40 curves, no composite? | Fail | 299 of 300 within 40 curves (6.4 on average); 0 composites proven |
| 36D″ | The same with up to 400 curves? | Fail | 299 of 300; the one miss lies on the axis b = 0, where the curve proof cannot work |
| 36D‴ | Curve proof, and the classical proof on the axis and diagonal: all 300, no composite? | Pass | 300 of 300 proven (the hardest needed 39 curves); 0 of 300 composites proven |
| 36E | Complex-base arithmetic exact, capacity at least 2^16.3 per word, one-word transform exact? | Pass | 1000 of 1,000 products exact; 18.99 bits per word (1.52 times the roof program); 200 of 200 transform products exact |
| 37A | Does the wheel prime maker make exactly the same primes? | Pass | Counts equal the known ones on 1 intervals up to 10^12; 3 of 3 slices give identical lists |
| 37B | Is it at least 1.5 times faster, from 10^9 to 10^11? | Pass | 7.11 times: 3.3 s against 23.2 s |
| 37C | Does the roof formula's deeper sieve strike the same candidates with it? | Pass | 3,651 and 3,651 of 20,000 struck |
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
| 42A | Space spiral: does every prime factor obey the factor law? | Pass | 9,900 factors in 3,000 numbers at L = 4, 8, 16; 0 exceptions |
| 42B | As rich as the old spiral, with at least 1,000 times the candidates? | Pass | share of primes 0.979 of the old formula's; 36,465 times the candidates |
| 42C | The same wrap-around arithmetic, with a carry multiplied by w? | Fail | 0 wrong products, but 67 of 400 carries never settled and 1,382 of 2,000 tests did not finish |
| 42B′ | The same with /w/ ≤ 0.2·/z/? | Pass | share ratio 0.975; 1,462 times the candidates |
| 42C′ | The arithmetic with /w/ ≤ 0.2·/z/: every carry settles? | Fail | 0 wrong; 1 of 2,000 tests did not finish (a carry flipping sign for ever) |
| 42D | Does the curve proof survive for the space spiral? (predicted: no) | Fail | 0 of 300 primes have a large enough known part; best N^0.065 where N^0.5 is needed |
| 43A | A carrying rule that always stops: no wrong verdict, at most 1% flagged? | Pass | 2,000, 300, 60 candidates at L = 8, 64, 256; 0 wrong, 0 flagged |
| 43B | A band of /w///z/ at or above 0.4 that works at L = 8 and 64? | Pass | No wrong verdict in any band; 0.4 to 0.5 works at both sizes; failures are flagged, not wrong |
| 43C | A sieve for a fixed second spiral? | Pass | 22,951 struck, 0 wrong; share left 0.3639 against 0.3623 |
| 43D | Is the quarter-turn the right twist (plain version at most 0.8 as rich)? | Pass | with the turn 7.38; without it 0 primes: it always factors |
| 43E | The triangular grid: factor law, and richness within 15%? | Pass | 0 exceptions; richness 7.29 against 7.38 |
| 43F | Four dimensions: factor law, and richness at least 0.85 of the square grid's? | Pass | 0 exceptions; richness 7.14 against 7.22 |
| 44A | Triangular grid with a 3 in L: factor law, on 1,000 numbers at each L? | Fail | no exception in 2,226 numbers; only 226 exist at L = 24, so the test failed on the letter |
| 44B | One of the six curves has exactly Norm(z)^L points? | Pass | 40 of 40 at L = 6, 40 of 40 at L = 12 |
| 45A | Bending the space spiral: unequal heights (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 4.30 (0.58 of the space spiral's); 44,711 break the factor law |
| 45B | Bending the space spiral: one spiral moved sideways (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 0.00 (0.00 of the space spiral's); 65,017 break the factor law |
| 45B′ | Bending the space spiral: one spiral moved sideways by 1 + i (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 2.52 (0.34 of the space spiral's); 46,937 break the factor law |
| 45C | Bending the space spiral: a turn of about 53 degrees (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 2.51 (0.34 of the space spiral's); 32,294 break the factor law |
| 45D | Bending the space spiral: direction of the first spiral (richness at least 0.85 of the space spiral's, factor law kept)? | Pass | six fans: 6.97 to 7.65 |
| 45E (pi/6) | Bending the space spiral: a turn of pi/6 (twelfth roots, four coordinates) (richness at least 0.85 of the space spiral's, factor law kept)? | Pass | richness 6.31 (0.86 of the space spiral's); 0 break the factor law |
| 45E (pi/5) | Bending the space spiral: a turn of pi/5 (tenth roots, four coordinates) (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 5.88 (0.80 of the space spiral's); 0 break the factor law |
| 45F | Bending the space spiral: multiplied by pi and rounded down (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 1.04 (0.14 of the space spiral's); 54,185 break the factor law |
| 45G | Bending the space spiral: grid points read from the digits of pi (richness at least 0.85 of the space spiral's, factor law kept)? | Pass | richness 7.26 (0.98 of the space spiral's); 0 break the factor law |
| 45H | Bending the space spiral: second spiral = first shrunk by pi (richness at least 0.85 of the space spiral's, factor law kept)? | Pass | richness 7.22 (0.98 of the space spiral's); 0 break the factor law |
| 45I | Bending the space spiral: second spiral = mirror image of the first (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 0.00 (0.00 of the space spiral's); 71,048 break the factor law |
| 45J | Bending the space spiral: second spiral starts at the neighbouring point (richness at least 0.85 of the space spiral's, factor law kept)? | Pass | richness 7.35 (1.00 of the space spiral's); 0 break the factor law |
| 45K | Bending the space spiral: first spiral's step changes every level (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 6.16 (0.83 of the space spiral's); 32,672 break the factor law |
| 45L | Bending the space spiral: second spiral's step changes every level (richness at least 0.85 of the space spiral's, factor law kept)? | Fail | richness 1.45 (0.20 of the space spiral's); 53,124 break the factor law |
| 46A | All four neighbours w = z ± 1, z ± i: rich, with the factor law? | Pass | richness 7.35, 7.38, 7.37, 7.35; none breaks the law |
| 46B | Locked spirals z = 3w + 1: always admissible, rich, arithmetic clean? | Pass | 10,100 of 10,100 admissible; richness 7.18; no wrong or flagged verdict |
| 46C | The dodge: no factor 2 or 5, fewer factors 3, 7, 13, 17 than plain sums of two squares? | Fail | no factor 2, 3, 5, 7, 11, 13, 19, 23, 29 or 41; but 17 divides 11.8% against 11.5% |
| 46D | Richness rises with the number of steps, 2 to 16? | Pass | 2.93, 4.55, 6.29, 6.69, 9.03 |
| 46E | A 3 by 3 block at least 1.1 times as rich as a row of nine? | Fail | 5.96 against 5.58, ratio 1.07 |
| 46F | One of the four curves has exactly Norm of the product points? | Pass | 100 of 100 primes |
| 46G | Starting at 1, the primes (m!)² + 1 are exactly OEIS A046029 up to 80? | Pass | m = 0, 1, 2, 3, 4, 5, 9, 10, 11, 13, 24, 65, 76 |
| 48A | Step-changing spiral proof: 300 primes proven, no composite, PARI agrees? | Pass | 300 of 300 proven; 0 of 300 composites; PARI agrees on 30 of 30 |
| 48B | A proven prime of at least 3,000 digits? | Pass | z = 87 + 21i, 3,041 digits, proven in 21 s |
| 48C | A proven prime of at least 8,000 digits within an hour? | Pass | z = 58 + 35i, 8,448 digits, 22.3 minutes in all |
| 49A | A sieve for the step-changing spiral on the graphics card? | Pass | 8,683 struck, 0 wrong; 0 missed; the known prime left standing |
| 49B | Does the sieve to 10^7 save at least 3 Fermat tests in 10? | Pass | ratio 0.61 (to 10^8: 0.54) |
| 49C | General Montgomery arithmetic on the card: exact, and verdicts equal GMP's? | Pass | 0 of 400 squarings wrong; 0 of 500 verdicts differ |
| 49D | Card at least 3 times GMP on 10 processes at about 8,000 digits? | Fail | 3.29 against 2.05 tests a second, 1.6 times, as run (1,024 at once) |
| 49E | A proven prime of at least 20,000 digits within 3 hours? | Pass | 7 proven, largest 21,032 digits; the first after about 72 minutes, 204 minutes in all |
| 50A | Pi from the primes by Euler's product over squares, to 7 decimal places? | Pass | pi = 3.1415926528 |
| 50B | Pi from which side of 4 the primes fall, to 3 decimal places? | Pass | pi = 3.1416137 |
| 50C | The explicit formula with 269 zeros places every step (mean error < 0.2, 95% within 0.35)? | Fail | mean error 0.109; 92 of 98 points within 0.35 |
| 51A | Is the pattern score fair (random: no pattern; cheat: a pattern)? | Pass | random lift 1.005; cheat lift 1.229 at 59 standard errors |
| 51B | Patterns in the number itself (predicted: none)? | Pass | none counts: every lift within 2 standard errors of 1 |
| 51C | Patterns in the neighbourhood (predicted: none)? | Pass | none counts: largest 2.5 standard errors |
| 51D | Riemann's waves: lift above 1.5 at first, falling, below 1.05 by 10^7? | Fail | lifts 1.33, 1.57, 1.30, 1.11: the pass mark was badly posed |
| 51D′ | Separation falls at every stage and is below 0.02 at the end? | Pass | 1.000, 0.794, 0.298, 0.077, 0.019, 0.006 |
| 51E | Equal separation at equal waves per number? | Fail | 0.113, 0.259, 0.298 |
| 52A | A weighting of the same waves at least 0.02 better in AUC? | Fail | best gains 0.011 and 0.003 |
| 52B | About one bit per wave, the same in every range? | Fail | bits per wave 0.26, 0.29, 0.24, 0.16 |
| 52C | Half the waves, half the bits? | Pass | bits per wave 0.30, 0.30, 0.26, 0.19 |
| 53A | Spiral with two transform words for each digit: exact? | Pass | 0 of 800 results differ from ordinary arithmetic, up to 57,379 digits |
| 53B | Same verdicts as GMP? | Pass | 0 of 20,000 and 0 of 1,000 differ |
| 53C | A sieve for a window of grid points: right, and as thin as predicted? | Pass | 0 wrong strikes; 0 missed in 1,000; share left 0.428 against 0.433 |
| 53D | At least 0.8 of the tuned spiral's speed at about 24,600 digits? | Pass | 8.03 against 9.76 tests a second, ratio 0.82 |
| 53E | A proven prime of about 35,000 digits, between the old bands? | Pass | 1 passed on the card, 1 proven, largest 35,061 digits |
| 54A | Lengths with a factor 3: does the three-block transform square exactly? | Pass | 0 of 423 strings differ, up to L = 3,072 |
| 54B | The whole step, with the carry, agrees with ordinary arithmetic? | Pass | 0 of 200 wrong; 0 carries unsettled |
| 54C | A full test by this arithmetic gives GMP's verdict? | Pass | 0 of 300 differ; 12 probable primes |
| 55A | Montgomery's method with B^n − 1 and B^n + 1 (McLaughlin), on the processor: right? | Pass | 0 of 2,000 wrong |
| 55B | The same on the graphics card: exact? | Pass | 0 of 400 steps wrong |
| 55C | Same verdicts as GMP, and as the old program on the seven proven primes' batch? | Pass | 0 of 500 differ from GMP; 7 of 7 known primes pass; 0 of 64 differ from the old program |
| 55D | At least 2 times the old program at about 8,400 digits and 1.4 times at about 20,500? | Fail | 1.51 and 1.48 times |
| 57A | All 4,096 of the 10,019-digit candidates re-tested on the processor: the card's primes exactly? | Pass | 3 primes by GMP, 3 on the card; 0 missed, 0 extra |
| 58A | Quadratic multiplier for the proven shape: constant, sieve and verdicts all right? | Pass | 0 of 100,000 candidates divisible by a prime from 5 to 47; sieve exact both ways; verdicts equal GMP's |
| 58B | Primes per test: 2.0 to 2.6 times the counter's with no sieve, equal from depth 1,000 up? | Fail | no sieve 2.61 and 2.44; pooled from 1,000 up 1.002 and 0.961 (second run flawed: nested samples) |
| 58C | Does the quadratic beat the counter by 5% with all time counted (309 and 1,002 digits)? | Fail | 309 digits: best against best 0.91; the 1,002-digit run was not usable (test time swung by a sixth between batches) |
| 58D | The same at 10,019 digits, worked out from measured parts? | Fail | not supported; the first working was wrong (it used another size's constant) |
| 58B′ | 1,002 digits, fresh and larger sample: primes per test within 3%? | Pass | ratio 1.017, 1.5 standard errors |
| 58C′ | 1,002 digits again, both shapes tested in one batch: 5% better? | Fail | best against best 1.003 |
| 58D′ | 10,019 digits, worked out with the right rule: 5% better? | Fail | best against best 0.9994 |
| 58E | Three methods (linear, quadratic with a random constant, CRT quadratic): is either quadratic 5% better? | Fail | best against best at 309 and 1,002 digits: CRT 0.93 and 1.04 |
| 58F | The same three with the exact coefficients k = 3(2n+1), 3(n²+n+A), 3(n²+n+A_CRT)? | Fail | best against best: C 0.96 and 1.00; B 0.88 to 0.93 and 0.96 to 0.97 |
| 56C | Space spiral on the graphics card: every step exact? | Pass | 0 of 500 results differ, up to 35,806 digits |
| 56D | Same verdicts as GMP, fewer than 1 in 100 flagged? | Pass | 0 of 21,000 differ; 0 flagged |
| 56E | The sieve for the locked form: right, and as thin as predicted? | Pass | 0 wrong strikes; 0 missed in 1,000; share left 0.436 against 0.433 |
| 56F | At least 0.9 of the two-word spiral's speed at about 35,000 digits? | Pass | 3.17 against 3.21 tests a second, ratio 0.99 |
| 56G | Large probable primes from one batch, each confirmed by GMP and BPSW? | Pass | 4 passed on the card, 4 confirmed, largest 35,176 digits; 0 flagged |
| 59A | The roof-specific reduction (B² ≡ kB − 1) exact on the processor? | Pass | 0 of 34,800 squarings differ from GMP's |
| 59B | Another chat's claimed squaring speeds for it reproduced (within a fifth)? | Fail | at 33,280 bits 3.21 times GMP, against 4.37 claimed |
| 59C | Its claimed whole-proof speed (3.18 times GMP) reproduced? | Fail | 2.53 times; both prove the number |
| 59D | The linear CRT wheel k = 3(Wn + r): 5% better than the plain counter? | Fail | best against best 1.01 and 1.01; 2.1 times with no sieve |
| 59E | Do the multiplications by 3 cost more than 5% of a step? | Fail | 2.3% of a step, 1.1% of a test |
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
| 56A | Is there a lock between the two spirals that makes the space spiral's curve count factor? | Fail | 18,432 cases; never more than one small factor, where half the degree was needed |
| 56B | A general proof (ECPP) of a space-spiral prime of about 2,000 digits within 90 minutes? | Pass | 1,958 digits, 26 minutes, certificate valid |

## Numbered in TESTS.md but not counted

| Item | Why it is not in the count |
|---|---|
| 4C | a measurement with no pass mark (no size limit, not like-for-like) |
| 6D | a contrast case with a prediction and no pass mark |
| 11C | a measurement with no pass mark |
| 15D | a stretch question with a prediction and no pass mark |
| 20C | a report of rates with no pass mark |
| 22B | a report of a rate with a prediction and no pass mark |
| 23B | a report of rates with no pass mark |
| 23D | a stretch goal, written as not pass-or-fail |
| 26C | a report, written as not pass-or-fail |
| 30C | a measurement with no pass mark |
| 34C | not attempted (it would have taken days) |
| 38D | a measurement with no pass mark |
| 60B | a measurement with no pass mark (one test on one thread, established programs) |
| 61K | a measurement with no pass mark (the room the coefficients leave) |
| 62D | a probe; its pass mark was for a rebuild that the remedy 62D′ made unnecessary |
