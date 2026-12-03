# Record of the tests behind this work

Every experiment had a pass mark and a prediction written down before it was run, by the same person and AI assistant who then ran it (nobody independent registered or witnessed them). This page lists the tests behind what is kept here, with the verdict each one got, failures included. A test whose result missed the letter of its pass mark is counted as failed, even where the thing tested turned out to hold. The pass marks themselves and the full results, in the order things happened, are in `TESTS.md` of the version tagged `full-record-2026-12-03` (tests up to 62) and in `TESTS_63_67.md` here (tests 63 to 67).

**64 tests listed here: 56 passed, 8 failed.**

Test numbers: 36 to 41, the spiral formula, its proof and its first programs; 53, the two-word arithmetic; 60D, the comparison with established software; 63, certificates, the faster proof, the separate checker, the deeper sieve and two hunts; 64, the one program for any size; 65, the program's choices (another starting row, the mirror target, another length); 66, a multiplier, N = |c·z^L − i|²; 67, the control panel; 2 to 4 and 28, the quadratic with a 69-digit constant (other research).

| Test | Question | Verdict | Outcome |
|---|---|---|---|
| 36A | Spiral formula: does every prime factor below 100,000 obey the factor law? | Pass | 2,820 factors at L = 4, 8, 16; 0 exceptions |
| 36B | At least 100 times as many primes as a^16 + 1, and at least 0.8 of its richness? | Pass | 101,803 against 78 (1,305 times); richness 7.32 against 7.35 |
| 36C | Is (a² + b²)^L always one of the four curve point counts? | Pass | 200 of 200 primes |
| 36D | Does the first proof step prove 300 primes and no composite? | Fail | 0 of 300 proven: it asked for a point order that cannot exist |
| 36D′ | Corrected proof step: all 300 proven within 40 curves, no composite? | Fail | 299 of 300 within 40 curves (6.4 on average); 0 composites proven |
| 36D″ | The same with up to 400 curves? | Fail | 299 of 300; the one miss lies on the axis b = 0, where the curve proof cannot work |
| 36D‴ | Curve proof, and the classical proof on the axis and diagonal: all 300, no composite? | Pass | 300 of 300 proven (the hardest needed 39 curves); 0 of 300 composites proven |
| 36E | Complex-base arithmetic exact, capacity at least 2^16.3 per word, one-word transform exact? | Pass | 1000 of 1,000 products exact; 18.99 bits per word (1.52 times the roof program); 200 of 200 transform products exact |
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
| 60D | The spiral programs at least level (0.8) with it? | Fail | tuned spiral 1.17 at 24,604 digits; two-word spiral 0.78 at 35,072 |
| 63A | A separate checker, written by an agent that never saw our programs: does it accept all 300 small certificates and every saved one? | Fail | 299 of 300: it refused z = 6912 + 0i, on an axis, where its criterion cannot work (my error: I gave its author only one form of the statement). All eight saved certificates accepted, the 44,589-digit one in 2,245 s |
| 63B | A proof routine working in the Gaussian integers: same verdicts, and faster? | Pass | 300 of 300 primes proven, 0 of 300 composites; 1.69 and 1.67 times faster than the old routine at about 24,000 digits |
| 63C | A deeper sieve on the graphics card, to a trillion: right, and worth its cost? | Pass | 5,036 of 25,535 candidates struck, every strike a true divisor, none missed in 200 sampled; 6 seconds against 2,161 seconds of testing saved |
| 63D | A hunt just under 47,000 digits: at least one prime, confirmed, proven and accepted by the separate checker? | Pass | 2 found in 8,192 candidates (predicted 3 or 4): 46,729 and 46,321 digits, both proven and both accepted by the checker |
| 63E | A hunt at 60,000 digits with two words a digit and the deeper sieve: at least one prime, confirmed, proven and accepted by the separate checker? | Pass | 3 found in 7,940 candidates (predicted about 3): 60,448, 60,298, 60,057 digits, all proven, 3 of 3 accepted by the checker; 3.2 hours on the card |
| 63F | The checker with an N − 1 branch for the axes and diagonals | Pass | 300 of 300 certificates accepted, 0 of 300 composites; on 6,000 axis and diagonal numbers it accepts exactly the 381 primes |
| 64A | One program for any size: same answers as the programs it replaces? | Pass | 0 of 1,600 steps differ from ordinary arithmetic; verdicts equal to GMP on 44,000 candidates; exactly the six known primes pass in a sample of 256; sieves exact |
| 64B | Stopped twice and resumed from its checkpoint: same result? | Pass | Verdicts and saved digit strings identical to the unbroken run |
| 64C | Is the arithmetic right at lengths this PC cannot hunt at? | Pass | One squaring each at about 300,000 to 1,650,000 digits agrees with GMP; the planner gives a valid plan for 30,000 to 10,000,000 digits. No hunt at those sizes was run |
| 64D | Find, prove, certify and check from one command, in under 15 minutes? | Pass | 4 primes of 12,013 to 12,065 digits found, proven and accepted by the separate checker in 7.6 minutes |
| 64E | Is the one program any slower than those it replaces? | Pass | 9.768 against 9.770 tests a second (one word), 3.204 against 3.220 (two words) |
| 65A | The program's choices: is the target −i the mirror of the target i, do the targets 1 and −1 always split, and does one length ever give the same number twice? | Pass | 3,480 small cases, none wrong; no number twice at one length. Across lengths numbers do repeat (the number at 2L for z is the number at L for z²), which a first wording of ours missed |
| 65B | Are primes of the mirror half proven and accepted like any other? | Pass | 60 of 60 primes of 80 to 335 digits proven and accepted by the separate checker; 0 of 60 composites proven |
| 65C | The choices on the card: a hunt at 12,000 digits with each option, and back to default | Pass | Mirror target 4 primes, start at row 301 3 primes, length 1,024 3 primes, all proven and accepted; card and GMP agree on all 2,048 mirror candidates; with `--default` the same 2,048 candidates and the same four primes as before |
| 65D | Did the change move anything else? The program's self-test again | Pass | 1,600 squarings exact, verdicts equal to GMP on 44,000 candidates, exactly the six known primes pass |
| 66A | A multiplier c in front of z^L: does our proof work, and does the separate checker accept every certificate? | Fail | Our proof: 240 of 240 small primes, 0 of 240 composites. The checker accepted 231 of the 240: its form of the criterion is the stricter one, so a witness ours accepts can be refused by it |
| 66B | Which multipliers keep the card's fast arithmetic? | Pass | 1 + i at every length tried; the others that qualify are its powers with either sign (we had expected them scattered) |
| 66C | The sieve that tries every prime: right, and how much does it leave? | Pass | 25,423,491 primes to 10^9 in 16 seconds; 2,000 strikes checked, all true divisors; share left 0.0885 against 0.0893 predicted (the standard hunt keeps 0.346) |
| 66D | The mended arithmetic with a multiplier: exact, same verdicts as GMP, and no more than 3% slower? | Pass | 6,400 squarings exact with four multipliers; verdicts equal to GMP on 8,000 candidates; 10.092 against 10.327 tests a second (2.3% slower, one measurement each) |
| 66E | A hunt with the multiplier 1 + i from one command, at 12,000 digits | Pass | 2 found in 2,048 candidates (predicted 1 to 4): 12,056 and 12,033 digits, both proven and accepted by the checker for multipliers; 4.6 minutes |
| 66F | Did the multiplier move anything else? Self-test and the default hunt again | Pass | Self-test passes; the default hunt tests the same 2,048 candidates and finds the same four primes |
| 66G | 66A again with the witness chosen so that both programs accept | Pass | 240 of 240 primes get a certificate both accept (9 needed a later witness); no composite proven by either |
| 67A | The control panel: is its plan the command line's plan? | Pass | Ten cases, 300 to 1,000,000 digits and each option at 12,000: the same arithmetic, length and bounds every time |
| 67B | Is a hunt started with the panel's Start button the command line's hunt? | Pass | Default hunt, 12,000 digits, 2,048 candidates: the same candidates and the same four primes, each proven and accepted, and shown so on the page; 4.5 minutes |
| 67C | Stop and resume from the panel | Pass | 512 candidates stopped at 17.65% and resumed: card and GMP agree, but on no prime at all, so the test says little (hence 67F). No hunt left running after the stop. The stop request was sent directly; the button's "are you sure" dialog was not tested |
| 67D | Does the panel refuse what it should? | Pass | 12 of 12 refused with a plain message and nothing started: bad digits, batch 0, multipliers i, 2 and 3, a negative start row, a second hunt, a request from another web page, and anything not addressed to 127.0.0.1 |
| 67E | Did the panel move anything else in the program? | Pass | Self-test parts i and ii pass; only the command line file changed, and two files are new |
| 67F | Stop and resume again, on a hunt whose primes are known | Pass | The default 2,048 candidates stopped at 14.38% and resumed: the same candidates and the same four primes, each proven and accepted |
| 2A | Does the pattern score predict real primes (quadratics)? | Pass | Rank correlation 0.994 |
| 2B | Do we beat Euler's n² + n + 41? | Pass | 9.27 against 6.64 |
| 2C | Is the CPU search a record? | Fail | C = 4.66 against 5.367 (paper scale) |
| 3A | Is the GPU search correct? | Pass | Matches brute force exactly; rediscovers the 1990 and 2003 formulas |
| 3B | Is it at least 1,000 times faster? | Pass | 10^{17} values of A a second against 4 × 10^{8} |
| 3C | Does it beat C = 5.36708 below 3.26 × 10^{19}? | Pass | C = 5.44145; later certified 5.4415815. 5.36708 was not the highest published value |
| 4A | Is forced-prime mode correct? | Pass | Matches brute force and plain Python to 9 figures |
| 4B | C above 5.70 with A below 10^{70}? | Pass | C = 5.84198 (numerical; certification not finished) |
| 28A | Is the ERH bound implemented correctly (paper's table reproduced; four exact values inside their intervals)? | Pass | Four table values reproduced to four places; all four known constants inside their intervals |
| 28B | Does the whole ERH interval for the 69-digit quadratic lie above 5.65726388? | Pass | 5.83247 < C < 5.85146 |
