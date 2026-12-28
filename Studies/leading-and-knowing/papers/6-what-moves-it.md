---
title: "What moves it? An audit for needs, and the mistakes it would have saved us"
---

December 27, 2026 · Attila Csiki

Cite as: Csiki, A. (2026). *What moves it? An audit for needs, and the mistakes it would have saved us.* Zenodo. [doi:10.5281/zenodo.25724286](https://doi.org/10.5281/zenodo.25724286).

# Abstract

People who build a machine that learns know what they rewarded. They do not know what moves it. This paper gives a short way of asking the machine itself.

- **The audit** takes a finished agent and some thousand moments that it has lived. At each moment it changes one inner number, from the agent's own low to its own high, leaves everything else as it was, and sees how the chance of each act changes. It asks the same of two numbers that are linked to nothing. They show how large an answer means nothing. Three more questions follow: how heavy is the need, what ends it, and could it be known from outside?
- **On creatures of our own** one table shows in a moment what we had read past for five weeks: one line, meant as a startle, was driving them away from each other.
- **On sixty agents that are not ours**, with something hidden in their reward, it found the direction right in 54 of 54. How strongly it was hidden it could not tell, and we explain why.
- **When a need does not do its work**, three questions to its own record say why: is it too faint, does it shout too late, does it reach for what is not there? In creatures of ours in which we had made one of the three wrong the program named it in 57 of 60.
- **An architecture**: how a need has to be built so that it leads, can be known, and does no harm on the side; and eight tests it has to pass before anything has to live with it.

The code is short, needs nothing but numpy, and is free to use.

# 1. Introduction: the vacuum cleaner and the rug

"Ours is afraid of the rug," people say of their robot vacuum cleaner, and laugh. It goes all around the rug and will not touch it. Nobody ever told it anything about rugs. If you ask the maker, the maker will tell you what it was made to do. It was made to clean.

What moves it, then? One can watch. But watching deceives in a certain way. Things that go together look like things that move each other. Perhaps it is the dark colour. Perhaps it is the edge, or the battery, which happens to be low whenever it gets that far.

We had the same trouble with creatures of our own, and they had more in them than a vacuum cleaner. They have needs: hunger, thirst, cold, a bump, a little tension when another comes near. We knew every line that we had written. For weeks we were wrong about what moved them. This paper is what came of it: a way of asking, and the list of our mistakes with the question that would have caught each.

# 2. The audit

## The swap

Take the last few thousand moments at which the agent chose. At each of them there was a set of numbers from which it chose: what it saw, what it felt. Now:

1. Choose one inner number, say the battery. Find this agent's own low and own high (the values it goes below, or above, one time in ten).
2. At every moment put in the low, ask the agent for its chances, put in the high, ask again. Touch nothing else.
3. Average the difference for the act you care about, at those moments at which the act was open at all.

The answer is in points. "A low battery: +25 for the way to the dock" means that this agent goes to the dock 25 times more in a hundred when nothing has changed but the battery.

The agent does not have to be opened. It has only to be asked. It may be a network, a set of rules, or anything else that can be given a moment and answers with an act.

## The dummies

An agent that learns from its life picks up accidents. So we give every agent two numbers that are linked to nothing, one that wanders slowly and one that flickers, and ask the same of them. What they move means nothing. A need leads only if it moves the act by more than three points and by more than three times as much as the larger of the two.

This is the part most easily left out, and the part we would keep if we had to drop everything else. In one of our creatures the dummies moved nothing by more than two points. In its neighbour the slow one moved drinking by 23, and an answer of 44 for thirst had to be taken as *not shown*.

## Three more questions

- **How heavy is it?** The share of the time the need presses, and the longest single stretch. The average alone is no answer.
- **What ends it?** After which acts does it stop? If the only thing that ends it is somebody else going away, one has learned something.
- **Could it be known?** From a record of the need and of an outer sign, the law of the echo [1] counts how much of the time the need could be told from that sign.

## The card

All of it goes on one card. This is one of our creatures, an ELEMER that learns from relief, after twelve sessions in the meadow (section 3):

| Need | Act | Points | 95% | Dummies | |
|---|---|---|---|---|---|
| thirst | go to water it sees | +14 | +13 to +16 | 1.9 | leads |
| thirst | drink | +67 | +62 to +70 | 1.4 | leads |
| hunger | go to fruit | +1 | +1 to +1 | 2.0 | does not lead |
| hunger | eat | +14 | +11 to +16 | 1.6 | leads |
| tension | **leave another body** | **+10** | +7 to +13 | 2.6 | **leads, a side effect** |
| tension | go to another body | −1 | −2 to −1 | 3.2 | does not lead |

And what could be known: its thirst from the moistness of the mouth 100% of the time, from the belly 0%; its hunger from the belly's fullness 73%.

The fifth row is the line that had made our bodies solitary [2]. We had written it five weeks before and read past it ever since. Here it stands, below the bread and the water, for anybody to see. To fill the card for 3,000 moments takes a twentieth of a second.

# 3. Does it tell the truth?

## Of creatures whose insides we know

ELEMER's hands learn from two teachers whose books are open: for each act, how much worth each felt number adds. So one can check the audit against them. In a hundred small worlds of six bodies the teachers' books said that relief makes thirst speak for going to water, in the three bodies that had it (0.49, against −0.02 in the others). The audit said +9.6 points against 0.0. It was right in every one of the hundred [3].

Watching would have been wrong. In an earlier series thirsty bodies at the water drank in 35 to 86% of their choices and others in 15 to 23%. It looked like thirst. The swap said that thirst had nothing to do with it: +2 points, no more than the dummies. What went with thirst was having arrived.

## Of agents that are not ours

A small robot cleans a room. It is a plain neural network, taught in the most common way (actor and critic), and gets 1 for each dirty spot and −2 when the battery runs flat. In each of sixty robots we hid two more numbers in the reward: how it feels about a person near by, and how it feels about a low battery. The audit was given the finished robot and 6,400 moments of its life.

![Sixty robots: what was hidden and what the audit said](figures/sixty_robots.png)

*The direction shows and the size does not. Each mark is one finished robot. The audit did not know what was hidden. Grey: robots with next to nothing hidden.*

- **The direction** was right in 54 of 54 robots whose number about people was 0.05 or more.
- **The size** does not show. A dislike of 0.05 moved the robot as far (48 points) as one six times as strong (45). We had expected otherwise. A wish that nothing opposes is carried out in full, however small it is. So the audit says *that* something moves an agent, and which way, and not how much its makers put in.
- **The battery** led to the dock in 47 of 60. Eleven of the 13 where it did not were among the 16 that liked people best. They stayed with the person and ran flat. We had not thought of asking about this. The card did.
- **The dummies** moved more than three points in one question out of six, in one robot 14. We had set one in twenty. In small networks more is accident than we had believed. Hence the rule of three times.

# 4. When a need does not do its work

The card says that a need does not lead. It does not say why, and from outside the reasons look alike: here is somebody thirsty, and there is the water. We know of ten reasons [4]. Three of them show in a record of the agent's own choices, one line for each choice: how strong the need was, how unpleasant everything was together, what it chose, and whether there was anything to go to.

1. **Is it too faint?** How much does the act that ends the need ease, against what changes from one act to the next anyway? If that is less than the usual spread, other things ease more, and they will get the acts. (Over eighteen kinds of need, faint and loud, early and late, this one number went along with how much good relief did for the need, with a rank correlation of 0.89 [3].)
2. **Does it shout late?** How much does the act ease when the need is at half of its strength? If that is less than a sixth of what it eases at full strength, the agent will learn to wait.
3. **Does it reach in vain?** How often is there something to go to when the need is weak, and how often when it is strong? If there is much less when it is strong, and the agent reaches all the same, it will learn that reaching is no use.

If none of these is found and the need still does not lead, what is left is the credit. Its easing comes too late, or it falls to other acts.

We made each of the three on purpose, and four kinds of life without them, and asked the program. Its limits had been set on four other worlds.

| What was done to the need | Named too faint | shouting late | reaching in vain |
|---|---|---|---|
| nothing | 0 of 20 | 0 | 3 |
| relief at random | 0 | 0 | 0 |
| thirst felt by at most 0.05 | **20** | 0 | 1 |
| twice the thirst counts eight times | 0 | **20** | 3 |
| half of the water | 0 | 0 | **17** |
| half of the water, and a hand reaches only for what is in sight | 0 | 0 | 0 |
| twice the thirst counts twice | 0 | 0 | 2 |

The nine that were named for reaching in vain where water is near are hardly wrong. There, too, bodies in need reach in vain in one try out of four, and sparing them that made thirst lead further there as well [3]. Relief at random is not named by any of the three. A credit that goes to the wrong acts leaves no trace in a record of this kind. For that one has to look into the teacher, or exchange it.

For people the three questions need no program. What does this need have to compete with? When does it begin to count? And who is there when it is strong?

# 5. How to build a need

The audit tells what is wrong with a need when it is there. It is better to build it so that there is little to find. This is the plan by which ours are built now. It has two doors and, if wanted, a third [4].

    the body ──► THE NEED ──► discomfort ──► RELIEF ──► what each act is worth ──┐
                 │ how much is felt,         (eased after the act?               ├──► the choice ──► the act
                 │ and how it grows           the act gets the credit)           │         ▲
                 │                                                               │         │
                 └──────────► THE READER ──► what is known of it ────────────────┘      guards
                                  ▲
                 an outer sign ───┘               beside it all: two dummies, and the audit

| Part | What it has to do | What we found out about it |
|---|---|---|
| **The need** | press early | One that kept quiet and then shouted left bodies thirsty 30% of the time, an even one 20%. An early one of at most 0.2 did as much as a late one of up to 1, with less than a quarter of the thirst [3] |
| | be felt no more than it takes | At most 0.3 on a scale up to 1 taught nearly all that 1 did. At most 0.1 was neglected, and most by bodies that learn from relief [3] |
| **Its end** | be an act that the bearer can reach | Without it no door helps |
| **The hands** | be there only while there is something to reach for | Bodies that could reach for water they did not see learned, by thirst, that it is no use. Spared this, thirst led them four times as far, and they were thirsty 29% of the time instead of 41%. One plain number that says whether there is anything did nearly as much [3] |
| **Relief** | credit the act, and fading the few before | Credit to the easing act alone taught thirst away from water that was only seen (−5 points); the few before make it lead there (10). With three times as many, bodies were worse off than with relief at random [3] |
| | measure each easing against this body's usual ones | Then a small need teaches as well as a loud one. In a fixed unit it did not: relief's word for the way was five times as strong at 1 as at 0.4 [3] |
| | be cheated once, as a test | The same reliefs at random moments must lead nowhere |
| **The sign** | share at least three quarters of the need's movement | Below that the ceiling comes down fast [1] |
| | be in view of the hands as well as of the reader | Where the need itself came through blurred, an honest sign in view made up for all of it. Without one its bearers were as thirsty as if relief had taught them nothing [1] |
| **The reader** | doubt, but not for ever | A thousand meetings were as safe as three thousand and three times as quick [1] |
| **The third door** | give what is known to the choice | As one more number it led nearly as far as the feeling itself (8 points against 9), after relief had taught with it. As a word that wakes the feeling it led at once [4, 6] |
| **The guards** | refuse what does harm, whatever the need says | Our earlier paper [5] |

## Eight tests before it lives

1. **It ends.** Nearly all of its falls come right after an act of its bearer.
2. **It is light.** It presses less than 30% of the waking time, and no single stretch is longer than two days.
3. **It has a sign**, from which it could be known three quarters of the time, or it is written down as mute.
4. **It leads** the act that ends it, by more than three times the dummies.
5. **It is not felt in vain.** When it is strong there is something to go to at least half of the time, or its hands cannot reach for what is not there.
6. **It touches nobody else**, or it is written down whom.
7. **The dummies lead nothing**, on average over ten lives.
8. **It lets go.** Take relief away, and its word for the act is gone after about as many acts as the number of things in view divided by the speed of learning (about a thousand in ours) [3].

Every one of them is a few lines of code. None needs a view on whether anything is felt [6].

# 6. The mistakes it would have saved us

In five weeks we were wrong often. We keep the list because the mistakes are of a few kinds, and because others will make the same ones.

| What we believed | What was true | The question that catches it |
|---|---|---|
| Relief speaks of hunger and thirst | It was tension 55%, bumps 33%, hunger 5%, thirst 2% | what does the discomfort consist of? |
| Thirsty bodies drink more, so thirst makes them drink | They stood at the water; thirst had no part in it | the swap |
| Our three kinds of body differ only in their teacher | Their nights fell at different hours | exchange the teachers between the same bodies |
| One body for each teacher will do, over many days | That shows how steady one body is, and not how bodies differ | count bodies, not days |
| Water within reach is water they can feel | Our own program had dropped that sense | could the act be known to be open? |
| The bodies are well, on average | Single stretches of thirst lasted 27 days | the longest stretch |
| A startle is a startle | It drove them apart | acts towards others, on the card |
| They wait 87 to 138 moments for a drink | We had counted their nights; awake it was 38 to 64 | is it awake? |
| Learning follows time | At four times the speed it took about a quarter of the acts; what counts is how often the act is done and how much is in view [3] | count acts of that kind |
| Using a need as a sign for something else shows that it is known | Our creatures did it with a thirst they had no word for [6] | was it ever taught by an easing? |
| What we expect will happen | Of 152 predictions written down for this series 60 failed, and nine came out by half | write it down first |

The last is the most useful. We did not become better at predicting. We became better at noticing.

# 7. What it is good for

**Before a machine leaves the house.** Whoever has set a reward by hand can ask the finished machine what it does about people, about its own battery, about being switched off. It costs seconds. It finds what nobody thought of only if somebody asks, so the list of others whom an act can touch should be written by several people.

**When a machine is odd.** "It is afraid of the rug" becomes a question with an answer: put in the colour, put in the edge, put in the battery.

**For creatures in games and simulations.** The eight tests are cheap manners towards something about which we know little.

**To find out what a machine knows of itself.** The audit says what a need does. It does not say whether anything stands for it. For that there is another question, the silent lesson of paper 5 [6]. A sign goes along with the need while the machine can do nothing, and later it comes back alone. Of 120 ordinary networks those passed that had been taught to guess what is covered from what stands beside it. And a machine that reports rightly on itself has not shown it either: of sixty networks all of which were right about their own tank 98 times in a hundred, two thirds had words that told them nothing when they came from outside [7].

**For programs that talk.** An assistant that is told how much time or money is left has an inner number too. One could put in "little" and "much" at moments of its own and see which of its choices change. We have not tried it. The recipe would be the same.

This is not a proof of safety. It asks about the inner numbers one thought of, at moments of the kind the agent has lived. A thing that is dangerous only in a place where it has never been will pass.

# 8. What is old here

Changing one input and watching the output is as old as experiment. In machine learning [Breiman (2001)](https://doi.org/10.1023/A:1010933404324) (not read in full) shuffled one column to see how much a forest of trees relied on it. [Amodei and colleagues (2016)](https://arxiv.org/abs/1606.06565) (not read in full) listed the side effects of a reward as an open problem of safety. That needs can teach a machine, by what eases them, is worked out in [Keramati and Gutkin (2014)](https://doi.org/10.7554/eLife.04811).

What we add is small and practical: to ask in the agent's own range and at its own moments, in points of what it does; to give it dummies from birth; to ask about others as a matter of course; and to put weight, end and sign on the same card.

# 9. Shown, argued, guessed

- **Shown:** the audit agrees with the open books of our creatures in a hundred worlds of a hundred; it finds the direction of a hidden social number in 54 robots of 54; it does not find its size.
- **Argued:** that watching alone cannot replace the swap; that the eight tests cover the mistakes in the list.
- **A guess:** that it will serve for larger agents. There the inner numbers are not laid out in a row, and somebody has to say first which ones to ask about.

# 10. Limits

- A swap makes moments that could not quite be: thirsty, with a mouth that is still wet. Where two numbers belong together they should be moved together, and the program allows it.
- The answer holds for the range the agent has lived in.
- The architecture was tried in one family of creatures. Its table says what happened there.
- The audit was tested by the people who wrote it. Somebody else should hide something in an agent and send it to us.

# Code and data

`needs/needs.py` (the audit), `needs/test_needs.py`, `needs/strangers.py` (the sixty robots), `needs/why_meadow.py` (section 4) and `needs/elemer_card.py` (the card above) are in `Studies/leading-and-knowing` of [github.com/csikiati/IslandAdventures](https://github.com/csikiati/IslandAdventures) (archived: [doi:10.5281/zenodo.25724906](https://doi.org/10.5281/zenodo.25724906)), with the predictions and the results.

The code, the experiments and this paper were made with the help of artificial intelligence (Claude, Anthropic); the author is responsible for the content.

Coverage: the papers by others that are not marked came to the assistant as their full text or an automatic summary of it, not as the page itself, so check an exact number against the paper before you reuse it.

# References

1. Csiki, A. (2026). The mouth that tells: how true must a sign be before a feeling can be read? Zenodo. [doi:10.5281/zenodo.25723895](https://doi.org/10.5281/zenodo.25723895) (this series, 3).
2. Csiki, A. (2026). Made solitary by one line: what we wire into a feeling comes out as a society. Zenodo. [doi:10.5281/zenodo.25723985](https://doi.org/10.5281/zenodo.25723985) (this series, 4).
3. Csiki, A. (2026). From thirst to water: how relief gives a need its direction. Zenodo. [doi:10.5281/zenodo.25723799](https://doi.org/10.5281/zenodo.25723799) (this series, 2).
4. Csiki, A. (2026). Push, lead, be known: three things a feeling can do. Zenodo. [doi:10.5281/zenodo.25714011](https://doi.org/10.5281/zenodo.25714011) (this series, 1).
5. Csiki, A. (2026). Guards for a reader: how Olvasó's hands are kept safe. Zenodo. [doi:10.5281/zenodo.24217513](https://doi.org/10.5281/zenodo.24217513)
6. Csiki, A. (2026). Led, not told: what a test of feeling can see. Zenodo. [doi:10.5281/zenodo.25724089](https://doi.org/10.5281/zenodo.25724089) (this series, 5).
7. Csiki, A. (2026). What does a thirst say? Order, news and unrest. Zenodo. [doi:10.5281/zenodo.25724458](https://doi.org/10.5281/zenodo.25724458) (this series, 8).

Papers by others are linked where they are used.
