"""The CUDA source of the spiral programs, copied unchanged from the programs this package replaces.

Nothing in these strings has been edited; only the Python names they are stored under differ. `python -m spiral selftest`
does not depend on the old files, but the copies were compared byte for byte with the originals when the package was built.
"""

# From gpu/gpu_ntt.py, KERNEL (only the part before the marker "// out (2*NL limbs)" is used).
NTT = r'''
typedef unsigned int u32;
typedef unsigned long long u64;
#define P 0xFFFFFFFF00000001ULL
#define EPS 0xFFFFFFFFULL
#define NN (1 << LG)

__device__ __forceinline__ u64 gadd(u64 a, u64 b) { u64 s = a + b; if (s < a) s += EPS; if (s >= P) s -= P; return s; }
__device__ __forceinline__ u64 gsub(u64 a, u64 b) { u64 d = a - b; if (a < b) d += P; return d; }
__device__ __forceinline__ u64 gmul(u64 a, u64 b) {            // 2^64 = 2^32 - 1 and 2^96 = -1 (mod P)
    u64 lo = a * b, hi = __umul64hi(a, b);
    u64 hh = hi >> 32, hl = hi & EPS;
    u64 t = lo - hh; if (lo < hh) t -= EPS;
    u64 m = hl * EPS;
    u64 r = t + m; if (r < m) r += EPS;
    if (r >= P) r -= P;
    return r;
}

struct W64 { u64* p; size_t st; __device__ __forceinline__ u64& operator[](size_t j) const { return p[j * st]; } };

// R stages of the forward transform at once: half-lengths h, h/2, ..., h >> (R-1).
template <int R> __device__ __forceinline__ void dif(W64 x, int h, const u64* tw, bool square, u64 ninv) {
    const int G = 1 << R;
    const int q = h >> (R - 1);
    for (int k = 0; k < NN; k += 2 * h)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = G >> (r + 1);
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 u = a[lb + lj], v = a[lb + lj + H];
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gmul(gsub(u, v), tw[(j + lj * q) * step]);
                    }
            }
            if (square) for (int t = 0; t < G; t++) a[t] = gmul(gmul(a[t], a[t]), ninv);
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// R stages of the inverse transform at once: half-lengths q, 2q, ..., q << (R-1).
template <int R> __device__ __forceinline__ void dit(W64 x, int q, const u64* tw) {
    const int G = 1 << R;
    for (int k = 0; k < NN; k += G * q)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = 1 << r;
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 u = a[lb + lj], v = gmul(a[lb + lj + H], tw[(j + lj * q) * step]);
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gsub(u, v);
                    }
            }
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// out (2*NL limbs) = xs (NL limbs) squared. x: NN 64-bit words of work space. All three are strided by `st`.
__device__ void ntt_square(const u32* xs, W64 x, u32* out, size_t st, const u64* tw, const u64* twi, u64 ninv) {
    const u64 mask = (1ULL << WB) - 1ULL;
    for (int d = 0; d < NN; d++) {
        u64 v = 0;
        if (d < ND) {
            int o = d * WB, i = o >> 5, sh = o & 31;
            u64 lo = xs[(size_t)i * st], hi = (i + 1 < NL) ? xs[(size_t)(i + 1) * st] : 0u;
            v = (((hi << 32) | lo) >> sh) & mask;
        }
        x[d] = v;
    }
    FORWARD
    INVERSE
    u64 acc = 0, buf = 0;
    int nb = 0, oi = 0;
    for (int d = 0; d < 2 * ND && oi < 2 * NL; d++) {
        acc += x[d];
        buf |= (acc & mask) << nb; nb += WB; acc >>= WB;
        while (nb >= 32 && oi < 2 * NL) { out[(size_t)oi * st] = (u32)buf; oi++; buf >>= 32; nb -= 32; }
    }
    while (oi < 2 * NL) { out[(size_t)oi * st] = (u32)buf; oi++; buf >>= 32; }
}

extern "C" __global__ void ntt_sqr(const u32* xs, u64* work, u32* out, const u64* tw, const u64* twi, u64 ninv, int count) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    W64 x; x.p = work + s; x.st = (size_t)count;
    ntt_square(xs + s, x, out + s, (size_t)count, tw, twi, ninv);
}
'''

# From gpu/gpu_spiral.py, SPIRAL (only the part before "// x = x*x in" is used: struct D and carry()).
SPIRAL = r'''
struct D { int* p; size_t st; __device__ __forceinline__ int& operator[](int k) const { return p[(size_t)k * st]; } };

// Bring every coefficient back to a digit: the Gaussian integer nearest 0 modulo z = a + bi. A carry out of the top
// comes back in at the bottom multiplied by i (X^L = i). Returns 0 if a carry was still going round after 6 passes.
__device__ int carry(D dr, D di, long long a, long long b, double invn) {
    long long qr = 0, qi = 0;
    for (int pass = 0; pass < 6; pass++) {
        for (int k = 0; k < NN; k++) {
            if (pass > 0 && qr == 0 && qi == 0) return 1;
            long long cr = (long long)dr[k] + qr, ci = (long long)di[k] + qi;
            qr = llrint((double)(cr * a + ci * b) * invn);    // the nearest Gaussian integer to c / z
            qi = llrint((double)(ci * a - cr * b) * invn);
            dr[k] = (int)(cr - (qr * a - qi * b));
            di[k] = (int)(ci - (qr * b + qi * a));
        }
        long long t = qr; qr = -qi; qi = t;
    }
    return (qr == 0 && qi == 0);
}

// x = x*x in Z[i]/(z^L - i).
__device__ int ssqr(D dr, D di, W64 x, long long a, long long b, double invn, const u64* psi, const u64* psii,
                    const u64* tw, const u64* twi, u64 ninv, u64 I, long long x1, long long y1, long long x2, long long y2,
                    double S1, double S2) {
    for (int k = 0; k < NN; k++) {
        long long re = dr[k], im = di[k];
        u64 r = re < 0 ? P + (u64)re : (u64)re;
        u64 m = im < 0 ? P + (u64)im : (u64)im;
        x[k] = gmul(gadd(r, gmul(m, I)), psi[k]);
    }
    FORWARD
    INVERSE
    for (int k = 0; k < NN; k++) {
        u64 c = gmul(x[k], psii[k]);
        long long m1 = llrint((double)c * S1), m2 = llrint((double)c * S2);
        dr[k] = (int)(long long)(c - (u64)m1 * (u64)x1 - (u64)m2 * (u64)x2);
        di[k] = (int)(-(long long)((u64)m1 * (u64)y1 + (u64)m2 * (u64)y2));
    }
    return carry(dr, di, a, b, invn);
}

// A slice of the Fermat test to base 3: exponent bits hi-1 down to lo (ebits holds N - 1, limb-major).
// With finish = 1 and lo = 0 the verdict is written: 1 = probable prime, 0 = composite, 2 = a carry did not settle.
extern "C" __global__ void spart(const int* za, const int* zb, int count, int* dr, int* di, u64* work, const u32* ebits,
        int hi, int lo, int finish, unsigned char* pass, const u64* psi, const u64* psii, const u64* tw, const u64* twi,
        u64 ninv, u64 I, long long x1, long long y1, long long x2, long long y2, double S1, double S2) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long a = za[s], b = zb[s];
    double invn = 1.0 / (double)(a * a + b * b);
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = work + s; x.st = (size_t)count;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        ok &= ssqr(r, m, x, a, b, invn, psi, psii, tw, twi, ninv, I, x1, y1, x2, y2, S1, S2);
        if ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) {
            for (int k = 0; k < NN; k++) { r[k] *= 3; m[k] *= 3; }
            ok &= carry(r, m, a, b, invn);
        }
    }
    if (!ok) pass[s] = 2;
    if (finish && lo == 0 && pass[s] != 2) {
        r[0] -= 1;
        ok = carry(r, m, a, b, invn);
        int zero = 1;
        for (int k = 0; k < NN; k++) if (r[k] | m[k]) zero = 0;
        pass[s] = (unsigned char)(ok ? zero : 2);
    }
}

// The sieve. For the prime p = 1 (mod 4L), h has order 4L. Thread (prime, j) takes the root r = h^(2j+1) of
// r^(2L) = -1 and J = r^L (a square root of -1): p divides N(a + bi) exactly when a + b*J = r (mod p) for some such r.
extern "C" __global__ void sstrike(const u32* ps, const u32* hs, int nprimes, int twoL, int L, int amax, int bmax,
        unsigned char* alive, u32* factor) {
    long long t = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= (long long)nprimes * twoL) return;
    int i = (int)(t / twoL), j = (int)(t % twoL);
    u64 p = ps[i], h = hs[i];
    u64 r = 1, base = h; u32 e = 2u * (u32)j + 1u;
    while (e) { if (e & 1u) r = r * base % p; base = base * base % p; e >>= 1; }
    u64 J = 1; base = r; e = (u32)L;
    while (e) { if (e & 1u) J = J * base % p; base = base * base % p; e >>= 1; }
    u64 cur = r;                                              // the residue of a for b = 0, then b = 1, ...
    for (int b = 0; b <= bmax; b++) {
        if (cur >= 1 && cur <= (u64)amax) {
            size_t at = (size_t)b * (size_t)(amax + 1) + (size_t)cur;
            if (alive[at]) { alive[at] = 0; factor[at] = (u32)p; }
        }
        cur = cur >= J ? cur - J : cur + p - J;
    }
}
'''

# From gpu/gpu_spiral2.py, FAST (the tuned one-word test kernel spart2).
FAST = r'''
struct K { const u64* psi; const u64* psii; u64 I; long long x1, y1, x2, y2; double S1, S2; };

// The first R stages of the forward transform, reading the digits themselves: digit k is packed as (re + im*I) * psi^k.
template <int R> __device__ __forceinline__ void dif_in(D dr, D di, W64 x, int h, const u64* tw, bool square, u64 ninv, const K& c) {
    const int G = 1 << R;
    const int q = h >> (R - 1);
    for (int k = 0; k < NN; k += 2 * h)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) {
                const int at = k + j + t * q;
                long long re = dr[at], im = di[at];
                u64 r = re < 0 ? P + (u64)re : (u64)re;
                u64 m = im < 0 ? P + (u64)im : (u64)im;
                a[t] = gmul(gadd(r, gmul(m, c.I)), c.psi[at]);
            }
            for (int r = 0; r < R; r++) {
                const int H = G >> (r + 1);
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 u = a[lb + lj], v = a[lb + lj + H];
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gmul(gsub(u, v), tw[(j + lj * q) * step]);
                    }
            }
            if (square) for (int t = 0; t < G; t++) a[t] = gmul(gmul(a[t], a[t]), ninv);
            for (int t = 0; t < G; t++) x[k + j + t * q] = a[t];
        }
}

// The last R stages of the inverse transform, writing the coefficients of the square (not yet carried) as integers.
template <int R> __device__ __forceinline__ void dit_out(W64 x, D dr, D di, int q, const u64* tw, const K& c) {
    const int G = 1 << R;
    for (int k = 0; k < NN; k += G * q)
        for (int j = 0; j < q; j++) {
            u64 a[G];
            for (int t = 0; t < G; t++) a[t] = x[k + j + t * q];
            for (int r = 0; r < R; r++) {
                const int H = 1 << r;
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 u = a[lb + lj], v = gmul(a[lb + lj + H], tw[(j + lj * q) * step]);
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gsub(u, v);
                    }
            }
            for (int t = 0; t < G; t++) {
                const int at = k + j + t * q;
                u64 v = gmul(a[t], c.psii[at]);
                long long m1 = llrint((double)v * c.S1), m2 = llrint((double)v * c.S2);
                dr[at] = (int)(long long)(v - (u64)m1 * (u64)c.x1 - (u64)m2 * (u64)c.x2);
                di[at] = (int)(-(long long)((u64)m1 * (u64)c.y1 + (u64)m2 * (u64)c.y2));
            }
        }
}

// carry() of gpu_spiral.py with every coefficient multiplied by mult on the way in (first pass only).
__device__ int carry3(D dr, D di, long long a, long long b, double invn, long long mult) {
    long long qr = 0, qi = 0;
    for (int pass = 0; pass < 6; pass++) {
        for (int k = 0; k < NN; k++) {
            if (pass > 0 && qr == 0 && qi == 0) return 1;
            long long cr = (long long)dr[k] * mult + qr, ci = (long long)di[k] * mult + qi;
            qr = llrint((double)(cr * a + ci * b) * invn);
            qi = llrint((double)(ci * a - cr * b) * invn);
            dr[k] = (int)(cr - (qr * a - qi * b));
            di[k] = (int)(ci - (qr * b + qi * a));
        }
        mult = 1;
        long long t = qr; qr = -qi; qi = t;
    }
    return (qr == 0 && qi == 0);
}

// The same slice of the Fermat test as spart in gpu_spiral.py, with the same arguments and the same verdicts.
extern "C" __global__ void spart2(const int* za, const int* zb, int count, int* dr, int* di, u64* work, const u32* ebits,
        int hi, int lo, int finish, unsigned char* pass, const u64* psi, const u64* psii, const u64* tw, const u64* twi,
        u64 ninv, u64 I, long long x1, long long y1, long long x2, long long y2, double S1, double S2) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long a = za[s], b = zb[s];
    double invn = 1.0 / (double)(a * a + b * b);
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = work + s; x.st = (size_t)count;
    K c; c.psi = psi; c.psii = psii; c.I = I; c.x1 = x1; c.y1 = y1; c.x2 = x2; c.y2 = y2; c.S1 = S1; c.S2 = S2;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        FORWARD
        INVERSE
        long long mult = ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) ? 3 : 1;
        ok &= carry3(r, m, a, b, invn, mult);
    }
    if (!ok) pass[s] = 2;
    if (finish && lo == 0 && pass[s] != 2) {
        r[0] -= 1;
        ok = carry(r, m, a, b, invn);
        int zero = 1;
        for (int k = 0; k < NN; k++) if (r[k] | m[k]) zero = 0;
        pass[s] = (unsigned char)(ok ? zero : 2);
    }
}
'''

# From gpu/gpu_spiral_wide.py, WIDE (the two-word test kernel wpart and the window sieve wstrike).
WIDE = r'''
struct D { int* p; size_t st; __device__ __forceinline__ int& operator[](int k) const { return p[(size_t)k * st]; } };

__device__ __forceinline__ long long centred(u64 x) { return x > (P >> 1) ? (long long)(x - P) : (long long)x; }

// c = q*z + r with q the grid point nearest c / z. ia = a / n and ib = b / n (n = a^2 + b^2). The quotient is found
// in floating point (it may be off by one near a tie, which only leaves a slightly larger digit); the remainder is
// then exact, in whole numbers modulo 2^64.
__device__ __forceinline__ void reduce(long long cr, long long ci, long long a, long long b, double ia, double ib,
                                       long long& qr, long long& qi, int& rr, int& ri) {
    qr = llrint((double)cr * ia + (double)ci * ib);
    qi = llrint((double)ci * ia - (double)cr * ib);
    rr = (int)(long long)((u64)cr - ((u64)qr * (u64)a - (u64)qi * (u64)b));
    ri = (int)(long long)((u64)ci - ((u64)qr * (u64)b + (u64)qi * (u64)a));
}

// A carry that is still travelling: it comes back in at the bottom multiplied by i (X^L = i). Returns 1 when it has died out.
__device__ int settle(D dr, D di, long long a, long long b, double ia, double ib, long long qr, long long qi) {
    for (int pass = 0; pass < 6; pass++) {
        long long t = qr; qr = -qi; qi = t;
        for (int k = 0; k < NN; k++) {
            if (qr == 0 && qi == 0) return 1;
            int rr, ri;
            reduce((long long)dr[k] + qr, (long long)di[k] + qi, a, b, ia, ib, qr, qi, rr, ri);
            dr[k] = rr; di[k] = ri;
        }
    }
    return (qr == 0 && qi == 0);
}

// x = mult * x * x in Z[i]/(z^L - i), mult = 1 or 3.
__device__ int wsqr(D dr, D di, W64 x, W64 y, long long a, long long b, double ia, double ib, long long mult,
                    const u64* psi, const u64* psii, const u64* tw, const u64* twi, u64 ninv, u64 I, u64 inv2, u64 inv2I) {
    for (int k = 0; k < NN; k++) {
        long long re = dr[k], im = di[k];
        u64 r = re < 0 ? P + (u64)re : (u64)re;
        u64 m = gmul(im < 0 ? P + (u64)im : (u64)im, I);
        x[k] = gmul(gadd(r, m), psi[k]);
        y[k] = gmul(gsub(r, m), psii[k]);
    }
    FWD_X
    INV_X
    FWD_Y
    INV_Y
    long long qr = 0, qi = 0;
    for (int k = 0; k < NN; k++) {
        u64 U = gmul(x[k], psii[k]), V = gmul(y[k], psi[k]);
        long long cr = centred(gmul(gadd(U, V), inv2)) * mult + qr;
        long long ci = centred(gmul(gsub(U, V), inv2I)) * mult + qi;
        int rr, ri;
        reduce(cr, ci, a, b, ia, ib, qr, qi, rr, ri);
        dr[k] = rr; di[k] = ri;
    }
    return settle(dr, di, a, b, ia, ib, qr, qi);
}

// A slice of the Fermat test to base 3: exponent bits hi-1 down to lo. With finish = 1 and lo = 0 the verdict is
// written: 1 = probable prime, 0 = composite, 2 = a carry did not settle.
extern "C" __global__ void wpart(const long long* za, const long long* zb, int count, int* dr, int* di, u64* wx, u64* wy,
        const u32* ebits, int hi, int lo, int finish, unsigned char* pass, const u64* psi, const u64* psii,
        const u64* tw, const u64* twi, u64 ninv, u64 I, u64 inv2, u64 inv2I) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    long long a = za[s], b = zb[s];
    double n = (double)a * (double)a + (double)b * (double)b;
    double ia = (double)a / n, ib = (double)b / n;
    D r; r.p = dr + s; r.st = (size_t)count;
    D m; m.p = di + s; m.st = (size_t)count;
    W64 x; x.p = wx + s; x.st = (size_t)count;
    W64 y; y.p = wy + s; y.st = (size_t)count;
    int ok = 1;
    for (int e = hi - 1; e >= lo; e--) {
        long long mult = ((ebits[(size_t)(e >> 5) * (size_t)count + s] >> (e & 31)) & 1u) ? 3 : 1;
        ok &= wsqr(r, m, x, y, a, b, ia, ib, mult, psi, psii, tw, twi, ninv, I, inv2, inv2I);
    }
    if (!ok) pass[s] = 2;
    if (finish && lo == 0 && pass[s] != 2) {
        long long qr, qi; int rr, ri;
        reduce((long long)r[0] - 1, (long long)m[0], a, b, ia, ib, qr, qi, rr, ri);
        r[0] = rr; m[0] = ri;
        long long cr = qr, ci = qi;                               // carry on from place 1, then round the ring
        for (int k = 1; k < NN && (cr || ci); k++) {
            reduce((long long)r[k] + cr, (long long)m[k] + ci, a, b, ia, ib, cr, ci, rr, ri);
            r[k] = rr; m[k] = ri;
        }
        ok = (cr == 0 && ci == 0) ? 1 : settle(r, m, a, b, ia, ib, cr, ci);
        int zero = 1;
        for (int k = 0; k < NN; k++) if (r[k] | m[k]) zero = 0;
        pass[s] = (unsigned char)(ok ? zero : 2);
    }
}

// The sieve for a window: columns A0 .. A0+W-1, rows B0 .. B0+H-1. For the prime p = 1 (mod 4L) and the root
// r = h^(2j+1) of r^(2L) = -1 with J = r^L, p divides N(a + bi) exactly when a = r - b*J (mod p).
extern "C" __global__ void wstrike(const u32* ps, const u32* hs, int nprimes, int twoL, int L, long long A0, int W, int B0, int H,
        unsigned char* alive, u32* factor) {
    long long t = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= (long long)nprimes * twoL) return;
    int i = (int)(t / twoL), j = (int)(t % twoL);
    u64 p = ps[i], h = hs[i];
    u64 r = 1, base = h; u32 e = 2u * (u32)j + 1u;
    while (e) { if (e & 1u) r = r * base % p; base = base * base % p; e >>= 1; }
    u64 J = 1; base = r; e = (u32)L;
    while (e) { if (e & 1u) J = J * base % p; base = base * base % p; e >>= 1; }
    u64 cur = (r + p - ((u64)B0 % p) * J % p) % p;                // the residue of a for b = B0
    u64 a0 = (u64)(A0 % (long long)p);
    for (int b = 0; b < H; b++) {
        u64 off = cur >= a0 ? cur - a0 : cur + p - a0;
        for (u64 o = off; o < (u64)W; o += p) {
            size_t at = (size_t)b * (size_t)W + (size_t)o;
            if (alive[at]) { alive[at] = 0; factor[at] = (u32)p; }
        }
        cur = cur >= J ? cur - J : cur + p - J;
    }
}
'''

# From gpu/gpu_spiral_deep.py, KERNEL (the deeper sieve sdeep).
DEEP = r'''
typedef unsigned long long u64;

__device__ __forceinline__ u64 mmul(u64 a, u64 b, u64 p, u64 ninv) {      // a*b/2^64 mod p, for odd p < 2^63
    u64 lo = a * b, hi = __umul64hi(a, b);
    u64 t = hi + __umul64hi(lo * ninv, p) + (lo != 0ULL);
    return t >= p ? t - p : t;
}

// One thread for each prime; it goes through the candidates c0 .. c1-1 that are still standing.
extern "C" __global__ void sdeep(const u64* ps, int nprimes, const long long* za, const long long* zb, int c0, int c1, int lgL,
        unsigned char* alive, u64* factor) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= nprimes) return;
    u64 p = ps[i];
    u64 inv = p;
    for (int k = 0; k < 5; k++) inv *= 2ULL - p * inv;
    u64 ninv = 0ULL - inv;
    u64 one = (0ULL - p) % p;                                  // 2^64 mod p: the number 1 in Montgomery form
    u64 r2 = one;
    for (int k = 0; k < 64; k++) { r2 += r2; if (r2 >= p) r2 -= p; }       // 2^128 mod p
    u64 mone = p - one, J = 0ULL, ex = (p - 1ULL) >> 2;
    for (u64 x = 2ULL; x < 400ULL && !J; x++) {                // a square root of -1: x^((p-1)/4) for a non-residue x
        u64 xm = mmul(x, r2, p, ninv), t = one;
        for (int k = 63; k >= 0; k--) {
            t = mmul(t, t, p, ninv);
            if ((ex >> k) & 1ULL) t = mmul(t, xm, p, ninv);
        }
        if (mmul(t, t, p, ninv) == mone) J = t;
    }
    if (!J) return;
    u64 nJ = p - J;
    for (int c = c0; c < c1; c++) {
        if (!alive[c]) continue;
        u64 am = mmul((u64)za[c], r2, p, ninv), bm = mmul((u64)zb[c], r2, p, ninv);
        u64 bj = mmul(bm, J, p, ninv);
        u64 s = am + bj; if (s >= p) s -= p;
        u64 d = am >= bj ? am - bj : am + p - bj;
        for (int k = 0; k < lgL; k++) { s = mmul(s, s, p, ninv); d = mmul(d, d, p, ninv); }
        if (s == J || d == nJ) { alive[c] = 0; factor[c] = p; }
    }
}
'''
