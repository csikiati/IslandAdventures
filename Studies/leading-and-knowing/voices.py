"""Does anything pass between the bodies by voice? Five series of twelve sessions of the big world (six bodies each; the last two series are the same six).

    python3 voices.py <cache folder> <name=folder of a series> ...        reads the sessions' own records once, keeps what is needed in the cache, counts, writes data/voices.json

A body chooses to call, not what: the syllable is the sound of the word its mind reads through at that moment, private to each mind. The world carries it about ten cells.
The records (acts.jsonl, moments.jsonl, where.jsonl of every body in every session) are not in this repository."""
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

BODIES = "ABCDEF"
FELT = ["stamina", "weight", "tension", "ache", "glow", "hunger", "thirst", "chill", "damp", "slow", "drift"]
REACH = 10.2                                                                                       # cells: a call's loudness falls to nothing there (6 x 1.7, without wind)


def one(job):
    """One body in one session: when it called and with which syllable, where it was, what it felt, what it did."""
    cache, series, number, folder, body = job
    d = Path(folder) / body
    rows = {k: [] for k in ("t", "tick", "felt", "by", "asleep", "seen", "water", "food", "wx")}
    for line in open(d / "moments.jsonl"):
        m = json.loads(line)
        for k, v in (("t", m["t"]), ("tick", m["tick"]), ("felt", m["felt_true"]), ("by", m["by"]), ("asleep", m["states"] == "s"), ("food", m["food_near"]), ("wx", m["wx"][:5]),
                     ("water", 99 if m["water_d"] is None else m["water_d"]), ("seen", m["bodies"] if isinstance(m["bodies"], (int, float)) else 0)):
            rows[k].append(v)
    where = np.array([json.loads(line) for line in open(d / "where.jsonl")], float)
    acts = [json.loads(line) for line in open(d / "acts.jsonl")]
    out = {k: np.array(v) for k, v in rows.items()}
    out.update(series=series, session=number, body=body, x=np.interp(out["t"], where[:, 0], where[:, 1]), y=np.interp(out["t"], where[:, 0], where[:, 2]),
               acts=[(a["t"], a["kind"], a.get("text") or "", bool(a["refused"]), a.get("aim") or "") for a in acts])
    with open(Path(cache) / f"{series}_{number:02d}_{body}.pkl", "wb") as f:
        pickle.dump(out, f, protocol=4)
    return series, number, body, len(out["t"]), sum(a[1] == "Talk" for a in out["acts"])


def read(cache, series):
    """series: {name: folder}."""
    Path(cache).mkdir(parents=True, exist_ok=True)
    jobs = [(cache, name, i, str(s), b) for name, folder in series.items() for i, s in enumerate(sorted(p for p in Path(folder).iterdir() if p.is_dir())) for b in BODIES]
    with Pool(2) as pool:
        return pool.map(one, jobs, chunksize=1)


def session(cache, series, number):
    """The six bodies of one session on one clock (the world's ticks)."""
    S = {b: pickle.load(open(Path(cache) / f"{series}_{number:02d}_{b}.pkl", "rb")) for b in BODIES}
    first, last = max(S[b]["tick"][0] for b in BODIES), min(S[b]["tick"][-1] for b in BODIES)
    for b in BODIES:
        s = S[b]
        on = (s["tick"] >= first) & (s["tick"] <= last)
        s["shift"] = int(s["tick"][0] - s["t"][0])
        s["acts"] = [(t + s["shift"] - first, k, w, r, a) for t, k, w, r, a in s["acts"] if first <= t + s["shift"] <= last]
        grid = np.arange(first, last + 1)
        at = np.clip(np.searchsorted(s["tick"], grid), 0, len(s["tick"]) - 1)
        for k in ("t", "tick", "felt", "by", "asleep", "seen", "water", "food", "wx", "x", "y"):
            s[k] = s[k][at]
        assert on.any()
    return S


# --- who hears whom, and what comes of it ---------------------------------------------------------------------------------------------------------------------------------

def heard(S, reach=REACH):
    """Every call that reached another body awake: speaker, hearer, moment, syllable, distance; and how many calls there were."""
    out, calls = [], 0
    for s in BODIES:
        for t, k, w, _, _ in S[s]["acts"]:
            if k != "Talk":
                continue
            calls += 1
            for h in BODIES:
                if h != s and not S[h]["asleep"][t]:
                    d = float(np.hypot(S[s]["x"][t] - S[h]["x"][t], S[s]["y"][t] - S[h]["y"][t]))
                    if d <= reach:
                        out.append((s, h, t, w, d))
    return out, calls


def next_act(S, h, t, within=25):
    """The first thing a body chooses after a moment: (kind, syllable), or None if it chooses nothing within the time."""
    times = S[h].setdefault("times", np.array([a[0] for a in S[h]["acts"]]))
    i = int(np.searchsorted(times, t, side="right"))
    return S[h]["acts"][i][1:3] if i < len(times) and times[i] <= t + within else None


def toward(S, h, s, t, after=50):
    """How far a body has moved toward the place of another's call, in cells, some moments later."""
    n = len(S[h]["x"])
    if t + after >= n:
        return np.nan
    dx, dy = S[s]["x"][t] - S[h]["x"][t], S[s]["y"][t] - S[h]["y"][t]
    d = np.hypot(dx, dy)
    return np.nan if d < .5 else float(((S[h]["x"][t + after] - S[h]["x"][t]) * dx + (S[h]["y"][t + after] - S[h]["y"][t]) * dy) / d)


def silent_twins(S, events, rng, quiet=50, many=5):
    """For every heard call some moments of the same two bodies in the same session, as far apart and the hearer awake, at which the other said nothing for a while."""
    calls = {b: np.array([a[0] for a in S[b]["acts"] if a[1] == "Talk"]) for b in BODIES}
    n, out, pools = len(S["A"]["x"]), [], {}
    for s, h, t, w, d in events:
        if (s, h) not in pools:
            D = np.hypot(S[s]["x"] - S[h]["x"], S[s]["y"] - S[h]["y"])
            still = np.ones(n, bool)
            for c in calls[s]:
                still[max(0, c - quiet):c + quiet] = False
            pools[s, h] = (D, still & ~S[h]["asleep"] & (D <= REACH + 1))
        D, ok = pools[s, h]
        pool = np.where(ok & (np.abs(D - d) <= 1))[0]
        out.append(rng.choice(pool, many) if len(pool) >= many else None)
    return out


# --- the counts of RESULTS.md, "Voices in the big world" -----------------------------------------------------------------------------------------------------------------------

SELDOM = ["Rest", "Take", "Drop", "Use", "Sleep", "Toward-glow", "Eat", "Talk"]                       # each two to four of a hundred choices
RINGS = [(0, 3), (3, 6), (6, 8), (8, 10), (10, 12), (12, 14), (14, 25.01)]                             # cells; a call is heard to about ten, by a following wind to sixteen
TRIGGERS = ["Talk", "Rest", "Use", "Sleep", "Toward-glow", "Drop", "Take", "Eat", "Drink", "Toward-body", "Away-body", "Walk", "Run"]
ABOUT = {n: (lambda S, b, t, j=j: S[b]["felt"][t, j]) for j, n in enumerate(FELT)}
ABOUT.update({"water within two cells": lambda S, b, t: float(S[b]["water"][t] <= 2), "food at hand": lambda S, b, t: float(S[b]["food"][t] > 0), "another in sight": lambda S, b, t: float(S[b]["seen"][t] > 0)})


def around(S, trigger="Talk", moments=10):
    """What a body awake chooses in the ten moments after an act of another and in the ten before it: [ring of distance, after or before, (choices, seldom chosen ones, calls)]."""
    T = {b: np.array([a[0] for a in S[b]["acts"]]) for b in BODIES}
    kind = {b: np.array([a[1] for a in S[b]["acts"]]) for b in BODIES}
    sums = {b: np.vstack([np.zeros(3, int), np.cumsum(np.c_[np.ones(len(T[b]), int), np.isin(kind[b], SELDOM), kind[b] == "Talk"], 0)]) for b in BODIES}
    out = np.zeros((len(RINGS), 2, 3))
    for s in BODIES:
        t = T[s][kind[s] == trigger]
        for h in BODIES:
            if h == s:
                continue
            d, awake = np.hypot(S[s]["x"][t] - S[h]["x"][t], S[s]["y"][t] - S[h]["y"][t]), ~S[h]["asleep"][t]
            for z, (lo, hi) in enumerate(RINGS):
                q = t[awake & (d >= lo) & (d < hi)]
                for side, (a, b) in enumerate(((1, moments + 1), (-moments, 0))):
                    out[z, side] += (sums[h][np.searchsorted(T[h], q + b)] - sums[h][np.searchsorted(T[h], q + a)]).sum(0)
    return out


def tells(sessions, body):
    """How well a syllable tells what its caller feels or has before it: learned on every other session of a body's life, tried on the others, call against call within a session (0.5: nothing)."""
    rows = [(i, w, [f(S, body, t) for f in ABOUT.values()]) for i, S in enumerate(sessions) for t, k, w, _, _ in S[body]["acts"] if k == "Talk"]
    ses, words, X = np.array([r[0] for r in rows]), np.unique([r[1] for r in rows], return_inverse=True)[1], np.array([r[2] for r in rows], float)
    out = {}
    for j, name in enumerate(ABOUT):
        v = X[:, j]
        high = v > max(np.median(v), .1 if name in ("tension", "ache", "weight", "thirst", "chill", "damp") else -9) if name in FELT else v > .5
        got = []
        for odd in (0, 1):
            learn = ses % 2 == odd
            n = np.bincount(words[learn], minlength=words.max() + 1)
            score = (np.bincount(words[learn], high[learn].astype(float), words.max() + 1) + 5 * high[learn].mean()) / (n + 5)
            for i in np.unique(ses[~learn]):
                q = ses == i
                n1, n0 = high[q].sum(), (~high[q]).sum()
                if n1 >= 10 and n0 >= 10:
                    x = score[words[q]]
                    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
                    rank = (np.cumsum(cnt) - (cnt - 1) / 2)[inv]                                   # mean ranks, ties shared
                    got.append((odd, (rank[high[q]].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)))
        halves = [np.mean([g for o, g in got if o == odd]) for odd in (0, 1) if any(o == odd for o, _ in got)]
        out[name] = float(np.mean(halves)) if halves else float("nan")
    return out


def which(series, choice, perms=300, seed=0, span=300, least=40):
    """Does it matter WHICH syllable was heard? The association (G) of the syllable with a choice of the hearer, against shuffles of the syllables among the calls of the same two bodies within the
    same 300 moments. series: lists of sessions of the same bodies; choice(S, hearer, t) -> a kind or None. Returns how many, z, p, bits a call."""
    r, G0, GP, n = np.random.default_rng(seed), 0., np.zeros(perms), 0

    def g(a, b):
        T = np.zeros((a.max() + 1, b.max() + 1))
        np.add.at(T, (a, b), 1)
        E = T.sum(1, keepdims=True) * T.sum(0, keepdims=True) / T.sum()
        return 2 * (T[T > 0] * np.log(T[T > 0] / E[T > 0])).sum()
    for sessions in series:
        box = {}
        for i, S in enumerate(sessions):
            for s, h, t, w, _ in heard(S)[0]:
                y = choice(S, h, t)
                if y is not None:
                    box.setdefault((s, h), []).append((i * 10 ** 6 + t // span, w, y))
        for v in box.values():
            if len(v) >= least:
                gr = np.array([x[0] for x in v])
                a, b = (np.unique([x[k] for x in v], return_inverse=True)[1] for k in (1, 2))
                base = np.lexsort((np.arange(len(a)), gr))
                G0, n = G0 + g(a, b), n + len(v)
                for k in range(perms):
                    p = np.empty(len(a), int)
                    p[base] = a[np.lexsort((r.random(len(a)), gr))]
                    GP[k] += g(p, b)
    return dict(calls=n, z=float((G0 - GP.mean()) / GP.std()), p=float((1 + (GP >= G0).sum()) / (1 + perms)), bits=float((G0 - GP.mean()) / (2 * n * np.log(2))))


def next_kind(S, h, t):
    a = next_act(S, h, t + 1)
    return a and a[0]


def last_kind(S, h, t, within=25):
    times = S[h].setdefault("times", np.array([a[0] for a in S[h]["acts"]]))
    i = int(np.searchsorted(times, t, side="right")) - 1
    return S[h]["acts"][i][1] if i >= 0 and times[i] >= t - within else None


def count(cache, names, sessions=12, seed=0):
    """Everything that is told of the calls in the big world. Intervals: whole sessions resampled within each series."""
    keep = ("acts", "felt", "asleep", "seen", "water", "food", "x", "y")                                  # the rest is not needed and fills the memory
    L = {g: [{b: {k: v for k, v in s.items() if k in keep} for b, s in session(cache, g, i).items()} for i in range(sessions)] for g in names}
    keys, r = [(g, i) for g in names for i in range(sessions)], np.random.default_rng(seed)
    draws = [[(g, i) for g in names for i in r.integers(sessions, size=sessions)] for _ in range(1000)]

    def with_interval(f):
        b = [f(q) for q in draws]
        return [round(float(x), 4) for x in (f(keys), *np.percentile(b, [2.5, 97.5]))]
    out = {}
    calls = {k: heard(L[k[0]][k[1]]) for k in keys}
    out["calls"], out["heard"] = sum(c[1] for c in calls.values()), sum(len(c[0]) for c in calls.values())
    near = both = 0
    for k in keys:
        S = L[k[0]][k[1]]
        for i, a in enumerate(BODIES):
            for b in BODIES[i + 1:]:
                w = ~S[a]["asleep"] & ~S[b]["asleep"]
                near, both = near + (w & (np.hypot(S[a]["x"] - S[b]["x"], S[a]["y"] - S[b]["y"]) <= REACH)).sum(), both + w.sum()
    out["share of waking time two bodies are within earshot"] = round(float(near / both), 4)
    T = {(g, b): tells(L[g], b) for g in names for b in BODIES}
    out["what a syllable tells of its caller (0.5: nothing)"] = {n: dict(mean=round(float(np.nanmean([t[n] for t in T.values()])), 3), lives_above_055=int(sum(t[n] > .55 for t in T.values())), lives=len(T),
                                                                            each=[None if np.isnan(t[n]) else round(t[n], 3) for t in T.values()]) for n in ABOUT}
    R = {t: {k: around(L[k[0]][k[1]], t) for k in keys} for t in TRIGGERS}

    def change(q, trigger, rings, what=1):                                                               # points, after less before
        A = sum(R[trigger][k][rings].sum(0) for k in q)
        return 100 * (A[0, what] / A[0, 0] - A[1, what] / A[1, 0])
    out["seldom chosen acts after less before a call, points, by distance"] = {f"{lo}-{int(hi)}": with_interval(lambda q, z=z: change(q, "Talk", [z])) for z, (lo, hi) in enumerate(RINGS)}
    ear = lambda q, t, what=1: change(q, t, [0, 1, 2, 3], what) - change(q, t, [6], what)
    A = sum(R["Talk"][k] for k in keys)
    out["seldom chosen acts, per cent: within ten cells after, before; beyond fourteen after, before"] = [round(float(100 * x), 1) for x in (*(A[:4].sum(0)[:, 1] / A[:4].sum(0)[:, 0]), *(A[6][:, 1] / A[6][:, 0]))]
    out["within ten cells less beyond fourteen, points, around each act of the other"] = {t: with_interval(lambda q, t=t: ear(q, t)) for t in TRIGGERS}
    out["sessions in which a call does it"] = [int(sum(ear([k], "Talk") > 0 for k in keys)), len(keys)]
    out["calls after less before a call, points (an answer?)"] = with_interval(lambda q: ear(q, "Talk", 2))
    M = {k: np.array([[np.nansum(v), np.isfinite(v).sum()] for v in [np.array([toward(L[k[0]][k[1]], h, s, t + 1) for s, h, t, w, d in calls[k][0]])]])[0] for k in keys}
    out["cells moved toward the caller in the next fifty moments"] = with_interval(lambda q: sum(M[k][0] for k in q) / sum(M[k][1] for k in q))
    out["does it matter which syllable: the next act"] = which(list(L.values()), next_kind)
    out["and the last act before the call, which it cannot have caused"] = which(list(L.values()), last_kind)
    return out


if __name__ == "__main__":
    folders = dict(a.split("=") for a in sys.argv[2:])
    if folders:
        read(sys.argv[1], folders)
    names = sorted({p.name.split("_")[0] for p in Path(sys.argv[1]).glob("*.pkl")})
    out = count(sys.argv[1], names)
    (Path(__file__).resolve().parent / "data" / "voices.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
