"""The runs of PREDICTIONS.md. Each function returns, and saves in results/, what every world gave: [world, arm, session, column], arm 0 the
mean of the bodies with relief, arm 1 of those with relief at random. Which bodies have which changes from world to world."""
from pathlib import Path

import numpy as np

import meadow as M

OUT = Path(__file__).resolve().parent / "results"
c = M.col


def two_arms(worlds, name=None, a=1, b=2, **kw):
    """Three bodies of a kind against three of another in the same meadow; odd worlds one way round, even worlds the other."""
    worlds = np.array(list(worlds))
    out = np.empty((len(worlds), 2, kw.get("sessions", 12), len(M.COLUMNS)))
    for odd in (1, 0):
        sel = worlds % 2 == odd
        first = [a, b] * 3 if odd else [b, a] * 3
        second = kw.get("relief2", None)
        extra = {} if second is None else {"relief2": [{a: b, b: a}[x] for x in first] if second == "swap" else second}
        A = M.run(M.params(**{**kw, "relief": first, "relief2": first, **extra}), worlds[sel])
        on = np.array(first) == a
        out[sel, 0], out[sel, 1] = A[:, on].mean(1), A[:, ~on].mean(1)
    if name:
        OUT.mkdir(exist_ok=True)
        np.savez_compressed(OUT / f"{name}.npz", A=out.astype(np.float32), columns=M.COLUMNS, worlds=worlds)
    return out


def late(A, name, last=6):
    """The last sessions' mean of a column (or, with a trailing *, of the points an act moves by): [world, arm]."""
    v = M.points(A, name[:-1]) if name.endswith("*") else A[..., c(name)]
    return v[..., -last:].mean(-1)


def ci(x, n=4000, seed=0):
    """Mean and its 95% interval, worlds resampled."""
    x = np.asarray(x, float)
    r = np.random.default_rng(seed)
    m = x[r.integers(len(x), size=(n, len(x)))].mean(1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def show(x, d=2):
    m, lo, hi = ci(x)
    return f"{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


# --- the batches ---------------------------------------------------------------------------------------------------------
FORTY, HUNDRED = range(1, 41), range(1, 101)


def have(name):
    return (OUT / f"{name}.npz").exists()


def load(name):
    return np.load(OUT / f"{name}.npz")["A"].astype(float)


def M2():
    """One thing removed at a time."""
    for name, kw in {"base": {}, "no_lasting_aim": dict(persist=0), "no_trace": dict(trace=0.), "never_full": dict(fill_limit=0), "blind_hands": dict(water_senses=0),
                     "press1": dict(need_power=1.), "press3": dict(need_power=3.)}.items():
        if not have(f"M2_{name}"):
            two_arms(FORTY, f"M2_{name}", **kw)


def M3():
    """Relief given to some and taken from others at session 12 of 36."""
    for eta in (.1, .05, .2, .025):
        if not have(f"M3_eta{eta}"):
            two_arms(FORTY, f"M3_eta{eta}", sessions=36, change_at=12, relief2="swap", eta=eta)
    if not have("M3_gamma0"):
        two_arms(FORTY, "M3_gamma0", sessions=36, change_at=12, relief2="swap", gamma=0.)


def M4():
    """How much need is enough: the most that a dry mouth is felt."""
    for cap in (.05, .1, .2, .3, .6, .8, 1.):
        if not have(f"M4_cap{cap}"):
            two_arms(FORTY, f"M4_cap{cap}", mouth_felt=cap)


def M5():
    """How another body near is felt: -0.6 calm ... 0.6 tense (0.6: M1)."""
    for w in (-.6, -.3, 0., .3):
        if not have(f"M5_company{w}"):
            two_arms(HUNDRED, f"M5_company{w}", company=w)


def F2():
    """The thirst that reaches the hands is blurred; the mouth is a sense, true or telling another tale. Relief in all six bodies
    would leave no comparison, so the two arms stay."""
    for true in (1., 0.):
        for blur in (0., .05, .1, .2, .4):
            if not have(f"F2_true{true}_blur{blur}"):
                two_arms(FORTY, f"F2_true{true}_blur{blur}", mouth_sensed=1, mouth_true=true, thirst_blur=blur)


def A1():
    """Lamps, for bodies whose thirst is felt at a quarter of its strength from the seventh session on."""
    for lamp in (3, 0, 2, 1, 5, 4):
        if not have(f"A1_lamp{lamp}"):
            two_arms(HUNDRED, f"A1_lamp{lamp}", sessions=18, thirst_gain=.25, gain_from=6, lamp=[lamp or 9] * 6, lamp_from=6)


def F1(worlds=FORTY):
    """Four lives: with two vocabularies that read."""
    for true in (1., .6, 0.):
        if not have(f"F1_true{true}"):
            two_arms(worlds, f"F1_true{true}", mouth_sensed=1, mouth_true=true, read_belly=1, read_mouth=1)


if __name__ == "__main__":
    import sys
    import time
    for name in sys.argv[1:]:
        t = time.time()
        globals()[name]()
        print(name, "done in", round(time.time() - t), "s", flush=True)
