"""K1 and K2: what makes a state known. One vocabulary of an Olvasó lives through made-up states and through six recorded lives."""
import json
import os
from math import erf, sqrt
from pathlib import Path

import numpy as np
import scipy.signal as sg

from readers import read_life

HERE = Path(__file__).parent
LIVES = Path(os.environ.get("LIVES", HERE / "data"))
S = 43200                                          # moments in a session
THIRST, HUNGER, SLOW = 0, 1, 2                      # the states kept in data/ (a reader reads each state on its own: tested)


# --- the law ---------------------------------------------------------------------------------------------------------------
def plain_law(r2, c=.35, f=.35):
    """A state and an echo that are both plain (Gaussian) and share r2 of their movement."""
    return 0.0 if 1 - r2 >= c else 1.0 if r2 >= 1 else erf(sqrt(f / (2 * (1 - r2))))


def soften(z):
    a = np.abs(z)
    return np.where(a <= 1, z, np.sign(z) * (1 + np.log(np.maximum(a, 1))))


def record_law(state, echo, awake, asked, c=.35, f=.35, bins=60):
    """The same, worked out from the joint record of a state and its echo, with nothing about words: for each small range of
    the echo, are the state's values there narrow enough (spread under c), and how often is the state near their mean?"""
    z = soften((state - state[awake].mean()) / state[awake].std())
    q = np.unique(np.quantile(echo[awake], np.linspace(0, 1, bins + 1)[1:-1]))
    b, k = np.searchsorted(q, echo), len(q) + 1
    n = np.maximum(np.bincount(b[awake], minlength=k), 1)
    m = np.bincount(b[awake], z[awake], k) / n
    v = np.bincount(b[awake], (z[awake] - m[b[awake]]) ** 2, k) / np.maximum(n - 1, 1)
    return float(((v[b] < c) & ((z - m[b]) ** 2 < f))[awake & asked].mean())


# --- made-up states ----------------------------------------------------------------------------------------------------------
def slow(n, tau, r):
    return sg.lfilter([sqrt(1 - np.exp(-2 / tau))], [1, -np.exp(-1 / tau)], r.normal(0, 1, n))


def made_up(r2, seed, n=400_000, tau=150, c=.35):
    r = np.random.default_rng(1000 * seed + int(round(1000 * r2)))
    awake = np.arange(n) % 600 < 400
    z = slow(n, tau, r)
    e = sqrt(r2) * z + sqrt(1 - r2) * slow(n, tau, r)
    read, _ = read_life(e, np.stack([z, slow(n, tau, r)], 1), awake, consistency=c)
    late = awake & (np.arange(n) >= n // 2)
    return dict(r2=r2, seed=seed, c=c, read=float(read[late, 0].mean()), other=float(read[late, 1].mean()), law=plain_law(r2, c),
                record=record_law(z, e, awake, late, c))


# --- the recorded lives ------------------------------------------------------------------------------------------------------
def life(b, sessions=24):
    """data/<body>.npz: thirst, hunger and a slow state linked to nothing, what the belly told, waking, and the drinks (grid_life16 and 17)."""
    d = np.load(LIVES / f"{b}.npz")
    n = sessions * S
    return dict(felt=np.cumsum(d["felt"].astype(np.int32), 1).T[:n] / 1000, belly=np.cumsum(d["belly"].astype(np.int32), 1).T[:n] / 100, awake=np.unpackbits(d["awake"])[:n].astype(bool), drinks=d["drinks"])


def mouths(L, seed=11):
    """How dry this body's mouth was (0 at a drink, 1 after 300 moments without one), and another mouth wetted at its gaps in a shuffled order."""
    n = len(L["awake"])
    drinks = L["drinks"][L["drinks"] < n]

    def dry(at):
        i = np.searchsorted(at, np.arange(n), side="left") - 1
        return np.minimum(1, np.where(i >= 0, np.arange(n) - np.asarray(at)[np.maximum(i, 0)], np.arange(n)) / 300)
    r, gaps = np.random.default_rng(seed), np.diff(drinks)
    at, t = [], 0
    while t < n:
        t += int(gaps[r.integers(len(gaps))])
        at.append(t)
    return dry(drinks), dry(np.array(at)), r.normal(0, .02, n)


def mouth_replay(b, share, sessions=12, seed=11, **kw):
    L = life(b, sessions)
    own, other, noise = mouths(L, seed)
    X = 1 - (share * own + (1 - share) * other) + noise
    aw, F = L["awake"], L["felt"]
    read, words = read_life(X, F, aw, **kw)
    th, late = F[:, THIRST], aw & (np.arange(len(X)) >= len(X) // 2)
    kc = {k: v for k, v in dict(c=kw.get("consistency", .35), f=kw.get("fit", .35)).items()}
    return dict(body=b, share=share, seed=seed, r2=float(np.corrcoef(X[aw], th[aw])[0, 1] ** 2), words=words,
                high=float(read[late & (th >= .3), THIRST].mean()), all=float(read[late, THIRST].mean()), slow=float(read[late & (F[:, SLOW] > .6), SLOW].mean()),
                law_high=record_law(th, X, late, th >= .3, **kc), law_all=record_law(th, X, late, late, **kc))


def belly_replay(b, born=0, doubt_memory=3000, sessions=24):
    """A reader of the belly born at the beginning of session `born`: the share of hunger 0.2-0.38 read, session by session of its life."""
    L = life(b, sessions)
    n0 = born * S
    F, aw = L["felt"][n0:], L["awake"][n0:]
    read, words = read_life(L["belly"][n0:], F, aw, doubt_memory=doubt_memory)
    h, ses = F[:, HUNGER], np.arange(len(F)) // S
    per = []
    for s in range(sessions - born):
        on = aw & (h >= .2) & (h < .38) & (ses == s)
        per.append(float(read[on, HUNGER].mean()) if on.sum() > 50 else None)
    half = next((s + 1 for s in range(len(per) - 1) if per[s] is not None and per[s + 1] is not None and per[s] >= .5 and per[s + 1] >= .5), None)
    return dict(body=b, born=born, doubt_memory=doubt_memory, words=words, half=half, per=per)


def save(name, rows):
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{name}.json").write_text(json.dumps(rows, indent=0))
    return rows


def K1():
    save("K1_made_up", [made_up(r2 / 100, seed, c=c) for c in (.35, .2, .5) for r2 in range(30, 101, 5) for seed in range(8)])
    save("K1_lives", [mouth_replay(b, share) for b in "ABCDEF" for share in (0, .2, .4, .5, .55, .6, .65, .7, .8, .9, 1.)])
    save("K1_lives_two_series", [mouth_replay(b, share, sessions=24) for b in "ABCDEF" for share in (0, .4, .6, .8, 1.)])


def K2():
    save("K2_births", [belly_replay(b, born, dm) for dm in (3000, 1000) for born in (0, 4, 8, 12) for b in "ABCDEF"])


def blur_replay(b, blur, sessions=24, seed=11):
    """A true mouth, and a thirst that reaches the reader blurred, moment by moment."""
    L = life(b, sessions)
    own, _, noise = mouths(L, seed)
    aw, F = L["awake"], L["felt"].copy()
    th = F[:, THIRST].copy()
    F[:, THIRST] += np.random.default_rng(seed + 1).normal(0, blur, len(th))
    read, words = read_life(1 - own + noise, F, aw)
    late = aw & (np.arange(len(th)) >= len(th) // 2)
    v = th[aw].var()
    return dict(body=b, blur=blur, r2=float(v / (v + blur ** 2)), high=float(read[late & (th >= .3), THIRST].mean()), all=float(read[late, THIRST].mean()),
                law_all=record_law(F[:, THIRST], 1 - own + noise, late, late), words=words)


def K3():
    save("K3_blur", [blur_replay(b, s) for b in "ABCDEF" for s in (0, .02, .04, .06, .08, .09, .1, .12, .15, .2, .3)])


def doubt_replay(b, doubt_memory, sessions=24):
    """What doubt costs and what it saves: hunger known through the belly, and readings of a slow state that the belly tells nothing of."""
    L = life(b, sessions)
    F, aw = L["felt"], L["awake"]
    read, words = read_life(L["belly"], F, aw, doubt_memory=doubt_memory)
    h, sl, ses = F[:, HUNGER], F[:, SLOW], np.arange(len(F)) // S
    on, off = aw & (h >= .2) & (h < .38), aw & (np.abs(sl - sl[aw].mean()) > sl[aw].std())
    return dict(body=b, doubt_memory=doubt_memory, words=words, hunger=[float(read[on & (ses >= a) & (ses < a + 6), HUNGER].mean()) for a in (0, 6, 12, 18)],
                slow=[float(read[off & (ses >= a) & (ses < a + 6), SLOW].mean()) for a in (0, 6, 12, 18)])


def K2_doubt():
    save("K2_doubt", [doubt_replay(b, dm) for dm in (100, 300, 1000, 3000, 10000) for b in "ABCDEF"])


if __name__ == "__main__":
    import sys
    import time
    for name in sys.argv[1:]:
        t = time.time()
        globals()[name]()
        print(name, "done in", round(time.time() - t), "s", flush=True)
