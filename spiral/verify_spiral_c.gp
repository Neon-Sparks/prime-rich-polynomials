\\ verify_spiral_c.gp -- independent primality-certificate checker (PARI/GP)
\\ for numbers N = |c * z^L - i|^2 with a Gaussian-integer multiplier c.
\\ Plain ASCII.  Self-contained: it does not read verify_spiral.gp; all helper
\\ functions carry the prefix vc_ so both files can be loaded in one session.
\\ Load with   \r verify_spiral_c.gp   then call
\\     verify_spiral_c(a, b, L, c1, c2, x)
\\ It returns 1 (N is PROVEN prime) or 0 (rejected) and prints one line saying
\\ which and why.  Set the global  vc_quiet = 1  first to suppress printing.
\\
\\ INPUT: integers a, b, L, c1, c2, x.  Reject unless L is a power of two with
\\ L >= 4, a = b (mod 2), x >= 2, (c1, c2) != (0, 0).
\\   z = a + b*i,  c = c1 + c2*i,  W = c * z^L = U + V*i  (exact integers),
\\   N = U^2 + (V-1)^2,  n = a^2 + b^2,  m = c1^2 + c2^2,
\\   g = gcd(U,V),  e = m * n^L / g (must be exact),  w = x^3 - x,
\\   need N odd and gcd(w,N) = 1.
\\ Curve  E: Y^2 = X^3 + A*X,  A = -w^2, over Z/NZ, point P = (w*x, w^2)
\\   (on E since w^3 (x^3 - x) = w^4).
\\ q_1..q_k = primes dividing both n and e;  rad = their product.  (Primes of
\\   m that do not divide n are simply left out; leaving primes out of F is
\\   always safe, it can only make F smaller.)
\\   R0 = [e/rad]P ;  for each q:  T = [rad/q] R0.
\\   - T = zero point  -> q is "not good", skipped (skipping is always safe).
\\   - else T must be non-zero modulo EVERY prime factor of N and [q]T must be
\\     the zero point (modulo every prime factor), otherwise REJECT.
\\ F = product of q^(v_q(e)) over good q.  ACCEPT iff F > (floor(N^(1/4))+2)^2.
\\
\\ WHERE THE CERTIFICATE COMES FROM (not assumed by the checker): if N is prime,
\\ E has CM by Z[i], and for the right quartic twist (chosen through the witness
\\ x) its group is Z[i]/(W) or its conjugate, whose exponent is |W|^2/g =
\\ m*n^L/g = e.  None of this is used below: the checker only uses the
\\ following theorem, which is valid for ANY integers whatever, so a wrong e,
\\ a wrong twist or a bad x can only lead to REJECTION, never to acceptance.
\\
\\ THEOREM RELIED ON (elliptic-curve Pocklington / Hasse argument):
\\ Let p be ANY prime factor of N.  For each good q, T is non-zero mod p and
\\ [q]T is zero mod p, so T has order exactly q mod p.  T = [rad/q][e/rad]P =
\\ [e/q]P, hence [e/q]P != O mod p while [e]P = [q]T = O mod p: the order of P
\\ mod p divides e but not e/q, so q^(v_q(e)) divides the order of P mod p.
\\ The q are distinct primes, so F divides the order of P mod p, and
\\ F <= #E(F_p) <= (sqrt(p)+1)^2 (Hasse; E is non-singular mod p because the
\\ discriminant is -64*A^3 = 64*w^6, a unit mod p since gcd(w,N)=1 and N odd).
\\ If F > (floor(N^(1/4))+2)^2 >= (N^(1/4)+1)^2 then sqrt(p)+1 > N^(1/4)+1,
\\ i.e. p > sqrt(N).  So N has no prime factor <= sqrt(N): N is prime.
\\ WHY A NON-PRIME N CANNOT BE ACCEPTED: a composite N has a prime factor
\\ p <= sqrt(N); the argument above, applied to that p, would give
\\ F <= (sqrt(p)+1)^2 <= (N^(1/4)+1)^2 < (floor(N^(1/4))+2)^2, contradicting
\\ the acceptance test.  Nothing about U, V, g, e, m or x needs to be "right"
\\ for this; e only has to be a positive integer that the checker itself
\\ computed and used consistently in R0, T and F.
\\
\\ THE DELICATE POINT (N not known prime).  "Zero" and "non-zero" must hold
\\ modulo EVERY prime factor of N at once.  PARI's ellmul/elladd/ellinit over
\\ Mod(.,N) are NOT used: their internal special cases (for instance "if Z is
\\ 0 mod N, return the other operand") can silently repair a point that was
\\ degenerate modulo only some factors, so their output cannot be trusted as a
\\ proof.  All curve arithmetic is written out below.
\\
\\ (1) Long multiplication R0 = [e/rad]P: division-free Jacobian coordinates
\\     (x = X/Z^2, y = Y/Z^3), left-to-right binary, doubling Z3 = 2*Y*Z and
\\     mixed addition of the affine base point Z3 = Z*H, with NO special cases,
\\     NO early exits and NO resets.  Both formulas multiply Z by something,
\\     so once Z is 0 mod a prime p it stays 0 mod p to the end.  Hence if the
\\     final gcd(Z,N) = 1, Z was a unit mod every p at EVERY step: no step
\\     met the point at infinity, and no addition met H = 0 (equal/opposite
\\     points) modulo any p; every step was a genuine group operation modulo
\\     every p, and the result is the true multiple, non-zero mod every p.
\\     If gcd(Z,N) = N: reject ("R0 zero").  If 1 < gcd < N: N is composite,
\\     reject.  (Rejecting in the degenerate cases is always safe.)
\\ (2) Short multiplications: affine chord-and-tangent steps, every
\\     denominator is checked with gcd against N.  The zero point arises (and
\\     is represented as the integer 0) only when x1 = x2 and y1 = -y2 EXACTLY
\\     mod N, or y = 0 exactly mod N for a doubling; that is zero mod every p.
\\     A denominator with 1 < gcd < N, or x1 = x2 with y1 different from +-y2
\\     (y1^2 = y2^2 mod N forces N composite), raises an error = reject.
\\     Therefore a returned non-zero point has all coordinates finite and all
\\     steps genuine mod every p: non-zero mod every prime factor.
\\ Any error (non-invertible element, etc.) is caught by iferr and REJECTED.
\\ Both arguments need the q to be true primes: each one from factor(n) is
\\ passed through isprime (a proof in PARI) and the input is REJECTED otherwise.
\\
\\ AXIS / DIAGONAL CASE (V = 0, tested exactly on the integers, after the basic
\\ input checks).  Then e is only about sqrt(N) and the curve argument cannot
\\ succeed.  ONLY for c = 1 (c1 = 1, c2 = 0) is N proved by the classical N-1
\\ (Pocklington) theorem, exactly as in verify_spiral.gp.  For any other c with
\\ V = 0 the input is REJECTED ("no N-1 argument for general c").
\\ THEOREM RELIED ON (Pocklington / Lucas, fully factored N-1), c = 1 only:
\\ Require N - 1 = n^L exactly (checked on the integers, else REJECT).  Let q run
\\ over ALL primes dividing n (factor(n); n is small), i.e. all primes dividing
\\ N-1.  If for every q there is an integer t (it may differ for each q) with
\\ t^(N-1) = 1 (mod N) and gcd(t^((N-1)/q) - 1, N) = 1, then N is prime.
\\ Proof: let p be any prime factor of N.  t has order dividing N-1 mod p.  If
\\ q^k exactly divides N-1 and the order of t mod p were not divisible by q^k,
\\ the order would divide (N-1)/q, so p would divide t^((N-1)/q) - 1 and
\\ gcd(.., N) > 1, contradiction.  So q^k divides ord(t) which divides p-1, for
\\ every q: N-1 divides p-1, p >= N, so N = p is prime.
\\ The checker searches t itself (t = x first, then t = 2, 3, 4, ... up to 200,
\\ skipping t = 0 mod N); searching cannot make the proof unsound.  If a tried t
\\ coprime to N has t^(N-1) != 1 mod N, N is composite (Fermat): REJECT at once.
\\ If no base is found for some q: REJECT.

if(type(vc_quiet) == "t_POL", vc_quiet = 0);

\\ Jacobian [X,Y,Z] for [k]P, P=[xp,yp] affine integers, curve y^2=x^3+A*x.
vc_jmul(P, k, A, N) =
{
  my(bits = binary(k), X = P[1], Y = P[2], Z = 1, xp = P[1], yp = P[2],
     Y2, S, Z2, Z4, M, X3, Y3, U2, S2, H, R, H2, H3, V);
  for(i = 2, #bits,
    \\ doubling, no special cases
    Y2 = Y^2 % N;  S = 4*X*Y2 % N;  Z2 = Z^2 % N;  Z4 = Z2^2 % N;
    M = (3*X^2 + A*Z4) % N;
    X3 = (M^2 - 2*S) % N;
    Y3 = (M*(S - X3) - 8*Y2^2) % N;
    Z = 2*Y*Z % N;  X = X3;  Y = Y3;
    if(bits[i],
      \\ mixed addition of affine P, no special cases
      Z2 = Z^2 % N;  U2 = xp*Z2 % N;  S2 = yp*Z2 % N * Z % N;
      H = (U2 - X) % N;  R = (S2 - Y) % N;
      H2 = H^2 % N;  H3 = H2*H % N;  V = X*H2 % N;
      X3 = (R^2 - H3 - 2*V) % N;
      Y3 = (R*(V - X3) - Y*H3) % N;
      Z = Z*H % N;  X = X3;  Y = Y3));
  [X, Y, Z];
}

\\ inverse of d modulo N, error if d is not a unit
vc_inv(d, N) =
{
  my(g = gcd(d, N));
  if(g != 1, error("non-invertible denominator: N composite"));
  lift(Mod(d, N)^(-1));
}

\\ affine addition; points are [x,y] with integer entries in [0,N), or 0
vc_add(P, Q, A, N) =
{
  my(l, x3, y3);
  if(P === 0, return(Q));
  if(Q === 0, return(P));
  if(P[1] == Q[1],
    if(P[2] == Q[2],
      if(P[2] == 0, return(0));            \\ y = 0 exactly: [2]P = O
      l = (3*P[1]^2 + A) * vc_inv(2*P[2] % N, N) % N,
      if((P[2] + Q[2]) % N == 0, return(0));
      error("x equal, y neither equal nor opposite: N composite")),
    l = (Q[2] - P[2]) * vc_inv((Q[1] - P[1]) % N, N) % N);
  x3 = (l^2 - P[1] - Q[1]) % N;
  y3 = (l*(P[1] - x3) - P[2]) % N;
  [x3, y3];
}

\\ affine [k]P, k >= 1, left-to-right
vc_mul(P, k, A, N) =
{
  my(bits = binary(k), R = P);
  for(i = 2, #bits,
    R = vc_add(R, R, A, N);
    if(bits[i], R = vc_add(R, P, A, N)));
  R;
}

\\ N-1 proof for V = 0 and c = 1 only; returns [ok, message].
vc_pock(N, n, L, x) =
{
  my(fa, q, t, found, M, s);
  if(N - 1 != n^L, return([0, "V = 0 but N - 1 != n^L"]));
  if(n < 2, return([0, "n < 2"]));
  fa = factor(n)[,1];
  for(i = 1, #fa,
    q = fa[i];
    if(!isprime(q), return([0, "a factor of n is not proven prime"]));
    found = 0;
    for(j = 1, 200,
      t = if(j == 1, x, j);
      if(t % N == 0, next);
      M = Mod(t, N);
      if(!(M^(N-1) == 1), return([0, Str("Fermat test fails for t=", t, ": N composite")]));
      s = lift(M^((N-1)/q) - 1);
      if(gcd(s, N) == 1, found = 1; break));
    if(!found, return([0, Str("no base found for q=", q)])));
  [1, "N-1 proof (Pocklington, c = 1): N is prime"];
}

\\ returns [ok, message]
vc_core(a, b, L, c1, c2, x) =
{
  my(W, U, V, N, n, m, g, e, w, A, P, fa, rad, qs, J, zi, R0, T, F, bound, q, d);
  if(type(a)!="t_INT" || type(b)!="t_INT" || type(L)!="t_INT" ||
     type(c1)!="t_INT" || type(c2)!="t_INT" || type(x)!="t_INT",
     return([0, "inputs must be integers"]));
  if(L < 4 || hammingweight(L) != 1, return([0, "L is not a power of two >= 4"]));
  if((a - b) % 2 != 0, return([0, "a and b differ in parity"]));
  if(x < 2, return([0, "x < 2"]));
  if(c1 == 0 && c2 == 0, return([0, "c = 0"]));
  n = a^2 + b^2;
  if(n == 0, return([0, "n = 0"]));
  m = c1^2 + c2^2;
  \\ exact Gaussian-integer arithmetic (t_COMPLEX with t_INT parts, or t_INT)
  W = (c1 + c2*I) * (a + b*I)^L;
  U = real(W); V = imag(W);
  if(type(U)!="t_INT" || type(V)!="t_INT", return([0, "internal: U, V not integers"]));
  if(U^2 + V^2 != m * n^L, return([0, "internal: |W|^2 != m*n^L"]));
  N = U^2 + (V-1)^2;
  if(N < 3, return([0, "N too small"]));
  if(N % 2 == 0, return([0, "N is even (composite)"]));
  if(V == 0,
    if(c1 == 1 && c2 == 0, return(vc_pock(N, n, L, x)));
    return([0, "V = 0 with c != 1: no N-1 argument for general c, not handled"]));
  g = gcd(U, V);
  if(g == 0, return([0, "U = V = 0"]));
  if((m * n^L) % g != 0, return([0, "g does not divide m*n^L"]));
  e = m * n^L / g;
  w = x^3 - x;
  if(gcd(w, N) != 1, return([0, "gcd(x^3-x, N) != 1"]));
  fa = factor(n)[,1];
  for(i = 1, #fa, if(!isprime(fa[i]), return([0, "a factor of n is not proven prime"])));
  qs = List();
  for(i = 1, #fa, if(e % fa[i] == 0, listput(qs, fa[i])));
  if(#qs == 0, return([0, "no prime q divides both n and e"]));
  rad = prod(i = 1, #qs, qs[i]);
  A = -w^2;
  P = [(w*x) % N, w^2 % N];
  J = vc_jmul(P, e / rad, A, N);
  d = gcd(J[3], N);
  if(d == N, return([0, "R0 is the zero point: no good q"]));
  if(d != 1, return([0, "gcd(Z,N) strictly between 1 and N: N composite"]));
  zi = lift(Mod(J[3], N)^(-1));
  R0 = [J[1]*zi^2 % N, J[2]*zi^3 % N];
  F = 1;
  for(i = 1, #qs,
    q = qs[i];
    T = vc_mul(R0, rad / q, A, N);
    if(T === 0, next);              \\ q not good: skip (always safe)
    \\ T is a finite point: non-zero modulo every prime factor of N
    if(!(vc_mul(T, q, A, N) === 0),
       return([0, Str("[q]T is not the zero point for q=", q)]));
    F *= q^valuation(e, q);
  );
  bound = (sqrtnint(N, 4) + 2)^2;
  if(F > bound, return([1, "F > (floor(N^(1/4))+2)^2: N is prime"]));
  return([0, "F too small (F <= (floor(N^(1/4))+2)^2)"]);
}

verify_spiral_c(a, b, L, c1, c2, x) =
{
  my(r, ok, msg);
  r = iferr(vc_core(a, b, L, c1, c2, x), E,
            [0, Str("error, N composite or unusable: ",
                    if(errname(E) == "e_USER", component(E, 1), errname(E)))]);
  ok = r[1]; msg = r[2];
  if(!vc_quiet,
     if(ok, print("ACCEPTED: ", msg), print("REJECTED: ", msg)));
  ok;
}
