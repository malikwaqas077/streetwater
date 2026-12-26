/* Rain falling on a grid of ground heights, and the water running over it. Local inertial form of the shallow water equations
   (Bates, Horritt and Fewtrell 2010) with the smoothing of de Almeida and others (2012). Heights and depths in m, time in s. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define G 9.81f
#define DRY 0.001f

/* x^(1/3) within 0.1%, in a form that the compiler can do for eight cells at once */
static inline float root3(float x) {
    union { float f; int i; } u = {x};
    u.i = (int)((float)u.i * 0.33333333f) + 709921077;
    u.f = (2 * u.f + x / (u.f * u.f)) * 0.33333333f;
    return (2 * u.f + x / (u.f * u.f)) * 0.33333333f;
}
static inline float flow(float za, float zb, float ha, float hb, float na, float nb, float q0, float ql, float qr, float dt, float dx) {
    const float ea = za + ha, eb = zb + hb, top = ea > eb ? ea : eb, bed = za > zb ? za : zb, d0 = top - bed, d = d0 > DRY ? d0 : DRY;
    const float m = 0.5f * (na + nb), q = 0.8f * q0 + 0.1f * (ql + qr), d73 = d * d * root3(d);
    const float v = (q - G * d * dt * (eb - ea) / dx) / (1 + G * dt * m * m * fabsf(q0) / d73);
    return d0 > DRY ? v : 0;
}

/* z: ground. rough: Manning n. runoff: part of the rain that runs off. rain: mm/h for each step of rain_dt, times field (one factor for each cell).
   drain: mm/h taken by the sewers where runoff > 0.5. sink: 1 where water leaves (river, sea). Edges are open.
   high: deepest water. when[k]: first time the depth passed level[k], or -1. snaps: depth every snap_dt. balance: rain in, drained, left, still there (m3).
   Each time step is one sweep over the rows, so that the work stays in the processor's cache. One thread: run several storms side by side instead. */
int flood(int nx, int ny, float dx, const float *z, const float *rough, const float *runoff, const unsigned char *sink, const float *field,
          const float *rain, int n_rain, float rain_dt, float drain, float t_end, float *high, float *when, const float *level, int levels,
          float *snaps, float snap_dt, double *balance) {
    const size_t n = (size_t)nx * ny, w = (size_t)nx + 1;
    float *h = calloc(n, 4), *qx = calloc(w * ny, 4), *qy = calloc((size_t)nx * (ny + 1), 4);
    float *old = calloc(w, 4), *up0 = calloc(nx, 4), *up1 = calloc(nx, 4), *share = malloc(n * 4);
    if (!h || !qx || !qy || !old || !up0 || !up1 || !share) return -1;
    float t = 0, next = snap_dt, deepest = 0.05f;
    int steps = 0, snap = 0;
    double in = 0, gone = 0, out = 0;
    memset(high, 0, n * 4);
    for (size_t i = 0; i < n * levels; i++) when[i] = -1;
    while (t < t_end - 1e-3f) {
        float dt = 0.6f * dx / sqrtf(G * deepest);
        if (dt > 4) dt = 4;
        if (t + dt > next) dt = next - t;
        const int r = (int)(t / rain_dt);
        const float mm = r < n_rain ? rain[r] / 3.6e6f * dt : 0, take = drain / 3.6e6f * dt, r1 = dt / dx;
        t += dt; steps++; deepest = 0.05f;
        for (int x = 0; x < nx; x++) {                                              /* open south and north edges, as over a gentle slope */
            up0[x] = qy[x];
            qy[x] = h[x] > DRY ? -h[x] * cbrtf(h[x] * h[x]) * 0.1f / rough[x] : 0;
        }
        for (int y = 0; y <= ny + 1; y++) {
            if (y < ny) {                                                           /* 1. flow across the faces of row y, from the old depths */
                const float *za = z + (size_t)y * nx, *ha = h + (size_t)y * nx, *na = rough + (size_t)y * nx;
                float *q = qx + (size_t)y * w, *v = qy + (size_t)(y + 1) * nx, *sh = share + (size_t)y * nx;
                memcpy(old, q, w * 4);
#pragma omp simd
                for (int x = 1; x < nx; x++) q[x] = flow(za[x - 1], za[x], ha[x - 1], ha[x], na[x - 1], na[x], old[x], old[x - 1], old[x + 1], dt, dx);
                q[0] = ha[0] > DRY ? -ha[0] * cbrtf(ha[0] * ha[0]) * 0.1f / na[0] : 0;
                q[nx] = ha[nx - 1] > DRY ? ha[nx - 1] * cbrtf(ha[nx - 1] * ha[nx - 1]) * 0.1f / na[nx - 1] : 0;
                memcpy(up1, v, (size_t)nx * 4);
                if (y == ny - 1) for (int x = 0; x < nx; x++) v[x] = ha[x] > DRY ? ha[x] * cbrtf(ha[x] * ha[x]) * 0.1f / na[x] : 0;
                else {
                    const float *zb = za + nx, *hb = ha + nx, *nb = na + nx, *pl = y > 0 ? up0 : up1, *pr = y < ny - 2 ? v + nx : up1;
#pragma omp simd
                    for (int x = 0; x < nx; x++) v[x] = flow(za[x], zb[x], ha[x], hb[x], na[x], nb[x], up1[x], pl[x], pr[x], dt, dx);
                }
                float *swap = up0; up0 = up1; up1 = swap;
                const float *s = v - nx;                                            /* 2. never take more out of a cell than it has */
#pragma omp simd
                for (int x = 0; x < nx; x++) {
                    const float leave = ((q[x] < 0 ? -q[x] : 0) + (q[x + 1] > 0 ? q[x + 1] : 0) + (s[x] < 0 ? -s[x] : 0) + (v[x] > 0 ? v[x] : 0)) * r1;
                    sh[x] = leave > ha[x] ? ha[x] / leave : 1;
                }
#pragma omp simd
                for (int x = 1; x < nx; x++) q[x] *= q[x] > 0 ? sh[x - 1] : sh[x];
                q[0] *= sh[0]; q[nx] *= sh[nx - 1];
            }
            if (y <= ny) {                                                          /* the face between rows y-1 and y now has both shares */
                float *v = qy + (size_t)y * nx;
                const float *lo = share + (size_t)(y ? y - 1 : 0) * nx, *hi = share + (size_t)(y < ny ? y : ny - 1) * nx;
#pragma omp simd
                for (int x = 0; x < nx; x++) v[x] *= v[x] > 0 ? lo[x] : hi[x];
            }
            if (y >= 1 && y <= ny) {                                                /* 3. new depths of row y-1: nothing needs the old ones any more */
                const size_t o = (size_t)(y - 1) * nx;
                const float *q = qx + (size_t)(y - 1) * w, *s = qy + o, *u = s + nx, *f = field + o, *off = runoff + o;
                const unsigned char *river = sink + o;
                float *hh = h + o, *top = high + o, a = 0, b = 0, c = 0, d = deepest;
#pragma omp simd reduction(+ : a, b, c) reduction(max : d)
                for (int x = 0; x < nx; x++) {
                    const float fall = mm * f[x] * off[x];
                    float v = hh[x] + fall + r1 * (q[x] - q[x + 1] + s[x] - u[x]);
                    const float sunk = river[x] ? v : 0;
                    v -= sunk;
                    const float has = v > 0 ? v : 0, g = off[x] > 0.5f ? (has < take ? has : take) : 0;
                    v = has - g;
                    a += fall; b += g; c += sunk;
                    hh[x] = v;
                    top[x] = v > top[x] ? v : top[x];
                    d = v > d ? v : d;
                }
                deepest = d; in += a; gone += b; out += c + (q[nx] - q[0]) * r1;
                for (int l = 0; l < levels; l++) {
                    float *at = when + n * l + o, lim = level[l];
#pragma omp simd
                    for (int x = 0; x < nx; x++) at[x] = (hh[x] >= lim) & (at[x] < 0) ? t : at[x];
                }
            }
        }
        double edge = 0;
        for (int x = 0; x < nx; x++) edge += qy[(size_t)ny * nx + x] - qy[x];
        out += edge * r1;
        if (t >= next - 1e-3f) { if (snaps) memcpy(snaps + n * snap, h, n * 4); snap++; next = snap_dt * (snap + 1); }
    }
    double left = 0;
    for (size_t i = 0; i < n; i++) left += h[i];
    const double a = (double)dx * dx;
    balance[0] = in * a; balance[1] = gone * a; balance[2] = out * a; balance[3] = left * a;
    free(h); free(qx); free(qy); free(old); free(up0); free(up1); free(share);
    return steps;
}
