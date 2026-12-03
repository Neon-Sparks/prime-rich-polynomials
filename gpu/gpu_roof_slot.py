"""Round 51: the proven roof on the graphics card, treated as a spiral (the scaled form of formulas/roof_slot.py).

    N = 2^(2m) - k*2^m + 1 = (2^m - t)(2^m - t'),  t^2 = k t - 1,
    k a multiple of 3 with |k| <= 509 and k^2 - 4 not a square modulo P = 2^64 - 2^32 + 1.

A residue is 2L digits; digit j starts at bit ceil(j m / L), so there are two digit widths (the weighted transform). The
pair of digits (j, j + L) is the one element c_j + c_(j+L) t of the field of P^2 elements. One step:
    weight the digits by powers of an L-th root of 2, multiply pair j by g^j with g^L = t,
    transform the two halves (length L each), take  (u + v t)^2 / t = u (k u + 2 v) + (v - u)(v + u) t  at every point,
    transform back, undo g^j and the weights, carry.
Nothing of double length is formed and nothing is folded. Dividing by t = 2^m keeps the coefficients below
L (|k| + 2) 2^(2w - 1), so numbers are kept as x * 2^m (Montgomery's form): the test starts from a 3 in place L and ends by
comparing with minus a 1 in place L. A batch holds candidates with different exponents m and different k.

A carry out of the top comes back as -c in place 0 and c*k in place L (2^(2m) = k 2^m - 1); it gets four passes and a
candidate whose carry has not died out is flagged (verdict 2) and goes to GMP.

Why a pass is a proof. The test is 3^((N-1)/2) = -1 (mod N), with N - 1 = 2^m (2^m - k). It makes the order of 3 modulo
every prime factor p of N divisible by the whole power of two in N - 1, so p = 1 (mod 2^m). For k > 0, 2^m > sqrt(N) and
that is Proth's theorem. For k < 0, 2^m is just below sqrt(N), so Proth's theorem as usually stated does not apply (the
panel helper pointed this out); the proof is finished by hand: if N = (a 2^m + 1)(b 2^m + 1) then a b 2^m + a + b =
2^m + |k|, which forces a b = 1 and a + b = 2 = |k|, impossible for |k| >= 12. (This is the case s = 0 of the theorem
of Brillhart, Lehmer and Selfridge.) PRST proves the numbers with k < 0 as well.

Pass/fail criteria are fixed in TESTS.md (round 51, tests 61B to 61E).

  python gpu/gpu_roof_slot.py selftest [merged|five]   61B; the same for the seven-pass build (61I) and for lengths 5 x 2^a (61L)
  python gpu/gpu_roof_slot.py deep L M                 61H: the sieve carried past a billion
  python gpu/gpu_roof_slot.py room L M                 61K: the largest coefficient met
  python gpu/gpu_roof_slot.py together                 61G: the card and the processor at once
  python gpu/gpu_roof_slot.py rate L M [BATCH]         61C: tests a second for exponents near M (run in a fresh process)
  python gpu/gpu_roof_slot.py hunt L M KEY [BATCH] [DEPTH]   61E: one sieved batch near M, then GMP on what passes (confirm KEY: PRST)
"""
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool

import gmpy2
import numpy as np

import _paths
import gpu_deep as gd
import gpu_ntt as gn
import gpu_under as gu
from gpu_under import cp

OUT = gn.OUT
PATH = os.path.join(OUT, "gpu_roof_slot.json")
P = gn.P
KMAX = 509
RADIX = 5
sys.set_int_max_str_digits(0)

ROOF = r'''
struct D { int* p; size_t st; __device__ __forceinline__ int& operator[](int k) const { return p[(size_t)k * st]; } };

__device__ __forceinline__ long long centred(u64 x) { return x > (P >> 1) ? (long long)(x - P) : (long long)x; }
__device__ __forceinline__ u64 lift(long long v) { return v < 0 ? P - (u64)(-v) : (u64)v; }
#define LL (FACTOR * NN)                                        // digits in each half; the transforms have length NN
__device__ __forceinline__ int posof(int j, int m) { return (int)(((u64)j * (u64)m + (u64)(LL - 1)) / (u64)LL); }   // bit where digit j starts
__device__ __forceinline__ int wof(int j, int pj, int m) { return (int)((long long)pj * LL - (long long)j * m); }     // which weight digit j carries

// v = q * 2^b + r with r in (-2^(b-1), 2^(b-1)]
__device__ __forceinline__ void split(long long v, int b, long long& q, int& r) {
    long long lo = v & ((1LL << b) - 1);
    if (lo > (1LL << (b - 1))) lo -= (1LL << b);
    r = (int)lo; q = (v - lo) >> b;
}

// A carry c out of the top place: -c enters place 0 and c*k place L. 1 if it died out within `cap` passes, else 2.
__device__ int settle(D d, int m, long long k, long long c, int cap) {
    for (int pass = 0; pass < cap; pass++) {
        if (c == 0) return 1;
        long long carry = -c, cin = c * k; c = 0;
        int j = 0;
        for (; j < 2 * LL; j++) {
            if (j == LL) carry += cin;
            if (carry == 0) { if (j < LL) { j = LL - 1; continue; } break; }
            long long q; int r;
            split((long long)d[j] + carry, posof(j + 1, m) - posof(j, m), q, r);
            d[j] = r; carry = q;
        }
        if (j == 2 * LL) c = carry;
    }
    return c == 0 ? 1 : 2;
}

// 61I: the two halves transformed in one loop. With load = true the values come straight from the digits (weight and
// twist done in registers); with square = true every point is squared and divided by t before it is stored.
template <int R> __device__ __forceinline__ void dif2(D d, W64 x, W64 y, int h, const u64* tw, bool load, bool square,
        int m, u64 kp, const u64* g0, const u64* g1, const u64* gh, const u64* wt) {
    const int G = 1 << R;
    const int q = h >> (R - 1);
    for (int k = 0; k < NN; k += 2 * h)
        for (int j = 0; j < q; j++) {
            u64 a[G], c[G];
            if (load) {
                for (int t = 0; t < G; t++) {
                    int idx = k + j + t * q;
                    int r = wof(idx, posof(idx, m), m);
                    u64 w = wt[r];
                    u64 p0 = gmul(lift(d[idx]), w), p1 = gmul(lift(d[idx + NN]), w);
                    a[t] = gsub(gmul(p0, g0[idx]), gmul(p1, g1[idx]));
                    c[t] = gadd(gmul(p0, g1[idx]), gmul(p1, gh[idx]));
                }
            } else {
                for (int t = 0; t < G; t++) { a[t] = x[k + j + t * q]; c[t] = y[k + j + t * q]; }
            }
            for (int r = 0; r < R; r++) {
                const int H = G >> (r + 1);
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 w = tw[(j + lj * q) * step];
                        u64 u = a[lb + lj], v = a[lb + lj + H];
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gmul(gsub(u, v), w);
                        u = c[lb + lj]; v = c[lb + lj + H];
                        c[lb + lj] = gadd(u, v);
                        c[lb + lj + H] = gmul(gsub(u, v), w);
                    }
            }
            if (square) for (int t = 0; t < G; t++) {
                u64 u = a[t], v = c[t];
                a[t] = gmul(u, gadd(gmul(kp, u), gadd(v, v)));
                c[t] = gmul(gsub(v, u), gadd(v, u));
            }
            for (int t = 0; t < G; t++) { x[k + j + t * q] = a[t]; y[k + j + t * q] = c[t]; }
        }
}

template <int R> __device__ __forceinline__ void dit2(W64 x, W64 y, int q, const u64* tw) {
    const int G = 1 << R;
    for (int k = 0; k < NN; k += G * q)
        for (int j = 0; j < q; j++) {
            u64 a[G], c[G];
            for (int t = 0; t < G; t++) { a[t] = x[k + j + t * q]; c[t] = y[k + j + t * q]; }
            for (int r = 0; r < R; r++) {
                const int H = 1 << r;
                const int step = NN / (2 * H * q);
                for (int lb = 0; lb < G; lb += 2 * H)
                    for (int lj = 0; lj < H; lj++) {
                        u64 w = tw[(j + lj * q) * step];
                        u64 u = a[lb + lj], v = gmul(a[lb + lj + H], w);
                        a[lb + lj] = gadd(u, v);
                        a[lb + lj + H] = gsub(u, v);
                        u = c[lb + lj]; v = gmul(c[lb + lj + H], w);
                        c[lb + lj] = gadd(u, v);
                        c[lb + lj + H] = gsub(u, v);
                    }
            }
            for (int t = 0; t < G; t++) { x[k + j + t * q] = a[t]; y[k + j + t * q] = c[t]; }
        }
}

// 61L: a wrap-around product of length 5 NN as five of length NN (the Chinese remainder theorem for Z^(5 NN) - 1).
// five: 10 numbers z^e and z^-e (z a fifth root of unity), then mu[c][j] = w^(c j) and w^(-c j) / 5 (w a root of unity of order 5 NN).
__device__ void five_in(W64 x, const u64* five) {
    const u64* mu = five + 10;
    for (int j = 0; j < NN; j++) {
        u64 v[5], o[5];
        for (int b = 0; b < 5; b++) v[b] = x[j + b * NN];
        for (int c = 0; c < 5; c++) {
            u64 s = v[0];
            for (int b = 1; b < 5; b++) s = gadd(s, gmul(v[b], five[(c * b) % 5]));
            o[c] = c ? gmul(s, mu[(size_t)c * NN + j]) : s;
        }
        for (int c = 0; c < 5; c++) x[j + c * NN] = o[c];
    }
}

__device__ void five_out(W64 x, const u64* five) {
    const u64* mui = five + 10 + 5 * NN;
    for (int j = 0; j < NN; j++) {
        u64 v[5], o[5];
        for (int c = 0; c < 5; c++) v[c] = gmul(x[j + c * NN], mui[(size_t)c * NN + j]);
        for (int b = 0; b < 5; b++) {
            u64 s = v[0];
            for (int c = 1; c < 5; c++) s = gadd(s, gmul(v[c], five[5 + (c * b) % 5]));
            o[b] = s;
        }
        for (int b = 0; b < 5; b++) x[j + b * NN] = o[b];
    }
}

// 62E: load, weight, twist and split into five in one pass; and the recombination for both halves in one pass.
__device__ void five_load(D d, W64 x, W64 y, int m, const u64* g0, const u64* g1, const u64* gh, const u64* wt, const u64* five) {
    const u64* mu = five + 10;
    for (int j = 0; j < NN; j++) {
        u64 a[5], c[5];
        for (int b = 0; b < 5; b++) {
            int idx = j + b * NN;
            u64 w = wt[wof(idx, posof(idx, m), m)];
            u64 p0 = gmul(lift(d[idx]), w), p1 = gmul(lift(d[idx + LL]), w);
            a[b] = gsub(gmul(p0, g0[idx]), gmul(p1, g1[idx]));
            c[b] = gadd(gmul(p0, g1[idx]), gmul(p1, gh[idx]));
        }
        for (int e = 0; e < 5; e++) {
            u64 s = a[0], t = c[0];
            for (int b = 1; b < 5; b++) { u64 z = five[(e * b) % 5]; s = gadd(s, gmul(a[b], z)); t = gadd(t, gmul(c[b], z)); }
            if (e) { u64 w = mu[(size_t)e * NN + j]; s = gmul(s, w); t = gmul(t, w); }
            x[j + e * NN] = s; y[j + e * NN] = t;
        }
    }
}

__device__ void five_out2(W64 x, W64 y, const u64* five) {
    const u64* mui = five + 10 + 5 * NN;
    for (int j = 0; j < NN; j++) {
        u64 a[5], c[5];
        for (int e = 0; e < 5; e++) { u64 w = mui[(size_t)e * NN + j]; a[e] = gmul(x[j + e * NN], w); c[e] = gmul(y[j + e * NN], w); }
        for (int b = 0; b < 5; b++) {
            u64 s = a[0], t = c[0];
            for (int e = 1; e < 5; e++) { u64 z = five[5 + (e * b) % 5]; s = gadd(s, gmul(a[e], z)); t = gadd(t, gmul(c[e], z)); }
            x[j + b * NN] = s; y[j + b * NN] = t;
        }
    }
}

// x = mult * x * x / 2^m (mod N), mult = 1 or 3. g: six rows of L for this k (g^j as g0 + g1 t, g0 + k g1; the same for g^-j / L).
__device__ int rsqr(D d, W64 x, W64 y, int m, long long k, u64 kp, const u64* g, const u64* wt, const u64* wti,
                    const u64* tw, const u64* twi, const u64* five, long long mult, u64* pk) {
    const u64 *g0 = g, *g1 = g + LL, *gh = g + 2 * LL, *i0 = g + 3 * LL, *i1 = g + 4 * LL, *ih = g + 5 * LL;
    const u64 ninv = 0;
#if defined(MERGED) && FACTOR == 5
    five_load(d, x, y, m, g0, g1, gh, wt, five);
    for (int c = 0; c < FACTOR; c++) {
        W64 xb; xb.p = x.p + (size_t)c * NN * x.st; xb.st = x.st;
        W64 yb; yb.p = y.p + (size_t)c * NN * y.st; yb.st = y.st;
        FWD2B
    }
    for (int c = 0; c < FACTOR; c++) {
        W64 xb; xb.p = x.p + (size_t)c * NN * x.st; xb.st = x.st;
        W64 yb; yb.p = y.p + (size_t)c * NN * y.st; yb.st = y.st;
        INV2B
    }
    five_out2(x, y, five);
#elif defined(MERGED)
    FWD2
    INV2
#else
    for (int j = 0; j < LL; j++) {
        int r = wof(j, posof(j, m), m);
        u64 w = wt[r];
        u64 a = gmul(lift(d[j]), w), b = gmul(lift(d[j + LL]), w);
        x[j] = gsub(gmul(a, g0[j]), gmul(b, g1[j]));
        y[j] = gadd(gmul(a, g1[j]), gmul(b, gh[j]));
    }
#if FACTOR == 5
    five_in(x, five); five_in(y, five);
#endif
    for (int c = 0; c < FACTOR; c++) {
        W64 xb; xb.p = x.p + (size_t)c * NN * x.st; xb.st = x.st;
        W64 yb; yb.p = y.p + (size_t)c * NN * y.st; yb.st = y.st;
        FWD_X
        FWD_Y
    }
    for (int i = 0; i < LL; i++) {
        u64 u = x[i], v = y[i];
        x[i] = gmul(u, gadd(gmul(kp, u), gadd(v, v)));
        y[i] = gmul(gsub(v, u), gadd(v, u));
    }
    for (int c = 0; c < FACTOR; c++) {
        W64 xb; xb.p = x.p + (size_t)c * NN * x.st; xb.st = x.st;
        W64 yb; yb.p = y.p + (size_t)c * NN * y.st; yb.st = y.st;
        INV_X
        INV_Y
    }
#if FACTOR == 5
    five_out(x, five); five_out(y, five);
#endif
#endif
    long long carry = 0;
    for (int j = 0; j < LL; j++) {
        int pj = posof(j, m);
        int r = wof(j, pj, m);
        u64 U = x[j], V = y[j], w = wti[r];
        u64 a = gmul(gsub(gmul(U, i0[j]), gmul(V, i1[j])), w);
        y[j] = gmul(gadd(gmul(U, i1[j]), gmul(V, ih[j])), w);
        long long eh, q; int el, rr;
        int b = posof(j + 1, m) - pj;
        split(centred(a), b, eh, el);
#ifdef PEAK
        { long long ea = centred(a); u64 ab = (u64)(ea < 0 ? -ea : ea); if (ab > *pk) *pk = ab; }
#endif
        split((long long)el * mult + carry, b, q, rr);
        d[j] = rr; carry = q + eh * mult;
    }
    for (int j = 0; j < LL; j++) {
        long long eh, q; int el, rr;
        int b = posof(LL + j + 1, m) - posof(LL + j, m);
        split(centred(y[j]), b, eh, el);
#ifdef PEAK
        { long long ea = centred(y[j]); u64 ab = (u64)(ea < 0 ? -ea : ea); if (ab > *pk) *pk = ab; }
#endif
        split((long long)el * mult + carry, b, q, rr);
        d[j + LL] = rr; carry = q + eh * mult;
    }
    return settle(d, m, k, carry, 4);
}

// Steps Tlo .. Thi-1 of Proth's test with base 3, exponent (N - 1) / 2 = 2^(m-1) (2^m - k). Candidate s starts at step
// start[s], so that all end together. With force = 1 or 3 every step multiplies by that (for the tests).
// With finish = 1 the verdict is written: 1 = prime, 0 = composite, 2 = flagged.
extern "C" __global__ void rpart(const int* ms, const int* ks, const int* kidx, const int* start, int count, int* dd, u64* wx, u64* wy,
        int Tlo, int Thi, int finish, int force, unsigned char* pass, u64* peak, const u64* G, const u64* wt, const u64* wti,
        const u64* tw, const u64* twi, const u64* five) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    int m = ms[s]; long long k = ks[s];
    u64 kp = lift(k);
    const u64* g = G + (size_t)kidx[s] * 6 * LL;
    D d; d.p = dd + s; d.st = (size_t)count;
    W64 x; x.p = wx + s; x.st = (size_t)count;
    W64 y; y.p = wy + s; y.st = (size_t)count;
    int h = k > 0 ? m - 1 : m;                                   // the top bit of 2^m - k
    long long low = k > 0 ? 1024 - k : -k;                       // its ten lowest bits
    int bad = 0;
    for (int T = Tlo; T < Thi; T++) {
        int t = T - start[s];
        if (t < 0) continue;
        long long mult = 1;
        if (force) mult = force;
        else if (t < h) { int i = h - 1 - t; mult = (i >= 10 ? (k > 0) : (int)((low >> i) & 1)) ? 3 : 1; }
        if (rsqr(d, x, y, m, k, kp, g, wt, wti, tw, twi, five, mult, peak + s) == 2) bad = 1;
    }
    if (bad) pass[s] = 2;
    if (finish && pass[s] != 2) {                                // is it minus a 1 in place L?  add 1 there and look for zero
        long long carry = 1; int j = LL;
        for (; j < 2 * LL && carry; j++) {
            long long q; int r;
            split((long long)d[j] + carry, posof(j + 1, m) - posof(j, m), q, r);
            d[j] = r; carry = q;
        }
        int st = carry ? settle(d, m, k, carry, 6) : 1;
        int zero = 1;
        for (j = 0; j < 2 * LL; j++) if (d[j]) zero = 0;
        pass[s] = (unsigned char)(st == 1 ? zero : 2);
    }
}

// The sieve over exponents m0 .. m0+W-1. An odd prime p divides N exactly when k = x + 1/x (mod p), x = 2^m. x doubles and
// 1/x halves from one exponent to the next, so a step is two additions. slot[k + K] is the row of k, or -1.
extern "C" __global__ void rstrike(const u32* ps, int nprimes, int m0, int W, int K, const short* slot, unsigned char* alive, u32* factor) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= nprimes) return;
    u64 p = ps[i];
    u64 x = 1, base = 2 % p; u32 e = (u32)m0;
    while (e) { if (e & 1u) x = x * base % p; base = base * base % p; e >>= 1; }
    u64 xi = 1; base = (p + 1) >> 1; e = (u32)m0;
    while (e) { if (e & 1u) xi = xi * base % p; base = base * base % p; e >>= 1; }
    for (int o = 0; o < W; o++) {
        u64 s = x + xi; if (s >= p) s -= p;
        if (s <= (u64)K || s + (u64)K >= p) {
            long long kk = (long long)s - (long long)((s + (u64)K) / p) * (long long)p;
            for (; kk <= K; kk += (long long)p) {
                int id = slot[kk + K];
                if (id >= 0) {
                    size_t at = (size_t)id * (size_t)W + (size_t)o;
                    if (alive[at]) { alive[at] = 0; factor[at] = (u32)p; }
                }
            }
        }
        x <<= 1; if (x >= p) x -= p;
        xi = (xi & 1ULL) ? (xi + p) >> 1 : xi >> 1;
    }
}

__device__ __forceinline__ u64 mmul(u64 a, u64 b, u64 p, u64 ninv) {      // a*b/2^64 mod p, for odd p < 2^63
    u64 lo = a * b, hi = __umul64hi(a, b);
    u64 t = hi + __umul64hi(lo * ninv, p) + (lo != 0ULL);
    return t >= p ? t - p : t;
}

// The same sieve for primes above a billion, made in slices by gpu_trillion.Slices: p = L0 + 2 idx[i] + 1.
// 2^m0 and 2^-m0 are found in Montgomery form; after that a step is again two additions. p > 2K, so at most one k is hit.
extern "C" __global__ void rstrike64(const long long* idx, int count, u64 L0, int m0, int W, int K, const short* slot, unsigned char* alive, u64* factor) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u64 p = L0 + 2ULL * (u64)idx[i] + 1ULL;
    u64 inv = p;
    for (int k = 0; k < 5; k++) inv *= 2ULL - p * inv;
    u64 ninv = 0ULL - inv;
    u64 t = (0ULL - p) % p, u = t;                              // the number 1 in Montgomery form
    u32 e = (u32)m0; int k = 31; while (!((e >> k) & 1U)) k--;
    for (; k >= 0; k--) {
        t = mmul(t, t, p, ninv); u = mmul(u, u, p, ninv);
        if ((e >> k) & 1U) { t += t; if (t >= p) t -= p; u = (u & 1ULL) ? (u >> 1) + (p >> 1) + 1ULL : u >> 1; }
    }
    u64 x = mmul(t, 1ULL, p, ninv), xi = mmul(u, 1ULL, p, ninv);   // out of Montgomery form
    for (int o = 0; o < W; o++) {
        u64 s = x + xi; if (s >= p) s -= p;
        int hit = 0; long long kk = 0;
        if (s <= (u64)K) { hit = 1; kk = (long long)s; }
        else if (p - s <= (u64)K) { hit = 1; kk = -(long long)(p - s); }
        if (hit) {
            int id = slot[kk + K];
            if (id >= 0) { size_t at = (size_t)id * (size_t)W + (size_t)o; alive[at] = 0; factor[at] = p; }
        }
        x <<= 1; if (x >= p) x -= p;
        xi = (xi & 1ULL) ? (xi >> 1) + (p >> 1) + 1ULL : xi >> 1;
    }
}
'''


# ---------- the field of P^2 elements, on the processor (for the tables) ----------

def usable(k):
    return k % 3 == 0 and abs(k) > 2 and pow(k * k - 4, (P - 1) // 2, P) == P - 1


def fmul(a, b, k):
    bd = a[1] * b[1]
    return ((a[0] * b[0] - bd) % P, (a[0] * b[1] + a[1] * b[0] + k * bd) % P)


def fpow(a, e, k):
    r = (1, 0)
    while e:
        if e & 1:
            r = fmul(r, a, k)
        a = fmul(a, a, k)
        e >>= 1
    return r


def root_of_t(k, L):
    """g with g^L = t, in the field u + v t, t^2 = k t - 1."""
    q = (P + 1) // 2                                            # t has norm 1: its order divides P + 1 = 2 q, q odd
    sign = fpow((0, 1), q, k)
    assert sign in ((1, 0), (P - 1, 0))
    u = (0, 1) if sign == (1, 0) else (0, P - 1)
    g = fpow(u, pow(L, -1, q), k)
    if sign != (1, 0):
        g = fmul(g, (pow(7, (P - 1) // (2 * L), P), 0), k)
    assert fpow(g, L, k) == (0, 1)
    return g


def root_of_two(L):
    h = pow(7, (P - 1) // (192 * L), P)                         # 2 has order 192
    hl = pow(h, L, P)
    s = next(s for s in range(1, 192) if pow(hl, s, P) == 2)
    rho = pow(h, s, P)
    assert pow(rho, L, P) == 2
    return rho


# ---------- numbers and digit strings, on the processor ----------

def number(m, k):
    return (1 << (2 * m)) - (k << m) + 1


def positions(m, L):
    return [-(-j * m // L) for j in range(2 * L + 1)]


def to_digits(x, m, k, L):
    """2L balanced digits of 0 <= x < 2^(2m)."""
    pos, d, carry = positions(m, L), [], 0
    for j in range(2 * L):
        b = pos[j + 1] - pos[j]
        v = ((x >> pos[j]) & ((1 << b) - 1)) + carry
        carry = 0
        if v > 1 << (b - 1):
            v -= 1 << b
            carry = 1
        d.append(v)
    if carry:
        d[L] += k
        d[0] -= 1
    return d


def value(d, m, L):
    pos, v = positions(m, L), 0
    for j in range(2 * L - 1, -1, -1):
        v = (v << (pos[j + 1] - pos[j])) + int(d[j])
    return v


def record(key, value_):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value_
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


class RoofSlot:
    def __init__(self, L, radix=RADIX, peak=False, merged=None):
        self.factor = 5 if L % 5 == 0 else 1                    # 61L: lengths 5 x 2^a as well as 2^a
        if merged is None:
            merged = True                                       # 61I and 62E: the folded passes, for both kinds of length
        M = L // self.factor
        self.L, self.M, self.lg = L, M, M.bit_length() - 1
        assert 1 << self.lg == M and 16 <= M and L <= 1 << 26
        sched = gn.schedule(self.lg, radix)

        def passes(name):
            fwd, h = [], M >> 1
            for r in sched:
                fwd.append(f"dif<{r}>({name}, {h}, tw, false, ninv);")
                h >>= r
            inv, q = [], 1
            for r in reversed(sched):
                inv.append(f"dit<{r}>({name}, {q}, twi);")
                q <<= r
            return " ".join(fwd), " ".join(inv)
        f2, h = [], M >> 1
        for i, r in enumerate(sched):
            f2.append(f"dif2<{r}>(d, x, y, {h}, tw, {'true' if i == 0 else 'false'}, {'true' if i == len(sched) - 1 else 'false'}, m, kp, g0, g1, gh, wt);")
            h >>= r
        i2, q = [], 1
        for r in reversed(sched):
            i2.append(f"dit2<{r}>(x, y, {q}, twi);")
            q <<= r
        f2b = " ".join(x.replace("(d, x, y,", "(d, xb, yb,").replace("tw, true,", "tw, false,") for x in f2)   # per fifth: nothing loaded from the digits
        i2b = " ".join(x.replace("(x, y,", "(xb, yb,") for x in i2)
        fx, ix = passes("xb")
        fy, iy = passes("yb")
        device = gn.KERNEL.split("// out (2*NL limbs)")[0]
        code = device + ROOF.replace("FWD2B", f2b).replace("INV2B", i2b).replace("FWD2", " ".join(f2)).replace("INV2", " ".join(i2)).replace("FWD_X", fx).replace("INV_X", ix).replace("FWD_Y", fy).replace("INV_Y", iy)
        mod = cp.RawModule(code=code, options=(f"-DLG={self.lg}", f"-DFACTOR={self.factor}") + (("-DPEAK",) if peak else ()) + (("-DMERGED",) if merged else ()))
        self.k_part, self.k_strike, self.k_strike64 = mod.get_function("rpart"), mod.get_function("rstrike"), mod.get_function("rstrike64")
        self.tw, self.twi, ninv = gn.tables(self.lg)
        self.kvals = [k for k in range(-KMAX, KMAX + 1) if usable(k)]
        self.slot = np.full(2 * KMAX + 1, -1, np.int16)
        for i, k in enumerate(self.kvals):
            self.slot[k + KMAX] = i
        rho = root_of_two(L)
        rinv = pow(rho, P - 2, P)
        wt, wti, a, b = [], [], 1, 1
        for _ in range(L):
            wt.append(a)
            wti.append(b)
            a, b = a * rho % P, b * rinv % P
        self.wt, self.wti = cp.asarray(np.array(wt, dtype=np.uint64)), cp.asarray(np.array(wti, dtype=np.uint64))
        G = np.empty((len(self.kvals), 6, L), np.uint64)
        for i, k in enumerate(self.kvals):
            g = root_of_t(k, L)
            gi = fpow(g, P * P - 2, k)
            cur, inv = (1, 0), (ninv, 0)
            for j in range(L):
                G[i, 0, j], G[i, 1, j], G[i, 2, j] = cur[0], cur[1], (cur[0] + k * cur[1]) % P
                G[i, 3, j], G[i, 4, j], G[i, 5, j] = inv[0], inv[1], (inv[0] + k * inv[1]) % P
                cur, inv = fmul(cur, g, k), fmul(inv, gi, k)
        self.G = cp.asarray(G)
        five = np.zeros(10 + 10 * M, np.uint64)                 # read only when the length has a factor 5
        if self.factor == 5:
            w = pow(7, (P - 1) // L, P)
            z, wi, inv5 = pow(w, M, P), pow(w, P - 2, P), pow(5, P - 2, P)
            for e in range(5):
                five[e], five[5 + e] = pow(z, e, P), pow(z, (5 - e) % 5, P)
            for c in range(5):
                a, b, wc, wic = 1, inv5, pow(w, c, P), pow(wi, c, P)
                for j in range(M):
                    five[10 + c * M + j], five[10 + 5 * M + c * M + j] = a, b
                    a, b = a * wc % P, b * wic % P
        self.five = cp.asarray(five)
        self.wmax = max(w for w in range(4, 31) if (L * (KMAX + 2) << (2 * w - 1)) < P // 2)
        self.mmax = self.wmax * L                                # ceil(m / L) <= wmax
        self.launch, self.slice, self.tpb = 0.4, 1, 128

    def consts(self):
        return (self.G, self.wt, self.wti, self.tw, self.twi, self.five)

    def arrays(self, ms, ks):
        ms, ks = np.asarray(ms, np.int32), np.asarray(ks, np.int32)
        assert ms.max() <= self.mmax and ms.min() > 4 * self.L, "exponent outside what this length carries exactly"
        kidx = self.slot[ks + KMAX].astype(np.int32)
        assert (kidx >= 0).all()
        return cp.asarray(ms), cp.asarray(ks), cp.asarray(kidx)

    def step_once(self, ms, ks, digits, mult):
        """One step x -> mult * x * x / 2^m on digit strings (numpy int32 [2L, count]); for the tests. Returns (digits, flags)."""
        n = len(ms)
        d_m, d_k, d_i = self.arrays(ms, ks)
        d = cp.asarray(digits)
        wx, wy = cp.empty((self.L, n), cp.uint64), cp.empty((self.L, n), cp.uint64)
        out, self.peak = cp.zeros(n, cp.uint8), cp.zeros(n, cp.uint64)
        self.k_part(*gu.grid(n, self.tpb), (d_m, d_k, d_i, cp.zeros(n, cp.int32), np.int32(n), d, wx, wy, np.int32(0), np.int32(1), np.int32(0),
                                            np.int32(mult), out, self.peak) + self.consts())
        return cp.asnumpy(d), cp.asnumpy(out)

    def test(self, ms, ks, stop_after=None, progress=None, together=False):
        """Proth's test with base 3 for every candidate: 1 prime, 0 composite, 2 flagged.
        With stop_after: (steps done, seconds, steps of the longest). together = True starts every candidate at step 0 (for timing)."""
        n = len(ms)
        d_m, d_k, d_i = self.arrays(ms, ks)
        steps = np.where(np.asarray(ks) > 0, 2 * np.asarray(ms) - 2, 2 * np.asarray(ms) - 1).astype(np.int32)
        total = int(steps.max())
        start = cp.asarray(np.zeros(n, np.int32) if together else (total - steps).astype(np.int32))
        d = cp.zeros((2 * self.L, n), cp.int32)
        d[self.L, :] = 3
        wx, wy = cp.empty((self.L, n), cp.uint64), cp.empty((self.L, n), cp.uint64)
        out, self.peak = cp.zeros(n, cp.uint8), cp.zeros(n, cp.uint64)
        T, t_start = 0, time.perf_counter()
        while T < total:
            hi = min(total, T + self.slice)
            t0 = time.perf_counter()
            self.k_part(*gu.grid(n, self.tpb), (d_m, d_k, d_i, start, np.int32(n), d, wx, wy, np.int32(T), np.int32(hi), np.int32(1 if hi == total else 0),
                                                np.int32(0), out, self.peak) + self.consts())
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            self.slice = int(min(8192, max(1, self.slice * min(2.0, self.launch / max(dt, 1e-4)))))
            T = hi
            now = time.perf_counter()
            if stop_after and now - t_start > stop_after:
                return T, now - t_start, total
            if progress and now - progress[0] > progress[1]:
                progress[0] = now
                print(f"       {T / total:6.2%} of the steps done; about {(now - t_start) * (total - T) / max(T, 1) / 60:.0f} minutes left", flush=True)
        return cp.asnumpy(out)

    def sieve(self, m0, W, limit=10 ** 9, primes=None):
        """Candidates (m, k) with m0 <= m < m0 + W and every usable k, sieved by the odd primes up to limit.
        Returns (alive [rows of k, W] as numpy, factor, seconds)."""
        assert m0 + W - 1 <= self.mmax
        ps = primes if primes is not None else gd.primes_upto(limit)
        alive, factor = cp.ones((len(self.kvals), W), cp.uint8), cp.zeros((len(self.kvals), W), cp.uint32)
        slot = cp.asarray(self.slot)
        t0 = time.perf_counter()
        step = 1 << 20
        for i in range(0, len(ps), step):
            part = cp.asarray(ps[i:i + step])
            self.k_strike(*gu.grid(len(part), 256), (part, np.int32(len(part)), np.int32(m0), np.int32(W), np.int32(KMAX), slot, alive, factor))
        cp.cuda.Device(0).synchronize()
        return cp.asnumpy(alive), cp.asnumpy(factor), time.perf_counter() - t0

    def deepen(self, alive, m0, stops, slices=None):
        """Carry a sieve on from a billion through the depths in `stops` (10^10, 10^11, ...). alive: numpy [rows of k, W] from sieve().
        Every strike is checked on the processor and a cell is thrown out only if its divisor is confirmed.
        Returns (alive, stages): one stage for each stop, with its seconds, strikes and unconfirmed strikes."""
        import gpu_trillion as gt
        W = alive.shape[1]
        sl = slices or gt.Slices(max(stops))
        slot = cp.asarray(self.slot)
        alive = alive.copy()
        stages, lo = [], 10 ** 9
        for stop in stops:
            g_alive, factor = cp.ones(alive.shape, cp.uint8), cp.zeros(alive.shape, cp.uint64)
            t0, t_before, primes = time.perf_counter(), sl.t_sieve + sl.t_pack, 0
            for L0, idx in sl.run(lo, stop):
                primes += len(idx)
                self.k_strike64(*gu.grid(len(idx), 256), (idx, np.int32(len(idx)), np.uint64(L0), np.int32(m0), np.int32(W), np.int32(KMAX), slot, g_alive, factor))
            cp.cuda.Device(0).synchronize()
            secs = time.perf_counter() - t0
            f = cp.asnumpy(factor)
            rows, cols = np.nonzero(f)
            struck = wrong = 0
            for r, c in zip(rows.tolist(), cols.tolist()):
                if not alive[r, c]:
                    continue                                    # already out
                q, m, k = int(f[r, c]), m0 + c, self.kvals[r]
                x = pow(2, m, q)
                if (x * x - k * x + 1) % q == 0:
                    alive[r, c] = 0
                    struck += 1
                else:
                    wrong += 1
            stages.append({"from": lo, "to": stop, "primes": primes, "seconds": secs, "seconds_making_primes": sl.t_sieve + sl.t_pack - t_before,
                           "struck": struck, "strikes_with_a_wrong_divisor": wrong, "left": int(alive.sum())})
            lo = stop
        return alive, stages

    def survivors(self, alive, m0):
        """(ms, ks) of the cells still alive, in order of m."""
        rows, cols = np.nonzero(alive)
        order = np.argsort(cols, kind="stable")
        return (m0 + cols[order]).astype(np.int32), np.array(self.kvals, np.int32)[rows[order]]


def free():
    cp.get_default_memory_pool().free_all_blocks()


def _proth(args):
    m, k = args
    N = number(m, k)
    return int(gmpy2.powmod(3, (N - 1) // 2, N) == N - 1)


def selftest(merged=False, five=False):
    rnd, res, ok = random.Random(612), {}, True
    # (i) every step against GMP
    for L, mc in (((320, 6600), (5120, 105000)) if five else ((256, 5300), (4096, 84000))):
        f = RoofSlot(L, merged=merged)
        n = 252
        ms = [rnd.randrange(mc - 400, mc + 400) for _ in range(n)]
        ks = [rnd.choice(f.kvals) for _ in range(n)]
        xs, dg = [], np.zeros((2 * L, n), np.int32)
        for s in range(n):
            pos = positions(ms[s], L)
            if s >= n - 2:                                      # two extreme strings: every digit at its largest, and alternating signs
                d = [(1 << (pos[j + 1] - pos[j] - 1)) * (1 if s == n - 2 or j % 2 == 0 else -1) + (0 if s == n - 2 or j % 2 == 0 else 1) for j in range(2 * L)]
                x = value(d, ms[s], L)
            else:
                x = rnd.randrange(number(ms[s], ks[s]))
                d = to_digits(x, ms[s], ks[s], L)
            xs.append(x)
            dg[:, s] = d
        row = {"L": L, "strings": n, "digits_of_N": len(str(number(mc, 12)))}
        for mult in (1, 3):
            out, flags = f.step_once(ms, ks, dg, mult)
            wrong = wide = 0
            for s in range(n):
                N = number(ms[s], ks[s])
                want = mult * xs[s] * xs[s] * int(gmpy2.invert(1 << ms[s], N)) % N
                wrong += value(out[:, s], ms[s], L) % N != want
                pos = positions(ms[s], L)
                wide += any(not -(1 << (pos[j + 1] - pos[j] - 1)) < int(out[j, s]) <= (1 << (pos[j + 1] - pos[j] - 1)) for j in range(2 * L))
            row[f"times_{mult}"] = {"wrong": int(wrong), "flagged": int((flags == 2).sum()), "strings_with_a_digit_out_of_range": int(wide)}
            ok &= wrong == 0 and wide == 0
            print(f"61B  L={L}: {n} steps x -> {mult} x^2 / 2^m at about {row['digits_of_N']:,} digits: {wrong} differ from GMP, "
                  f"{int((flags == 2).sum())} flagged, {wide} with a digit out of range", flush=True)
        res[f"exact_L{L}"] = row
        del f
        free()
    # (ii) the sieve, and (iii) whole verdicts on sieved candidates
    small = gd.primes_upto(10 ** 5)
    for L, m0, W, want in (((80, 1250, 500, 4000), (320, 6250, 300, 2000)) if five else ((64, 1000, 500, 4000), (256, 5000, 300, 2000))):
        f = RoofSlot(L, merged=merged)
        alive, factor, _ = f.sieve(m0, W, primes=small)
        if L in (64, 80):
            cpu = np.ones(alive.shape, bool)
            kcol = np.array(f.kvals, np.int64)[:, None]
            for p in small.tolist():
                x = np.array([pow(2, m0 + o, p) for o in range(W)], np.int64)[None, :]
                cpu &= (x * x - kcol * x + 1) % p != 0
            differ = int((cpu != alive.astype(bool)).sum())
            struck = np.argwhere(alive == 0)
            pick = struck[np.random.default_rng(61).choice(len(struck), 400, replace=False)]
            false = sum(1 for r, c in pick if number(m0 + int(c), f.kvals[int(r)]) % int(factor[r, c]) != 0)
            res["sieve"] = {"L": L, "exponents": [m0, m0 + W - 1], "multipliers": len(f.kvals), "cells": int(alive.size), "left": int(alive.sum()),
                            "cells_that_differ_from_a_processor_sieve": differ, "strikes_checked": 400, "strikes_with_a_wrong_factor": int(false)}
            ok &= differ == 0 and false == 0
            print(f"61B  sieve, primes below 100,000, {alive.size:,} cells: {int(alive.sum()):,} left; {differ} cells differ from a processor sieve; "
                  f"{false} of 400 strikes have a wrong factor", flush=True)
        ms, ks = f.survivors(alive, m0)
        ms, ks = ms[:want], ks[:want]
        t0 = time.perf_counter()
        got = f.test(ms, ks)
        secs = time.perf_counter() - t0
        with Pool(6) as pool:
            gmp = np.array(pool.map(_proth, list(zip(ms.tolist(), ks.tolist())), chunksize=50))
        flagged = int((got == 2).sum())
        differ = int(((got != 2) & (got != gmp)).sum())
        res[f"verdicts_L{L}"] = {"candidates": len(ms), "digits": [len(str(number(int(ms.min()), 12))), len(str(number(int(ms.max()), 12)))],
                                 "differ": differ, "flagged": flagged, "primes_by_gmp": int(gmp.sum()), "primes_by_card": int((got == 1).sum()), "seconds": secs}
        ok &= differ == 0 and flagged < len(ms) / 100 and len(ms) >= 2000
        print(f"61B  L={L}: {len(ms):,} sieved candidates of {res[f'verdicts_L{L}']['digits'][0]:,} to {res[f'verdicts_L{L}']['digits'][1]:,} digits: "
              f"{differ} verdicts differ from GMP, {flagged} flagged; {int(gmp.sum())} primes ({secs:.1f}s on the card)", flush=True)
        del f
        free()
    res["61B"] = "PASS" if ok else "FAIL"
    record("selftest_five_folded" if five and merged else "selftest_five" if five else "selftest_seven_passes" if merged else "selftest", res)
    print("61B" + (" (seven passes)" if merged else "") + ":", res["61B"])


def rate(L, mc, batch=8192, seconds=60.0, radix=RADIX, tpb=128, key=None, merged=False):
    f = RoofSlot(L, radix, merged=merged)
    f.tpb = tpb
    rng = np.random.default_rng(613)
    ms = (mc - 900 + rng.integers(0, 1800, batch)).astype(np.int32)
    few = int(os.environ.get("ROOF_FEW_K", "0"))                 # 62D: draw the batch from this many multipliers only
    pool = np.array(f.kvals, np.int32)[::max(1, len(f.kvals) // few)][:few] if few else np.array(f.kvals, np.int32)
    ks = pool[rng.integers(0, len(pool), batch)]
    order = os.environ.get("ROOF_SORT_K", "0") == "1"            # 62D': the batch sorted by multiplier
    if order:
        ks = np.sort(ks)
    f.test(ms, ks, stop_after=15.0, together=True)              # warm up: compile, settle the slice length
    done, secs, _ = f.test(ms, ks, stop_after=seconds, together=True)
    per = secs / done
    tests = batch / (per * (2 * mc - 1.5))
    digits = len(str(number(mc, 12)))
    row = {"L": L, "m": mc, "digits": digits, "batch": batch, "digit_bits": -(-mc // L), "steps_timed": int(done), "seconds_per_step": per,
           "tests_per_second": tests, "hours_per_batch": batch / tests / 3600}
    print(f"61C  L={L}, m near {mc:,} ({digits:,} digits), {batch:,} at once: {per * 1e3:.2f} ms a step -> {tests:.4f} tests a second "
          f"(a batch would take {row['hours_per_batch']:.2f} h)", flush=True)
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = d.get("rate", {})
    row["stages_per_pass"], row["threads_per_block"] = radix, tpb
    row["multipliers_in_the_batch"] = len(pool)
    rows[(key or f"{L}_{mc}_{batch}") + (f"_few{few}" if few else "") + ("_sorted" if order else "")] = row
    record("rate", rows)
    return row


def hunt(L, mc, key, batch=8192, limit=10 ** 9, depth=None):
    """One sieved batch near exponent mc, tested, each pass checked with GMP. depth (10^10 .. 10^12): the sieve is carried that far (61H).
    The batch is sorted by multiplier, so that neighbouring card threads read the same row of the twist table (62D')."""
    f = RoofSlot(L)
    primes = gd.primes_upto(10 ** 9)
    t_all = time.perf_counter()
    scale = math.log(depth) / math.log(10 ** 9) if depth else 1.0               # a deeper sieve leaves fewer: start from a wider window
    m0, alive, factor, s_secs = batch_window(f, mc, batch, primes, scale)
    W = alive.shape[1]
    if depth:
        stops = [10 ** e for e in range(10, 14) if 10 ** e <= depth]
        alive, stages = f.deepen(alive, m0, stops)
        s_secs += sum(st["seconds"] for st in stages)
        limit = depth
    ms, ks = f.survivors(alive, m0)
    centre = np.argsort(np.abs(ms - mc), kind="stable")[:batch]
    ms, ks = ms[centre], ks[centre]
    order = np.lexsort((ms, ks))                                # by multiplier, then by exponent
    ms, ks = ms[order], ks[order]
    share = float(alive.mean())
    print(f"61E  sieve to {limit:.0e}: exponents {m0:,} to {m0 + W - 1:,}, {len(f.kvals)} multipliers, {alive.size:,} cells, {int(alive.sum()):,} left "
          f"({share:.4f}) in {s_secs:.1f}s; testing {len(ms):,} of {len(str(number(int(ms.min()), 12))):,} to {len(str(number(int(ms.max()), 12))):,} digits", flush=True)
    t0 = time.perf_counter()
    got = f.test(ms, ks, progress=[time.perf_counter(), 120.0])
    t_card = time.perf_counter() - t0
    flagged = np.nonzero(got == 2)[0]
    passed = np.nonzero(got == 1)[0].tolist()
    t0 = time.perf_counter()
    with Pool(6) as pool:
        redo = pool.map(_proth, [(int(ms[i]), int(ks[i])) for i in flagged])
        confirm = pool.map(_proth, [(int(ms[i]), int(ks[i])) for i in passed])
    t_cpu = time.perf_counter() - t0
    found = [{"m": int(ms[i]), "k": int(ks[i]), "digits": len(str(number(int(ms[i]), int(ks[i])))), "gmp_proth_base_3": bool(c)} for i, c in zip(passed, confirm)]
    found += [{"m": int(ms[i]), "k": int(ks[i]), "digits": len(str(number(int(ms[i]), int(ks[i])))), "gmp_proth_base_3": True, "flagged_on_the_card": True}
              for i, c in zip(flagged, redo) if c]
    total = time.perf_counter() - t_all
    res = {"L": L, "m_centre": mc, "sieve_limit": limit, "exponents": [int(m0), int(m0 + W - 1)], "multipliers": len(f.kvals), "cells": int(alive.size),
           "left_after_sieve": int(alive.sum()), "share_left": share, "sieve_seconds": s_secs, "tested": len(ms), "card_seconds": t_card,
           "tests_per_second": len(ms) / t_card, "flagged": int(len(flagged)), "passed_on_card": len(passed), "confirmed_by_gmp": int(sum(confirm)),
           "gmp_seconds": t_cpu, "total_seconds": total, "primes": found,
           "predicted_primes": len(ms) * 1.781 * math.log(limit) / (2 * mc * math.log(2)),
           "proven_primes_an_hour_all_counted": (int(sum(confirm)) + int(sum(redo))) / total * 3600}
    record(key, res)
    print(f"61E  {len(ms):,} tested in {t_card / 60:.1f} min ({res['tests_per_second']:.2f} a second); {len(flagged)} flagged; {len(passed)} passed, "
          f"{int(sum(confirm))} confirmed by GMP (about {res['predicted_primes']:.1f} predicted); {res['proven_primes_an_hour_all_counted']:.1f} proven primes an hour, all counted", flush=True)
    for p in found:
        print(f"       2^{2 * p['m']} - ({p['k']})*2^{p['m']} + 1   {p['digits']:,} digits", flush=True)


def present(nl, batch=8192):
    """The present roof program (gpu_proven_ntt.py) timed today at nl limbs, for 61C. Its own record file is left alone."""
    import gpu_proven_ntt as gpn
    tests, per, bits = gpn.measure(nl, batch, 60.0)
    digits = int(bits * math.log10(2)) + 1
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = d.get("present_same_day", {})
    rows[f"{nl}_{batch}"] = {"limbs": nl, "digits": digits, "batch": batch, "seconds_per_step": per, "tests_per_second": tests}
    record("present_same_day", rows)
    print(f"61C  present roof program, {digits:,} digits, {batch:,} at once: {per * 1e3:.2f} ms a step -> {tests:.4f} tests a second", flush=True)


def prst(mc, per):
    """PRST's best total rate today on ordinary Proth numbers k * 2^n + 1 as long as our numbers with exponent mc, for 61D."""
    import bench_established as be
    start = be.startup("prst")
    n = 2 * mc - 14
    digits = len(str(number(mc, 12)))
    best = None
    for copies in (6, 12):
        wall, outs, total = be.run("prst", be.proth(n, per * copies), threads=1, copies=copies, tag="slot")
        primes = sum(be.count_primes("prst", o)[0] for o in outs)
        r = total / max(wall - start, 1e-3)
        print(f"61D  PRST, {digits:,} digits, {copies} at once: {total} tests in {wall:.1f}s -> {r:.3f} tests a second ({primes} primes)", flush=True)
        best = r if best is None or r > best else best
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = d.get("prst_same_day", {})
    rows[str(mc)] = {"m": mc, "digits": digits, "proth_exponent": n, "tests_each_copy": per, "best_tests_per_second": best}
    record("prst_same_day", rows)


def batch_window(f, mc, batch, primes, scale=1.0):
    """A window of exponents round mc whose sieve to a billion leaves about `batch` * `scale` candidates. Returns (m0, alive, factor, seconds)."""
    alive, _, _ = f.sieve(min(mc - 32, f.mmax - 63), 64, primes=primes)          # a small window first, to see what share the sieve leaves
    W = int(1.1 * scale * batch / (float(alive.mean()) * len(f.kvals))) + 8
    m0 = min(mc - W // 2, f.mmax - W + 1)                                        # moved down if it would pass the largest exact exponent
    alive, factor, secs = f.sieve(m0, W, primes=primes)
    return m0, alive, factor, secs


def deep(L, mc, batch=8192, stops=(10 ** 10, 10 ** 11, 10 ** 12), maker="slices"):
    """61H (a) and (b): the sieve carried past a billion for one batch's window; every strike checked; what each depth is worth."""
    f = RoofSlot(L)
    m0, alive, _, s9 = batch_window(f, mc, batch, gd.primes_upto(10 ** 9))
    n9 = int(alive.sum())
    slices = None
    if maker == "wheel":                                      # 62I: the faster prime maker of round 27
        import gpu_wheel as gw
        slices = gw.WheelSlices(max(stops))
    left, stages = f.deepen(alive, m0, stops, slices)
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    r = (d.get("rate", {}).get(f"seven_{L}_{mc}_8192_5_128_sorted") or d.get("rate", {}).get(f"{L}_{mc}_8192", {})).get("tests_per_second")
    first = stages[0]
    sd = math.sqrt(n9 * 0.1 * 0.9)
    wrong = sum(s["strikes_with_a_wrong_divisor"] for s in stages)
    exact = wrong == 0 and abs(first["struck"] - 0.1 * n9) <= 3 * sd
    rows, secs, making = [], s9, 0.0
    base = s9 + n9 / r if r else None
    for s in stages:
        secs += s["seconds"]
        making += s["seconds_making_primes"]
        row = {"to": s["to"], "left": s["left"], "sieve_seconds_so_far": secs, "of_which_making_primes": making, "struck": s["struck"],
               "predicted_struck": (rows[-1]["left"] if rows else n9) * (1 - math.log(s["from"]) / math.log(s["to"]))}
        if r:
            row["seconds_one_batch"] = secs + s["left"] / r
            row["primes_an_hour_against_a_billion"] = base / row["seconds_one_batch"]
            # ten batches from one window ten times as wide: the primes are made once, the striking grows tenfold
            row["primes_an_hour_against_a_billion_ten_batches"] = 10 * base / (making + 10 * (secs - making) + 10 * s["left"] / r)
        rows.append(row)
        print(f"61H  L={L}, to {s['to']:.0e}: {s['struck']} struck (about {row['predicted_struck']:.0f} predicted), {s['left']:,} left, "
              f"{s['seconds']:.1f}s ({s['seconds_making_primes']:.1f}s of it making the primes), {s['strikes_with_a_wrong_divisor']} wrong divisors"
              + (f"; primes an hour x{row['primes_an_hour_against_a_billion']:.3f} for one batch, x{row['primes_an_hour_against_a_billion_ten_batches']:.3f} for ten" if r else ""), flush=True)
    import hashlib
    res = {"L": L, "m_centre": mc, "prime_maker": maker, "left_fingerprint": hashlib.sha256(left.tobytes()).hexdigest()[:16], "window": [int(m0), int(m0 + alive.shape[1] - 1)], "left_at_a_billion": n9, "seconds_to_a_billion": s9, "tests_per_second": r,
           "rows": rows, "strikes_with_a_wrong_divisor": wrong, "exact": bool(exact)}
    rows_all = d.get("deep", {})
    rows_all[f"{L}_{mc}" + ("" if maker == "slices" and max(stops) == 10 ** 12 else "_" + maker + "_" + str(len(str(max(stops))) - 1))] = res
    record("deep", rows_all)
    print(f"61H  (a) every strike confirmed and the first decade's share as predicted: {'yes' if exact else 'NO'}", flush=True)


def room(L, mc, batch=4096, steps=2500):
    """61K: the largest coefficient met on a real batch, against the bound the digit size is chosen by."""
    f = RoofSlot(L, peak=True)
    m0, alive, _, _ = batch_window(f, mc, batch, gd.primes_upto(10 ** 7))
    ms, ks = f.survivors(alive, m0)
    ms, ks = ms[:batch], ks[:batch]
    done = 0
    peak = np.zeros(len(ms), np.uint64)
    t0 = time.perf_counter()
    while done < steps:
        got = f.test(ms, ks, stop_after=20.0, together=True)   # each call starts again from 3: the same early steps, more of the later ones as the slice grows
        done = max(done, got[0])
        peak = np.maximum(peak, cp.asnumpy(f.peak))
        if time.perf_counter() - t0 > 600:
            break
    w = -(-int(ms.max()) // L)
    bound = L * (KMAX + 2) << (2 * w - 1)
    big = int(peak.max())
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = d.get("room", {})
    rows[f"{L}_{mc}"] = {"L": L, "m": mc, "candidates": len(ms), "steps": int(done), "digit_bits": w, "largest_coefficient_bits": big.bit_length(),
                         "bound_bits": bound.bit_length(), "limit_bits": (P // 2).bit_length(), "bits_of_room_under_the_limit": (P // 2).bit_length() - big.bit_length()}
    record("room", rows)
    print(f"61K  L={L}, {len(ms):,} candidates, {done:,} steps, digits of {w} bits: largest coefficient 2^{big.bit_length()}, bound 2^{bound.bit_length()}, "
          f"limit 2^{(P // 2).bit_length()}: {(P // 2).bit_length() - big.bit_length()} bits of room", flush=True)


def together(mc=167936, L=8192, batch=8192, copies=11, per=2):
    """61G: the card and the processor at the same time."""
    import threading
    import bench_established as be
    f = RoofSlot(L, merged=False)                               # the build 61G was registered for
    rng = np.random.default_rng(613)
    ms = (mc - 900 + rng.integers(0, 1800, batch)).astype(np.int32)
    ks = np.array(f.kvals, np.int32)[rng.integers(0, len(f.kvals), batch)]
    f.test(ms, ks, stop_after=15.0, together=True)              # warm up
    start = be.startup("prst")
    box = {}

    def cpu():
        box["wall"], box["outs"], box["total"] = be.run("prst", be.proth(2 * mc - 14, per * copies), threads=1, copies=copies, tag="both")

    th = threading.Thread(target=cpu)
    th.start()
    done, secs, _ = f.test(ms, ks, stop_after=55.0, together=True)
    while th.is_alive():                                        # keep the card busy until the processor's tests end
        f.test(ms, ks, stop_after=5.0, together=True)
    th.join()
    card = batch / ((secs / done) * (2 * mc - 1.5))
    proc = box["total"] / max(box["wall"] - start, 1e-3)
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    alone_card = d["rate"][f"{L}_{mc}_8192"]["tests_per_second"]
    alone_proc = d["prst_same_day"][str(mc)]["best_tests_per_second"]
    both = card + proc
    good = both >= 1.7 * max(alone_card, alone_proc)
    record("together", {"m": mc, "digits": len(str(number(mc, 12))), "prst_copies": copies, "card_tests_per_second": card, "processor_tests_per_second": proc,
                        "both": both, "card_alone": alone_card, "processor_alone": alone_proc, "both_over_the_better_alone": both / max(alone_card, alone_proc),
                        "61G": "PASS" if good else "FAIL"})
    print(f"61G  together: card {card:.3f} (alone {alone_card:.3f}), processor with {copies} copies {proc:.3f} (alone, twelve copies, {alone_proc:.3f}); "
          f"sum {both:.3f} = {both / max(alone_card, alone_proc):.2f} times the better alone -> {'PASS' if good else 'FAIL'}", flush=True)


def _cpu_minute(args):
    """One processor process: our own roof program (checks/roof_fold.py) on candidates near m for `seconds`; returns the tests finished."""
    m, k0, seconds = args
    import roof_fold as rf
    t0, done, k = time.perf_counter(), 0, k0
    while time.perf_counter() - t0 < seconds:
        rf.Roof(m, k).proth3()
        done += 1
        k += 6
    return done, time.perf_counter() - t0


def ours_both(mc=16640, L=1024, batch=16384, procs=11, seconds=60.0):
    """62J: the card and the processor at once, with our own programs only."""
    f = RoofSlot(L)
    rng = np.random.default_rng(613)
    ms = (mc - 900 + rng.integers(0, 1800, batch)).astype(np.int32)
    ks = np.sort(np.array(f.kvals, np.int32)[rng.integers(0, len(f.kvals), batch)])
    f.test(ms, ks, stop_after=15.0, together=True)              # warm up
    with Pool(procs) as pool:
        job = pool.map_async(_cpu_minute, [(mc, 3 * (1001 + 2 * i), seconds + 10.0) for i in range(procs)])
        time.sleep(4.0)                                         # let the processes start
        done, secs, _ = f.test(ms, ks, stop_after=seconds, together=True)
        while not job.ready():                                  # keep the card busy until the processor's minute ends
            f.test(ms, ks, stop_after=3.0, together=True)
        got = job.get()
    card = batch / ((secs / done) * (2 * mc - 1.5))
    proc = sum(n / t for n, t in got)
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    alone = d["rate"][f"seven_{L}_{mc}_{batch}_5_128_sorted"]["tests_per_second"]
    good = card >= 0.95 * alone and proc >= 0.08 * alone
    record("ours_both", {"m": mc, "digits": len(str(number(mc, 12))), "processes": procs, "card_tests_per_second": card, "card_alone": alone,
                         "processor_tests_per_second": proc, "processor_adds": proc / alone, "62J": "PASS" if good else "FAIL"})
    print(f"62J  card {card:.2f} tests a second (alone {alone:.2f}); our own processor program on {procs} processes {proc:.2f}: "
          f"adds {100 * proc / alone:.1f}% -> {'PASS' if good else 'FAIL'}", flush=True)


SIZES = ((44100, 2048, 2756), (167936, 8192, 10496))            # exponent, length, limbs of the present program at that size


def verdict():
    """61C and 61D from the timings on file: the plain settings (5 stages a pass, 128 threads a block, 8,192 at once)."""
    d = json.load(open(PATH))
    rows, ok = [], True
    for mc, L, nl in SIZES:
        new = d["rate"][f"{L}_{mc}_8192"]
        old = max((r for key, r in d["present_same_day"].items() if r["limbs"] == nl), key=lambda r: r["tests_per_second"])
        est = d["prst_same_day"][str(mc)]
        up, against = new["tests_per_second"] / old["tests_per_second"], new["tests_per_second"] / est["best_tests_per_second"]
        band = "AHEAD" if against >= 1.2 else "LEVEL" if against >= 0.8 else "BEHIND"
        ok &= up >= 1.5
        rows.append({"m": mc, "digits": new["digits"], "new_tests_per_second": new["tests_per_second"], "present_tests_per_second": old["tests_per_second"],
                     "present_batch": old["batch"], "prst_tests_per_second": est["best_tests_per_second"], "new_over_present": up,
                     "present_over_prst": old["tests_per_second"] / est["best_tests_per_second"], "new_over_prst": against, "61D": band})
        print(f"61C  {new['digits']:,} digits: new {new['tests_per_second']:.3f}, present {old['tests_per_second']:.3f} tests a second -> {up:.2f} times", flush=True)
        print(f"61D  {new['digits']:,} digits: PRST {est['best_tests_per_second']:.3f} -> new / PRST {against:.2f}: {band} "
              f"(the present program: {rows[-1]['present_over_prst']:.2f})", flush=True)
    tune = {key: r["tests_per_second"] for key, r in d["rate"].items() if key.startswith("tune_")}
    record("verdict", {"rows": rows, "61C": "PASS" if ok else "FAIL", "tuning_trials_tests_per_second": tune})
    print("61C:", "PASS" if ok else "FAIL")


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = json.load(open(PATH))["verdict"]["rows"]
    INK, INK2, MUTED, GRID, AXIS, BLUE, NEUTRAL, LIGHT = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6", "#52514e", "#b9b7ae"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": "white",
                         "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
    fig, ax = plt.subplots(figsize=(7.6, 3.9))
    w = 0.26
    names = ("Our roof before (graphics card)", "Our roof now, squared like a spiral (graphics card)", "PRST on its own standard numbers (processor)")
    for i, r in enumerate(rows):
        base = r["prst_tests_per_second"]
        for j, (val, colour) in enumerate(((r["present_tests_per_second"], LIGHT), (r["new_tests_per_second"], BLUE), (base, NEUTRAL))):
            x = i + (j - 1) * w
            ax.bar(x, val / base, width=w - 0.02, color=colour, label=names[j] if i == 0 else None)
            ax.text(x, val / base + 0.02, f"{val:.2f} a second" if val < 10 else f"{val:.1f} a second", ha="center", va="bottom", fontsize=7.8, color=INK2)
    ax.axhline(1.0, color=AXIS, linewidth=0.8)
    ax.set_ylim(0, 1.45)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([f"{r['digits']:,} digits" for r in rows])
    ax.set_ylabel("Tests a second, PRST = 1")
    ax.set_title("The proven roof before and after round 51, against the established program on the same PC", fontsize=9.8)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", fontsize=8.0, ncol=1, bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_roof_slot.png")
    fig.savefig(out)
    print("wrote", out)


def sizes():
    """Where the roof stands against PRST at every size timed (rounds 51 and 52): figures on file, and a picture."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.load(open(PATH))
    r, pr = d["rate"], d["prst_same_day"]
    before = {16640: 22.2, 44100: d["present_same_day"]["2756_16384"]["tests_per_second"], 167936: d["present_same_day"]["10496_8192"]["tests_per_second"]}
    best = {16640: "seven_1024_16640_16384_5_128_sorted", 44100: "seven_2048_44100_8192_5_128_sorted", 167936: "seven_8192_167936_8192_5_128_sorted",
            326700: "seven_16384_326700_8192_5_128_sorted", 654400: "seven_32768_654400_8192_5_128_sorted"}
    rows = []
    for mc, key in best.items():
        est = pr[str(mc)]["best_tests_per_second"]
        rows.append({"m": mc, "digits": pr[str(mc)]["digits"], "prst_tests_per_second": est, "now_tests_per_second": r[key]["tests_per_second"],
                     "now_over_prst": r[key]["tests_per_second"] / est, "batch": r[key]["batch"],
                     "before_tests_per_second": before.get(mc), "before_over_prst": before[mc] / est if mc in before else None})
        print(f"sizes  {rows[-1]['digits']:,} digits: now {rows[-1]['now_tests_per_second']:.4g}, PRST {est:.4g} -> {rows[-1]['now_over_prst']:.2f}"
              + (f" (before round 51: {rows[-1]['before_over_prst']:.2f})" if mc in before else ""), flush=True)
    record("sizes", rows)
    INK, INK2, MUTED, GRID, AXIS, BLUE, LIGHT = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6", "#b9b7ae"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
                         "ytick.labelcolor": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.facecolor": "white",
                         "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
    fig, ax = plt.subplots(figsize=(7.8, 3.9))
    w = 0.36
    for i, row in enumerate(rows):
        if row["before_over_prst"] is not None:
            ax.bar(i - w / 2, row["before_over_prst"], width=w - 0.03, color=LIGHT, label="Our roof before round 51" if i == 0 else None)
            ax.text(i - w / 2, row["before_over_prst"] + 0.03, f"{row['before_over_prst']:.2f}", ha="center", va="bottom", fontsize=8.5, color=INK2)
        ax.bar(i + w / 2, row["now_over_prst"], width=w - 0.03, color=BLUE, label="Our roof now" if i == 0 else None)
        ax.text(i + w / 2, row["now_over_prst"] + 0.03, f"{row['now_over_prst']:.2f}", ha="center", va="bottom", fontsize=8.5, color=INK)
    ax.axhline(1.0, color=INK2, linewidth=1.0, label="The established program (PRST) = 1")
    ax.set_ylim(0, 1.75)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([f"{row['digits']:,}" for row in rows])
    ax.set_xlabel("Digits in the number tested")
    ax.set_ylabel("Tests a second, PRST = 1")
    ax.set_title("Our proven roof on the graphics card against the established program on the processor, same PC", fontsize=9.8)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=8.5)
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_roof_slot_sizes.png")
    fig.savefig(out)
    print("wrote", out)


def confirm(key):
    """61E: the primes of a hunt given to PRST (the established program), written as Proth numbers (2^m - k) * 2^m + 1."""
    import bench_established as be
    d = json.load(open(PATH))
    found = d[key]["primes"]
    exprs = [f"{(1 << p['m']) - p['k']}*2^{p['m']}+1" for p in found]
    wall, outs, n = be.run("prst", exprs, tag="roof_slot")
    proved, probable = be.count_primes("prst", outs[0])
    good = len(found) >= 1 and proved == len(found) and all(p["gmp_proth_base_3"] for p in found)
    d[key]["prst"] = {"numbers": n, "proved_prime": proved, "seconds": wall}
    d[key]["61E"] = "PASS" if good else "FAIL"
    record(key, d[key])
    print(f"61E  PRST: {proved} of {n} proved prime in {wall:.1f}s -> {d[key]['61E']}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest(merged=len(sys.argv) > 2 and sys.argv[2] in ("merged", "five_merged"), five=len(sys.argv) > 2 and sys.argv[2] in ("five", "five_merged"))
    elif cmd == "confirm":
        confirm(sys.argv[2])
    elif cmd == "sizes":
        sizes()
    elif cmd == "deep":                                         # deep L M [slices|wheel] [last power of ten]
        top = int(sys.argv[5]) if len(sys.argv) > 5 else 12
        deep(int(sys.argv[2]), int(sys.argv[3]), stops=tuple(10 ** e for e in range(10, top + 1)), maker=sys.argv[4] if len(sys.argv) > 4 else "slices")
    elif cmd == "room":
        room(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "together":
        together()
    elif cmd == "ours_both":
        ours_both()
    elif cmd == "verdict":
        verdict()
    elif cmd == "picture":
        picture()
    elif cmd == "present":
        present(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 8192)
    elif cmd == "prst":
        prst(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "rate":
        if len(sys.argv) > 6:                                   # tuning trials: rate L M BATCH RADIX TPB
            merged = len(sys.argv) > 7 and sys.argv[7] == "merged"
            rate(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), 60.0 if merged else 40.0, int(sys.argv[5]), int(sys.argv[6]),
                 key=("seven_" if merged else "tune_") + "_".join(sys.argv[2:7]), merged=merged)
        else:
            rate(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 8192)
    elif cmd == "hunt":
        hunt(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 8192,
             depth=int(float(sys.argv[6])) if len(sys.argv) > 6 else None)
