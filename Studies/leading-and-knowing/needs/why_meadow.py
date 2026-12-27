"""Does `needs.why` find what we did to a need? Creatures of the meadow with one thing wrong, one body a world."""
import ctypes as C
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import meadow as M                                                                                 # noqa: E402
import needs                                                                                       # noqa: E402

THIRST, SLOW, DRIFT, TO_WATER, DRINK = 6, 9, 10, 3, 11
WRONG = {"nothing wrong": ({}, 0, None), "relief at random": ({}, 1, None),
         "felt 0.05 at most": (dict(mouth_felt=.05), 0, "too faint beside the others"), "late and loud (power 3)": (dict(need_power=3.), 0, "it shouts late"),
         "half of the water": (dict(water_springs=30, water_ponds=12), 0, "in need it reaches for what is not there"),
         "half of the water, no reaching in vain": (dict(water_springs=30, water_ponds=12, offered=1), 0, None),
         "even (power 1)": (dict(need_power=1.), 0, None)}


def lived(body, **kw):
    """The second half of one body's choices, and the mind it had at the end."""
    lib, n, nd = C.CDLL(str(M.LIB)), 9000 * kw.get("sessions", 12), 11 + 115 + 1
    X, A, K = np.zeros((n, nd), np.float32), np.zeros(n, np.int32), np.zeros(n, np.int32)
    D, S, F, W, V = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros((16, nd), np.float32), np.zeros((16, nd), np.float32)
    p = lambda a, t: a.ctypes.data_as(C.POINTER(t))                                                # noqa: E731
    lib.meadow_debug(body, C.c_long(n), p(X, C.c_float), p(A, C.c_int), p(D, C.c_double), p(S, C.c_double), p(W, C.c_float), p(V, C.c_float))
    lib.meadow_debug_places(p(K, C.c_int)); lib.meadow_debug_felt(p(F, C.c_double)); lib.meadow_debug_n.restype = C.c_long
    M.one(M.params(**kw))
    m = lib.meadow_debug_n()
    h = slice(m // 2, m)
    return X[h], A[h], K[h], np.where(D[h] < 0, -D[h] - 1, D[h]), F[h], W + V


def one(job):
    name, world, sessions = job
    kw, body, truth = WRONG[name]
    X, A, K, D, F, E = lived(body, seed=world, mind_seed=world + 5_000_000, relief=[1, 2] * 3, sessions=sessions, **kw)
    seen = (K & 16) > 0
    last = slice(-3000, None)

    def policy(x):
        z = np.asarray(x, float) @ E.T / .5
        z = np.exp(z - z.max(1, keepdims=True))
        return z / z.sum(1, keepdims=True)
    where = seen[last] & ~((K[last] & 4) > 0)
    r = {c: needs.lead(policy, X[last], c, TO_WATER, where=where)["points"] for c in (THIRST, SLOW, DRIFT)}
    leads = r[THIRST] > max(3, 3 * abs(r[SLOW]), 3 * abs(r[DRIFT]))
    w = needs.why(F, D, A, DRINK, TO_WATER, seen)
    return dict(name=name, world=world, truth=truth, lead=r[THIRST], leads=bool(leads), **w)


if __name__ == "__main__":
    M.build()
    lo, hi, sessions = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 12
    jobs = [(n, w, sessions) for n in WRONG for w in range(lo, hi + 1)]
    with Pool(2) as pool:
        R = pool.map(one, jobs, chunksize=1)
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_text(json.dumps(R))
    names = ("too faint beside the others", "it shouts late", "in need it reaches for what is not there")
    f = lambda v: "  nan" if v is None or v != v else f"{v:5.2f}"                                   # noqa: E731
    for n in WRONG:
        rs = [r for r in R if r["name"] == n]
        med = lambda k: float(np.nanmedian([r.get(k, np.nan) for r in rs]))                         # noqa: E731
        got = ", ".join(f"{x.split(' it ')[0][:9]} {sum(x in r['found'] for r in rs)}/{len(rs)}" for x in names)
        print(f"{n:40} lead {med('lead'):5.1f} leads {sum(r['leads'] for r in rs)}/{len(rs)} | eases {f(med('eases'))} half {f(med('half_eases'))} | there low {f(med('there_when_low'))} high {f(med('there_when_high'))} in vain {f(med('in_vain'))} | {got}")
