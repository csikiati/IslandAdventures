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
    return word(x, 2 * x.params["kinds"])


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
    for name, c in (("water", V.WATER), ("flower", V.FLOWER)):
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
