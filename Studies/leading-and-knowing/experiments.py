"""The runs of PREDICTIONS.md. Each function returns, and saves in results/, what every world gave: [world, arm, session, column], arm 0 the
mean of the bodies with relief, arm 1 of those with relief at random. Which bodies have which changes from world to world."""
from pathlib import Path

import numpy as np

import meadow as M

OUT = Path(__file__).resolve().parent / "results"
c = M.col


def two_arms(worlds, name=None, a=1, b=2, by="relief", **kw):
    """Three bodies of a kind against three of another in the same meadow; odd worlds one way round, even worlds the other.
    The kinds differ in their teacher (1 relief, 2 relief at random) or, with `by`, in another number that every body has of its own."""
    worlds = np.array(list(worlds))
    out = np.empty((len(worlds), 2, kw.get("sessions", 12), len(M.COLUMNS)))
    for odd in (1, 0):
        sel = worlds % 2 == odd
        first = [a, b] * 3 if odd else [b, a] * 3
        if by != "relief":
            A = M.run(M.params(**{**kw, by: first}), worlds[sel])
            on = np.array(first) == a
            out[sel, 0], out[sel, 1] = A[:, on].mean(1), A[:, ~on].mean(1)
            continue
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
    """What was saved, in today's order of columns (a count that did not exist yet is nan)."""
    z = np.load(OUT / f"{name}.npz")
    A, cols = z["A"].astype(float), [str(x) for x in z["columns"]]
    if cols == list(M.COLUMNS):
        return A
    out = np.full(A.shape[:-1] + (len(M.COLUMNS),), np.nan)
    for i, n in enumerate(cols):
        out[..., c(n)] = A[..., i]
    return out


def M1():
    """The meadow as a stand-in for the big world."""
    if not have("M1_kind8"):
        two_arms(HUNDRED, "M1_kind8")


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


# --- asked on 27 December, 02:25 and 03:10 --------------------------------------------------------------------------------
def F3():
    """The third door: what is read of thirst is one more number a choice is made from. (T1 is read from F3_felt.)"""
    for name, kw in {"felt": {}, "known": dict(known=1, felt_hidden=1), "known_false": dict(known=1, felt_hidden=1, mouth_true=0.),
                     "neither": dict(felt_hidden=1), "both": dict(known=1)}.items():
        if not have(f"F3_{name}"):
            two_arms(FORTY, f"F3_{name}", mouth_sensed=1, mouth_hidden=1, read_mouth=1, **kw)


def D1():
    """A state as a sign for something that does not ease it: pressing puts the lamp out only when thirsty (6), only when not (7)."""
    for lamp in (6, 7):
        if not have(f"D1_lamp{lamp}"):
            two_arms(FORTY, f"D1_lamp{lamp}", lamp=lamp, lamp_every=100, lamp_for=50, lamp_need=.2, read_belly=1)


LESSON = dict(sessions=20, lesson_to=6, test_from=18, mouth_sensed=1, read_mouth=1, relief=[1] * 6, relief2=[1] * 6)


def S2(worlds=FORTY, tag=""):
    """A silent lesson: a sign that went with thirst while nothing could be done about it. Arm 0: the sign told of the body's own mouth, arm 1: of another's."""
    for name, kw in {"a": dict(wakes=1), "b": {}}.items():
        if not have(f"S2_{name}{tag}"):
            two_arms(worlds, f"S2_{name}{tag}", a=1., b=0., by="mouth_true", mouth_hidden=1, silent_from=6, silent_to=18, **LESSON, **kw)
    if not have(f"S2_c{tag}"):          # in view and true all through life; arm 0: relief, arm 1: relief at random
        two_arms(worlds, f"S2_c{tag}", **{k: v for k, v in LESSON.items() if not k.startswith("relief")})


def F4():
    """When the feeling fades and the words remain."""
    fade = dict(thirst_gain=.25, gain_from=12)
    for name, kw in {"0_healthy": {}, "1_fading": fade, "2_words_open": dict(fade, wakes=1), "3_words_closed": dict(fade, wakes=1, keep_from=12)}.items():
        if not have(f"F4_{name}"):
            two_arms(FORTY, f"F4_{name}", sessions=24, mouth_sensed=1, mouth_hidden=1, read_mouth=1, **kw)


def M6():
    """The shape of a need against its size."""
    for power, caps in ((1., (.1, .2, .3, .4)), (2., (.1, .2, .4, 1.)), (.5, (.2, .4))):
        for cap in caps:
            if not have(f"M6_power{power}_cap{cap}"):
                two_arms(FORTY, f"M6_power{power}_cap{cap}", need_power=power, mouth_felt=cap)


def M7():
    """A quarter of the water: is it worth crediting the steps before?"""
    for name, trace in (("trace", .8), ("last_act", 0.)):
        if not have(f"M7_{name}"):
            two_arms(FORTY, f"M7_{name}", trace=trace, water_springs=15, water_ponds=6)


def M8():
    """How long a way can relief teach? Half of the water, and credit that reaches further back."""
    for name, kw in {"half_usual": dict(water_springs=30, water_ponds=12), "half_long": dict(water_springs=30, water_ponds=12, trace=.95, gamma=.97),
                     "usual_long": dict(trace=.95, gamma=.97)}.items():
        if not have(f"M8_{name}"):
            two_arms(FORTY, f"M8_{name}", **kw)


def M9():
    """Is it the need, or the yardstick? Relief in a fixed unit; and M4 and M6 lived again (20 worlds) with relief's net word for drinking counted."""
    for cap in (.4, 1., .1, .2):
        if not have(f"M9_fixed_cap{cap}"):
            two_arms(FORTY, f"M9_fixed_cap{cap}", mouth_felt=cap, fixed_unit=34.)
    for power, caps in ((2., (.05, .1, .2, .3, .4, .6, .8, 1.)), (1., (.05, .1, .2, .3, .4, .6)), (.5, (.1, .2, .4, .6))):
        for cap in caps:
            if not have(f"M9_own_power{power}_cap{cap}"):
                two_arms(range(1, 21), f"M9_own_power{power}_cap{cap}", need_power=power, mouth_felt=cap)


def M10():
    """What stands in the way where water is far? A hand that goes toward something can only be chosen when that something is in sight."""
    for name, kw in {"half_offered": dict(water_springs=30, water_ponds=12), "usual_offered": {}}.items():
        if not have(f"M10_{name}"):
            two_arms(FORTY, f"M10_{name}", offered=1, **kw)


def M11():
    """The empty hand again: hands as before, and one more number that says plainly whether there is water in sight."""
    if not have("M11_half_plain"):
        two_arms(FORTY, "M11_half_plain", plain=1, water_springs=30, water_ponds=12)


def F5():
    """A fourth door: what a body can know of its thirst by its own deeds."""
    for name, kw in {"usual": {}, "temp0.25": dict(temp=.25), "temp0.125": dict(temp=.125), "offered": dict(offered=1)}.items():
        if not have(f"F5_{name}"):
            two_arms(FORTY, f"F5_{name}", deeds=1, **kw)


def shared(A, arm, counts, last=6):
    """How much of thirst's movement some of the six counts of own deeds share (R^2 of a straight line), for each world: the sums of the last sessions of a kind of body.
    counts: 0-2 going (over 5, 20, 60 acts), 3-5 drinking."""
    n = A[:, arm, -last:, c("n_dc")].sum(-1)
    m = np.stack([A[:, arm, -last:, c(f"dm_{i}")].sum(-1) for i in range(7)], -1) / n[:, None]
    S = np.empty((len(A), 7, 7)); o = 0
    for a in range(7):
        for b in range(a, 7):
            S[:, a, b] = S[:, b, a] = A[:, arm, -last:, c(f"dc_{o}")].sum(-1) / n - m[:, a] * m[:, b]; o += 1
    k = [1 + i for i in counts]
    return np.array([s[0, k] @ np.linalg.solve(s[np.ix_(k, k)] + 1e-12 * np.eye(len(k)), s[0, k]) / s[0, 0] for s in S])


if __name__ == "__main__":
    import sys
    import time
    for name in sys.argv[1:]:
        t = time.time()
        globals()[name]()
        print(name, "done in", round(time.time() - t), "s", flush=True)
