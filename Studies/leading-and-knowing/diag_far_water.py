"""Where water is rare, is being thirsty a sign of being out of its sight? One body each (relief at random) in worlds 101-108; every choice of
sessions 4 to 6 with what the body saw, felt and chose, and the answer the world gave."""
import ctypes as C, sys, os
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meadow as M

ND = 11 + 115 + 1; THIRST = 6; TWATER = 3

def one(job):
    w, springs, ponds, offered, relief = job
    d = M.params(sessions=6, seed=w, mind_seed=w + 5_000_000, water_springs=springs, water_ponds=ponds, offered=offered, relief=[relief] * 6, relief2=[relief] * 6)
    lib = C.CDLL(str(M.LIB)); mx = 60000
    X = np.zeros((mx, ND), np.float32); A = np.zeros(mx, np.int32); K = np.zeros(mx, np.int32); D = np.zeros(mx); S = np.full(mx, np.nan)
    Wm, V = np.zeros((17, 134), np.float32), np.zeros((17, 134), np.float32)
    ptr = lambda a, t: a.ctypes.data_as(C.POINTER(t))
    lib.meadow_debug(2, C.c_long(mx), ptr(X, C.c_float), ptr(A, C.c_int), ptr(D, C.c_double), ptr(S, C.c_double), ptr(Wm, C.c_float), ptr(V, C.c_float))
    lib.meadow_debug_places(ptr(K, C.c_int)); lib.meadow_debug_n.restype = C.c_long
    p, out = M._fill(d), (M.Stats * (d["bodies"] * d["sessions"]))()
    lib.meadow_run(C.byref(p), out, None)
    n = lib.meadow_debug_n(); half = slice(n // 2, n)
    th, a, k, s = X[half, THIRST], A[half], K[half], S[half]
    lo, hi = th <= np.quantile(th, .3), th >= np.quantile(th, .7); seen = (k & 16) > 0; go = (a == TWATER) & np.isfinite(s)
    m = lambda q: float(s[q].mean()) if q.sum() > 20 else np.nan
    return [seen[lo].mean(), seen[hi].mean(), m(go & seen), m(go & ~seen), m(go & lo), m(go & hi), m(go & lo & seen), m(go & hi & seen)]

if __name__ == "__main__":
    M.build()
    print("water in sight, % of choices: thirst low, high | answer to going: in sight, not | all goings by thirst: low, high | in sight only: low, high")
    for name, sp, po in (("usual", 60, 25), ("half", 30, 12), ("quarter", 15, 6)):
        with Pool(2) as pool:
            R = np.array(pool.map(one, [(w, sp, po, 0, 2) for w in range(101, 109)]))
        r = np.nanmean(R, 0)
        print(f"{name:8} {100*r[0]:5.1f} {100*r[1]:5.1f} | {r[2]:5.2f} {r[3]:5.2f} | {r[4]:5.2f} {r[5]:5.2f} | {r[6]:5.2f} {r[7]:5.2f}   (bodies with less in sight when thirsty: {(R[:,1]<R[:,0]).sum()} of {len(R)})")
