"""What is asked of a village's life: small numbers for each life, so that many lives can be compared."""
import numpy as np

import village as V


def second_half(x):
    return slice(x.params["periods"] // 2, None)


def summary(x):
    """How they live, and what their words are worth, in the second half of a life."""
    d, h, s = x.params, second_half(x), x.stats
    m, c = s["moments"][:, h].sum(), V.columns(d)

    def per(name, k=None):
        return (s[name][:, h] if k is None else s[name][:, h, k]).sum() / m
    told, n = V.understood(x, last=d["periods"] - d["periods"] // 2)
    go = s["told_go"][:, h].sum((0, 1))
    return dict(thirst=per("need", 0), hunger=per("need", 1), discomfort=per("discomfort"), thirst_presses=per("pressing", 0), hunger_presses=per("pressing", 1),
                free=per("free_"), near=per("near_other"), drinks=1000 * per("takes", 0), meals=1000 * per("takes", 1),
                agree=V.agree(x)[:, c], sure=x.words["sure"][:, -1].mean(0)[c], understood=np.array([told[i, i] for i in c]), other=np.array([told[i, :-1].sum() - told[i, i] for i in c]), hearings=n[c],
                goes=1000 * go[:d["kinds"]] / m, found=(s["told_found"][:, h].sum((0, 1)) / np.maximum(go, 1))[:d["kinds"]],
                voices=1000 * s["voiced"][:, h].sum((0, 1))[c] / m, babble=1000 * s["babbled"][:, h].sum((0, 1))[c] / m)


def stack(lives):
    """A list of summaries as one array for each number: [life, ...]."""
    return {k: np.array([x[k] for x in lives]) for k in lives[0]}


def ci(a, axis=0, draws=4000, seed=0):
    """Mean over lives and its 95% interval (lives resampled)."""
    a = np.asarray(a, float)
    pick = np.random.default_rng(seed).integers(a.shape[axis], size=(draws, a.shape[axis]))
    b = np.take(a, pick, axis=axis).mean(axis + 1)
    return a.mean(axis), *np.percentile(b, [2.5, 97.5], axis=0)


def word(x, c):
    """The village's word for one column in the last quarter of a life: how many pairs of bodies share it, how surely it says it, how alike what went with it was (in the usual spread),
    what is usual, and for what part of the bodies the word is to be trusted."""
    d, q = x.params, max(1, x.params["periods"] // 4)
    w = x.words[:, -q:]
    has = w["name"][:, :, c] >= 0
    return dict(agree=V.agree(x)[-q:, c].mean(), has=has.mean(), sure=w["sure"][:, :, c][has].mean() if has.any() else np.nan, spread=w["spread"][:, :, c][has].mean() if has.any() else np.nan,
                usual=w["usual"][:, :, c].mean(), believed=(has & (w["spread"][:, :, c] < d["alike"])).mean())


def secret_word(x):
    return word(x, V.SECRET)


def mood_word(x):
    """The word for the mood, and how much of what is written under it was said of something else: other words that were misheard as this one fall on every syllable alike."""
    c, h, s = 2 * x.params["kinds"], second_half(x), x.stats
    own, all_, wrong = s["lessons"][:, h, c].sum(), s["lessons"][:, h].sum(), s["misheard"][:, h].sum()
    stray, right = wrong * (1 - own / all_) / (x.params["syllables"] - 1), own * (1 - wrong / all_)
    return dict(word(x, c), noise=stray / (stray + right), misheard=wrong / all_)


def common(x, c):
    """[period]: the syllable that most bodies have for a column, and what part of the bodies has it."""
    n = x.words["name"][:, :, c]
    out = []
    for q in range(n.shape[1]):
        v = n[:, q][n[:, q] >= 0]
        u = np.bincount(v).argmax() if len(v) else -1
        out.append((u, (n[:, q] == u).mean() if u >= 0 else 0.))
    return np.array(out)


def handed_on(x):
    """A word in a village whose bodies come and go: what part of them has it, how often it is still the same one a period later, and how many lessons in it a body gets in a moment."""
    d, h = x.params, second_half(x)
    out = {}
    for name, c in (("water", V.WATER), ("fruit", V.FRUIT), ("flower", V.FLOWER)):
        w = common(x, c)
        out[f"{name} has"] = w[h, 1].mean()
        out[f"{name} stays"] = ((w[h][1:, 0] == w[h][:-1, 0]) & (w[h][1:, 0] >= 0)).mean()
        out[f"{name} first is last"] = float(w[h][0, 0] == w[-1, 0] and w[-1, 0] >= 0)
        out[f"{name} lessons"] = x.stats["lessons"][:, h, c].sum() / x.stats["moments"][:, h].sum()
    born = x.words["born"][:, -1]
    out["generations"] = (d["moments"] / 2) / max(1, d["newcomers"] * d["bodies"]) if d["newcomers"] else 0
    out["age"] = (d["moments"] - born).mean()
    out["discomfort"] = x.stats["discomfort"][:, h].sum() / x.stats["moments"][:, h].sum()
    return out


def first_ways(x, per=(0, 5, 10, 20, 40, 80, 160, 320)):
    """Bodies whose hands were skilled before anybody could hear. What do they do when they are first told of what they need and do not see it? For every body and both needs: the share of
    choices for the told place, by how many such occasions it has had before; beside it the share of choices for a place in sight, for comparison."""
    d, c = x.params, x.choices
    out = np.zeros((len(per), 4))                                   # told: chosen, asked; in sight: chosen, asked
    for i in range(d["bodies"]):
        for k in (V.WATER, V.FRUIT):
            m = c[(c["who"] == i) & (c["t"] >= d["ears_from"]) & (c["x"][:, 5 * k] > .5) & ((c["open"] >> (V.TOWARD + k) & 1) > 0)]
            told = (m["told"] >> k & 1) > 0
            for j, sel in ((0, told), (2, ~told)):
                a = (m["act"][sel] == V.TOWARD + k).astype(float)
                b = np.searchsorted(per, np.arange(len(a)), side="right") - 1
                out[:, j] += np.bincount(b, a, len(per))
                out[:, j + 1] += np.bincount(b, minlength=len(per))
    return dict(ways=out)


def hearings(d, seed, every=1):
    """Who hears a voice at a spring, how loud, and does it see the water itself? Asked of a village in which words do not reach the hands. Returns [hearing, (loudness, sees)]."""
    d = {**d, "seed": seed, "mind_seed": seed + 5_000_000, "wake": -1}
    out, before = [], None
    for t, b, places, read in V.watch(d):
        if before is not None:
            for j in np.flatnonzero(b["saying"] >= 0):
                at = (places["kind"] == V.WATER) & (abs(places["x"] - before[0][j]) <= 1) & (abs(places["y"] - before[1][j]) <= 1)
                if not at.any():
                    continue
                for i in range(d["bodies"]):
                    if i != j:
                        far = np.hypot(before[0][i] - before[0][j], before[1][i] - before[1][j])
                        loud = np.exp(-far / d["damp"]) / max(1, far ** 2)
                        if loud >= d["faint"]:
                            w = places["kind"] == V.WATER
                            out.append((loud, (np.hypot(places["x"][w] - before[0][i], places["y"][w] - before[1][i]) <= d["eye"]).any()))
        before = b["x"].astype(int).copy(), b["y"].astype(int).copy()
    return np.array(out, float)


def getting_words(x, least=.75):
    """A village whose bodies come and go slowly, reported in many short periods. How long does a newcomer take until it has the word that the others have? For water, fruit and flower:
    the moments until it has it for the first time (as long as it lived, if it never did), whether it got it, and the part of the bodies that has the common word."""
    d, W = x.params, x.words
    step, P = d["moments"] / d["periods"], d["periods"]
    out = {}
    for name, c in (("water", V.WATER), ("fruit", V.FRUIT), ("flower", V.FLOWER)):
        n, ident = W["name"][:, :, c], W["id"]
        waits, got = [], []
        for i in range(d["bodies"]):
            for q0 in np.flatnonzero(np.diff(ident[i], prepend=-1) != 0):
                if q0 < P // 4 or W["born"][i, q0] == 0:
                    continue
                q1 = q0 + np.argmax(np.append(ident[i, q0:], -1) != ident[i, q0])          # until it goes
                others = np.delete(n, i, 0)[:, q0:q1]
                u = np.array([np.bincount(o[o >= 0]).argmax() if (o >= 0).any() else -2 for o in others.T])
                has = np.flatnonzero(n[i, q0:q1] == u)
                waits.append((has[0] + 1 if len(has) else q1 - q0) * step - step / 2)
                got.append(len(has) > 0)
        out[name] = (np.array(waits), np.array(got))
    return out


def overheard(d, seed, body=0, fade=20.):
    """What one body hears and feels: [moment, syllable], a trace of every syllable that reaches it (1 when it comes, then fading); [moment], its mood; and [moment], the same trace of
    all voices with which somebody else names a mood, whatever the syllable."""
    d = {**d, "seed": seed, "mind_seed": seed + 5_000_000}
    n, S, mood = d["moments"], d["syllables"], 2 * d["kinds"]
    X, F, M, trace, named, before = np.zeros((n, S), np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(S), 0., None
    for t, b, places, read in V.watch(d):
        trace *= np.exp(-1 / fade)
        named *= np.exp(-1 / fade)
        if before is not None:
            for j in np.flatnonzero(b["saying"] >= 0):
                if j != body:
                    far = np.hypot(before[0][body] - before[0][j], before[1][body] - before[1][j])
                    if np.exp(-far / d["damp"]) / max(1, far ** 2) >= d["faint"]:
                        trace[b["saying"][j]] = 1.
                        named = 1. if b["what"][j] == mood else named
        X[t], F[t], M[t] = trace, b["mood"][body], named
        before = b["x"].astype(int).copy(), b["y"].astype(int).copy()
    return X, F, M


def first_reader_hears(job):
    """The first reader (Olvaso as it was built, Studies/leading-and-knowing/src/reader.c) with nothing to sense but the voices of others. Does it come to read its own mood by them?
    It sleeps a third of the time, as it was made to: it is then that it makes room for new words.
    job: the village, its seed, and what it hears: "all" every syllable, each as a sense of its own; "word" only when somebody says the village's word for a mood; "elsewhere" the same from another village."""
    import sys
    sys.path.insert(0, str(V.HERE.parent / "Studies" / "leading-and-knowing"))
    from known import record_law, slow
    from readers import read_life
    d, seed, ear = job
    X, F, M = overheard(d, seed)
    n = len(F)
    if ear == "elsewhere":
        M = overheard(d, seed + 1_000_000)[2]
    other = np.clip(.5 + slow(n, d["mood_slow"], np.random.default_rng(seed + 77)) / 6, 0, 1)         # a mood of the same make that nobody shares
    awake = np.arange(n) % 600 < 400
    read, have = read_life(X if ear == "all" else M, np.stack([F, other], 1), awake)
    late = awake & (np.arange(n) >= n // 2)
    z, o = (F - F[late].mean()) / F[late].std(), (other - other[late].mean()) / other[late].std()
    high = late & (z > 1.5)
    return dict(shared=d["mood_shared"], seed=seed, ear=ear, words=have, read=read[late, 0].mean(), high=read[high, 0].mean(), told=(M[high] > np.exp(-3)).mean(),
                law=record_law(F, M + 1e-6 * np.arange(n) / n, awake, high), other=read[late, 1].mean(), other_high=read[late & (o > 1.5), 1].mean())


def speaking(x):
    """When speaking is an act that is chosen: how often it is chosen in each period, how it depends on need, and whether there is a language."""
    d, c = x.params, x.choices
    v = x.stats["voiced"].sum(2) / x.stats["moments"]
    out = dict(voices=1000 * v.mean(0), **{k: s for k, s in summary(x).items() if k in ("agree", "understood", "discomfort")})
    if len(c):
        ok = (c["open"] >> V.SPEAK & 1) > 0
        low, high = np.quantile(c["discomfort"][ok], [.25, .75])
        for name, m in (("calm", c["discomfort"] <= low), ("pressed", c["discomfort"] >= high)):
            out[f"speaks when {name}"] = (c["act"][ok & m] == V.SPEAK).mean()
    return out


def banks(x):
    """A river with half of the village on either side: how many pairs share the word for water within a bank and across it (by where they were settled; without a ferry nobody changes sides)."""
    n = x.words["name"][:, -max(1, x.params["periods"] // 4):, :]
    B = len(n)
    i, j = np.triu_indices(B, 1)
    same = ((n[i] == n[j]) & (n[i] >= 0)).mean(1)
    home = (i < B // 2) == (j < B // 2)
    return dict(within=same[home][:, :3].mean(0), across=same[~home][:, :3].mean(0), discomfort=summary(x)["discomfort"])


def two_languages(x):
    """[period, (water, fruit, flower)]: how many pairs that were settled on different banks have the same word; and how often what is told of each and not seen is understood, whoever tells it."""
    n = x.words["name"][:, :, :3]
    B = len(n)
    i, j = np.triu_indices(B, 1)
    far = (i < B // 2) != (j < B // 2)
    t = x.told
    return dict(across=((n[i] == n[j]) & (n[i] >= 0))[far].mean(0), understood=np.array([[p[c, c] / max(1, p[c].sum()) for c in range(3)] for p in t]), discomfort=(x.stats["discomfort"].sum(0) / x.stats["moments"].sum(0)))


def when_common(x, least=1.):
    """[water, fruit, flower]: the first moment from which this part of the bodies has the same word (nan: never)."""
    out = []
    for c in (V.WATER, V.FRUIT, V.FLOWER):
        w = np.flatnonzero(common(x, c)[:, 1] >= least)
        out.append((w[0] + 1) * x.params["moments"] / x.params["periods"] if len(w) else np.nan)
    return np.array(out)


def company(x):
    """[column]: in the second half of a life, of the hearings that a body wrote down when somebody named this: how much of it the hearer had itself."""
    h = second_half(x)
    return x.stats["company"][:, h].sum((0, 1)) / np.maximum(x.stats["written"][:, h].sum((0, 1)), 1e-9)


def by_need(x):
    """What a body does that is told of a thing it does not see, by what it needs just then: [told of water, fruit, flower][thirsty, hungry, neither] = (it sets out there, asked). Needs in the body's own spreads:
    more than half a spread above its usual, against more than half a spread below."""
    c, k = x.choices, x.params["kinds"]
    out = np.zeros((3, 3, 2))
    thirst, hunger = c["x"][:, 0], c["x"][:, 5]
    states = (thirst > .5) & (hunger < -.5), (hunger > .5) & (thirst < -.5), (thirst < -.5) & (hunger < -.5)
    for a in (V.WATER, V.FRUIT, V.FLOWER):
        told = ((c["told"] >> a & 1) > 0) & ((c["open"] >> (V.TOWARD + a) & 1) > 0)
        for b, s in enumerate(states):
            out[a, b] = (c["act"][told & s] == V.TOWARD + a).sum(), (told & s).sum()
    return out


def whole(x):
    """The summary, when each word was common, and what is done by need."""
    return dict(summary(x), common=when_common(x), by_need=by_need(x), company=company(x))


def early_life(x, ages=(0, 2500, 5000, 10000, 20000, 40000, 80000, 160000)):
    """Newcomers whose hands know nothing: the discomfort in their first moments, by age, and the moments until each has the common word for water."""
    d, W, s = x.params, x.words, x.stats
    step = d["moments"] / d["periods"]
    t = (np.arange(d["periods"]) + .5) * step
    age = t[None] - W["born"]
    ok = (W["born"] > 0)
    D = s["discomfort"] / np.maximum(s["moments"], 1)
    b = np.digitize(age, ages) - 1
    return dict(early=np.array([D[ok & (b == i)].mean() if (ok & (b == i)).any() else np.nan for i in range(len(ages) - 1)]))


def secret_word_and_company(x):
    return dict(word(x, V.SECRET), company=company(x)[V.SECRET])


def words_and_company(x):
    """The words for water, fruit and flower, how much company they had, and how often they were believed by those who did not see the thing."""
    c = company(x)
    told, _ = V.understood(x)
    return {n: dict(word(x, k), company=c[k], understood=told[k, k]) for n, k in (("water", V.WATER), ("fruit", V.FRUIT), ("flower", V.FLOWER))}


def gathering(x):
    h, m = second_half(x), x.stats["moments"][:, second_half(x)].sum()
    return dict(lessons=1000 * x.stats["lessons"][:, h].sum((0, 1))[:3] / m, near=x.stats["near_other"][:, h].sum() / m, agree=V.agree(x)[-5:, :3].mean(0))


def meeting(job, start=50_000, every=5):
    """How often another body is in sight, and in what part of those moments, and of the moments alone, a spring or a fruit tree is in sight as well. job: the village and its seed."""
    d, seed = job
    d = {**d, "seed": seed, "mind_seed": seed + 5_000_000}
    n = np.zeros(4)                                                  # together, at a place too; alone, at a place
    for t, b, places, read in V.watch(d):
        if t >= start and t % every == 0:
            x, y, k = b["x"].astype(float), b["y"].astype(float), places["kind"] <= V.FRUIT
            other = (np.hypot(x[:, None] - x[None], y[:, None] - y[None]) + 1e9 * np.eye(len(x)) <= d["eye"]).any(1)
            place = (np.hypot(x[:, None] - places["x"][k][None], y[:, None] - places["y"][k][None]) <= d["eye"]).any(1)
            n += other.sum(), (other & place).sum(), (~other).sum(), (~other & place).sum()
    return dict(together=n[0] / (n[0] + n[2]), place_when_together=n[1] / n[0], place_when_alone=n[3] / n[2])


def words_side_by_side(x, c=V.SECRET):
    """How many different words the bodies of a village have for one thing at the end, and how many bodies have the commonest."""
    n = x.words["name"][:, -1, c]
    u, k = np.unique(n[n >= 0], return_counts=True)
    return dict(words=len(u), most=int(k.max()) if len(k) else 0)


def looking(x):
    """How often a body turns to a voice that is in its ear, near (within the eye's reach) and far, in each period; and what comes of it."""
    s, h = x.stats, second_half(x)
    n = {k: s[k].sum(0) for k in ("offered", "offered_near", "looks", "looks_near", "looks_found")}
    far = n["offered"] - n["offered_near"]
    return dict(summary(x), turns_near=n["looks_near"] / np.maximum(n["offered_near"], 1), turns_far=(n["looks"] - n["looks_near"]) / np.maximum(far, 1), near=n["looks_near"] / np.maximum(n["looks"], 1),
                offered_near_share=n["offered_near"] / np.maximum(n["offered"], 1), looks=1000 * n["looks"] / s["moments"].sum(0), found=n["looks_found"] / np.maximum(n["looks_near"], 1), company=company(x),
                discomforts=s["discomfort"].sum(0) / s["moments"].sum(0), believed=believed(x))


def looking_and_words(x, least=1.):
    """Looking, and when the words for water and fruit were common: the moment, and how many lessons in them a body had had by then."""
    t, d = when_common(x, least)[:2], x.params
    step = d["moments"] / d["periods"]
    had = np.cumsum(x.stats["lessons"][:, :, :2].mean(0), 0)
    lessons = [had[int(round(m / step)) - 1, c] if np.isfinite(m) else np.nan for c, m in enumerate(t)]
    r = looking(x)
    P = d["periods"]
    n = {k: x.stats[k].sum(0) for k in ("offered_near", "looks_near")}
    rate = lambda s: n["looks_near"][s].sum() / max(1, n["offered_near"][s].sum())
    return dict({k: r[k] for k in ("discomfort", "agree", "understood", "company", "near")}, common=t, lessons=np.array(lessons), first=rate(slice(0, P // 10)), last=rate(slice(-(P // 10), None)), believed=r["believed"][-(P // 10):].mean(0),
                turns_far=r["turns_far"][-(P // 10):].mean())


def believed(x):
    """[period, column]: the part of the bodies that have a word for it that they would believe."""
    w = x.words
    return ((w["name"] >= 0) & (w["spread"] < x.params["alike"])).mean(0)


def calling(x):
    """Speaking as an act: how often it is chosen, at each kind of place and in all; and what the village's words are worth."""
    s, h, K = x.stats, second_half(x), x.params["kinds"]
    at, calls = s["at"][:, h].sum((0, 1))[:K], s["call_at"][:, h].sum((0, 1))[:K]
    n, m = s["chosen"][:, h].sum(), s["moments"][:, h].sum()
    return dict(summary(x), call=s["calls"][:, h].sum() / n, call_at=calls / np.maximum(at, 1), elsewhere=(s["calls"][:, h].sum() - calls.sum()) / max(1, n - at.sum()), at=at / n, choices=n / m,
                company=company(x), believed=believed(x)[-5:].mean(0), said=1000 * s["voiced"][:, h].sum() / m)


def meant(x):
    """What a call depends on. Of the choices of a body that stands at the water (at the fruit) and is not thirsty (hungry) itself: how often it calls when the others are thirsty, hungry, neither, both.
    [water, fruit][others thirsty?][others hungry?] = (calls, choices). Needs of the others against their usual."""
    c, K = x.choices, x.params["kinds"]
    o = 5 * K + 6
    out = np.zeros((2, 2, 2, 2))
    for k in (V.WATER, V.FRUIT):
        here = (c["x"][:, 5 * k + 3] > 0) & (c["x"][:, 5 * k] < 0)
        for a in (0, 1):
            for b in (0, 1):
                m = here & ((c["x"][:, o] > .5) if a else (c["x"][:, o] < -.5)) & ((c["x"][:, o + 1] > .5) if b else (c["x"][:, o + 1] < -.5))
                out[k, a, b] = (c["act"][m] == V.SPEAK).sum(), m.sum()
    return dict(calling(x), meant=out)


def would(x, body, rows, **put):
    """The chance of each hand at these choices, by the hands that the body has at the end of its life. put: numbers that are set to something else, by their place in the row (n12=1.5)."""
    X = rows["x"].astype(float).copy()
    for name, v in put.items():
        X[:, int(name[1:])] = v
    e = X @ x.hands[body].astype(float).T / x.params["temp"]
    e[(rows["open"][:, None] >> np.arange(V.VH) & 1) == 0] = -np.inf
    e = np.exp(e - e.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def led(x, high=1., low=-1.):
    """What a call at the water (at the fruit) is led by, asked of the hands themselves: of the choices of a body that stands there and is in no need of it itself, the chance that it calls when one number is set high
    and when it is set low (a spread above and below its usual), all others left as they were.
    [water, fruit][the others' thirst, the others' hunger, a number that means nothing, another one][high, low]"""
    c, K = x.choices, x.params["kinds"]
    o = 5 * K + 6
    out = np.zeros((2, 4, 2))
    n = np.zeros(2)
    for i in range(x.params["bodies"]):
        for k in (V.WATER, V.FRUIT):
            m = c[(c["who"] == i) & (c["x"][:, 5 * k + 3] > 0) & (c["x"][:, 5 * k] < 0)][-4000:]
            if len(m) < 50:
                continue
            for j, v in enumerate((o, o + 1, 5 * K + 2, 5 * K + 3)):
                for q, y in enumerate((high, low)):
                    out[k, j, q] += would(x, i, m, **{f"n{v}": y})[:, V.SPEAK].mean()
            n[k] += 1
    return dict(meant(x), led=out / np.maximum(n, 1)[:, None, None])


def say(d, c):
    """The hand that says this word, when every word is an act of its own; or the one hand that says whatever stands out."""
    return V.SPEAK if d["chosen"] == 1 else V.TOWARD + 2 * d["kinds"] + (d["look"] == 2) + c


def told_for(x, high=1., low=-1., least=50):
    """When every word is an act of its own (chosen 2 or 3): what each word is said for.
    said    [word][at the water, at the fruit, at a flower, at a grey thing, at none of these]: the part of the choices there in which it is said, over the second half of what was recorded
    led     [water, fruit, flower][the others' thirst, the others' hunger, another body near, a number that means nothing, another one][high, low]: of the choices where the word is true and the body does not
            need the thing itself, the chance that it is said if one number were set high and if it were set low, everything else as it was, by the hands that it has at the end"""
    d, c, K = x.params, x.choices, x.params["kinds"]
    c = c[c["t"] >= (d["log_from"] + d["moments"]) // 2]
    o, C = 5 * K + 6, 2 * K + 1
    at = np.stack([c["x"][:, 5 * k + 3] > 0 for k in range(K)] + [~(c["x"][:, [5 * k + 3 for k in range(K)]] > 0).any(1)])
    said = np.array([[(c["act"][m] == say(d, w)).mean() if m.any() else np.nan for m in at] for w in range(C)])
    numbers = o, o + 1, 5 * K, 5 * K + 2, 5 * K + 3
    led, n = np.zeros((3, len(numbers), 2)), np.zeros(3)
    for i in range(d["bodies"]):
        for k in (V.WATER, V.FRUIT, V.FLOWER):
            m = c[(c["who"] == i) & at[k] & ((c["x"][:, 5 * k] < 0) | (k == V.FLOWER))][-4000:]
            if len(m) < least:
                continue
            n[k] += 1
            for j, v in enumerate(numbers):
                for q, y in enumerate((high, low)):
                    led[k, j, q] += would(x, i, m, **{f"n{v}": y})[:, say(d, k)].mean()
    led /= np.maximum(n, 1)[:, None, None]
    log = np.log(np.maximum(led, 1e-4))
    return dict(calling(x), said=said, led=led, lead=log[..., 0] - log[..., 1])


def called(x):
    """What is kept of a life in which speaking is an act: what each word is said for (told_for), how much is said, whether there is a language, and how they live. Where nothing is shared, also how large the
    reliefs of a body in need are, and what the usual spread is of all falls of its discomfort from one choice to the next."""
    r, d = told_for(x), x.params
    out = {k: r[k] for k in ("led", "lead", "said", "discomfort", "call", "near", "goes", "found")}
    out.update(same=r["agree"][-1][:3], believed=r["believed"][:3], understood=r["understood"][:3])
    if d["share"] == 0 and len(x.choices):
        big, spread = [], []
        for i in range(d["bodies"]):
            m = x.choices[x.choices["who"] == i]
            falls, z, act = -np.diff(m["discomfort"].astype(float)), m["x"][:-1], m["act"][:-1]
            spread.append(falls.std())
            big += [falls[(act == V.TOWARD + d["kinds"] + k) & (z[:, 5 * k] > 1)] for k in (V.WATER, V.FRUIT)]
        big = np.concatenate(big)
        out.update(spread=np.mean(spread), reliefs=np.quantile(big, (np.arange(50) + .5) / 50) if len(big) else np.full(50, np.nan))
    return out


ACTS = "says what is here", "says something else", "rests", "strolls", "goes to the other", "goes away from it", "goes to some place", "takes"


def every_act(x, high=1., low=-1., least=50):
    """The same question as in told_for, for all acts and not only for the word: what does a body that stands at the water (at the fruit), and is in no need of it, do more often if the other needs just this, and if it needs
    the other thing? [the need of what is here, the other need][high, low][ACTS]: the mean chance, water and fruit together."""
    d, c, K = x.params, x.choices, x.params["kinds"]
    c = c[c["t"] >= (d["log_from"] + d["moments"]) // 2]
    o, n, out = 5 * K + 6, 0, np.zeros((2, 2, len(ACTS)))
    for i in range(d["bodies"]):
        for k in (V.WATER, V.FRUIT):
            m = c[(c["who"] == i) & (c["x"][:, 5 * k + 3] > 0) & (c["x"][:, 5 * k] < 0)][-4000:]
            if len(m) < least:
                continue
            n += 1
            for j, v in enumerate((o + k, o + 1 - k)):
                for q, y in enumerate((high, low)):
                    e, first = would(x, i, m, **{f"n{v}": y}).mean(0), say(d, 0)
                    here = e[first + k]
                    out[j, q] += here, e[first:].sum() - here, e[V.REST], e[V.STROLL], e[V.TO_BODY], e[V.FROM_BODY], e[V.TOWARD:V.TOWARD + K].sum(), e[V.TOWARD + K:V.TOWARD + 2 * K].sum()
    return dict(acts=out / max(1, n))


def over_time(x):
    """Period by period: the discomfort of each body, and how large a part of its acts are words."""
    s = x.stats
    return dict(discomfort=s["discomfort"] / s["moments"], words=s["calls"] / np.maximum(s["chosen"], 1))


def until_it_has_drunk(x, reach=60, step=5):
    """What was seen, not asked of the hands. One of a pair stands at the water and needs none; the other, thirsty, drinks somewhere at the moment 0 (for "fruit": hungry, and eats). How often the first says the word in the
    moments before and after. [word][bin of `step` moments from -reach to reach] = (said, choices); and beside it, in the same way, "flower" at a flower around the other's drink."""
    d, c, K = x.params, x.choices, x.params["kinds"]
    n = 2 * reach // step
    out = np.zeros((3, n, 2))
    for i in range(2):
        mine, other = c[c["who"] == i], c[c["who"] != i]
        for w, k, need in ((0, V.WATER, V.WATER), (1, V.FRUIT, V.FRUIT), (2, V.FLOWER, V.WATER)):
            at = mine[(mine["x"][:, 5 * k + 3] > 0) & ((mine["x"][:, 5 * k] < 0) | (k == V.FLOWER))]
            when = other["t"][(other["act"] == V.TOWARD + K + need) & (other["x"][:, 5 * need] > .5)]
            for t in when:
                m = at[(at["t"] >= t - reach) & (at["t"] < t + reach)]
                b = (m["t"] - t + reach) // step
                out[w, :, 0] += np.bincount(b, m["act"] == say(d, k), n)
                out[w, :, 1] += np.bincount(b, minlength=n)
    return out


def _open(c, hand):
    return (c["open"] >> hand & 1) > 0


def asked(x, soon=20):
    """Needs that show only in the face, and words for them (face 1). Does the one in need say so, does the other heed it, and what comes of it? Thirst and hunger together.
    asks    [no such place known and nobody in sight, no such place known and somebody in sight, such a place known]: how often one that is in need says the word for its need
    told    [it had just said so, it had done something else]: how often it is told of such a place within `soon` moments, if it is in need and knows of none
    says    [the word for the need of the other is in its mind, it is not]: how often one that stands at the place, needs nothing of it and sees nobody says the word for the place, asked of its hands
    other   the same two: how much the other needs of it at these moments
    same    [water, fruit, thirst, hunger]: whether both have the same word for it"""
    d, c, K = x.params, x.choices, x.params["kinds"]
    c = c[c["t"] >= (d["log_from"] + d["moments"]) // 2]
    said, asks, told, says, other = 5 * K + 6 + K, np.zeros((3, 2)), np.zeros((2, 2)), [], np.zeros((2, 2))      # (behind the K places, one, and the K needs of the others)
    for i in range(d["bodies"]):
        m = c[c["who"] == i]
        for k in (V.WATER, V.FRUIT):
            need, knows, sees = m["x"][:, 5 * k] > .5, _open(m, V.TOWARD + k) | _open(m, V.TOWARD + K + k), _open(m, V.TO_BODY)
            ask = m["act"] == say(d, K + k)
            for a, s in enumerate((need & ~knows & ~sees, need & ~knows & sees, need & knows)):
                asks[a] += ask[s].sum(), s.sum()
            s, when = np.where(need & ~knows)[0], m["t"][(m["told"] >> k & 1) > 0]
            if len(when) and len(s):
                q = np.searchsorted(when, m["t"][s], side="right")
                got = np.where(q < len(when), when[np.minimum(q, len(when) - 1)], 1 << 30) - m["t"][s] <= soon
                for a, b in enumerate((ask[s], ~ask[s])):
                    told[a] += got[b].sum(), b.sum()
            here, heard = m[(m["x"][:, 5 * k + 3] > 0) & (m["x"][:, 5 * k] < 0) & ~sees][-4000:], m["x"][:, said + k] > 0
            o = c[c["who"] != i]
            if len(o):
                its = o["need"][np.maximum(np.searchsorted(o["t"], here["t"], side="right") - 1, 0), k]
                for a, h in enumerate((here["x"][:, said + k] > 0, ~(here["x"][:, said + k] > 0))):
                    other[a] += its[h].sum(), h.sum()
            if len(here) >= 50 and heard.any() and (~heard).any():
                says.append([would(x, i, here, **{f"n{said + k}": m["x"][h, said + k].mean()})[:, say(d, k)].mean() for h in (heard, ~heard)])
    n = x.words["name"][:, -1][:, [V.WATER, V.FRUIT, K, K + 1]]
    return dict(asks=asks[:, 0] / np.maximum(asks[:, 1], 1), told=told[:, 0] / np.maximum(told[:, 1], 1), says=np.mean(says, 0) if says else np.full(2, np.nan),
                other=other[:, 0] / np.where(other[:, 1] > 0, other[:, 1], np.nan), same=((n == n[0]) & (n >= 0)).all(0),
                discomfort=summary(x)["discomfort"])


THIRSTS = np.arange(0, 1.01, .1)


def at_what_price(x, stretch=50_000):
    """How they live, and what they say, where words have a price or a place needs two.
    need, before    the mean of thirst and hunger over the last `stretch` moments of the life, and over the same time just before the places need two (before anything, if they always did)
    words           [thirst in steps of a tenth]: (words, choices), over the second half of what was recorded; thirst: the mean thirst at these choices
    at_place        [needs little of it (below 0.15), needs it (above 0.4)]: how often one that stands at the water or the fruit, with nobody in sight, says the word for it; and how often it tries to take of it
    goes            [needs little of it (below 0.2), needs it (above 0.5)]: how often one that was told of such a place goes there
    spread          what the hands of a body measure a relief against (Words.falls), just before a price begins, or at the end if there is none"""
    d, c, K, s = x.params, x.choices, x.params["kinds"], x.stats
    c, step = c[c["t"] >= (d["log_from"] + d["moments"]) // 2], d["moments"] / d["periods"]
    n = max(1, int(round(stretch / step)))
    mean = lambda a, b: s["need"][:, a:b, :2].sum() / s["moments"][:, a:b].sum() / 2
    b = int(round((d["alone_from"] or stretch) / step))
    words, thirst, place, goes = np.zeros((10, 2)), np.zeros(10), np.zeros((2, 3)), np.zeros((2, 2))
    spread = x.words["falls"][:, int(round(d["price_from"] / step)) - 1 if d["price_from"] else -1].mean()
    for i in range(d["bodies"]):
        m = c[c["who"] == i]
        q, w = np.minimum((m["need"][:, 0] * 10).astype(int), 9), m["act"] >= say(d, 0)
        words += np.stack([np.bincount(q, w, 10), np.bincount(q, minlength=10)], 1)
        thirst += np.bincount(q, m["need"][:, 0], 10)
        for k in (V.WATER, V.FRUIT):
            at, was_told, need = (m["x"][:, 5 * k + 3] > 0) & ~_open(m, V.TO_BODY), ((m["told"] >> k & 1) > 0) & _open(m, V.TOWARD + k), m["need"][:, k]
            for a, v in enumerate((at & (need < .15), at & (need > .4))):
                place[a] += (m["act"][v] == say(d, k)).sum(), (m["act"][v] == V.TOWARD + K + k).sum(), v.sum()
            for a, v in enumerate((was_told & (need < .2), was_told & (need > .5))):
                goes[a] += (m["act"][v] == V.TOWARD + k).sum(), v.sum()
    return dict(need=mean(d["periods"] - n, None), before=mean(b - n, b), words=words, thirst=thirst / np.maximum(words[:, 1], 1), at_place=place[:, :2] / np.maximum(place[:, 2:], 1), goes=goes[:, 0] / np.maximum(goes[:, 1], 1),
                spread=spread, same=V.agree(x)[-1][:2])


def for_itself(x):
    """At a place, with nobody in sight: is the word for the place said for one's own need?
    would   [in need, not in need]: how often it would say the word if it needed the thing (a spread above its usual) and if it did not (a spread below), everything else as it was, asked of the hands that it has at the
            end; at its choices there in which it could also try to take"""
    d, c, K = x.params, x.choices, x.params["kinds"]
    c, out = c[c["t"] >= (d["log_from"] + d["moments"]) // 2], []
    for i in range(d["bodies"]):
        m = c[c["who"] == i]
        for k in (V.WATER, V.FRUIT):
            here = m[(m["x"][:, 5 * k + 3] > 0) & ~_open(m, V.TO_BODY) & _open(m, V.TOWARD + K + k)][-3000:]
            if len(here) >= 40:
                out.append([would(x, i, here, **{f"n{5 * k}": z})[:, say(d, k)].mean() for z in (1., -1.)])
    return dict(would=np.mean(out, 0) if out else np.full(2, np.nan))


def at_the_well(x):
    return {**at_what_price(x), **for_itself(x)}


def pool(f, jobs):
    import os
    from multiprocessing import get_context
    with get_context("fork").Pool(os.cpu_count()) as p:
        return p.map(f, jobs, chunksize=1)
