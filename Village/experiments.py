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


def AFTER():
    """Not predicted and not judged: looked at afterwards, to understand what W4 and W8 had shown. Where are they when they are together? And the two settings of W4 in which fewer pairs had the same word
    than we had asked: how many words live there side by side?"""
    d = {**U, "moments": 150_000}
    out = dict(meeting={str(wake): A.pool(A.meeting, [({**d, "wake": wake}, s) for s in range(1601, 1609)]) for wake in (1, -1)})
    for name, s, q in (("half of them see it", COMMON[0], .5), ("two thirds of them see it", COMMON[1], .65)):
        out[name] = V.run(U, range(1201, 1209), keep=A.words_side_by_side, places=[3, 3, 2, int(round(8 / q)), 0], seen_by=[1, 1, 1, q, 1], **s)
    save("AFTER", out)


if __name__ == "__main__":
    every = dict(W1=W1_W2, W3=W3, W4=W4, W5=W5, W6=W6, W7=W7, W8=W8, W9=W9, W10=W10, W11=W11, W12=W12, W13=W13, W14=W14, W15=W15, W16=W16, W17=W17, AFTER=AFTER)
    for name in sys.argv[1:] or every:
        t = time.time()
        every[name]()
        print(name, f"{time.time() - t:.0f} s", flush=True)
