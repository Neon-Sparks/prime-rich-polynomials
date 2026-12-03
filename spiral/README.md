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

Options of `hunt`: `--batch N` (numbers tested at once; by default as many as fit in the card's free memory, at most
8,192), `--sieve-to X` (how far the sieves go, default 1e12), `--out DIR`, `--checkpoint-minutes M` (default 10),
`--workers K` (processor workers for the proofs, default 4).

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
| `checks.py` | `selftest`, `resume-test` and `bigstep` |
| `verify_spiral.gp` | The separate checker (PARI/GP) |
