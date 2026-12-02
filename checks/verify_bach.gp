\\ verify_bach.gp: an independent check of the ERH interval for C(D) of n^2 + n + A.
\\
\\ Plain PARI/GP, no GPU, nothing shared with bach_bound.py. Run it with
\\     gp -q checks/verify_bach.gp
\\ or paste it into a GP session. With T = 10^7 it takes about a minute.
\\
\\ Source of the bound: H. te Riele and H. Williams, "New computations concerning the Cohen-Lenstra
\\ heuristics", Experimental Math. 12 (2003) 99-113, section 3, formula (3-2). Assume ERH. For a
\\ non-principal character chi mod m, with B(x) = prod_{q < x} q/(q - chi(q)) over primes q,
\\     | log L(1, chi) - sum_{i=0}^{T-1} a_i log B(T + i) |  <  c(m) G(T) + H(T),
\\ where a_i = (T + i) log(T + i) / S and S = sum_{i=0}^{T-1} (T + i) log(T + i).
\\ For odd A > 0 and D = 1 - 4A:
\\     C(D) = (2/3) / L(1, chi_D) * prod_{p odd} (1 - chi(p)/(p - 1)) / (1 - chi(p)/p).

bachU(x) = ((2*x - 1)^2 * (log(2*x - 1) - 1/2) - x^2 * (log(x) - 1/2)) / 2;

bachG(x) = {
  my(L = log(x), lam = 2*(2^1.5 - 1)/3);
  x^1.5 / bachU(x) * (1 + 2^1.5 + 5*lam + 7*lam/L + 4*lam/L^2)
    + 12/(x*L) + 8/(x*L^2) + 4/(x*L^3) + 12/(x^2*L) + 15/(2*x^2*L^2) + 3/(x^2*L^3)
};

bachH(x) = {
  my(L = log(x), lam = 2*(2^1.5 - 1)/3, C = 1.25506);
  4*C*lam*x^1.5 / bachU(x) + 3*C/(log(2)*x^(2/3)) + 6/x + (10 + 2*log(2))/(x*L)
    + 6/(x*L^2) + 2/(x*L^3) + 4/(x^2*L) + 5/(2*x^2*L^2) + 1/(x^2*L^3)
};

bachBound(T, m) = (2/3) * (log(m) + 5/3) * bachG(T) + bachH(T);

\\ Returns [low end, estimate, high end] for C(D), D = 1 - 4A, from the primes below 2T.
bachInterval(A, T) = {
  my(D = 1 - 4*A, S = 0., F = 0., est, corr = 0., chi, x, lc, a);
  for(i = 0, T - 1, x = T + i; S += x*log(x));
  est = log(2/(2 - kronecker(D, 2)));
  forprime(q = 3, T - 1,                                   \\ primes below T count in every B(T + i)
    chi = kronecker(D, q);
    est += log(q/(q - chi));
    corr += log((1 - chi/(q - 1))/(1 - chi/q)));
  for(i = 0, T - 1,                                        \\ a prime q = T + i counts in B(T + j) for j > i
    x = T + i; F += x*log(x);
    if(isprime(x),
      chi = kronecker(D, x);
      est += log(x/(x - chi)) * (1 - F/S);
      corr += log((1 - chi/(x - 1))/(1 - chi/x))));
  lc = log(2/3) + corr - est;
  a = bachBound(T, abs(D));
  [exp(lc - a), exp(lc), exp(lc + a)]
};

A69 = 103475563514804804043134778389755166858052043658154740914966895410781;

bachReport() = {
  print("Bound against the paper's Table 1 (expect 3.5820, 0.6450, 0.2224, 0.7136):");
  print("  ", bachBound(100, 9999999937), "  ", bachBound(1000, 9999999937), "  ", bachBound(5000, 9999999937), "  ", bachBound(1000, 199999999949));
  print("Known cases, T = 10^6 (class-number values 3.3197732 and 5.4415815):");
  print("  A = 41:                  ", bachInterval(41, 10^6));
  print("  A = 7973353767905339111: ", bachInterval(7973353767905339111, 10^6));
  print("The 69-digit A, T = 10^7 (the published record is 5.65726388):");
  print("  ", bachInterval(A69, 10^7));
};

bachReport();
