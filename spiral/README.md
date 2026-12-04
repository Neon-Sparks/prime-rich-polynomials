# spiral: primes of the form |(a + bi)^L - i|^2

This program looks for prime numbers of one special form and proves them prime.

Take a whole-number point (a, b) with a and b both odd or both even, and a length L that is a power of two (16, 32, 64, ...).
Write z = a + bi. The number is

    N = |z^L - i|^2

N has about L times log10(a^2 + b^2) digits. Changing a and b gives many numbers of the same size, so there is an
endless supply to try.

The graphics card runs a quick test (Fermat's test to base 3) on thousands of numbers at once. A number that passes is
then proved prime on the processor, and the proof is written as a short certificate that anyone can check.

## What it needs

- Python 3.10 or newer
- numpy
- cupy, and an NVIDIA graphics card with its driver
- gmpy2
- cypari (optional): only for the separate checker of certificates. Without it, everything else works and the program
  says plainly that the check was not run.

Run the commands from the folder that holds the `spiral` folder. Results go to `spiral_out` in the current folder unless
you give `--out`.

## Commands

| Command | What it does | Example |
|---|---|---|
| `plan` | Says which arithmetic, which length L and how large z should be for a number of digits | `python -m spiral plan --digits 100000` |
| `hunt` | Plans, picks the points, sieves them, tests them on the card, then proves and certifies every number that passes | `python -m spiral hunt --digits 12000 --batch 2048` |
| `resume` | Continues a hunt from its checkpoint file after it was stopped | `python -m spiral resume spiral_out/hunt_12000digits_L2048_one.checkpoint.npz` |
| `prove` | Proves one number prime and writes its certificate | `python -m spiral prove 793 9 4096` |
| `check` | Checks a certificate with the separate checker (needs cypari) | `python -m spiral check 793 9 4096 4` |
| `selftest` | Checks the card's arithmetic, its verdicts and the sieves against ordinary arithmetic | `python -m spiral selftest` |
| `resume-test` | Stops a test twice, resumes it, and checks the answers match an unbroken run | `python -m spiral resume-test` |
| `bigstep` | Checks the arithmetic at lengths of half a million and a million digits, and prints the planner's table | `python -m spiral bigstep` |
| `choices-test` | Checks the mirror target on the processor: the identity above, and proofs of 60 small mirror primes | `python -m spiral choices-test` |
| `multipliers` | Lists the multipliers c that keep the card's speed at a length L | `python -m spiral multipliers --length 2048` |
| `panel` | Opens a control panel in the browser for everything above (see below) | `python -m spiral panel` |

Options of `hunt`: `--batch N` (numbers tested at once; by default as many as fit in the card's free memory, at most
8,192), `--sieve-to X` (how far the sieves go, default 1e12), `--out DIR`, `--checkpoint-minutes M` (default 10),
`--workers K` (processor workers for the proofs, default 4).

## The control panel

If you would rather click than type, `python -m spiral panel` opens a page in your browser. On Windows you can
double-click `Start spiral panel.bat` instead (it sits beside the `spiral` folder). The page does nothing the commands
above cannot do: every button starts one of them, and the page shows the exact command it started.

What the page offers:

- **Digits in, plan out.** Type how many digits the primes should have; the page shows the planner's answer (the
  arithmetic, the length L, the size of z) in the planner's own words.
- **The choices**, each with a line saying what it does: start row, standard or mirror target, length, and a multiplier
  from the list `multipliers` gives. One button puts all of them back to the standard hunt.
- **How long it will take**, worked out from earlier hunts of the same size on your PC. It is an estimate. If it is over
  an hour, or there is no earlier hunt to go by, you must tick a box before the hunt will start.
- **Start, Stop and Resume.** One run at a time. Stop ends the run at once; the hunt can be picked up again from its
  last checkpoint file under Resume.
- **Progress**: what the run is doing now, how far the test on the card has got, and the last lines the program printed.
- **The numbers found**, each marked with how far it has got: passed on the card, PROVEN by the proof, ACCEPTED by the
  separate checker. Only a number that is both PROVEN and ACCEPTED counts as a proven prime.
- **Earlier hunts** in the results folder, and two small forms to prove one number or check one certificate.

It is built to be safe to leave running: the page is served on this computer only (address 127.0.0.1, so no other
machine on your network can reach it), it refuses requests that come from other web pages, and it needs nothing beyond
Python's own library. It has no password, so do not put it behind a tunnel or a forwarded port. Options: `--port N`
(default 8795), `--no-browser`, `--out DIR` (the results folder, default `spiral_out`).

Two things to know. The hunt prints its percentage only every five minutes or at a checkpoint, so between those the
page shows an estimated bar, marked as an estimate. And a hunt with the same settings sent to the same folder would
overwrite the earlier result, so the panel gives every hunt a new folder named by the time unless you name one.

## Choosing your own numbers

Left alone, `hunt` always starts in the same place for a given number of digits, so two people who run the same command
test the same numbers. Three options of `hunt` (and of `plan`, which shows what they would do) move the hunt somewhere
else. Each gives numbers the standard hunt does not test, so any prime found is a different prime.

| Option | What it changes | Example |
|---|---|---|
| `--start S` | Begin at line S of the grid instead of line 1. The standard hunt takes rows b = 1, 2, 3, ... and stops when it has a batch; with `--start 500` it takes rows b = 500, 501, ... | `python -m spiral hunt --digits 12000 --start 500` |
| `--target minus-i` | Hunt N = \|z^L + i\|^2 instead of \|z^L - i\|^2. This is the same family seen in a mirror: \|(a + bi)^L + i\|^2 = \|(b + ai)^L - i\|^2. The program takes columns a = 1, 2, 3, ... with b large, where the standard hunt takes rows with a large | `python -m spiral hunt --digits 12000 --target minus-i` |
| `--length L` | Use this length L (a power of two) instead of the planner's. The same number of digits then comes from a different size of z. The planner's choice is the cheapest; another length costs more time per number | `python -m spiral hunt --digits 12000 --length 1024` |
| `--default` | Ignore the options above (and `--multiplier`, below): the standard hunt | `python -m spiral hunt --digits 12000 --default` |

The options can be combined. The first line the program prints says which settings are in force. To go back to the
standard hunt, leave the options out or add `--default`.

A prime found with `--target minus-i` is reported as an ordinary z = a + bi with a smaller than b, and its certificate
is an ordinary certificate. The result file also gives the same number written with the other target.

What cannot be changed. In N = |z^L - c|^2 the proof needs c to be one of 1, -1, i, -i. With c = 1 or c = -1 the
number always splits into two factors, so it is never prime. That leaves i and -i, and -i is the mirror described above.
So `--target` accepts `i` and `minus-i` and nothing else.

Rows far up the grid (b larger than a) are the mirror's numbers, so a standard hunt with a very large `--start` and a
mirror hunt can meet. At one length L, different points z with a and b at least 1 always give different numbers.

## A multiplier: N = |c z^L - i|^2

A fourth option puts a second whole-number point c = c1 + c2 i in front of z^L:

    python -m spiral multipliers --length 2048
    python -m spiral plan --digits 12000 --multiplier 1,1
    python -m spiral hunt --digits 12000 --multiplier 1,1

`--multiplier 1,1` means c = 1 + i. c = 1 is the standard formula. Every c gives a family of its own, so every prime
found is a different prime from any the standard hunt can find.

What stays the same. The proof: c z^L is fully factored, so the same curve argument works, with the point multiplied by c
first. A certificate is (a, b, L, c1, c2, x), and the separate checker for it is `verify_spiral_c.gp`
(`python -m spiral check A B L X --multiplier C1,C2`). The speed of the test on the card, for the multipliers the command
`multipliers` lists.

What changes.

- The rule that only primes of the shape 4Lk + 1 can divide N is lost. Small primes can divide these numbers, so the
  sieve has to try every prime. It goes to 10^9 by default (`--sieve-to` changes that), and about four times as many
  raw points are needed to fill a batch. After the sieve, a candidate is about as likely to be prime as in the standard
  hunt at the same sieve depth.
- Not every c can be used at full speed. On the card a number is a string of digits in base z, and squaring wraps round
  with c z^L = i. That needs an L-th root of c modulo the transform's prime, which exists for about one c in L. In
  practice these are 1 + i and its powers: 1 + i, 2i, 2 + 2i, 4, 4 + 4i, ... with either sign. The command
  `multipliers --length L` lists them. Any other c is refused with a message; it would need twice the work per step,
  and that is not built.
- Some c are useless and are refused: i, -i, 2, -2 and every other i times a square. With those the number always
  splits into two factors.
- `--multiplier` with `--target minus-i` is the multiplier -c. `--default` sets the multiplier aside with the other
  choices.
- A witness x that our proof accepts is sometimes refused by the separate checker, whose form of the argument is the
  stricter one. `prove` and the hunt then try the next witnesses until both accept.

The digits of N are about L times log10(a^2 + b^2), plus log10(c1^2 + c2^2).

## How a hunt works

1. **Plan.** There are two ways to hold the numbers on the card. "One word a digit" is the faster, but only allows a
   small z (a^2 + b^2 up to about 2^32 / L). "Two words a digit" allows a^2 + b^2 up to 2^59 / L. The planner picks the
   cheaper choice that still leaves at least 20,000 points whose numbers have the digits asked for (within 1%).
2. **Sieve.** Only primes that leave remainder 1 when divided by 4L can divide N (to the first power). The first sieve
   strikes points with such a prime factor below 4 x 10^9. The deeper sieve then goes on, one point at a time, up to
   `--sieve-to`. Points on the axis (b = 0) and the diagonal (a = b) are left out.
3. **Test.** The card runs Fermat's test to base 3 on every point left. It works in short steps (about 0.4 seconds each),
   so a card that also drives a screen stays usable. Every `--checkpoint-minutes` the whole state is saved to a
   checkpoint file. The file is written whole or not at all. If the run stops, `resume` continues from the file and
   gives exactly the same answers.
4. **Prove.** For each number that passes: GMP's Fermat test to base 3 again, then the proof, then the certificate,
   then the separate checker (if cypari is installed).

## Certificates

A certificate is a small file such as `certificate_793_9_4096.json` holding a, b, L, a witness x, and the number of
digits. The number itself is never written to disk or to the screen, because it can have millions of digits; it is
rebuilt from a, b and L.

The proof uses the curve Y^2 = X^3 - w^2 X with w = x^3 - x and the point (wx, w^2) modulo N. It shows that a point has
so many multiples that every prime factor of N would have to be larger than the square root of N. So N is prime. The
check holds for any N, whatever suggested the curve.

This is the published method of Abatzoglou, Silverberg, Sutherland and Wong (2016). The speed-up of multiplying by a
Gaussian integer through the curve's own map is that of Gallant, Lambert and Vanstone (2001). Nothing here is claimed as
new mathematics.

The numbers themselves are not a new kind either. N = |z^L - i|^2 is the norm of 1 + i z^L, an "elliptic Mersenne"
number in the sense of D. V. and G. V. Chudnovsky (1986) and F. Morain (Easy numbers for the Elliptic Curve Primality
Proving algorithm, ISSAC '92, section 3.1), who also explain why such numbers are easy to prove: the curve's order is
built already factored. In their examples the base is fixed and the exponent varies; here the exponent L is fixed and z
runs over a grid. We thank Andrew Sutherland for the references.

The separate checker, `verify_spiral.gp`, is a PARI/GP script written apart from the proof program. It shares no code
with it and checks each certificate by the older whole-number form of the same argument.

## Limits

- The proof runs on the processor. It takes minutes at 25,000 digits, hours at 100,000 digits, and by estimate weeks at
  a million digits.
- The card's test of one number at a million digits takes a very long time too. Nothing here makes a million-digit
  hunt cheap. It only makes it possible to start one, stop it and go on.
- Each number is handled by one thread of the card. At very large lengths a single step of one thread can take more than
  a second; on a card that drives a screen, the system may stop a step that takes more than about two seconds. Use a card
  without a screen for the largest lengths.
- The first sieve stores its primes in 32 bits, so it stops at 4 x 10^9. The deeper sieve needs all its primes above
  the largest a and b, which holds for every size this program plans.
- `bigstep` shows the arithmetic is right at lengths of half a million and a million digits. It does not show a hunt
  there is practical.

## Files

| File | What is in it |
|---|---|
| `__main__.py` | The command line |
| `numbers.py` | The formula, digit counts, Gaussian-integer helpers, and the reference arithmetic used by the tests |
| `kernels.py` | The CUDA code, unchanged from the programs this package replaces |
| `arith.py` | The two arithmetics on the card, the test with checkpoints, and the card memory sizing |
| `sieve.py` | The two sieves |
| `plan.py` | The planner |
| `proof.py` | The proof, certificates, and the call to the separate checker |
| `hunt.py` | The hunt and `resume` |
| `checks.py` | `selftest`, `resume-test`, `bigstep` and `choices-test` |
| `multiplier.py` | Everything for N = \|c z^L - i\|^2: proof, the card arithmetic with c, the sieve that tries every prime, its hunt |
| `panel.py` | The control panel: a small web server for this computer only, which starts the commands above |
| `panel.html` | The control panel's page |
| `verify_spiral_c.gp` | The separate checker for certificates with a multiplier (PARI/GP) |
| `verify_spiral.gp` | The separate checker (PARI/GP) |
