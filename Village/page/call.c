/* Two bodies that share each other's needs, as the page call.html needs them: one pair that is watched, and pairs that only live and are asked. */
#include "../src/village.c"
#define LOG 30000                                                /* choices kept between two askings */
typedef struct { World *w; Stats stats[2]; Words words[2]; double told[(VC + 1) * (VC + 1)]; Choice choices[LOG]; Out out; } Pair;
static Pair PAIR[2]; static Params P; static Looks LOOKS[VB]; static Spot SPOTS[VPL]; static double SUM[1], ASKED[12];
Params *p_params(void) { return &P; }
Looks *p_looks(void) { return LOOKS; }
Spot *p_spots(void) { return SPOTS; }
double *p_sums(void) { return SUM; }                             /* the mean discomfort since the last p_run */
double *p_asked(void) { return ASKED; }
void p_new(int q) {
    Pair *a = &PAIR[q]; if (a->w) v_free(a->w);
    a->out = (Out){.stats = a->stats, .words = a->words, .told = a->told, .choices = a->choices}; a->w = v_new(&P, &a->out);
}
void p_change(int q) { PAIR[q].w->p = P; }                       /* the same pair goes on under other numbers */
void p_run(int q, int n) {
    World *w = PAIR[q].w; double s = 0;
    for (int k = 0; k < n; k++) { v_step(w); for (int i = 0; i < w->N; i++) s += discomfort(w, &w->b[i]) / w->N; }
    SUM[0] = s / n;
}
int p_look(int q) { return v_look(PAIR[q].w, LOOKS, SPOTS); }
int p_time(int q) { return (int)v_time(PAIR[q].w); }
/* What told_for in measures.py asks. Of the choices since the last asking where a body stood at the water (0), the fruit (1), a flower (2) and did not need it itself: how likely would its hands, as they are now, say the
   word for it, if the other's thirst (0), its hunger (1) were a spread above its usual (0), a spread below (1)? ASKED[word][need][above, below]. Returns how many choices were asked */
int p_ask(int q) {
    Pair *a = &PAIR[q]; const World *w = a->w; const int K = w->K, o = 5 * K + 6, nx = w->nx, nh = w->nh; int all = 0;
    memset(ASKED, 0, sizeof ASKED);
    for (int k = 0; k < 3; k++) {
        int bodies = 0;
        for (int i = 0; i < w->N; i++) {
            int m = 0; double s[4] = {0};
            for (long c = a->out.nchoices - 1; c >= 0 && m < 4000; c--) {
                const Choice *h = &a->choices[c]; if (h->who != i || h->x[5 * k + 3] <= 0 || (k < 2 && h->x[5 * k] >= 0)) continue;
                double e[VH]; m++;
                for (int g = 0; g < nh; g++) if (h->open >> g & 1) { e[g] = 0; for (int j = 0; j < nx; j++) e[g] += w->b[i].V[g][j] * h->x[j]; }
                for (int j = 0; j < 2; j++) for (int v = 0; v < 2; v++) {
                    double sum = 0, one = 0, mx = -1e9, f[VH];
                    for (int g = 0; g < nh; g++) if (h->open >> g & 1) { f[g] = e[g] + w->b[i].V[g][o + j] * ((v ? -1 : 1) - h->x[o + j]); if (f[g] > mx) mx = f[g]; }
                    for (int g = 0; g < nh; g++) if (h->open >> g & 1) { const double y = exp((f[g] - mx) / w->p.temp); sum += y; if (g == w->say + k) one = y; }
                    s[2 * j + v] += one / sum;
                }
            }
            all += m; if (m < 50) continue;
            bodies++; for (int j = 0; j < 4; j++) ASKED[4 * k + j] += s[j] / m;
        }
        for (int j = 0; j < 4; j++) ASKED[4 * k + j] /= bodies ? bodies : 1;
    }
    a->out.nchoices = 0; return all;
}
