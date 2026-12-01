# Earlier work on the roof formula (search of 1 December 2026)

Verdict of the search: **the combination is probably new, but that is not established.** Every ingredient is well known. Nothing was found that combines a polynomial offset chosen to avoid small primes, a sieve, and one-candidate-per-thread GPU testing of numbers 2^b − c. The search was shallow: about nine queries, two pages opened, the rest search snippets.

What is known:
- Primes 2^n − k with small k are tabulated (Prime Pages, "Primes just less than a power of two") and are standard in cryptography: Crandall's patent US 5,159,632 (primes 2^q − C for fast elliptic-curve arithmetic), 2^255 − 19 (Bernstein, Curve25519), Solinas, "Generalized Mersenne Numbers" (Waterloo CORR 99-39) and the NIST primes.
- In those sources the offset is simply scanned. No use of a quadratic (or other polynomial) offset to dodge small primes was found.
- GPU batch primality testing exists for RSA key generation (for example "Secrets from the GPU", arXiv:1305.3699, Miller–Rabin at 1,024 to 3,072 bits) and in hobby projects (sieve, then base-2 Fermat on the GPU with a big-number library). No use of the pseudo-Mersenne "fold" reduction in GPU batch testing was found.
- Special-form GPU tests that were found (Genefer, gpuowl/PRPLL, GPU Lucas–Lehmer) use FFT squaring on very large single numbers, which is a different regime.
- Proth primes k·2^n + 1 are searched at scale (PrimeGrid) with small k. Nothing was found on taking k just below a power of two for cheap reduction, or on Solinas-shaped numbers combined with Proth's theorem.

Not searched: full texts of papers, Crandall–Pomerance, patents other than Crandall's, Google Scholar, IACR ePrint, CHES and GPU-conference proceedings, GitHub, mersenneforum and PrimeGrid forums, non-English sources.
