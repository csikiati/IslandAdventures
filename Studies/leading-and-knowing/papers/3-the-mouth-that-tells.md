---
title: "The mouth that tells: how true must a sign be before a feeling can be read?"
---

December 27, 2026 · Attila Csiki

Cite as: Csiki, A. (2026). *The mouth that tells: how true must a sign be before a feeling can be read?* Zenodo. [doi:10.5281/zenodo.25723895](https://doi.org/10.5281/zenodo.25723895).

# Abstract

Endolexis, "reading inwards", says that a mind understands its inner states through what goes with them outside. This paper asks the next three questions. How true must the outer sign be? How long does it take to learn it? And what is the reading good for, once it is there?

Olvasó is a small program that learns to read its own states. We gave it bodies that dry out and grow thirsty, and changed one thing only: how far their mouths tell of their own thirst.

- **There is a ceiling, and a short law gives it.** A word can stand for a feeling only if the feelings that came with it were alike. From this alone follows how much of a feeling can ever be read from a given sign. Below about half of the feeling's movement a sign is worth little; above three quarters it is worth nearly everything. After 24 sessions of life the law was right within 12 points in 30 of 30 cases. In lives half as long it was not: 43 of 66.
- **There is a wait, and most of it is doubt.** Hunger had an honest sign from the first day, the belly, and was still read only after about 15 sessions. With a third of the doubt it took 5, and the reader believed no more that was untrue.
- **A blurred feeling cannot be named, however honest its sign is.**
- **A lying sign is not believed.** When the mouth told another body's tale, thirst was read 0% of the time, in all six bodies.
- **What is only known can lead.** When thirst itself no longer reached the hands of our bodies, and only what was read of it did, they went to water nearly as well as before. Beside a clear feeling, knowing added nothing. But when the feeling faded, words that could wake it did its whole work: 98% of the drinks were kept, against 80% without them. They did so only as long as they kept their old meaning. In a dictionary that went on being written they had lost it within one session.

For people the lesson may be plain. Before asking why somebody does not feel a thing, ask what goes with it that they could notice, and how often they meet it.

# 1. Introduction: the yawn

It is evening, there is a small child, and there was too much noise. "You're tired," says her mother. "I'm not!" says the child, and cries. A few years later the same child rubs her eyes, yawns, and says it by herself: I'm tired.

What has she learned in between? Not to be tired. She could do that from the start. She has learned to tell it by the things that come with it: the yawn, the heavy eyelids, the stairs that have grown longer.

Endolexis makes this the rule and not a special case. The inside is a text in an unknown script, and the outside is the dictionary [1]. Olvasó (Hungarian for "reader") is a small program built to test it [2, 3]. Over several papers it learned to read what had an echo outside, and left unread what had none [4, 5]. A feeling that is not read does not go away. It becomes pressure, and pushes.

That is a rule of yes or no. But the signs we live by are not yes or no. We also yawn from boredom. A mouth is also dry from salt, from talking, from fear. So how true is true enough? And once the sign is good enough, why does it still take so long?

# 2. Method

## How Olvasó reads, in four lines

- **Words.** Olvasó notices short patterns that keep coming back in what it senses, and keeps an entry for each. We call these entries words.
- **Meanings.** For every word it remembers what it tended to feel when the word came, and how much those feelings differed.
- **Reading.** A feeling is read when a word it has just sensed fits. The feelings that came with that word must have been *alike* (their spread, squared, under 0.35 of the feeling's usual spread, squared). The feeling now must be *near* them (its squared distance under 0.35, in the same units).
- **Doubt.** A word is believed only when what it means has stopped wandering. Olvasó looks back over its last 3,000 meetings with the word to decide.

These numbers were chosen for earlier papers. We changed them here only where we say so.

## The bodies

Clawfield is a small world with grass, trees, water, weather and nights. Six bodies called ELEMER live there, each with an Olvasó of its own. They get hungry and thirsty. They lived two series of twelve sessions, 1,036,800 moments each, and every moment of what they felt was kept.

In those lives a dry mouth was a feeling and never a sense. Nothing outside went with thirst. So thirst was not read: strong thirst was read 2 to 5% of the time, a state that is linked to nothing 3 to 8%. Hunger did have a sign, the fullness of the belly, and came to be read.

Here a fresh reader lives through those same recorded lives with one sense: a mouth. Its moistness is one number, 1 just after a drink and 0 after 300 moments without one. We set how far the mouth tells the body's own tale. At 1 it is this body's mouth. At 0 it is another mouth, which dries just as fast and is wetted at this body's own gaps, in another order. In between it is a mixture. So every mouth has the same amount of coming and going. Only its truth differs.

For this work the reader was written again in C, to live a life in seconds. Over a whole recorded life its 1,430,000 answers were the same as the original's, every one.

## Told before, and judged after

Every question below was written down with the numbers we expected, and committed to the project's repository, which was private then, before its run. What we got wrong is in section 8.

# 3. The law

Take a feeling and a sign. For each value of the sign, look at the feelings that came with it. They have a middle, and they have a spread.

First question: is the word worth anything? Only if the spread is small enough. Second question: does it fit now? Only if today's feeling lies near the middle. How much of the time a feeling can be read is then a matter of counting:

    read  =  over all values of the sign, how often each comes
             ×  (1 if the feelings that came with it are alike, else 0)
             ×  how often the feeling is near their middle

Nothing in this speaks of Olvasó's words. It needs only a record of the feeling and the sign.

For the simplest case, a feeling and a sign that both wander plainly around their middles and share a part *s* of their movement (the square of their correlation), it becomes one line. With *c* the limit for "alike" and *f* the limit for "near":

    read  =  0                                   if  s < 1 − c
    read  =  erf( √( f / (2 (1 − s)) ) )         otherwise

With our 0.35 for both: nothing below 0.65, then 72% at 0.70, 81% at 0.80, 94% at 0.90.

The law says two things that we had not seen before we wrote it down. The threshold comes from the reader's own strictness, not from the sign. And it does not matter whose fault it is that feeling and sign part ways. A blurred feeling with an honest sign should be as unreadable as a clear feeling with a blurred one.

# 4. Results: the ceiling

![How much is read, by how true the sign is, and how long it takes, by how much the reader doubts](figures/ceiling_and_wait.png)

*A feeling is read nearly always once its sign shares three quarters of its movement (left), and how soon depends on doubt (right). Left: blue, made-up feelings (8 lives each, band from lowest to highest); circles, single bodies whose mouth tells part of the truth; squares, thirst that is itself blurred while the mouth stays honest (means of six); dashed, the law. Right: means of six bodies; the lines differ only in how far back the reader looks before it trusts a word.*

## Made-up feelings

We gave the reader slow, plain, made-up feelings, each with a sign that shares a known part of its movement (120 lives of 400,000 moments for each strictness).

| The sign shares | Read | The law |
|---|---|---|
| 0.40 | 17% (14 to 26) | 0 |
| 0.50 | 35% (29 to 41) | 0 |
| 0.60 | 56% (49 to 62) | 0 |
| 0.70 | 75% (71 to 79) | 72% |
| 0.80 | 87% (86 to 89) | 81% |
| 0.90 | 96% (95 to 96) | 94% |
| 1.00 | 99% | 100% |
| *a feeling linked to nothing* | *0.6 to 1.2%* | *0* |

Above 0.70 the law holds within 6 points. Below, the reader does better than the law allows: it does not fall off a step but slides down a slope. The reason is that Olvasó does not listen to one word at a time. It may read by any of the last sixty, and sixty weak chances are worth something. The law is a floor there, not a ceiling.

Made stricter (0.2 instead of 0.35), the reader needs more truth: it reads half the time at 0.78 instead of 0.57. Made easier (0.5), it needs less, 0.40, and pays for it: it then "reads" the feeling that is linked to nothing 10 to 15% of the time. So how strict to be is a real choice, and the law shows what each choice costs.

## The recorded lives

Now the real thing: thirst as it was felt in six lives, and a mouth of our making. Strong thirst (0.3 and more), after 24 sessions:

| The mouth's own share | Shares with thirst | Read, six bodies | The law, from the record alone |
|---|---|---|---|
| 1 | 1.00 | 98 to 100% | 100% |
| 0.8 | 0.94 | 95 to 99% | 100% |
| 0.6 | 0.68 | 74 to 76% | 67 to 76% |
| 0.4 | 0.30 | 17 to 28% | 23 to 31% |
| 0 (another's tale) | 0.00 | 0% | 0% |

All 30 cases lie within 12 points of the law. The bodies differ in how often they are thirsty and in how they drink. The law takes that from the record, and needs nothing else.

After only 12 sessions 43 of 66 cases were within 12 points, fewer than the three quarters we had promised. The misses are nearly all on one side: less was read than could be. The most telling is body B. It had an honest mouth and read its strong thirst 75% of the time, where the others read 93 to 100%. We asked the reader why. In 24% of those moments a word was there that fitted, and was steady, and was not believed. B is rarely thirsty. It had not yet met its thirst often enough to trust what it had learned.

So the sign sets how much can be known. Time, or rather doubt, decides when.

## Living bodies

In the replays the mouth could not touch the life. So we gave it to living bodies as well, whose hands could also see it. In the plainer world of papers 1 and 2, with 240 bodies for each kind of mouth, strong thirst was read in 87 to 89% of its moments with an honest mouth, in 43 to 55% with a mouth that tells six tenths of the truth, and in 0.2% with one that tells another's tale [6]. In the big world we have only short lives so far, 24 of 54 days each. There it was 57 to 99%, 19 to 99% and 0 to 21%.

## A blurred feeling

The law says that a blurred feeling is as unreadable as a blurred sign. We left the mouth honest and blurred the thirst itself, moment by moment, before the reader got it.

| Blur | What the honest sign can still share | Read, all waking moments | The law, from the record |
|---|---|---|---|
| none | 1.00 | 100% | 100% |
| 0.06 | 0.83 | 92% | 87% |
| 0.08 | 0.73 | 83% | 78% |
| 0.10 | 0.64 | 60% | 47% |
| 0.12 | 0.55 | 20% | 14% |
| 0.15 | 0.44 | 6% | 9% |
| 0.20 | 0.30 | 0% | 0% |

It falls off as the law says, and here steeply, because a blur that changes every moment cannot be guessed from the last sixty words. The mouth was perfectly honest throughout.

This has a consequence worth stopping at. In this mind the outer sign cannot repair a poor feeling, because the sign's whole meaning was learned from that feeling. The dictionary is written in the hand of the one who feels. A person who has never felt a thing clearly cannot learn its name from its signs alone. Somebody else has to tell them.

# 5. Results: the wait

Hunger had an honest sign from the beginning. The belly's fullness is as good an echo as a feeling can have. Yet in the living bodies hunger was read half of the time only after 13 to 23 sessions.

We first blamed the early days: a new body's hunger is wild, and early meanings would have to be unlearned. That was wrong. Readers born later into the same lives, at the fifth, ninth or thirteenth session, needed about as long: 11 and 14 sessions in the middle case, and those born at the thirteenth mostly did not get there in the twelve they had.

What holds them back is doubt. When we changed only how far back the reader looks before it trusts a word, this happened (hunger of 0.2 to 0.38, six bodies; the last column is a state linked to nothing, when it is active):

| Looks back over | Hunger read, sessions 1 to 6 | 7 to 12 | 13 to 18 | 19 to 24 | Believes what is untrue |
|---|---|---|---|---|---|
| 100 meetings | 70% | 81% | 78% | 73% | 5 to 8% |
| 300 | 65% | 81% | 77% | 73% | 2 to 5% |
| 1,000 | 26% | 72% | 75% | 72% | 0.2 to 1% |
| 3,000 (ours) | 5% | 15% | 50% | 65% | 0 to 0.7% |
| 10,000 | 5% | 1% | 1% | 4% | 0 to 0.7% |

With a third of the doubt, hunger was read half the time after 5 sessions instead of 15 (medians of six; for readers born later 3 to 4 instead of 11 to 14).

Too little doubt, and the reader knows quickly and also knows things that are not so. Too much, and it never knows what it could have known for years. Ours was longer than it needed to be. A thousand meetings would have been as safe and three times as quick. We had set three thousand once, in a smaller world with quicker feelings, and had not asked again.

Doubt is counted in meetings, not in days. So a rare feeling pays for it most. That is why hunger waited so long, and why B's thirst was still doubted.

# 6. Results: what knowing is good for

Until here reading changed nothing that a body did. Its words went into speech and nowhere else. So we opened a way from the reader to the hands. What is read of thirst, the settled meaning of the word that fits, became one more number from which an act is chosen, and nought when nothing is read. Then we cut the direct way. In some bodies thirst itself no longer reached the hands. All they had was what they knew of it. (Forty small worlds of six bodies for each row; as always half of the bodies learn from relief and half get their relief at random [7].)

| What reaches the hands | Strong thirst is read | Thirst leads to water it sees, points | Time thirsty |
|---|---|---|---|
| Thirst, felt | 87% | 9.2 (8.2 to 10.2) | 25.8% |
| Only what is known of it; the mouth tells the truth | 86% | 8.1 (7.3 to 8.9) | 26.5% |
| Only what is known of it; the mouth tells another's tale | 0% | 1.3 (1.0 to 1.6) | 28.5% |
| Neither (it is known, but the hands do not get it) | 88% | 0 | 28.4% |
| Both | 85% | 8.8 (7.8 to 9.7) | 25.6% |

A body that only knew its thirst went to the water nearly as well as one that felt it, and learned it as fast. Relief did the teaching in both. In bodies that got their relief at random neither the felt nor the known thirst led anywhere (0.1 points each). Knowing gave relief something to teach with. It did not teach.

When a body had both, they shared the credit. A quarter of relief's word for going to the water then spoke by what was known, three quarters by what was felt. Together they led no further than the feeling alone, and the body was thirsty for no less time. So to somebody who feels clearly knowing adds nothing, as far as going to the water is concerned. It is worth something to the one who does not.

# 7. Results: when the feeling fades and the words remain

Knowing is worth something to the one who does not feel. So we took the feeling away from bodies that had known it. For twelve sessions they lived with an honest mouth and learned its words. From the thirteenth on they felt their thirst at a quarter of its strength. The mouth went on telling the truth, to the reader and not to the hands. (Forty worlds of each kind; bodies that learn from relief.)

| From the thirteenth session on | Drinks in a session, before → at the end | Kept | Time with a dry mouth at the end |
|---|---|---|---|
| nothing fades | 224 → 226 | 101% (99 to 103) | 26% |
| thirst fades; words reach only speech | 224 → 179 | 80% (78 to 82) | 37% |
| thirst fades; a word can wake the feeling it stands for | 228 → 183 | 80% (78 to 82) | 36% |
| the same, and nothing more is written into the dictionary | 228 → 224 | **98%** (97 to 100) | 27% |

*Before: sessions 7 to 12; at the end: 19 to 24. In brackets the 95% interval over worlds.*

![Drinks in a session, before and after the thirst has faded](figures/words_outlive.png)

*Words can do the work of a lost feeling, if they are kept from fading with it. Means of forty worlds and their 95% intervals. Until the twelfth session the lives in each pair of lines are the same.*

The last line is what one would wish for. When the mouth said *dry*, the old thirst was there, as strong as it had been, and the hands had long known what to do with it. The words of their healthy days did the whole work of the lost feeling. These bodies lived as if nothing had happened to them.

The third line is the warning. There, too, a word could wake the feeling, and it came to nothing. Already in the first session after the fading they drank no more than bodies without such words (189 times both, against 222 in the last line). The dictionary had gone on being written, as a living one does, and it is written by the one who feels. *Dry* had meant a strong thirst. Now it came along with a faint one, over and over, and soon a faint one was all it meant. The feeling faded and took its words with it.

The first paper of Endolexis called the world outside an external dictionary [1]. Here is a reason for one that we had not seen. A dictionary kept in the head changes with the head. What stands written outside does not: in one's own hand from better days, or in somebody who has known one for a long time and says, *you are thirsty now, I know that face*. For our bodies this is shown. For people it is a guess, and we would like it to be tried.

## When the feeling is blurred

A feeling can also fail without fading. We blurred the thirst on its way to the hands, moment by moment. Some of the bodies had an honest mouth that their hands could see, others a mouth that told another's tale.

| Blur (thirst itself moves by 0.13) | Time with a dry mouth: honest mouth | another's tale | Difference |
|---|---|---|---|
| none | 25.4% | 25.3% | 0.1 (−0.9 to 1.2) |
| 0.05 | 26.0% | 26.0% | 0.1 (−1.2 to 1.3) |
| 0.1 | 25.2% | 27.8% | −2.6 (−3.9 to −1.3) |
| 0.2 | 24.7% | 28.0% | −3.3 (−4.4 to −2.1) |
| 0.4 | 25.0% | 28.2% | −3.2 (−4.2 to −2.2) |

*Forty worlds each; bodies that learn from relief.*

Without an honest sign a blurred thirst soon led nowhere, and its bearers were as thirsty as bodies that learn nothing from relief (28 to 30%). With an honest mouth in view they lost nothing. Relief had moved over to the sign. What it says for going to the water by the mouth alone nearly doubled, from 0.28 to 0.52, and that is as much as it says of a clear thirst.

This takes no reading. To be led one need not be told [8]. The sign had been there whenever something eased, and that was enough. So an honest sign does two things for a need. It lets it be known. And if it is felt poorly, it does its work.

# 8. What we got wrong

- **The law came too early.** We had set that it would hold within 12 points in three quarters of the recorded cases after twelve sessions. It held in 65%. Only later, over 24 sessions, was it right everywhere. The law says what can be known, and we had judged it before doubt was done.
- **There is no step.** The one-line law says: nothing below 0.65. The reader begins to climb at 0.3. We had tested words one at a time in our heads, and it listens to sixty.
- **The wait is not a matter of a wild childhood.** We had believed that a body's early days had to be unlearned. Readers born into a settled life wait as long.
- **The wait does not come out at one number.** We had set 8 to 18 sessions, whenever a reader is born. Of 24 readers 12 were inside, 5 outside, and 7 had too little time left to tell.
- **A blurred feeling fades a little later than we had said.** At 0.55 it was still read 20% of the time; we had set less than 10%.
- **What a blurred feeling keeps.** We had thought that relief's word for a blurred thirst would fall off as slowly as the thirst loses its truth. It falls much faster: with four fifths of the truth left, three tenths of the word. What the feeling loses goes to other things in view.
- **What an honest mouth keeps.** We had set that with it at least 70% of the lead is left at the strongest blur. By our count it was 25%. The count was not fit for the question. It moves the mouth only as far as it goes along with the *blurred* thirst. How the bodies lived says it better (section 7).
- **Known thirst is worth a little less than we had said.** Bodies that only knew their thirst were to be thirsty for at least 2 points less of their time than those that neither felt it nor were told. It was 1.9.

# 9. What this may mean for people

We have shown nothing about people. But others have, and it fits.

- **For a small child the honest sign may be another person.** The mother in our first lines does something for which there is a theory, and it is the nearest relative of ours that we know. [Gergely and Watson (1996)](https://pubmed.ncbi.nlm.nih.gov/9119582/) hold that an infant cannot at first tell its own feelings apart by looking inwards. It learns to when a parent gives them back to it, a little exaggerated, in a face that moves when it is moved. They call this social biofeedback. They also say that it is still largely a guess. (We read it in its [Hungarian version of 1998](https://epa.oszk.hu/05200/05246/00010/pdf/EPA05246_thalassa_1998_1_056-105.pdf), which is free.) Of hunger [Bruch (1969)](https://doi.org/10.1097/00005053-196908000-00002) (not read in full) had said that knowing it is not inborn, and that it is learned rightly or wrongly by the way others answer; [Harshaw (2008)](https://doi.org/10.1016/j.dr.2008.08.001) follows this line from the doves of 1912 to our time. So it is not our thought that the inside is learned from the outside. What we add is that any honest sign will do, a mouth or a belly as well as a face, and how honest it has to be.
- **An inner state can become readable when an honest sign is put beside it.** People with diabetes often cannot tell when their blood sugar is falling. Blood glucose awareness training lets them guess, then look at the meter, again and again. In a randomised trial with 111 adults, those who were trained came to notice 65% of their low values instead of 53%, and those who only met to talk 48% instead of 54%. Severe episodes fell from 1.6 to 0.1 in half a year with the training and stayed at 1.8 without it ([Schachinger et al. 2005](https://doi.org/10.1007/s10865-005-9026-3); the earlier American study is [Cox et al. 2001](https://doi.org/10.2337/diacare.24.4.637) (not read in full)).
- **And the pressure can fall when it does.** In a randomised trial of 121 autistic adults, people practised telling their own heartbeats and were told each time how many there really had been. They became better at it, and their anxiety three months later was lower than after a control training (31% against 16% met the trial's mark for recovery), though half of the people were lost by then ([Quadt et al. 2021](https://doi.org/10.1016/j.eclinm.2021.101042)). Endolexis would say: what can be read stops pushing. The trial does not prove that this is why.
- **Thirst itself may be read by the mouth.** Five young men who could drink whenever they liked rated their thirst, the dryness of their mouths and its bad taste higher when they were about to drink, while nothing measured in their blood had changed ([Phillips et al. 1984](https://doi.org/10.1016/0031-9384%2884%2990154-9) (not read in full)).
- **When the feeling goes, the signs may go with it.** Among 188 people in British care homes one in five was dehydrated, and asking them whether they were thirsty told no more about it than a coin ([Hooper et al. 2016](https://doi.org/10.1093/gerona/glv205)). A review of 67 tests, dry mouth and feeling thirsty among them, found none that can be relied on by itself in older people ([Hooper et al. 2015](https://doi.org/10.1002/14651858.CD009647.pub2) (not read in full)). For them the dictionary has lost the page. Another paper of this series asks what could be put in its place [9].

Three pieces of advice follow from the law, for anyone who has to teach a person, or build a machine, that should know how it is.

1. **Ask first what goes with it.** If nothing outside changes with a state, no patience and no practice will make it readable.
2. **Prefer the honest sign to the strong one.** What counts is how much of the feeling's movement the sign shares, not how loud it is.
3. **Arrange meetings.** Knowing is counted in meetings with the state. A rare state needs occasions, close together, with the sign beside it.

# 10. Shown, argued, guessed

- **Shown** in this reader: the law for the ceiling, on made-up feelings and on thirst in six lives; that the wait follows doubt; that a blurred feeling is not read; that a lying sign is not believed; that a need which is only known can lead, once relief has taught with it. And that, where a feeling has faded, its old words can do its work if they can wake it and are kept from fading with it; and that an honest sign in view makes up for a feeling that is blurred.
- **Argued:** that the law holds for any reader that trusts a sign only when what came with it was alike. It is arithmetic, but other minds may read in other ways.
- **A guess:** that people's readings of themselves follow anything of the kind. The trials above fit it. They were not made to test it.

# 11. Limits

- One need, made readable by one made-up mouth. In the replays it could not change how the body lived; in the living bodies the big world has given only short lives so far.
- The law for the recorded lives was fitted to nothing, but it was judged at 24 sessions after it had missed its mark at 12. That order matters, and we say it.
- "Read" is this program's own count of moments when a trusted word fits. Whether anything is lived in those moments the numbers do not say.

# Next steps

1. Give living bodies in the big world a mouth for a whole series, and let what they read reach their hands.
2. Let doubt be learned: more of it where believing wrongly has cost something, less where the state is rare.
3. Keep an old meaning beside the new one, so that a reader could notice that it is no longer the word that has changed but the one who feels.
4. Try the law on people's records: a glucose meter and a diary of guesses hold everything it needs.

# Code and data

Everything is in [github.com/csikiati/IslandAdventures](https://github.com/csikiati/IslandAdventures) (archived: [doi:10.5281/zenodo.25724906](https://doi.org/10.5281/zenodo.25724906)), in `Studies/leading-and-knowing`: the predictions (`PREDICTIONS.md`), the results against them (`RESULTS.md`), the reader (`src/reader.c`), the experiments (`known.py` for K1, K2 and K3; `experiments.py` for F1 to F4) and the six recorded lives (`data/`).

The code, the experiments and this paper were made with the help of artificial intelligence (Claude, Anthropic); the author is responsible for the content.

Coverage: the papers by others that are not marked came to the assistant as their full text or an automatic summary of it, not as the page itself, so check an exact number against the paper before you reuse it.

# References

1. Csiki, A. (2026). Reading Ourselves: An External Dictionary for Internal States. Zenodo. [doi:10.5281/zenodo.23857768](https://doi.org/10.5281/zenodo.23857768)
2. Csiki, A. (2026). Olvasó: an entity that reads itself. Zenodo. [doi:10.5281/zenodo.23857948](https://doi.org/10.5281/zenodo.23857948)
3. Csiki, A. (2026). Endolexis v0: Olvasó in a toy world. Zenodo. [doi:10.5281/zenodo.23858275](https://doi.org/10.5281/zenodo.23858275)
4. Csiki, A. (2026). The symbiote in a toy world: Olvasó among processors. Zenodo. [doi:10.5281/zenodo.24051218](https://doi.org/10.5281/zenodo.24051218)
5. Csiki, A. (2026). The wall it cannot feel: can Olvasó sense its own limits? Zenodo. [doi:10.5281/zenodo.24217631](https://doi.org/10.5281/zenodo.24217631)
6. Csiki, A. (2026). Push, lead, be known: three things a feeling can do. Zenodo. [doi:10.5281/zenodo.25714011](https://doi.org/10.5281/zenodo.25714011) (this series, 1).
7. Csiki, A. (2026). From thirst to water: how relief gives a need its direction. Zenodo. [doi:10.5281/zenodo.25723799](https://doi.org/10.5281/zenodo.25723799) (this series, 2).
8. Csiki, A. (2026). Led, not told: what a test of feeling can see. Zenodo. [doi:10.5281/zenodo.25724089](https://doi.org/10.5281/zenodo.25724089) (this series, 5).
9. Csiki, A. (2026). A lamp that goes out when you drink: what could stand in for a thirst that is no longer felt. Zenodo. [doi:10.5281/zenodo.25724386](https://doi.org/10.5281/zenodo.25724386) (this series, 7).

Papers by others are linked where they are used.
