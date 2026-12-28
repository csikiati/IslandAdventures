"""Looking and calling as acts, and a share in what the others need: the C code against its own rules.

    python3 -m pytest -q tests"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import laws as L  # noqa: E402
import measures as A  # noqa: E402
import village as V  # noqa: E402

PAIR = dict(bodies=2, field=24, places=[1, 1, 1, 4, 0], moments=20_000, periods=4)
WAYS = np.array([(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)], float)


def test_what_is_new_leaves_the_old_lives_as_they_were():
    saved = json.loads((V.HERE / "results" / "W3.json").read_text())
    for name, over in (("usual", {}), ("speaking_is_an_act", dict(chosen=1))):
        now = A.summary(V.life(V.params(moments=400_000, periods=20, seed=1101, mind_seed=1101 + 5_000_000, **over)))
        for k, v in saved[name][0].items():
            was = np.array([np.nan if e is None else e for e in np.ravel(np.array(v, object))], float)
            assert np.allclose(was, np.ravel(now[k]), atol=2e-6, equal_nan=True), (name, k)


def test_eyes_in_front_see_far_ahead_and_near_all_round():
    d = V.params(moments=1500, deaf=1, gaze=30., eye=10., around=3., look=0)
    before, asked = None, 0
    for t, b, places, read in V.watch(d):
        if before is not None:
            for i, (x, y, way) in enumerate(before):
                dx, dy = places["x"] - x, places["y"] - y
                far = np.hypot(dx, dy)
                ahead = dx * WAYS[way][0] + dy * WAYS[way][1] >= np.cos(np.radians(30)) * far * np.hypot(*WAYS[way]) - 1e-9
                sees = (places["seen"] >> i & 1).astype(bool) & (far <= 10) & (ahead | (far <= 3))
                for k in range(d["kinds"]):
                    assert b["near"][i][k] == (sees & (places["kind"] == k)).any()
                    asked += 1
        before = [(int(q["x"]), int(q["y"]), int(q["facing"])) for q in b]
    assert asked > 40_000


def test_only_a_look_that_finds_somebody_teaches():
    eyes = dict(gaze=30., eye=10., around=3., keep_seen=10, look=2, moments=30_000, periods=3)
    s = V.life(V.params(**eyes)).stats
    assert s["looks_near"].sum() > 500 and s["looks"].sum() > s["looks_near"].sum()
    assert s["lessons"].sum() == s["looks_near"].sum()             # a look too far to see anybody writes nothing
    s = V.life(V.params(**eyes, blank=1)).stats
    assert s["lessons"].sum() == s["looks"].sum()                  # unless it writes "nothing there"
    assert s["looks"].sum() < s["offered"].sum() < s["chosen"].sum()


def test_a_shared_need_is_felt_as_ones_own():
    x = V.life(V.params(**PAIR, share=1., chosen=2, feel=1, log_choices=100_000))
    c = x.choices
    a, b = c[:-1], c[1:]
    same = (a["t"] == b["t"]) & (a["who"] != b["who"]) & ((a["act"] < V.TOWARD + 4) | (a["act"] >= V.TOWARD + 8))      # both choose in the same moment, and the first does not take anything
    assert same.sum() > 1000
    assert np.allclose(a["discomfort"][same], b["discomfort"][same], atol=1e-6)
    alone = V.life(V.params(**PAIR, chosen=2, feel=1, log_choices=100_000)).choices
    a, b = alone[:-1], alone[1:]
    same = (a["t"] == b["t"]) & (a["who"] != b["who"])
    assert np.abs(a["discomfort"][same] - b["discomfort"][same]).mean() > .05


def test_when_sharing_or_hearing_ends():
    d = V.params(**PAIR, share=1., chosen=2, feel=1, log_choices=100_000, share_until=10_000, ears_until=10_000)
    x = V.life(d)
    assert x.stats["heard"][:, :2].sum() > 0 and x.stats["heard"][:, 2:].sum() == 0
    c = x.choices
    a, b = c[:-1], c[1:]
    both = (a["t"] == b["t"]) & (a["who"] != b["who"]) & ((a["act"] < V.TOWARD + 4) | (a["act"] >= V.TOWARD + 8))
    off = np.abs(a["discomfort"] - b["discomfort"])[both]
    late = a["t"][both] >= 10_000
    assert off[~late].max() < 1e-6 and off[late].mean() > .05


def test_a_word_can_be_said_only_when_it_is_so_until_it_is_set_free():
    d = V.params(**PAIR, chosen=2, feel=1, log_choices=100_000, free_from=10_000)
    c = V.life(d).choices
    c = c[c["t"] > 2000]
    held = c["t"] < 10_000
    for k in range(4):
        at, can, does = c["x"][:, 5 * k + 3] > 0, c["open"] >> A.say(d, k) & 1 > 0, c["act"] == A.say(d, k)
        assert (can[held] == at[held]).all() and not (does & ~at)[held].any()
        assert can[~held].all() and (does & ~at)[~held].any()


def test_a_word_has_its_price():
    d = V.params(**{**PAIR, "moments": 5000}, chosen=2, price=.05)
    before, paid, free = None, 0, 0
    for t, b, places, read in V.watch(d):
        need = b["need"][:, 0].astype(float).copy()
        if before is not None:
            for i in range(2):
                if b["act"][i] != V.REST and before[i] < .9:       # (a taking ends as a rest)
                    rise = need[i] - before[i]
                    assert abs(rise - 1 / 400 - (.05 if b["saying"][i] >= 0 else 0)) < 1e-5
                    paid, free = paid + (b["saying"][i] >= 0), free + (b["saying"][i] < 0)
        before = need
    assert paid > 50 and free > 500


def test_the_other_teacher_knows_nothing_of_needs():
    """Hands that only the teacher of answers has taught live like hands whose relief comes at random, and not like hands taught by relief."""
    D = {n: V.life(V.params(moments=100_000, periods=2, deaf=1, **o)).stats["discomfort"][:, 1].sum() for n, o in dict(relief={}, answers=dict(relief=0, answers=1.), random=dict(relief=2)).items()}
    assert D["relief"] < .7 * D["answers"] and D["answers"] > .8 * D["random"]


def test_a_word_can_take_its_time():
    """With words that take four moments the voice sounds once, and the next choice comes four moments later."""
    d = V.params(**PAIR, chosen=2, word_takes=4, log_choices=100_000, log_voices=100_000)
    x = V.life(d)
    c, n = x.choices, 0
    for i in range(2):
        m = c[c["who"] == i]
        spoke = np.flatnonzero(m["act"][:-1] >= A.say(d, 0))
        assert (np.diff(m["t"])[spoke] == 4).all()
        v = x.voices["t"][x.voices["who"] == i]
        assert (v == m["t"][spoke] + 1).all() if len(v) == len(spoke) else len(v) == len(spoke) + 1
        n += len(spoke)
    assert n > 500


def test_an_ache_comes_and_goes_and_nothing_eases_it():
    d = V.params(**PAIR, rise=0., ache=.3, log_choices=100_000)
    c = V.life(d).choices
    alone = c[c["who"] == 0]["discomfort"]
    assert abs(alone.mean() - .3) < .02 and abs(alone.std() - .15) < .02          # nobody needs anything here, so that the ache is all there is
    assert V.life(V.params(**PAIR, rise=0., log_choices=1000)).choices["discomfort"].max() == 0
    c = V.life({**d, "share": 1., "chosen": 2, "feel": 1}).choices
    assert abs(c["discomfort"].mean() - .6) < .03                                 # and it is shared


def test_a_need_shows_only_in_a_face_in_sight():
    d = V.params(bodies=2, field=24, places=[1, 1, 1, 4, 0], chosen=2, feel=1, share=1., moments=60_000, log_from=0, log_choices=200_000, seed=5, mind_seed=6)
    seen, known = V.life({**d, "face": 1}).choices, V.life(d).choices
    others = 5 * d["kinds"] + 6
    alone = lambda c: (c["open"] >> V.TO_BODY & 1) == 0
    # out of sight the other's need is no number at all, so in its own spreads it stands still (now and then the other has stepped into sight within the same moment)
    def still(c):
        v = c["x"][(c["who"] == 0) & (c["t"] > 30_000) & alone(c)][-200:, others]
        return (np.abs(v - np.median(v)) < .02).mean()
    assert still(seen) > .9 and still(known) < .2


def test_a_heavy_well_needs_two():
    d = V.params(bodies=2, field=16, places=[1, 1, 0, 0, 0], kinds=2, chosen=2, moments=40_000, periods=2, seed=3, mind_seed=4)
    light, heavy, late = V.life(d), V.life({**d, "alone": 0.}), V.life({**d, "alone": 0., "alone_from": 20_000})
    assert light.stats["vain"].sum() == 0 and heavy.stats["vain"].sum() > 0
    assert (late.stats["takes"][:, 0] == light.stats["takes"][:, 0]).all() and late.stats["vain"][:, 1].sum() > 0
    # nobody drinks alone: with one body only there is no drink at all, however often it tries
    one = V.life({**d, "bodies": 1, "alone": 0.})
    assert one.stats["takes"].sum() == 0 and one.stats["vain"].sum() > 0
    # and by itself in about a tenth of its tries, if that is what the well gives
    some = V.life({**d, "bodies": 1, "alone": .1, "moments": 200_000}).stats
    assert abs(some["takes"].sum() / (some["takes"].sum() + some["vain"].sum()) - .1) < .02


def test_a_price_begins_when_it_begins_and_can_be_paid_later():
    d = V.params(bodies=2, field=24, places=[1, 1, 1, 4, 0], chosen=2, moments=60_000, periods=6, seed=8, mind_seed=9)
    free, dear, later = V.life(d), V.life({**d, "price": .02, "price_from": 30_000}), V.life({**d, "price": .02, "price_from": 30_000, "price_later": 1})
    for x in (dear, later):
        assert (x.stats["discomfort"][:, :3] == free.stats["discomfort"][:, :3]).all() and (x.stats["discomfort"][:, 3:] != free.stats["discomfort"][:, 3:]).any()
    # what is owed is taken off the next drink: after a drink there is thirst left, as much as the words had cost
    c = V.life({**d, "price": .02, "price_later": 1, "log_from": 0, "log_choices": 100_000}).choices
    c = c[c["who"] == 0]
    drink = np.where(c["act"][:-1] == V.TOWARD + d["kinds"])[0]
    talk = np.cumsum(c["act"] >= V.TOWARD + 2 * d["kinds"])
    i, j = drink[5], drink[6]
    assert abs(c["need"][j + 1, 0] - .02 * (talk[j] - talk[i]) - (c["t"][j + 1] - c["t"][j]) / 400) < .006


def test_what_a_price_is_felt_as():
    # the discomfort of a need n is n^2
    assert np.isclose(L.price_felt(.1, .5, .02), (.6 ** 2 - .5 ** 2) / .02)
    p = L.half_price(.5, .02, .25)
    a, b = .3, L.priced(.3, p, .5, .02, .25)
    assert np.isclose(b / (1 - b), a / (1 - a) / 2)


def test_a_word_for_a_need_is_read_where_the_village_writes_it():
    """(The first reading of W31 looked at the number beside it.) With a given language, whoever hears the word for thirst has it in mind, there where `asked` reads it, and nothing of hunger."""
    d = V.params(bodies=2, field=24, places=[1, 1, 1, 4, 0], chosen=2, voice=3, mishear=0, share=1., feel=1, face=1, hear_need=1, moments=40_000, periods=4, seed=3, mind_seed=3, log_choices=200_000)
    K, c = d["kinds"], V.life(d).choices
    for k in (0, 1):
        m, o = c[c["who"] == 0], c[c["who"] == 1]
        said = o["t"][o["act"] == A.say(d, K + k)]
        q = np.searchsorted(said, m["t"], side="right")
        since = m["t"] - np.where(q > 0, said[np.maximum(q - 1, 0)], -10 ** 6)
        mind = m["x"][:, 5 * K + 6 + K + k] > 0
        assert mind[(since > 0) & (since < 55)].mean() > .8 and mind[since > 70].mean() < .1
    quiet = V.life({**d, "unsaid": 1 << K | 1 << K + 1}).stats["voiced"].sum((0, 1))
    assert quiet[K:2 * K].sum() == 0 and quiet[:2].min() > 0


def test_a_price_can_be_felt_without_being_taken_and_taken_without_being_felt():
    d = V.params(bodies=2, field=24, places=[1, 1, 1, 4, 0], chosen=2, rise=[1000, 1000, 0, 0, 0], moments=60_000, periods=6, seed=5, mind_seed=5, log_choices=200_000)
    words, costs = [], []
    for over in ({}, dict(price=.05, price_as=1), dict(price=.05, price_as=2), dict(effort=.05)):
        c = V.life({**d, **over}).choices
        c = c[c["who"] == 0]
        w, n = c["act"][:-1] >= A.say(d, 0), c["need"][:, 0]
        words.append(w[20_000 // 5:].mean()); costs.append(np.median(np.diff(n)[w & (n[:-1] < .9)]))
    assert abs(costs[1] - .05) < .01 and max(costs[0], costs[2], costs[3]) < .01       # only what is taken makes them thirstier
    assert words[1] > .8 * words[0] and max(words[2:]) < .5 * words[0]                 # only what is felt makes them silent


def test_words_that_cost_nothing_are_said_as_before_and_a_flat_price_begins_when_it_begins():
    d = V.params(bodies=2, field=24, places=[1, 1, 1, 4, 0], chosen=2, share=1., feel=1, moments=60_000, periods=6, seed=8, mind_seed=9)
    free, dear = V.life(d), V.life({**d, "effort": .1, "price_from": 30_000, "priced": 0b1111})
    assert (dear.stats["voiced"][:, :3] == free.stats["voiced"][:, :3]).all()
    a, b = (x.stats["voiced"][:, 4:].sum((0, 1)) for x in (free, dear))
    assert b[:4].sum() < .3 * a[:4].sum() and b[4:6].sum() > .7 * a[4:6].sum()


def test_an_ask_that_the_world_grants_eases_the_need():
    d = V.params(bodies=2, field=24, places=0, chosen=2, deaf=1, moments=30_000, periods=3, seed=2, mind_seed=2, log_choices=100_000)
    assert V.life(d).choices["need"][-1, 0] == 1                                       # there is no water here
    c = V.life({**d, "granted": 1., "granted_after": 5}).choices
    c = c[c["who"] == 0]
    asked = c["t"][c["act"] == A.say(d, d["kinds"])][3]
    after = c[c["t"] > asked + 5][0]
    assert after["need"][0] < .05
