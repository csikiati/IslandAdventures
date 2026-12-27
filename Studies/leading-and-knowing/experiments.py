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


# --- voices: arms are bodies here, [world, body, session, column], and only the columns that matter are kept -----------------------------------------------
SIXTY = range(1, 61)
PAIR = dict(bodies=2, field=40, water_springs=4, water_ponds=0, fruit_trees=42, rocks=80, voice=1, common=0, company=0.)
OF_VOICES = [n for n in M.COLUMNS if M.COLUMNS.index(n) >= c("calls")] + ["acts", "thirsty", "pressing", "thirst_mean", "tension", "seen", "near2", "drinks", "go_lo", "go_hi", "drink_lo", "drink_hi", "says_go", "disc",
                                                                         "toward_body", "away_body", "water_reach"]


def bodies(name, worlds=SIXTY, **kw):
    if not have(name):
        A = M.run(M.params(**kw), worlds)
        OUT.mkdir(exist_ok=True)
        np.savez_compressed(OUT / f"{name}.npz", A=A[..., [c(n) for n in OF_VOICES]].astype(np.float32), columns=OF_VOICES, worlds=np.array(list(worlds)))


def V1(worlds=SIXTY):
    """The bodies of a world: answered, the same water unearned (both with relief); the same two with relief at random; nobody comes (relief, relief at random)."""
    bodies("V1", worlds, relief=[1, 1, 2, 2, 1, 2], answer=[1, 2, 1, 2, 0, 0])


def V2(worlds=SIXTY, tag="", **more):
    """The first body has relief, the second relief at random."""
    for name, kw in {"never": dict(bell_true=0.), "half": dict(bell_true=.5), "always": dict(bell_true=1.), "half_word": dict(bell_true=.5, bell_words=1), "half_chance": dict(bell_true=.5, bell_words=2)}.items():
        bodies(f"V2{tag}_{name}", worlds, **PAIR, relief=[1, 2], deaf=1, bell_every=150, **kw, **more)


def V2b():
    """With hands that can go only toward what is there."""
    V2(tag="b", offered=1)


def V4(worlds=SIXTY, tag="", **more):
    for sight in (0, 1):
        for deaf in (0, 1):
            bodies(f"V4{tag}_{'sight' if sight else 'everywhere'}_{'deaf' if deaf else 'ears'}", worlds, **PAIR, relief=1, sessions=24, deaf=deaf, share=1., share_sight=sight, **more)


def V4b():
    """Only the first pair was run."""
    V4(tag="b", offered=1)


# one ground for all hands, and hands that go only toward what is there
GROUND = dict(ground=1, offered=1)


def V1c():
    bodies("V1c", range(1, 41), relief=[1, 1, 2, 2, 1, 2], answer=[1, 2, 1, 2, 0, 0], **GROUND)


def V2c():
    for name, kw in {"never": dict(bell_true=0.), "always": dict(bell_true=1.), "always_without": dict(bell_true=1., ground=0), "half_word": dict(bell_true=.5, bell_words=1), "half_chance": dict(bell_true=.5, bell_words=2)}.items():
        bodies(f"V2c_{name}", range(1, 41), **{**PAIR, **GROUND, "relief": [1, 2], "deaf": 1, "bell_every": 50, "sessions": 24, **kw})


def V4c():
    """Only the first pair was run."""
    V4(tag="c", **GROUND)


# and going toward a voice lasts until it is there: to come is one deed
JOURNEY = dict(**GROUND, journey=1)


def V2d():
    for name, kw in {"never": dict(bell_true=0.), "always": dict(bell_true=1.), "half_word": dict(bell_true=.5, bell_words=1), "half_chance": dict(bell_true=.5, bell_words=2)}.items():
        bodies(f"V2d_{name}", range(1, 41), **{**PAIR, **JOURNEY, "relief": [1, 2], "deaf": 1, "bell_every": 50, "sessions": 24, **kw})


def V2e():
    """Each of the three taken away alone."""
    for name, kw in {"no_ground": dict(ground=0), "in_vain": dict(offered=0), "neither": dict(ground=0, offered=0)}.items():
        bodies(f"V2e_{name}", range(1, 41), **{**PAIR, **JOURNEY, "relief": [1, 2], "deaf": 1, "bell_every": 50, "bell_true": 1., "sessions": 24, **kw})


def V3d():
    for deaf in (0, 1):
        for company in (-.6, 0., .6):
            bodies(f"V3d_company{company}_{'deaf' if deaf else 'ears'}", range(1, 41), **{**PAIR, **JOURNEY, "company": company}, relief=1, sessions=24, deaf=deaf)


def V4d():
    V4(tag="d", **JOURNEY)


def V4long():
    """And a longer memory of one's own deeds (only the pairs that share wherever the other is were run)."""
    V4(tag="long", **JOURNEY, trace=.95, gamma=.97)


def V3long():
    """The same with nothing shared."""
    for deaf in (0, 1):
        bodies(f"V3long_{'deaf' if deaf else 'ears'}", SIXTY, **PAIR, **JOURNEY, relief=1, sessions=24, deaf=deaf, trace=.95, gamma=.97)


def V4more():
    """The two of the longer memory again, in new worlds."""
    for name, share in (("V4more_shared", 1.), ("V4more_nothing", 0.)):
        for deaf in (0, 1):
            bodies(f"{name}_{'deaf' if deaf else 'ears'}", range(61, 181), **PAIR, **JOURNEY, relief=1, sessions=24, deaf=deaf, trace=.95, gamma=.97, share=share)


def pooled(A, f, last=6, n=2000, seed=0):
    """A number made of sums over the worlds, with its 95% interval (worlds resampled). f gets a function (arm, column) -> sum over the last sessions and the worlds; arm may be a list."""
    S, r = A[:, :, -last:].sum(2), np.random.default_rng(seed)

    def g(which):
        T = S[which].sum(0)
        return f(lambda arm, name: T[np.atleast_1d(arm), c(name)].sum())
    b = [g(r.integers(len(S), size=len(S))) for _ in range(n)]
    return (float(g(np.arange(len(S)))), *(float(x) for x in np.nanpercentile(b, [2.5, 97.5])))


def side_by_side(*names):
    """Several batches of the same worlds as one: their arms one after the other."""
    return np.concatenate([load(n) for n in names], 1)


def lived(d, world, body):
    """One world run again with what one body chose from (at each choice: the act, the places open to it, its discomfort, and whether it is the first choice of a day)."""
    import ctypes as C
    M.build()
    lib, d, most = C.CDLL(str(M.LIB)), {**d, "seed": world, "mind_seed": world + 5_000_000}, 12000 * d["sessions"]
    nd, nh = 160, 18
    X, W, V = np.zeros((most, nd), np.float32), np.zeros((nh, nd), np.float32), np.zeros((nh, nd), np.float32)
    A, K, D, S = np.zeros(most, np.int32), np.zeros(most, np.int32), np.zeros(most), np.zeros(most)
    ptr = lambda a, t: a.ctypes.data_as(C.POINTER(t))
    lib.meadow_debug(body, C.c_long(most), ptr(X, C.c_float), ptr(A, C.c_int), ptr(D, C.c_double), ptr(S, C.c_double), ptr(W, C.c_float), ptr(V, C.c_float))
    lib.meadow_debug_places(ptr(K, C.c_int))
    lib.meadow_debug_felt(None)                                                                        # the library keeps what an earlier call has set
    lib.meadow_debug_ground(None)
    out = (M.Stats * (d["bodies"] * d["sessions"]))()
    lib.meadow_run(C.byref(M._fill(d)), out, None)
    lib.meadow_debug_n.restype = C.c_long
    n = lib.meadow_debug_n()
    lib.meadow_debug(-1, C.c_long(0), None, None, None, None, None, None)
    lib.meadow_debug_places(None)
    return dict(act=A[:n], place=K[:n], discomfort=np.where(D[:n] < 0, -D[:n] - 1, D[:n]), first=D[:n] < 0)


def what_a_call_brings(worlds=range(1, 21), later=(4, 8, 12, 16), last=.25):
    """V4d, seen afterwards: how much a caller's discomfort falls within the next choices, after a call and after anything else but drinking, at the water and elsewhere; one number for each life
    (the last quarter of it, the day not ending in between). With shared thirst and with nothing shared."""
    import json
    out = {}
    for name, share in (("shared", 1.), ("nothing shared", 0.)):
        d = M.params(**PAIR, **JOURNEY, relief=1, sessions=24, share=share)
        for w in worlds:
            for b in (0, 1):
                L = lived(d, w, b)
                n, day = len(L["act"]), np.cumsum(L["first"])
                for what, is_it in (("call", L["act"] == 15), ("anything else", (L["act"] != 15) & (L["act"] != 11))):
                    for where, at in (("at the water", (L["place"] & 4) > 0), ("elsewhere", (L["place"] & 4) == 0)):
                        i = np.where((np.arange(n) > n * (1 - last)) & is_it & at)[0]
                        i = i[i + later[-1] < n]
                        i = i[day[i] == day[i + later[-1]]]
                        out.setdefault(f"{name}, {where}, {what}", []).append([round(float(np.mean(L["discomfort"][i] - L["discomfort"][i + k])), 5) for k in later])
    (OUT / "V4d_brings.json").write_text(json.dumps(dict(choices_later=list(later), lives=out)))
    return out


def tables_of_voices():
    """The tables of RESULTS.md, V1 to V4, from the saved worlds (the last six sessions; mean and 95% interval, worlds resampled)."""
    t = lambda x, d=2: f"{x[0]:.{d}f} [{x[1]:.{d}f}, {x[2]:.{d}f}]"
    arm = lambda A, i, n: ci(late_bodies(A, n)[:, np.atleast_1d(i)].mean(1))
    share = lambda A, i, a, n: pooled(A, lambda g: 100 * g(i, a) / g(i, n))
    for name in ("V1", "V1c"):
        if have(name):
            A = load(name)
            print(f"\n{name}: thirst leads calling | calls in a hundred choices: thirsty, not, ratio | a caller is thirsty, anybody is | brought, drunk a day | time thirsty")
            for i, who in enumerate(("answered, relief", "unearned, relief", "answered, random", "unearned, random", "nobody comes, relief", "nobody comes, random")):
                print(f"{who:22s} {t(arm(A, i, 'call*'))} (slow {arm(A, i, 'call_slow*')[0]:.2f}) | {t(share(A, i, 'calls_dry', 'n_dry'))}, {t(share(A, i, 'calls_wet', 'n_wet'))}, "
                      f"{t(pooled(A, lambda g: g(i, 'calls_dry') / g(i, 'n_dry') / (g(i, 'calls_wet') / g(i, 'n_wet'))))} | {t(share(A, i, 'calls_dry', 'calls'), 1)}, {t(pooled(A, lambda g: 100 * g(i, 'n_dry') / (g(i, 'n_dry') + g(i, 'n_wet'))), 1)} | "
                      f"{arm(A, i, 'given')[0] / 72:.2f}, {arm(A, i, 'drinks')[0] / 72:.2f} | {t(arm(A, i, 'thirsty'))}")
    for tag in ("", "b", "c", "d", "e"):
        for k in ("never", "half", "always", "always_without", "half_word", "half_chance", "no_ground", "in_vain", "neither"):
            if have(f"V2{tag}_{k}"):
                A = load(f"V2{tag}_{k}")
                for i, who in enumerate(("relief", "random")):
                    word = t(pooled(A, lambda g: g(i, "follow_true") / g(i, "n_true") / (g(i, "follow_false") / g(i, "n_false")))) if k.startswith("half") else "-"
                    print(f"V2{tag} {k:14s} {who:6s}: thirst leads following {t(arm(A, i, 'follow*'))} (slow {arm(A, i, 'follow_slow*')[0]:.2f}) | follows, of a hundred: thirsty {t(share(A, i, 'follow_dry', 'n_kept_dry'), 1)}, not "
                          f"{t(share(A, i, 'follow_wet', 'n_kept_wet'), 1)} | from the water against not {word} | time thirsty {t(arm(A, i, 'thirsty'))} | relief's word {t(arm(A, i, 'says_follow'))}")
    for name in [f"V3d_company{x}" for x in (-.6, 0., .6)] + ["V3long", "V4more_shared", "V4more_nothing"] + [f"V4{x}_{y}" for x in ("", "b", "c", "d", "long") for y in ("everywhere", "sight")]:
        if have(name + "_ears") and have(name + "_deaf"):
            A = side_by_side(name + "_ears", name + "_deaf")
            for who, i in (("ears", [0, 1]), ("deaf", [2, 3])):
                print(f"{name:20s} {who}: calls {t(share(A, i, 'calls', 'acts'))}; with water in reach {t(share(A, i, 'calls_water', 'n_water'))}, elsewhere "
                      f"{t(pooled(A, lambda g: 100 * (g(i, 'calls') - g(i, 'calls_water')) / (g(i, 'acts') - g(i, 'n_water'))))} | tension leads calling at the water {t(arm(A, i, 'call_water_tense*'))} | thirsty {t(arm(A, i, 'thirsty'))}, "
                      f"in sight {t(arm(A, i, 'seen'), 3)}, within two cells {t(arm(A, i, 'near2'), 3)} | another came after a lone call {t(share(A, i, 'came', 'calls_alone'), 1)}"
                      + (f" | follows: thirsty {t(share(A, i, 'follow_dry', 'n_kept_dry'), 1)}, not {t(share(A, i, 'follow_wet', 'n_kept_wet'), 1)}, lead {t(arm(A, i, 'follow*'))}; callers at the water against others "
                         f"{t(pooled(A, lambda g: g(i, 'follow_true') / g(i, 'n_true') / (g(i, 'follow_false') / g(i, 'n_false'))))}; heard from the water {t(share(A, i, 'heard_water', 'heard'), 1)}%" if who == "ears" else ""))
            at = lambda g, i: g(i, "calls_water") / g(i, "n_water") / ((g(i, "calls") - g(i, "calls_water")) / (g(i, "acts") - g(i, "n_water")))
            e, d = [0, 1], [2, 3]
            print(f"{'':20s} ears against deaf: calls at the water, against elsewhere {t(pooled(A, lambda g: at(g, e) / at(g, d)))}; calls {t(pooled(A, lambda g: g(e, 'calls') / g(e, 'acts') / (g(d, 'calls') / g(d, 'acts'))))}; "
                  f"another came {t(pooled(A, lambda g: g(e, 'came') / g(e, 'calls_alone') / (g(d, 'came') / g(d, 'calls_alone'))))}; time thirsty {t(pooled(A, lambda g: g(e, 'thirsty') / g(d, 'thirsty')))}; "
                  f"in sight {t(pooled(A, lambda g: g(e, 'seen') / g(d, 'seen')))}")


def late_bodies(A, name, last=6):
    v = M.points(A, name[:-1]) if name.endswith("*") else A[..., c(name)]
    return v[..., -last:].mean(-1)


if __name__ == "__main__":
    import sys
    import time
    for name in sys.argv[1:]:
        t = time.time()
        globals()[name]()
        print(name, "done in", round(time.time() - t), "s", flush=True)
