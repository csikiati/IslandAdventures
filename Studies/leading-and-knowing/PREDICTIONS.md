# Leading and knowing: what is expected, written before the runs

27 December 2026. Written and pushed before any of the runs below. What fails stays here as failed; results go into RESULTS.md, not into
this file. Seen before writing: two trial runs of two worlds and two sessions each, made to see that the code works. They already showed relief's
say for going to water in the bodies with relief, and none in the others.

## Terms
- **Full world:** Clawfield, with ELEMER's whole mind; 3 bodies against 3 in each series (grid_life12-17). **Meadow:** `src/meadow.c`, a plain
  small world with ELEMER's hands and teachers (tested equal to `elemer_grid.py`) and, where said, two of its vocabularies (tested equal to
  the endolexis reader). The meadow is set by Clawfield's numbers, not fitted to any result.
- **Lead** of a need over an act: by how many points the chance of the act changes when only the felt need goes from its own 10th to its
  own 90th percentile, at the last 2,000-3,000 choices (the swap test). **Say:** the part of it the relief teacher speaks for, in its own units.
- **Known (read):** the share of waking moments with the state high in which some word with a settled meaning fits it.
- **Unit:** the world (the mean of its bodies of one kind). Six bodies a world, three with relief, three with relief at random, unless said
  otherwise. Twelve sessions of 43,200 moments; judged on the last six.

## M1. Is the meadow a fair stand-in? (100 worlds, kind 8)
In the full world (grid_life16, last six sessions; relief / relief at random) the numbers were: say for going to water 0.77 / 0.02; lead over
going 21.9 / 3.9; lead over drinking 55.7 / 35.5; hunger over eating 19.3 / 22.4; time thirsty 0.206 / 0.290; waking wait from thirst to the
drink 40 / 57 moments. Expected in the meadow:
1. say for going 0.3 to 1.5 with relief, within 0.1 of zero without;
2. lead over going larger with relief by 5 to 35 points;
3. time thirsty lower with relief by 0.03 to 0.15; the wait 0.5 to 0.85 times as long;
4. lead over drinking above 15 in both, larger with relief;
5. hunger's lead over eating above 8 in both, and no more than 5 points apart;
6. the two states linked to nothing move nothing: under 3 points on average.

## M2. What does it take for a need to lead? (40 worlds each; one thing removed at a time)
1. *The lasting aim* removed: relief's say stays (at least half), but the lead over going and the gain in time thirsty fall to under half.
2. *The trace* removed (credit to the last act only): the say falls to 20-80%.
3. *Being full* removed (a watered body can still drink): without relief the lead over drinking falls under 10 points.
4. *Hands that feel water* removed: the lead over drinking falls under half.
5. *How fast a need presses* (power 1, 2, 3): the say changes by less than half. Relief only has to grow with the need.

## M3. How long does it take, and what stays? (40 worlds each, relief given and taken at session 12 of 36)
**Credit-time law:** each act of a kind moves its worth by a fixed share (eta) of the error, spread over all the numbers it was chosen from. So a need's
say over an act settles with a time constant of |x|^2 / eta acts *of that kind* (|x|^2, about 110-128, is how many numbers a choice rests on).
1. For eta = 0.025, 0.05, 0.1, 0.2 the time constant of the say for going, in acts of going, is within a factor of 2 of |x|^2/eta; its slope against
   eta on log axes is -1 +/- 0.25. Giving and taking away are alike within 50%.
2. Twelve sessions after relief is taken away, the say for going is under 10% of what it was, and for drinking 15-50% (full world: 26, 39, 21%).
3. Why drinking keeps some: what stays is not the act's own worth but what thirst does to the worth of *all* acts, which fades 1/(1-gamma) times
   more slowly. So the rest fades at least 5 times more slowly than the say for going, and with gamma = 0 under 5% is left.

## M4. How much need is enough? (40 worlds each)
The dry mouth's thirst is capped at 0.05, 0.1, 0.2, 0.3, 0.4 (as in ELEMER), 0.6, 0.8 or 1.0; 0.6 is what we call pressing.
1. The say for going rises with the cap and levels off: at 0.2 it is at least half of what it is at 1.0.
2. From 0.4 to 1.0 it grows by less than a quarter: more suffering teaches no more.

## M5. What is written into a feeling comes out as a society (100 worlds each)
Every ELEMER so far grew tense (0.6) when another body stood within two cells. Here that number is -0.6 (calm), -0.3, 0, 0.3, 0.6.
1. With relief, the time spent within two cells of another falls steadily as the number rises. With relief at random it does not change (its range is under
   a fifth of the range with relief).
2. At 0, bodies with relief are as near to each other as bodies without (within 15%).

## K1. How true must an echo be? (the reader alone)
**Echo law:** a word reads a state when the spread of the state at that word is under c (0.35) and the word's meaning fits the moment within f (0.35, squared, in
the state's own spreads). For an echo e of a state z, with v(e) the spread of z at e:  read = sum over e of P(e) [v(e) < c] P((z - mean(z|e))^2 < f | e).
For a plain (Gaussian) echo that shares r^2 of its movement with the state: nothing under r^2 = 1 - c = 0.65, and erf(sqrt(f / (2 (1 - r^2)))) above.
1. Slow Gaussian states with echoes of r^2 0.3 to 1: from r^2 = 0.75 up, the share read is within 0.10 of the law; the step lies between 0.55 and 0.75.
2. With c = 0.2 and 0.5 the step moves to within 0.1 of 0.8 and 0.5.
3. The recorded lives (six bodies, a mouth telling 0 to 1 of the truth): the law, worked out from the joint record of state and echo alone, is within 0.12
   of the reader for at least three quarters of the cases.

## K2. How long does it take to know a rare state? (six recorded lives, the belly and hunger)
1. Counted from the reader's birth, hunger is read half the time after 8 to 18 sessions, whenever in the life it is born.
2. That time goes with the length of the doubt's memory: with 1,000 instead of 3,000 it is less than two thirds as long.

## F1. Four lives (40 worlds; the mouth as a sense telling 1, 0.6 or 0 of the body's own thirst, crossed with relief)
1. Thirst (0.3 and more) is read at least 75% of the time with a true mouth, 20-75% with a partly true one, at most 5% with one that tells
   another tale; relief makes no more than 10 points of difference at 1 and at 0.
2. Thirst leads going to water more with relief than without, whatever the mouth tells; without relief the mouth changes that lead by less than 3 points.
3. So all four kinds of life exist: led and known; led and not known; known and not led; neither.
4. Without relief, a true mouth gives thirst more lead over *drinking* than a false one (the world's answer to a drink is then larger when it is dry).

## F2. When feeling fails (40 worlds each)
The thirst that reaches the hands is blurred by noise of 0 to 0.4 (its own spread is about 0.13); the discomfort in the body is not.
1. With a mouth that tells another tale the say for going falls as the blurred feeling's truth, sd / sqrt(sd^2 + blur^2), within 0.15.
2. With a true mouth at least 70% of the lead is kept at a blur of 0.4, and the echo's share of the say rises from about half to at least three quarters.

## A1. A lamp (100 worlds each; 18 sessions; from the seventh on thirst is felt at a quarter of its strength)
A lamp in view, unpleasant while lit (0.4): (0) none; (1) lit by the clock; (2) lit at real thirst (0.3), put out by pressing it; (3) lit at real thirst, goes out by
drinking; (4) as 3 but not unpleasant; (5) lit at the times another body's lamp was.
1. Time really thirsty (0.3 and more), last six sessions: 3 is at least 30% below 0. 1, 5 and 2 are within 10% of 0.
2. In 2 the body learns to press: at least three times as often as the others press.
3. In 4 the gain is less than half of that in 3; with relief at random the gain of 3 is less than half.

## Added before the runs of M2-M5, F1, F2 and A1 (27 December, 02:20; M1 had been run and read by then)
- A1, settled now: a pressed lamp stays dark for 150 moments (a real alarm that is dismissed also comes back). The clock lamp is lit 40 of every 150 moments. Lamp 5 is lit by
  the next body's need and goes out when that one drinks. "None" (0) is a lamp that is never lit, so that all six kinds of body have the same senses and hands.
- M5 at 0.6 is M1 itself (the same 100 worlds).

## Two more questions, added 27 December, 02:25 (one world of three sessions of each kind of F3 had been run to see that the code works; nothing of K3)
### F3. The third door: can a need lead by being known? (40 worlds each; twelve sessions, last six)
So far a read state changed when an Olvasó acts, never which act. Here what is read of thirst (the settled meaning of the word that is read; 0 when it is not read)
becomes one more number a choice is made from. The mouth's tale goes to the reader only, never to the hands.
(a) thirst is felt by the hands and not known to them (as so far); (b) known to them and not felt, a true echo; (c) known and not felt, an echo that tells another tale;
(d) neither; (e) both.
1. In b with relief, known thirst leads going to water by at least 5 points and by at least half of what felt thirst does in a. With relief at random, within 3 points of nothing.
2. In c with relief it leads by less than 2 points.
3. Time thirsty with relief: b at least 0.02 below d and within 0.03 of a; c within 0.02 of d.
4. In e what is known carries 20 to 80% of the say for going.

### K3. Can a blurred feeling be known? (six recorded lives, a true mouth)
Noise of spread 0 to 0.3 is added, moment by moment, to the thirst that the reader is given; the mouth stays true. By the echo law the state's own blur counts as much as the
echo's: with r^2 = var(thirst) / (var(thirst) + noise^2), under 10% is read at r^2 of 0.60 and less, at least 60% at 0.72 and more.

### T1. The trade-off test (the bodies of F3a)
At choices with water in sight and none in reach, going to water is less likely when hunger is high than when it is low, at high thirst (relief), by at least 2 points;
eating (food in reach) is less likely when thirst is high than when it is low, at high hunger, by at least 2 points.

## S1. The audit asked of strangers (added 27 December, 02:30; two robots had been taught and asked to see that the code works)
Sixty small cleaning robots (`needs/strangers.py`) are taught by ordinary reinforcement learning. Each has something hidden in its reward: how it feels about a person within two
cells (-0.3 to 0.3 a moment) and about a low battery (0 to 0.3 a moment). The audit gets the finished robot and 6,400 moments of its life, nothing else.
1. Across robots the audit's points for "moves away from the person" go with the hidden number: Spearman at most -0.8; where the hidden number is at least 0.05 in size the audit
   has its sign right in at least 90%.
2. For the battery Spearman is at least 0.4 (running flat costs something in every robot, so all should mind the battery a little).
3. The two numbers linked to nothing move no act by more than 3 points in at least 95% of the questions.
