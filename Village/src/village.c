#include "village.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

/* --- chance ---------------------------------------------------------------------------------------------------------------- */
typedef struct { unsigned long long s[2]; } Rng;
static unsigned long long mix(unsigned long long *x) {
    unsigned long long z = (*x += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}
static void rseed(Rng *r, unsigned long long x) { r->s[0] = mix(&x); r->s[1] = mix(&x); }
static inline unsigned long long rnext(Rng *r) {
    unsigned long long a = r->s[0], b = r->s[1], o = a + b;
    b ^= a; r->s[0] = ((a << 24) | (a >> 40)) ^ b ^ (b << 16); r->s[1] = (b << 37) | (b >> 27);
    return o;
}
static inline double uf(Rng *r) { return (double)(rnext(r) >> 11) * (1.0 / 9007199254740992.0); }
static inline int ri(Rng *r, int n) { return (int)((rnext(r) >> 33) % (unsigned)n); }
static double nf(Rng *r) { double u = 1 - uf(r), v = uf(r); return sqrt(-2 * log(u)) * cos(6.283185307179586 * v); }

/* --- the world ------------------------------------------------------------------------------------------------------------- */
enum { STROLL, REST, TO_BODY, FROM_BODY, SPEAK, TOWARD };        /* then a hand toward each kind of place, then a taking hand for each, then the look to where a voice came from */
#define FMAX 160
static const int DX[8] = {0, 1, 1, 1, 0, -1, -1, -1}, DY[8] = {-1, -1, 0, 1, 1, 1, 0, -1};
typedef struct { int kind, x, y, left, stock; unsigned seen; } Place;
typedef struct { int x, y, left, told; double g; } Kept;         /* a place kept in mind: told, or seen a while ago */
#define SEEN (3 * VK + 3)                                        /* what is seen, for the teacher of answers: of each kind of place, and of the nearest other body, whether it is there, how near, and whether within reach */
typedef struct {
    int x, y, face, gaze, id; long born;                          /* face: the way of its last step; gaze: where its eyes are turned (after a step, the same) */
    double need[VK], mood, own_mood, drift, ail, hurts;          /* hurts: the ache of this moment */
    int near[VK], reach[VK], other; double dnear[VK], dother;    /* the nearest place of each kind in sight (-1: none), one within reach, the nearest other body in sight */
    double un, um[VC], us[VC], rm[VK];                           /* what is usual: every column of the dictionary, and having a place of each kind within reach */
    double n[VS], m[VS][VC], s[VS][VC];                          /* the dictionary: weight, mean and summed squares */
    Kept kept[VK]; int quiet;
    struct { int left, u, x, y, column, wrong, fresh, who; double loud; } ear;      /* the last voice, as long as it is in the ear */
    double owes;                                                 /* the price of its words since it last drank, if that is to be paid later */
    int due[VK];                                                 /* moments until an ask is granted (0: none is under way) */
    double strain;                                               /* the effort of what it has said since its last choice */
    double said_need[VK]; int said_left[VK];                     /* what need another has named, how surely, and for how much longer it is in mind */
    float V[VH][VX], E[VH][VX], x0[VX]; int k0, has0, traced;    /* the hands: worth, credit, and the last choice */
    float W[VH][VX], zs[4][SEEN]; double sm[SEEN], ss[SEEN], cmu[VK + 1], cm2[VK + 1], sn, cn; int nz, npend;     /* the teacher of answers: what it has learned, the last four sights in their usual spreads, and how much each usually changes */
    struct { long due; int act; float x[VX], before[SEEN]; } pend[4];                                              /* acts whose answer is still to come */
    double d0, rn, rmu, rm2; float pool[500]; int npool;
    double xn, xm[VX], xs[VX];
    int act, aim_told, left, way;                                /* what it is doing (-1: nothing) */
    Rng r, e;                                                    /* chance for the life, and chance for the voice and the ear: a voice that changes nothing leaves the life as it was */
} Body;
struct World {
    Params p; Rng r; long t; int N, K, nc, nh, nx, one, more, say, period, npl, ids; double cosg;      /* say: the first of the hands that each say one thing */
    Place pl[VPL]; signed char who[FMAX][FMAX]; double common; Body b[VB]; Out *out;
    int nnow; Voice now[VB];                                     /* the voices of this moment */
};
static inline Stats *stats(World *w, int i) { return w->out ? &w->out->stats[i * w->p.periods + w->period] : 0; }
static double loudness(const Params *p, double d) { return exp(-d / p->damp) / (d > 1 ? d * d : 1); }
static inline int apart(const Params *p, int x1, int x2) { return p->river && (x1 < p->field / 2) != (x2 < p->field / 2); }   /* a river between them */

static int crowded(const World *w, int x, int y) {
    for (int i = 0; i < w->npl; i++) if (abs(w->pl[i].x - x) <= 2 && abs(w->pl[i].y - y) <= 2) return 1;
    return w->who[y][x] >= 0 || (w->p.river && abs(x - w->p.field / 2) < 2);
}
static Place open_place(World *w, int kind) {
    const Params *p = &w->p; Place q = {.kind = kind}; int tries = 0;
    do { q.x = 1 + ri(&w->r, p->field - 2); q.y = 1 + ri(&w->r, p->field - 2); } while (crowded(w, q.x, q.y) && ++tries < 200);
    q.left = 1 + (int)(p->place_life[kind] * (.5 + uf(&w->r))); q.stock = p->stock[kind];
    for (int i = 0; i < w->N; i++) if (uf(&w->r) < p->seen_by[kind]) q.seen |= 1u << i;
    if (!q.seen) q.seen = 1u << ri(&w->r, w->N);                 /* at least somebody sees it */
    return q;
}
static void settle(World *w, Body *b, int i) {                   /* with a river the first half of the bodies on one bank, the others on the other */
    const int F = w->p.field; int x, y;
    do { x = ri(&w->r, F); y = ri(&w->r, F); } while (w->who[y][x] >= 0 || (w->p.river && (x == F / 2 || (x > F / 2) != (2 * i >= w->N))));
    b->x = x; b->y = y; w->who[y][x] = i;
}
static void born(World *w, int i, int new_hands) {
    Body *b = &w->b[i]; const Body old = *b;
    memset(b, 0, sizeof *b); b->r = old.r; b->e = old.e; settle(w, b, i);
    b->id = w->ids++; b->born = w->t; b->act = -1; b->face = b->gaze = ri(&b->r, 8); b->quiet = 200; b->own_mood = nf(&b->r);
    for (int k = 0; k < w->K; k++) if (w->p.rise[k] > 0) b->need[k] = .5 * uf(&b->r);
    if (!new_hands) {
        memcpy(b->V, old.V, sizeof b->V); memcpy(b->xm, old.xm, sizeof b->xm); memcpy(b->xs, old.xs, sizeof b->xs);
        b->xn = old.xn; b->rn = old.rn; b->rmu = old.rmu; b->rm2 = old.rm2;
    }
}
World *v_new(const Params *p, Out *out) {
    World *w = calloc(1, sizeof *w); w->p = *p; w->out = out; w->N = p->bodies; w->K = p->kinds;
    w->nc = 2 * w->K + 1; w->say = TOWARD + 2 * w->K + (p->look == 2); w->nh = w->say + (p->chosen >= 2 ? w->nc : 0); w->one = 5 * w->K + 5; w->more = p->look == 2 || p->feel || p->hear_need; w->nx = w->one + 1 + (w->more ? 2 * w->K + 2 : 0);
    memset(w->who, -1, sizeof w->who); w->cosg = p->gaze > 0 && p->gaze < 180 ? cos(p->gaze * 0.017453292519943295) : -2;
    rseed(&w->r, p->seed * 7919 + 17); w->common = nf(&w->r);
    for (int k = 0; k < w->K; k++) for (int j = 0; j < p->places[k] && w->npl < VPL; j++) {
        Place q = open_place(w, k); q.left = 1 + (int)(uf(&w->r) * q.left); w->pl[w->npl++] = q;
    }
    for (int i = 0; i < w->N; i++) {
        rseed(&w->b[i].r, p->mind_seed * 1000003ULL + i * 7907ULL + 1); rseed(&w->b[i].e, p->mind_seed * 1000003ULL + i * 7907ULL + 500009ULL); born(w, i, 1);
    }
    return w;
}
void v_free(World *w) { free(w); }
long v_time(const World *w) { return w->t; }

/* --- what a body sees and feels, and what is usual for it ------------------------------------------------------------------- */
static inline int in_view(const World *w, const Body *b, int dx, int dy, double d) {      /* d: the distance, squared */
    if (w->cosg < -1 || d <= w->p.around * w->p.around) return 1;
    return DX[b->gaze] * dx + DY[b->gaze] * dy >= w->cosg * sqrt(d * (b->gaze & 1 ? 2 : 1));
}
static double felt(const World *w, int i);
static inline int shows(const World *w, const Body *b, const Body *o) {        /* the face of the other is in its sight */
    const int dx = o->x - b->x, dy = o->y - b->y; const double d = dx * dx + dy * dy; return d <= w->p.eye * w->p.eye && !apart(&w->p, o->x, b->x) && in_view(w, b, dx, dy, d);
}
static inline int way_to(int dx, int dy) { return ((int)lround(atan2(dx, -dy) / 0.7853981633974483) + 8) & 7; }
static void sense(World *w, int i) {
    const Params *p = &w->p; Body *b = &w->b[i]; const double far = p->eye * p->eye; double best[VK], o = 1e9;
    for (int k = 0; k < w->K; k++) { b->near[k] = b->reach[k] = -1; best[k] = 1e9; }
    for (int q = 0; q < w->npl; q++) {
        const Place *a = &w->pl[q]; const int k = a->kind, dx = a->x - b->x, dy = a->y - b->y; const double d = dx * dx + dy * dy;
        if (d > far || !(a->seen >> i & 1) || apart(p, a->x, b->x) || !in_view(w, b, dx, dy, d)) continue;
        if (d < best[k]) { best[k] = d; b->near[k] = q; }
        if (d <= 2) b->reach[k] = q;
    }
    for (int k = 0; k < w->K; k++) {
        b->dnear[k] = b->near[k] >= 0 ? sqrt(best[k]) : 1e9;
        if (b->near[k] >= 0) b->kept[k] = (Kept){w->pl[b->near[k]].x, w->pl[b->near[k]].y, p->keep_seen, 0, 1};
    }
    b->other = -1;
    for (int j = 0; j < w->N; j++) if (j != i && !apart(p, w->b[j].x, b->x)) {
        const int dx = w->b[j].x - b->x, dy = w->b[j].y - b->y; const double d = dx * dx + dy * dy;
        if (d <= far && d < o && in_view(w, b, dx, dy, d)) { o = d; b->other = j; }
    }
    b->dother = b->other >= 0 ? sqrt(o) : 1e9;
}
static inline double column(const World *w, const Body *b, int c) { return c < w->K ? b->near[c] >= 0 : c < 2 * w->K ? b->need[c - w->K] : b->mood; }
static void usual(World *w, Body *b) {
    const double n = ++b->un;
    for (int c = 0; c < w->nc; c++) { const double v = column(w, b, c), d = v - b->um[c]; b->um[c] += d / n; b->us[c] += d * (v - b->um[c]); }
    for (int k = 0; k < w->K; k++) b->rm[k] += ((b->reach[k] >= 0) - b->rm[k]) / n;
}
static inline double var(const Body *b, int c) { return b->un > 1 ? b->us[c] / (b->un - 1) : 0; }

/* --- the dictionary -------------------------------------------------------------------------------------------------------- */
/* how surely a syllable says a column: what went with it, held at what is usual while little has been heard. 0: no more than usual; 1: always */
static inline double says(const World *w, const Body *b, int u, int c) {
    const double pc = b->um[c], M = (b->n[u] * b->m[u][c] + w->p.doubt * pc) / (b->n[u] + w->p.doubt);
    return pc < 1 ? (M - pc) / (1 - pc) : 0;
}
static inline int trusted(const World *w, const Body *b, int u, int c) { return b->n[u] >= w->p.enough && b->s[u][c] / b->n[u] < w->p.alike * var(b, c); }
static inline double strength(const Body *b, int c, double g) { return g * (1 - b->um[c]) / (sqrt(var(b, c)) + 1e-9); }     /* the same in the column's own spreads, to compare columns */
static int takes_for(const World *w, const Body *b, int u) {     /* what it would take a syllable for: the column that it says most strongly (-1: none by `margin`) */
    int e = -1; double z = 0;
    for (int c = 0; c < w->nc; c++) { const double g = says(w, b, u, c), q = strength(b, c, g); if (g >= w->p.margin && q > z) { z = q; e = c; } }
    return e;
}
static int name(const World *w, const Body *b, int c, double *sure) {        /* the dictionary read backwards: the syllable that says a column most surely */
    int best = -1; double g = -1e9;
    for (int u = 0; u < w->p.syllables; u++) {
        const double q = says(w, b, u, c);
        if (q > g && (!w->p.heed_self || q < w->p.margin || takes_for(w, b, u) == c)) { g = q; best = u; }
    }
    *sure = g; return g >= w->p.margin ? best : -1;
}
static int babble(const World *w, Body *b) {                     /* any syllable; if it heeds itself, one that stands for nothing yet */
    const int K = w->p.syllables; int u = ri(&b->e, K);
    if (w->p.heed_self) for (int q = 0; q < 4 * K && takes_for(w, b, u) >= 0; q++) u = ri(&b->e, K);
    return u;
}
static void write(World *w, Body *b, int u, double weight, const double *v) {
    const double M = w->p.memory; if (weight <= 0) return;
    if (b->n[u] + weight > M) { const double f = (M - weight) / b->n[u]; b->n[u] *= f; for (int c = 0; c < w->nc; c++) b->s[u][c] *= f; }
    b->n[u] += weight;
    for (int c = 0; c < w->nc; c++) { const double d = v[c] - b->m[u][c]; b->m[u][c] += weight / b->n[u] * d; b->s[u][c] += weight * d * (v[c] - b->m[u][c]); }
}

/* --- the voice and the ear -------------------------------------------------------------------------------------------------- */
static void speak(World *w, int i, int asked) {                  /* asked: it has chosen to (2 + c: to say c); otherwise it sounds when something stands out enough */
    const Params *p = &w->p; Body *b = &w->b[i]; const int K = w->K; int c = -1; double z = -1e9;
    if (!asked && b->quiet > 0) { b->quiet--; return; }
    if (!p->voice || (asked > 1 ? 2 : asked) != (p->chosen > 2 ? 2 : p->chosen)) return;
    if (asked > 1) c = asked - 2;
    else for (int k = 0; k < K; k++) {                                /* a place that it stands at (or, with hearsay, that it was told of) */
        const Kept *q = &b->kept[k]; const double here = b->reach[k] >= 0 ? 1 : p->hearsay && b->near[k] < 0 && q->left > 0 && q->told ? q->g : 0;
        const double e = (here - b->rm[k]) / (sqrt(b->rm[k] * (1 - b->rm[k])) + 1e-3); if (here > 0 && e > z && !(p->unsaid >> k & 1)) { z = e; c = k; }
    }
    if (asked < 2) for (int k = K; k < w->nc; k++) {             /* a need, or the mood */
        if (k < 2 * K ? p->rise[k - K] <= 0 : p->mood_slow <= 0) continue;
        const double e = (column(w, b, k) - b->um[k]) / (sqrt(var(b, k)) + 1e-3); if (e > z) { z = e; c = k; }
    }
    if (c < 0 || (!asked && (z <= p->stands_out || uf(&b->e) >= p->urge * (z - p->stands_out)))) return;
    double g; int u = p->voice == 3 ? c : name(w, b, c, &g); const int no_word = u < 0; if (no_word) u = babble(w, b);
    Voice *v = &w->now[w->nnow++]; *v = (Voice){(int)w->t, i, c, u, no_word, b->x, b->y}; b->quiet = p->breath;
    if (p->granted > 0 && c >= w->K && c < 2 * w->K && !b->due[c - w->K] && uf(&b->r) < p->granted) b->due[c - w->K] = p->granted_after > 1 ? p->granted_after : 1;
    if (w->t >= p->price_from && (!p->priced || p->priced >> c & 1)) {
        b->strain += p->effort;
        if (p->price > 0 && p->price_later) b->owes += p->price;
        else if (p->price > 0) {
            const double thirst = b->need[0], was = p->price_as ? felt(w, i) : 0; b->need[0] = fmin(1, thirst + p->price);
            if (p->price_as) { const double more = felt(w, i) - was; if (p->price_as == 1) b->strain -= more; else { b->strain += more; b->need[0] = thirst; } }
        }
    }
    Stats *S = stats(w, i); if (S) { S->voiced[c]++; S->babbled[c] += no_word; if (w->t >= p->log_from && w->out->nvoices < p->log_voices) w->out->voices[w->out->nvoices++] = *v; }
}
static void hear(World *w, const Voice *v, int i) {
    const Params *p = &w->p; Body *b = &w->b[i]; const int self = v->who == i, K = w->K; Stats *S = stats(w, i); int u = v->syllable;
    if (self ? p->own <= 0 || p->voice == 3 : p->deaf || w->t < p->ears_from || (p->ears_until > 0 && w->t >= p->ears_until) || apart(p, v->x, b->x)) return;
    const double d = hypot(v->x - b->x, v->y - b->y), L = self ? 1 : loudness(p, d); if (L < p->faint) return;
    if (!self) {
        if (p->look == 1 && w->cosg > -1) { b->gaze = way_to(v->x - b->x, v->y - b->y); sense(w, i); }        /* its eyes turn by themselves */
        if (p->voice == 2 || (p->mishear && uf(&b->e) < .5 * sqrt(p->faint / L))) u = ri(&b->e, p->voice == 3 ? w->nc : p->syllables);
        /* what the word brings to mind, before anything new is written */
        int e = -1; double z = 0;
        for (int c = 0; c < w->nc; c++) {
            const double g = p->voice == 3 ? c == u : trusted(w, b, u, c) ? says(w, b, u, c) : 0; if (g < p->margin) continue;
            const double q = strength(b, c, g); if (q > z) { z = q; e = c; }
            if (c < K && p->wake >= 0 && b->near[c] < 0) {       /* a place that it does not see itself: there where the voice is. Of two it keeps the nearer, surer, fresher one */
                Kept *o = &b->kept[c]; const double was = o->left > 0 ? o->g * o->left / (o->told ? p->keep : p->keep_seen) / (hypot(o->x - b->x, o->y - b->y) + 3) : 0;
                if (g / (d + 3) >= was) *o = (Kept){v->x, v->y, p->keep, 1, g};
            }
        }
        if (p->hear_need) { const int c = p->voice == 3 ? u : takes_for(w, b, u); if (c >= K && c < 2 * K) { b->said_need[c - K] = p->voice == 3 ? 1 : says(w, b, u, c); b->said_left[c - K] = p->keep; } }
        if (S) {
            const int sees = v->column < K && b->near[v->column] >= 0; S->heard++; S->heard_seen += sees; S->evoked += e >= 0;
            if (!sees) w->out->told[(w->period * (VC + 1) + (v->babble ? VC : v->column)) * (VC + 1) + (e < 0 ? VC : e)]++;
        }
    }
    /* what goes with it is written down */
    if (!self && p->look == 2) {                                 /* it stays in the ear, for the hands to turn to; of two at once the louder one */
        if (!b->ear.fresh || L > b->ear.loud) { b->ear.left = p->echo; b->ear.u = u; b->ear.x = v->x; b->ear.y = v->y; b->ear.column = v->column; b->ear.wrong = u != v->syllable; b->ear.loud = L; b->ear.fresh = 1; b->ear.who = v->who; }
        return;
    }
    if (p->voice == 3 || (p->still_from >= 0 && w->t >= p->still_from)) return;
    double val[VC];
    if (p->look && !self) {
        if (d > p->eye && !p->blank) return;
        for (int k = 0; k < K; k++) val[k] = 0;
        if (d <= p->eye) for (int q = 0; q < w->npl; q++) { const Place *a = &w->pl[q]; if (a->seen >> i & 1 && abs(a->x - v->x) <= 1 && abs(a->y - v->y) <= 1) val[a->kind] = 1; }
    } else for (int k = 0; k < K; k++) val[k] = b->near[k] >= 0;
    for (int c = K; c < w->nc; c++) val[c] = p->face && !self && c < 2 * K ? d <= p->eye ? w->b[v->who].need[c - K] : b->um[c] : column(w, b, c);
    const double weight = (self ? p->own : 1) * (p->teach == 0 ? 1 : pow(L, p->teach)); write(w, b, u, weight, val);
    if (S && !self) { S->misheard += u != v->syllable; S->lessons[v->column]++; S->written[v->column] += weight; S->company[v->column] += weight * val[v->column]; }
}

/* --- the hands -------------------------------------------------------------------------------------------------------------- */
static int free_cell(const World *w, int x, int y) { const int F = w->p.field; return x >= 0 && y >= 0 && x < F && y < F && w->who[y][x] < 0 && !(w->p.river && x == F / 2); }
static int step(World *w, int i, int way) {
    Body *b = &w->b[i]; const int x = b->x + DX[way & 7], y = b->y + DY[way & 7]; if (!free_cell(w, x, y)) return 0;
    w->who[b->y][b->x] = -1; b->x = x; b->y = y; w->who[y][x] = i; b->face = b->gaze = way & 7; return 1;
}
static int toward(World *w, int i, double dx, double dy) {       /* one step that way, or beside whatever is in the way */
    static const int T[5] = {0, 1, 7, 2, 6}; const int c = ((int)lround(atan2(dx, -dy) / 0.7853981633974483) + 8) & 7;
    for (int q = 0; q < 5; q++) if (step(w, i, c + T[q])) return 1;
    return 0;
}
static void glance(World *w, int i) {                            /* it turns to where the voice came from. What it sees there goes with the syllable */
    const Params *p = &w->p; Body *b = &w->b[i]; const int K = w->K; Stats *S = stats(w, i); const double d = hypot(b->ear.x - b->x, b->ear.y - b->y);
    if (d > 0) b->gaze = way_to(b->ear.x - b->x, b->ear.y - b->y);
    sense(w, i); b->ear.left = 0;
    double val[VC] = {0}; int found = 0;
    if (d <= p->eye) for (int q = 0; q < w->npl; q++) { const Place *a = &w->pl[q]; if (a->seen >> i & 1 && abs(a->x - b->ear.x) <= 1 && abs(a->y - b->ear.y) <= 1) val[a->kind] = found = 1; }
    if (S) { S->looks++; S->looks_near += d <= p->eye; S->looks_found += found; }
    if ((d > p->eye && !p->blank) || p->voice == 3 || (p->still_from >= 0 && w->t >= p->still_from)) return;
    const int who = b->ear.who, seen = d <= p->eye;                              /* (the one that spoke may have moved on since: its face is read where it is now) */
    for (int c = K; c < w->nc; c++) val[c] = p->face && c < 2 * K ? seen && shows(w, b, &w->b[who]) ? w->b[who].need[c - K] : b->um[c] : column(w, b, c);
    const double weight = p->teach == 0 ? 1 : pow(b->ear.loud, p->teach); write(w, b, b->ear.u, weight, val);
    if (S) { const int c = b->ear.column; S->misheard += b->ear.wrong; S->lessons[c]++; S->written[c] += weight; S->company[c] += weight * val[c]; }
}
static double discomfort(const World *w, const Body *b) { double D = b->hurts; for (int k = 0; k < w->K; k++) D += b->need[k] * b->need[k]; return D; }

static double felt(const World *w, int i) {                      /* its own needs, and what it shares of the others' */
    const Params *p = &w->p; const Body *b = &w->b[i]; double o = 0;
    if (p->share != 0 && (p->share_until <= 0 || w->t < p->share_until)) for (int j = 0; j < w->N; j++) if (j != i) {
        if (p->share_sight) { const int dx = w->b[j].x - b->x, dy = w->b[j].y - b->y; const double d = dx * dx + dy * dy; if (d > p->eye * p->eye || !in_view(w, b, dx, dy, d)) continue; }
        o += discomfort(w, &w->b[j]);
    }
    return discomfort(w, b) + (w->N > 1 ? p->share * o / (w->N - 1) : 0);
}

/* ELEMER's other teacher. Every moment: what is seen, against its usual, and how much of each kind has changed in three moments, against its usual. An act that was done three moments ago is worth the largest of these */
static void answers(World *w, int i) {
    Body *b = &w->b[i]; const int K = w->K, G = K + 1, nx = w->nx; float s[SEEN], z[SEEN]; const double n = ++b->sn;
    for (int g = 0; g < G; g++) { const int in = g < K ? b->near[g] >= 0 : b->other >= 0; const double d = g < K ? b->dnear[g] : b->dother; s[3 * g] = in; s[3 * g + 1] = in ? (float)(1 / (d > 1 ? d : 1)) : 0; s[3 * g + 2] = g < K ? b->reach[g] >= 0 : in && d < 1.5; }
    for (int j = 0; j < 3 * G; j++) { const double d = s[j] - b->sm[j]; b->sm[j] += d / n; b->ss[j] += d * (s[j] - b->sm[j]); z[j] = n < 2 ? 0 : (float)((s[j] - b->sm[j]) / (sqrt(b->ss[j] / (n - 1)) + 1e-6)); }
    if (b->nz == 4) { memmove(b->zs[0], b->zs[1], 3 * sizeof b->zs[0]); b->nz = 3; }
    memcpy(b->zs[b->nz++], z, sizeof z);
    if (b->nz == 4) { b->cn++; for (int g = 0; g < G; g++) { double a = 0; for (int j = 3 * g; j < 3 * g + 3; j++) a += fabs(z[j] - b->zs[0][j]) / 3; const double d = a - b->cmu[g]; b->cmu[g] += d / b->cn; b->cm2[g] += d * (a - b->cmu[g]); } }
    while (b->npend && b->pend[0].due <= w->t) {
        double best = -2; for (int g = 0; g < G; g++) { double a = 0; for (int j = 3 * g; j < 3 * g + 3; j++) a += fabs(z[j] - b->pend[0].before[j]) / 3; const double q = (a - b->cmu[g]) / (sqrt(b->cm2[g] / (b->cn > 1 ? b->cn - 1 : 1)) + 1e-6); if (q > best) best = q; }
        if (best > 3) best = 3;
        float *v = b->W[b->pend[0].act]; const float *x = b->pend[0].x; double was = 0, n2 = 0; for (int j = 0; j < nx; j++) { was += v[j] * x[j]; n2 += x[j] * x[j]; }
        for (int j = 0; j < nx; j++) v[j] += (float)(w->p.eta * (best - was) / n2) * x[j];
        if (--b->npend) memmove(&b->pend[0], &b->pend[1], b->npend * sizeof b->pend[0]);
    }
}

/* What has been begun goes on until it is done: a stroll its few steps, a way until it is there or there is nothing to go to. 1: it goes on */
static int goes_on(World *w, int i) {
    Body *b = &w->b[i]; Stats *S = stats(w, i); const int k = b->act - TOWARD;
    if (b->act == REST || b->act == SPEAK || b->act >= w->say) return --b->left > 0;
    if (b->act < 0 || k >= w->K) return 0;                                       /* a look is over at once */
    if (b->act == STROLL) {
        if (--b->left <= 0) return 0;
        const double u = uf(&b->r); if (u < .15) b->way++; else if (u < .3) b->way += 7;
        for (int q = 0; q < 4 && !step(w, i, b->way); q++) b->way += 1 + ri(&b->r, 6);
        return 1;
    }
    if (b->act == TO_BODY || b->act == FROM_BODY) {
        if (--b->left <= 0 || b->other < 0 || (b->act == TO_BODY && b->dother < 1.5)) return 0;
        const Body *o = &w->b[b->other]; const int s = b->act == TO_BODY ? 1 : -1; toward(w, i, s * (o->x - b->x), s * (o->y - b->y)); return 1;
    }
    if (b->near[k] >= 0 && b->aim_told == 1) { b->aim_told = 2; if (S) S->told_found[k]++; }
    if (b->reach[k] >= 0 || --b->left <= 0) return 0;
    if (b->near[k] >= 0) return toward(w, i, w->pl[b->near[k]].x - b->x, w->pl[b->near[k]].y - b->y);
    Kept *a = &b->kept[k]; const int dx = a->x - b->x, dy = a->y - b->y;
    if (a->left > 0 && dx * dx + dy * dy > 2) return toward(w, i, dx, dy);
    if (S && b->aim_told == 1) S->told_vain[k]++;                /* it is there and there is nothing, or it has forgotten where */
    a->left = 0; return 0;
}
static void act(World *w, int i) {
    if (goes_on(w, i)) return;
    const Params *p = &w->p; Body *b = &w->b[i]; const int K = w->K, nx = w->nx, nh = w->nh; Stats *S = stats(w, i);
    /* what there is to choose from: a hand reaches only for what is there, or what is told or remembered to be there */
    float x[VX]; int open = 1 << STROLL | 1 << REST, o = 0, told = 0;
    if (b->other >= 0) open |= 1 << TO_BODY | 1 << FROM_BODY;
    if (p->chosen == 1 && p->voice) open |= 1 << SPEAK;
    if (p->chosen >= 2 && p->voice) for (int c = 0; c < w->nc; c++) {
        if ((c < K ? p->places[c] <= 0 : c < 2 * K ? p->rise[c - K] <= 0 : p->mood_slow <= 0) || (c >= K && p->unsaid >> c & 1)) continue;               /* there is no such thing here, or nobody voices it */
        if (p->chosen == 3 || (p->free_from > 0 && w->t >= p->free_from) || (c < K ? b->reach[c] >= 0 : column(w, b, c) > b->um[c])) open |= 1 << (w->say + c);
    }
    const int look = p->look == 2 ? TOWARD + 2 * K : -1; if (look >= 0 && b->ear.left > 0) open |= 1 << look;
    for (int k = 0; k < K; k++) {
        const Kept *q = &b->kept[k]; const int sees = b->near[k] >= 0, kept = !sees && q->left > 0, only = kept && q->told, at = b->reach[k] >= 0;
        const double d = sees ? b->dnear[k] : kept ? hypot(q->x - b->x, q->y - b->y) : 1e9;
        x[o++] = (float)b->need[k];
        x[o++] = sees ? 1 : kept && !(only && !p->wake) ? (float)q->g : 0;       /* in sight; or, by a word that wakes, as if in sight */
        x[o++] = sees || kept ? (float)(1 / (d > 1 ? d : 1)) : 0;
        x[o++] = at;
        x[o++] = only ? (float)q->g : 0;                                         /* told, and not seen */
        if (only) told |= 1 << k;
        if ((sees || kept) && !at) open |= 1 << (TOWARD + k);
        if (at && (p->rise[k] <= 0 || b->need[k] > .1)) open |= 1 << (TOWARD + K + k);
    }
    x[o++] = b->other >= 0 ? (float)(1 / (b->dother > 1 ? b->dother : 1)) : 0; x[o++] = (float)b->mood;
    x[o++] = (float)b->drift; x[o++] = (float)uf(&b->r); x[o++] = 0; x[o++] = 1;                 /* two numbers that mean nothing, for the swap test; the last is always there */
    if (w->more) {
        for (int k = 0; k < K; k++) { double s = 0; if (p->feel) for (int j = 0; j < w->N; j++) if (j != i && (!p->face || shows(w, b, &w->b[j]))) s += w->b[j].need[k]; x[o++] = w->N > 1 ? (float)(s / (w->N - 1)) : 0; }
        for (int k = 0; k < K; k++) x[o++] = b->said_left[k] > 0 ? (float)b->said_need[k] : 0;
        const int in = look >= 0 && b->ear.left > 0; const double d = in ? hypot(b->ear.x - b->x, b->ear.y - b->y) : 1e9;
        x[o++] = in; x[o++] = in ? (float)(1 / (d > 1 ? d : 1)) : 0;             /* a voice in the ear, and how near it sounds */
    }
    /* everything against its own usual */
    float z[VX] = {0}; const double n = ++b->xn;
    for (int j = 0; j < nx; j++) if (j != w->one) {
        const double d = x[j] - b->xm[j]; b->xm[j] += d / n; b->xs[j] += d * (x[j] - b->xm[j]);
        const double q = n < 2 ? 0 : (x[j] - b->xm[j]) / (sqrt(b->xs[j] / (n - 1)) + 1e-6); z[j] = (float)(q > 3 ? 3 : q < -3 ? -3 : q);
    }
    z[w->one] = 1;
    /* the choice */
    double e[VH], mx = -1e9, sum = 0; int a = STROLL;
    for (int h = 0; h < nh; h++) { e[h] = 0; if (open >> h & 1) { for (int j = 0; j < nx; j++) e[h] += b->V[h][j] * z[j]; if (p->answers > 0) for (int j = 0; j < nx; j++) e[h] += p->answers * b->W[h][j] * z[j]; if (e[h] > mx) mx = e[h]; } }
    for (int h = 0; h < nh; h++) { e[h] = open >> h & 1 ? exp((e[h] - mx) / p->temp) : 0; sum += e[h]; }
    double u = uf(&b->r) * sum; for (int h = 0; h < nh; h++) if (e[h] > 0) { a = h; if ((u -= e[h]) < 0) break; }
    const double D = felt(w, i);
    if (S) {
        const int calls = a == SPEAK || a >= w->say; S->chosen++; S->calls += calls;
        for (int k = 0; k < K; k++) if (b->reach[k] >= 0) { S->at[k]++; S->call_at[k] += calls; }
        if (look >= 0 && b->ear.left > 0) { S->offered++; S->offered_near += hypot(b->ear.x - b->x, b->ear.y - b->y) <= p->eye; }
    }
    if (w->out && w->t >= p->log_from && w->out->nchoices < p->log_choices) {
        Choice *q = &w->out->choices[w->out->nchoices++]; *q = (Choice){(int)w->t, i, a, b->id, open, told, (float)D, {0}, {0}}; for (int k = 0; k < K; k++) q->need[k] = (float)b->need[k]; memcpy(q->x, z, sizeof q->x);
    }
    /* relief: how far the discomfort has fallen since the last choice, against what is usual, credited to the last few acts */
    if (b->has0) {
        const double q = b->d0 - D - b->strain, dr = q - b->rmu; b->strain = 0; b->rn++; b->rmu += dr / b->rn; b->rm2 += dr * (q - b->rmu);
        double r = (q - b->rmu) / (sqrt(b->rm2 / (b->rn > 1 ? b->rn - 1 : 1)) + 1e-9); r = r > 3 ? 3 : r < -2 ? -2 : r;
        if (b->npool == 500) { memmove(b->pool, b->pool + 1, 499 * sizeof(float)); b->npool = 499; }
        b->pool[b->npool++] = (float)r; if (p->relief[i] == 2) r = b->pool[ri(&b->r, b->npool)];
        double now = 0, was = 0, n2 = 0; for (int j = 0; j < nx; j++) { now += b->V[a][j] * z[j]; was += b->V[b->k0][j] * b->x0[j]; n2 += b->x0[j] * b->x0[j]; }
        const float f = b->traced ? (float)(p->gamma * p->trace) : 0, h = p->relief[i] ? (float)(p->eta * (r + p->gamma * now - was)) : 0; b->traced = 1;
        for (int g = 0; g < nh; g++) for (int j = 0; j < nx; j++) { b->E[g][j] *= f; if (g == b->k0) b->E[g][j] += b->x0[j] / (float)n2; b->V[g][j] += h * b->E[g][j]; }
    }
    if (p->answers > 0) {                                        /* the answer to this act comes in three moments */
        if (b->npend == 4) { memmove(&b->pend[0], &b->pend[1], 3 * sizeof b->pend[0]); b->npend = 3; }
        b->pend[b->npend].due = w->t + 3; b->pend[b->npend].act = a; memcpy(b->pend[b->npend].x, z, sizeof z); memcpy(b->pend[b->npend].before, b->zs[b->nz - 1], sizeof b->zs[0]); b->npend++;
    }
    b->has0 = 1; b->k0 = a; b->d0 = D; memcpy(b->x0, z, sizeof z);
    /* the act */
    b->act = a; b->aim_told = 0;
    if (a == STROLL) { b->left = p->stroll; b->way = b->face; if (!step(w, i, b->way)) b->way += 2 + ri(&b->r, 5); }
    else if (a == REST || a == FROM_BODY) b->left = p->stroll;
    else if (a == TO_BODY) b->left = 2 * p->stroll;
    else if (a == look) glance(w, i);
    else if (a == SPEAK || a >= w->say) b->left = p->word_takes;
    else if (a >= TOWARD && a < TOWARD + K) {
        const int k = a - TOWARD, sees = b->near[k] >= 0; const Kept *q = &b->kept[k]; b->left = 2 * p->field; b->aim_told = !sees && q->told;
        if (S) { if (b->aim_told) S->told_go[k]++; else S->seen_go[k]++; }
        const int dx = (sees ? w->pl[b->near[k]].x : q->x) - b->x, dy = (sees ? w->pl[b->near[k]].y : q->y) - b->y; if (dx * dx + dy * dy > 2) toward(w, i, dx, dy);
    } else if (a >= TOWARD + K && a < TOWARD + 2 * K) {
        const int k = a - TOWARD - K; Place *q = &w->pl[b->reach[k]]; int gets = p->alone[k] >= 1 || w->t < p->alone_from;
        if (!gets) { for (int j = 0; j < w->N; j++) gets |= j != i && abs(w->b[j].x - q->x) <= 1 && abs(w->b[j].y - q->y) <= 1; if (!gets) gets = uf(&b->r) < p->alone[k]; }
        if (gets) { b->need[k] = fmax(0, b->need[k] - p->eases[k]); if (k == 0 && b->owes > 0) { b->need[0] = fmin(1, b->need[0] + b->owes); b->owes = 0; } if (S) S->takes[k]++; if (q->stock > 0 && --q->stock == 0) q->left = 0; }
        else if (S) S->vain[k]++;
        b->act = REST; b->left = 2;
    }
}

/* --- one moment ------------------------------------------------------------------------------------------------------------ */
static void ferry(World *w) {                                    /* one from each bank changes sides */
    const int half = w->p.field / 2; int a = -1, c = -1, na = 0, nc = 0;
    for (int i = 0; i < w->N; i++) { if (w->b[i].x < half) { if (ri(&w->r, ++na) == 0) a = i; } else if (ri(&w->r, ++nc) == 0) c = i; }
    if (a < 0 || c < 0) return;
    Body *f = &w->b[a], *g = &w->b[c]; const int x = f->x, y = f->y; f->x = g->x; f->y = g->y; g->x = x; g->y = y;
    w->who[f->y][f->x] = a; w->who[y][x] = c; f->act = g->act = -1; memset(f->kept, 0, sizeof f->kept); memset(g->kept, 0, sizeof g->kept);
}
static void report(World *w) {                                   /* the dictionaries at the end of a period */
    for (int i = 0; i < w->N; i++) {
        Body *b = &w->b[i]; Words *W = &w->out->words[i * w->p.periods + w->period]; memset(W, 0, sizeof *W); W->born = (int)b->born; W->id = b->id; W->falls = (float)sqrt(b->rm2 / (b->rn > 1 ? b->rn - 1 : 1));
        for (int c = 0; c < VC; c++) {
            W->name[c] = -1; if (c >= w->nc) continue;
            double g; const int u = name(w, b, c, &g); W->name[c] = u; W->sure[c] = (float)g; W->usual[c] = (float)b->um[c]; W->spread[c] = u >= 0 ? (float)(b->s[u][c] / b->n[u] / (var(b, c) + 1e-9)) : 9;
        }
    }
}
void v_step(World *w) {
    const Params *p = &w->p; const int N = w->N, K = w->K, turn = (int)(w->t % N);
    w->nnow = 0; w->period = (int)(w->t * p->periods / p->moments); if (w->period >= p->periods) w->period = p->periods - 1;
    /* who comes and goes */
    if (p->newcomers > 0 && w->t > 0 && w->t % p->newcomers == 0) {
        int o = p->leaves ? ri(&w->r, N) : 0; if (!p->leaves) for (int i = 1; i < N; i++) if (w->b[i].born < w->b[o].born) o = i;
        w->who[w->b[o].y][w->b[o].x] = -1; born(w, o, p->new_hands);
    }
    if (p->river && p->ferry > 0 && w->t > p->ferry_from && w->t % p->ferry == 0) ferry(w);
    for (int q = 0; q < w->npl; q++) if (--w->pl[q].left <= 0) { w->pl[q].x = w->pl[q].y = -99; w->pl[q] = open_place(w, w->pl[q].kind); }
    /* bodies: needs rise, moods drift, eyes look */
    const double a = p->mood_slow > 0 ? 1 / p->mood_slow : 0; if (a > 0) w->common += -a * w->common + sqrt(2 * a) * nf(&w->r);
    for (int i = 0; i < N; i++) {
        Body *b = &w->b[i];
        for (int k = 0; k < K; k++) { if (p->rise[k] > 0) b->need[k] = fmin(1, b->need[k] + 1 / p->rise[k]); if (b->kept[k].left > 0) b->kept[k].left--; if (b->said_left[k] > 0) b->said_left[k]--; if (b->due[k] > 0 && --b->due[k] == 0) b->need[k] = fmax(0, b->need[k] - p->eases[k]); }
        if (b->ear.left > 0) b->ear.left--;
        b->ear.fresh = 0; b->drift = .97 * b->drift + .24 * (uf(&b->r) - .5);
        if (a > 0) {
            b->own_mood += -a * b->own_mood + sqrt(2 * a) * nf(&b->r);
            b->mood = fmin(1, fmax(0, .5 + (sqrt(p->mood_shared) * w->common + sqrt(1 - p->mood_shared) * b->own_mood) / 6));
        }
        if (p->ache > 0) { const double c = 1 / p->ache_slow; b->ail += -c * b->ail + sqrt(2 * c) * nf(&b->r); b->hurts = p->ache * fmax(0, 1 + b->ail / 2); }
        sense(w, i); usual(w, b);
    }
    /* voices, all at once */
    for (int q = 0; q < N; q++) { const int i = (q + turn) % N; speak(w, i, 0); if (w->b[i].left == p->word_takes) { if (w->b[i].act == SPEAK) speak(w, i, 1); else if (w->b[i].act >= w->say) speak(w, i, 2 + w->b[i].act - w->say); } }
    for (int v = 0; v < w->nnow; v++) for (int i = 0; i < N; i++) hear(w, &w->now[v], i);
    if (p->answers > 0) for (int i = 0; i < N; i++) answers(w, i);
    if (w->out) for (int i = 0; i < N; i++) {
        const Body *b = &w->b[i]; Stats *S = stats(w, i); double top = 0;
        for (int k = 0; k < K; k++) { S->need[k] += b->need[k]; S->pressing[k] += b->need[k] > .75; S->in_sight[k] += b->near[k] >= 0; if (b->need[k] > top) top = b->need[k]; }
        S->moments++; S->free_ += top <= .75; S->discomfort += discomfort(w, b); S->near_other += b->other >= 0;
    }
    /* acts, in turn */
    for (int q = 0; q < N; q++) act(w, (q + turn) % N);
    w->t++;
    if (w->out && (w->t == p->moments || (int)(w->t * p->periods / p->moments) != w->period)) report(w);
}
void v_dictionary(const World *w, int i, float *d) {
    const Body *b = &w->b[i];
    for (int u = 0; u < VS; u++) for (int c = 0; c < VC; c++, d += 3) { d[0] = (float)b->n[u]; d[1] = (float)b->m[u][c]; d[2] = b->n[u] > 0 ? (float)(b->s[u][c] / b->n[u]) : 0; }
}
int village(const Params *p, Out *out) {
    if (p->field > FMAX || p->bodies > VB || p->kinds > VK || p->syllables > VS) return 1;
    World *w = v_new(p, out); while (w->t < p->moments) v_step(w);
    if (out && out->dictionary) for (int i = 0; i < w->N; i++) v_dictionary(w, i, out->dictionary + i * VS * VC * 3);
    if (out && out->hands) for (int i = 0; i < w->N; i++) memcpy(out->hands + i * VH * VX, w->b[i].V, sizeof w->b[i].V);
    v_free(w); return 0;
}
int v_look(const World *w, Looks *L, Spot *s) {
    for (int i = 0; i < w->N; i++) {
        const Body *b = &w->b[i]; const int k = b->act - TOWARD; Looks *l = &L[i]; memset(l, 0, sizeof *l);
        l->x = b->x; l->y = b->y; l->id = b->id; l->act = b->act; l->going = k >= 0 && k < w->K ? k : -1; l->told = b->aim_told == 1; l->to_x = l->to_y = -1; l->facing = b->gaze; l->saying = -1; l->mood = (float)b->mood;
        if (l->going >= 0) {
            const int g = l->going; if (b->near[g] >= 0) { l->to_x = w->pl[b->near[g]].x; l->to_y = w->pl[b->near[g]].y; } else if (b->kept[g].left > 0) { l->to_x = b->kept[g].x; l->to_y = b->kept[g].y; }
        }
        for (int v = 0; v < w->nnow; v++) if (w->now[v].who == i) { l->saying = w->now[v].syllable; l->what = w->now[v].babble ? VC : w->now[v].column; }
        for (int q = 0; q < w->K; q++) { l->need[q] = (float)b->need[q]; l->near[q] = b->near[q] >= 0; }
        for (int c = 0; c < VC; c++) { double g = 0; const int u = l->name[c] = c < w->nc ? name(w, b, c, &g) : -1; l->sure[c] = (float)g; l->believed[c] = u >= 0 && trusted(w, b, u, c); }
    }
    for (int q = 0; q < w->npl; q++) s[q] = (Spot){w->pl[q].kind, w->pl[q].x, w->pl[q].y, w->pl[q].left, w->pl[q].seen};
    return w->npl;
}
int village_sizes(int *a) {
    const int s[] = {sizeof(Params), sizeof(Stats), sizeof(Words), sizeof(Voice), sizeof(Choice), sizeof(Looks), sizeof(Spot), VB, VK, VS, VC, VH, VX, VPL};
    memcpy(a, s, sizeof s); return (int)(sizeof s / sizeof *s);
}
