"""The C code against the code it stands for: ELEMER's reader (endolexis) and ELEMER's two teachers (elemer_grid.GridReaders).
    ENDOLEXIS=path/to/endolexis pytest tests
"""
import ctypes as C
import os
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "Clients" / "elemer" / "elemer")]
import meadow as M                                                                                     # noqa: E402

ENDO = os.environ.get("ENDOLEXIS", str(Path(__file__).resolve().parents[3] / "Clients" / "elemer" / "endolexis"))
M.build()
needs_engine = pytest.mark.skipif(not Path(ENDO).exists(), reason="set ENDOLEXIS to the endolexis folder")


def engine():
    import elemer_grid as g
    g.ei.setup(ENDO)
    g.use_kind(8)
    return g, g.make_readers()


@needs_engine
def test_reader_is_endolexis_reader():
    """The same life, moment by moment: every reading of every felt state is the same."""
    from readers import read_life
    g, _ = engine()
    import endolexis.toyworld.olvaso as ol
    from endolexis.toyworld.olvaso import Olvaso

    class StableNumpy:              # numpy's argsort breaks ties by the processor it runs on; a port can only follow a stable order
        def __getattr__(self, k):
            return (lambda a, *x, **y: np.argsort(a, kind="stable")) if k == "argsort" else getattr(np, k)
    ol.np = StableNumpy()
    r = np.random.default_rng(3)
    n, day = 30000, 600
    awake = np.array([112 <= t % day < 512 for t in range(n)])
    F = np.empty((n, 11))
    F[0] = 0
    for t in range(1, n):                                                                              # eleven slow states
        F[t] = .995 * F[t - 1] + r.normal(0, .1, 11)
    X = np.c_[F[:, 6] + r.normal(0, .1, n), F[:, 5] * .5 + r.normal(0, .5, n)]
    p = Olvaso(2, 11, threshold=np.inf, max_words=10, radius=3 * np.sqrt(2 / 3), memory=300, doubt_memory=3000, doubt_limit=.1, adapt=300,
               adapt_mode="both", slow_fit=True, min_occasions=g.ei.MIN_OCCASIONS)
    p.soft, p.room, p.recur, p.grow_to = True, g.ei.ROOM, g.ei.RECUR, g.ei.GROW * p.max_words
    was, out = True, np.zeros((n, 11), bool)
    for t in range(n):
        if awake[t]:
            if not was:
                p.housekeeping(merge_dist=0)
            _, R = p.live(X[t], F[t])
            out[t] = (R[:11] >= 0) | (R[11:] >= 0)
        else:
            p.sleep_moment(F[t])
        was = awake[t]
    got, words = read_life(X, F, awake)
    assert out.any() and np.array_equal(out, got) and words == int(p.alive.sum())


@needs_engine
def test_teachers_are_elemers_teachers():
    """What the hands learned in the meadow, learned again by ELEMER's own class from the same choices, is the same."""
    g, Readers = engine()
    lib, d = C.CDLL(str(M.LIB)), M.params(sessions=1, session_len=30000, relief=[1] * 6, mouth_sensed=1)
    nd, mx = 11 + 116 + 1, 12000
    X, A, D, S = np.zeros((mx, nd), np.float32), np.zeros(mx, np.int32), np.zeros(mx), np.full(mx, np.nan)
    W, V = np.zeros((16, nd), np.float32), np.zeros((16, nd), np.float32)
    ptr = lambda a, t: a.ctypes.data_as(C.POINTER(t))
    lib.meadow_debug(2, C.c_long(mx), ptr(X, C.c_float), ptr(A, C.c_int), ptr(D, C.c_double), ptr(S, C.c_double), ptr(W, C.c_float), ptr(V, C.c_float))
    out = (M.Stats * 6)()
    lib.meadow_run(C.byref(M._fill(d)), out, None)
    lib.meadow_debug_n.restype = C.c_long
    n = lib.meadow_debug_n()
    lib.meadow_debug(-1, C.c_long(0), None, None, None, None, None, None)
    m = object.__new__(Readers)
    m.V, m.W, m.t = np.zeros((16, nd)), np.zeros((16, nd)), 0
    m.relief_arm, m.relief_trace, m.lr = "on", True, .05
    m.relief_pending, m.relief_pool, m.relief_signals = [], [], []
    m.rel_n, m.rel_mu, m.rel_m2, m.rng = 0, 0.0, 0.0, np.random.default_rng(0)
    for i in range(n):
        x = X[i, :-1].astype(float)
        if D[i] < 0:                                          # the first choice of a day: the night is not credited
            m.__dict__["chain_prev"] = None
        m.discomfort = D[i] if D[i] >= 0 else -D[i] - 1
        m._chain(int(A[i]), x)
    for i in range(n):                                        # the world's answer: SteadyReaders._settle
        if np.isnan(S[i]):                                    # night fell before the answer came
            continue
        xb = np.r_[X[i, :-1].astype(float), 1.0]
        m.W[A[i]] += min(m.lr, 1 / float(xb @ xb)) * (S[i] - float(m.W[A[i]] @ xb)) * xb
    assert n > 4000
    assert np.abs(m.V - V).max() < 1e-3 * np.abs(V).max()
    assert np.abs(m.W - W).max() < 1e-3 * np.abs(W).max()


def test_same_seeds_same_lives():
    d = M.params(sessions=1, session_len=20000)
    assert np.array_equal(M.one({**d, "seed": 5}), M.one({**d, "seed": 5}))
    assert not np.array_equal(M.one({**d, "seed": 5}), M.one({**d, "seed": 6}))


def test_an_unlinked_mouth_is_unlinked():
    d = M.params(sessions=2, mouth_sensed=1, mouth_true=[1, .6, 0, 1, .6, 0])
    A = M.one({**d, "seed": 9})
    r = A[:, 1, M.col("goes_with")]
    assert r[0] > .95 and r[3] > .95 and .4 < r[1] < .9 and .4 < r[4] < .9 and r[2] < .1 and r[5] < .1


# --- the parts added on 27 December: they change nothing where they are not used, and do what they say where they are ---------------
def test_published_runs_come_out_again():
    """The first four sessions of worlds 1 and 2 of M1, run today, are those of the saved file (every count that existed then). Not all twelve: another processor or
    compiler rounds the last digit differently, one day a choice falls the other way, and from then on it is another life."""
    import experiments as E
    old, new = E.load("M1_kind8")[:2, :, :4], E.two_arms([1, 2])[:, :, :4]
    there = np.isfinite(old)
    assert there.any() and np.allclose(old[there], new[there], rtol=1e-4, atol=1e-5)


def _reader(lib):
    lib.rd_new.restype = C.c_void_p
    lib.rd_new.argtypes = [C.c_int, C.c_int, C.c_int, C.c_double]
    for f in (lib.rd_live, lib.rd_listen):
        f.argtypes = [C.c_void_p, C.POINTER(C.c_double), C.POINTER(C.c_double)]
    lib.rd_called.argtypes = [C.c_void_p, C.c_int, C.POINTER(C.c_double)]
    return lib, lib.rd_new(1, 4, 10, float(3 * np.sqrt(1 / 3)))


def _moment(lib, r, how, sign, thirst, noise):
    x, f = (C.c_double * 1)(sign), (C.c_double * 4)(noise.normal(.2, .05), thirst, noise.normal(.35, .1), noise.normal(0, .1))
    how(r, x, f)


def test_words_call_up_what_they_mean_and_a_closed_dictionary_stays_as_it_is():
    lib, r = _reader(C.CDLL(str(M.LIB)))
    noise, dry = np.random.default_rng(1), 0.
    for t in range(60000):                                                                             # a mouth that dries for 300 moments, wetted at random times
        dry = 0. if noise.random() < 1 / 250 else min(1., dry + 1 / 300)
        _moment(lib, r, lib.rd_live, 1 - dry + noise.normal(0, .02), .4 * dry + noise.normal(0, .02), noise)
    raw, said = C.c_double(), {}
    for name, dry in (("dry", 1.), ("wet", .05), ("dry again", 1.)):                                    # the sign alone; the thirst itself is nought
        for t in range(3000):
            _moment(lib, r, lib.rd_listen, 1 - dry + noise.normal(0, .02), 0., noise)
        said[name] = raw.value if lib.rd_called(r, 1, C.byref(raw)) else None
    assert abs(said["dry"] - .4) < .05 and (said["wet"] is None or said["wet"] < .1)
    assert abs(said["dry again"] - said["dry"]) < .02                                                  # three thousand moments without thirst have not changed what "dry" means
    for t in range(6000):                                                                              # an open dictionary is rewritten by them
        _moment(lib, r, lib.rd_live, noise.normal(0, .02), 0., noise)
    ok = lib.rd_called(r, 1, C.byref(raw))
    assert not ok or raw.value < .2


def test_a_held_body_does_nothing_and_the_sign_of_the_test_is_not_its_own():
    kw = dict(sessions=3, lesson_to=1, silent_from=1, silent_to=2, test_from=2, mouth_sensed=1, mouth_hidden=1, read_mouth=1, wakes=1, relief=[1] * 6, relief2=[1] * 6)
    A = M.run(M.params(**kw), [1, 2, 3, 4], procs=2)
    c = M.col
    assert (A[:, :, 0, c("acts")] == 0).all() and (A[:, :, 1:, c("acts")] > 5000).all()
    assert .2 < A[:, :, 0, c("parched")].mean() < .7                                                    # the mouth comes and goes in the lesson
    assert A[:, :, 1, c("woken")].max() == 0 and A[:, :, 2, c("woken")].mean() > .01                     # a silent sign wakes nothing
    assert abs(A[:, :, 2, c("own_dry")].mean() - A[:, :, 2, c("own_wet")].mean()) < .08


def test_lamps_that_answer_only_in_one_state():
    c = M.col
    A6, A7 = (M.run(M.params(sessions=4, lamp=L, lamp_every=100, lamp_for=50, lamp_need=.2), [1, 2], procs=2) for L in (6, 7))
    lead = lambda A: (A[:, :, -1, c("press_thirst_hi")] - A[:, :, -1, c("press_thirst_lo")]).mean()     # noqa: E731
    assert lead(A6) > .05 and lead(A7) < -.05


def test_what_was_added_changes_nothing_while_it_is_off_and_does_what_it_says_when_on():
    c, kw = M.col, dict(sessions=3, water_springs=30, water_ponds=12)
    A = M.run(M.params(**kw), [1, 2], procs=2)
    F = M.run(M.params(**kw, fixed_unit=34.), [1, 2], procs=2)
    G = M.run(M.params(**kw, offered=1), [1, 2], procs=2)
    P = M.run(M.params(**kw, plain=1), [1, 2], procs=2)
    assert .01 < A[:, :, -1, c("unit")].mean() < .1 and A[:, :, -1, c("cut")].mean() > .1               # the body's own yardstick, and how often a drink's easing is cut off
    assert not np.allclose(F[..., c("says_go")], A[..., c("says_go")])
    lib, n, nd = C.CDLL(str(M.build())), 30000, 11 + 115 + 1
    p = lambda a, t: a.ctypes.data_as(C.POINTER(t))                                                     # noqa: E731
    for offered in (0, 1):                                                                              # is "toward water" ever chosen with no water in sight?
        X, D, S, W, V = np.zeros((n, nd), np.float32), np.zeros(n), np.zeros(n), np.zeros((16, nd), np.float32), np.zeros((16, nd), np.float32)
        a, k = np.zeros(n, np.int32), np.zeros(n, np.int32)
        lib.meadow_debug(0, C.c_long(n), p(X, C.c_float), p(a, C.c_int), p(D, C.c_double), p(S, C.c_double), p(W, C.c_float), p(V, C.c_float))
        lib.meadow_debug_places(p(k, C.c_int))
        M.one(M.params(**kw, offered=offered))
        lib.meadow_debug_n.restype = C.c_long
        m = lib.meadow_debug_n()
        lib.meadow_debug(-1, C.c_long(0), None, None, None, None, None, None)
        lib.meadow_debug_places(None)
        in_vain = ((a[:m] == 3) & ((k[:m] & 16) == 0)).sum()
        assert (in_vain == 0) if offered else (in_vain > 50)
    assert G[:, :, -1, c("drinks")].mean() > 0 and abs(P[..., c("x2")].mean() - A[..., c("x2")].mean() - 1) < 1.5   # one more number in view


def test_listening_to_its_own_deeds_changes_nothing_in_a_life_and_the_shares_are_shares():
    import experiments as E
    c = M.col
    A = M.run(M.params(sessions=3), [1, 2], procs=2)
    B = M.run(M.params(sessions=3, deeds=1), [1, 2], procs=2)
    told = {n for n in M.COLUMNS if n.startswith(("deed_", "n_deed", "n_dc", "dm_", "dc_"))}
    same = [c(n) for n in M.COLUMNS if n not in told]
    assert np.array_equal(A[..., same], B[..., same], equal_nan=True)                                   # what is read there reaches nothing
    assert A[..., c("n_dc")].sum() == 0 and (B[..., c("n_dc")] > 1000).all()
    arms = np.stack([B[:, ::2].mean(1), B[:, 1::2].mean(1)], 1)
    going, both = E.shared(arms, 0, (0, 1, 2)), E.shared(arms, 0, range(6))
    assert (going >= 0).all() and (both >= going - 1e-9).all() and (both < 1).all()


# --- voices ---------------------------------------------------------------------------------------------------------------------------
PAIR = dict(bodies=2, sessions=2, relief=1, company=0., field=40, water_springs=4, water_ponds=0, fruit_trees=42, rocks=80, voice=1)
v = lambda A, n: A[..., M.col(n)]


def test_nobody_hears_where_all_are_deaf_and_the_near_hear_where_they_are_not():
    deaf, ears = (np.array([M.one({**M.params(**PAIR, deaf=d), "seed": w}) for w in (3, 4)]) for d in (1, 0))
    assert v(deaf, "calls").min() > 50 and v(deaf, "heard").sum() == 0 and v(deaf, "n_kept_dry").sum() == 0
    assert v(ears, "heard").min() > 10 and v(ears, "heard").sum() < v(ears, "calls").sum()                    # some are out of earshot
    all_near = np.array([M.one({**M.params(**PAIR, voice_loud=6.), "seed": w}) for w in (3, 4)])
    reached = v(all_near, "heard")[:, ::-1] / v(all_near, "calls")
    assert reached.min() > .97 and reached.max() <= 1                                                          # loud enough, every call reaches the other (but for the first moment of a day)


def test_the_bell_stands_at_the_water_as_often_as_it_is_told():
    for part in (0., .5, 1.):
        A = np.array([M.one({**M.params(**PAIR, deaf=1, bell_every=150, bell_true=part), "seed": w}) for w in (5, 6)])
        heard = v(A, "heard").sum()
        assert heard > 600 and abs(v(A, "heard_water").sum() / heard - part) < .05


def test_the_keeper_brings_water_to_the_caller_and_the_same_to_the_other():
    A = np.array([M.one({**M.params(sessions=2, relief=1, answer=[1, 2, 0, 1, 2, 0]), "seed": w}) for w in (7, 8)])
    given = v(A, "given").sum((0, 2))
    assert given[0] > 50 and given[3] > 50 and given[2] == given[5] == 0
    assert .5 < given[1] / given[0] < 1.1 and .5 < given[4] / given[3] < 1.1                                  # water goes in only where there is room for it


def test_the_thirst_of_the_other_makes_tense():
    A, B = (np.array([M.one({**M.params(**PAIR, deaf=1, share=x), "seed": w}) for w in (9, 10)]) for x in (0., 1.))
    assert abs(v(A, "tension")).max() < .02
    assert np.abs(v(B, "tension") - v(B, "thirst_mean")[:, ::-1]).max() < .03                                  # each is as tense as the other is thirsty


def test_the_ground_hears_of_every_act():
    """The relief teacher with a ground, learned again in plain numpy from the same choices, is the same."""
    lib, d = C.CDLL(str(M.LIB)), M.params(sessions=1, session_len=20000, relief=1, ground=1)
    nd, mx = 11 + 115 + 1, 9000
    X, A, D, S = np.zeros((mx, nd), np.float32), np.zeros(mx, np.int32), np.zeros(mx), np.full(mx, np.nan)
    W, V, G = np.zeros((16, nd), np.float32), np.zeros((16, nd), np.float32), np.zeros(nd, np.float32)
    ptr = lambda a, t: a.ctypes.data_as(C.POINTER(t))
    lib.meadow_debug(1, C.c_long(mx), ptr(X, C.c_float), ptr(A, C.c_int), ptr(D, C.c_double), ptr(S, C.c_double), ptr(W, C.c_float), ptr(V, C.c_float))
    lib.meadow_debug_ground(ptr(G, C.c_float))
    out = (M.Stats * 6)()
    lib.meadow_run(C.byref(M._fill({**d, "seed": 11})), out, None)
    lib.meadow_debug_n.restype = C.c_long
    n = lib.meadow_debug_n()
    lib.meadow_debug(-1, C.c_long(0), None, None, None, None, None, None)
    lib.meadow_debug_ground(None)
    v, g, e, eg = np.zeros((16, nd)), np.zeros(nd), np.zeros((16, nd)), np.zeros(nd)
    rn, mu, m2, last = 0, 0., 0., None
    for i in range(n):
        x, fresh = X[i].astype(float), D[i] < 0                                                        # the first choice of a day: the night is not credited
        dis = D[i] if D[i] >= 0 else -D[i] - 1
        if fresh:
            e[:], eg[:], last = 0, 0, None
        if last is not None:
            k, x0, d0 = last
            q = d0 - dis
            rn += 1
            dr = q - mu
            mu += dr / rn
            m2 += dr * (q - mu)
            z = np.clip((q - mu) / (np.sqrt(m2 / max(rn - 1, 1)) + 1e-9), -2, 3)
            miss = z + .9 * ((v[A[i]] + g) @ x) - (v[k] + g) @ x0
            e *= .72
            eg *= .72
            e[k] += x0 / (x0 @ x0)
            eg += x0 / (x0 @ x0)
            v += .1 * miss * e
            g += .1 * miss * eg
        last = (int(A[i]), x, dis)
    assert n > 3000 and np.abs(g).max() > .01
    assert np.abs(v - V).max() < 1e-3 * np.abs(V).max() and np.abs(g - G).max() < 1e-3 * np.abs(G).max()


def test_a_journey_is_one_choice():
    """With journeys a voice from the water is reached far more often for each time it is followed, and following is chosen less often for each step it takes."""
    kw = dict(**PAIR, deaf=1, bell_every=50, bell_true=1., offered=1, ground=1)
    A, B = (np.array([M.one({**M.params(**kw, journey=j), "seed": w}) for w in (21, 22, 23)]) for j in (0, 1))
    led = [v(x, "led_drinks").sum() / (v(x, "follow_dry").sum() + v(x, "follow_wet").sum()) for x in (A, B)]
    assert led[1] > 2 * led[0]
