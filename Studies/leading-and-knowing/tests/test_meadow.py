"""The C code against the code it stands for: ELEMER's reader (endolexis) and ELEMER's two teachers (elemer_grid.GridReaders).
    ENDOLEXIS=~/linux/endolexis pytest tests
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

ENDO = os.environ.get("ENDOLEXIS", str(Path.home() / "linux" / "endolexis"))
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
