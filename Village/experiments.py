"""The village's experiments, each run in villages that no trial run has seen (seeds from 1001 on).

    python3 experiments.py                # all of them (about half an hour on two cores)
    python3 experiments.py W1 W4          # some

Every experiment saves what it found in results/, one number for each village; judge.py holds it against PREDICTIONS.md."""
import json
import sys
import time

import numpy as np

import laws as L
import measures as A
import village as V

U = V.params(moments=400_000, periods=20)
OUT = V.HERE / "results"
WORDS = ("water", "fruit", "flower")


def save(name, rows):
    def plain(o):
        if isinstance(o, dict):
            return {str(k): plain(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [plain(v) for v in o]
        if isinstance(o, np.ndarray):
            return plain(o.tolist())
        if isinstance(o, (np.floating, float)):
            return None if np.isnan(o) else round(float(o), 6)
        return o.item() if isinstance(o, np.generic) else o
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(plain(rows)))


def load(name):
    return json.loads((OUT / f"{name}.json").read_text())


def W1_W2():
    """Do words come about, for what, and what are they worth? Sixty villages, four ways to hear."""
    base = {**U, "periods": 400, "log_from": 200_000, "log_choices": 400_000}
    save("W1_W2", {name: V.run(base, range(1001, 1061), keep=A.whole, **over)
                   for name, over in dict(ears={}, deaf=dict(deaf=1), scrambled=dict(voice=2), given=dict(voice=3)).items()})


NEAR = .117                                                       # the mean loudness of a hearing inside the eye's reach, to keep weights comparable when they depend on loudness
TAKEN = dict(
    usual={}, deaf=dict(deaf=1),
    nobody_looks=dict(look=0),
    nobody_looks_near_teaches=dict(look=0, teach=1., doubt=5 * NEAR, enough=8 * NEAR, memory=300 * NEAR),
    told_as_a_number=dict(wake=0),
    relief_at_random=dict(relief=2), relief_at_random_deaf=dict(relief=2, deaf=1),
    own_voice_teaches=dict(own=1.),
    hearsay=dict(hearsay=1),
    speaking_is_an_act=dict(chosen=1), speaking_is_an_act_deaf=dict(chosen=1, deaf=1),
    not_strict=dict(alike=99.),
    given=dict(voice=3), never_misheard=dict(mishear=0), given_never_misheard=dict(voice=3, mishear=0),
    eight_syllables=dict(syllables=8),
    two=dict(bodies=2), two_deaf=dict(bodies=2, deaf=1), three=dict(bodies=3), three_deaf=dict(bodies=3, deaf=1), sixteen=dict(bodies=16), sixteen_deaf=dict(bodies=16, deaf=1))


def W3():
    """What does it take? One thing changed at a time, thirty villages each."""
    save("W3", {name: V.run(U, range(1101, 1131), keep=A.summary, **over) for name, over in TAKEN.items()})


COMMON = [dict(eye=4., alike=.2, margin=.2), dict(eye=6., alike=.5, margin=.1), dict(eye=5., alike=.35, margin=.35)]
PUBLIC = (.2, .35, .5, .65, .8, .9, .97, 1.)


def W4():
    """How many must be able to see a thing before it can have a name? A thing that each body can see with the chance `public`, eight villages for each of 24 settings that were never tried."""
    rows = []
    for s in COMMON:
        for q in PUBLIC:
            places = [3, 3, 2, int(round(8 / q)), 0]
            for w in V.run(U, range(1201, 1209), keep=A.secret_word_and_company, places=places, seen_by=[1, 1, 1, q, 1], **s):
                rows.append(dict(s, public=q, **w))
    save("W4", rows)


FEELING = [dict(stands_out=1., alike=.35), dict(stands_out=2., alike=.5), dict(stands_out=1.5, alike=.2)]
SHARED = (.3, .45, .6, .75, .85, .92, .97, 1.)


def W5():
    """How far must a feeling be shared before it can have a name? A mood without any outer sign, eight villages for each of 24 settings that were never tried."""
    rows = []
    for s in FEELING:
        for q in SHARED:
            for w in V.run(U, range(1301, 1309), keep=A.mood_word, mood_shared=q, **s):
                rows.append(dict(s, shared=q, **w))
    save("W5", rows)


def reach(r, damp=8.):
    """The faintest loudness still heard, for a voice that is to carry just so far."""
    return float(np.exp(-r / damp) / r ** 2) * .999


NEWS = [dict(eye=4., faint=reach(r), teach=0.) for r in (4, 5, 6, 8, 11, 15)] + [dict(eye=6., faint=reach(r), teach=0.) for r in (6, 7.5, 9, 12, 16, 22)] \
    + [dict(eye=5., faint=5e-4, teach=t) for t in (.15, .35, .6, .9)]


def W6():
    """How much news can a word carry for each lesson, if nobody looks to where the voice comes from? Words do not reach the hands here, so that who hears whom is the same with and without words."""
    rows = []
    for s in NEWS:
        w = NEAR ** s["teach"]
        for x in V.run(U, range(1401, 1409), keep=A.words_and_company, wake=-1, look=0, doubt=5 * w, enough=8 * w, memory=300 * w, **s):
            rows.append(dict(s, **x))
    save("W6", rows)


VILLAGES = [dict(bodies=8, field=48, doubt=5.), dict(bodies=12, field=56, doubt=9.)]
SPEEDS = (1.2, 2., 3., 4.5, 7., 12., 25.)


def W7():
    """Do words outlive their speakers? In calm villages we time how long a newcomer takes to have a word. From this one number the law gives the word's part in villages where bodies come and go at any speed."""
    rows = []
    for wake in (-1, 1):
        for s in VILLAGES:
            B = s["bodies"]
            calm = {**U, **s, "wake": wake, "new_hands": 0, "moments": 400_000, "periods": 8000, "newcomers": 40_000 // B}
            slow = V.run(calm, range(1501, 1509), keep=A.getting_words)
            learning = {c: float(np.concatenate([x[c][0] for x in slow]).mean()) for c in WORDS}
            n = int(sum(len(x["water"][0]) for x in slow))
            for a in SPEEDS:
                every = max(10, int(round(a * learning["water"] / B)))
                for x in V.run({**calm, "periods": 20, "newcomers": every}, range(1511, 1519), keep=A.handed_on):
                    rows.append(dict(s, wake=wake, learning=learning, timed=n, life=every * B, **x))
    save("W7", rows)


def W8():
    """Do words bring those together who teach them? The same villages with words that reach the hands and with words that do not."""
    save("W8", {str(wake): V.run(U, range(1601, 1631), keep=A.gathering, wake=wake) for wake in (1, -1)})


def W9():
    """Skilled hands that have never been told anything: what do they do the first time?"""
    save("W9", {name: V.run({**U, "ears_from": 200_000, "log_from": 200_000, "log_choices": 400_000}, range(1701, 1731), keep=A.first_ways, **over)
                for name, over in dict(wakes={}, number=dict(wake=0)).items()})


def W10():
    """What does a village give to those who come to it? Newcomers whose hands know nothing, among bodies that speak and among bodies that are deaf."""
    d = {**U, "moments": 800_000, "periods": 800, "newcomers": 20_000}
    save("W10", dict(ears=V.run(d, range(1801, 1821), keep=A.early_life), deaf=V.run(d, range(1801, 1821), keep=A.early_life, deaf=1),
                     time=[{c: [w.tolist() for w in x[c]] for c in WORDS} for x in V.run({**U, "periods": 8000, "newcomers": 5000}, range(1801, 1809), keep=A.getting_words)]))


def W11():
    """A river between two halves of a village, and a ferry."""
    save("W11", {str(f): V.run({**U, "moments": 600_000}, range(1901, 1913), keep=A.banks, river=1, ferry=f) for f in (0, 200_000, 100_000, 50_000, 25_000, 10_000)})


def W12():
    """The first reader, Olvaso as it was built, listens to a village and hears nothing but its word for a mood. Does it come to read its own mood by it, and as often as the law of the echo says?"""
    d = {**U, "moments": 300_000, "syllables": 12, "mishear": 0}
    jobs = [({**d, "mood_shared": s}, 2001 + i, "word") for s in (0., .5, .7, .8, .9, 1.) for i in range(8)] + [({**d, "mood_shared": 1.}, 2001 + i, "elsewhere") for i in range(8)]
    save("W12", A.pool(A.first_reader_hears, jobs))


STAYS = (1.2, 1.7, 2.3, 3., 4.5, 8.)


def W14():
    """Who goes? Either the one that has been there longest, so that all stay equally long, or one drawn by lot, so that some stay long and many only a short while. The same average stay in both."""
    calm = {**U, "wake": -1, "new_hands": 0, "periods": 8000, "newcomers": 5000}
    slow = V.run(calm, range(2201, 2209), keep=A.getting_words)
    learning = {c: float(np.concatenate([x[c][0] for x in slow]).mean()) for c in WORDS}
    rows = []
    for a in STAYS:
        every = int(round(a * learning["water"] / U["bodies"]))
        for lot in (0, 1):
            for x in V.run({**calm, "periods": 20, "newcomers": every, "leaves": lot}, range(2211, 2223), keep=A.handed_on):
                rows.append(dict(lot=lot, learning=learning, life=every * U["bodies"], **x))
    save("W14", rows)


def W16():
    """The settings of W5 again, in new villages: once with nothing misheard, and once as usual, with the misheard words counted."""
    rows = []
    for mishear in (0, 1):
        for s in FEELING:
            for q in SHARED:
                for w in V.run(U, range(2401, 2409), keep=A.mood_word, mood_shared=q, mishear=mishear, **s):
                    rows.append(dict(s, shared=q, mishear=mishear, **w))
    save("W16", rows)


FLOWERS, GREY = 1 << V.FLOWER, 1 << V.SECRET


def W15():
    """What does a word for something useless cost? The same villages with flowers that nobody ever voices, and the language that we gave them without its word for the grey things."""
    save("W15", {name: V.run(U, range(2301, 2331), keep=A.summary, **over) for name, over in dict(
        usual={}, flowers_unsaid=dict(unsaid=FLOWERS), clear=dict(mishear=0), clear_flowers_unsaid=dict(mishear=0, unsaid=FLOWERS),
        given_clear=dict(voice=3, mishear=0), given_clear_grey_unsaid=dict(voice=3, mishear=0, unsaid=GREY), given_clear_useful_only=dict(voice=3, mishear=0, unsaid=GREY | FLOWERS)).items()})


ONE_AT_A_TIME = dict(place_life=[1200] * 4 + [0], rise=[400, 400, 0, 0, 0], field=48, eye=5., damp=8., faint=5e-4, urge=.15, stands_out=1.5, breath=12, doubt=5., margin=.2, alike=.35,
                     enough=8., memory=300., keep=60, eta=.1, temp=.5, stroll=4)


def W13():
    """Every number of the village that we chose, halved and doubled, one at a time. Six villages each, with ears and without."""
    rows = []
    for name, v in ONE_AT_A_TIME.items():
        for f in (.5, 2):
            w = [x * f for x in v] if isinstance(v, list) else type(v)(v * f)
            for deaf in (0, 1):
                for x in V.run({**U, "deaf": deaf, name: w}, range(2101, 2107), keep=A.summary):
                    rows.append(dict(number=name, times=f, deaf=deaf, agree=x["agree"][-5:].mean(0), understood=x["understood"], discomfort=x["discomfort"]))
    save("W13", rows)


def W17():
    """A ferry that comes late, when both banks have had their words for a long time."""
    d = {**U, "moments": 600_000, "periods": 30, "river": 1, "ferry": 10_000}
    save("W17", {name: V.run(d, range(2501, 2513), keep=A.two_languages, **over) for name, over in dict(
        first_day={}, late=dict(ferry_from=100_000), late_short_memory=dict(ferry_from=100_000, memory=30.), late_long_memory=dict(ferry_from=100_000, memory=1000.)).items()})


# --- looking and calling as acts, and a share in what the others need (paper 11) -------------------------------------------------------------
EYES = dict(gaze=30., eye=10., around=3., keep_seen=10)          # eyes in front: ten cells far within thirty degrees to either side, three cells all round
HANDS = dict(trace=.9, gamma=.95, temp=.25, eta=.03)             # hands that remember longer what they did, learn more slowly and choose more decidedly than the usual ones (trace .8, gamma .9, temp .5, eta .1)
CALLS = dict(chosen=2, feel=1, moments=500_000, periods=20, log_from=440_000, log_choices=400_000, **HANDS)         # every word is an act of its own, and the needs of the others are among the numbers to choose by
PAIR, FOUR = V.params(**CALLS, bodies=2, field=24, places=[1, 1, 1, 4, 0]), V.params(**CALLS, bodies=4, field=34, places=[2, 2, 2, 8, 0])
EIGHT = V.params(**CALLS)


def until(moments):
    return dict(moments=moments, log_from=max(0, moments - 40_000))


def W18():
    """Looking to where a voice comes from, left to the hands."""
    d = {**U, "periods": 400, **EYES}
    save("W18", {name: V.run(d, range(2601, 2621), keep=A.looking_and_words, **over) for name, over in dict(
        by_itself=dict(look=1), by_the_hands=dict(look=2), relief_at_random=dict(look=2, relief=2), answers=dict(look=2, answers=1.), noting_nothing=dict(look=2, blank=1),
        reach_no_hands=dict(look=2, wake=-1)).items()})


def W19():
    """Does a call come to be meant? Pairs that share each other's needs, and everything that could be the reason instead."""
    save("W19", {name: V.run(PAIR, range(2701, 2731), keep=A.called, **over) for name, over in dict(
        share=dict(share=1.), nothing_shared={}, deaf=dict(share=1., deaf=1), nothing_shared_deaf=dict(deaf=1), chance_syllables=dict(share=1., voice=2), reach_no_hands=dict(share=1., wake=-1),
        relief_at_random=dict(share=1., relief=2), not_told_whose=dict(share=1., feel=0), one_hand=dict(share=1., chosen=1), in_sight_only=dict(share=1., share_sight=1),
        by_itself=dict(share=1., chosen=0), nothing_shared_by_itself=dict(chosen=0),
        usual_hands=dict(share=1., trace=.8, gamma=.9, temp=.5, eta=.1), nothing_shared_usual_hands=dict(trace=.8, gamma=.9, temp=.5, eta=.1)).items()})


SHARES = .03, .07, .12, .2, .35, .75, 1.5, 3.


def W20():
    """How much must be shared? Pairs; pairs whose needs rise half as fast; villages of eight; and shares below nothing."""
    out = {str(s): V.run(PAIR, range(2801, 2821), keep=A.called, share=s) for s in SHARES + (-.1, -.35, -.75, -1.5)}
    out["slow"] = {str(s): V.run(PAIR, range(2821, 2841), keep=A.called, share=s, rise=[800, 800, 0, 0, 0]) for s in (0., .04, .08, .15, .3, 2.)}
    out["eight"] = {str(s): V.run(EIGHT, range(2841, 2853), keep=A.called, share=s) for s in (0., .5, 1., 2., 7.)}
    save("W20", out)


def W21():
    """When nobody hears any more, and when nothing is shared any more, from the 400,000th moment on: the same pairs a while later."""
    save("W21", {name: {str(t): V.run(PAIR, range(2901, 2921), keep=A.called, share=1., **over, **until(t)) for t in (400_000, 402_000, 420_000, 500_000, 800_000)}
                 for name, over in dict(as_before={}, nobody_hears=dict(ears_until=400_000), nothing_shared=dict(share_until=400_000)).items()})


def W22():
    """How long the hands remember what they did."""
    save("W22", {str(q): V.run(PAIR, range(3001, 3021), keep=A.called, share=1., trace=q) for q in (0., .15, .45, .7, .85)})


def W23():
    """A voice that dries the mouth."""
    save("W23", {str(q): V.run(PAIR, range(3101, 3121), keep=A.called, share=1., price=q) for q in (0., .01, .03, .07)})


def W24():
    """Four bodies, and what words are worth to them; and four of whom one goes, and a new one comes, every 100,000 moments."""
    d = dict(share=dict(share=1.), nothing_shared={}, share_deaf=dict(share=1., deaf=1), nothing_shared_deaf=dict(deaf=1), share_by_itself=dict(share=1., chosen=0), nothing_shared_by_itself=dict(chosen=0), nothing_shared_by_itself_deaf=dict(chosen=0, deaf=1),
             share_newcomers=dict(share=1., newcomers=100_000), nothing_shared_newcomers=dict(newcomers=100_000))
    out = {name: V.run(FOUR, range(3201, 3221), keep=A.called, **over) for name, over in d.items()}
    out["eight"] = {name: V.run(EIGHT, range(3301, 3313), keep=A.called, **over) for name, over in d.items() if "newcomers" not in name}
    save("W24", out)


def W25():
    """Both together: the hands look, and the hands speak."""
    save("W25", {f"{name}, share {s:g}": V.run(d, range(3401, 3421), keep=A.called, share=s, look=2, **EYES) for name, d in (("two", PAIR), ("four", FOUR)) for s in (1., 0.)})


def W26():
    """Words that can be said at any time, whether so or not: from the first day, and from the 250,000th moment on."""
    out = {f"from the first day, share {s:g}": V.run(PAIR, range(3501, 3513), keep=A.called, share=s, chosen=3) for s in (1., 0.)}
    out.update({f"freed, share {s:g}": V.run(PAIR, range(3501, 3513), keep=A.called, share=s, free_from=250_000) for s in (1., 0., -1.)})
    save("W26", out)


def W27():
    """In what order it comes: the same pairs, ever longer."""
    save("W27", {str(t): V.run(PAIR, range(3601, 3621), keep=A.called, share=1., **until(t)) for t in (10_000, 20_000, 40_000, 80_000, 160_000, 320_000, 640_000)})


def W28():
    """Words that take as long as a stroll. What are they worth, and to whom?"""
    each = dict(share=dict(share=1.), nothing_shared={}, share_deaf=dict(share=1., deaf=1), nothing_shared_deaf=dict(deaf=1), share_by_itself=dict(share=1., chosen=0), nothing_shared_by_itself=dict(chosen=0),
                by_itself_deaf=dict(chosen=0, deaf=1))
    save("W28", {size: {name: V.run(d, range(a, a + n), keep=A.called, word_takes=4, **over) for name, over in each.items()} for size, d, a, n in (("two", PAIR, 3701, 20), ("four", FOUR, 3721, 20), ("eight", EIGHT, 3741, 12))})


def W29():
    """Seen from outside: what one of a pair says before and after the other has drunk (eaten)."""
    save("W29", {name: V.run(PAIR, range(3801, 3831), keep=A.until_it_has_drunk, log_from=380_000, **over) for name, over in dict(share=dict(share=1.), nothing_shared={}).items()})


def AFTER():
    """Not predicted and not judged: looked at afterwards, to understand what W4 and W8 had shown. Where are they when they are together? And the two settings of W4 in which fewer pairs had the same word
    than we had asked: how many words live there side by side?"""
    d = {**U, "moments": 150_000}
    out = dict(meeting={str(wake): A.pool(A.meeting, [({**d, "wake": wake}, s) for s in range(1601, 1609)]) for wake in (1, -1)})
    for name, s, q in (("half of them see it", COMMON[0], .5), ("two thirds of them see it", COMMON[1], .65)):
        out[name] = V.run(U, range(1201, 1209), keep=A.words_side_by_side, places=[3, 3, 2, int(round(8 / q)), 0], seen_by=[1, 1, 1, q, 1], **s)
    save("AFTER", out)


def W30():
    """The law of the share asked about the life of the one who shares: an ache that nothing eases makes the usual ups and downs twice and four times as large."""
    save("W30", {str(ache): {str(s): V.run(PAIR, range(3831, 3851), keep=A.called, share=s, ache=ache) for s in (0., .1, .2, .4, .8, 3.)} for ache in (.2, .5)})


# --- what it costs to ask (paper 12) ------------------------------------------------------------------------------------------------------
STRANGERS = {**PAIR, "feel": 0, "rise": [1000, 1000, 0, 0, 0]}        # two who share nothing and know nothing of each other's needs, in lives with time to spare
HEAVY = {**STRANGERS, "alone": [0, 0, 1, 1, 1], "alone_from": 250_000}      # from the middle of their lives on neither gets water or fruit without the other beside it
NEEDS = 1 << 4 | 1 << 5                                          # the words for thirst and for hunger


def W31():
    """Needs that show only in the face, and words for them. Does one of a pair come to say what it lacks, and does the other heed it?"""
    d = dict(share=1., face=1, hear_need=1)
    save("W31", {name: V.run(PAIR, range(3851, 3881), keep=A.asked, **{**d, **over}) for name, over in dict(faces_and_words={}, needs_unsaid=dict(unsaid=NEEDS), deaf=dict(deaf=1), all_is_known=dict(face=0)).items()})


def W32():
    """Wells and trees that need two, from the middle of life on. (The deaf are few and their lives are short, for they will not live well.)"""
    d = {**HEAVY, **until(350_000), "periods": 14}
    save("W32", {name: V.run(d, range(3881, 3881 + n), keep=A.at_what_price, **over) for name, n, over in (
        ("strangers", 30, {}), ("deaf", 10, dict(deaf=1)), ("sharing", 20, dict(share=1.)), ("light", 30, dict(alone=1.)))})


PRICES = .004, .008, .015


def W33():
    """A price on every word, from the 350,000th moment on, where each can help itself: four kinds of lives, one of them rough, which was never tried."""
    lives = dict(slow={}, softer_hands=dict(temp=.5), quick=dict(rise=[400, 400, 0, 0, 0]), rough=dict(ache=.2))
    save("W33", {name: {str(p): V.run(STRANGERS, range(3911, 3931), keep=A.at_what_price, price=p, price_from=350_000, **over) for p in (0.,) + PRICES} for name, over in lives.items()})


def W34():
    """The same where neither can do without the other: a price at once, and the same water taken from the next drink instead."""
    d = {**HEAVY, **until(450_000), "periods": 18, "price_from": 350_000}
    out = {"none": V.run(d, range(3931, 3961), keep=A.at_what_price)}
    for p in (.004, .015, .04):
        for later in (0, 1):
            out[f"{p} {'later' if later else 'at once'}"] = V.run(d, range(3931, 3961), keep=A.at_what_price, price=p, price_later=later)
    save("W34", out)


def W35():
    """Asking and answering where each can help itself, once more, with the right number read (see PREDICTIONS.md). `telling_costs`: every word for a place, but none for a need, is an effort."""
    d, dear = dict(share=1., face=1, hear_need=1), dict(effort=.015, priced=0b1111, price_from=250_000)
    save("W35", {name: V.run(PAIR, range(3961, 4001), keep=A.asked, **{**d, **over}) for name, over in dict(
        usual={}, deaf=dict(deaf=1), nothing_shared=dict(share=0.), needs_unsaid=dict(unsaid=NEEDS), telling_costs=dear, telling_costs_deaf=dict(deaf=1, **dear), granted=dict(granted=.1, granted_after=2)).items()})


CARE = dict(share=1., feel=1, face=1)                            # they share what the other needs, and see it in its face when it is near


def W36():
    """Is the word at a well that needs two said for one's own need? (The deaf are few and their lives are short, for they will not live well.)"""
    d = {**HEAVY, **until(450_000), "periods": 18}
    save("W36", {name: V.run(d, range(4001, 4001 + n), keep=A.at_the_well, **over) for name, n, over in (
        ("strangers", 40, {}), ("care", 40, CARE), ("deaf", 10, dict(deaf=1, periods=14, **until(350_000))), ("light", 40, dict(alone=1.)))})


def W37():
    """What does the harm where they need each other, the lost water or the lost words? And a price that is an effort."""
    d = {**HEAVY, **until(450_000), "periods": 18, "price_from": 350_000}
    save("W37", {name: V.run(d, range(4041, 4081), keep=A.at_the_well, **over) for name, over in dict(
        none={}, both=dict(price=.015), taken=dict(price=.015, price_as=1), felt=dict(price=.015, price_as=2), later=dict(price=.015, price_later=1), effort_6=dict(effort=.006), effort_12=dict(effort=.012)).items()})


EFFORTS = .002, .005, .01


def W38():
    """A flat price where each can help itself."""
    save("W38", {str(q): V.run(STRANGERS, range(4081, 4101), keep=A.at_what_price, effort=q, price_from=350_000) for q in (0.,) + EFFORTS})


def W39():
    """W38 and W33 again with hands that learn seven and a half times as slowly, and so do not take every bad day for the rule."""
    d = {**STRANGERS, "eta": .004, "price_from": 250_000}
    save("W39", dict(effort={str(q): V.run(d, range(4101, 4121), keep=A.at_what_price, effort=q) for q in (0., .005, .01)},
                     water={str(p): V.run(d, range(4101, 4121), keep=A.at_what_price, price=p) for p in (0., .008, .015)}))


def W40():
    """The same with hands that credit a relief to the last act alone."""
    d = {**STRANGERS, "trace": 0., "price_from": 250_000}
    save("W40", dict(effort={str(q): V.run(d, range(4121, 4141), keep=A.at_what_price, effort=q) for q in (0., .005, .01)},
                     water={str(p): V.run(d, range(4121, 4141), keep=A.at_what_price, price=p) for p in (0., .008, .015)}))


def W41():
    """The two rows of W37 that had the same talk and other lives, asked of new pairs."""
    d = {**HEAVY, **until(450_000), "periods": 18, "price_from": 350_000}
    save("W41", {name: V.run(d, range(4301, 4341), keep=A.at_the_well, **over) for name, over in dict(felt=dict(price=.015, price_as=2), effort_6=dict(effort=.006)).items()})


def AFTER_CALLS():
    """Not predicted and not judged: looked at afterwards. What else do bodies that share nothing do more often when the other is in need (the pairs of W19)? And how do the lives of W24 and W28 go, period by period?"""
    save("AFTER_CALLS", dict(acts={name: V.run(PAIR, range(2701, 2731), keep=A.every_act, **over) for name, over in dict(share=dict(share=1.), nothing_shared={}, nothing_shared_deaf=dict(deaf=1)).items()},
                             over_time={f"{name}, a word takes {n}": V.run(FOUR, range(a, a + 20), keep=A.over_time, word_takes=n, **over)
                                        for n, a in ((1, 3201), (4, 3721)) for name, over in dict(share=dict(share=1.), nothing_shared={}, nothing_shared_deaf=dict(deaf=1)).items()}))


if __name__ == "__main__":
    every = dict(W1=W1_W2, W3=W3, W4=W4, W5=W5, W6=W6, W7=W7, W8=W8, W9=W9, W10=W10, W11=W11, W12=W12, W13=W13, W14=W14, W15=W15, W16=W16, W17=W17, W18=W18, W19=W19, W20=W20, W21=W21, W22=W22, W23=W23, W24=W24, W25=W25,
                 W26=W26, W27=W27, W28=W28, W29=W29, W30=W30, W31=W31, W32=W32, W33=W33, W34=W34, W35=W35, W36=W36, W37=W37, W38=W38, W39=W39, W40=W40, W41=W41, AFTER=AFTER, AFTER_CALLS=AFTER_CALLS)
    for name in sys.argv[1:] or every:
        t = time.time()
        every[name]()
        print(name, f"{time.time() - t:.0f} s", flush=True)
