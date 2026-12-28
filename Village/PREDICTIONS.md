# What we expect of the village, written down before its runs

27 December 2026. The village was built and tried out first (seeds up to 1000: "the trial runs"). Everything below is asked of villages that nobody has seen (seeds 1001 and up), and this file was committed before the first of them had lived, in a repository that was private then. `judge.py` holds the results against each mark, and we keep every miss.

Two kinds of marks stand here, and they are worth different things.

- **Repeated** (R): we have seen it in trial runs, and say that it will come again. Such a mark can only show that we did not fool ourselves with a few villages.
- **From a law** (L): worked out beforehand from the reader's own rules, or from one number measured elsewhere, for villages with settings that we have never tried. Such a mark can show the law wrong.

## The question

Nobody in the village is paid for talking, nobody tries to tell anybody anything, and no word means anything beforehand. Do words come about? For what, and for what not? What are they worth, and to whom? And can we say beforehand, with numbers, where words end?

## The laws

A word means what went with it. Of all the moments in which a hearer hears a word and writes down what goes with it, let the hearer have the thing itself in the part *q* of them. We call *q* the **company** of the word. Let *p* be how often it has the thing anyway. Then the word says the thing with the strength (q − p) / (1 − p), and

    it is used       from   q = p + m (1 − p)                            m: the least that a word must say (0.2)
    it is believed   from   q = 1/2 + sqrt( 1/4 − c p (1 − p) )          c: how alike the things that went with it must be (0.35)

Three things keep the company under 1, and each gives a law.

1. **The common world.** A thing that only the part *P* of the village can see has the company *P*.
2. **Lessons and news.** Where the hearer has the thing too, a hearing is a lesson. Where only the caller has it, it is news. If nobody looks to where the voice comes from, both are written down, and the company is the part of the lessons. So a word that is believed can carry hardly any news: with *p* = 0.2 one piece for 16 lessons.
3. **The shared feeling.** A feeling without any outer sign, of which two bodies have the part *r* in common (its correlation), and which is voiced when it stands out by more than *b* spreads: at those moments it has the mean *M* and the variance *v* (counted from *b* and the voice's own habits), and in the hearer the mean *rM* and the variance 1 − r²(1 − v). So a mood of the village's make is used from r = 3m/M and believed from r = sqrt((1 − c)/(1 − v)).

A fourth law is about the word and its speakers.

4. **A word and its speakers.** If a newcomer takes *t* moments on average to get a word from bodies that all have it, and each body stays *T* moments, then the part *x* of the bodies that has the word solves x = 1 − (1 − exp(−ax))/(ax), with a = T/t. For *a* under 2 only x = 0 does: the word dies out.

The laws are in `laws.py`. A simpler form of the fourth (1 − 1/R, from lessons counted instead of the time timed) failed in the trial runs, 0.90 expected and 0.41 found, and was given up before these runs.

## The marks

**W1. Words come about** (60 villages of 8 bodies, 400,000 moments; R)

- 1a. In the last quarter at least 95% of all pairs of bodies have the same word for water, for fruit, and for the flower that nobody needs.
- 1b. For thirst and for hunger at least 90%.
- 1c. For the secret thing, which each place shows to one body only, and for the mood that nobody shares, at most 5%.
- 1d. When a voice names water, fruit or a flower that the hearer does not see, the hearer takes it for the right thing in at least 75% (about a fifth of the voices from far away are misheard).
- 1e. The words for thirst and hunger are used by all and believed by nobody: at most 2%.
- 1f. The useless flower is understood as often as water, within 5 points.
- 1g. All eight have the same word after at most 15,000 moments for water and for fruit, 20,000 for the flower (medians), and there is no village without.

**W2. What the words are worth** (the same 60 villages with ears, deaf, with every syllable swapped by chance, and with a language that we gave them; R)

- 2a. With ears the discomfort is at least 40% lower than among the deaf, and lower in at least 58 of 60 villages.
- 2b. With swapped syllables it is the same as among the deaf, within 0.01.
- 2c. Their own language brings at least 90% of what the given one brings.
- 2d. Told of water that it does not see, a thirsty body sets out for it in at least 75% of its choices, a hungry one and one that needs nothing in at most 30%. The same the other way round for fruit.
- 2e. Told of a flower, at most 30%, whatever it needs.
- 2f. The time in which no need presses is longer by at least 12 points.

**W3. What it takes** (one thing changed at a time, 30 villages each; R)

- 3a. Nobody looks to where the voice comes from, and every hearing weighs the same: no common words (at most 10%), and no use (within 0.03 of the deaf).
- 3b. Nobody looks, but near voices teach more than far ones: words for water and fruit (at least 90%) and at least 80% of the usual gain.
- 3c. The word reaches the hands as a bare number instead of waking the sight: at least 90% of the usual gain.
- 3d. Relief credited at random: words understood as usual (at least 70%), and under a quarter of the usual gain.
- 3e. A body's own voice teaches it as much as that of others: words for water as usual (90%), and no common words for thirst and hunger (at most 50% of the pairs).
- 3f. What was only told is passed on as if it were seen: words shared (90%) and hardly understood (at most 40%), at most half of the usual gain.
- 3g. Speaking is an act like others, chosen by the hands: words for water and fruit (90%), at least 80% of the usual gain, although relief has nothing to say for it.
- 3h. Every word is believed, however unlike the things that went with it: thirst and hunger are understood too (at least 60%), and it is worth nothing (within a tenth of the usual gain).
- 3i. Eight syllables in place of 32: words for water and fruit (90%) and not for the flower (under 50%).
- 3j. Two, three and sixteen bodies: a word for water (90%), and an easier life in at least 27 of 30 villages.
- 3k. The language that we gave them serves them worse than their own, in at least 24 of 30 villages, and where nothing is misheard the difference shrinks to 60% of it or less. (In theirs most syllables mean nothing. So a misheard word is mostly no word, and in ours it is always a wrong one.)

**W4. The common world** (24 settings never tried: three kinds of village, eight parts of the village that can see the thing, 8 villages each; L)

- 4a. How surely the word says the thing: within 0.10 of the law, worked out from the plan alone, in at least 20 of 24.
- 4b. Within 0.05 of the law worked out from the company that the word really had, in at least 20 of 24. (The two differ, because those who can see a thing meet at it.)
- 4c. The word is shared by at least 80% of the pairs wherever the law puts it 0.15 above what is needed for use, and by at most 30% wherever it puts it 0.10 below. One exception allowed.
- 4d. At least 90% have a word that they can believe wherever the law puts its spread at three quarters of the limit or less, at most 10% wherever it puts it 1.3 times above. One exception allowed.

**W5. The shared feeling** (24 settings never tried: three kinds of voice and strictness, eight degrees of sharing, 8 villages each; L)

- 5a. How surely the word says the mood: within 0.06 of the law in at least 20 of 24.
- 5c, 5d. As 4c and 4d.

**W6. Lessons and news** (nobody looks; 16 settings never tried, 8 villages each, three words; L)

- 6a. How surely the word says the thing: within 0.06 of the law, worked out from its company, in at least 80% of the cases.
- 6b. Shared by at least 80% where it carries at most half of the news that the law allows for use, by at most 20% where it carries 1.5 times as much or more. Three exceptions allowed.
- 6c. Believed (at least half of the time) where it carries at most 0.7 of the news that the law allows for belief, and not (at most 10%) where it carries 1.5 times as much or more. Three exceptions allowed.

**W7. A word and its speakers** (two kinds of village, one of them never tried, seven speeds of coming and going, 8 villages each, three words. The time a newcomer takes is measured in calm villages, everything else follows; L)

- 7a. Where words do not reach the hands: the part of the bodies that has the word is within 0.12 of the law in at least 80% of the cases.
- 7b. The village's word stays the same one from one report to the next (at least 90%) wherever a life is at least 6 times as long as a newcomer takes, and does not (at most 30%) where it is at most 2.2 times as long. Two exceptions allowed.
- 7c. Where words reach the hands: within 0.15 in at least three quarters of the cases.

**W8. Words bring together those who teach them** (30 villages in which words reach the hands, and the same 30 in which they do not; R)

- 8a. At least three times as many lessons about water.
- 8b. At least twice as many about flowers.
- 8c. Another body is in sight at least one and a half times as often.

**W9. The first time** (30 villages that were deaf for 200,000 moments, so that their hands are skilled and have never been told anything; R)

- 9a. In the first five choices in which a body needs what it is told of and does not see it, it sets out in at least 80%, and within 10 points of how often it does so for a place in sight.
- 9b. Also where the word is a bare number that the hands have never met: at least 80%. (We had expected the opposite, and were wrong in the trial runs.)

**W10. Those who come** (20 villages that speak and the same 20 deaf; newcomers whose hands know nothing; R)

- 10a. From its 2,500th to its 20,000th moment a newcomer has less discomfort among bodies that speak, in at least 18 of 20.
- 10b. It has the word for water after at most 3,000 moments on average. The first village took about 8,500 to find it.

**W11. A river** (12 villages for each ferry; R)

- 11a. Without a ferry: the same words on the same bank (95%), other words on the other (at most 10% the same).
- 11b. With a ferry that changes two bodies every 25,000 or every 10,000 moments, one language (90% across).
- 11c. In between, the oftener the ferry the more they share.

**W12. The first reader listens** (Olvasó as it was built, not the village's simpler one; its only sense is how lately somebody else said the village's word for a mood; 8 villages for each degree of sharing; L)

- 12a. It reads its own strong mood in at most 5% of its moments where moods share nothing or half of their movement.
- 12b. In at least 40% where they share nine tenths or all of it.
- 12c. Within 0.15 of the law of the echo (paper 3), worked out from the record, in at least 80% of the villages with 0.8 or more.
- 12d. By the word of another village: at most 2%.

**W13. The numbers that we chose** (18 numbers of the village, each halved and doubled, 6 villages each with ears and without; never tried)

- 13a. Words for water and fruit are shared (90%) after at least 32 of the 36 changes.
- 13b. Life is easier with words after at least 32 of the 36.

**W14. Who goes** (added later on the same day, before any run with bodies that leave by lot, trial runs included; L)

The fourth law holds for stays of any length. A word lives on if the average time that those who are there have been there is longer than the time it takes to learn it. If all stay equally long, that average is half of a stay, and so *T* must be more than 2*t*. If one is drawn by lot to go, some stay long and many a short while, the average is a whole mean stay, and *T* need only be more than *t*: then x = 1 − 1/a. (This is the law of [Nowak 2000](https://doi.org/10.1006/jtbi.2000.1085).) So with the same average stay a word should do better where chance decides who goes. Six speeds, 12 villages each, words that do not reach the hands.

- 14a. The part of the bodies that has the word is within 0.12 of its own law in at least 80% of the 36 cases.
- 14b. Where the two laws lie more than 0.15 apart, more bodies have the word where they leave by lot, in at least 80% of the cases.

**W15. The price of a word** (added after W3 had been seen, and before any run in which something goes unsaid, trial runs included; 30 villages each)

Two of the marks of W3 were missed in a way that says something. The given language was worse than their own also where nothing was misheard (3k). And two villages in which nobody believed the word for the flower had less discomfort than the usual one (0.23 and 0.24 against 0.28). Both could have one reason: a word for something useless sends its hearers on ways that ease nothing. The given language has such a word also for the grey things, which nobody finds who is told of them.

- 15a. If nobody ever voices the flowers, and all else is as usual, there is less discomfort in at least 24 of 30 villages, by at least 0.02 on average.
- 15b. Where nothing is misheard, the given language is worse than their own by at least 0.01, and as good, within 0.01, once it has no word for the grey things.
- 15c. With words for water and fruit alone, theirs and ours are worth the same, within 0.01.

**W16. The rare word** (added after W5 had been seen, and before these runs; L)

All three marks of W5 were missed. The law had been worked out, and tried out, for ears that never mishear, and W5 was run with the usual ones. We had thought that it would make no difference. But a mood is voiced seldom. Other words are voiced often, and those that are misheard fall on all syllables alike, the word for the mood among them. The rarer a word, the larger the part of what is written under it that belongs elsewhere. This part *n* can be counted from the voices, without looking at any dictionary, and the law has a place for it. So, in the 24 settings of W5, in new villages:

- 16a. With nothing misheard the word says the mood within 0.06 of the law in at least 21 of 24.
- 16b. With mishearing as usual, and *n* counted in, also in at least 21 of 24.
- 16c, 16d. It is believed or not as the law says, by the rule of 4d, in each of the two. One exception allowed.

**W17. A ferry that comes late** (added after W11 had been seen; 12 villages with a river for each; the ferry goes every 10,000 moments)

In W11 the ferry went from the first day. When we tried a late one on the page, two languages that had settled stayed as they were. In eight trial villages they held for more than 100,000 moments and then became one after all. We think that we can say why. Nothing in the dictionary holds two words for one thing against each other. A body that meets the other language learns its words too, and goes on saying its own, as long as it has heard that one oftener. So the second word has to catch up, and what it has to catch up with is what a body remembers (300 hearings). Then the two are level, and chance decides, village by village. The parts of this that we have seen in the trial runs are marked R.

- 17a (R). 100,000 moments after a late ferry has begun (at 100,000 moments), at most 15% of the pairs across the river have the same word for water and for fruit. With a ferry from the first day it is at least 60% after 100,000 moments.
- 17b (R). 500,000 moments after it has begun it is at least 80%.
- 17c (L). In between, from the 100,000th to the 200,000th moment after it has begun, when fewer than half of the pairs across say the same, they understand each other all the same: what is told of water and of fruit is taken rightly in at least 70%.
- 17d (L). The more they remember, the longer it takes. In that same time more pairs across have the same word with a memory of 30 hearings than with 300, and fewer with 1,000. (30 was tried, 1,000 was not.)

# Second part: looking and calling left to the hands

27 December 2026, in the evening. In the first part two things were given that need not be. A body looked by itself to where a voice came from, and its voice sounded by itself. Here both become acts of the hands, which learn from relief as all their acts do. And each body gets a share in what the others need: beside its own discomfort it feels *s* times theirs. Does a call then come to be meant?

**What we call meant.** We cannot look into a body for an intention. We can ask four things of a call. Is it done for the one who needs it (oftener when the other is thirsty, and "fruit" when it is hungry)? Is it done for what it does (does it end when nobody hears, or nobody follows)? Is it done with the other in view (does it end at once when what it was good for has ended)? And does it take into account what the other sees itself? We expect the first two and not the last two.

**How it is asked.** Every word is an act of its own ("say water"). It can be done only when what it names is so: by a body that stands at water. The needs of the others, their mean, are among the numbers that the hands choose by. We take the moments in which a body stands at the water and is in no need of it itself, and ask its hands, as they are at the end of its life: how likely would you say "water" now if the other were thirsty (a spread above its usual), and how likely if it were not (a spread below), with everything else as it was? The two chances are called *if needed* and *if not*. Their typical ratio over all pairs (the geometric mean, water and fruit together) is *the lead of its own need*. The same is asked with the other need (the hunger for "water"), with the nearness of the other body, and with a number that means nothing.

**What is given.** The share, and the numbers that tell whose need it is. That a word can be said only when it is so. Hands that remember longer what they did, learn more slowly and choose more decidedly than those of the first part (trace 0.9, gamma 0.95, eta 0.03, temperature 0.25). We chose these in the trial runs, because such hands live better. The usual hands are asked too (19i).

The villages have the seeds 2601 to 3620. Trial runs used 1 to 16. `judge.py` was written before the runs as well, and tried on three of the old villages.

**W18. Looking, left to the hands** (20 villages of 8 for each; eyes in front, 10 cells far within 30 degrees to either side and 3 cells all round; usual hands; R)

- 18a. The hands do not learn to look. In the last tenth of the life they turn to a near voice as often as in the first, within 0.03, and as often as hands whose relief comes at random, within 0.03.
- 18b. ELEMER's other teacher, which rewards an act by how much the world changes after it, does not teach it either. With it they turn less often, at most three quarters as often.
- 18c. The words come all the same. At the end at least 95% of the pairs have the same word for water and for fruit, and at least 95% of the bodies believe it.
- 18d. They come later, after 1.3 to 5 times as many moments as where the eyes turn by themselves, but after fewer lessons.
- 18e. Life is as good, within 10%.
- 18f. A look that finds nobody must teach nothing. If it is written down as "nothing there", they still share the words (90%), nobody believes them (at most 5%), and they live as if words did not reach their hands, within 10%.

**W19. A call comes to be meant** (30 pairs for each; R)

- 19a. With a share of 1: said with a chance of at least 0.65 if needed and at most 0.2 if not. The lead of its own need is at least 5.
- 19b. Each word goes with its own need. The lead of the other need is at most 1.1, that of a number that means nothing between 0.9 and 1.1. "Flower" is said at a flower in at most 20% of the choices, and neither need leads it by more than 2.
- 19c. Where nothing is shared the lead of its own need is between 1.3 and 2.3, and the chance if needed at most 0.5.
- 19d. A share without an effect does not do it. If nobody hears, if the syllables are swapped by chance (that somebody calls, and where, stays), or if the words are known and do not reach the hearer's hands: in each case the lead is at most 1 and the chance if needed at most 0.35.
- 19e. With relief at random the lead is between 0.8 and 1.25.
- 19f. If the share is felt and no number tells whose need it is, useful words are said at least 1.4 times as often as "flower", whoever needs them.
- 19g. With one hand for all words (it speaks, and says what stands out most) the call goes with both needs alike: at most 1.6 times as much with its own as with the other.
- 19h. Sharing only what is in sight teaches the opposite. A body that is thirsty hurts when it comes into sight, and it is relieved only later. So the chance if needed is at most 0.25, they are near each other at most 0.6 times as often as with the full share, and have at least 1.4 times its discomfort.
- 19i. The usual hands show it too, more weakly: a lead of at least 1.7 with the share, at most 1.4 without.
- 19j. The call does not take into account what the other sees itself: it is no rarer when the other is near (a lead of the nearness of at least 1).
- 19k. Pairs that share and hear have less discomfort than pairs that share and are deaf, in at least 25 of 30. Those whose voice sounds by itself have no more discomfort than those whose calls are meant.

**W20. How much must be shared?** (L)

The fifth law. A relief is felt against the usual spread of one's own, and never as more than three spreads: that is how the hands' teacher works. When the other, in need, drinks, its discomfort falls by *r*. Of that a body with the share *s* feels min(3, s·r / (σ·sqrt(1 + s²))) spreads, where σ is the usual spread of its own falls from one choice to the next. Both can be measured in pairs that share nothing: there *r* is 0.68 on average and σ 0.047. So with a share of a fifth another's drink is already felt nearly as much as anything can be felt, and more sharing adds nothing. Among *N* bodies the share is divided: *s* / (*N* − 1) in the place of *s*, and 1 + s²/(N − 1) under the root. The law says at which shares the lead rises. How low it begins and how high it gets, the law does not say: these two numbers were fitted to the trial runs (ln of the lead 0.53 where nothing is shared, and 1.78 more where all of a relief is felt). The way between them was not fitted.

- 20a. For the shares 0.03, 0.07, 0.12, 0.2, 0.35, 0.75, 1.5 and 3, none of them tried, ln of the lead of its own need is 0.79, 1.14, 1.57, 2.00, 2.27, 2.31, 2.31 and 2.31, within 0.3, in at least 7 of 8.
- 20b. Where the needs rise half as fast, everything that is felt is smaller (a thirsty one's drink takes 0.34 off its discomfort in place of 0.68). But so is the usual spread, and by the law the lead rises at the same shares. For the shares 0.04, 0.08, 0.15 and 0.3 (never tried) the part of the way that the lead has gone from share 0 to share 2 is within 0.2 of the law, worked out from the pairs there that share nothing, in at least 3 of 4. (We had wanted to ask this of needs that rise twice as fast. In the trial runs the lead was small there whatever was shared, 1.3 without a share and 2.4 to 3.0 with it, so there is hardly a way to measure. Those who are hard pressed call whether it is needed or not.)
- 20c. In the village of eight, for the shares 0.5, 1 and 2, the part of the way from share 0 to share 7 is within 0.25 of the law in all three.
- 20d (R). A share below nothing, the other's relief being felt as a worsening: the word is kept back from the one who needs it. The chance if needed is lower than the chance if not at −0.35, −0.75 and −1.5, falls from each to the next, and is at most 0.15 at −0.75.

**W21. Done for what it does** (20 pairs; R)

- 21a. If nobody hears from the 400,000th moment on, the chance if needed is at most 0.45 after 20,000 moments and at most 0.5 after 400,000, while it stays at 0.65 or more in the same pairs with hearing.
- 21b. It is a habit all the same. If nothing is shared any more from then on (the numbers still tell the other's need), the call goes on at first: after 2,000 moments the chance is still at least 0.8 of what it was. After 100,000 it is at most 0.6 of it.

**W22. The hands must remember** (20 pairs; R)

- 22a. What a call brings comes five to nine choices later (so it was in the trial runs). With hands that credit only their last act (trace 0) the lead is at most 1.3, with a trace of 0.15 at most 1.5.
- 22b. With 0.45 it is between 1.5 and 4.5, with 0.7 and 0.85 at least 4.

**W23. A price on the voice** (each word dries the mouth: thirst rises by 0.01, 0.03 or 0.07; 20 pairs; R)

- 23a. A price silences the idle word: "flower" is said in at most 14%, 8% and 4% of the choices at a flower.
- 23b. It silences the useful word that is dear as well. At 0.07 "fruit" has a chance of at most 0.25 if needed, and "water", which costs nothing at the water, still 0.4.

**W24. What words are worth when speaking is an act** (20 villages of four for each; R)

- 24a. In a village of four that shares, the chance if needed is at least 0.5 and the lead at least 5.
- 24b. Words that are acts are worth something only to those who share. With the share there is at most 0.6 times the discomfort of deaf ones who share. Without it the discomfort is within 20% of deaf ones who share nothing. Words that sound by themselves are worth something also to those who share nothing: at most 0.6 times the discomfort of deaf ones whose voices sound by themselves.
- 24c. Those who share nothing talk more: words are at least 1.3 times as large a part of their acts.
- 24d. If one goes and a new one comes every 100,000 moments, the words last (90% of the pairs have the same), and the calls are still meant: a chance of at least 0.35 if needed and a lead of at least 3.

Villages of eight will be run too. We have no expectation for them that we trust.

**W25. Nothing wired** (eyes in front, the hands look, the hands speak; 20 villages of two and of four; R)

- 25a. The words for water and fruit come: with the share 95% of the pairs have the same, and 90% of the bodies believe them; without it at least 80% and 80%.
- 25b. With the share the lead is at least 3.5 among four and at least 7 among two. Without it, it is at most 2.3 in both.

**W26. Words set free** (12 pairs for each; R)

What holds a word to its thing here is the body: it can say "water" only at water. If any word can be said at any time, idle words are said everywhere, and a word that goes with everything means nothing.

- 26a. If words are free from the first day, no word for water or fruit is shared (at most 10% of the pairs), whether anything is shared or not.
- 26b. If they are set free after 250,000 moments, when words have long been found, the words are lost by the end: at most 10%, also among those who share. Truth is not taught by caring here. It is given.

**W27. The order in which it comes** (20 pairs, ever longer; R)

- 27. First they have the same word (80% of the pairs, water and fruit), then they believe it (80% of the bodies), then they mean it (a lead of at least 3). Each comes at a later one of the steps 10, 20, 40, 80, 160, 320 and 640 thousand moments than the one before, or at the same step for the first two.

**W28. Words that take their time** (added after W24 had been seen, and before these runs; seeds 3701 to 3752; R for two and four, never tried for eight)

W24 came out as we had said, and did not mean what we had thought. Four who shared nothing lived as badly as the deaf. But two and eight who shared nothing did gain from their words. When we looked at the lives over time, we saw that among the four some bodies get caught in talk: for a while nine in ten of their acts are words, and they go thirsty. The reason lies in our own making. A word was over in one moment and a stroll takes four. Hands that count by choices, as ours do, take a word for cheap when needs press, for little time passes in it and the need grows little. So now the act of speaking takes four moments too. The voice sounds in the first. Now and then a village still breaks down, with words or without: one body can no longer drink or find its way, and its need stands at the highest there is. In small villages one such case moves the mean of twenty, so discomfort is asked of the middle village here.

- 28a. The call is meant as before. Two and four who share: a chance of at least 0.6 and 0.5 if needed, and a lead of at least 5 in both.
- 28b. Idle words are rarer: "flower" in at most 12% of the choices at a flower.
- 28c. With words that are acts those who share live as well as with a voice that sounds by itself: at most 0.6 times the discomfort of deaf ones, and at most 15% more than where the voice sounds by itself.
- 28d. Those who share nothing gain by hearing as well (at most three quarters of the discomfort of deaf ones), but have at least 1.25 times the discomfort of those who share.
- 28e. In the village of eight: a lead of at least 3, at most 0.6 times the discomfort of deaf ones for those who share, and for those who share nothing at least 1.15 times that of those who share.

**W29. Seen from outside** (added with W28; 30 pairs for each; R)

Until here we asked the hands. This time we only watch. One body stands at the water and needs none. The other, thirsty, drinks somewhere. How often does the first say "water" before and after? (The same with "fruit", and with "flower" at a flower.) Asked of the middle pair.

- 29a. With the share "water" and "fruit" are said in at least 75% of the choices in the 15 moments before the other drinks or eats, and in at most 35% from 5 to 20 moments after.
- 29b. "Flower" changes by at most 20 points around the other's drink.
- 29c. Where nothing is shared "water" and "fruit" are said in at most 65% before.

**W30. Rough lives** (added after all the others had been judged, and before these runs; 20 pairs for each, seeds 3831 to 3850; L, never tried)

In all the runs so far a relief was about fifteen times as large as the usual spread of one's own ups and downs. So the law has been asked about the share, and never about the life of the one who shares. What it says there is the most surprising thing in it: whoever has a rough life needs a larger share to feel as much of another's relief. So we give them an ache, a discomfort that comes and goes for no reason, that nothing eases, and of which nothing tells the hands. It is shared like the needs. An ache of 0.2 makes the usual spread twice as large, one of 0.5 four times. (We looked for these two sizes in 16 old pairs that shared nothing, and at no call of theirs.)

- 30a. For the shares 0.1, 0.2, 0.4 and 0.8 the part of the way that the lead has gone from share 0 to share 3 is within 0.2 of the law in at least 6 of 8. The law is worked out from the pairs there that share nothing. From the old pairs it comes to about 0.25, 0.49, 0.80 and 0.96 with the smaller ache, and to 0.14, 0.28, 0.53 and 0.83 with the larger.
- 30b. A share of a fifth, which in a calm life goes nine tenths of the way (W20), goes at most 0.45 of it with the larger ache.
- 30c. What is missing can be made up for by sharing more. With a share of 3 the lead is at least 5 with either ache.

## Third part: what it costs to ask (paper 12)

Written on 28 December 2026, after trial runs with old seeds (2701 to 2712) and before the runs named here. "R": what the trial runs showed, asked of new pairs. "L": from the law, asked of settings that were never tried.

Paper 11 ended with a question. If a need shows only in the face, close by, does the one in need come to ask, and does the other answer? In the trial runs nobody asked. That sent us back to pencil and paper.

**What an ask is worth.** An ask does nothing by itself. It is worth what it changes: the chance that the other helps if asked, less the chance that it helps anyway, times the relief. Where the other tells what it has to tell without being asked, or cannot help at that moment, an ask is worth nothing. Our village is such a place. Words are free there, and whoever stands at the water says its word again and again.

**What a word costs.** Give words a price, and let it be paid in water: each word makes the mouth a little drier. The discomfort of a need n is n², so a price p raises it by p (2n + p). The hands feel this against the usual spread of their own ups and downs, σ. And they feel it at once, while help comes later and is never felt as more than three spreads. The odds of a word then fall by

exp( − p (2n + p) / (σ τ) ),

where τ says how decidedly the hands choose. No number in this is fitted. It says who falls silent first. At the same price it is the one who lacks what the price is paid in.

**W31. Nobody asks** (30 pairs, seeds 3851 to 3880; R)

Needs show in the face as far as the eye sees, and nowhere else. What goes with a word for a need is the need in the face of the one who said it. A word for a need that was heard stays in mind for a while.

- 31a. Words for thirst and for hunger come about: each is the same in both of at least half of the pairs.
- 31b. Nobody asks. One that is in need, alone, and knows of no place says so at most 1.15 times as often as one in a deaf pair.
- 31c. Asking would change nothing. The chance to be told of a place within 20 moments differs by at most 0.02 between those who had just said so and those who had not.
- 31d. Nobody heeds it. One that stands at the place says its word as often with the other's need in mind as without (between 0.85 and 1.15 times).
- 31e. So the words for needs are worth nothing: the discomfort is not lower by more than 3% than where they cannot be said.

**W32. When neither can do without the other** (30 pairs, 10 deaf ones, 20 who share, 30 with light wells; from seed 3881; R)

From the middle of their lives on the wells have a rope, and the trees a branch, that needs two. Nobody gets anything there unless the other stands beside the place. These two share nothing and know nothing of each other's needs. The deaf pairs are few and their lives are short, because we do not expect them to live well.

- 32a. Before that all live well (thirst and hunger at most 0.25 on average).
- 32b. After it at least 80% of the hearing pairs still live well (below 0.35), and at most 10% of the deaf ones.
- 32c. It does not take sharing. Of those who share at least 60% live well (in the trial runs they did a little worse).
- 32d. What the words do: one that needs little and is called comes at least 1.25 times as often as where the wells are light.
- 32e. And still nobody asks. One that stands at the heavy well in need says "water" in at least 20% of its choices, and at most 1.25 times as often as one that needs little there. It is their free talk that brings them together, and not a call for help.

**W33. The law of a price** (20 pairs each, seeds 3911 to 3930; L)

Wells are light, and each can help itself. From the 350,000th moment on every word costs 0.004, 0.008 or 0.015 of a full thirst. Four kinds of lives: slow needs, softer hands, needs that rise as quickly as in the usual village, and rough lives (the ache of W30). None of these prices was tried, and no price in a rough life.

- 33a. For thirsts below 0.6 the law gives how often words are said, worked out from the same pairs without a price: off by at most 0.05 on average, and within 0.08 in at least 85% of the 72 cases.
- 33b. The price silences those in need. In slow lives, at the two higher prices, the logarithm of the odds of a word falls at a thirst from 0.4 to 0.6 at least four times as far as below 0.1.
- 33c. Whoever has a rough life feels a price less. At 0.008 and a thirst from 0.3 to 0.6 at least 1.5 times as much of the talk is left as in a calm life.
- 33d. At the very top, above 0.9, thirst can hardly grow, and a price takes nothing. There words come back: at 0.015 at least 1.5 times as often as at a thirst from 0.4 to 0.6, in the three kinds of lives that were tried (R).
- 33e. Where each can help itself the price does no harm: thirst and hunger are at most 15% higher (R).

**W34. The same price where they need each other** (30 pairs each, seeds 3931 to 3960; R; the prices were not tried)

The heavy wells of W32, and from the 350,000th moment on a price: at once, or the same water taken from the next drink instead. By the law the odds of a word are halved for a body with a thirst of one half at a price of about 0.004.

- 34a. At once: without a price at least 80% of the pairs live well at the end, at 0.004 at least 60%, at 0.015 at most 60%, at 0.04 at most 20%.
- 34b. Taken from the next drink: at least 90% live well at each of the three prices.
- 34c. What makes the difference is whether those in need still speak. At the heavy well, in need, "water" is said at 0.015 at most half as often as without a price if it is paid at once, and at least 0.8 times as often if it is paid later.

## Third part, continued

Written on 28 December 2026, after W31 to W34 had been judged, after more trial runs with old seeds (2701 to 2724), and before the runs named here.

**Two errors, found when we looked behind the marks.**

- **A wrong number was read.** In W31 the question of the mark 31d was whether one that stands at the water says its word more often if it has the other's word for thirst in mind. Our measure looked at the number beside the right one, and the word for thirst was not among those that were to stay unsaid in the runs for 31e. Read rightly, the same 30 pairs say the opposite of what we had expected: the word is said 1.5 times as often, in every one of the 30. The marks stand as they were written. 31d counts as missed. A test now watches over the number.
- **A count that misled.** The mark 32e was met. By a plain count those in need at a heavy well say its word no more often than those who need little. But the two stand there at different moments and with different things to do. In paper 11 we had a better way: ask the hands of a body, at each single moment, what it would do if it needed the thing and everything else were as it is. In the trial runs this says something else: at a heavy well the word is said for one's own need.

So nobody asks where each can help itself, but they are heard if they do. And where one needs the other, they ask. We now put this, and three questions that it leads to, before pairs that nobody has seen.

**W35. The answer comes before the ask** (light wells, needs show only in the face; 40 pairs each, seeds 3961 to 4000; R)

- 35a. One that stands at the place, needs nothing of it and sees nobody says its word at least 1.35 times as often if it has heard the word for the other's need, and more often in at least 90% of the pairs.
- 35b. That is care: where nothing is shared, at most 1.25 times.
- 35c. Still nobody asks: in need, alone, and knowing of no place, a body says so at most 1.15 times as often as a deaf one. This also holds where telling costs something (an effort for each word for a place, none for a need). We had written that nobody asks because telling is free. If that were the reason, asking would come here.
- 35d. An ask would tell something: the other needs at least 1.5 times as much of the thing if its word has been heard.
- 35e. These hands can learn to ask. If the world itself grants one ask in ten, two moments later, they ask at least 1.5 times as often.
- 35f. Words for needs do not make life better: the discomfort is not lower by more than 3% than where they cannot be said.

**W36. Where one needs the other, the word becomes an ask** (heavy wells from the middle of life on; 40 pairs each, 10 deaf ones with shorter lives, seeds from 4001; R)

Asked of the hands, at a place with nobody in sight: how often would it say the word if it needed the thing (a spread above its usual), and if it did not (a spread below)?

- 36a. Strangers: at least twice as often if in need, and more often in at least 85% of the pairs.
- 36b. Those who share, and see the other's need in its face when it is near: at least five times.
- 36c. The deaf: not more often.
- 36d. The one that needs little and is called comes at least 1.15 times as often if it shares and sees the face as a stranger does.

**W37. What does the harm?** (heavy wells, a price of 0.015 from the 350,000th moment on; 40 pairs each, seeds 4041 to 4080; R, and 37d from the law)

In W34 the price at once ruined most lives, and those in need had fallen silent. That does not show that the silence did it, for the price also took their water. So we take the two apart. In some pairs the water is taken and the hands do not feel that the word took it. In others the hands feel the price, and no water is taken. And in others again a word is an effort: so much discomfort, whatever one needs, and no harm.

- 37a. Without a price at least 80% live well at the end, and with a price that is paid at the next drink at most 10 points fewer.
- 37b. Each of the two does harm by itself: at most 70% live well if the water is only taken, at most 75% if the price is only felt.
- 37c. Both together leave no more living well than the worse of the two, give or take 10 points.
- 37d. (L) The price that is only felt takes the ask away: in need they would say the word at most half as often as without a price. The price that is only taken does not: at least 0.6 times as often.
- 37e. Who falls silent matters more than how many words are lost. An effort of 0.012 leaves fewer words than the price that is only felt, and yet more pairs live well.

**W38. A flat price falls on all alike** (light wells, an effort of 0.002, 0.005 or 0.01 for each word; 20 pairs each, seeds 4081 to 4100; L)

A price that does not grow with what one lacks lowers the odds of a word by exp( − q / (σ τ) ), for q the effort. There is no need in it.

- 38a. For thirsts below 0.6 the law is off by at most 0.05 on average, and within 0.08 in at least 85% of the 18 cases.
- 38b. The logarithm of the odds falls as far at a thirst from 0.4 to 0.6 as below 0.1 (between 2/3 and 1.5 times), at the efforts 0.005 and 0.01. In W33, where the price was paid in water, it was 13 and 9 times as far.

**W39. Burnt hands** (added after W38 had been judged, and before these runs; 20 pairs each, seeds 4101 to 4120)

The law of a flat price failed in W38 (38a). It falls on all alike, as it should, but about twice as hard as worked out. A price in water had not done so. We think that this is what [Denrell and March (2001)](https://doi.org/10.1287/orsc.12.5.523.10092) call the hot stove effect. Whoever has a bad moment with an act does it less, and so has fewer chances to find out that it was only a bad moment. A price that makes every word rare makes this worse. A price that falls on the needy alone leaves the others talking, and one body is both in turn. If this is so, hands that learn more slowly, and take no single day for the rule, come back to the law. In a trial with old seeds they did.

- 39a. (R) With hands that learn 7.5 times as slowly an effort of 0.005 and of 0.01 lowers the logarithm of the odds between 0.8 and 1.4 times as far as the law says.
- 39b. (L) The law of a price in water holds for these hands as well: off by at most 0.05 on average, and within 0.08 in at least 85% of 12 cases.

**W40. It was not that** (added after W39 had been judged, and before these runs; 20 pairs each, seeds 4121 to 4140)

39a was met: slow hands come back to the law. But the reason that we gave for it does not hold. When we wrote the formulas down we tried them on the simplest learner that we could think of, one that calls or does not call and learns the worth of each. It ends where the law says, however fast it learns. Burnt hands believe too little of a call, but they do not call too seldom: the lucky ones make up for it. So we looked again, in trials with old seeds. It is the memory of the hands. In these papers they credit a relief not only to the last act, but also to those before it. Hands that credit the last act alone followed the law of an effort to the letter. With half of that memory they were off by a seventh, and with all of it by twice, unless they learned slowly.

- 40a. (R) With hands that credit the last act alone an effort of 0.005 and of 0.01 lowers the logarithm of the odds between 0.85 and 1.15 times as far as the law says.
- 40b. (L) So does a price in water: off by at most 0.05 on average, and within 0.08 in at least 85% of 12 cases.

**W41. The same talk, and other lives** (added after W37 had been looked at, and before these runs; 40 pairs each, seeds 4301 to 4340; R)

In W37 a price that is only felt and an effort of 0.006 left the same talk, and 19 and 36 of 40 pairs lived well. We had not predicted that, and saw it afterwards. So it has to be asked again.

- 41a. At thirsts below 0.6 the two leave about the same talk: the parts of the choices that are words differ by at most 0.05.
- 41b. With the effort at least 20 points in 100 more pairs live well.

## What would show us wrong

- Words that come about where the law says that they cannot: for a thing with less company than is needed for use, or for a feeling that is not shared.
- A word that is believed although it carries more news than lessons, with nobody looking.
- A word that goes on through many generations whose lives are shorter than twice the time it takes to learn it.
- A gain from words in a village whose syllables were swapped by chance.
- A call that goes with the other's need where the call has no effect, or where nothing is shared, as strongly as where both are given.
- A lead that keeps growing with the share beyond a third, or one that is at its highest with a share of a twentieth.
- Words for needs that are said more often where they help, although the other would have told without them.
- A price that falls most on the talk of those who need nothing.
- Asking that comes about where an ask changes nothing, or that stays away where the other comes when it is called.
- An effort, the same for all, that silences those in need first.
