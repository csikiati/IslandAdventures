"""Meadow from Python: many small worlds of ELEMER's hands, run side by side.

    import meadow as M
    T = M.run(M.params(relief=[1, 2, 1, 2, 1, 2]), worlds=range(100))      # one row per world, body and session

The structures are read from src/meadow.h, so the two cannot drift apart."""
import ctypes as C
import os
import re
import subprocess
from multiprocessing import get_context
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
LIB = HERE / "src" / "libmeadow.so"
MB = 6


def build(force=False):
    src = [HERE / "src" / n for n in ("meadow.c", "reader.c", "meadow.h", "reader.h")]
    if force or not LIB.exists() or any(s.stat().st_mtime > LIB.stat().st_mtime for s in src):
        new = LIB.with_suffix(f".{os.getpid()}.new")            # built beside and moved in place: runs under way keep the one they have
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fno-finite-math-only", "-shared", "-fPIC", "-w", "-o", str(new),
                        str(src[0]), str(src[1]), "-lm"], check=True)
        os.replace(new, LIB)
    return LIB


def _struct(name):
    text = re.sub(r"/\*.*?\*/", "", (HERE / "src" / "meadow.h").read_text(), flags=re.S)
    body = re.search(r"typedef struct \{((?:(?!typedef struct).)*?)\}\s*" + name + ";", text, re.S).group(1)
    kinds = {"int": C.c_int, "double": C.c_double, "long": C.c_long, "unsigned long long": C.c_ulonglong}
    fields = []
    for line in body.split(";"):
        m = re.match(r"\s*(unsigned long long|int|double|long)\s+(.*)", line.strip(), re.S)
        if not m:
            continue
        for item in m.group(2).split(","):
            n, k = re.match(r"\s*(\w+)\s*(?:\[(\w+)\])?", item).groups()
            size = {"MB": MB}.get(k, int(k) if k and k.isdigit() else None)
            fields.append((n, kinds[m.group(1)] * size if k else kinds[m.group(1)]))
    return type(name, (C.Structure,), {"_fields_": fields})


Params, Stats = _struct("Params"), _struct("Stats")
FLAT = [n if not hasattr(t, "_length_") else (n, i) for n, t in Stats._fields_ for i in (range(t._length_) if hasattr(t, "_length_") else [0])]
LONG = {n for n, t in Stats._fields_ if hasattr(t, "_length_") and t._length_ > 2}
COLUMNS = [f if isinstance(f, str) else f"{f[0]}_{f[1]}" if f[0] in LONG else f"{f[0]}_{'lo' if f[1] == 0 else 'hi'}" for f in FLAT]


def params(**kw):
    """Kind 9 in Clawfield's numbers; every argument may be one value, or one for each of the six bodies."""
    d = dict(bodies=6, sessions=12, session_len=43200, day=600, night_from=512, night_to=112, seed=1, mind_seed=1, relief=[1, 2] * 3, relief2=[1, 2] * 3,
             change_at=99, trace=.8, gamma=.9, eta=.1, relief_weight=1., w_lr=.05, temp=.5, need_power=2., mouth_felt=.4, fixed_unit=0., offered=0, plain=0, persist=1, fill_limit=1, water_senses=1,
             mouth_sensed=0, mouth_true=1., thirst_gain=1., thirst_blur=0., gain_from=0, company=.6, lamp=0, lamp_from=0, lamp_to=99, lamp_annoy=.4,
             lamp_need=.3, lamp_every=150, lamp_for=40, read_belly=0, read_mouth=0, known=0, mouth_hidden=0, felt_hidden=0, wakes=0, keep_from=999, deeds=0,
             lesson_to=0, silent_from=0, silent_to=0, test_from=999, other_noise=1., water_springs=60, water_ponds=25, fruit_trees=260,
             rocks=500, voice=0, common=1, deaf=0, voice_loud=.9, voice_keeps=30, answer=0, answer_after=6, bell_every=0, bell_words=0, bell_true=1., share=0., share_sight=0,
             ground=0, journey=0, field=0, log_body=0, log_n=0)
    unknown = set(kw) - set(d)
    if unknown:
        raise ValueError(f"unknown: {unknown}")
    d.update(kw)
    return d


def _fill(d):
    p = Params()
    for n, t in Params._fields_:
        v = d[n]
        if hasattr(t, "_length_"):
            setattr(p, n, t(*(list(v) if np.ndim(v) else [v] * t._length_)))
        else:
            setattr(p, n, v)
    return p


def one(d, log=False):
    """One world: an array [body, session, column], and the log of one body if asked (see Params.log_body)."""
    lib = C.CDLL(str(LIB))
    a = (C.c_int * 2)()
    lib.meadow_sizes(a)
    assert (a[0], a[1]) == (C.sizeof(Params), C.sizeof(Stats)), "meadow.h and the library differ: build(force=True)"
    p, out = _fill(d), (Stats * (d["bodies"] * d["sessions"]))()
    L = np.zeros((d["log_n"], 16), np.float32) if log else None
    lib.meadow_run(C.byref(p), out, L.ctypes.data_as(C.POINTER(C.c_float)) if log else None)
    A = np.array([[getattr(s, f) if isinstance(f, str) else getattr(s, f[0])[f[1]] for f in FLAT] for s in out], float)
    A = A.reshape(d["bodies"], d["sessions"], len(FLAT))
    return (A, L) if log else A


def _job(d):
    return one(d)


def run(d, worlds, procs=None, **over):
    """The same lives in many worlds: seeds `worlds` for the meadow, and a mind for each body of each world. Returns
    [world, body, session, column]; the columns are in COLUMNS."""
    build()
    jobs = [{**d, **over, "seed": int(w), "mind_seed": int(w) + 5_000_000} for w in worlds]
    with get_context("fork").Pool(procs or os.cpu_count()) as pool:
        return np.array(pool.map(_job, jobs, chunksize=1))


def col(name):
    return COLUMNS.index(name)


def points(A, name):
    """How much the chance of an act moves, in points, when one feeling goes from its own low to its own high."""
    return 100 * (A[..., col(name + "_hi")] - A[..., col(name + "_lo")])
