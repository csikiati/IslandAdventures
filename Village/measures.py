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


def pool(f, jobs):
    import os
    from multiprocessing import get_context
    with get_context("fork").Pool(os.cpu_count()) as p:
        return p.map(f, jobs, chunksize=1)
