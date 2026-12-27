/* The village as the page needs it: one set of numbers, a village, and the same village deaf beside it. */
#include "../src/village.c"
static Params P; static Looks LOOKS[VB]; static Spot SPOTS[VPL]; static double SUM[2];
Params *p_params(void) { return &P; }
Looks *p_looks(void) { return LOOKS; }
Spot *p_spots(void) { return SPOTS; }
double *p_sums(void) { return SUM; }                             /* the discomfort of the village and of its twin, added up since the last p_run */
World *p_new(void) { return v_new(&P, 0); }
void p_free(World *w) { v_free(w); }
void p_change(World *w) { w->p = P; }                            /* the same village goes on under other numbers */
void p_run(World *w, World *twin, int n) {
    SUM[0] = SUM[1] = 0;
    for (int k = 0; k < n; k++) {
        v_step(w); v_step(twin);
        for (int i = 0; i < w->N; i++) { SUM[0] += discomfort(w, &w->b[i]) / w->N; SUM[1] += discomfort(twin, &twin->b[i]) / twin->N; }
    }
}
int p_look(World *w) { return v_look(w, LOOKS, SPOTS); }
int p_time(World *w) { return (int)v_time(w); }
