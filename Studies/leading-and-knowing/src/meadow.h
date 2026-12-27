/* Meadow: a small, fast world for ELEMER's hands (and, if asked, two of its vocabularies).
   The rules of the hands are those of Clients/elemer/elemer/elemer_grid.py, kind 8 and 9 (what the hands see, the two teachers, how
   relief is credited, the lasting aim). The world is not Clawfield but a plain meadow set by Clawfield's own numbers: how far
   water is, how fast a mouth dries and a stomach empties, how long day and night are. Nothing in it is fitted to a result. */
#ifndef MEADOW_H
#define MEADOW_H
#define MB 6            /* bodies in a world */
#define MH 17           /* hands: the sixteen, and Press (only where a lamp can be pressed) */
#define ND 132          /* numbers a choice is made from, at most */
typedef struct {
    int bodies, sessions, session_len, day, night_from, night_to;
    unsigned long long seed, mind_seed;
    /* who teaches: 0 the world's answer only; 1 and relief; 2 and relief credited at random. `change_at`: from this session on, relief2 */
    int relief[MB], relief2[MB], change_at;
    double trace, gamma, eta, relief_weight, w_lr, temp, need_power, mouth_felt;
    int persist, fill_limit, water_senses;       /* a lasting aim; a full body cannot drink; hands that feel water and fruit in reach */
    /* the mouth as a sense */
    int mouth_sensed; double mouth_true[MB];
    /* feeling: how much of the thirst is felt (gain) and how blurred it reaches the hands (spread, in raw units) */
    double thirst_gain[MB], thirst_blur[MB]; int gain_from;
    /* company: how tense another body within two cells makes (0.6 in every ELEMER up to kind 8; negative: how calm) */
    double company[MB];
    /* a lamp: 0 no lamp at all; 9 one that is never lit; 1 lit by the clock (lamp_for of every lamp_every moments); 2 by the body's real need, put out
       by pressing, then dark for lamp_every moments; 3 by the need, goes out by drinking; 4 as 3 but not unpleasant; 5 by the next body's need,
       out when that one drinks. annoy: how unpleasant a lit lamp is felt */
    int lamp[MB], lamp_from, lamp_to; double lamp_annoy, lamp_need; int lamp_every, lamp_for;
    /* reading: 1: the belly's and the mouth's vocabularies read the felt states */
    int read_belly, read_mouth;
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
    int n_go, n_drink, n_eat;
} Stats;
int meadow_run(const Params *p, Stats *out /* [bodies][sessions] */, float *log);
#endif
