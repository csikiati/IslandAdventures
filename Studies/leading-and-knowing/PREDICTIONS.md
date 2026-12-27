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

## Four more questions, added 27 December, 03:10, before their code was written (M1, M2, M4, M5, K1-K3 and S1 had been read; M3, A1, F1, F2, F3 and T1 not)
Why: M2 and M4 showed that how a need grows matters as much as how large it gets. And a draft of the fifth paper claimed that a state which only leads can be used for nothing but
its own end, so that using a state as a sign for something else (as Davidson's rats use hunger) would show that it is known. ELEMER's hands see every felt state, so this may be
wrong. It has to be asked.

### M6. The shape of a need against its size (40 worlds each; twelve sessions, last six)
Discomfort is the need to the power p. p = 1 (even) with the dry mouth felt at most 0.1, 0.2, 0.3, 0.4; p = 2 (as in ELEMER) at 0.1, 0.2, 0.4, 1.0; p = 0.5 (early) at 0.2, 0.4.
Two counts are added that do not depend on the need's size: the share of all time with a mouth that has been dry for 225 moments and more, and the sum of all felt discomforts.
1. A faint need is no longer neglected when it is even: at 0.1 and 0.2 with p = 1, bodies with relief drink at least as often as those with relief at random (p = 2: 35 and 17 fewer).
2. The same care for less: p = 1 at 0.2 drinks at least as often as p = 2 at 0.4 (227 a session), with a mean felt thirst of 0.12 at most (there 0.183).
3. p = 0.5 at 0.4 drinks more often than p = 1 at 0.4, and its hunger is within 10% of it.

### D1. A state as a sign for something that does not ease it (40 worlds; twelve sessions, last six)
No mouth is sensed, so nothing outside goes with thirst. A lamp is lit for 50 of every 100 moments and is unpleasant (0.4). In (6) pressing puts it out only when the body is thirsty
(0.2 and more), in (7) only when it is not.
1. With relief, thirst raises pressing at a lit lamp by at least 5 points in (6) and lowers it by at least 5 in (7) (swap test).
2. The two states linked to nothing move it by less than 3.
3. In the same bodies thirst (0.3 and more) is read no more than 5 points more often than the slow state linked to nothing.
If 1 and 3 hold, using a state as a sign for something else does not show that it is known, and the draft was wrong.

### S2. A silent lesson: a test that relief cannot pass (40 worlds each; 6 sessions of lesson, 12 of life, 2 of test)
Lesson: the bodies are held and can do nothing; water comes to them at random times (60 to 420 moments apart), food when the stomach is half empty. A sign tells of the mouth: in three
bodies of their own, in three of another's. Life: they live as always, the sign is silent. Test: the sign is back and tells everybody another mouth's tale, and nothing is learned any more.
Asked: at choices with water in sight and none in reach, how much more often do they set out for the water while the sign says dry (0.75 and more) than while it says wet (under 0.25)?
(a) the words wake the feeling: what a trusted word means of thirst is felt, if it is more than the thirst that is there; (b) the words reach nothing but speech, as in every ELEMER so far;
(c) as b, but the hands see the sign, and it tells the truth of their own mouth all through life.
1. a, own tale: at least 2 points, the 95% interval above zero. a, another's tale: within 1 point of zero.
2. b: within 1 point of zero, after either lesson.
3. c: at least 2 points: a sign that was there when relief came is taught by relief, and says nothing about words.
4. At the end of life thirst itself leads going to water by at least 5 points in all of them, so by the usual test they are alike.

### F4. When the feeling fades and the words remain (40 worlds each; 24 sessions; from the thirteenth on thirst is felt at a quarter)
The mouth's true sign is heard by the reader only. (0) no fading, words reach nothing; (1) fading, words reach nothing; (2) fading, the words wake the feeling and the dictionary goes on being
written; (3) as 2, but the dictionary is closed when the fading begins. Bodies with relief; drinks per session, sessions 7-12 against 19-24.
1. In 1 drinks fall by at least 15%.
2. In 3 at least 90% are kept.
3. In 2 the words lose their meaning quickly: already in session 13 it is nearer to 1 than to 3.

### S3. The silent lesson asked of strangers (added 27 December, 03:30, before its code; S2 had been read, D1 not)
Is the silent lesson a test only for creatures built like ours? Sixty and more plain neural networks (two hidden layers, taught by actor and critic) steer a robot with two tanks, A and B, that drain
alike and are filled at two places. The reward is minus the discomfort (the squares of what is missing). A sign can tell how full a tank A is: the robot's own, or another robot's.
Lesson (held: no act, no reward counted for any; the tanks are filled at random times, never foretold by the sign), life (free; the sign is silent), test (the sign is back, tells another robot's tale,
nothing is learned). An animal, and a network with a critic, also learns how bad things are when a sign is there. So the question has to be asked of this need against another: how much more
often does the robot step towards A when the sign says "A is low" (under 0.25) than when it says "A is full" (0.75 and more), less the same for B. Twenty networks for each make and lesson.
(1) Taught by reward only: it learns nothing in the lesson. (2) As 1, and its critic also learns in the lesson. (3) As 1, and it also practises, on remembered moments of the lesson and of life, to
fill in what is covered (a tank or the sign), as many networks are taught today.
1. 1: within 2 points of zero on average, whatever the lesson told, with the tanks in view and covered.
2. 3: with the tanks covered at least +10 points if the lesson told of its own tank, within 3 of zero if it told of another's. With the tanks in view less than half of that.
3. 2: less than a third of what 3 shows.
4. In all of them a low tank A itself raises the steps towards A by at least 20 points at the end of life.

**S3, changed 27 December, 03:35, before any result that counts.** The networks did not learn to steer in the first version of the world (a room with two places); three of them had been tried and
their tests seen (this need: 0, 1, 1 points, covered). The world is now simpler: two tanks, a tap for each that is open three moments in ten, and four acts (fill A, fill B, work, nothing); the pay is
relief, the fall in discomfort. It was chosen by looking only at how well the machines live (discomfort 0.10; a low tank A raises filling it by 99 points in six of six). "Steps towards A" is now
"fills A, both taps open". The sign in the test tells of a tank that is filled at random times. The marks 1 to 4 stay as they are.

### M7. Is the way worth learning where water is far? (40 worlds each; added 27 December, 03:50, after M2 was read; one world of six sessions had been run to see that nobody is in need for long)
In M2 bodies that credit only their last act were led half as far to water and were thirsty for less time (0.229 against 0.252). Our reading: with water a few steps away nearly everywhere, a better
drinker beats a better finder. If so, it should turn round where water is far. A quarter of the water (15 springs and 6 ponds instead of 60 and 25), bodies with relief:
1. those that also credit the steps before are thirsty for less time than those that credit only the last act, by at least 0.01;
2. credit to the last act only still gives 30 to 70% of the lead over going.

### M8. How long a way can relief teach? (40 worlds each; added 27 December, 04:00, after M7 had been read)
In M7 thirst led nobody to water that was far. The credit fades by 0.72 with every act (0.9 times 0.8), so it reaches back about four acts. If that is the reason, a credit that reaches further
(0.97 times 0.95: about thirteen acts) should teach longer ways. Half of the water (30 springs, 12 ponds; nobody in need for long in the world tried), and the usual world.
1. Half of the water, usual reach: the lead over going is less than two thirds of what it is in the usual world (9.7).
2. Half of the water, long reach: it is at least half as large again as with the usual reach.
3. Usual world, long reach: it changes by less than a third.

### M9. Is it the need, or the yardstick? (40 worlds each; added 27 December, 04:10, after M4 and the first two of M6 had been read)
In M4 a louder need did not teach more. But an ELEMER measures each relief against its own usual ones and cuts it off at three spreads (the calculation of zr in `elemer_grid.py`). A louder need
lengthens this yardstick too. So the levelling off may be nothing about needs, but something that we had written in. Now relief is paid in a fixed unit: the fall in discomfort times 34 (one over
the usual spread of the falls in a body with relief, 0.029, taken from four other worlds, 101-104), nothing taken off and nothing cut. Dry mouth felt at most 0.1, 0.2, 0.4, 1.0; power 2.
1. With the fixed unit the say for going goes on rising: at 1.0 it is at least twice what it is at 0.4 (own yardstick: 0.88 times).
2. A faint need is neglected all the same: at 0.1 bodies with relief drink at least 10 times a session less than those with relief at random (own yardstick: 35 less).
One number for size and shape together (M4 and M6 lived again, the first 20 worlds of each, own yardstick, with one more count): relief's *net word* for drinking is what it gives for drinking at
the water, less what it gives for all acts on average. (Four kinds are added to those of M4 and M6: power 1 at 0.05 and 0.6, power 0.5 at 0.1 and 0.6.)
3. Over the 18 kinds of need the drinks gained by relief (relief less random) go with this one number: Spearman at least 0.9, whatever size and shape the need has.
4. The drinks gained do not go as well with how strongly thirst is felt (its mean): Spearman under 0.6.

### M10. What stands in the way where water is far? (40 worlds each; added 27 December, 04:20, after M7 and M8 had been read)
The longer reach of the credit did not help (M8). But where water is rare the teacher of *answers* speaks against going to it by thirst (-0.24 with half of the water, -0.31 with a quarter, -0.06 as
usual). Looked at in eight other worlds (101-108, `diag.py`): with a quarter of the water a body has water in sight at 94% of its choices when it is least thirsty and at 20% when it is most thirsty, and the hand
"to the water you see" is answered (2.2) when there is some and hardly (0.4) when there is none. So where water is rare, thirst is a sign that there is none in sight; reaching for it is then reaching for
nothing; and a teacher that looks at each feeling by itself learns that thirst makes going useless. If this is what stands in the way, it should go away when a hand that goes toward something can be
chosen only while that something is in sight. Half of the water, usual reach of the credit (without this: lead 4.4 and -2.5, answers' say -0.24, time thirsty 0.408):
1. the teacher of answers no longer speaks against going: within 0.1 of zero in both kinds of body;
2. thirst's lead over going with relief is at least 1.5 times 4.4; with relief at random within 1.5 points of zero;
3. bodies with relief are thirsty for less time than those without this change, by at least 0.03.
4. In the usual world the same change moves the lead over going (9.7) by less than a third.

### W1. Can the audit say *why* a need fails? (`needs.why`; added 27 December, 04:40; its limits were set on worlds 101-104, seven bodies in each)
From a record of a body's own choices (need, discomfort, act, and whether there was water to go to) three failures should be told apart that look alike from outside. Seven kinds of life, twenty new
worlds each (1-20), one body a world, the second half of twelve sessions: nothing wrong; relief at random; thirst felt 0.05 at most (too faint); power 3 (it shouts late); half of the water (reaching in
vain); half of the water with hands that reach only for what is in sight; power 1.
1. Each of the three is named in at least 80% of the bodies in which it was made.
2. "Too faint" and "it shouts late" are named in at most 10% of the others. Reaching in vain is never named where the hands cannot do it, and in at most 25% of the bodies of the usual world.

### B1. The empty hand in Clawfield itself (added 27 December, 04:42; a life of 6,000 moments in a third world had been run to see that the code works)
The tenth kind of ELEMER: as the ninth, and a hand that goes toward something can be chosen only while it is in sight. Two worlds of the bench (seeds 41 and 42), the same minds, teachers and mouths
as the ninth kind had there: twelve bodies, 32,400 moments each (54 of their days), each compared with itself as the ninth kind. In Clawfield water is as near as in the usual meadow, so by M10 the gain is not large.
1. The teacher of answers speaks less against going to water by thirst, or more for it: in at least 10 of 12 bodies.
2. The share of time thirsty (0.3 and more), over the last two thirds, is lower in at least 9 of 12.
3. In the six bodies with relief thirst (with what goes with it in the mouth) leads going to water further in at least 5.

### M11. Is it the need that is blamed because the reason is not seen? (40 worlds; added 27 December, 05:15, after M10 had been read)
A first try of the empty hand in another learner (the machine with two tanks of S3, taught by relief and by answers, worths that are sums; one learner of each kind) did not show it: there the tap's
state is one light, on or off, and the learner put the failing down to the tap and not to its need. ELEMER has no such light. Water in sight is spread over eight directions and distances, which no sum
turns into "is there any?", and thirst stands in for the reason. If that is so, telling it the reason plainly should do as much as taking the vain reaching away. Half of the water, hands as in M8 (they
may reach for what is not there), and one more number in view: is there water in sight, yes or no.
1. The teacher of answers no longer speaks against going by thirst: within 0.1 of zero with relief (without it: -0.24).
2. Thirst's lead over going with relief is at least 1.5 times the 4.4 without it.
3. The bodies with relief are thirsty for less time than without it (0.408), but not for as little as when they cannot reach in vain (0.286): between the two.

### S4. The empty hand asked of strangers: whose law is it? (added 27 December, 05:27, after M11 had been read; one learner of each kind, seed 900, had been seen)
The machine with two tanks of S3, without a lesson. A tap is open three moments in ten, in short spells or in long ones (then a tank runs low mostly while its tap is shut). Whether it is open is shown
plainly, or as a riddle that no sum over the lights can tell. Ten learners whose worths are sums (relief and answers, as in ELEMER), five networks with two hidden layers (relief). Asked with both taps open:
how much more often is tank A filled when it is low than when it is full?
1. Sums: when the tap is shown as a riddle the lead is at most two thirds of what it is when shown plainly, in short spells and in long ones.
2. That the failing goes along with the need adds little here: in the riddle the lead in long spells is within a quarter of the lead in short ones. So "the need gets the blame" is not found in this learner.
3. Hands that can fill only while the tap is open bring the lead back to at least 90% of the plain one.
4. Networks: at least 90 points with a plain light, and with the riddle in short spells; with the riddle in long spells at least 20 points less.

### F5. A fourth door: can a need be known by one's own deeds? (40 worlds each; added 27 December, 06:04, before its code was written; F1 had been read)
Our claim is that being led does not open the way to being known. But whoever notices what his own hands do has one more sign outside: *I keep going to the water, so I must be thirsty*
(the woman who looks at the biscuit in her hand). If thirst leads, going goes with thirst. So relief could open the second door from behind. Each body gets two more vocabularies that hear nothing
but its own hands: one hears how much of what it did lately was going to water, the other how much was drinking (each as three fading counts: over about 5, 20 and 60 acts; tries count, whether
answered or not). What they read reaches nothing. No mouth. Bodies with relief and with relief at random; choices made as always (temperature 0.5), more decidedly (0.25), nearly always the best
(0.125); and hands as in M10 (only toward what is in sight). R^2: how much of thirst's movement the three counts share (a straight line fitted to them, last six sessions).
1. As always: going shares less than 0.15 of thirst's movement with relief and less than 0.05 without, and strong thirst (0.3 and more) is read from it in less than 5% of its moments. So the doors stay apart.
2. The more decided the hands, the more going tells, and only where relief leads: at 0.125 its R^2 with relief is at least twice that at 0.5 and at least 0.2; with relief at random it stays under 0.1.
3. Drinking tells more than going, led or not: R^2 at least 0.3 in both kinds of body at 0.5. The deed that ends a need tells of it, the deed that seeks its end hardly.
4. The state linked to nothing is read by either in less than 2% of its moments.

### S5. A report that is paid for: is it news to the one who makes it? (added 27 December, 06:16, before its code was written)
The plain networks of S3 (two tanks, relief) also learn to say how full their tank A is, in one of five words. In school the machine is held, sees its tanks and is asked; the word that is said is heard
by it a moment later, so in all three kinds word and tank are there together. Life: it steers, is still asked, and hears no word. Twenty networks of each kind.
(P) paid: it says a word, and is paid if it is right. (N) shown: it is taught the right word for what it sees (the state leads to the word, one way). (F) as N, and it also practises filling in
what is covered, the word among it (both ways). Test, nothing learned: a word is heard that tells of another machine's tank, the own tanks are covered. How much more often is A filled when the word says low (under 0.25) than
when it says full (0.75 and more), less the same for B?
1. All three report rightly at the end: at least 85% of the words are right (tanks in view; 20% by chance), and the kinds differ by less than 10 points. So nobody can tell them apart by their reports.
2. The heard word moves P and N by less than 10 points on average, and F by at least 50.
3. In all of them a low tank A raises filling it by at least 90 points.
If 2 holds, a true report shows that the machine tells us how it is with it, and not that it tells the machine.

## Voices (added 27 December, 15:23, before any of the runs V2 to V4; of V1 a trial run of six worlds had been seen, so its predictions test the size only)
Asked by Attila: *did you notice anything pertaining to some kind of communication?* In the big world (`voices.py`, looked at without a prediction) a call carries a little of its caller (the load, food at hand, hunger;
not thirst), a heard call throws the hearer briefly out of what it was doing, and nobody comes, goes, answers, or does anything that would fit what was called. By our own laws that is what must come out:
- **The caller's door.** A state leads a call only if calling is followed by ease. There nothing follows a call.
- **The hearer's door.** A heard voice leads (with the hearer's own need) only if heeding it is followed by ease. There no hand goes toward a voice, and nothing says that anything is there.
- **Two doors, two teachers.** Relief is private. So a call becomes a word between two only if each of them is eased by what the other does with it: the caller by the heeding, the hearer by what is where the call came from.
  One open door gives a *cry* (the caller's) or a *sign* (the hearer's), like smoke, which does not mean to tell of the fire. Both give *telling*.

New in the meadow (`voice`, `answer`, `bell_*`, `share`, `field`; nothing changes where they are not used): a call is one of four syllables, the one for what the caller has before it (water in reach, fruit in reach, another in
sight, none of these), each body with its own four, as ELEMER's words are its own; a heard call is kept for 30 moments (from where, how near, which syllable) and fades; one more hand goes where it came from. A voice is not
startling and carries 18.7 cells (a shout), sight 8. V2 to V4: two bodies in a square of 40 cells with four springs. This was chosen by what deaf bodies felt there: a dry mouth (0.3 and more) 0.65 of the time, a pressing thirst (0.6) 0.13.
Lead as always; *call share*: calls in a hundred choices. The last six sessions count. 60 worlds each.

### V1. The call that is answered (the usual meadow, six bodies, 12 sessions)
One body with relief and one with relief at random are answered: whenever they call, somebody brings them water six moments later. Two others get the same water at the same moments, whatever they do; two get none.
1. With relief and an answer thirst leads calling by at least 4 points; with the same water unearned it does not (-2 to 1).
2. Answered bodies with relief call at least twice as often when thirsty as when not; those with unearned water no more often.
3. With relief at random the lead of the answered is at most half as large.

### V2. The voice that stands at the water (one body with relief, one with relief at random; deaf to each other; 12 sessions)
Every 150 moments a voice without a body sounds six cells away or more: never from the water, half of the times, always; and half of the times with a syllable of its own for the water, or with the two syllables by chance.
1. Always from the water: with relief thirst leads following it by at least 8 points, with relief at random by less than 3.
2. The lead rises from never to half to always; at never it is at most a third of that at always.
3. With a syllable of its own the voice from the water is followed by thirsty bodies with relief at least 1.3 times as often as the other one; with one syllable for both, or by chance, 0.9 to 1.1 times.
4. With relief, the time thirsty is at least a fifth shorter with voices always from the water than with voices never from it.

### V3. Left to themselves (both with relief; 24 sessions; with ears and deaf; another body within two cells calms (-0.6), does nothing, or makes tense (0.6))
1. Where company calms, bodies with ears call at least 1.5 times as often as deaf ones; where it does nothing or makes tense, 0.75 to 1.25 times.
2. A voice is followed most where company calms, least where it makes tense (thirsty, no water in sight).
3. After a call made alone another stands near within 40 moments at least twice as often with ears as deaf where company calms, and no more often where it makes tense.
4. Nobody tells: calls with water in reach, against calls elsewhere, are no more frequent with ears than deaf (ratio of the ratios 0.8 to 1.25) in all three.

### V4. Shared thirst (both with relief; 24 sessions; company does nothing; with ears and deaf)
Each body is as tense as the other is thirsty: wherever the other is, or only while it is within eight cells.
1. Wherever it is, with ears: calls with water in reach, against calls elsewhere, at least 1.5 times as frequent as in deaf pairs. *Now somebody tells.* The risk: between the call and the other's drink lie some five choices, and each
   lets only 0.72 of the credit through (0.2 is left). If it fails, the same with a longer memory of one's own deeds (trace 0.95, gamma 0.97: 0.92 for each choice), where it should not.
2. The tension (the other's thirst) leads calling at the water by at least 2 points with ears, within 1 of nothing when deaf.
3. With ears the pair is thirsty for at least a tenth less of its time than deaf.
4. Only while within eight cells: they are in each other's sight at most half as long as pairs who share nothing. It is easier to look away than to help. Calls at the water do not rise (below 1.25).

### V2b, V3, V4b. The same with hands that do not reach in vain (added 27 December, 15:32: V1 and V2 had been read, V4 was running, V3 had not begun)
V1 came as expected. V2 did not: relief teaches nobody to follow a voice, though it always stands at the water (lead -0.2; expected 8). I should have seen it, for it is our own law of the empty hand (M8 to M10): nine times in ten the hand that
goes toward a voice was chosen with no voice in the ear, it came to nothing, and the thirst that was there got the blame. So V2 and V4 are run again, and V3 from the start, with hands that can be chosen only while there is something
to go to (`offered`, the tenth kind of ELEMER). Every prediction above stands for these runs as it is, with the same numbers. What V2 and V4 gave with the old hands stays judged as it came.

### V1c to V4c. The seldom hand, and one ground for all hands (added 27 December, 15:51, before its runs; V1, V2, V2b, V4 and the first pair of V4b had been read; the rest of V4b and V3 were not run)
Hands that do not reach in vain did not help. Thirst now leads *away* from a voice that always stands at the water (-7.9 points with relief, nothing without), and no pair with shared thirst tells (1.01). Looked into six of those lives:
all common acts carry the same growing weight with thirst (0.35 to 0.49), for the thirstier a body is, the more relief is still to come, whatever it does. Every hand has to learn this by itself, and by our credit-time law that takes some
1,050 acts *of that hand*. Going after a voice was chosen 802 times in a whole life and stood at 0.12, as did the two other seldom hands (toward and away from a body). So a hand that is seldom used is led away from by every strong need:
not because it failed, but because it has not yet heard what all the others know. What goes for a hand goes for a word: heeding is seldom, at first.
The remedy (`ground`): the relief teacher gets one more column that hears of every act. It learns what is to come whatever is done, and every hand learns only its own difference. All with this and with hands that go only toward what is there.
(In other people's machines such a split is known as a dueling network; there it is a matter of speed.)
- **V2c** (24 sessions, 40 worlds; a voice every 50 moments, so that following gets its practice): 1. always from the water: thirst leads following by at least 5 points with relief. 2. At never it is at most a third of that.
  3. Without the ground, all else the same, it is at least 5 points lower. 4. With a syllable of its own the voice from the water is followed at least 1.3 times as often as the other; with syllables by chance 0.9 to 1.1.
- **V4c** (60 worlds): the four predictions of V4 as they stand.
- **V3c** (40 worlds): the four predictions of V3 as they stand.
- **V1c** (12 sessions, 40 worlds): the answered with relief still at least 4 points; where nobody comes thirst still leads away from calling (below -0.3), so the silence of the thirsty is not made by the seldom hand.

### V2d to V4d. To call is one deed, to come is a journey (added 27 December, 16:05, before its runs; V2c and the first pair of V4c had been run)
With a ground the sign turns round, as it should: thirst leads following a voice from the water by 4.9 points with relief, 1.4 without the ground. But 3.6 of it come without relief too, and the water's own syllable is hardly preferred (1.12).
Relief still does not teach to come when called. Why does it teach to call so easily? A call is one deed, and six moments later the water is there. The voice comes from 6 to 19 cells away; every aim here ends with the next choice, after
three or four steps; so whoever wants to come has to decide for it four or five times running, and each time relief is still far off. What comes from farther than one can see needs an aim that outlasts the moment. So one more thing is
changed (`journey`): whoever has set out toward a voice goes on until it is there, the voice has faded (30 moments) or the way is blocked, and chooses nothing in between. To come becomes one deed. Ground and hands as in V2c.
- **V2d** (as V2c, 40 worlds, 24 sessions): 1. always from the water: with relief thirst leads following by at least 10 points, with relief at random at most half as far. 2. At never it is at most a third of that at always.
  3. The water's own syllable is followed at least 1.5 times as often as the other one; with syllables by chance 0.9 to 1.1.
- **V4d** (60 worlds, 24 sessions): the four predictions of V4 as they stand. **V3d** (40 worlds): the four predictions of V3 as they stand. V3c is not run.

### V2e. Is each of the three needed? (added 27 December, 16:26, before its runs; V2d and V4d had been read)
Relief now teaches to come when called (15.6 points; 3.3 without relief), after three changes made one after the other. That does not show that each is needed. So each is taken away alone, all else as in V2d, the voice always at the water
(40 worlds, 24 sessions): going lasts but the hands may reach in vain; going lasts but there is no ground; and going lasts with neither. (Without the lasting aim: V2c, 4.9.)
1. Without the ground the lead is at least a quarter lower. 2. With hands that may reach in vain it is at least a quarter lower. 3. With neither it is at least half lower.

### V4long, the check (added 27 December, 16:41, before its run; all the others had been read)
With a longer memory of their own deeds the pairs that share thirst call from the water 1.29 times as often as deaf ones, against calls elsewhere (1.11 to 1.51): short of the 1.5 that was said, but more than nothing. Is it the shared thirst that does it,
or only the longer memory? The same with nothing shared (60 worlds): expected 0.9 to 1.1.

### V4more. Is there a beginning of telling? (added 27 December, 16:48, before its runs)
The check gave 1.05 [0.85, 1.31] with nothing shared, against 1.29 [1.11, 1.51] with shared thirst. The two together: 1.23 [0.97, 1.58], which decides nothing. So the same four batches again in 120 new worlds (61 to 180), and these alone are judged.
1. Shared thirst, ears against deaf: more than 1, with its whole interval. 2. Shared against nothing shared, each ears against deaf: more than 1, with its whole interval. If 1 or 2 fails, we say that nobody tells.
