/* One Olvasó vocabulary (endolexis.toyworld.olvaso.Olvaso with the settings ELEMER's minds use), in C.
   It is a port, not a new model: the same rules in the same order, so that a life can be read some hundred times faster. */
#ifndef READER_H
#define READER_H
#define RD_LAGS 61
#define RD_WIN 6
#define RD_CAND 256
typedef struct {
    int ns, nf_in, nf, max_words, grow_to, n_words;
    double radius, consistency, fit, doubt_limit, doubt_memory, memory, adapt, salience, room;
    int min_count, min_episodes, episode_gap, doubt_min, min_occasions, recur;
    long t, n_seen;
    double sn, *smean, *sm2, fn, *fmean, *fm2, an, *amean, *am2, *base; int has_base;
    double *sbuf; int nbuf;                             /* the last RD_WIN sensed z-vectors, oldest first */
    double *cent; double *cnt, *mean, *m2, *dn, *dmean, *dvar;  /* [word][lag][felt] */
    int *occ, *occ_last, *alive, *uses, *episodes; long *last_seen;
    int hist[RD_LAGS], nhist;                           /* most recent first */
    double *cand_c; int cand_occ[RD_CAND], cand_used[RD_CAND]; long cand_last[RD_CAND]; int has_cand;
    int crowded, unplaced, sensed_word, last_born, retired;
    double *fz, *err; int *read, *best_lag;
    int ask, why;                                       /* see rd_life_why */
} Reader;
Reader *rd_new(int ns, int nf, int words, double radius);
void rd_free(Reader *r);
void rd_live(Reader *r, const double *sensed, const double *felt);          /* fills r->read (-1 unread, -2 disregarded) */
void rd_sleep(Reader *r, const double *felt);
/* the same as rd_live with the dictionary closed: words are recognised and read, and nothing is learned */
void rd_listen(Reader *r, const double *sensed, const double *felt);
/* what the words heard lately say of felt state k, whether or not it fits what is felt now: the meaning (in raw units) of the trusted word that means the most definite thing.
   Returns 0 if no word heard lately is trusted about it. */
int rd_called(const Reader *r, int k, double *raw);
void rd_wake(Reader *r);                                                     /* housekeeping at waking, without merging */
/* a whole life: X [n][ns], F [n][nf], awake [n]; out [n][nf]: 1 where the level or the change of a felt state is read */
void rd_life(Reader *r, long n, const double *X, const double *F, const unsigned char *awake, unsigned char *out);
/* the same for one felt state k, with the reason it is not read. 0 read; 1 no word heard lately means anything near it; 2 one does, but means too many
   things; 3 one does and is steady, but is doubted (what it means has moved, or it is too young); 4 what is trusted does not fit. 9 asleep.
   z [n]: the state as the reader feels it (in its own softened spreads) */
void rd_life_why(Reader *r, long n, const double *X, const double *F, const unsigned char *awake, int k, unsigned char *why, float *z);
#endif
