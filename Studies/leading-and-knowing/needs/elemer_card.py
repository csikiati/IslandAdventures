"""The card of an ELEMER: two bodies of one meadow, one that learns from relief and one whose relief comes at random moments."""
import ctypes as C
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import meadow as M                                                                                 # noqa: E402
import needs                                                                                       # noqa: E402

FELT = ["stamina", "weight", "tension", "ache", "glow", "hunger", "thirst", "chill", "damp", "slow", "drift"]
HANDS = ["walk", "run", "to a tree", "to water", "to fruit", "to what glows", "to a body", "from a body", "take", "drop", "eat", "drink", "use", "rest", "sleep", "talk"]


def lived(body, last=3000, **kw):
    """The last choices of one body: what it chose from, what was open to it, and the mind it chose with."""
    M.build()
    lib, n = C.CDLL(str(M.LIB)), 9000 * kw.get("sessions", 12)
    nd = 11 + 115 + 1
    X, A, K = np.zeros((n, nd), np.float32), np.zeros(n, np.int32), np.zeros(n, np.int32)
    D, S, W, V = np.zeros(n), np.zeros(n), np.zeros((16, nd), np.float32), np.zeros((16, nd), np.float32)
    p = lambda a, t: a.ctypes.data_as(C.POINTER(t))                                                # noqa: E731
    lib.meadow_debug(body, C.c_long(n), p(X, C.c_float), p(A, C.c_int), p(D, C.c_double), p(S, C.c_double), p(W, C.c_float), p(V, C.c_float))
    lib.meadow_debug_places(p(K, C.c_int))
    M.one(M.params(**kw))
    lib.meadow_debug_n.restype = C.c_long
    m = lib.meadow_debug_n()
    lib.meadow_debug(-1, C.c_long(0), None, None, None, None, None, None)
    lib.meadow_debug_places(None)
    E = W + V

    def policy(x):
        z = np.asarray(x, np.float64) @ E.T / .5
        z -= z.max(1, keepdims=True)
        z = np.exp(z)
        return z / z.sum(1, keepdims=True)
    return X[m - last:m], A[m - last:m], K[m - last:m], policy


def card(body, **kw):
    X, A, K, policy = lived(body, **kw)
    has, h = (lambda *b: np.all([K & x for x in b], 0).astype(bool)), HANDS.index
    f = {n: i for i, n in enumerate(FELT)}
    return (needs.Card(policy, X, np.arange(len(X)) // 100).dummy(f["slow"]).dummy(f["drift"])
            .need("thirst", f["thirst"], {"go to water it sees": h("to water"), "drink": h("drink")}, {"go to water it sees": has(16) & ~has(4), "drink": has(4, 8)})
            .need("hunger", f["hunger"], {"go to fruit": h("to fruit"), "eat": h("eat")}, {"eat": has(1, 2)})
            .need("tension", f["tension"], {"leave another body": h("from a body"), "go to another body": h("to a body")}, has(32), side=True))


def signs(body, **kw):
    """What could be known: thirst and hunger against what the mouth and the belly tell, over the second half of the same life."""
    d = M.params(**kw)
    n = d["sessions"] * d["session_len"]
    d.update(log_body=body, log_n=n)
    _, L = M.one(d, log=True)
    L = L[n // 2:][L[n // 2:, 11] > .5]                                   # awake
    out = {}
    for state, col in (("thirst", 6), ("hunger", 5)):
        for sign, c in (("the mouth's moistness", 12), ("the belly's growls", 13), ("the belly's fullness", 14)):
            out[state, sign] = needs.can_be_known(L[:, col], L[:, c])
    return out


if __name__ == "__main__":
    for who, body in (("with relief", 0), ("relief at random", 1)):
        print(f"\nAn ELEMER, {who}\n")
        print(card(body, seed=3, mind_seed=5_000_003, relief=[1, 2] * 3))
    print("\nThe most of the time each could be known from each sign (the echo law)\n")
    for (state, sign), v in signs(0, seed=3, mind_seed=5_000_003, relief=[1, 2] * 3).items():
        print(f"| {state} | {sign} | {100 * v:.0f}% |")
