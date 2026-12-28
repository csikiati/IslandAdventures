"""Holds results/ against PREDICTIONS.md, mark by mark.

    python3 judge.py            # prints every mark, met or missed, with the numbers
    python3 judge.py write      # and puts them into the table of RESULTS.md"""
import json
import re
import sys

import numpy as np

import experiments as E
import laws as L

MARKS = []
WATER, FRUIT, FLOWER, SECRET, THIRST, HUNGER, MOOD = range(7)      # the columns in use, in this order


def mark(name, ok, text):
    MARKS.append((name, bool(ok), text))


def col(rows, key):
    return np.array([np.array(r[key], float) for r in rows])


def f(a, n=2):
    a = np.asarray(a, float)
    return f"{a:.{n}f}" if a.ndim == 0 else " ".join(f"{x:.{n}f}" for x in a.ravel())


def W1():
    r = E.load("W1_W2")
    ears = r["ears"]
    agree = col(ears, "agree")[:, 300:].mean((0, 1))
    und, common = col(ears, "understood").mean(0), np.array([[np.nan if v is None else v for v in x["common"]] for x in ears])
    mark("1a", agree[:3].min() >= .95, f"same word for water, fruit, flower: {f(agree[:3])} of the pairs")
    mark("1b", agree[4:6].min() >= .9, f"same word for thirst, hunger: {f(agree[4:6])}")
    mark("1c", agree[[3, 6]].max() <= .05, f"for the secret thing, the mood: {f(agree[[3, 6]])}")
    mark("1d", und[:3].min() >= .75, f"told rightly of water, fruit, flower that it does not see: {f(und[:3])}")
    mark("1e", und[4:6].max() <= .02, f"believes the words for thirst, hunger: {f(und[4:6])}")
    mark("1f", abs(und[2] - und[0]) <= .05, f"flower against water: {f(und[2])} {f(und[0])}")
    med = np.nanmedian(common, 0)
    mark("1g", med[0] <= 15000 and med[1] <= 15000 and med[2] <= 20000 and not np.isnan(common).any(), f"all have the word after {f(med, 0)} moments (median), never in {np.isnan(common).sum(0)} of {len(ears)}")


def W2():
    r = E.load("W1_W2")
    D = {k: col(v, "discomfort") for k, v in r.items()}
    free = {k: col(v, "free").mean() for k, v in r.items()}
    gain, given = D["deaf"] - D["ears"], D["deaf"] - D["given"]
    mark("2a", gain.mean() >= .4 * D["deaf"].mean() and (gain > 0).sum() >= 58, f"discomfort {f(D['ears'].mean(), 3)} with ears, {f(D['deaf'].mean(), 3)} without; lower in {(gain > 0).sum()} of {len(gain)}")
    mark("2b", abs(D["scrambled"].mean() - D["deaf"].mean()) <= .01, f"with scrambled words {f(D['scrambled'].mean(), 3)}")
    mark("2c", gain.mean() >= .9 * given.mean(), f"gain {f(gain.mean(), 3)}, with a given language {f(given.mean(), 3)}")
    n = col(r["ears"], "by_need").sum(0)
    p = n[..., 0] / n[..., 1]
    mark("2d", p[0, 0] >= .75 and p[1, 1] >= .75 and max(p[0, 1], p[0, 2], p[1, 0], p[1, 2]) <= .3, f"told of water: thirsty {f(p[0, 0])}, hungry {f(p[0, 1])}, neither {f(p[0, 2])}; of fruit {f(p[1])}")
    mark("2e", p[2].max() <= .3, f"told of a flower: {f(p[2])}")
    mark("2f", free["ears"] - free["deaf"] >= .12, f"time with no need pressing {f(free['ears'], 3)} and {f(free['deaf'], 3)}")


def W3():
    r = E.load("W3")
    D = {k: col(v, "discomfort") for k, v in r.items()}
    ag = {k: col(v, "agree")[:, -5:].mean((0, 1)) for k, v in r.items()}
    un = {k: col(v, "understood").mean(0) for k, v in r.items()}
    usual = (D["deaf"] - D["usual"]).mean()

    def gain(a, deaf="deaf"):
        return (D[deaf] - D[a]).mean() / usual
    a = "nobody_looks"
    mark("3a", ag[a][:3].max() <= .1 and abs(D[a].mean() - D["deaf"].mean()) <= .03, f"nobody looks: shared {f(ag[a][:3])}, discomfort {f(D[a].mean(), 3)} (deaf {f(D['deaf'].mean(), 3)})")
    a = "nobody_looks_near_teaches"
    mark("3b", ag[a][:2].min() >= .9 and gain(a) >= .8, f"nobody looks, near voices teach more: shared {f(ag[a][:3])}, {f(gain(a))} of the usual gain")
    mark("3c", gain("told_as_a_number") >= .9, f"told as a bare number: {f(gain('told_as_a_number'))} of the usual gain")
    a = "relief_at_random"
    mark("3d", un[a][:2].min() >= .7 and gain(a, "relief_at_random_deaf") < .25, f"relief at random: understood {f(un[a][:3])}, {f(gain(a, 'relief_at_random_deaf'))} of the usual gain")
    a = "own_voice_teaches"
    mark("3e", ag[a][4:6].max() <= .5 and ag[a][0] >= .9, f"own voice teaches: thirst, hunger shared {f(ag[a][4:6])}, water {f(ag[a][0])}")
    a = "hearsay"
    mark("3f", ag[a][0] >= .9 and un[a][:3].max() <= .4 and gain(a) <= .5, f"hearsay: shared {f(ag[a][:3])}, understood {f(un[a][:3])}, {f(gain(a))} of the usual gain")
    a = "speaking_is_an_act"
    mark("3g", ag[a][:2].min() >= .9 and gain(a, "speaking_is_an_act_deaf") >= .8, f"speaking is an act: shared {f(ag[a][:3])}, {f(gain(a, 'speaking_is_an_act_deaf'))} of the usual gain")
    a = "not_strict"
    mark("3h", un[a][4:6].min() >= .6 and abs(gain(a) - 1) <= .1, f"not strict: thirst, hunger believed {f(un[a][4:6])}, {f(gain(a))} of the usual gain")
    a = "eight_syllables"
    mark("3i", ag[a][:2].min() >= .9 and ag[a][2] < .5, f"eight syllables: shared {f(ag[a][:3])}")
    few = {b: int((D[b + "_deaf"] - D[b] > 0).sum()) for b in ("two", "three", "sixteen")}
    mark("3j", min(ag[b][0] for b in few) >= .9 and min(few.values()) >= 27, f"two, three, sixteen bodies: water shared {f([ag[b][0] for b in few])}, better off in {list(few.values())} of {len(D['two'])}")
    d, e = D["given"] - D["usual"], (D["given_never_misheard"] - D["never_misheard"]).mean()
    mark("3k", (d > 0).sum() >= 24 and e <= .6 * d.mean(), f"a given language is worse than their own in {(d > 0).sum()} of {len(d)}, by {f(d.mean(), 3)}; where nothing is misheard by {f(e, 3)}")
    print("   gains, of the usual:", {k: round(float(gain(k)), 2) for k in ("nobody_looks", "never_misheard", "eight_syllables", "own_voice_teaches")}, "usual gain", round(float(usual), 3))


def cells(rows, keys):
    """The mean over the villages of each setting."""
    out = {}
    for x in rows:
        out.setdefault(tuple(x[k] for k in keys), []).append(x)
    return [dict(zip(keys, k), villages=len(v), **{n: float(np.nanmean([np.nan if x[n] is None else x[n] for x in v])) for n in v[0] if n not in keys and not isinstance(v[0][n], (dict, list))}) for k, v in out.items()]


def steps(c, sure, spread, name, tolerance):
    """Where the law sees a word used it should be shared, where it sees it believed it should be believed, and elsewhere not."""
    wrong = sum(x["agree"] < .8 for x, s in zip(c, sure) if s >= x["margin"] + .15) + sum(x["agree"] > .3 for x, s in zip(c, sure) if s <= x["margin"] - .1)
    asked = sum(s >= x["margin"] + .15 or s <= x["margin"] - .1 for x, s in zip(c, sure))
    mark(name + "c", wrong <= tolerance, f"shared or not as the law says in {asked - wrong} of {asked} settings")
    wrong = sum(x["believed"] < .9 for x, v in zip(c, spread) if v <= .75 * x["alike"]) + sum(x["believed"] > .1 for x, v in zip(c, spread) if v >= 1.3 * x["alike"])
    asked = sum(v <= .75 * x["alike"] or v >= 1.3 * x["alike"] for x, v in zip(c, spread))
    mark(name + "d", wrong <= tolerance, f"believed or not as the law says in {asked - wrong} of {asked} settings")


def W4():
    c = cells(E.load("W4"), ("eye", "alike", "margin", "public"))
    law = [L.thing(x["public"], x["usual"]) for x in c]
    a = np.array([abs(x["sure"] - s) for x, (s, _) in zip(c, law)])
    b = np.array([abs(x["sure"] - L.thing(x["company"], x["usual"])[0]) for x in c])
    mark("4a", (a <= .1).sum() >= 20, f"how surely the word says it, against the law from the plan alone: within 0.10 in {(a <= .1).sum()} of {len(c)}, off by {f(np.nanmean(a), 3)} on average")
    mark("4b", (b <= .05).sum() >= 20, f"against the law from the company it had: within 0.05 in {(b <= .05).sum()} of {len(c)}, off by {f(np.nanmean(b), 3)}")
    steps(c, [s for s, _ in law], [v for _, v in law], "4", 1)
    return c, law


def W5():
    c = cells(E.load("W5"), ("stands_out", "alike", "shared"))
    for x in c:
        x["margin"] = E.U["margin"]
    law = [L.feeling(x["shared"], stands_out=x["stands_out"], urge=E.U["urge"], breath=E.U["breath"]) for x in c]
    a = np.array([abs(x["sure"] - s) for x, (s, _) in zip(c, law)])
    mark("5a", (a <= .06).sum() >= 20, f"how surely the word says the mood, against the law: within 0.06 in {(a <= .06).sum()} of {len(c)}, off by {f(np.nanmean(a), 3)} on average")
    steps(c, [s for s, _ in law], [v for _, v in law], "5", 1)
    return c, law


def W6():
    rows = [dict(eye=x["eye"], faint=x["faint"], teach=x["teach"], word=w, **x[w]) for x in E.load("W6") for w in E.WORDS]
    c = cells(rows, ("eye", "faint", "teach", "word"))
    m, k = E.U["margin"], E.U["alike"]
    a, shared, believed = [], [0, 0], [0, 0]
    for x in c:
        x["law"] = float(L.sure(x["company"], x["usual"]))
        x["news"] = (1 - x["company"]) / x["company"]
        x["used"], x["trusted"] = L.news_for_a_lesson(x["usual"], margin=m, alike=k)
        if x["sure"] == x["sure"]:
            a.append(abs(x["sure"] - x["law"]))
        if x["news"] <= .5 * x["used"] or x["news"] >= 1.5 * x["used"]:
            shared[0] += (x["agree"] >= .8) if x["news"] <= .5 * x["used"] else (x["agree"] <= .2)
            shared[1] += 1
        if x["news"] <= .7 * x["trusted"] or x["news"] >= 1.5 * x["trusted"]:
            believed[0] += (x["understood"] >= .5) if x["news"] <= .7 * x["trusted"] else (x["understood"] <= .1)
            believed[1] += 1
    a = np.array(a)
    mark("6a", (a <= .06).mean() >= .8, f"how surely the word says it, against the law from the company it had: within 0.06 in {(a <= .06).sum()} of {len(a)}, off by {f(a.mean(), 3)}")
    mark("6b", shared[1] - shared[0] <= 3, f"shared or not as the bearable news says in {shared[0]} of {shared[1]}")
    mark("6c", believed[1] - believed[0] <= 3, f"believed or not as the bearable news says in {believed[0]} of {believed[1]}")
    return c


def W7():
    rows = []
    for x in E.load("W7"):
        for w in E.WORDS:
            rows.append(dict(bodies=x["bodies"], wake=x["wake"], life=x["life"], word=w, a=x["life"] / x["learning"][w], has=x[w + " has"], stays=x[w + " stays"]) if w + " has" in x else None)
    c = cells([r for r in rows if r], ("bodies", "wake", "word", "life"))
    for x in c:
        x["law"] = L.has_word(x["a"], 1)
    quiet, alive = [x for x in c if x["wake"] == -1], [x for x in c if x["wake"] == 1]
    a = np.array([abs(x["has"] - x["law"]) for x in quiet])
    mark("7a", (a <= .12).mean() >= .8, f"the word's part of the bodies, against the law from one number: within 0.12 in {(a <= .12).sum()} of {len(a)}, off by {f(a.mean(), 3)}")
    ask = [x for x in quiet if x["a"] >= 6 or x["a"] <= 2.2]
    good = sum(x["stays"] >= .9 if x["a"] >= 6 else x["stays"] <= .3 for x in ask)
    mark("7b", len(ask) - good <= 2, f"the word stays or is lost over generations as the law says in {good} of {len(ask)}")
    a = np.array([abs(x["has"] - x["law"]) for x in alive])
    mark("7c", (a <= .15).mean() >= .75, f"the same where words reach the hands: within 0.15 in {(a <= .15).sum()} of {len(a)}, off by {f(a.mean(), 3)}")
    return c


def W8():
    r = E.load("W8")
    les, near = {k: col(v, "lessons").mean(0) for k, v in r.items()}, {k: col(v, "near").mean() for k, v in r.items()}
    mark("8a", les["1"][0] >= 3 * les["-1"][0], f"lessons about water in 1000 moments: {f(les['1'][0], 1)} where words reach the hands, {f(les['-1'][0], 1)} where not")
    mark("8b", les["1"][2] >= 2 * les["-1"][2], f"about flowers: {f(les['1'][2], 1)} and {f(les['-1'][2], 1)}")
    mark("8c", near["1"] >= 1.5 * near["-1"], f"another body in sight: {f(near['1'], 3)} and {f(near['-1'], 3)} of the time")


def W9():
    r = E.load("W9")
    w = {k: col(v, "ways").sum(0) for k, v in r.items()}
    first = {k: a[0, 0] / a[0, 1] for k, a in w.items()}
    sight = {k: a[0, 2] / a[0, 3] for k, a in w.items()}
    mark("9a", first["wakes"] >= .8 and abs(first["wakes"] - sight["wakes"]) <= .1, f"the first five times that it is told of what it needs, it goes in {f(first['wakes'])} of its choices (in sight: {f(sight['wakes'])})")
    mark("9b", first["number"] >= .8, f"told as a bare number: {f(first['number'])}")
    return w


def W10():
    r = E.load("W10")
    a, b = (np.array([[np.nan if v is None else v for v in x["early"]] for x in r[k]]) for k in ("ears", "deaf"))
    x, y = np.nanmean(a[:, 1:4], 1), np.nanmean(b[:, 1:4], 1)
    mark("10a", (x < y).sum() >= 18, f"discomfort from its 2,500th to its 20,000th moment: {f(x.mean(), 3)} among bodies that speak, {f(y.mean(), 3)} among deaf ones; less in {(x < y).sum()} of {len(x)}")
    t = np.concatenate([v["water"][0] for v in r["time"]])
    mark("10b", t.mean() <= 3000, f"a newcomer has the word for water after {f(t.mean(), 0)} moments (median {f(np.median(t), 0)}, {len(t)} newcomers)")
    return a, b, t


def W11():
    r = E.load("W11")
    w, a = {int(k): col(v, "within").mean(0) for k, v in r.items()}, {int(k): col(v, "across").mean(0) for k, v in r.items()}
    mark("11a", w[0].min() >= .95 and a[0].max() <= .1, f"no ferry: the same word on the same bank {f(w[0])}, on the other {f(a[0])}")
    mark("11b", min(a[25_000].min(), a[10_000].min()) >= .9, f"a ferry every 25,000 moments: across {f(a[25_000])}; every 10,000: {f(a[10_000])}")
    s = [a[k].mean() for k in (0, 200_000, 100_000, 50_000, 25_000)]
    mark("11c", all(np.diff(s) > -.02) and .1 < s[2] < .95, f"across, the more often it goes: {f(s)}")


def W12():
    r = E.load("W12")
    g = {}
    for x in r:
        g.setdefault((x["ear"], x["shared"]), []).append(x)
    m = {k: np.mean([x["high"] for x in v]) for k, v in g.items()}
    mark("12a", max(m["word", 0.], m["word", .5]) <= .05, f"a strong mood is read by the village's word in {f(m['word', 0.])} and {f(m['word', .5])} of its moments when moods share 0 and one half of their movement")
    mark("12b", min(m["word", .9], m["word", 1.]) >= .4, f"in {f(m['word', .8])}, {f(m['word', .9])} and {f(m['word', 1.])} when they share 0.8, 0.9 and all of it")
    hi = [x for x in r if x["ear"] == "word" and x["shared"] >= .8]
    d = np.array([abs(x["high"] - x["law"]) for x in hi])
    mark("12c", (d <= .15).mean() >= .8, f"within 0.15 of the law of the echo in {(d <= .15).sum()} of {len(d)}, off by {f(d.mean(), 3)}")
    mark("12d", m["elsewhere", 1.] <= .02, f"by another village's word: {f(m['elsewhere', 1.], 3)}")


def W13():
    r = E.load("W13")
    g = {}
    for x in r:
        g.setdefault((x["number"], x["times"]), {0: [], 1: []})[x["deaf"]].append(x)
    share = {k: np.mean([np.array(x["agree"], float)[:2].min() for x in v[0]]) for k, v in g.items()}
    gain = {k: np.mean([x["discomfort"] for x in v[1]]) - np.mean([x["discomfort"] for x in v[0]]) for k, v in g.items()}
    mark("13a", sum(v >= .9 for v in share.values()) >= 32, f"words for water and fruit shared after {sum(v >= .9 for v in share.values())} of {len(share)} changes" + "".join(f"; not {k[0]} x{k[1]} ({v:.2f})" for k, v in share.items() if v < .9))
    mark("13b", sum(v > 0 for v in gain.values()) >= 32, f"life easier with words after {sum(v > 0 for v in gain.values())} of {len(gain)}" + "".join(f"; not {k[0]} x{k[1]} ({v:.3f})" for k, v in gain.items() if v <= 0))
    return share, gain


def W14():
    c = cells([dict(lot=x["lot"], life=x["life"], word=w, a=x["life"] / x["learning"][w], has=x[w + " has"], stays=x[w + " stays"]) for x in E.load("W14") for w in E.WORDS], ("lot", "word", "life"))
    for x in c:
        x["law"] = L.has_word_by_lot(x["a"], 1) if x["lot"] else L.has_word(x["a"], 1)
    d = np.array([abs(x["has"] - x["law"]) for x in c])
    mark("14a", (d <= .12).mean() >= .8, f"the word's part of the bodies, each against its own law: within 0.12 in {(d <= .12).sum()} of {len(d)}, off by {f(d.mean(), 3)}")
    two = {}
    for x in c:
        two.setdefault((x["word"], x["life"]), {})[x["lot"]] = x
    ask = [v for v in two.values() if v[1]["law"] - v[0]["law"] > .15]
    good = sum(v[1]["has"] > v[0]["has"] for v in ask)
    mark("14b", good >= .8 * len(ask), f"where the laws lie 0.15 apart, more of those have the word who leave by lot: in {good} of {len(ask)}")
    return c


def W15():
    D = {k: col(v, "discomfort") for k, v in E.load("W15").items()}
    d = D["usual"] - D["flowers_unsaid"]
    mark("15a", (d > 0).sum() >= 24 and d.mean() >= .02, f"flowers that nobody voices: discomfort {f(D['flowers_unsaid'].mean(), 3)} in place of {f(D['usual'].mean(), 3)}, lower in {(d > 0).sum()} of {len(d)}")
    a, b, c = (D[k].mean() for k in ("clear", "given_clear", "given_clear_grey_unsaid"))
    mark("15b", b - a >= .01 and abs(c - a) <= .01, f"nothing misheard: their own language {f(a, 3)}, the given one {f(b, 3)}, the given one without its word for the grey things {f(c, 3)}")
    a, b = D["clear_flowers_unsaid"].mean(), D["given_clear_useful_only"].mean()
    mark("15c", abs(a - b) <= .01, f"with words for water and fruit alone: their own {f(a, 3)}, the given one {f(b, 3)}")


def W16():
    c = cells(E.load("W16"), ("mishear", "stands_out", "alike", "shared"))
    out = {}
    for m, name in ((0, "16a"), (1, "16b")):
        g = [x for x in c if x["mishear"] == m]
        law = [L.feeling(x["shared"], noise=x["noise"], stands_out=x["stands_out"], urge=E.U["urge"], breath=E.U["breath"]) for x in g]
        a = np.array([abs(x["sure"] - s) for x, (s, _) in zip(g, law)])
        mark(name, (a <= .06).sum() >= 21, f"{'misheard words counted in' if m else 'nothing misheard'}: within 0.06 of the law in {(a <= .06).sum()} of {len(g)}, off by {f(np.nanmean(a), 3)} on average")
        right = [(x["believed"] >= .9) if v <= .75 * x["alike"] else (x["believed"] <= .1) for x, (_, v) in zip(g, law) if v <= .75 * x["alike"] or v >= 1.3 * x["alike"]]
        mark(name.replace("a", "c").replace("b", "d"), len(right) - sum(right) <= 1, f"{'misheard words counted in' if m else 'nothing misheard'}: believed or not as the law says in {sum(right)} of {len(right)}")
        out[m] = (g, law)
    return out


def W17():
    r = E.load("W17")
    a, u = {k: col(v, "across").mean(0) for k, v in r.items()}, {k: col(v, "understood").mean(0) for k, v in r.items()}       # [period of 20,000 moments, (water, fruit, flower)]; the ferry begins with period 5
    mark("17a", a["late"][9, :2].max() <= .15 and a["first_day"][4, :2].min() >= .6, f"100,000 moments after a late ferry has begun, the same word for water, fruit across the river: {f(a['late'][9])}; after 100,000 moments with a ferry from the first day: {f(a['first_day'][4])}")
    mark("17b", a["late"][29, :2].min() >= .8, f"500,000 moments after a late ferry has begun: {f(a['late'][29])}")
    mark("17c", u["late"][10:15, :2].mean(0).min() >= .7 and a["late"][10:15, :2].mean() < .5, f"in between, told of water, fruit they understand {f(u['late'][10:15].mean(0))}, with {f(a['late'][10:15].mean(0))} of the pairs across saying the same")
    s = [a[k][10:15].mean() for k in ("late_short_memory", "late", "late_long_memory")]
    mark("17d", s[0] > s[1] > s[2], f"the same word across, 100,000 to 200,000 moments after a late ferry has begun, with a memory of 30, 300 and 1,000 hearings: {f(s)}")
    return a, u


# --- looking and calling left to the hands ----------------------------------------------------------------------------------------------------
NEEDS, NEAR_ONE, NOTHING = (0, 1), 2, 3                            # the numbers that a word is asked about: the others' thirst, their hunger, another body near, a number that means nothing


def lead(rows, which="own"):
    """ln of the lead, for each village, the mean over "water" and "fruit": of their own need, of the other need, of the nearness of another, or of a number that means nothing."""
    a = col(rows, "lead")
    j = {"own": (0, 1), "other": (1, 0), "near": (NEAR_ONE,) * 2, "nothing": (NOTHING,) * 2}[which]
    return (a[:, 0, j[0]] + a[:, 1, j[1]]) / 2


def times(rows, which="own"):
    return float(np.exp(lead(rows, which).mean()))


def chances(rows):
    """The chance that a useful word is said if needed, and if not: means over the villages, water and fruit together."""
    a = col(rows, "led").mean(0)
    return (a[0, 0, 0] + a[1, 1, 0]) / 2, (a[0, 0, 1] + a[1, 1, 1]) / 2


def of(rows, key):
    return col(rows, key).mean(0)


def W18():
    r = E.load("W18")
    first, last, D = ({k: of(v, q) for k, v in r.items()} for q in ("first", "last", "discomfort"))
    h = "by_the_hands"
    mark("18a", abs(last[h] - first[h]) <= .03 and abs(last[h] - last["relief_at_random"]) <= .03, f"turns to a near voice in {f(first[h], 3)} of its choices at first, {f(last[h], 3)} at last; with relief at random {f(last['relief_at_random'], 3)}")
    mark("18b", last["answers"] <= .75 * last[h], f"with the teacher of answers in {f(last['answers'], 3)}")
    same, bel = col(r[h], "agree")[:, -40:, :2].mean((0, 1)), of(r[h], "believed")[:2]
    mark("18c", same.min() >= .95 and bel.min() >= .95, f"same word for water, fruit: {f(same)}; believed by {f(bel)}")
    t, n = ({k: np.nanmean(col(r[k], q)) for k in (h, "by_itself")} for q in ("common", "lessons"))
    late = t[h] / t["by_itself"]
    mark("18d", 1.3 <= late <= 5 and n[h] < n["by_itself"], f"the words are common after {f(t[h], 0)} moments and {f(n[h], 0)} lessons, where eyes turn by themselves after {f(t['by_itself'], 0)} and {f(n['by_itself'], 0)}")
    mark("18e", D[h] <= 1.1 * D["by_itself"], f"discomfort {f(D[h], 3)}, where eyes turn by themselves {f(D['by_itself'], 3)}")
    same, bel = col(r["noting_nothing"], "agree")[:, -40:, :2].mean((0, 1)), of(r["noting_nothing"], "believed")[:2]
    mark("18f", same.min() >= .9 and bel.max() <= .05 and abs(D["noting_nothing"] / D["reach_no_hands"] - 1) <= .1,
         f"if a look that finds nobody is written down: same word {f(same)}, believed by {f(bel)}, discomfort {f(D['noting_nothing'], 3)}; where words reach no hands {f(D['reach_no_hands'], 3)}")


def W19():
    r = E.load("W19")
    p, t, D = {k: chances(v) for k, v in r.items()}, {k: times(v) for k, v in r.items()}, {k: col(v, "discomfort") for k, v in r.items()}
    s = "share"
    mark("19a", p[s][0] >= .65 and p[s][1] <= .2 and t[s] >= 5, f"said with the chance {f(p[s][0])} if needed, {f(p[s][1])} if not; lead {f(t[s], 1)}")
    a, fl = times(r[s], "other"), np.exp(of(r[s], "lead")[2, :2])
    mark("19b", a <= 1.1 and .9 <= times(r[s], "nothing") <= 1.1 and of(r[s], "said")[2, 2] <= .2 and fl.max() <= 2 and fl.min() >= .5,
         f"lead of the other need {f(a)}, of a number that means nothing {f(times(r[s], 'nothing'))}; 'flower' is said in {f(of(r[s], 'said')[2, 2])}, led by thirst, hunger {f(fl)}")
    n = "nothing_shared"
    mark("19c", 1.3 <= t[n] <= 2.3 and p[n][0] <= .5, f"where nothing is shared: {f(p[n])}, lead {f(t[n])}")
    k = ("deaf", "chance_syllables", "reach_no_hands")
    mark("19d", max(t[q] for q in k) <= 1 and max(p[q][0] for q in k) <= .35, f"a share without effect (nobody hears; swapped syllables; words that reach no hands): lead {f([t[q] for q in k])}, chance if needed {f([p[q][0] for q in k])}")
    mark("19e", .8 <= t["relief_at_random"] <= 1.25, f"relief at random: lead {f(t['relief_at_random'])}")
    a = of(r["not_told_whose"], "said")
    mark("19f", (a[0, 0] + a[1, 1]) / 2 >= 1.4 * a[2, 2], f"not told whose need it is: water, fruit, flower are said in {f([a[0, 0], a[1, 1], a[2, 2]])} of the choices there")
    a = times(r["one_hand"], "other")
    mark("19g", t["one_hand"] <= 1.6 * a, f"one hand for all words: lead of its own need {f(t['one_hand'])}, of the other {f(a)}")
    q = "in_sight_only"
    near = {x: of(r[x], "near") for x in (s, q)}
    mark("19h", p[q][0] <= .25 and near[q] <= .6 * near[s] and D[q].mean() >= 1.4 * D[s].mean(), f"sharing only what is in sight: chance if needed {f(p[q][0])}, near another for {f(near[q])} of the time ({f(near[s])}), discomfort {f(D[q].mean(), 3)} ({f(D[s].mean(), 3)})")
    mark("19i", t["usual_hands"] >= 1.7 and t["nothing_shared_usual_hands"] <= 1.4, f"usual hands: lead {f(t['usual_hands'])}, where nothing is shared {f(t['nothing_shared_usual_hands'])}")
    mark("19j", times(r[s], "near") >= 1, f"lead of the other's nearness {f(times(r[s], 'near'))}")
    d = D["deaf"] - D[s]
    mark("19k", (d > 0).sum() >= 25 and D["by_itself"].mean() <= D[s].mean(), f"discomfort {f(D[s].mean(), 3)}, deaf {f(D['deaf'].mean(), 3)}, lower in {(d > 0).sum()} of {len(d)}; with a voice that sounds by itself {f(D['by_itself'].mean(), 3)}")


def W20():
    r = E.load("W20")
    x = {s: lead(r[str(s)]).mean() for s in E.SHARES}
    law = dict(zip(E.SHARES, (.79, 1.14, 1.57, 2., 2.27, 2.31, 2.31, 2.31)))
    good = sum(abs(x[s] - law[s]) <= .3 for s in E.SHARES)
    mark("20a", good >= 7, f"ln of the lead at the shares {f(E.SHARES)}: {f(list(x.values()))}, the law {f(list(law.values()))}: within 0.3 in {good} of 8")
    out = {"pairs": (x, law)}
    for name, top, others in (("slow", 2., 1), ("eight", 7., 7)):
        g = {float(k): v for k, v in r[name].items()}
        spread, rel = of(g[0.], "spread"), col(g[0.], "reliefs").ravel()
        a = {s: lead(v).mean() for s, v in g.items()}
        way = {s: (a[s] - a[0.]) / (a[top] - a[0.]) for s in g if 0 < s < top}
        said = {s: L.part_felt(s, rel, spread, others) / L.part_felt(top, rel, spread, others) for s in way}
        good = sum(abs(way[s] - said[s]) <= (.2 if name == "slow" else .25) for s in way)
        out[name] = (way, said, a, spread, np.nanmean(rel))
        text = f"part of the way at the shares {f(list(way))}: {f(list(way.values()))}, the law {f(list(said.values()))} (reliefs {f(np.nanmean(rel))}, usual spread {f(spread, 3)}; lead {f(np.exp(a[0.]))} to {f(np.exp(a[top]))})"
        if name == "slow":
            mark("20b", good >= 3, "needs half as fast: " + text)
        else:
            mark("20c", good == 3, "eight bodies: " + text)
    p = [chances(r[k]) for k in ("-0.35", "-0.75", "-1.5")]
    mark("20d", all(a < b for a, b in p) and p[0][0] > p[1][0] > p[2][0] and p[1][0] <= .15, f"shares of -0.35, -0.75, -1.5: chance if needed {f([a for a, _ in p])}, if not {f([b for _, b in p])}")
    out["below"] = {k: chances(r[k]) for k in ("-0.1", "-0.35", "-0.75", "-1.5")}
    return out


def W21():
    p = {k: {int(t): chances(x)[0] for t, x in v.items()} for k, v in E.load("W21").items()}
    a, h, s = p["as_before"], p["nobody_hears"], p["nothing_shared"]
    mark("21a", h[420_000] <= .45 and h[800_000] <= .5 and min(a.values()) >= .65, f"chance if needed after 400, 402, 420, 500, 800 thousand moments: {f(list(a.values()))}; if nobody hears from 400 on {f(list(h.values()))}")
    mark("21b", s[402_000] >= .8 * s[400_000] and s[500_000] <= .6 * s[400_000], f"if nothing is shared from 400 on {f(list(s.values()))}")
    return p


def W22():
    t = {float(k): times(v) for k, v in E.load("W22").items()}
    mark("22a", t[0.] <= 1.3 and t[.15] <= 1.5, f"trace 0, 0.15: lead {f([t[0.], t[.15]])}")
    mark("22b", 1.5 <= t[.45] <= 4.5 and min(t[.7], t[.85]) >= 4, f"trace 0.45, 0.7, 0.85: lead {f([t[.45], t[.7], t[.85]])}")
    return t


def W23():
    r = E.load("W23")
    idle = [of(r[k], "said")[2, 2] for k in ("0.01", "0.03", "0.07")]
    mark("23a", all(a <= b for a, b in zip(idle, (.14, .08, .04))), f"'flower' at a flower, for a price of 0.01, 0.03, 0.07: {f(idle)}; without a price {f(of(r['0.0'], 'said')[2, 2])}")
    a = of(r["0.07"], "led")
    mark("23b", a[1, 1, 0] <= .25 and a[0, 0, 0] >= .4, f"at 0.07 'fruit' if needed {f(a[1, 1, 0])}, 'water' {f(a[0, 0, 0])}")


def W24():
    r = E.load("W24")
    D, p, t = {k: of(v, "discomfort") for k, v in r.items() if k != "eight"}, {k: chances(v) for k, v in r.items() if k != "eight"}, {k: times(v) for k, v in r.items() if k != "eight"}
    mark("24a", p["share"][0] >= .5 and t["share"] >= 5, f"four who share: {f(p['share'])}, lead {f(t['share'], 1)}")
    a = [D["share"] / D["share_deaf"], D["nothing_shared"] / D["nothing_shared_deaf"], D["nothing_shared_by_itself"] / D["nothing_shared_by_itself_deaf"]]
    mark("24b", a[0] <= .6 and abs(a[1] - 1) <= .2 and a[2] <= .6, f"discomfort against the deaf: sharing {f(D['share'], 3)} of {f(D['share_deaf'], 3)}, sharing nothing {f(D['nothing_shared'], 3)} of {f(D['nothing_shared_deaf'], 3)}, sharing nothing with voices that sound by themselves {f(D['nothing_shared_by_itself'], 3)} of {f(D['nothing_shared_by_itself_deaf'], 3)}")
    a, b = of(r["nothing_shared"], "call"), of(r["share"], "call")
    mark("24c", a >= 1.3 * b, f"words are {f(a)} of the acts of those who share nothing, {f(b)} of those who share")
    k = "share_newcomers"
    mark("24d", of(r[k], "same")[:2].min() >= .9 and p[k][0] >= .35 and t[k] >= 3, f"with newcomers: same word {f(of(r[k], 'same')[:2])}, chance {f(p[k])}, lead {f(t[k], 1)}")
    return D, p, t


def W25():
    r = E.load("W25")
    w = np.array([[of(v, "same")[:2].min(), of(v, "believed")[:2].min()] for v in r.values()])
    with_it = np.array(["share 1" in k for k in r])
    mark("25a", w[with_it, 0].min() >= .95 and w[with_it, 1].min() >= .9 and w[~with_it].min() >= .8, "; ".join(f"{k}: same word {f(a)}, believed {f(b)}" for k, (a, b) in zip(r, w)))
    t = {k: times(v) for k, v in r.items()}
    mark("25b", t["four, share 1"] >= 3.5 and t["two, share 1"] >= 7 and max(t["four, share 0"], t["two, share 0"]) <= 2.3, "lead: " + "; ".join(f"{k}: {f(v, 1)}" for k, v in t.items()))
    return t, {k: chances(v) for k, v in r.items()}


def W26():
    same = {k: of(v, "same")[:2].max() for k, v in E.load("W26").items()}
    mark("26a", max(v for k, v in same.items() if "first" in k) <= .1, "same word at the end: " + "; ".join(f"{k}: {f(v)}" for k, v in same.items() if "first" in k))
    mark("26b", max(v for k, v in same.items() if "freed" in k) <= .1, "same word at the end: " + "; ".join(f"{k}: {f(v)}" for k, v in same.items() if "freed" in k))


def W27():
    r = {int(k): v for k, v in E.load("W27").items()}
    rows = {t: (of(v, "same")[:2].mean(), of(v, "believed")[:2].mean(), times(v)) for t, v in r.items()}
    first = [next((t for t in rows if rows[t][j] >= least), np.inf) for j, least in enumerate((.8, .8, 3.))]
    mark("27", first[0] <= first[1] < first[2] < np.inf, "after 10, 20, 40, 80, 160, 320, 640 thousand moments the same word " + f([v[0] for v in rows.values()]) + ", believed " + f([v[1] for v in rows.values()]) + ", lead " + f([v[2] for v in rows.values()], 1))
    return rows


def W28():
    r = E.load("W28")
    D = {n: {k: np.median(col(v, "discomfort")) for k, v in x.items()} for n, x in r.items()}          # the middle village: now and then one breaks down
    p, t = {n: chances(x["share"]) for n, x in r.items()}, {n: times(x["share"]) for n, x in r.items()}
    small = ("two", "four")
    mark("28a", p["two"][0] >= .6 and p["four"][0] >= .5 and min(t[n] for n in small) >= 5, "words that take their time, two and four who share: " + "; ".join(f"{f(p[n])}, lead {f(t[n], 1)}" for n in small))
    a = [of(r[n]["share"], "said")[2, 2] for n in small]
    mark("28b", max(a) <= .12, f"'flower' at a flower in {f(a)}")
    a, b = [D[n]["share"] / D[n]["share_deaf"] for n in small], [D[n]["share"] / D[n]["share_by_itself"] for n in small]
    mark("28c", max(a) <= .6 and max(b) <= 1.15, "discomfort of the middle village of those who share, deaf, and with voices that sound by themselves: " + "; ".join(f"{f(D[n]['share'], 3)}, {f(D[n]['share_deaf'], 3)}, {f(D[n]['share_by_itself'], 3)}" for n in small))
    a, b = [D[n]["nothing_shared"] / D[n]["share"] for n in small], [D[n]["nothing_shared"] / D[n]["nothing_shared_deaf"] for n in small]
    mark("28d", min(a) >= 1.25 and max(b) <= .75, "of those who share nothing, and deaf: " + "; ".join(f"{f(D[n]['nothing_shared'], 3)}, {f(D[n]['nothing_shared_deaf'], 3)}" for n in small))
    d = D["eight"]
    mark("28e", t["eight"] >= 3 and d["share"] <= .6 * d["share_deaf"] and d["nothing_shared"] >= 1.15 * d["share"],
         f"eight: {f(p['eight'])}, lead {f(t['eight'], 1)}; discomfort sharing {f(d['share'], 3)}, deaf {f(d['share_deaf'], 3)}, by itself {f(d['share_by_itself'], 3)}; sharing nothing {f(d['nothing_shared'], 3)}, deaf {f(d['nothing_shared_deaf'], 3)}")
    return D, p, t


def around_the_drink(rows, bins=slice(None)):
    """[pair, word][5 moments at a time, from 60 before the other's drink to 60 after]: how often it is said."""
    a = np.array(rows, float)[:, :, bins]
    return a[..., 0] / np.where(a[..., 1] > 0, a[..., 1], np.nan)


def W29():
    r = {k: around_the_drink(v) for k, v in E.load("W29").items()}
    before, after = ({k: np.nanmedian(np.nanmean(v[:, :, s], 2), 0) for k, v in r.items()} for s in (slice(9, 12), slice(13, 16)))       # the middle pair, in the 15 moments before, and from 5 to 20 moments after
    s, n = "share", "nothing_shared"
    mark("29a", before[s][:2].min() >= .75 and after[s][:2].max() <= .35, f"'water', 'fruit' in the 15 moments before the other drinks, eats: {f(before[s][:2])}; from 5 to 20 moments after: {f(after[s][:2])}")
    mark("29b", abs(before[s][2] - after[s][2]) <= .2, f"'flower' before and after the other's drink: {f([before[s][2], after[s][2]])}")
    mark("29c", before[n][:2].max() <= .65, f"where nothing is shared: before {f(before[n][:2])}, after {f(after[n][:2])}")
    return r


def W30():
    r, out, good, text = E.load("W30"), {}, 0, []
    for ache, g in r.items():
        g = {float(k): v for k, v in g.items()}
        spread, rel = of(g[0.], "spread"), col(g[0.], "reliefs").ravel()
        a = {s: lead(v).mean() for s, v in g.items()}
        way = {s: (a[s] - a[0.]) / (a[3.] - a[0.]) for s in g if 0 < s < 3}
        said = {s: L.part_felt(s, rel, spread) / L.part_felt(3., rel, spread) for s in way}
        good += sum(abs(way[s] - said[s]) <= .2 for s in way)
        out[ache] = way, said, a, spread, np.nanmean(rel)
        text.append(f"ache {ache} (a relief is {f(np.nanmean(rel) / spread, 1)} spreads): part of the way at the shares {f(list(way))}: {f(list(way.values()))}, the law {f(list(said.values()))}")
    mark("30a", good >= 6, "; ".join(text) + f": within 0.2 in {good} of 8")
    mark("30b", out["0.5"][0][.2] <= .45, f"with the larger ache a share of a fifth goes {f(out['0.5'][0][.2])} of the way")
    top = [np.exp(v[2][3.]) for v in out.values()]
    mark("30c", min(top) >= 5, f"lead at a share of 3: {f(top, 1)}; where nothing is shared {f([np.exp(v[2][0.]) for v in out.values()], 1)}")
    return out


def W31():
    r = E.load("W31")
    g = {k: {n: np.nanmean([np.array(x[n], float) for x in v], 0) for n in ("asks", "told", "says", "same")} for k, v in r.items()}
    a, D = g["faces_and_words"], {k: float(col(v, "discomfort").mean()) for k, v in r.items()}
    mark("31a", a["same"][2:].min() >= .5, f"both have the same word for thirst, for hunger: {f(a['same'][2:])}")
    mark("31b", a["asks"][0] <= 1.15 * g["deaf"]["asks"][0], f"in need, alone, and knowing of no place, it says so in {f(a['asks'][0], 3)} of the choices, a deaf one in {f(g['deaf']['asks'][0], 3)}")
    mark("31c", abs(a["told"][0] - a["told"][1]) <= .02, f"told of a place within 20 moments, if it had said so {f(a['told'][0], 3)}, if not {f(a['told'][1], 3)}")
    mark("31d", .85 <= a["says"][0] / a["says"][1] <= 1.15, f"at the place, the other's need heard: its word in {f(a['says'][0], 3)}; not heard: {f(a['says'][1], 3)}")
    mark("31e", D["faces_and_words"] >= .97 * D["needs_unsaid"], f"discomfort {f(D['faces_and_words'], 3)}, with words for needs unsaid {f(D['needs_unsaid'], 3)}, if all is known {f(D['all_is_known'], 3)}, deaf {f(D['deaf'], 3)}")
    return g, D


def well(rows):
    """The part of the pairs that live well at the end: thirst and hunger are below 0.35 on average."""
    return float((col(rows, "need") < .35).mean())


def W32():
    r = E.load("W32")
    w, b = {k: well(v) for k, v in r.items()}, {k: float(col(v, "before").mean()) for k, v in r.items()}
    p, g = {k: np.nanmean([np.array(x["at_place"], float) for x in v], 0) for k, v in r.items()}, {k: np.nanmean([np.array(x["goes"], float) for x in v], 0) for k, v in r.items()}
    mark("32a", max(b["strangers"], b["deaf"]) <= .25, f"need before the wells are heavy: hearing {f(b['strangers'])}, deaf {f(b['deaf'])}")
    mark("32b", w["strangers"] >= .8 and w["deaf"] <= .1, f"live well afterwards: hearing {f(w['strangers'])}, deaf {f(w['deaf'])}")
    mark("32c", w["sharing"] >= .6, f"live well afterwards, of those who share: {f(w['sharing'])}")
    mark("32d", g["strangers"][0] >= 1.25 * g["light"][0], f"needs little and is called: goes in {f(g['strangers'][0])}, where wells are light in {f(g['light'][0])}")
    mark("32e", p["strangers"][1, 0] >= .2 and p["strangers"][1, 0] <= 1.25 * p["strangers"][0, 0], f"at the place and alone, says its word: in need {f(p['strangers'][1, 0])}, needing little {f(p['strangers'][0, 0])}")
    return w, b, p, g


def price_table(life):
    """{price: (chance of a word at each tenth of thirst, what the law makes of the lives without a price)}, and the choices behind them."""
    free = life["0.0"]
    n = np.sum([x["words"] for x in free], 0)
    chance, thirst = n[:, 0] / n[:, 1], np.nansum([np.array(x["thirst"], float) * np.array(x["words"])[:, 1] for x in free], 0) / n[:, 1]
    spread, out = float(col(free, "spread").mean()), {}
    for p, rows in life.items():
        m = np.sum([x["words"] for x in rows], 0)
        out[float(p)] = m[:, 0] / np.maximum(m[:, 1], 1), chance if float(p) == 0 else None, m[:, 1]
    return out, chance, thirst, spread


def W33():
    r, temp = E.load("W33"), dict(slow=.25, softer_hands=.5, quick=.25, rough=.25)
    T, off, text = {}, [], []
    for name, life in r.items():
        out, chance, thirst, spread = price_table(life)
        T[name] = {p: (v[0], L.priced(chance, p, thirst, spread, temp[name]), v[2]) for p, v in out.items()}, spread, chance, thirst
        for p in E.PRICES:
            d = np.abs(T[name][0][p][0] - T[name][0][p][1])[:6]
            off += list(d)
            text.append(f"{name} {p}: {f(T[name][0][p][0][:6])}, the law {f(T[name][0][p][1][:6])}")
    off = np.array(off)
    mark("33a", off.mean() <= .05 and (off <= .08).mean() >= .85, f"off by {f(off.mean(), 3)} on average, within 0.08 in {int((off <= .08).sum())} of {len(off)}: " + "; ".join(text))
    odds = lambda q: np.log(q / (1 - q))
    slow, _, free, _ = T["slow"]
    fall = {p: (odds(free[0]) - odds(slow[p][0][0]), np.mean(odds(free[4:6]) - odds(slow[p][0][4:6]))) for p in (.008, .015)}
    mark("33b", all(b >= 4 * a for a, b in fall.values()), "ln of the odds of a word falls by, at a thirst below 0.1 and from 0.4 to 0.6: " + "; ".join(f"price {p}: {f(v)}" for p, v in fall.items()))
    left = {k: float(np.mean(T[k][0][.008][0][3:6] / T[k][2][3:6])) for k in ("slow", "rough")}
    mark("33c", left["rough"] >= 1.5 * left["slow"], f"left of the words at a thirst from 0.3 to 0.6 and a price of 0.008: in a calm life {f(left['slow'])}, in a rough one {f(left['rough'])} (usual spread {f([T[k][1] for k in left], 3)})")
    top = {k: (T[k][0][.015][0][9], T[k][0][.015][0][4:6].mean()) for k in ("slow", "softer_hands", "quick")}
    mark("33d", all(a >= 1.5 * b for a, b in top.values()), "at a price of 0.015, words at a thirst above 0.9 and from 0.4 to 0.6: " + "; ".join(f"{k}: {f(v)}" for k, v in top.items()))
    need = {p: float(col(v, "need").mean()) for p, v in r["slow"].items()}
    mark("33e", max(need.values()) <= 1.15 * need["0.0"], f"need in slow lives at the prices {f([float(p) for p in need], 3)}: {f(list(need.values()), 3)}")
    return T


def W34():
    r = E.load("W34")
    w, say = {k: well(v) for k, v in r.items()}, {k: float(np.nanmean([np.array(x["at_place"], float)[1, 0] for x in v])) for k, v in r.items()}
    once, later = [f"{p} at once" for p in (.004, .015, .04)], [f"{p} later" for p in (.004, .015, .04)]
    mark("34a", w["none"] >= .8 and w[once[0]] >= .6 and w[once[1]] <= .6 and w[once[2]] <= .2, f"live well at the end, without a price {f(w['none'])}; at 0.004, 0.015, 0.04 at once {f([w[k] for k in once])}")
    mark("34b", min(w[k] for k in later) >= .9, f"the same water taken from the next drink: {f([w[k] for k in later])}")
    mark("34c", say[once[1]] <= .5 * say["none"] and say[later[1]] >= .8 * say["none"], f"in need, at the place and alone, says its word: without a price {f(say['none'])}, at 0.015 at once {f(say[once[1]])}, later {f(say[later[1]])}")
    return w, say


def W35():
    r = E.load("W35")
    g = {k: {n: np.nanmean([np.array(x[n], float) for x in v], 0) for n in ("asks", "told", "says", "other")} for k, v in r.items()}
    D = {k: float(col(v, "discomfort").mean()) for k, v in r.items()}
    times = {k: (lambda s: s[:, 0] / s[:, 1])(np.array([x["says"] for x in v], float)) for k, v in r.items()}
    t = times["usual"][~np.isnan(times["usual"])]
    mark("35a", g["usual"]["says"][0] >= 1.35 * g["usual"]["says"][1] and (t > 1).mean() >= .9, f"at the place, says its word: the other's need heard {f(g['usual']['says'][0], 3)}, not heard {f(g['usual']['says'][1], 3)}; more often if heard in {(t > 1).sum()} of {len(t)} pairs")
    n = g["nothing_shared"]["says"]
    mark("35b", n[0] <= 1.25 * n[1], f"the same where nothing is shared: {f(n[0], 3)} and {f(n[1], 3)}")
    a = {k: float(v["asks"][0]) for k, v in g.items()}
    mark("35c", a["usual"] <= 1.15 * a["deaf"] and a["telling_costs"] <= 1.15 * a["telling_costs_deaf"], f"in need, alone, and knowing of no place, asks in {f(a['usual'], 3)}, a deaf one in {f(a['deaf'], 3)}; where telling costs something in {f(a['telling_costs'], 3)}, a deaf one there in {f(a['telling_costs_deaf'], 3)}")
    o = g["usual"]["other"]
    mark("35d", o[0] >= 1.5 * o[1], f"the other's need of it, at these moments: if it had asked {f(o[0])}, if not {f(o[1])}")
    mark("35e", a["granted"] >= 1.5 * a["usual"], f"if the world grants one ask in ten, asks in {f(a['granted'], 3)}")
    mark("35f", D["usual"] >= .97 * D["needs_unsaid"], f"discomfort {f(D['usual'], 3)}, with words for needs unsaid {f(D['needs_unsaid'], 3)}")
    return g, D, times


def W36():
    r = E.load("W36")
    w = {k: np.array([x["would"] for x in v], float) for k, v in r.items()}
    m, times = {k: np.nanmean(v, 0) for k, v in w.items()}, {k: (v[:, 0] / v[:, 1])[~np.isnan(v[:, 0])] for k, v in w.items()}
    say = lambda k: f"{f(m[k][0], 3)} in need, {f(m[k][1], 3)} not"
    mark("36a", m["strangers"][0] >= 2 * m["strangers"][1] and (times["strangers"] > 1).mean() >= .85, f"strangers would say the word: {say('strangers')}; more often in need in {(times['strangers'] > 1).sum()} of {len(times['strangers'])} pairs")
    mark("36b", m["care"][0] >= 5 * m["care"][1], f"who share and see the face: {say('care')}")
    mark("36c", m["deaf"][0] <= m["deaf"][1], f"the deaf: {say('deaf')}")
    g = {k: float(np.nanmean([np.array(x["goes"], float)[0] for x in v])) for k, v in r.items()}
    mark("36d", g["care"] >= 1.15 * g["strangers"], f"needs little and is called: goes in {f(g['care'])} if it shares and sees the face, a stranger in {f(g['strangers'])}, where wells are light in {f(g['light'])}")
    return m, times, g, {k: well(v) for k, v in r.items()}


def W37():
    r = E.load("W37")
    w, m = {k: well(v) for k, v in r.items()}, {k: np.nanmean(np.array([x["would"] for x in v], float), 0) for k, v in r.items()}
    n = {k: np.sum([x["words"] for x in v], 0) for k, v in r.items()}
    all_words = {k: float(v[:, 0].sum() / v[:, 1].sum()) for k, v in n.items()}
    mark("37a", w["none"] >= .8 and w["later"] >= w["none"] - .1, f"live well at the end, without a price {f(w['none'])}, with one that is paid later {f(w['later'])}")
    mark("37b", w["taken"] <= .7 and w["felt"] <= .75, f"if the water is taken and the hands do not feel it {f(w['taken'])}; if it is only felt {f(w['felt'])}")
    mark("37c", w["both"] <= min(w["taken"], w["felt"]) + .1, f"if it is taken and felt {f(w['both'])}")
    mark("37d", m["felt"][0] <= .5 * m["none"][0] and m["taken"][0] >= .6 * m["none"][0], f"would call if it were in need: without a price {f(m['none'][0], 3)}, price only taken {f(m['taken'][0], 3)}, only felt {f(m['felt'][0], 3)}")
    mark("37e", all_words["effort_12"] < all_words["felt"] and w["effort_12"] > w["felt"], f"a larger effort: words in {f(all_words['effort_12'], 3)} of all choices, and {f(w['effort_12'])} live well; the price that is only felt: {f(all_words['felt'], 3)} and {f(w['felt'])}")
    return w, m, all_words, n


def W38():
    r = E.load("W38")
    out, chance, thirst, spread = price_table(r)
    law = {q: L.with_effort(chance, q, spread, .25) for q in E.EFFORTS}
    off = np.abs(np.array([out[q][0][:6] - law[q][:6] for q in E.EFFORTS])).ravel()
    mark("38a", off.mean() <= .05 and (off <= .08).mean() >= .85, f"off by {f(off.mean(), 3)} on average, within 0.08 in {int((off <= .08).sum())} of {len(off)}: " + "; ".join(f"effort {q}: {f(out[q][0][:6])}, the law {f(law[q][:6])}" for q in E.EFFORTS))
    odds = lambda q: np.log(q / (1 - q))
    fall = {q: (float(odds(chance[0]) - odds(out[q][0][0])), float(np.mean(odds(chance[4:6]) - odds(out[q][0][4:6])))) for q in (.005, .01)}
    mark("38b", all(2 / 3 <= b / a <= 1.5 for a, b in fall.values()), "ln of the odds of a word falls by, at a thirst below 0.1 and from 0.4 to 0.6: " + "; ".join(f"effort {q}: {f(v)}" for q, v in fall.items()))
    return out, law, chance, thirst, spread


def fall(out, chance, q, top=6):
    """How far the logarithm of the odds of a word has fallen at a price, for each tenth of thirst below `top` tenths."""
    odds = lambda p: np.log(p / (1 - p))
    return odds(chance[:top]) - odds(np.maximum(out[q][0][:top], 1e-4))


def W39():
    r = E.load("W39")
    out, chance, thirst, spread = price_table(r["effort"])
    times = {q: float(fall(out, chance, q).mean() / (q / (spread * .25))) for q in (.005, .01)}
    old = price_table(E.load("W38"))
    before = {q: float(fall(old[0], old[1], q).mean() / (q / (old[3] * .25))) for q in (.005, .01)}
    mark("39a", all(.8 <= t <= 1.4 for t in times.values()), f"slow hands: the logarithm of the odds falls {f(list(times.values()))} times as far as the law says, at the efforts 0.005 and 0.01; the usual hands of W38 {f(list(before.values()))} times")
    out, chance, thirst, spread = price_table(r["water"])
    law = {p: L.priced(chance, p, thirst, spread, .25) for p in (.008, .015)}
    off = np.abs(np.array([out[p][0][:6] - law[p][:6] for p in law])).ravel()
    mark("39b", off.mean() <= .05 and (off <= .08).mean() >= .85, f"slow hands, a price in water: off by {f(off.mean(), 3)} on average, within 0.08 in {int((off <= .08).sum())} of {len(off)}: " + "; ".join(f"price {p}: {f(out[p][0][:6])}, the law {f(law[p][:6])}" for p in law))
    return times, before, out, law


def W40():
    r = E.load("W40")
    out, chance, thirst, spread = price_table(r["effort"])
    times = {q: float(fall(out, chance, q).mean() / (q / (spread * .25))) for q in (.005, .01)}
    mark("40a", all(.85 <= t <= 1.15 for t in times.values()), f"no memory for earlier acts: the logarithm of the odds falls {f(list(times.values()))} times as far as the law says, at the efforts 0.005 and 0.01")
    out, chance, thirst, spread = price_table(r["water"])
    law = {p: L.priced(chance, p, thirst, spread, .25) for p in (.008, .015)}
    off = np.abs(np.array([out[p][0][:6] - law[p][:6] for p in law])).ravel()
    mark("40b", off.mean() <= .05 and (off <= .08).mean() >= .85, f"no memory for earlier acts, a price in water: off by {f(off.mean(), 3)} on average, within 0.08 in {int((off <= .08).sum())} of {len(off)}: " + "; ".join(f"price {p}: {f(out[p][0][:6])}, the law {f(law[p][:6])}" for p in law))
    return times, out, law


def W41():
    r = E.load("W41")
    w, n = {k: well(v) for k, v in r.items()}, {k: np.sum([x["words"] for x in v], 0)[:6] for k, v in r.items()}
    talk = {k: float(v[:, 0].sum() / v[:, 1].sum()) for k, v in n.items()}
    mark("41a", abs(talk["felt"] - talk["effort_6"]) <= .05, f"words at a thirst below 0.6: {f(talk['felt'], 3)} of the choices if the price is only felt, {f(talk['effort_6'], 3)} with the effort")
    mark("41b", w["effort_6"] >= w["felt"] + .2, f"live well at the end: {f(w['felt'])} if the price is only felt, {f(w['effort_6'])} with the effort")
    return w, talk


ALL = (W1, W2, W3, W4, W5, W6, W7, W8, W9, W10, W11, W12, W13, W14, W15, W16, W17, W18, W19, W20, W21, W22, W23, W24, W25, W26, W27, W28, W29, W30, W31, W32, W33, W34, W35, W36, W37, W38, W39, W40, W41)
if __name__ == "__main__":
    for w in ALL:
        try:
            w()
        except FileNotFoundError:
            print(w.__name__, "has not been run")
    for name, ok, text in MARKS:
        print(f"{name:4s} {'met   ' if ok else 'MISSED'} {text}")
    print(sum(ok for _, ok, _ in MARKS), "of", len(MARKS), "marks met")
    if "write" in sys.argv[1:]:
        table = "\n".join(["| Mark | | What came out |", "|---|---|---|"] + [f"| {n} | {'met' if ok else '**missed**'} | {t[0].upper() + t[1:]} |" for n, ok, t in MARKS])
        page = E.V.HERE / "RESULTS.md"
        page.write_text(re.sub(r"(<!-- marks -->).*(<!-- end -->)", lambda m: f"{m[1]}\n{table}\n{m[2]}", page.read_text(), flags=re.S))
        (E.OUT / "marks.json").write_text(json.dumps([dict(mark=n, met=ok, found=t) for n, ok, t in MARKS], indent=1))
