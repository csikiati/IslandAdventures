/* The village: a small fast world in which a language can come about, and in which nobody is paid for talking.

   Bodies live in a field where springs and fruit trees come and go. They see a short way and hear a long way. Each has
     needs        that rise by themselves and are eased at a place (thirst at a spring, hunger at a tree);
     hands        that learn from relief what each act is worth                                    (the first door of paper 1);
     a dictionary that writes down what goes with each syllable it hears from others               (the second door);
     a voice      that sounds when something stands out, and says the syllable that its dictionary has for it.
   What a syllable stands for is brought to mind in whoever hears it, there where the voice came from (the third door).

   No syllable means anything beforehand, nothing in the world or in the bodies says that one should, and no relief is ever
   credited to a voice (unless `chosen` is set). Everything is a parameter. */
#ifndef VILLAGE_H
#define VILLAGE_H
#define VB 24                    /* bodies, at most */
#define VK 5                     /* kinds of places, at most */
#define VS 64                    /* syllables, at most */
#define VC (2 * VK + 1)          /* columns of a dictionary: each kind of place seen, each need felt, and the mood */
#define VH (2 * VK + 5)          /* hands: stroll, rest, toward another body, away from it, speak; toward each kind of place; take what is there */
#define VX (5 * VK + 6)          /* numbers a choice is made from */
#define VPL 160                  /* places open at once, at most */

typedef struct {
    int bodies, field, kinds, syllables;
    long moments; int periods;                    /* length of the life, and in how many equal parts it is reported */
    unsigned long long seed, mind_seed;

    /* Places. So many of each kind are open at any time. One closes when its time is over (between a half and one and a half of
       place_life) or when it is eaten empty (stock; 0: never), and another opens somewhere else. seen_by: the chance that a given
       body can see a given place at all (1: public). */
    int places[VK]; double place_life[VK]; int stock[VK]; double seen_by[VK];
    /* A need goes with a kind of place: it rises from 0 to 1 in `rise` moments (0: nobody needs this kind); one taking lowers it by `eases`. */
    double rise[VK], eases[VK];
    /* A mood: a slow feeling with no sign outside. The part mood_shared of its movement is the same in all bodies, as the weather is. */
    double mood_shared, mood_slow;

    /* The eye sees places and bodies as far as `eye` cells. A voice has the loudness exp(-d / damp) / d^2 and is heard down to `faint`;
       with mishear every other one is taken for some other syllable at that edge, and fewer the nearer it is. */
    double eye, damp, faint; int mishear;

    /* The voice. 0: none. 1: the word of the dictionary. 2: the same, but every hearer hears some syllable by chance (that somebody
       calls, and where, stays). 3: a given language: the syllable is the number of what is named, and everybody knows it. */
    int voice, deaf; long ears_from;              /* deaf: voices are made and nobody hears them; before the moment ears_from nobody does either */
    int chosen;                                   /* 1: it does not sound by itself; speaking is an act like others, taught by relief, and says what stands out most just then */
    int unsaid;                                   /* the kinds of places that nobody ever voices (one bit for each kind; 0: none) */
    double urge, stands_out; int breath;          /* what is `stands_out` of its own spreads above its usual is voiced, with the chance urge x the rest in a moment; then silence for `breath` moments */

    /* The dictionary (Olvaso's rules: what went with a word, how alike that was, and whether it can be trusted). */
    double own;                                   /* how much a body's own voice teaches it. 0: a sign that one makes oneself is no outer sign */
    double teach;                                 /* a hearing weighs loudness ^ teach */
    int look;                                     /* 1: it looks to where the voice comes from and, if it sees the caller, writes what it sees beside it; 0: it writes what is in its sight anywhere */
    double doubt, margin;                         /* a word is taken to say no more than is usual until about so much weight of hearings says otherwise; a body uses a word that says a thing by at least `margin` */
    int heed_self;                                /* 1: it says only what it would itself understand: no syllable that it would take for something else, neither as a word nor in babble */
    double alike, enough, memory;                 /* a word is trusted if its spread is under `alike` of the usual one and it was heard with the weight `enough`; beyond the weight `memory` old hearings fade */

    /* What is told. */
    int wake;                                     /* 1: what a word stands for is as if seen, there where the voice was; 0: the hands get one more number that says "told"; -1: it does not reach the hands */
    int keep, keep_seen;                          /* how many moments a told place is kept in mind, and one that was seen */
    int hearsay;                                  /* 1: what is only told stands out like what is there, and is passed on */

    /* The hands (ELEMER's relief teacher). */
    double eta, gamma, trace, temp; int stroll, relief[VB];     /* relief: 1 credited to the acts, 2 at random */

    /* The village. */
    int river; long ferry, ferry_from;            /* 1: a river runs through the middle that nobody crosses, sees or hears across; every `ferry` moments one body from each bank changes sides (0: never), from the moment ferry_from on */
    int leaves;                                   /* who goes when a new one comes. 0: the one that has been there longest, so that all stay equally long; 1: one drawn by lot */
    long newcomers; int new_hands;                /* every so many moments the body that has been there longest goes and a new one comes, with an empty dictionary and hands that know nothing (new_hands 1) or the hands of the one that went (0) */
    long still_from;                              /* from this moment on nothing is written in any dictionary (-1: never) */
    long log_from; int log_voices, log_choices;   /* from this moment on so many voices and choices are recorded */
} Params;

typedef struct {                                  /* one body, one period: sums over the moments */
    double moments, need[VK], pressing[VK], free_, discomfort, near_other, in_sight[VK];
    double takes[VK], seen_go[VK], told_go[VK], told_found[VK], told_vain[VK], chosen;
    double voiced[VC], babbled[VC], heard, heard_seen, evoked;
    double misheard;                              /* hearings that were written down under another syllable than was said */
    double lessons[VC], written[VC], company[VC]; /* hearings that were written down, by what the caller named: how many, with how much weight, and how much of what was named the hearer had itself */
} Stats;

typedef struct {                                  /* the dictionaries at the end of a period, one body */
    int name[VC], born, id;                       /* the syllable it has for each column (-1: none), and when this body came */
    float sure[VC], usual[VC], spread[VC];        /* how surely that syllable says it (0: no more than usual, 1: always), what is usual, and its spread in the usual one */
} Words;

typedef struct { int t; short who, column, syllable, babble, x, y; } Voice;
typedef struct { int t; short who, act; int id, open, told; float discomfort, x[VX]; } Choice;

typedef struct {
    Stats *stats;                                 /* [bodies][periods] */
    Words *words;                                 /* [bodies][periods] */
    double *told;                                 /* [periods][VC + 1][VC + 1]: what a caller named (last row: babble) against what a hearer took it for (last column: nothing), where the hearer did not see it itself */
    float *dictionary;                            /* [bodies][VS][VC][3]: weight, mean, spread, at the end of the life */
    float *hands;                                 /* [bodies][VH][VX] */
    Voice *voices; Choice *choices; long nvoices, nchoices;
} Out;

/* A whole life. Returns 1 if something is larger than the limits above. */
int village(const Params *p, Out *out);

/* Or moment by moment, to be watched. */
typedef struct World World;
typedef struct {                                  /* what can be seen of one body, and of one place */
    int x, y, id, act, going, told, to_x, to_y;   /* act: the hand in use; going: the kind it is on its way to (-1); told: 1 because it was told; to: where it is going (-1) */
    int saying, what;                             /* the syllable of this moment (-1), and what it names (VC: babble) */
    float need[VK], mood; int near[VK], name[VC], believed[VC]; float sure[VC];      /* its word for each column, whether it would believe it, and how surely the word says it */
} Looks;
typedef struct { int kind, x, y, left; unsigned seen; } Spot;
World *v_new(const Params *p, Out *out);          /* out may be NULL */
void v_step(World *w);
long v_time(const World *w);
int v_look(const World *w, Looks *bodies, Spot *spots);         /* returns the number of places */
void v_dictionary(const World *w, int body, float *d);          /* [VS][VC][3] */
void v_free(World *w);
#endif
