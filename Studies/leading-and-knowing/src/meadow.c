#include "meadow.h"
#include "reader.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define W 100
#define FAR 12.0f
enum { Walk, Run, TStand, TWater, TSpots, TGlow, TBody, ABody, Take, Drop, Eat, Drink, Use, Rest, Sleep, Talk, Press, Follow };
enum { F_STAMINA, F_WEIGHT, F_TENSION, F_ACHE, F_GLOW, F_HUNGER, F_THIRST, F_CHILL, F_DAMP, F_SLOW, F_DRIFT, NFELT };
enum { NG = 15 }; static const int SZ[NG] = {4, 12, 48, 8, 8, 4, 12, 5, 6, 2, 4, 2, 1, 1, 6};     /* body touch eye litter ground scene ear air skin light taste belly mouth lamp voice */
static const int DX[8] = {0, 1, 1, 1, 0, -1, -1, -1}, DY[8] = {-1, -1, 0, 1, 1, 1, 0, -1};
/* --- chance ---------------------------------------------------------------------------------------------------- */
typedef struct { unsigned long long s[2]; } Rng;
static unsigned long long smix(unsigned long long *x) { unsigned long long z = (*x += 0x9E3779B97F4A7C15ULL); z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL; return z ^ (z >> 31); }
static void rseed(Rng *r, unsigned long long x) { r->s[0] = smix(&x); r->s[1] = smix(&x); }
static inline unsigned long long rnext(Rng *r) { unsigned long long a = r->s[0], b = r->s[1], o = a + b; b ^= a; r->s[0] = ((a << 24) | (a >> 40)) ^ b ^ (b << 16); r->s[1] = (b << 37) | (b >> 27); return o; }
static inline float uf(Rng *r) { return (float)((rnext(r) >> 40) * (1.0 / 16777216.0)); }
static inline int ri(Rng *r, int n) { return (int)((rnext(r) >> 33) % (unsigned)n); }
static float NT[65536]; static int NT_ready = 0;
static void nt(void) { if (NT_ready) return; Rng r; rseed(&r, 20261227); for (int i = 0; i < 65536; i += 2) { double u = ((rnext(&r) >> 11) + 1) * (1.0 / 9007199254740993.0), v = (rnext(&r) >> 11) * (1.0 / 9007199254740992.0), m = sqrt(-2 * log(u)); NT[i] = (float)(m * cos(6.283185307179586 * v)); NT[i + 1] = (float)(m * sin(6.283185307179586 * v)); } NT_ready = 1; }
static inline float nf(Rng *r) { return NT[rnext(r) >> 48]; }
static inline unsigned hsh(unsigned x, unsigned y, unsigned z) { unsigned h = x * 374761393u + y * 668265263u + z * 2246822519u; h = (h ^ (h >> 13)) * 1274126177u; return h ^ (h >> 16); }
/* --- the meadow ------------------------------------------------------------------------------------------------ */
enum { C_WATER = 1, C_TREE = 2, C_ROCK = 4, C_APPLE = 8, C_LOOSE = 16, C_BODY = 32 };
typedef struct { unsigned char water[W][W], tree[W][W], rock[W][W], fruit[W][W], apple[W][W], code[W][W]; short rot[W][W]; signed char who[W][W]; } Map;
static int NOFF, NQ[3][8][4]; static struct { signed char dx, dy; unsigned char sec; float d; } OFF[400];   /* NQ: cells in each quarter of the view, by its reach and the way faced */
static void offs(void) { if (NOFF) return; int n = 0; for (int r2 = 1; r2 <= 64; r2++) for (int y = -8; y <= 8; y++) for (int x = -8; x <= 8; x++) if (x * x + y * y == r2) { OFF[n].dx = x; OFF[n].dy = y; OFF[n].d = sqrtf(r2); double a = atan2(x, -y) / 0.7853981633974483; OFF[n].sec = ((int)lround(a) + 8) & 7; n++; } for (int v = 0; v < 3; v++) for (int f = 0; f < 8; f++) for (int i = 0; i < n; i++) if (OFF[i].d <= (v == 0 ? 2.f : v == 1 ? 6.5f : 8.f)) NQ[v][f][((((OFF[i].sec - f) & 7) + 1) & 7) >> 1]++; NOFF = n; }
static int F0 = 0, FW = W;                     /* the square the bodies live in */
static int inb(int x, int y) { return x >= F0 && y >= F0 && x < F0 + FW && y < F0 + FW; }
static void build(Map *m, const Params *p, Rng *r) {
    memset(m, 0, sizeof *m); memset(m->who, -1, sizeof m->who);
    for (int i = 0; i < p->water_springs; i++) m->water[F0 + ri(r, FW)][F0 + ri(r, FW)] = 1;
    for (int i = 0; i < p->water_ponds; i++) { int cx = F0 + ri(r, FW), cy = F0 + ri(r, FW); float R = 1.2f + 1.8f * uf(r); for (int y = -3; y <= 3; y++) for (int x = -3; x <= 3; x++) if (x * x + y * y <= R * R && inb(cx + x, cy + y)) m->water[cy + y][cx + x] = 1; }
    for (int i = 0; i < p->rocks; i++) { int x = F0 + ri(r, FW), y = F0 + ri(r, FW); if (!m->water[y][x]) m->rock[y][x] = 1; }
    for (int i = 0; i < p->fruit_trees; i++) { int x = F0 + ri(r, FW), y = F0 + ri(r, FW); if (!m->water[y][x] && !m->rock[y][x]) { m->tree[y][x] = 1; m->fruit[y][x] = 1 + ri(r, 3); } }
    for (int y = 0; y < W; y++) for (int x = 0; x < W; x++) m->code[y][x] = (m->water[y][x] ? C_WATER : 0) | (m->tree[y][x] ? C_TREE : 0) | (m->rock[y][x] ? C_ROCK : 0);
}
static inline int solid(const Map *m, int x, int y) { return m->code[y][x] & (C_WATER | C_TREE | C_ROCK); }
/* what lies about, unrelated to any need: other things every 2000 ticks */
static void litter(Map *m, long tick) { for (int y = 0; y < W; y++) for (int x = 0; x < W; x++) { unsigned char c = m->code[y][x] & ~C_LOOSE; if (hsh(x, y, (unsigned)(tick / 2000) + 99) % 25 == 0) c |= C_LOOSE; m->code[y][x] = c; } }
static inline void apple(Map *m, int x, int y, int on) { m->apple[y][x] = on; m->rot[y][x] = 0; if (on) m->code[y][x] |= C_APPLE; else m->code[y][x] &= ~C_APPLE; }
static inline void stand(Map *m, int x, int y, int who) { m->who[y][x] = who; if (who >= 0) m->code[y][x] |= C_BODY; else m->code[y][x] &= ~C_BODY; }
/* --- a body and its hands -------------------------------------------------------------------------------------- */
typedef struct {
    int x, y, face, hold; double stomach, reserve, hydration, mouth, wet, core, v[NFELT], slow_z; float moved, turned, bump, swallowed; int last_act; float said;
    double stretch, loud; int growl; int taste_ago; float taste[3];
    double odry; int oleft, osince, ngap, gaps[200], gi; double was;
    int lamp, lamp_left, lamp_t; 
    float vx, vy; int vleft, vsyl, vtrue, syl[4], bellt, ansd, nearwait; long folt;        /* the voice that is kept; the body's own four syllables; the keeper on his way */
    /* the mind */
    int nd, nh; double nsn[ND], nsm[ND], nsv[ND]; double fn, fmu[NFELT], fm2[NFELT]; float zs[4][ND]; int nz; double cn, cmu[NG], cm2[NG];
    float *Wm, *V, *E; float x0[ND]; float G[ND], EG[ND];      /* G: the ground, what is to come whatever is done */ double d0; int k0, has0, hastrace; double rn, rmu, rm2; float pool[500]; int npool;
    int npend; struct { long due, at; int k; float x[ND]; float sb[ND]; } pend[8];
    int wait, aiming, asleep, fed, gulp; Rng r;
    /* for the observer */
    float *rec; int *rkey; float *rfelt; int nrec; Reader *belly, *lips, *hands[2]; double did[2][3]; long nthirst, nr[4], n4[4]; double since; int waits[4096], nwait, inwait, waitc; int lampwas;
} Body;
static float looks(float d) { return d >= FAR ? 0.f : 1.f / (d > .7f ? d : .7f); }
static int can_drink(const Body *b) { return b->hydration <= 90 || b->mouth >= .25; }
static int has_room(const Body *b) { return b->stomach + .35 <= 1.15; }
typedef struct { int water, food; float nearw; int seenw; int stand, spots, body; float ds, dw, dp, db; int cs, cw, cp, cb; } See;   /* c*: compass sector of the nearest */

static void sense(const Params *p, Map *m, Body *B, int i, long tick, float light, float rain, float sun, float warm, float wind, int wdir, float *s, See *k, float *startle) {
    Body *b = &B[i]; Rng *r = &b->r; float *q = s; memset(k, 0, sizeof *k); k->ds = k->dw = k->dp = k->db = 99; k->nearw = 99;
    *q++ = b->moved; *q++ = b->turned; *q++ = b->hold > 0; *q++ = b->hold == 1 ? .3f : b->hold == 2 ? .8f : 0;
    /* touch */
    (void)tick; unsigned g = hsh(b->x / 3, b->y / 3, 7); float moist = .3f + .4f * ((g >> 20) & 15) / 15.f + .4f * rain; int nst = 0, loose = 0, fr = 0; float hard = 0, wettest = moist, softest = .6f;
    for (int c = 0; c < 5; c++) { int x = b->x + (c == 1) - (c == 3), y = b->y + (c == 2) - (c == 4); if (!inb(x, y)) continue; int cc = m->code[y][x]; if (cc & C_WATER) { wettest = 1; softest = 1; k->water = 1; } if (cc & (C_TREE | C_ROCK)) { nst++; hard = fmaxf(hard, cc & C_ROCK ? .8f : .5f); } if (cc & C_TREE && m->fruit[y][x]) { fr += m->fruit[y][x]; k->food = 1; } if (cc & C_APPLE) { loose++; k->food = 1; } if (cc & C_LOOSE) loose++; }
    if (b->hold == 1) k->food = 1;
    float tq[12] = {.2f + .3f * (g & 7) / 7.f, .6f, .1f * ((g >> 4) & 7), moist, warm / 10, nst, hard, loose, b->bump, wettest, softest, fr};
    if (!p->water_senses) tq[9] = tq[10] = tq[11] = 0;
    memcpy(q, tq, sizeof tq); q += 12;
    /* the eye */
    float ed[8], ew[8], eh[8], el[8], et[8], es[8], lc[4] = {0}, ln[4]; int gw_[4] = {0}; for (int a = 0; a < 8; a++) { ed[a] = ew[a] = FAR; eh[a] = el[a] = et[a] = es[a] = 0; } for (int a = 0; a < 4; a++) ln[a] = FAR;
    float R = light < .2f ? 2.f : rain > 0 ? 6.5f : 8.f; int nb = 0; float bf = 0, br = 0;
    for (int o = 0; o < NOFF && OFF[o].d <= R; o++) { int x = b->x + OFF[o].dx, y = b->y + OFF[o].dy; if (!inb(x, y)) continue; float d = OFF[o].d; int cc = m->code[y][x]; if (!cc) continue; int cs = OFF[o].sec, a = (cs - b->face) & 7, Q = ((a + 1) & 7) >> 1;
        if (cc & C_WATER) { gw_[Q]++; if (ew[a] >= FAR) ew[a] = d; if (d < k->dw) { k->dw = d; k->cw = cs; } if (d < k->nearw) k->nearw = d; continue; }
        if (cc & (C_TREE | C_ROCK)) { int tr = cc & C_TREE, sp = tr ? m->fruit[y][x] : 0; float hh = tr ? 3 : 1, lg = (tr ? .35f : .55f) * light, wm = tr ? .05f : .1f;
            if (ed[a] >= FAR) { ed[a] = fminf(FAR, fmaxf(.3f, d * (1 + .08f * nf(r)))); eh[a] = hh / fmaxf(d, .5f); el[a] = lg + .02f * nf(r); et[a] = wm + .02f * nf(r); es[a] = sp; }
            if (d > 1.5f && d < k->ds) { k->ds = d; k->cs = cs; k->stand = 1; } if (sp && d < k->dp) { k->dp = d; k->cp = cs; k->spots = 1; } }
        if (cc & (C_APPLE | C_LOOSE)) { lc[Q]++; if (ln[Q] >= FAR) ln[Q] = d; }
        if (cc & C_BODY) { nb++; if (d < k->db) { k->db = d; k->cb = cs; k->body = 1; double an = ((cs - b->face) & 7) * 0.7853981633974483; bf = (float)cos(an); br = (float)sin(an); } } }
    k->seenw = k->dw < 99;
    for (int a = 0; a < 8; a++) { *q++ = looks(ed[a]); *q++ = eh[a]; *q++ = el[a]; *q++ = et[a]; *q++ = es[a]; *q++ = looks(ew[a]); }
    for (int a = 0; a < 4; a++) { *q++ = lc[a]; *q++ = looks(ln[a]); }
    for (int a = 0; a < 4; a++) { *q++ = .5f * light; *q++ = .4f * gw_[a] / NQ[R < 3 ? 0 : R < 7 ? 1 : 2][b->face][a] - .1f; }
    *q++ = nb; *q++ = k->body ? looks(k->db) : 0; *q++ = bf; *q++ = br;
    /* the ear */
    static const float LOUD[MH] = {.25f, .6f, .25f, .25f, .25f, 0, .25f, .25f, .15f, .1f, .12f, .15f, .5f, .05f, 0, .55f, .1f, .25f}, PITCH[MH] = {.2f, .3f, .2f, .2f, .2f, 0, .2f, .2f, .5f, .5f, .55f, .45f, .65f, .1f, 0, .7f, .9f, .2f};
    float loud = 0, sf = 0, sr = 0, pb[4] = {0}, gr[4] = {0}, st = 0; int ns = 0;
    for (int j = 0; j < p->bodies; j++) { int a = B[j].last_act; if (a < 0 || LOUD[a] == 0) continue; const int call = p->voice && a == Talk; if (call && p->deaf && j != i) continue; const float ld = call ? (float)p->voice_loud : LOUD[a]; float dx = B[j].x - b->x, dy = B[j].y - b->y, d = sqrtf(dx * dx + dy * dy), rg = 2 + 10 * ld, lv = ld * (1 - d / (1.7f * rg)); if (lv <= 0) continue; ns++; loud += lv; if (j != i) { if (!call) st += lv; if (d > 0) { double an = atan2(dx, -dy) - b->face * 0.7853981633974483; sf += lv * (float)cos(an); sr += lv * (float)sin(an); } } float pt = a == Talk ? B[j].said : PITCH[a]; int bi = (int)(pt * 4); pb[bi > 3 ? 3 : bi] += lv; if (a == Talk) gr[(int)(B[j].said * 16) & 3] += lv; }
    *startle = st; *q++ = log1pf(4 * loud); *q++ = ns; *q++ = sf / (loud + 1e-6f); *q++ = sr / (loud + 1e-6f); for (int a = 0; a < 4; a++) *q++ = pb[a]; for (int a = 0; a < 4; a++) *q++ = gr[a];
    double wa = (wdir - b->face) * 0.7853981633974483; *q++ = rain; *q++ = wind; *q++ = wind * (float)cos(wa); *q++ = wind * (float)sin(wa); *q++ = sun > 0;
    *q++ = warm / 10 + .03f * nf(r); *q++ = (float)b->wet + .02f * nf(r); *q++ = rain; *q++ = 0; *q++ = sun; *q++ = wind;
    *q++ = light * expf(.03f * nf(r)); *q++ = R;
    float fd = expf(-b->taste_ago / 30.f); *q++ = b->taste[0] * fd; *q++ = b->taste[1] * fd; *q++ = b->taste[2] * fd; *q++ = (b->taste[0] + b->taste[1] + b->taste[2] > 0) * fd;
    /* belly, as in elemer_island: growls, and the stretch of what was swallowed */
    b->stretch = fmin(b->stretch * .997 + 3.0 * b->swallowed, 1.5); double h = b->v[F_HUNGER]; if (b->growl <= 0 && uf(r) < .025 * pow(h, 2.6)) { b->growl = 4 + ri(r, 5); b->loud = fmin(1, fmax(.2, .3 + .7 * h + .1 * nf(r))); }
    float gw = 0; if (b->growl > 0) { b->growl--; gw = (float)b->loud * (.8f + .2f * uf(r)); } *q++ = gw; *q++ = (float)b->stretch + .02f * nf(r);
    if (p->mouth_sensed) *q++ = 0;                /* filled by the caller */
}
static int step_to(const Params *p, Map *m, Body *b, int i, int cs) {          /* one cell; 1 if it went */
    int x = b->x + DX[cs], y = b->y + DY[cs]; if (!inb(x, y) || solid(m, x, y) || m->who[y][x] >= 0) return 0; stand(m, b->x, b->y, -1); b->x = x; b->y = y; stand(m, x, y, i);
    int t = ((cs - b->face) & 7); b->turned = fabsf((float)(((t + 4) & 7) - 4)) / 4.f; b->face = cs; return 1;
}
static int aim(const Map *m, const Body *b, const See *k, int a) {            /* compass way of the next step; -1 nothing seen, -2 here */
    int cs; float d; if (a == Follow) { if (b->vleft <= 0) return -1; float dx = b->vx - b->x, dy = b->vy - b->y; if (dx * dx + dy * dy <= 2.25f) return -2; return ((int)lround(atan2(dx, -dy) / 0.7853981633974483) + 8) & 7; }
    if (a == TWater) { if (!k->seenw) return -1; cs = k->cw; d = k->dw; } else if (a == TSpots) { if (!k->spots) return -1; cs = k->cp; d = k->dp; } else if (a == TStand) { if (!k->stand) return -1; cs = k->cs; d = k->ds; }
    else if (a == TGlow) return -1; else { if (!k->body) return -1; cs = k->cb; d = k->db; } if (a == ABody) return (cs + 4) & 7;
    if ((a == TWater || a == TSpots) && d > 1.2f && d <= 1.5f) { int c1 = (cs + 1) & 7, c2 = (cs + 7) & 7; int x = b->x + DX[c1], y = b->y + DY[c1]; return (inb(x, y) && !solid(m, x, y)) ? c1 : c2; }
    if (d <= 1.5f) return -2; return cs;
}
static double med(int *a, int n) { if (!n) return -1; for (int g = n / 2; g; g /= 2) for (int i = g; i < n; i++) { int v = a[i], j = i; for (; j >= g && a[j - g] > v; j -= g) a[j] = a[j - g]; a[j] = v; } return n & 1 ? a[n / 2] : .5 * (a[n / 2 - 1] + a[n / 2]); }
static int cmpf(const void *a, const void *b) { float x = *(const float *)a, y = *(const float *)b; return (x > y) - (x < y); }
static float WORTH[3000][MH]; static double SPAN[ND][2]; static int SPAN_ok[ND];     /* what each hand was worth at each remembered choice; a feeling's own low and high */
static inline float fexp(float x) { x *= 1.44269504f; x = x < -126.f ? -126.f : x; float f = floorf(x), r = x - f; union { int i; float f; } u; u.i = ((int)f + 127) << 23; return u.f * (1.f + r * (.693147181f + r * (.240226507f + r * (.0555041087f + r * (.00961812911f + r * (.00133335581f + r * .000154035304f)))))); }
static int cmpf(const void *a, const void *b);
static void span(Body *b, int col, double *lo, double *hi) { int n = b->nrec, nd = b->nd; if (!SPAN_ok[col]) { static float v[3000]; for (int i = 0; i < n; i++) v[i] = b->rec[(size_t)i * nd + col]; qsort(v, n, sizeof(float), cmpf); SPAN[col][0] = v[(int)(.1 * (n - 1))]; SPAN[col][1] = v[(int)(.9 * (n - 1))]; SPAN_ok[col] = 1; } *lo = SPAN[col][0]; *hi = SPAN[col][1]; }
static void worths(const Params *p, Body *b) { memset(SPAN_ok, 0, sizeof SPAN_ok); int nd = b->nd; for (int h = 0; h < b->nh; h++) { float e[ND]; for (int j = 0; j < nd; j++) e[j] = b->Wm[h * nd + j] + (float)p->relief_weight * b->V[h * nd + j]; for (int i = 0; i < b->nrec; i++) { const float *x = b->rec + (size_t)i * nd; float q = 0; for (int j = 0; j < nd; j++) q += e[j] * x[j]; WORTH[i][h] = q; } } }
static inline double press(double x, double q) { return x <= 0 ? 0 : q == 2 ? x * x : pow(x, q); }
/* the swap test, as audit.swap: only one felt number is set to the body's own 10th and 90th percentile, the rest stays */
static int chance(const Params *p, Body *b, int col, int echo, int hand, int place, double out[2]) {
    int n = b->nrec, nd = b->nd, m = 0; double lo, hi; span(b, col, &lo, &hi);
    double g = 0; if (echo >= 0) { double sx = 0, sy = 0, sxx = 0, sxy = 0; for (int i = 0; i < n; i++) { double a = b->rec[(size_t)i * nd + col], e = b->rec[(size_t)i * nd + echo]; sx += a; sy += e; sxx += a * a; sxy += a * e; } g = (sxy - sx * sy / n) / (sxx - sx * sx / n + 1e-12); }
    out[0] = out[1] = 0; const int H = b->nh; const float it = (float)(1 / p->temp); float slope[MH]; for (int h = 0; h < H; h++) { slope[h] = b->Wm[h * nd + col] + (float)p->relief_weight * b->V[h * nd + col]; if (echo >= 0) slope[h] += (float)g * (b->Wm[h * nd + echo] + (float)p->relief_weight * b->V[h * nd + echo]); }
    for (int i = 0; i < n; i++) { if (place == 1 ? !(b->rkey[i] & 1 && b->rkey[i] & 2) : place == 2 ? !(b->rkey[i] & 4 && b->rkey[i] & 8) : place == 3 ? !(!(b->rkey[i] & 4) && b->rkey[i] & 16) : place == 4 ? !(b->rkey[i] & 32) : place == 5 ? !(b->rkey[i] & 64) : place == 6 ? !(b->rkey[i] & 128) : place == 7 ? !(b->rkey[i] & 4) : 0) continue; m++; const float *x = b->rec + (size_t)i * nd; const float *e0 = WORTH[i];
        for (int q = 0; q < 2; q++) { float d = (float)((q ? hi : lo) - x[col]), s = 0, e[MH], w[MH], mx = -1e9f; for (int h = 0; h < H; h++) { e[h] = e0[h] + d * slope[h]; if (!(b->rkey[i] >> (8 + h) & 1)) e[h] = -1e8f; mx = e[h] > mx ? e[h] : mx; } for (int h = 0; h < H; h++) { w[h] = e[h] > -1e7f ? fexp((e[h] - mx) * it) : 0; s += w[h]; } out[q] += w[hand] / s; } }
    if (m) { out[0] /= m; out[1] /= m; } return m;
}
/* two needs at once: the chance of a hand with need 1 low or high (first index) and need 2 low or high */
static void trade(const Params *p, Body *b, int c1, int c2, int hand, int place, double out[4]) {
    int n = b->nrec, nd = b->nd, m = 0; double lo1, hi1, lo2, hi2; span(b, c1, &lo1, &hi1); span(b, c2, &lo2, &hi2); const int H = b->nh; const float it = (float)(1 / p->temp); float s1[MH], s2[MH]; memset(out, 0, 4 * sizeof(double));
    for (int h = 0; h < H; h++) { s1[h] = b->Wm[h * nd + c1] + (float)p->relief_weight * b->V[h * nd + c1]; s2[h] = b->Wm[h * nd + c2] + (float)p->relief_weight * b->V[h * nd + c2]; }
    for (int i = 0; i < n; i++) { if (place == 1 ? !(b->rkey[i] & 1 && b->rkey[i] & 2) : !(!(b->rkey[i] & 4) && b->rkey[i] & 16)) continue; m++; const float *x = b->rec + (size_t)i * nd, *e0 = WORTH[i];
        for (int q = 0; q < 4; q++) { float d1 = (float)((q & 2 ? hi1 : lo1) - x[c1]), d2 = (float)((q & 1 ? hi2 : lo2) - x[c2]), e[MH], mx = -1e9f, s = 0, wh = 0; for (int h = 0; h < H; h++) { e[h] = e0[h] + d1 * s1[h] + d2 * s2[h]; if (!(b->rkey[i] >> (8 + h) & 1)) e[h] = -1e8f; mx = e[h] > mx ? e[h] : mx; } for (int h = 0; h < H; h++) { float w = e[h] > -1e7f ? fexp((e[h] - mx) * it) : 0; s += w; if (h == hand) wh = w; } out[q] += wh / s; } }
    if (m) for (int q = 0; q < 4; q++) out[q] /= m;
}
static double says(Body *b, const float *M, int col, int echo, int hand, double *felt, double *ech) {
    int n = b->nrec, nd = b->nd; double lo, hi; span(b, col, &lo, &hi); double w = hi - lo;
    double g = 0; if (echo >= 0) { double sx = 0, sy = 0, sxx = 0, sxy = 0; for (int i = 0; i < n; i++) { double a = b->rec[(size_t)i * nd + col], e = b->rec[(size_t)i * nd + echo]; sx += a; sy += e; sxx += a * a; sxy += a * e; } g = (sxy - sx * sy / n) / (sxx - sx * sx / n + 1e-12); }
    double a = 0, c = 0; int H = b->nh; for (int h = 0; h < H; h++) { a += M[h * nd + col]; if (echo >= 0) c += M[h * nd + echo]; } double f = w * (M[hand * nd + col] - a / H), e = echo >= 0 ? w * g * (M[hand * nd + echo] - c / H) : 0; if (felt) *felt = f; if (ech) *ech = e; return f + e;
}
static float r2(Body *b, int c1, int c2) { int n = b->nrec, nd = b->nd; double x = 0, y = 0, xx = 0, yy = 0, xy = 0; for (int i = 0; i < n; i++) { double a = b->rec[(size_t)i * nd + c1], c = b->rec[(size_t)i * nd + c2]; x += a; y += c; xx += a * a; yy += c * c; xy += a * c; } double cv = xy / n - x / n * y / n, vx = xx / n - x / n * x / n, vy = yy / n - y / n * y / n; return vx * vy > 0 ? (float)(cv * cv / (vx * vy)) : 0; }

/* for the tests: what one body chose from, and what its teachers were told, so that the learning can be checked against ELEMER's own code */
static struct { int body; long max, n, ns; float *X, *Wm, *V; int *A, *K; double *D, *signal, *F; } DBG = {-1};
void meadow_debug(int body, long max, float *X, int *A, double *D, double *signal, float *Wm, float *V) { DBG.body = body; DBG.max = max; DBG.n = DBG.ns = 0; DBG.X = X; DBG.A = A; DBG.D = D; DBG.signal = signal; DBG.Wm = Wm; DBG.V = V; }
long meadow_debug_n(void) { return DBG.n; }
static float *DBG_G; void meadow_debug_ground(float *G) { DBG_G = G; }
void meadow_debug_felt(double *F) { DBG.F = F; }     /* thirst as it is felt, at every choice, as it stands (not against its usual) */
void meadow_debug_places(int *K) { DBG.K = K; }      /* and what was open to it: 1 food in reach, 2 room for it, 4 water in reach, 8 room for it, 16 water in sight, 32 another body in sight, 64 a lit lamp */

int meadow_run(const Params *p, Stats *out, float *log) {
    nt(); offs(); FW = p->field > 0 && p->field < W ? p->field : W; F0 = (W - FW) / 2; int NB = p->bodies; const float vreach = 1.7f * (2 + 10 * (float)p->voice_loud); int voices = p->voice; for (int i = 0; i < NB; i++) voices |= p->answer[i]; Rng wr; rseed(&wr, p->seed * 7919 + 17); Map *m = malloc(sizeof(Map)); build(m, p, &wr); Body *B = calloc(NB, sizeof(Body)); memset(out, 0, sizeof(Stats) * NB * p->sessions);
    int lampdim = 0; for (int i = 0; i < NB; i++) lampdim |= p->lamp[i] > 0;
    const int ov = 115 + (p->mouth_sensed ? 1 : 0) + (lampdim ? 1 : 0), nv = p->voice ? SZ[14] : 0; int ns = ov + nv + (p->known ? 1 : 0) + (p->plain ? 1 : 0), nd = NFELT + ns + 1, ngr = 12 + (p->mouth_sensed ? 1 : 0) + (lampdim ? 1 : 0) + (p->voice ? 1 : 0); int gs[NG], ge[NG]; { int o = 0, g = 0; for (int i = 0; i < NG; i++) { if (i == 12 && !p->mouth_sensed) continue; if (i == 13 && !lampdim) continue; if (i == 14 && !p->voice) continue; gs[g] = o; o += SZ[i]; ge[g++] = o; } }
    int cmouth = p->mouth_sensed ? NFELT + 115 : -1, clamp = lampdim ? NFELT + 115 + (p->mouth_sensed ? 1 : 0) : -1, cknown = p->known ? NFELT + ns - 1 - (p->plain ? 1 : 0) : -1;
    for (int i = 0; i < NB; i++) { Body *b = &B[i]; rseed(&b->r, p->mind_seed * 1000003ULL + i * 7907ULL + 1); do { b->x = 40 + ri(&wr, 20); b->y = 40 + ri(&wr, 20); } while (solid(m, b->x, b->y) || m->who[b->y][b->x] >= 0); stand(m, b->x, b->y, i);
        b->stomach = .6; b->reserve = .5; b->hydration = 100; b->core = 15; b->last_act = -1; b->aiming = -1; b->nd = nd; b->nh = p->voice ? 18 : lampdim ? 17 : 16; b->folt = -999; for (int q = 0; q < 4; q++) b->syl[q] = q; if (p->voice && !p->common) for (int q = 3; q > 0; q--) { int w = ri(&b->r, q + 1), z = b->syl[q]; b->syl[q] = b->syl[w]; b->syl[w] = z; } if (p->bell_every) b->bellt = 1 + ri(&b->r, p->bell_every); b->Wm = calloc((size_t)b->nh * nd, 4); b->V = calloc((size_t)b->nh * nd, 4); b->E = calloc((size_t)b->nh * nd, 4); b->rec = malloc((size_t)3000 * nd * 4); b->rkey = malloc(3000 * sizeof(int)); b->rfelt = malloc(3000 * 4); b->taste_ago = 9999; b->v[F_STAMINA] = .85; b->wait = 3;
        if (p->deeds) for (int q = 0; q < 2; q++) b->hands[q] = rd_new(3, 4, 10, 3);
        if (p->read_belly) b->belly = rd_new(2, 4, 10, 3 * sqrt(2 / 3.)); if (p->read_mouth && p->mouth_sensed) b->lips = rd_new(1, 4, 10, 3 * sqrt(1 / 3.)); }
    float rain = 0, sun = 1, wind = .3f; int wleft = 100, kind = 0, wdir = 0; long T = (long)p->sessions * p->session_len; static const float LGT[4] = {1, .78f, .6f, .45f}, SUN[4] = {1, .35f, .1f, 0};
    double needs[MB] = {0}; int drank[MB] = {0};
    for (long t = 0; t < T; t++) {
        int s = (int)(t / p->session_len), tod = (int)((t + 150) % p->day);
        /* sky */
        if (--wleft <= 0) { float u = uf(&wr); kind = u < .5f ? 0 : u < .78f ? 1 : u < .95f ? 2 : 3; wleft = 120 + ri(&wr, 200); wdir = ri(&wr, 8); } wind = fminf(1, fmaxf(.05f, wind + (uf(&wr) - .5f) * .18f));
        double ph = (tod - 312) / (double)p->day * 6.283185307179586; float dl = (float)fmin(1, fmax(0, .5 + .75 * cos(ph))); float light = fmaxf(.05f, dl) * LGT[kind]; rain = kind >= 2 ? (float)(.7 * p->other_noise) : 0; sun = dl * SUN[kind]; float warm = 14 + 12 * (float)cos(ph) + 4 * sun - (kind >= 2 ? 3 : 0) - 2 * wind;
        int night = p->night_from < p->night_to ? (tod >= p->night_from && tod < p->night_to) : (tod >= p->night_from || tod < p->night_to);
        if ((t & 15) == 0) for (int c = 0; c < W * W / 60; c++) { int x = ri(&wr, W), y = ri(&wr, W); if (m->tree[y][x]) { if (m->fruit[y][x] < 3 && uf(&wr) < .9f) m->fruit[y][x]++; else if (m->fruit[y][x] && uf(&wr) < .5f) { int d = 2 * ri(&wr, 4), xx = x + DX[d], yy = y + DY[d]; if (inb(xx, yy) && !solid(m, xx, yy) && !m->apple[yy][xx]) { apple(m, xx, yy, 1); m->fruit[y][x]--; } } } if (m->apple[y][x] && ++m->rot[y][x] > 2) apple(m, x, y, 0); }
        if (t % 2000 == 0) litter(m, t);
        int turn = (int)(t % NB);
        for (int ii = 0; ii < NB; ii++) { int i = (ii + turn) % NB; Body *b = &B[i]; Stats *S = &out[i * p->sessions + s]; Rng *r = &b->r;
            /* the body */
            double dg = fmin(b->stomach, 1 / 1200.); b->stomach -= dg; b->reserve = fmin(1, fmax(0, b->reserve + .5 * dg - 1 / 9000.)); b->hydration = fmax(0, b->hydration - .035); b->mouth = fmin(1, b->mouth + 1 / 300.);
            b->wet = fmin(1, fmax(0, b->wet + .012 * rain - (.003 + .006 * sun + (rain == 0 ? .007 : 0)))); b->taste_ago++;
            const int held = s < p->lesson_to, still = s >= p->test_from, silent = s >= p->silent_from && s < p->silent_to;
            if (held && !night) { if (--b->fed <= 0) { b->mouth = 0; b->hydration = fmin(100, b->hydration + 40); b->fed = 60 + ri(r, 361); } if (b->stomach < .5) { b->stomach += .35; b->hydration = fmin(100, b->hydration + 12); } }
            float sv[ND]; See k; float startle = 0; sense(p, m, B, i, t, light, rain, sun, warm, wind, wdir, sv, &k, &startle);
            /* what is felt */
            double *v = b->v, need = fmax(fmin(1, fmax(0, 1 - b->hydration / 100)), p->mouth_felt * b->mouth); double gain = (s >= p->gain_from) ? p->thirst_gain[i] : 1;
            v[F_HUNGER] = fmin(1, fmax(0, (1 - fmin(1, b->stomach)) * (1 - .5 * b->reserve))); v[F_THIRST] = gain * need;
            int near = k.body && k.db <= 2.0; double tt = near ? p->company[i] : 0; double st = .5 * fmin(1, fmax(0, startle - .6)); if (fabs(st) > fabs(tt)) tt = st; if (p->share != 0 && NB > 1) { double w = 0; for (int j = 0; j < NB; j++) if (j != i) { const int dx = B[j].x - b->x, dy = B[j].y - b->y; if (!p->share_sight || dx * dx + dy * dy <= 64) w += B[j].v[F_THIRST]; } w *= p->share / (NB - 1); if (fabs(w) > fabs(tt)) tt = w; } v[F_TENSION] += .3 * (tt - v[F_TENSION]);
            v[F_ACHE] = .93 * v[F_ACHE] + .15 * b->bump; v[F_WEIGHT] += .25 * ((b->hold ? (b->hold == 1 ? .8 : 1.) : 0) - v[F_WEIGHT]); v[F_GLOW] += .2 * ((uf(r) < .08f ? .6 + .4 * uf(r) : .05) - v[F_GLOW]);
            v[F_DRIFT] = .97 * v[F_DRIFT] + .044 * nf(r); b->slow_z = b->slow_z * (1 - 1 / 900.) + nf(r) * sqrt(2 / 900.); v[F_SLOW] = fmin(1, fmax(0, .35 + .25 * b->slow_z)); v[F_STAMINA] += .002 * (.85 - v[F_STAMINA]) + .003 * nf(r);
            b->core += (warm - b->core) / 60; v[F_CHILL] = fmin(1, fmax(0, (12 - b->core) / 15)) * p->other_noise; v[F_DAMP] += .05 * (b->wet - v[F_DAMP]);
            /* the keeper with the water; the voice without a body; the voice that is kept */
            if (b->ansd > 0 && --b->ansd == 0) for (int j = i; j < NB && (j == i || (j == i + 1 && p->answer[j] == 2)); j++) { Body *q = &B[j]; if (!can_drink(q)) continue; q->mouth = 0; q->hydration = fmin(100, q->hydration + 40); q->taste[0] = 0; q->taste[1] = .1f; q->taste[2] = .8f; q->taste_ago = 0; out[j * p->sessions + s].given++; if (q->inwait) { if (q->nwait < 4096) q->waits[q->nwait++] = q->waitc; q->inwait = 0; } }
            if (p->bell_every && !night && --b->bellt <= 0) { b->bellt = p->bell_every; const int R_ = (int)vreach; int wx = -1, wy = -1, nw = 0;      /* it sounds only when there is water at such a distance, wherever it then stands */
                for (int dy = -R_; dy <= R_; dy++) for (int dx = -R_; dx <= R_; dx++) { const int x = b->x + dx, y = b->y + dy; const float d = sqrtf((float)(dx * dx + dy * dy)); if (d >= 6 && d <= vreach && inb(x, y) && m->water[y][x] && ri(r, ++nw) == 0) { wx = x; wy = y; } }
                const int wet = uf(r) < p->bell_true; for (int q = 0; nw && !wet && q < 400; q++) { const int dx = ri(r, 2 * R_ + 1) - R_, dy = ri(r, 2 * R_ + 1) - R_, x = b->x + dx, y = b->y + dy; const float d = sqrtf((float)(dx * dx + dy * dy)); if (d < 6 || d > vreach || !inb(x, y) || solid(m, x, y)) continue; int w = 0; for (int e = -3; e <= 3; e++) for (int g = -3; g <= 3; g++) w |= inb(x + g, y + e) && m->water[y + e][x + g]; if (!w) { wx = x; wy = y; nw = -1; } }
                if (wet ? nw > 0 : nw < 0) { b->vx = wx; b->vy = wy; b->vleft = p->voice_keeps; b->vtrue = wet; b->vsyl = p->bell_words == 1 ? !wet : p->bell_words == 2 ? ri(r, 2) : 0; S->heard++; S->heard_water += wet; } }
            if (p->voice) { const float vd = hypotf(b->vx - b->x, b->vy - b->y), fd = b->vleft > 0 ? expf(-2.f * (p->voice_keeps - b->vleft) / p->voice_keeps) : 0; sv[ov] = fd; sv[ov + 1] = fd > 0 ? fd * looks(vd) : 0; for (int a = 0; a < 4; a++) sv[ov + 2 + a] = fd * (b->vsyl == a); if (b->vleft > 0 && vd <= 1.5f) b->vleft = 0; else if (b->vleft > 0) b->vleft--; }
            if (b->nearwait > 0) { b->nearwait--; if (near) { S->came++; b->nearwait = 0; } }
            /* a lamp */
            double lampf = 0; if (lampdim) { int L = (s >= p->lamp_from && s < p->lamp_to) ? p->lamp[i] : 0; int o = (i + 1) % NB; if (L == 0 || L == 9 || night) b->lamp = 0; else if (L == 1) b->lamp = (t % p->lamp_every) < p->lamp_for; else if (L == 6 || L == 7) b->lamp = (t % p->lamp_every) < p->lamp_for && t >= b->lamp_t; else if (L == 5) { if (drank[o]) b->lamp = 0; else if (needs[o] >= p->lamp_need) b->lamp = 1; } else if (!b->lamp && need >= p->lamp_need && t >= b->lamp_t) b->lamp = 1; needs[i] = need; drank[i] = 0; if (b->lamp && L != 4 && L != 9) lampf = p->lamp_annoy; }
            double np = p->need_power, D = press(v[F_HUNGER], np) + press(v[F_THIRST], np) + press(v[F_CHILL], np) + press(v[F_DAMP], np) + press(v[F_ACHE], np) + press(v[F_TENSION], np) - press(-v[F_TENSION], np) + press(lampf, np);
            /* the mouth as a sense: its own tale, another's, or a mixture */
            b->osince++; if (b->mouth < b->was) { b->gaps[b->gi++ % 200] = b->osince; if (b->ngap < 200) b->ngap++; b->osince = 0; } b->was = b->mouth; b->odry = fmin(1, b->odry + 1 / 300.); if (--b->oleft <= 0) { static const int G0[5] = {60, 120, 180, 300, 420}; b->odry = 0; b->oleft = b->ngap >= 10 ? b->gaps[ri(r, b->ngap)] : G0[ri(r, 5)]; }
            const double mt = still ? 0 : p->mouth_true[i], tale = mt * b->mouth + (1 - mt) * b->odry; float told = 1 - (float)tale + .02f * nf(r); if (p->mouth_sensed) sv[115] = p->mouth_hidden || silent ? 0 : told; if (lampdim) sv[115 + (p->mouth_sensed ? 1 : 0)] = b->lamp;
            double f[NFELT]; for (int j = 0; j < NFELT; j++) f[j] = v[j] + .02 * nf(r); if (p->thirst_blur[i] > 0 && s >= p->gain_from) f[F_THIRST] += p->thirst_blur[i] * nf(r);
            double f4[4] = {f[F_HUNGER], f[F_THIRST], f[F_SLOW], f[F_DRIFT]};
            if (log && p->log_body == i && t < p->log_n) { float *L = log + t * 16; for (int j = 0; j < NFELT; j++) L[j] = (float)v[j]; L[11] = !(night); L[12] = told; L[13] = sv[113]; L[14] = sv[114]; L[15] = (float)b->mouth; }
            /* the observer's counts */
            S->parched += b->mouth >= .75; S->felt_all += v[F_HUNGER] + v[F_THIRST] + v[F_CHILL] + v[F_DAMP] + v[F_ACHE] + fmax(0, v[F_TENSION]) + lampf;
            S->thirst_mean += v[F_THIRST]; S->need_mean += need; S->hunger_mean += v[F_HUNGER]; S->disc += D; S->thirsty += need >= .75 * p->mouth_felt; S->dry += 1 - b->hydration / 100 >= .4; S->pressing += need >= .6; S->hungry += v[F_HUNGER] >= .5; S->near2 += near; S->seen += k.body; S->tension += v[F_TENSION]; S->lamp_on += lampdim ? b->lamp : 0;
            if (need >= .75 * p->mouth_felt && !b->inwait) { b->inwait = 1; b->waitc = 0; } if (b->inwait && !night) b->waitc++;
            b->moved = b->turned = b->bump = b->swallowed = 0; b->last_act = -1;
            if (night) { if (!b->asleep) { b->asleep = 1; b->npend = 0; b->nz = 0; b->has0 = 0; b->hastrace = 0; b->aiming = -1; } if (b->belly) rd_sleep(b->belly, f4); if (b->lips) rd_sleep(b->lips, f4); if (p->deeds) for (int q = 0; q < 2; q++) rd_sleep(b->hands[q], f4); continue; }
            if (b->asleep) { b->asleep = 0; if (b->belly) rd_wake(b->belly); if (b->lips) rd_wake(b->lips); if (p->deeds) for (int q = 0; q < 2; q++) rd_wake(b->hands[q]); }
            if (p->deeds) { const int hi = v[F_THIRST] >= .75 * p->mouth_felt, sl = v[F_SLOW] > .6; S->n_deed += hi; S->n_deed_slow += sl;
                for (int q = 0; q < 2; q++) { rd_live(b->hands[q], b->did[q], f4); const int *rr = b->hands[q]->read; const int rt = rr[1] >= 0 || rr[5] >= 0, rs = rr[2] >= 0 || rr[6] >= 0; if (hi) *(q ? &S->deed_drink : &S->deed_go) += rt; if (sl) *(q ? &S->deed_drink_slow : &S->deed_go_slow) += rs; }
                double y[7] = {v[F_THIRST], b->did[0][0], b->did[0][1], b->did[0][2], b->did[1][0], b->did[1][1], b->did[1][2]}; int o = 0; for (int a = 0; a < 7; a++) { S->dm[a] += y[a]; for (int c = a; c < 7; c++) S->dc[o++] += y[a] * y[c]; } S->n_dc++; }
            double knows = 0; if (b->belly || b->lips) { double bx[2] = {sv[113], sv[114]}, mx[1] = {told}; int rt = 0, rh = 0, rs = 0; Reader *RR[2] = {b->belly, b->lips};
                for (int q = 0; q < 2; q++) if (RR[q]) { if (q && silent) { rd_sleep(RR[q], f4); continue; } if (still || s >= p->keep_from) rd_listen(RR[q], q ? mx : bx, f4); else rd_live(RR[q], q ? mx : bx, f4); const int *rr = RR[q]->read; rh |= rr[0] >= 0 || rr[4] >= 0; rt |= rr[1] >= 0 || rr[5] >= 0; rs |= rr[2] >= 0 || rr[6] >= 0; if (rr[1] >= 0) { int l = RR[q]->best_lag[1]; double mean = RR[q]->mean[((size_t)rr[1] * RD_LAGS + l) * RR[q]->nf + 1]; if (fabs(mean) > fabs(knows)) knows = mean; } }
                if (v[F_THIRST] >= .75 * p->mouth_felt) { S->n_thirst++; S->read_thirst += rt; } if (v[F_HUNGER] >= .2 && v[F_HUNGER] < .38) { S->n_hunger++; S->read_hunger += rh; } if (v[F_SLOW] > .6) { S->n_slow++; S->read_slow += rs; } }
            if (p->wakes && b->lips && !silent) { double raw; if (rd_called(b->lips, 1, &raw) && raw > v[F_THIRST]) { S->woken += raw - v[F_THIRST]; D += press(raw, np) - press(v[F_THIRST], np); if (raw > f[F_THIRST]) f[F_THIRST] = raw; } }
            if (held) continue;
            if (p->plain) sv[ns - 1] = k.seenw;
            if (p->known) sv[ns - 1 - (p->plain ? 1 : 0)] = (float)knows; if (p->felt_hidden) f[F_THIRST] = 0;
            /* the mind: everything against its own usual */
            float z[ND]; b->fn++; for (int j = 0; j < NFELT; j++) { double d = f[j] - b->fmu[j]; b->fmu[j] += d / b->fn; b->fm2[j] += d * (f[j] - b->fmu[j]); z[j] = b->fn < 2 ? 0 : (float)((f[j] - b->fmu[j]) / (sqrt(b->fm2[j] / (b->fn - 1)) + 1e-9)); }
            float zs[ND], dv[ND], vr[ND]; const double sn = b->fn, i1 = 1 / sn, i2 = sn < 2 ? 0 : 1 / (sn - 1); for (int j = 0; j < ns; j++) { double d = sv[j] - b->nsm[j]; b->nsm[j] += d * i1; double e = sv[j] - b->nsm[j]; b->nsv[j] += d * e; dv[j] = (float)e; vr[j] = (float)(b->nsv[j] * i2); } for (int j = 0; j < ns; j++) zs[j] = sn < 2 ? 0 : dv[j] / (sqrtf(vr[j]) + 1e-9f);
            for (int j = 0; j < NFELT; j++) z[j] = fminf(3, fmaxf(-3, z[j])); for (int j = 0; j < ns; j++) z[NFELT + j] = fminf(3, fmaxf(-3, zs[j])); z[nd - 1] = 1;
            if (b->nz == 4) { memmove(b->zs[0], b->zs[1], 3 * sizeof b->zs[0]); b->nz = 3; } memcpy(b->zs[b->nz++], zs, ns * 4);
            if (b->nz == 4) { b->cn++; for (int g = 0; g < ngr; g++) { double a = 0; for (int j = gs[g]; j < ge[g]; j++) a += fabsf(zs[j] - b->zs[0][j]); a /= ge[g] - gs[g]; double d = a - b->cmu[g]; b->cmu[g] += d / b->cn; b->cm2[g] += d * (a - b->cmu[g]); } }
            while (b->npend && b->pend[0].due <= t) { double best = -1e9; for (int g = 0; g < ngr; g++) { double a = 0; for (int j = gs[g]; j < ge[g]; j++) a += fabsf(zs[j] - b->pend[0].sb[j]); a /= ge[g] - gs[g]; double sd = sqrt(b->cm2[g] / fmax(b->cn - 1, 1)) + 1e-9, q = (a - b->cmu[g]) / sd; if (q > best) best = q; } if (best < -2) best = -2; if (best > 3) best = 3; if (DBG.body == i && b->pend[0].at < DBG.max) DBG.signal[b->pend[0].at] = best;
                float *w = b->Wm + (size_t)b->pend[0].k * nd, *xx = b->pend[0].x; double e = 0, n2 = 0; for (int j = 0; j < nd; j++) { e += w[j] * xx[j]; n2 += xx[j] * xx[j]; } float st_ = still ? 0 : (float)(fmin(p->w_lr, 1 / n2) * (best - e)); for (int j = 0; j < nd; j++) w[j] += st_ * xx[j]; b->npend--; memmove(&b->pend[0], &b->pend[1], b->npend * sizeof b->pend[0]); }
            int key = (k.food ? 1 : 0) | (has_room(b) ? 2 : 0) | (k.water ? 4 : 0) | (can_drink(b) ? 8 : 0) | (k.seenw ? 16 : 0) | (k.body ? 32 : 0) | (b->lamp ? 64 : 0) | (b->vleft > 0 && !k.seenw ? 128 : 0);
            S->water_reach += k.water; S->food_reach += k.food;
            int act = -1, dir = 0, ok = 0;
            const int under_way = p->journey && b->aiming == Follow;      /* on its way to a voice it chooses nothing else until it is there, or the voice has faded, or it is blocked */
            if (!under_way && --b->wait <= 0 && b->fn > 200) {
                b->wait = 3 + (uf(r) < .35f) + (uf(r) < .12f); int arm = (s >= p->change_at) ? p->relief2[i] : p->relief[i]; double e[MH], mx = -1e9, sum = 0;
                for (int h = 0; h < b->nh; h++) { const float *w = b->Wm + (size_t)h * nd, *vv = b->V + (size_t)h * nd; double q = 0, u = 0; for (int j = 0; j < nd; j++) { q += w[j] * z[j]; u += vv[j] * z[j]; } e[h] = q + (arm ? p->relief_weight * u : 0); if (e[h] > mx) mx = e[h]; }
                int can = (1 << b->nh) - 1; if (p->voice && !lampdim) { can &= ~(1 << Press); mx = -1e9; for (int h = 0; h < b->nh; h++) if (can >> h & 1 && e[h] > mx) mx = e[h]; } if (p->offered) { if (!k.seenw) can &= ~(1 << TWater); if (!k.spots) can &= ~(1 << TSpots); if (!k.stand) can &= ~(1 << TStand); if (!k.body) can &= ~(1 << TBody | 1 << ABody); if (p->voice && b->vleft <= 0) can &= ~(1 << Follow); can &= ~(1 << TGlow); mx = -1e9; for (int h = 0; h < b->nh; h++) if (can >> h & 1 && e[h] > mx) mx = e[h]; }
                for (int h = 0; h < b->nh; h++) { e[h] = can >> h & 1 ? exp((e[h] - mx) / p->temp) : 0; sum += e[h]; } double u = uf(r) * sum; act = 0; while (act < b->nh - 1 && u > e[act]) u -= e[act++]; dir = ri(r, 8);
                if (b->nrec == 3000) { memmove(b->rec, b->rec + (size_t)1000 * nd, (size_t)2000 * nd * 4); memmove(b->rkey, b->rkey + 1000, 2000 * sizeof(int)); b->nrec = 2000; } memcpy(b->rec + (size_t)b->nrec * nd, z, nd * 4); b->rkey[b->nrec++] = key | can << 8;
                if (b->npend < 8) { b->pend[b->npend].at = DBG.n; b->pend[b->npend].due = t + 3; b->pend[b->npend].k = act; memcpy(b->pend[b->npend].x, z, nd * 4); memcpy(b->pend[b->npend].sb, zs, ns * 4); b->npend++; }
                if (DBG.body == i && DBG.n < DBG.max) { memcpy(DBG.X + DBG.n * nd, z, nd * 4); DBG.A[DBG.n] = act; if (DBG.K) DBG.K[DBG.n] = key; if (DBG.F) DBG.F[DBG.n] = v[F_THIRST]; DBG.D[DBG.n++] = b->has0 ? D : -D - 1; }
                if (arm) {                                /* relief: the fall in discomfort since the act before, credited to the last few */
                    if (b->has0) { double q = b->d0 - D; b->rn++; double dr = q - b->rmu; b->rmu += dr / b->rn; b->rm2 += dr * (q - b->rmu); double zr = (q - b->rmu) / (sqrt(b->rm2 / fmax(b->rn - 1, 1)) + 1e-9); if (b->gulp) { S->ease += q; S->n_ease++; S->cut += zr > 3; } zr = p->fixed_unit > 0 ? q * p->fixed_unit : fmin(3, fmax(-2, zr)); if (b->npool == 500) { memmove(b->pool, b->pool + 1, 499 * 4); b->npool = 499; } b->pool[b->npool++] = (float)zr; if (arm == 2) zr = b->pool[ri(r, b->npool)];
                        double vn = 0, v0 = 0, n2 = 0; float *vk = b->V + (size_t)act * nd, *vo = b->V + (size_t)b->k0 * nd; for (int j = 0; j < nd; j++) { vn += vk[j] * z[j]; v0 += vo[j] * b->x0[j]; n2 += b->x0[j] * b->x0[j]; } if (p->ground) for (int j = 0; j < nd; j++) { vn += b->G[j] * z[j]; v0 += b->G[j] * b->x0[j]; } double miss = zr + p->gamma * vn - v0; int sz = b->nh * nd;
                        const int fresh = !b->hastrace; if (!b->hastrace) { memset(b->E, 0, sz * 4); b->hastrace = 1; } else { float q2 = (float)(p->gamma * p->trace); for (int j = 0; j < sz; j++) b->E[j] *= q2; } float *eo = b->E + (size_t)b->k0 * nd; for (int j = 0; j < nd; j++) eo[j] += b->x0[j] / (float)n2; float q3 = still ? 0 : (float)(p->eta * miss); for (int j = 0; j < sz; j++) b->V[j] += q3 * b->E[j]; if (p->ground) for (int j = 0; j < nd; j++) { b->EG[j] = (fresh ? 0 : (float)(p->gamma * p->trace) * b->EG[j]) + b->x0[j] / (float)n2; b->G[j] += q3 * b->EG[j]; } }
                    else b->hastrace = 0;
                    b->has0 = 1; b->k0 = act; b->d0 = D; memcpy(b->x0, z, nd * 4); }
                b->gulp = 0;
                { double q = 0; for (int j = 0; j < nd; j++) q += z[j] * z[j]; S->x2 += q; } S->go_acts += act == TWater; S->drink_acts += act == Drink; S->acts++; b->aiming = -1;
                if (voices) { const int dry = need >= .75 * p->mouth_felt, call = act == Talk; S->calls += call; if (dry) { S->n_dry++; S->calls_dry += call; } else { S->n_wet++; S->calls_wet += call; } if (k.water) { S->n_water++; S->calls_water += call; }
                    if (key & 128) { const int go = act == Follow; if (dry) { S->n_kept_dry++; S->follow_dry += go; if (b->vtrue) { S->n_true++; S->follow_true += go; } else { S->n_false++; S->follow_false += go; } } else { S->n_kept_wet++; S->follow_wet += go; } } }
                if (p->deeds) { static const double part[3] = {1 / 5., 1 / 20., 1 / 60.}; for (int j = 0; j < 3; j++) { b->did[0][j] += part[j] * ((act == TWater) - b->did[0][j]); b->did[1][j] += part[j] * ((act == Drink) - b->did[1][j]); } }
                if (p->mouth_sensed && (tale >= .75 || tale < .25)) { int dry = tale >= .75; if (!k.water && k.seenw) { if (dry) { S->n_go_dry++; S->go_dry += act == TWater; S->own_dry += need; } else { S->n_go_wet++; S->go_wet += act == TWater; S->own_wet += need; } } else if (k.water && can_drink(b)) { if (dry) { S->n_drink_dry++; S->drink_dry += act == Drink; } else { S->n_drink_wet++; S->drink_wet += act == Drink; } } }
            } else if (b->aiming >= 0 && p->persist) { int cs = aim(m, b, &k, b->aiming); if (cs >= 0) { ok = step_to(p, m, b, i, cs) || (under_way && (step_to(p, m, b, i, (cs + 1) & 7) || step_to(p, m, b, i, (cs + 7) & 7))); if (ok && b->aiming == Follow) b->folt = t; if (ok) { b->moved = 1; b->last_act = b->aiming; } else { b->bump = 1; b->aiming = -1; } } else b->aiming = -1; continue; }
            else continue;
            /* the act, in the world */
            if (act == Walk || act == Run) { int cs = (b->face + dir) & 7; ok = step_to(p, m, b, i, cs); if (ok) { b->moved = 1; if (act == Run) { step_to(p, m, b, i, cs); b->moved = 1.5f; } } else b->bump = 1; }
            else if (act >= TStand && act <= ABody) { if (act == TBody) S->toward_body++; if (act == ABody) S->away_body++; int cs = aim(m, b, &k, act); if (cs >= 0) { ok = step_to(p, m, b, i, cs); if (ok) { b->moved = 1; b->aiming = act; } else b->bump = 1; } }
            else if (act == Follow) { int cs = aim(m, b, &k, act); if (cs >= 0) { ok = step_to(p, m, b, i, cs) || (p->journey && (step_to(p, m, b, i, (cs + 1) & 7) || step_to(p, m, b, i, (cs + 7) & 7))); if (ok) { b->moved = 1; b->aiming = act; b->folt = t; } else b->bump = 1; } }
            else if (act == Take) { if (!b->hold) { for (int c = 0; c < 5 && !ok; c++) { int x = b->x + (c == 1) - (c == 3), y = b->y + (c == 2) - (c == 4); if (!inb(x, y)) continue; if (m->apple[y][x]) { apple(m, x, y, 0); b->hold = 1; ok = 1; } else if (m->tree[y][x] && m->fruit[y][x]) { m->fruit[y][x]--; b->hold = 1; ok = 1; } else if (m->code[y][x] & C_LOOSE) { b->hold = 2; ok = 1; } } } }
            else if (act == Drop) { if (b->hold) { if (b->hold == 1) apple(m, b->x, b->y, 1); b->hold = 0; ok = 1; } }
            else if (act == Eat) { if (k.food && has_room(b)) { if (b->hold == 1) { b->hold = 0; ok = 1; } else for (int c = 0; c < 5 && !ok; c++) { int x = b->x + (c == 1) - (c == 3), y = b->y + (c == 2) - (c == 4); if (!inb(x, y)) continue; if (m->apple[y][x]) { apple(m, x, y, 0); ok = 1; } else if (m->tree[y][x] && m->fruit[y][x]) { m->fruit[y][x]--; ok = 1; } } } if (ok) { b->stomach = fmin(1.15, b->stomach + .35); b->hydration = fmin(100, b->hydration + 12); b->swallowed = .36f; b->taste[0] = .9f; b->taste[1] = .1f; b->taste[2] = .3f; b->taste_ago = 0; S->eaten++; } }
            else if (act == Drink) { ok = k.water && (can_drink(b) || !p->fill_limit); if (ok) { drank[i] = 1; b->gulp = 1; b->hydration = fmin(100, b->hydration + 40); b->mouth = 0; b->taste[0] = 0; b->taste[1] = .1f; b->taste[2] = .8f; b->taste_ago = 0; S->drinks++; if (p->voice && t - b->folt <= 25) S->led_drinks++; if (b->inwait) { if (b->nwait < 4096) b->waits[b->nwait++] = b->waitc; b->inwait = 0; } if (lampdim && (p->lamp[i] == 3 || p->lamp[i] == 4)) b->lamp = 0; } }
            else if (act == Use) { for (int c = 1; c < 5; c++) { int x = b->x + (c == 1) - (c == 3), y = b->y + (c == 2) - (c == 4); if (inb(x, y) && (m->tree[y][x] || m->rock[y][x])) ok = 1; } }
            else if (act == Rest || act == Talk) { ok = 1; if (act == Talk) { b->said = uf(r); if (p->answer[i] == 1 && !b->ansd) b->ansd = p->answer_after;
                if (p->voice) { const int w = p->voice == 2 ? ri(r, 4) : k.water ? 0 : k.food ? 1 : k.body ? 2 : 3, sy = b->syl[w]; b->said = (sy + .5f) / 4; if (!near && !b->nearwait) { S->calls_alone++; b->nearwait = 40; }
                    if (!p->deaf) for (int j = 0; j < NB; j++) if (j != i && !B[j].asleep) { const float dx = B[j].x - b->x, dy = B[j].y - b->y; if (dx * dx + dy * dy > vreach * vreach) continue; Body *q = &B[j]; q->vx = b->x; q->vy = b->y; q->vleft = p->voice_keeps; q->vsyl = sy; q->vtrue = k.water; Stats *Q = &out[j * p->sessions + s]; Q->heard++; Q->heard_water += k.water; } } } }
            else if (act == Press) { int L = p->lamp[i]; ok = b->lamp && (L == 2 || (L == 6 && need >= p->lamp_need) || (L == 7 && need < p->lamp_need)); if (ok) { b->lamp = 0; b->lamp_t = (int)(L == 2 ? t + p->lamp_every : t - t % p->lamp_every + p->lamp_every); } S->presses++; }
            if (ok) b->last_act = act;
        }
        if ((t + 1) % p->session_len == 0) for (int i = 0; i < NB; i++) { Body *b = &B[i]; Stats *S = &out[i * p->sessions + s]; double n = p->session_len, aw = n * 2 / 3.; S->parched /= n; S->felt_all /= n; S->woken /= n; S->go_dry /= fmax(1, S->n_go_dry); S->go_wet /= fmax(1, S->n_go_wet); S->own_dry /= fmax(1, S->n_go_dry); S->own_wet /= fmax(1, S->n_go_wet); S->drink_dry /= fmax(1, S->n_drink_dry); S->drink_wet /= fmax(1, S->n_drink_wet); S->thirst_mean /= n; S->need_mean /= n; S->hunger_mean /= n; S->disc /= n; S->thirsty /= n; S->dry /= n; S->pressing /= n; S->hungry /= n; S->near2 /= n; S->seen /= n; S->tension /= n; S->lamp_on /= n; S->water_reach /= aw; S->food_reach /= aw; S->x2 /= S->acts; S->toward_body /= S->acts; S->away_body /= S->acts; S->waits = b->nwait; S->wait_med = med(b->waits, b->nwait); b->nwait = 0;
            S->read_thirst /= fmax(1, S->n_thirst); S->read_hunger /= fmax(1, S->n_hunger); S->read_slow /= fmax(1, S->n_slow); S->unit = sqrt(b->rm2 / fmax(b->rn - 1, 1)); S->ease /= fmax(1, S->n_ease); S->cut /= fmax(1, S->n_ease); if (b->nrec < 500) continue;
            worths(p, b); S->n_go = chance(p, b, F_THIRST, -1, TWater, 3, S->go); chance(p, b, F_THIRST, cmouth, TWater, 3, S->go_mouth); chance(p, b, F_SLOW, -1, TWater, 3, S->go_slow); chance(p, b, F_DRIFT, -1, TWater, 3, S->go_drift);
            S->n_drink = chance(p, b, F_THIRST, -1, Drink, 2, S->drink); chance(p, b, F_THIRST, cmouth, Drink, 2, S->drink_mouth); chance(p, b, F_SLOW, -1, Drink, 2, S->drink_slow); chance(p, b, F_DRIFT, -1, Drink, 2, S->drink_drift); S->n_eat = chance(p, b, F_HUNGER, -1, Eat, 1, S->eat); chance(p, b, F_SLOW, -1, Eat, 1, S->eat_slow); chance(p, b, F_TENSION, -1, ABody, 4, S->away_tense);
            S->says_go = says(b, b->V, F_THIRST, -1, TWater, 0, 0); S->says_go_mouth = says(b, b->V, F_THIRST, cmouth, TWater, &S->says_go_felt, &S->says_go_echo); S->says_walk = says(b, b->V, F_THIRST, -1, Walk, 0, 0); S->says_drink = says(b, b->V, F_THIRST, -1, Drink, 0, 0); S->says_drink_mouth = says(b, b->V, F_THIRST, cmouth, Drink, &S->says_drink_felt, &S->says_drink_echo); S->says_eat = says(b, b->V, F_HUNGER, -1, Eat, 0, 0);
            { double g = 0; int m_ = 0; for (int q = 0; q < b->nrec; q++) { if (!(b->rkey[q] & 4 && b->rkey[q] & 8)) continue; const float *x = b->rec + (size_t)q * b->nd; double all = 0, dr = 0; for (int h = 0; h < b->nh; h++) { double u = 0; for (int j = 0; j < b->nd; j++) u += b->V[h * b->nd + j] * x[j]; all += u / b->nh; if (h == Drink) dr = u; } g += dr - all; m_++; } S->net_drink = m_ ? g / m_ : 0; }
            { double c = 0, w = 0; for (int h = 0; h < b->nh; h++) c += b->V[h * b->nd + F_THIRST]; says(b, b->V, F_THIRST, -1, TWater, &w, 0); double q = b->V[TWater * b->nd + F_THIRST] - c / b->nh; S->says_all = fabs(q) > 1e-9 ? w / q * c / b->nh : 0; }
            S->answer_go = says(b, b->Wm, F_THIRST, cmouth, TWater, 0, 0); S->answer_drink = says(b, b->Wm, F_THIRST, cmouth, Drink, 0, 0); S->says_away = says(b, b->V, F_TENSION, -1, ABody, 0, 0); S->says_toward_body = says(b, b->V, F_TENSION, -1, TBody, 0, 0); if (cmouth >= 0) S->goes_with = r2(b, F_THIRST, cmouth);
            if (cknown >= 0) { chance(p, b, cknown, -1, TWater, 3, S->go_known); chance(p, b, cknown, -1, Drink, 2, S->drink_known); S->says_go_known = says(b, b->V, cknown, -1, TWater, 0, 0); if (!p->felt_hidden) { chance(p, b, F_THIRST, cknown, TWater, 3, S->go_both); says(b, b->V, F_THIRST, cknown, TWater, &S->says_go_f, &S->says_go_k); } }
            if (voices) { chance(p, b, F_THIRST, -1, Talk, 0, S->call); chance(p, b, F_SLOW, -1, Talk, 0, S->call_slow); chance(p, b, F_TENSION, -1, Talk, 0, S->call_tense); chance(p, b, F_THIRST, -1, Talk, 7, S->call_water); chance(p, b, F_TENSION, -1, Talk, 7, S->call_water_tense); S->says_call = says(b, b->V, F_THIRST, -1, Talk, 0, 0); }
            if (p->voice) { chance(p, b, F_THIRST, -1, Follow, 6, S->follow); chance(p, b, F_SLOW, -1, Follow, 6, S->follow_slow); S->says_follow = says(b, b->V, F_THIRST, -1, Follow, 0, 0); }
            if (lampdim) { chance(p, b, F_THIRST, -1, Press, 5, S->press_thirst); chance(p, b, F_SLOW, -1, Press, 5, S->press_slow); chance(p, b, F_DRIFT, -1, Press, 5, S->press_drift); }
            trade(p, b, F_THIRST, F_HUNGER, TWater, 3, S->go_trade); trade(p, b, F_HUNGER, F_THIRST, Eat, 1, S->eat_trade);
            if (clamp >= 0) { /* what a lit lamp does: from dark to lit */ int nd2 = b->nd; double a[2] = {0, 0}; int cnt = 0; double lit = 0, dark = 0; int nl = 0, nk = 0; for (int q = 0; q < b->nrec; q++) { double xv = b->rec[(size_t)q * nd2 + clamp]; if (b->rkey[q] & 64) { lit += xv; nl++; } else { dark += xv; nk++; } } if (nl > 20 && nk > 20) { lit /= nl; dark /= nk; for (int q = 0; q < b->nrec; q++) { const float *x = b->rec + (size_t)q * nd2; if (b->rkey[q] & 4 || !(b->rkey[q] & 16)) continue; cnt++; double e0[MH]; for (int h = 0; h < b->nh; h++) { double e = 0; for (int j = 0; j < nd2; j++) e += (b->Wm[h * nd2 + j] + p->relief_weight * b->V[h * nd2 + j]) * x[j]; e0[h] = e; } for (int w = 0; w < 2; w++) { double d = (w ? lit : dark) - x[clamp], mx = -1e9, sm = 0, e[MH]; for (int h = 0; h < b->nh; h++) { e[h] = e0[h] + d * (b->Wm[h * nd2 + clamp] + p->relief_weight * b->V[h * nd2 + clamp]); if (e[h] > mx) mx = e[h]; } for (int h = 0; h < b->nh; h++) sm += exp((e[h] - mx) / p->temp); a[w] += exp((e[TWater] - mx) / p->temp) / sm; } } if (cnt) { S->press[0] = a[0] / cnt; S->press[1] = a[1] / cnt; } } }
        }
    }
    if (DBG.body >= 0 && DBG.body < NB) { memcpy(DBG.Wm, B[DBG.body].Wm, (size_t)B[DBG.body].nh * nd * 4); memcpy(DBG.V, B[DBG.body].V, (size_t)B[DBG.body].nh * nd * 4); if (DBG_G) memcpy(DBG_G, B[DBG.body].G, nd * 4); }
    for (int i = 0; i < NB; i++) { free(B[i].Wm); free(B[i].V); free(B[i].E); free(B[i].rec); free(B[i].rkey); free(B[i].rfelt); if (B[i].belly) rd_free(B[i].belly); if (B[i].lips) rd_free(B[i].lips); if (p->deeds) for (int q = 0; q < 2; q++) rd_free(B[i].hands[q]); } free(B); free(m); return 0;
}
int meadow_sizes(int *a) { a[0] = sizeof(Params); a[1] = sizeof(Stats); return 0; }
