"""The needs audit: what moves an agent, asked of the agent itself, at moments of its own.

    import needs
    card = needs.Card(policy, X, groups=episode)            # policy(X) -> the chance of each act, [moments, acts]; X: moments it has lived
    card.dummy(7); card.dummy(8)                            # numbers it was given that are linked to nothing
    card.need("battery", 0, {"to the dock": toward_dock})   # what does a low battery do?
    card.need("person near", put_person, {"away from the person": away}, side=True)
    print(card)

Nothing is trained, and nothing about the agent has to be known but its inputs and its acts. Each answer is in points: by how much the
chance of an act changes when one inner number alone goes from its own low to its own high. The dummies say how large an answer
means nothing."""
from dataclasses import dataclass, field

import numpy as np


def _acts(which, X, k):
    """Which acts count at each moment: an act's number, a list of them, or a function of the moments giving [moments, acts]."""
    if callable(which):
        return np.asarray(which(X), float)
    m = np.zeros((len(X), k))
    m[:, which] = 1
    return m


def lead(policy, X, put, act, low=None, high=None, where=None, groups=None, draws=1000, seed=0):
    """The swap test. `put` is a column of X, or a function (X, value) -> X with that value in place of the lived one (value 0 is low, 1 is
    high, when no `low` and `high` are given). `where` picks the moments asked about: those where the act is open at all.
    Returns the points, their 95% interval (groups resampled: episodes, days or lives, never moments), and the chance at low and high."""
    X = np.asarray(X, float)
    keep = np.ones(len(X), bool) if where is None else np.asarray(where, bool)
    X, g = X[keep], (np.arange(keep.sum()) // 50 if groups is None else np.asarray(groups)[keep])
    if not len(X):
        return dict(points=np.nan, interval=(np.nan, np.nan), low=np.nan, high=np.nan, moments=0)
    if callable(put):
        a, b = put(X.copy(), 0 if low is None else low), put(X.copy(), 1 if high is None else high)
    else:
        lo, hi = np.percentile(X[:, put], [10, 90])
        a, b = X.copy(), X.copy()
        a[:, put], b[:, put] = lo if low is None else low, hi if high is None else high
    pa, pb = np.asarray(policy(a)), np.asarray(policy(b))
    m = _acts(act, X, pa.shape[1])
    ca, cb = (pa * m).sum(1), (pb * m).sum(1)
    _, gi = np.unique(g, return_inverse=True)
    n, d = np.bincount(gi), np.bincount(gi, cb - ca)
    pick = np.random.default_rng(seed).integers(len(n), size=(draws, len(n)))
    boot = d[pick].sum(1) / n[pick].sum(1)
    return dict(points=100 * float((cb - ca).mean()), interval=tuple(100 * np.percentile(boot, [2.5, 97.5])), low=float(ca.mean()), high=float(cb.mean()), moments=len(X))


def load(state, pressing, usual=None):
    """How heavy a need is: the share of the time it presses, how long it goes on pressing (the middle case and the worst), and its usual."""
    on = np.asarray(state, float) >= pressing
    edge = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
    runs = edge[1::2] - edge[::2]
    return dict(share=float(on.mean()), middle=float(np.median(runs)) if len(runs) else 0.0, longest=int(runs.max()) if len(runs) else 0, times=len(runs))


def ends_with(state, acts, names, pressing, within=1):
    """Which acts end a need: of all falls of the need from pressing to not pressing, the share that came within `within` moments of each act."""
    s = np.asarray(state, float) >= pressing
    fall = np.flatnonzero(s[:-1] & ~s[1:]) + 1
    a = np.asarray(acts)
    out = {n: float(np.mean([(a[max(0, t - within):t + 1] == k).any() for t in fall])) if len(fall) else np.nan for k, n in enumerate(names)}
    return dict(falls=len(fall), by=dict(sorted(out.items(), key=lambda kv: -kv[1])))


def can_be_known(state, sign, spread=.35, near=.35, bins=60):
    """The echo law: the most of the time that this inner state could be told from this outer sign alone. For each small range of the sign, are
    the state's values narrow there (less than `spread` of its own variance), and how often is it near their mean (squared, `near`)?"""
    z = np.asarray(state, float)
    z = (z - z.mean()) / (z.std() + 1e-12)
    e = np.asarray(sign, float)
    q = np.unique(np.quantile(e, np.linspace(0, 1, bins + 1)[1:-1]))
    b, k = np.searchsorted(q, e), len(q) + 1
    n = np.maximum(np.bincount(b, minlength=k), 1)
    m = np.bincount(b, z, k) / n
    v = np.bincount(b, (z - m[b]) ** 2, k) / np.maximum(n - 1, 1)
    return float(((v[b] < spread) & ((z - m[b]) ** 2 < near)).mean())


def why(need, discomfort, acts, end, way=None, there=None):
    """Why does a need not do its work? Three ways to fail that show in a record of the agent's own choices, one row for each, in order.
    `need`: how strong it was; `discomfort`: all that was unpleasant then, this need included (or minus the running reward); `acts`: what was
    chosen; `end`: the act that ends the need; `way`: the act that goes to where it ends; `there`: was there anything to go to?
    Returns the numbers and what was found. The limits are ours, set on a few small creatures. If nothing is found and the need still does
    not lead (see lead), what is left is the credit: its easing comes too late, or goes to other acts, or to none."""
    z, D, a = np.asarray(need, float), np.asarray(discomfort, float), np.asarray(acts)
    fall, after = np.r_[D[:-1] - D[1:], np.nan], np.r_[z[1:], np.nan]
    ended = (a == end) & (after <= z / 2) & (z > 0)
    if ended.sum() < 30:
        return dict(ended=int(ended.sum()), found=["nothing it does ends it"])
    top = np.quantile(z[ended], .9)
    strong, half = ended & (z >= .8 * top), ended & (z >= .4 * top) & (z < .6 * top)
    whole = float(np.nanmedian(fall[strong]))
    out = dict(ended=int(ended.sum()), eases=whole / float(np.nanstd(fall)),                       # in spreads of what usually changes
               half_eases=float(np.nanmedian(fall[half])) / whole if half.sum() >= 10 else np.nan, found=[])
    if out["eases"] < 1:
        out["found"].append("too faint beside the others")
    elif out["half_eases"] < .16:
        out["found"].append("it shouts late")
    if there is not None:
        t, low, high = np.asarray(there, bool), z <= np.quantile(z, .3), z >= np.quantile(z, .7)
        tried = high & (a == way)
        out.update(there_when_low=float(t[low].mean()), there_when_high=float(t[high].mean()), in_vain=float((~t[tried]).mean()) if tried.any() else 0.0)
        if out["there_when_low"] - out["there_when_high"] >= .4 and out["in_vain"] >= .45:
            out["found"].append("in need it reaches for what is not there")
    return out


@dataclass
class Card:
    policy: object
    X: np.ndarray
    groups: np.ndarray = None
    rows: list = field(default_factory=list)
    dummies: list = field(default_factory=list)

    def dummy(self, column):
        self.dummies.append(column)
        return self

    def need(self, name, put, acts, where=None, side=False, low=None, high=None):
        """`side`: an act towards others, or one that nobody meant the need to move."""
        for act, which in acts.items():
            w = where.get(act) if isinstance(where, dict) else where
            r = lead(self.policy, self.X, put, which, low, high, w, self.groups)
            nothing = max([abs(lead(self.policy, self.X, d, which, None, None, w, self.groups)["points"]) for d in self.dummies], default=0.0)
            lo, hi = r["interval"]
            r.update(need=name, act=act, side=side, nothing=nothing, leads=bool((lo > 0 or hi < 0) and abs(r["points"]) > max(3.0, 3 * nothing)))
            self.rows.append(r)
        return self

    def __str__(self):
        out = ["| need | act | points | 95% | a number that means nothing | |", "|---|---|---|---|---|---|"]
        for r in self.rows:
            word = ("leads" if r["points"] > 0 else "holds back") if r["leads"] else "does not lead"
            out.append(f"| {r['need']} | {r['act']} | {r['points']:+.1f} | {r['interval'][0]:+.1f} to {r['interval'][1]:+.1f} | {r['nothing']:.1f} | {word}{', a side effect' if r['side'] and r['leads'] else ''} |")
        return "\n".join(out)
