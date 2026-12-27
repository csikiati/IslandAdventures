"""Does anything pass between the bodies by voice? Five series of twelve sessions of the big world (six bodies each; the last two series are the same six).

    python3 voices.py <cache folder> <name=folder of a series> ...        reads the sessions' own records once and keeps what is needed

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


if __name__ == "__main__":
    for row in read(sys.argv[1], dict(a.split("=") for a in sys.argv[2:])):
        print(*row)
