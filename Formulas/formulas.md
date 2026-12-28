---
title: "The formulas: push, lead, be known, tell"
---

December 28, 2026 · Attila Csiki

Cite as: Csiki, A. (2026). *The formulas: push, lead, be known, tell.* Zenodo. [doi:10.5281/zenodo.25724722](https://doi.org/10.5281/zenodo.25724722).

# What this is

Twelve papers of this series tell how a felt state comes to do something in small creatures [1 to 12]. This text keeps only their formal part, so that it can be used without the creatures. Every formula here can be asked of an agent, an animal, a person or a group, as soon as the few numbers that it names can be had. Beside it lies one file of code, `formulas.py`, which needs nothing but numpy. Each function in it was tested against a small made-up world in which the answer can be counted.

Three kinds of sentences are kept apart.

- **Measure.** A way to put a number on something. It may be useless, but it cannot be wrong.
- **Follows.** Something that can be checked with pencil and paper from what is said beside it.
- **Law.** A sentence about learners of a certain kind. The numbers in it belong to the learner and have to be measured anew in each. Section 10 says where each law held, how well, and where not.

# 1. What there is at one moment

| Symbol | What it stands for |
|---|------------------|
| *z* | inner states (a thirst, a battery, a mood), each counted from its own usual, in its own usual spreads |
| *e* | outer signs |
| *x* | everything that a choice is made from. *z* and *e* may be in it, or not |
| *a* | the act that is chosen, with the chance *P*(*a* given *x*) |
| *D* | discomfort: a sum over the needs, each to some power (the square, in our creatures) |

"High" and "low" always mean the agent's own: what the state goes above, or below, one time in ten.

# 2. Three things a state can do

**Measure: lead.** Take moments that the agent has lived. At each put the state to its low, then to its high, and touch nothing else. How much does the chance of the act change, in points?

```math
\mathrm{lead}(z \to a) \;=\; \operatorname*{mean}_{\text{moments}} \Big[\, P(a \mid x,\, z\text{ high}) \;-\; P(a \mid x,\, z\text{ low}) \,\Big]
```

**Measure: push.** The same for how often it acts at all.

```math
\mathrm{push}(z) \;=\; \frac{\text{acts in a moment with } z \text{ high}}{\text{acts in a moment with } z \text{ low}}
```

**Measure: known.** In what part of the moments with a strong state does what the agent has for it (a word, a reading, a report) lie near it?

```math
\mathrm{known}(z) \;=\; P\big(\, (\text{said} - z)^2 < f \;\big|\; z \text{ high} \,\big)
```

**The rule of the dummies.** Ask the same of two numbers that are linked to nothing. We say that a state leads an act when it moves it by more than three points and by more than three times as much as the larger of the two dummies. What means nothing was 3 points in one of our agents and 14 in another, so without the dummies no answer is worth anything.

**Follows 1. What one act gains the others lose.** The leads of one state over all acts add up to nought, because the chances add up to one before and after.

**Follows 2. No way, no lead.** As long as neither a sign nor anything that is read from it enters *x* or *D*, the whole life is the same, whatever the sign tells. (The same *x* gives the same act, the same act gives the same next *x*, and so on.) So one that knows and one that does not can live the same life, to the last step, and nobody who only watches can tell them apart.

**Follows 3. The silent lesson.** Relief changes only the weights of what was in *x* at an act that it credits. A sign that was never there at such an act has the weight nought. If it moves an act later, something else ties it to the state. So whoever wants to know whether a sign stands for a state lets the two go together while nothing can be done and nothing is eased by doing, and asks later.

# 3. The first door: relief

```math
\begin{aligned}
r &\;=\; D_{\text{before the act}} - D_{\text{at the next choice}} \\
V &\;\leftarrow\; V + h\,\big(\, r + g\,V'x' - V x \,\big)\,\frac{x}{|x|^2}
\end{aligned}
```

The relief *r* is counted in the changes that this body is used to. *V* are the weights of the act, *V'x'* is the worth of the next one, *h* the speed of learning. The acts just before are credited as well, each a little less.

**Law of credit.** A lead comes, and goes, by acts and not by the clock. The number of acts until 63% of it is there, or gone:

```math
n_{63\%} \;=\; \frac{|x|^2}{h}
```

|*x*|² is about the number of things in view.

**Law of enough.** Count how far the discomfort falls at the act that ends the need, in the changes that are usual from one choice to the next.

```math
E \;=\; \frac{\text{fall of } D \text{ at that act}}{\text{usual spread of the falls}}
```

*E* under 1: the need is neglected. Over 1: it leads.

So a need does not have to be loud. It has to ease more than what usually happens. For a yardstick that stretches with what the body is used to, more need beyond that teaches nothing more.

**Law of the empty hand.** Let there be something to reach for in the part *p*(*z*) of the moments with the need *z*. Let reaching be answered by *A* when there is and by *B* when there is not. A learner that cannot tell the two moments apart learns

```math
\text{worth of reaching at the need } z \;=\; B + (A - B)\; p(z)
```

If the need is highest when nothing is there, it seems to speak against reaching. It then does so also when something is there.

**Law of the wiring.** Whatever is put into *D* about others, with some weight, comes out as a lead towards them or away from them, with the sign of that weight. The size of the lead does not tell the size of the weight. (Section 8 says why.)

# 4. The second door: the echo

For every word (a sign, a pattern in the signs) let *μ* be the mean and *σ*² the variance of the state in the moments in which the word came. The word is *believed* if *σ*² < *c*. It *fits* now if (*z* − *μ*)² < *f*.

**Law of the echo.** How much can be read of a state from a sign:

```math
\mathrm{read} \;=\; \sum_{e} \; P(e) \;\cdot\; \big[\, \sigma_e^2 < c \,\big] \;\cdot\; P\big(\, (z - \mu_e)^2 < f \;\big|\; e \,\big)
```

The sum runs over all values of the sign. The square bracket is 1 if what stands in it is so, and else 0.

For a state and a sign that wander plainly and share the part *S* of their movement (their correlation, squared):

```math
\mathrm{read} \;=\;
\begin{cases}
0 & \text{if } S < 1 - c \\[4pt]
\operatorname{erf} \sqrt{\dfrac{f}{2\,(1 - S)}} & \text{otherwise}
\end{cases}
```

It does not matter whose fault it is that they part ways. A blurred feeling with an honest sign is as unreadable as a clear feeling with a blurred one.

**Follows 4. The ceiling.** Without the first line the formula is the most that anybody can do who has only this sign. (Given the sign, the state is spread around its mean like a bell, and no other guess has more of a bell within the same distance.)

**Law of doubt.** The wait until a word is believed is counted in meetings with it, not in time. What is rare waits longest.

**A warning.** What an agent itself does is a poor sign of its own need as long as it serves the need well. Whatever keeps a thing steady hides it in its own work.

# 5. From knowing to doing

| The way | What is done | What it takes |
|------|---------|-------------|
| one more number | *x* ← (*x*, what is read of *z*) | relief has to teach with it from the beginning |
| waking | *z* ← what the word means | it leads at once, by all that relief has taught before |

What is known and goes neither way moves nobody (Follows 2). So there are two repairs, and neither does the other's work: what does not lead is mended by relief, what is not known by an echo.

# 6. Between two

**Measure: four voices.** Between a caller and a hearer there are two acts, the call and the coming, and each is taught by its own relief.

| | The hearer gets nothing by coming | The hearer is eased by coming |
|----------|----------|----------|
| **The caller gets nothing by calling** | noise | a sign, like smoke |
| **The caller is eased by calling** | a cry | telling |

**Measure: the told lead.** How far what stands out for one leads what the other does, by way of what is said. For every sound *u*:

```math
\begin{aligned}
\mathrm{names}(u) &\;=\; P(u \text{ is said} \mid \text{it stands out for the caller}) \;-\; P(u \text{ is said} \mid \text{it does not}) \\
\mathrm{heeds}(u) &\;=\; P(a \text{ is done} \mid u \text{ is heard}) \;-\; P(a \text{ is done} \mid \text{some other sound is heard}) \\
\text{told lead} &\;=\; P(\text{heard}) \; \sum_u \; \mathrm{names}(u) \cdot \mathrm{heeds}(u)
\end{aligned}
```

The hearer is asked at moments at which it has not the thing itself.

The told lead is nought if either half is. Counting how often they come together, or how well the sounds fit the caller's state, measures one half only. The test is to swap every sound for another by chance and leave the rest: what is lost was told.

**Measure: company.** A word is learned from hearings. Let *q* be the part of them in which the hearer had the thing itself: the *company* of the word. Let *p* be how often it has the thing anyway.

```math
\text{strength of the word} \;=\; \frac{q - p}{1 - p}
```

0 is no more than usual, and 1 is always.

**Law of company.** A word is used by whoever finds it strong enough, and believed by whoever finds the things that went with it alike.

```math
\begin{aligned}
\text{used from} \quad q &\;=\; p + m\,(1 - p) \\
\text{believed from} \quad q &\;=\; \tfrac12 + \sqrt{\tfrac14 - c\,p\,(1 - p)}
\end{aligned}
```

Here *m* is the least strength that is of use, and *c* is the one of section 4. (Under the word the thing is there or it is not, so its variance is *q*(1 − *q*), and in general it is *p*(1 − *p*). The word is believed if the first is under *c* times the second.)

With *m* = 0.2, *c* = 0.35 and *p* = 0.2 a word is used from *q* = 0.36 and believed from *q* = 0.94. Between the two lies a word that everybody uses and nobody believes. The rarer the thing, the more company it needs: believed from 0.90 at *p* = 0.5, 0.97 at *p* = 0.1, 0.997 at *p* = 0.01.

| What takes company away | The company |
|---------|----------|
| not everybody can see the thing | *q* = the part of the hearers who can |
| the word is also news | *q* = lessons / (lessons + news) |
| the feeling is only partly shared | see below |

**Follows 5. Lessons and news.** A hearing is a *lesson* when the hearer has the thing before it too, and *news* when only the caller has. A word is learned from lessons and is of use only as news. For hearers who cannot tell the two apart

```math
\frac{\text{news}}{\text{lessons}} \;\le\; \frac{\text{weight of a near voice}}{\text{weight of a far one}} \cdot \frac{1 - q^*}{q^*}
```

where *q*\* is the company that is needed. With the numbers above, a word that is believed can bring one piece of news in 17 hearings. Whoever looks to the caller escapes: where one sees what the caller has, it is a lesson and is written down; where one does not see the caller, it is news and is not.

**A feeling without any outer sign.** Let two bodies' feelings go together with the correlation *r*. The caller speaks of it when it stands out, and at those moments it has the mean *M* and the variance *v* (in the feeling's own spreads). Then the hearer's has the mean *rM* and the variance 1 − *r*²(1 − *v*), and the word is

```math
\begin{aligned}
\text{used from} \quad r &\;=\; \frac{k}{M} \\
\text{believed from} \quad r &\;=\; \sqrt{\frac{1 - c}{1 - v}}
\end{aligned}
```

where *k* says by how many spreads the word has to lift the hearer.

This is the law of the echo with another's voice for a sign.

**Measure: the worth of a word.** The discomfort of a group in which it is never said, less that of the same group in which it is. This can be less than nothing. A believed word opens a way, also where nothing eases at its end.

**A rare word is hurt most by mishearing.** Let the other words be heard *R* times as often as this one, let the part *ε* of all words be misheard, and let there be *K* sounds. Then of what is written under this word about the part

```math
n \;=\; \frac{\varepsilon R / (K - 1)}{\varepsilon R / (K - 1) \,+\, 1 - \varepsilon}
```

belongs elsewhere, and *q* shrinks towards *p* by that part.

# 7. A word and those who have it

People come to a group and leave it. Whoever comes has not the word (or the practice, the knack, the song). Whoever has it passes it on, whoever has not cannot. A newcomer among people who all have it takes the time *t* to get it, on average, and with the same chance at every moment. Nobody loses it or finds it anew.

**Follows 6. The word lives on if those who are there have on average been there for longer than it takes to learn it.**

Let *T* be how long somebody stays in all, from coming to leaving. The time for which those who are there have been there is on average

```math
\text{time there} \;=\; \frac{\operatorname{mean}(T^2)}{2\,\operatorname{mean}(T)} \qquad\text{and the word lives on if}\qquad \text{time there} \;>\; t
```

(It is also the time that they have on average still before them.) The part of them who have the word is the largest *y* that solves

```math
y \;=\; 1 \;-\; \operatorname*{mean}_{s} \; e^{-\,y\,s/t}
```

where *s* runs over how long each of those who are there has been there.

Two cases can be written out, with *T* for the average stay:

```math
\begin{aligned}
\text{all stay equally long:} \qquad & y \;=\; 1 - \frac{1 - e^{-\,y\,T/t}}{y\,T/t} & \qquad \text{it lives on if } T > 2t \\[6pt]
\text{who goes is drawn by lot:} \qquad & y \;=\; 1 - \frac{t}{T} & \qquad \text{it lives on if } T > t
\end{aligned}
```

(One who has been there for the time *s* has not met the word with the chance exp(−*ys*/*t*). For small *y* the right side is *y* times the time there over *t*, and that must be more than *y*. If all stay equally long, those who are there have been there for *T*/2 on average, and if chance decides, for *T*.) The second case is the law of [Nowak (2000)](https://doi.org/10.1006/jtbi.2000.1085) for a word, and that of an infection that lasts for life.

Only one number has to be measured, in a calm group: the time that a newcomer takes.

**Follows 7. A second word for the same thing.** Let two words have the same company, and let nothing hold them against each other. Whoever has heard one of them oftener finds it a little stronger, and says it.

| The second word is | when |
|------|----------------|
| understood | after the few hearings that any new word needs to be believed |
| said | after as many hearings as memory holds of the old one, at the earliest |

Those who meet another language understand it long before they speak it. And two words for one thing can live side by side for a long time. In our villages that did no harm.

# 8. For somebody else

**Measure: for whom.** An act may help another: a call, a hand that opens a door. Take moments at which the agent does not need the thing itself. Put the other's need to its high and to its low, touch nothing else, and divide where section 2 subtracts.

```math
\mathrm{for}(a) \;=\; \frac{P(a \mid \text{the other's need high})}{P(a \mid \text{the other's need low})}
```

At 1 the act has nothing to do with that need. Above 1 three more things have to be asked before one can say that it is done *for* the other. Does another need of the other move it as well? (Then it is a cry.) Does an act that helps nobody go up in the same way? (Then it is the moment that is worth something, and not the act.) And is it gone where the act has no effect? That an act stops when the other has what it needs proves little. It can be so where nobody cares.

**Law of the share.** Let an agent feel, beside its own discomfort, *s* times that of another. When the other is in need and is eased, the other's discomfort falls by *r*. Let *σ* be the usual spread of the agent's own falls from one choice to the next. A teacher that counts in usual changes, and never more than *L* of them at once, then feels of the other's relief the part

```math
w(s) \;=\; \operatorname*{mean}_{r} \; \min\Big(\, 1,\; \frac{s\,r}{L\,\sigma\,\sqrt{1 + s^2}} \,\Big)
```

and the logarithm of for(*a*) goes from where it is without a share to its highest as *w* goes from 0 to 1. Where it begins and where it ends the law does not say. If there are *N* bodies and the share is divided among the others, *s*/(*N* − 1) stands in the place of *s*, and 1 + *s*²/(*N* − 1) under the root.

(If the other's ups and downs are like one's own, and go their own way, then the two together have the spread *σ*√(1 + *s*²). That is the yardstick of one who shares.)

**Follows 8. The share that is enough.** Let *E* be the other's relief in one's own usual changes, *r*/*σ*. All that can be felt is felt from the share

```math
s^* \;=\; \frac{L}{\sqrt{E^2 - L^2}} \;\approx\; \frac{L}{E} \quad (E \text{ large})
```

on, and for *E* under *L* never. More than *s*\* adds nothing. So how much of another's need one has to feel does not hang on the other alone. It hangs on how rough one's own life is. Twice the ups and downs take about twice the share.

Our creatures have *L* = 3. In a calm life a relief is fifteen of their usual changes, and a share of a fifth is enough.

**A share that ends at the edge of sight.** Let the other's need count only while it is seen. Whoever comes into sight in need and is eased there brings *s* · *D* when it comes and takes it away when it has drunk. In sum that is nothing, and the pain comes first. So such a share teaches no call, and teaches to keep away.

# 9. To ask, and what it costs

**Measure: an ask.** Take moments at which help could be called for. Put the agent's own need to its high and to its low, touch nothing else, and divide the two chances of the call.

```math
\mathrm{ask}(a) \;=\; \frac{P(a \mid \text{one's own need high})}{P(a \mid \text{one's own need low})}
```

Above 1 there is one more thing to be asked. Is it gone where the call has no effect? If it is not, it is a cry. A plain count of calls misleads here, for those in need stand at other places and have other things to do.

**Follows 9. What an ask is worth.** It is worth what it changes. Let *h* be the chance of help if one asks, and *k* the chance of help if one does not. With *r*, *σ* and *L* as in the law of the share, but for one's own relief,

```math
\text{worth} \;=\; (h - k)\, \min\Big( L,\; \frac{r}{\sigma} \Big)
```

and less than that the later the help comes. Where help comes anyway, or does not come, an ask is worth nothing.

**Law of a price.** Let an act raise the discomfort at once from *D*(*n*) to *D*(*n* + *p*): it has the price *p*, paid in what *n* is a lack of. Let the agent learn from falls of its discomfort, counted in their usual spread *σ*, and choose by exp(value/*τ*). Then the odds of the act are multiplied by

```math
\exp\Big( -\frac{D(n + p) - D(n)}{\sigma\, \tau} \Big)
```

For *D* = *n*² the difference is *p*(2*n* + *p*). For an effort, a price that is felt alike whatever one lacks, it is the effort itself.

**Follows 10. Who falls silent first.** If the next loss hurts the more, the more one lacks already, then the same price weighs most on whoever has the greatest need of what it is paid in. For *D* = *n*² half of the odds are left at the price

```math
p_{1/2} \;=\; \sqrt{n^2 + \sigma\, \tau \ln 2} \;-\; n \;\approx\; \frac{\sigma\, \tau \ln 2}{2\, n}
```

and this falls as the need grows. If the price is paid in something else, *n* does not stand in it. If the discomfort grows evenly with the need, neither.

**Where it ends.** Where a need cannot grow any more the price takes nothing, and the act comes back. The law says where habits end up, and not how long they take. It is exact for learners that credit a fall of discomfort to the last act alone, however fast they learn. Those that credit many acts at once keep to it if they learn slowly. If they learn fast they may give up an act that has become dear for all by up to twice as much as the law says. We do not know yet why.

# 10. How well each held

| Law | Asked of | What came out |
|-----|--------|-----------|
| Lead, by the swap | 600 bodies in 100 worlds, whose teachers' books are open; 60 small networks with something hidden in their reward | right in 100 of 100 worlds; the direction right in 54 of 54, the size does not show |
| No way, no lead | two makes of creature, one that can be moved by words and one that cannot; villages whose words do not reach the hands | the same life in each of 112 counts; the same life to the last step |
| Silent lesson | two makes of creature, 240 bodies each; 120 networks | those with a dictionary were moved by the bare sign, by 4.7 points and by 60 to 142; the others by nothing that could be told from chance |
| Credit | four speeds of learning, over an eightfold range | what is lost: within an eighth of the law. What is learned: up to half as many acts more |
| Enough (E = 1) | 18 kinds of need | the right side of 1 in 18 of 18, but we saw it only afterwards |
| Empty hand | half of the water; 100 other learners | 0.85 worked out, 0.82 counted. Learners that add up lost half of their lead, networks only if they could not tell when |
| Wiring | five weights in 500 worlds; 60 networks | the sign right for each weight, and in 54 of 54 networks |
| Echo | made-up feelings; six recorded lives with a mouth of our making | within 6 points above S = 0.7; within 12 points in 30 of 30 cases after 24 sessions, 43 of 66 after 12. Below S = 0.65 more is read than the law allows, because our reader listens to many words at once |
| Doubt | five depths of doubt | with a third of the doubt, 5 sessions in place of 15 |
| Company: the common world | 24 settings that had never been tried | how strong the word is: within 0.03 on average, worked out from the plan alone. Shared or not, believed or not: as the law says in 38 of 42 clear cases |
| Company: lessons and news | 16 settings that had never been tried, three words | within 0.04 on average; 31 of 31 and 46 of 46 clear cases |
| Company: the shared feeling | 24 settings that had never been tried | within 0.02 on average and 38 of 38 clear cases, once the misheard words were counted in. Without them it had failed |
| The second word | two languages that meet, twelve villages for each of three memories | 75% was understood again when only 24% of the pairs said the same. With a memory of 30, 300 and 1,000 hearings: 77, 26 and 16% of the pairs in the same stretch of time |
| The word and those who have it | two kinds of village, seven speeds of coming and going; bodies that leave by lot | the part who have it: within 5 in 100 on average. Kept or lost over generations: 30 of 30 clear cases. Where who goes is drawn by lot, tried for the first time: within 12 in 100 in 33 of 36 cases |
| Share: how much of it | two bodies: 8 shares; 4 where needs rise half as fast; 8 where an ache makes life twice and four times as rough. None had been tried | the logarithm within 0.3 in 8 of 8 (it goes from 0.5 to 2.3); the part of the way within 0.2 in 12 of 12, off by 0.08 on average in the rough lives |
| Share: among many | eight bodies, 3 shares | within 0.25 in 2 of 3. The law was ahead each time, by up to 0.29 |
| Price, paid in what one lacks | four kinds of lives and three prices; no price had been tried | how often words are said: within 0.08 in 72 of 72 cases, off by 0.024 on average. With hands that credit the last act alone 12 of 12. With hands that learn 7.5 times as slowly 8 of 12, and nearer when they were given more time |
| Price, an effort | three efforts; none had been tried in such lives | it falls on all alike, as the law says, but 1.3 to 2.1 times as far. With the slow hands 1.1 and 1.2 times, and with hands that credit the last act alone 1.00 and 0.96 times |

*The first nine rows are from papers 1 to 6 [1 to 6], the two on the share from paper 11 [11], the two on a price from paper 12 [12], the others from paper 10 [10]. All of it is one family of small creatures and a few hundred small networks. Nothing here was measured in an animal or a person.*

# 11. To use it elsewhere

| One asks | One records | One works out | In `formulas.py` |
|--------|--------|-------|-------|
| What moves this agent, and which way? | some thousand of its moments; its chances when asked again | lead of every inner number over every act, and of two dummies | `lead`, `push` |
| Why does this need not do its work? | need, discomfort, acts, and whether anything was there | *E*; *p* at low and at high need | `eases`, `vain` |
| How long until a change shows? | what its choices are made from | the law of credit | `acts_until_led` |
| Could this state be told from that sign? | both, side by side | the echo, and the ceiling | `can_be_known`, `echo` |
| Is anything told here? | who says what when, who does what then | the two halves of the told lead | `told_lead` |
| Will this signal be used? Believed? | how often the thing was there when the signal came, and how often it is there anyway | company, and what is needed | `strength`, `company_needed` |
| Does this practice outlive those who have it? | how long people stay; how long a newcomer takes | the time there against *t*; the part who have it | `word_lives_on` |
| Is this done for the other? | its chances with the other's need set high and set low, where the act has an effect and where it has none | for(*a*) | `for_whom` |
| How much of another's need must one feel before one acts for it? | how much eases the other; one's own usual ups and downs | *w*; the share that is enough | `felt`, `share_enough` |
| Is this call an ask? | its chances with the agent's own need set high and set low, where a call has an effect and where it has none | ask(*a*) | `for_whom`, with one's own need in the column |
| Who falls silent first if a call has a price? | how much each lacks of what it is paid in; the usual ups and downs; how decidedly one chooses | what is left of the odds; the price that halves them | `cost`, `still_done`, `half_silent` |

Six examples, to show what is meant. In all of them the limits *m*, *c* and *L* have to be measured first, since people are not our readers.

**An alarm** is a word with one meaning. Its company is the part of its calls in which the thing was there. If the thing is there one time in a hundred anyway, a hearer as strict as ours believes the alarm only if it is right 997 times in a thousand. It is used long before that. So an alarm that is mostly wrong is not simply ignored. It becomes a word that everybody uses and nobody believes. (With people who judged with the help of a machine, a review put the point below which the help is worse than none at a machine that is right 70 times in a hundred: [Wickens and Dixon 2007](https://doi.org/10.1080/14639220500370105) (not read in full).)

**A word for a feeling.** A child learns *tired* from others who say it. The company of the word is the part of those occasions at which the child is tired. Whoever says it by the clock takes the company away.

**A practice in a workplace** that is picked up from colleagues, and only from them. If a newcomer takes four months to get it, and who leaves is a matter of chance, then nine in ten have it where people stay forty months on average, one half where they stay eight, and nobody where they stay four or less, however good the practice is.

**Somebody who looks after others.** Let what a visit eases in the other be five times as large as the usual ups and downs of the helper's own day. By the law it takes a share of three quarters until all of it is felt. Let the helper's days be half as rough. Then a share of a third is enough. So calmer days for those who help may do as much as more feeling.

**A price for asking.** Two pay the same price in strength. One has used up a tenth of it, the other half. With the numbers of our creatures, the price that halves the asking of the first is almost five times the one that halves it for the second. So before one sets a price one should ask what it is paid with, and who has least of that.

**A machine that is to come when it is called.** Look at both halves of the told lead. That it comes says nothing about what it was told.

# 12. What it does not say

- None of these formulas says whether anything is felt, and none could be made to.
- The laws were found in one family of small minds. That a law has the same form in another learner is a guess until it has been measured there. The sentences marked *Follows* need no such trust, only that what they start from is so.
- The laws of company belong to a reader that asks two things: does the word say more than usual, and was what went with it alike? Other readers may ask other things. Then the two limits have to be found by trying, and the three ways to lose company stay the same.
- The law of a price has the shape of the discomfort in it. We made it a square by hand. In another creature it has to be measured.
- The law of the share knows how strongly another's relief is felt. It does not know how often that relief is one's own doing. Among many it promises too much.
- Little of this is new taken by itself. Learning from the easing of a need is Hull's (1943). A mean and a spread for every sign is older than any of us. The two halves of the told lead are what [Lowe et al. (2019)](https://arxiv.org/abs/1903.05168) call positive signalling and positive listening. The law of section 7 is known for infections. A limit of another kind, how far two must expect the same topic before a language can begin, was worked out by [Blythe and Fisch (2025)](https://arxiv.org/abs/2504.05211). That those tell each other more who have more in common has been shown by degrees ([Noukhovitch et al. 2021](https://arxiv.org/abs/2101.10276)). That a cost can weigh more on those who have less is said by economists ([Alatas et al. 2016](https://doi.org/10.1086/685299), read in its earlier version). What we have not found elsewhere are the two limits of a word, the count of news for each lesson, the share that is enough, how much a price leaves of a habit at each need, and all of it in one frame with needs and acts. That may be our fault.

# Code

`formulas.py` and its tests lie in the folder `Formulas` of [github.com/csikiati/IslandAdventures](https://github.com/csikiati/IslandAdventures) (archived: [doi:10.5281/zenodo.25724906](https://doi.org/10.5281/zenodo.25724906)), with this text. The runs behind section 10 are in `Studies/leading-and-knowing` and in `Village`.

The text and the code were made with the help of artificial intelligence (Claude, Anthropic); the author is responsible for the content.

Coverage: the papers by others that are not marked came to the assistant as their full text or an automatic summary of it, not as the page itself, so check an exact number against the paper before you reuse it.

# References

1. Csiki, A. (2026). Push, lead, be known: three things a feeling can do. Zenodo. [doi:10.5281/zenodo.25714011](https://doi.org/10.5281/zenodo.25714011) (this series, 1).
2. Csiki, A. (2026). From thirst to water: how relief gives a need its direction. Zenodo. [doi:10.5281/zenodo.25723799](https://doi.org/10.5281/zenodo.25723799) (this series, 2).
3. Csiki, A. (2026). The mouth that tells: how true must a sign be before a feeling can be read? Zenodo. [doi:10.5281/zenodo.25723895](https://doi.org/10.5281/zenodo.25723895) (this series, 3).
4. Csiki, A. (2026). Made solitary by one line: what we wire into a feeling comes out as a society. Zenodo. [doi:10.5281/zenodo.25723985](https://doi.org/10.5281/zenodo.25723985) (this series, 4).
5. Csiki, A. (2026). Led, not told: what a test of feeling can see. Zenodo. [doi:10.5281/zenodo.25724089](https://doi.org/10.5281/zenodo.25724089) (this series, 5).
6. Csiki, A. (2026). What moves it? An audit for needs, and the mistakes it would have saved us. Zenodo. [doi:10.5281/zenodo.25724286](https://doi.org/10.5281/zenodo.25724286) (this series, 6).
7. Csiki, A. (2026). A lamp that goes out when you drink: what could stand in for a thirst that is no longer felt. Zenodo. [doi:10.5281/zenodo.25724386](https://doi.org/10.5281/zenodo.25724386) (this series, 7).
8. Csiki, A. (2026). What does a thirst say? Order, news and unrest. Zenodo. [doi:10.5281/zenodo.25724458](https://doi.org/10.5281/zenodo.25724458) (this series, 8).
9. Csiki, A. (2026). To call is one deed, to come is a journey: what it takes for a voice to say something. Zenodo. [doi:10.5281/zenodo.25724522](https://doi.org/10.5281/zenodo.25724522) (this series, 9).
10. Csiki, A. (2026). A village finds its words: how much must be shared before a sound can mean something. Zenodo. [doi:10.5281/zenodo.25724562](https://doi.org/10.5281/zenodo.25724562) (this series, 10).
11. Csiki, A. (2026). A call that is meant: what it takes for a word to be said for somebody else. Zenodo. [doi:10.5281/zenodo.25724617](https://doi.org/10.5281/zenodo.25724617) (this series, 11).
12. Csiki, A. (2026). What it costs to ask: who falls silent first when words have a price. Zenodo. [doi:10.5281/zenodo.25724670](https://doi.org/10.5281/zenodo.25724670) (this series, 12).

Hull, C. L. (1943). *Principles of Behavior.* Appleton-Century. Other papers are linked where they are used.
