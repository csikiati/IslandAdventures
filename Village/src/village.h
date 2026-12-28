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
#define VH (4 * VK + 7)          /* hands: stroll, rest, toward another body, away from it, speak; toward each kind of place; take what is there; look to where a voice came from; say each thing that there is a word for */
#define VX (7 * VK + 8)          /* numbers a choice is made from */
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
    double alone[VK];                             /* the chance that one gets something there by itself, at each try. With another body within reach of the same place it is certain. 1: nobody needs anybody; 0: a well whose rope needs two */
    long alone_from;                              /* before this moment everybody gets it alone, and from then on as `alone` says (0: from the beginning) */
    /* What the others need can press as well: beside its own discomfort a body has `share` times the mean discomfort of the others (share_sight 1: of those in its sight only).
       feel 1: how much they need of each kind is also among the numbers that it chooses by. hear_need 1: a word for a need, heard from another and used, is such a number for `keep` moments.
       face 1: a need shows in the face, as far as the eye sees, and nowhere else. Then `feel` gives only the needs of those in its sight, and what goes with a word is not the hearer's own need but the one in the face of the caller. */
    double granted; int granted_after;            /* a box to learn asking in: whoever says the word for a need of its own is eased of it with this chance, so many moments later. Nobody does it; the world does. While one
                                                     grant is under way another ask changes nothing (0: an ask is worth what the others make of it) */
    double share; int share_sight, feel, hear_need, face; long share_until;     /* share_until: from this moment on nothing is shared any more, though the numbers stay (0: never) */
    /* An ache: a discomfort that comes and goes for no reason and that nothing eases, `ache` on average and half of that up and down, slower or faster (ache_slow, in moments), in each body for itself. It is a part of its
       discomfort like its needs, and is shared like them. Nothing tells the hands of it. (0: none) */
    double ache, ache_slow;
    /* A mood: a slow feeling with no sign outside. The part mood_shared of its movement is the same in all bodies, as the weather is. */
    double mood_shared, mood_slow;

    /* The eye sees places and bodies as far as `eye` cells. A voice has the loudness exp(-d / damp) / d^2 and is heard down to `faint`;
       with mishear every other one is taken for some other syllable at that edge, and fewer the nearer it is. */
    double eye, damp, faint; int mishear;
    double gaze, around;                          /* gaze 0: it sees all around, as far as `eye`. Otherwise so far only within so many degrees to either side of where its eyes are turned (the way of its last step, or of its last
                                                     look), and to the other sides only as far as `around` */

    /* The voice. 0: none. 1: the word of the dictionary. 2: the same, but every hearer hears some syllable by chance (that somebody
       calls, and where, stays). 3: a given language: the syllable is the number of what is named, and everybody knows it. */
    int voice, deaf; long ears_from, ears_until;  /* deaf: voices are made and nobody hears them; before the moment ears_from nobody does either, nor from ears_until on (0: for ever) */
    int chosen;                                   /* 1: it does not sound by itself; speaking is an act like others, taught by relief, and says what stands out most just then. 2: every word is an act of its own, and can be
                                                     done when what it names is so: a place within reach, a need or a mood above its usual. 3: the same, and any word can be said at any time */
    long free_from;                               /* chosen 2: from this moment on any word can be said at any time (0: never) */
    int word_takes;                               /* how many moments the act of speaking takes. The voice sounds in the first. (A stroll takes `stroll`) */
    double price; long price_from; int price_later;       /* a voice dries the mouth: every word raises the thirst of the one that says it by so much (from the moment price_from on). price_later 1: not at once; it is
                                                     taken off what the next drink eases */
    int price_as;                                 /* 0: the price is taken and felt. 1: taken, and the hands do not feel that the word took it. 2: felt, as if it were taken, and not taken */
    double effort;                                /* another price, from the same moment on: every word is felt as so much discomfort, once, whatever one needs. It does no harm */
    int priced;                                   /* the words that cost something: one bit for each column, as in `unsaid`; 0: all */
    int unsaid;                                   /* what nobody ever voices: one bit for each column, first the kinds of places and then the needs (needs only where words are acts, chosen 2 or 3); 0: nothing */
    double urge, stands_out; int breath;          /* what is `stands_out` of its own spreads above its usual is voiced, with the chance urge x the rest in a moment; then silence for `breath` moments */

    /* The dictionary (Olvaso's rules: what went with a word, how alike that was, and whether it can be trusted). */
    double own;                                   /* how much a body's own voice teaches it. 0: a sign that one makes oneself is no outer sign */
    double teach;                                 /* a hearing weighs loudness ^ teach */
    int look;                                     /* 1: it looks to where the voice comes from and, if it sees the caller, writes what it sees beside it; 0: it writes what is in its sight anywhere.
                                                     2: looking is an act of the hands, taught by relief like the others: while a voice is in the ear a body can turn to where it came from, and what it then sees there it
                                                     writes. A voice that it does not turn to teaches it nothing */
    int echo, blank;                              /* look 2: so many moments a voice stays in the ear; blank 1: a look that is too far to see anybody is written down too, as nothing there */
    double doubt, margin;                         /* a word is taken to say no more than is usual until about so much weight of hearings says otherwise; a body uses a word that says a thing by at least `margin` */
    int heed_self;                                /* 1: it says only what it would itself understand: no syllable that it would take for something else, neither as a word nor in babble */
    double alike, enough, memory;                 /* a word is trusted if its spread is under `alike` of the usual one and it was heard with the weight `enough`; beyond the weight `memory` old hearings fade */

    /* What is told. */
    int wake;                                     /* 1: what a word stands for is as if seen, there where the voice was; 0: the hands get one more number that says "told"; -1: it does not reach the hands */
    int keep, keep_seen;                          /* how many moments a told place is kept in mind, and one that was seen */
    int hearsay;                                  /* 1: what is only told stands out like what is there, and is passed on */

    /* The hands (ELEMER's relief teacher). */
    double eta, gamma, trace, temp; int stroll, relief[VB];     /* relief: 1 credited to the acts, 2 at random, 0 none */
    double answers;                               /* ELEMER's other teacher, which knows nothing of needs: how much the world has answered an act, that is, how much of what is seen is other three moments later, against what is
                                                     usual. 0: none; otherwise how much its say weighs beside that of relief */

    /* The village. */
    int river; long ferry, ferry_from;            /* 1: a river runs through the middle that nobody crosses, sees or hears across; every `ferry` moments one body from each bank changes sides (0: never), from the moment ferry_from on */
    int leaves;                                   /* who goes when a new one comes. 0: the one that has been there longest, so that all stay equally long; 1: one drawn by lot */
    long newcomers; int new_hands;                /* every so many moments the body that has been there longest goes and a new one comes, with an empty dictionary and hands that know nothing (new_hands 1) or the hands of the one that went (0) */
    long still_from;                              /* from this moment on nothing is written in any dictionary (-1: never) */
    long log_from; int log_voices, log_choices;   /* from this moment on so many voices and choices are recorded */
} Params;

typedef struct {                                  /* one body, one period: sums over the moments */
    double moments, need[VK], pressing[VK], free_, discomfort, near_other, in_sight[VK];
    double takes[VK], vain[VK], seen_go[VK], told_go[VK], told_found[VK], told_vain[VK], chosen;
    double voiced[VC], babbled[VC], heard, heard_seen, evoked;
    double misheard;                              /* hearings that were written down under another syllable than was said */
    double offered, offered_near, looks, looks_near, looks_found;   /* choices with a voice in the ear, and from within the eye's reach; looks to a voice, to a near one, and with some place found there */
    double at[VK], call_at[VK], calls;            /* choices made within reach of a place of each kind, in how many of them it spoke, and all choices of speaking */
    double lessons[VC], written[VC], company[VC]; /* hearings that were written down, by what the caller named: how many, with how much weight, and how much of what was named the hearer had itself */
} Stats;

typedef struct {                                  /* the dictionaries at the end of a period, one body */
    int name[VC], born, id;                       /* the syllable it has for each column (-1: none), and when this body came */
    float sure[VC], usual[VC], spread[VC];        /* how surely that syllable says it (0: no more than usual, 1: always), what is usual, and its spread in the usual one */
    float falls;                                  /* what its hands measure a relief against: the spread of all falls of its discomfort from one choice to the next since it was born */
} Words;

typedef struct { int t; short who, column, syllable, babble, x, y; } Voice;
typedef struct { int t; short who, act; int id, open, told; float discomfort, need[VK], x[VX]; } Choice;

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
    int x, y, id, act, going, told, to_x, to_y, facing;   /* facing: 0 up, then clockwise; act: the hand in use; going: the kind it is on its way to (-1); told: 1 because it was told; to: where it is going (-1) */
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
