/* Meadow: a small, fast world for ELEMER's hands (and, if asked, two of its vocabularies).
   The rules of the hands are those of Clients/elemer/elemer/elemer_grid.py, kind 8 and 9 (what the hands see, the two teachers, how
   relief is credited, the lasting aim). The world is not Clawfield but a plain meadow set by Clawfield's own numbers: how far
   water is, how fast a mouth dries and a stomach empties, how long day and night are. Nothing in it is fitted to a result. */
#ifndef MEADOW_H
#define MEADOW_H
#define MB 6            /* bodies in a world */
#define MH 17           /* hands: the sixteen, and Press (only where a lamp can be pressed) */
#define ND 134          /* numbers a choice is made from, at most */
typedef struct {
    int bodies, sessions, session_len, day, night_from, night_to;
    unsigned long long seed, mind_seed;
    /* who teaches: 0 the world's answer only; 1 and relief; 2 and relief credited at random. `change_at`: from this session on, relief2 */
    int relief[MB], relief2[MB], change_at;
    double trace, gamma, eta, relief_weight, w_lr, temp, need_power, mouth_felt;
    /* the yardstick of relief: 0 the body's own (each fall in discomfort against the usual ones of this body, cut off at 3 of their spreads), else a fixed one:
       the fall itself, times fixed_unit, with nothing taken off and no cut */
    double fixed_unit;
    int offered;                                 /* 1: a hand that goes toward (or away from) something can only be chosen when that something is in sight */
    int plain;                                   /* 1: one more number is seen: is there water in sight at all (1 or 0)? */
    int persist, fill_limit, water_senses;       /* a lasting aim; a full body cannot drink; hands that feel water and fruit in reach */
    /* the mouth as a sense */
    int mouth_sensed; double mouth_true[MB];
    /* feeling: how much of the thirst is felt (gain) and how blurred it reaches the hands (spread, in raw units) */
    double thirst_gain[MB], thirst_blur[MB]; int gain_from;
    /* company: how tense another body within two cells makes (0.6 in every ELEMER up to kind 8; negative: how calm) */
    double company[MB];
    /* a lamp: 0 no lamp at all; 9 one that is never lit; 1 lit by the clock (lamp_for of every lamp_every moments); 2 by the body's real need, put out
       by pressing, then dark for lamp_every moments; 3 by the need, goes out by drinking; 4 as 3 but not unpleasant; 5 by the next body's need,
       out when that one drinks; 6 lit by the clock, put out by pressing only while the need is lamp_need or more; 7 the same, only while it is less.
       annoy: how unpleasant a lit lamp is felt */
    int lamp[MB], lamp_from, lamp_to; double lamp_annoy, lamp_need; int lamp_every, lamp_for;
    /* reading: 1: the belly's and the mouth's vocabularies read the felt states */
    int read_belly, read_mouth;
    int known, mouth_hidden, felt_hidden;           /* the third door: what is read of thirst reaches the hands; the mouth's tale, or thirst itself, does not */
    /* the third door, another way: `wakes`: what a trusted word means of thirst is felt, if it is more than the thirst that is there (and presses, and can be eased).
       From session `keep_from` on the dictionary is closed: words are heard and read, and no longer written. */
    int wakes, keep_from;
    int deeds;                                      /* 1: two more vocabularies hear nothing but the body's own hands: how much of what it did lately was going to water, and how much drinking */
    /* a silent lesson: before session `lesson_to` the bodies are held (no act is possible; water comes at random times, food when the stomach is half empty). In the sessions
       from `silent_from` to before `silent_to` the mouth's sign is silent. From `test_from` on nothing is learned and the sign tells everybody another mouth's tale. */
    int lesson_to, silent_from, silent_to, test_from;
    double other_noise;                             /* unrelated discomforts: weather (1 as in Clawfield) */
    int water_springs, water_ponds, fruit_trees, rocks;
    int log_body; long log_n;                       /* if log_n > 0: felt, awake, mouth, belly of one body, for replays */
} Params;
typedef struct {     /* one body, one session */
    double go[2], go_mouth[2], drink[2], drink_mouth[2], eat[2], go_slow[2], go_drift[2], drink_slow[2], drink_drift[2], eat_slow[2], away_tense[2], press[2];
    double says_go, says_go_mouth, says_walk, says_drink, says_drink_mouth, says_eat, says_away, says_toward_body, says_press, answer_go, answer_drink;
    double says_go_felt, says_go_echo, says_drink_felt, says_drink_echo, goes_with;
    double says_all, pressing, thirsty, dry, hungry, thirst_mean, need_mean, hunger_mean, disc, near2, seen, lamp_on, tension;
    double go_acts, drink_acts, x2, drinks, eaten, presses, acts, toward_body, away_body, water_reach, food_reach;
    double wait_med; int waits;
    double read_thirst, read_thirst_mid, read_hunger, read_slow, n_thirst, n_hunger, n_slow;
    double go_known[2], drink_known[2], go_both[2], says_go_known, says_go_f, says_go_k, go_trade[4], eat_trade[4];
    double parched, felt_all, woken, press_thirst[2], press_slow[2], press_drift[2];
    double go_dry, go_wet, drink_dry, drink_wet, own_dry, own_wet; int n_go_dry, n_go_wet, n_drink_dry, n_drink_wet;
    int n_go, n_drink, n_eat;
    double deed_go, deed_drink, deed_go_slow, deed_drink_slow, n_deed, n_deed_slow, n_dc, dm[7], dc[28];     /* what is read from own deeds, and the sums from which thirst and the six counts are correlated */
    double unit, ease, cut, net_drink; int n_ease;         /* the body's yardstick at the end of the session; the fall credited to a drink, and how often it was cut off; relief's net word for drinking at the water */
} Stats;
int meadow_run(const Params *p, Stats *out /* [bodies][sessions] */, float *log);
#endif
