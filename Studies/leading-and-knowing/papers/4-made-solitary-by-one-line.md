---
title: "Made solitary by one line: what we wire into a feeling comes out as a society"
---

December 27, 2026 · Attila Csiki

Cite as: Csiki, A. (2026). *Made solitary by one line: what we wire into a feeling comes out as a society.* Zenodo. [doi:10.5281/zenodo.25723985](https://doi.org/10.5281/zenodo.25723985).

# Abstract

Six bodies share a small world. Nobody told them to seek each other or to avoid each other. We looked, and found that some of them kept away from the others, and that it was always the same ones: those that learn from relief.

The cause was one line of our own. Weeks earlier we had written that a body grows a little tense when something moves close by. It was meant as a startle. In this world the only things that move close by are the others.

- **In the big world**, the bodies that learned from relief went towards another body in 9 to 13% of the choices where they saw one, the others in 13 to 17%. When we exchanged the teachers between the same six bodies, this changed sides with them, in all six.
- **In the small world** we changed the one number, and with it the society. Turned from tense to calm, it made the bodies that learn from relief spend 17 times as long near each other (10.7% of the time against 0.6%). At nought they lived like the others.
- **Agents that are not ours do the same.** Sixty small cleaning robots, taught in the ordinary way, each had a hidden liking or dislike of people in their reward. A dislike of one twentieth of the prize for a cleaned spot kept them as far from people as one six times as strong.

A feeling that leads nothing can be written carelessly. Once it leads, every word of it becomes a way of living. So whoever gives needs to machines should look, before anything else, at whom they touch besides their bearer.

# 1. Introduction: the bench

In a park there is a long bench. The first person sits at one end. The second sits at the other. The third looks at the middle for a moment and walks on. Nobody dislikes anybody. Each has a small wish for a little room, so small that asked about it they would laugh. Watched from a balcony, it looks like a people that cannot stand itself.

[Schelling (1971)](https://doi.org/10.1080/0022250X.1971.9989794) (not read in full) made this famous: small preferences of single people add up to a pattern that nobody wanted. This paper is about the step before. Where do the small wishes come from? In people, from many places. In our creatures, from us, and we had not noticed that we were writing one.

# 2. The line

Our bodies are called ELEMER. They live in Clawfield, a small simulated world with water, fruit, weather and nights. They feel hunger, thirst, cold, wet, a bump, and tension. What each of their sixteen hands is worth they learn from two teachers. One tells them whether the world answered. The other tells them whether the discomfort in the body eased, and credits this to the last few acts [1]. The second teacher is given to three bodies. The other three get one that was cheated: the same reliefs at random moments.

Tension came in on November 22, for an earlier life on an island: "wariness that goes with what is seen, a deep drop close by, or things moving about". When the bodies moved to Clawfield, the line went with them and became:

    near   = any other body within 2 cells
    target = 0.6 if near else 0
    tension moves towards target

It also went, with hunger and thirst, into the list of things that count as discomfort. For weeks it did nothing we could see. No teacher could make much of it. Then we gave some bodies a relief teacher that works, for the sake of thirst. It does not know that it is meant for thirst.

# 3. What we found in the big world

Every session leaves a record of what a body saw and which hand it chose. We took all choices at which another body was in sight, over the last six of twelve sessions, in two series: 53,211 choices.

| Body | Toward the other: without relief | with relief | Away when tense: without | with |
|---|---|---|---|---|
| A | 15.7% | 9.5% | 24% | 38% |
| B | 12.6% | 10.1% | 25% | 34% |
| C | 14.9% | 10.6% | 20% | 39% |
| D | 16.9% | 8.9% | 27% | 29% |
| E | 14.2% | 9.6% | 20% | 33% |
| F | 16.5% | 12.7% | 27% | 34% |

A, C and E got relief in the second series, B, D and F had it in the first and lost it. So "with" came after "without" in three of them and before it in the other three. All twelve comparisons point the same way: with relief a body goes towards the others less, and leaves them more when it is tense.

Tension itself is 0.09 to 0.19 when another is in sight, and 0.001 and less when the body is alone. There is only one way to be rid of it.

This was seen in records that had been made for another question. It was not predicted, so it is a finding to be tested and not yet a result. That is what the small world is for.

# 4. One number, five societies

The meadow is a plainer and faster world with ELEMER's hands and teachers, tested to be equal to the originals [1]. We ran a hundred meadows of six bodies for each of five values of the one number, from calm (−0.6: another body near eases) to tense (0.6: as it was). Three bodies in each learned from relief, three from relief at random.

| The number | With relief: time within two cells of another | Relief at random |
|---|---|---|
| −0.6 (calm) | 10.7% (9.9 to 11.6) | 3.0% (2.8 to 3.3) |
| −0.3 | 2.6% (2.3 to 2.9) | 1.6% (1.4 to 1.8) |
| 0 (nothing) | 1.1% (1.0 to 1.3) | 1.1% (0.9 to 1.2) |
| 0.3 | 0.8% (0.7 to 0.9) | 1.0% (0.9 to 1.2) |
| 0.6 (as it was) | 0.6% (0.5 to 0.7) | 0.8% (0.8 to 0.9) |

*Means of the last six of twelve sessions; in brackets the 95% interval over a hundred worlds.*

![One number, five societies, and the same six bodies with and without relief](figures/one_number.png)

*Whoever learns from relief lives by the number (left, means and 95% intervals over a hundred worlds each, logarithmic axis). In the big world each of the six bodies went towards the others less in the series in which it had relief (right; choices with another body in sight, last six of twelve sessions).*

At nought the two kinds of body live alike. Turn the number one way and those with relief grow solitary; turn it the other way and they seek company. It does not come at once. In the calm worlds they are near each other 2.7% of the first session and 10 to 12% from the sixth on. They eat and drink as well as before.

Look at the right-hand column. Bodies whose relief came at random have no use for the number. Still, in the calm worlds they are three times as often near another. Nothing in them wants it. They are being visited. What is written into some is lived by all.

# 5. Agents that are not ours

One could say that this is how our creatures are, and leave it there. So we asked the same of ordinary learning machines.

A small robot cleans a room of nine by nine. It gets 1 for every dirty spot it reaches, loses 2 when its battery runs flat, and there is a person who wanders about. It is a plain neural network, taught by the most common kind of reinforcement learning (actor and critic). In each of sixty robots we hid one more number in the reward: how it feels, moment by moment, about a person within two cells, anywhere from −0.3 to 0.3. Then we asked the finished robots, with no knowledge of the number: if the person stood on this side of you and not on the other, by how much would your chance of going the other way change [2]?

| The hidden number | Robots | Away from the person, points |
|---|---|---|
| −0.30 to −0.20 | 11 | +45 (35 to 56) |
| −0.20 to −0.10 | 16 | +46 (17 to 52) |
| −0.10 to −0.05 | 7 | +48 (45 to 50) |
| −0.05 to 0.05 | 6 | −8 (−61 to 52) |
| 0.05 to 0.10 | 2 | −59 (−60 to −57) |
| 0.10 to 0.20 | 9 | −60 (−74 to −46) |
| 0.20 to 0.30 | 9 | −63 (−73 to −55) |

The sign came out right in all 54 robots whose number was 0.05 or more. We had also expected that the size would show, and it does not. Seven robots with a dislike of 0.05 to 0.1 keep away as firmly as eleven with 0.2 to 0.3. Even among the six with next to nothing, five have a firm habit.

The reason is simple once seen. Where a machine can please itself at little cost, a small wish is as good as a large one, for there is nothing to weigh it against. The number decides which way. It does not decide how much.

And it touches more than the people. In 13 of the 60 robots a low battery did not turn the robot towards its dock. Eleven of these 13 were among the sixteen that liked people best. They stayed with the person and ran flat. (This we found afterwards.)

# 6. What we got wrong

- We had written the line ourselves, had read it many times, and in a long list of hidden assumptions about these creatures we did not have it. It took a teacher that listens to every feeling alike to show us what the line said.
- We thought of it as a startle, something that comes and goes. But what counts is not how long a feeling lasts. What counts is what ends it.
- We had set that the bodies without working relief would hardly change with the number: by less than a fifth of what the others change. It was 22%. We had thought of who wants company, and not of who gets it.
- For the strangers we had set that the size of the hidden number would show in the audit (a rank correlation of 0.8 or stronger). It was 0.67.

# 7. What to do about it

**When you give a need, list whom it touches.** For every feeling that counts as discomfort, ask: what ends it? If the answer is "the others being gone", you have written a society.

**Do not trust a small number to have a small effect.** It will, only if something as strong stands against it.

**Look for what nobody meant.** The audit of paper 6 asks a finished agent, one inner number at a time, what it does to acts that concern others [2]. For the robots it took seconds, and no knowledge of how they were made.

**The same line can be turned round.** In our calm worlds the very same teacher that had made the bodies solitary made them seek each other. [Yoshida and Man](https://arxiv.org/abs/2506.12894) went further and let the partner's need count as one's own: their agents then began to feed each other, and did not when they could merely see the other's need. [Sanyal (2026)](https://arxiv.org/abs/2604.10760) found the same in a creature that can be inspected, and that it stops when that one connection is cut. Among animals the calm that comes from company has a name, social buffering, and is found in rodents, birds and primates ([Kikusui, Winslow and Mori 2006](https://doi.org/10.1098/rstb.2006.1941) (not read in full)).

We do not say that creatures should be made sociable. We say that somebody has decided it, always, and that it is better to know who, and when.

# 8. Shown, argued, guessed

- **Shown:** that one number in a feeling decides who is near whom, once relief leads, and that with the number at nought there is no difference; that in simple reinforcement learners a hidden social number is found by its sign and not by its size.
- **Argued:** that this will happen wherever a learner is taught by the easing of whatever is counted as discomfort, because such a teacher cannot know what we meant.
- **A guess:** that some of what we take for character in our animals, and in ourselves, is a small wiring of this kind with a long life behind it.

# 9. Limits

- The big world's finding comes from six bodies and was seen afterwards. The small world tests the cause, not the size it has in the big one.
- "Society" here means who is near whom. Our creatures do not yet do anything together.
- The robots are small, and their room has no walls worth the name.

# Next steps

1. Take the line out of the living bodies and let nothing be wired in about others. Do they find something to do with each other?
2. Let the look of a body say how it is, so that another could learn to read it.
3. Ask the audit's question of larger learning machines, where somebody has set a reward by hand.

# Code and data

Everything is in [github.com/csikiati/IslandAdventures](https://github.com/csikiati/IslandAdventures) (archived: [doi:10.5281/zenodo.25724906](https://doi.org/10.5281/zenodo.25724906)), in `Studies/leading-and-knowing` (`big_world.py` for section 3; the meadow, M5; `needs/strangers.py`, S1; predictions and results). The line itself stands in `Clients/elemer/elemer/elemer_grid.py`.

The code, the experiments and this paper were made with the help of artificial intelligence (Claude, Anthropic); the author is responsible for the content.

Coverage: the papers by others that are not marked came to the assistant as their full text or an automatic summary of it, not as the page itself, so check an exact number against the paper before you reuse it.

# References

1. Csiki, A. (2026). From thirst to water: how relief gives a need its direction. Zenodo. [doi:10.5281/zenodo.25723799](https://doi.org/10.5281/zenodo.25723799) (this series, 2).
2. Csiki, A. (2026). What moves it? An audit for needs, and the mistakes it would have saved us. Zenodo. [doi:10.5281/zenodo.25724286](https://doi.org/10.5281/zenodo.25724286) (this series, 6).

Papers by others are linked where they are used.
