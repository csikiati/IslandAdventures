"""The village from Python: whole lives of small villages, many side by side.

    import village as V
    lives = V.run(V.params(), seeds=range(20))                # a list of lives, one for each seed
    lives[0].stats["need"][:, -1, 0]                          # thirst of each body in the last period

The structures are read from src/village.h, so that the two cannot drift apart."""
import ctypes as C
import hashlib
import os
import re
import subprocess
from multiprocessing import get_context
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
HEADER = HERE / "src" / "village.h"
WATER, FRUIT, FLOWER, SECRET = range(4)                       # the kinds of places in the usual village
HANDS = STROLL, REST, TO_BODY, FROM_BODY, SPEAK, TOWARD = range(6)      # then a hand toward each kind of place, and a taking hand for each


SOURCES = [HERE / "src" / "village.c", HEADER]


def library():
    """The compiled village. Its name holds a sum of the sources, so that a run never uses a library of other sources."""
    return HERE / "src" / f"libvillage-{hashlib.sha256(b''.join(s.read_bytes() for s in SOURCES)).hexdigest()[:12]}.so"


def build():
    lib = library()
    if not lib.exists():
        new = lib.with_suffix(f".{os.getpid()}.new")
        subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-w", "-o", str(new), str(SOURCES[0]), "-lm"], check=True)
        os.replace(new, lib)
    return lib


# --- the structures, read from the header ------------------------------------------------------------------------------------------
TEXT = re.sub(r"/\*.*?\*/", "", HEADER.read_text(), flags=re.S)
SIZE = {}
for _name, _value in re.findall(r"#define (\w+) (\S[^\n]*)", TEXT):
    SIZE[_name] = eval(_value, {}, dict(SIZE))
globals().update(SIZE)                                         # VB, VK, VS, VC, VH, VX, VPL
_KIND = {"int": C.c_int, "unsigned": C.c_uint, "short": C.c_short, "long": C.c_long, "float": C.c_float, "double": C.c_double, "unsigned long long": C.c_ulonglong}


def _struct(name):
    body = re.search(r"typedef struct \{((?:(?!typedef struct).)*?)\}\s*" + name + ";", TEXT, re.S).group(1)
    fields = []
    for line in body.split(";"):
        m = re.match(r"\s*(unsigned long long|unsigned|int|short|double|long|float)\s+(.*)", line.strip(), re.S)
        if m:
            for item in m.group(2).split(","):
                n, k = re.match(r"\s*(\w+)\s*(?:\[(\w+)\])?", item).groups()
                fields.append((n, _KIND[m.group(1)] * SIZE[k] if k else _KIND[m.group(1)]))
    return type(name, (C.Structure,), {"_fields_": fields})


LIB = build()                                                  # of the sources as they are when this module is imported
Params, Stats, Words, Voice, Choice, Looks, Spot = (_struct(n) for n in ("Params", "Stats", "Words", "Voice", "Choice", "Looks", "Spot"))


class Out(C.Structure):
    _fields_ = [(n, C.c_void_p) for n in ("stats", "words", "told", "dictionary", "hands", "voices", "choices")] + [("nvoices", C.c_long), ("nchoices", C.c_long)]


class World(C.Structure):
    pass


def _lib():
    lib = C.CDLL(str(LIB))
    a = (C.c_int * 32)()
    n = lib.village_sizes(a)
    mine = [C.sizeof(s) for s in (Params, Stats, Words, Voice, Choice, Looks, Spot)] + [SIZE[n] for n in ("VB", "VK", "VS", "VC", "VH", "VX", "VPL")]
    assert list(a)[:n] == mine, "village.py does not read village.h as the compiler does"
    lib.v_new.restype = C.POINTER(World)
    lib.v_time.restype = C.c_long
    return lib


# --- lives -------------------------------------------------------------------------------------------------------------------------
def params(**kw):
    """The usual village. Springs and fruit trees, which are needed; flowers, which nobody needs; and a kind of thing that one body can see, or two.
    Any argument may be given; one value for a list means the same for all."""
    d = dict(bodies=8, field=48, kinds=4, syllables=32, moments=1_000_000, periods=20, seed=1, mind_seed=1,
             places=[3, 3, 2, 16, 0], place_life=[1200, 1200, 1200, 1200, 0], stock=0, seen_by=[1, 1, 1, .125, 1],
             rise=[400, 400, 0, 0, 0], eases=1., alone=1., alone_from=0, granted=0., granted_after=1, share=0., share_sight=0, feel=0, hear_need=0, face=0, share_until=0, ache=0., ache_slow=10., mood_shared=0., mood_slow=300.,
             eye=5., gaze=0., around=2., damp=8., faint=5e-4, mishear=1, voice=1, deaf=0, ears_from=0, ears_until=0, chosen=0, free_from=0, word_takes=1, price=0., price_from=0, price_later=0, price_as=0, effort=0., priced=0, unsaid=0, urge=.15, stands_out=1.5, breath=12,
             own=0., teach=0., look=1, echo=6, blank=0, doubt=5., margin=.2, heed_self=1, alike=.35, enough=8., memory=300.,
             wake=1, keep=60, keep_seen=0, hearsay=0, eta=.1, gamma=.9, trace=.8, temp=.5, stroll=4, relief=1, answers=0.,
             river=0, ferry=0, ferry_from=0, newcomers=0, new_hands=1, leaves=0, still_from=-1, log_from=0, log_voices=0, log_choices=0)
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
            v = list(v) if np.ndim(v) else [v] * t._length_
            setattr(p, n, t(*(v + [0] * (t._length_ - len(v)))))
        else:
            setattr(p, n, v)
    return p


def life(d):
    """One village from beginning to end."""
    B, P = d["bodies"], d["periods"]
    out = SimpleNamespace(stats=np.zeros((B, P), np.dtype(Stats)), words=np.zeros((B, P), np.dtype(Words)), told=np.zeros((P, VC + 1, VC + 1)),
                          dictionary=np.zeros((B, VS, VC, 3), np.float32), hands=np.zeros((B, VH, VX), np.float32),
                          voices=np.zeros(d["log_voices"], np.dtype(Voice)), choices=np.zeros(d["log_choices"], np.dtype(Choice)))
    o = Out(*[getattr(out, n).ctypes.data_as(C.c_void_p) for n, _ in Out._fields_[:7]], 0, 0)
    p = _fill(d)
    if _lib().village(C.byref(p), C.byref(o)):
        raise ValueError("too large: see the limits at the top of village.h")
    out.voices, out.choices, out.params = out.voices[:o.nvoices], out.choices[:o.nchoices], d
    return out


def watch(d):
    """The same life moment by moment: yields (moment, bodies, places, read), where read(i) gives the dictionary of body i as it is then."""
    lib, p = _lib(), _fill(d)
    w = lib.v_new(C.byref(p), None)
    bodies, spots = np.zeros(d["bodies"], np.dtype(Looks)), np.zeros(VPL, np.dtype(Spot))

    def read(i):
        a = np.zeros((VS, VC, 3), np.float32)
        lib.v_dictionary(w, i, a.ctypes.data_as(C.c_void_p))
        return a
    try:
        while lib.v_time(w) < d["moments"]:
            lib.v_step(w)
            n = lib.v_look(w, bodies.ctypes.data_as(C.c_void_p), spots.ctypes.data_as(C.c_void_p))
            yield lib.v_time(w) - 1, bodies, spots[:n], read
    finally:
        lib.v_free(w)


def run(d, seeds, procs=None, keep=None, **over):
    """The same village many times: another field and other minds for each seed. `keep`: a function (of a module) applied to every life, so
    that only its answer is brought back."""
    jobs = [({**d, **over, "seed": int(s), "mind_seed": int(s) + 5_000_000}, keep) for s in seeds]
    with get_context("fork").Pool(procs or os.cpu_count()) as pool:
        return pool.map(_job, jobs, chunksize=1)


def _job(a):
    d, keep = a
    x = life(d)
    return keep(x) if keep else x


# --- what is asked of a life -------------------------------------------------------------------------------------------------------
def columns(d):
    """The columns of a dictionary that are in use: kinds of places, the needs that exist, the mood."""
    k = d["kinds"]
    return list(range(k)) + [k + i for i in range(k) if d["rise"][i] > 0] + ([2 * k] if d["mood_slow"] > 0 else [])


def agree(x):
    """[period, column]: how often two bodies have the same syllable for the same thing (both must have one)."""
    n = x.words["name"]                                        # [body, period, column]
    B = len(n)
    i, j = np.triu_indices(B, 1)
    return ((n[i] == n[j]) & (n[i] >= 0)).mean(0)


def understood(x, last=None):
    """[column, column + nothing]: when a body named this and the hearer did not see it, what did the hearer take it for (shares)?"""
    t = x.told[-(last or max(1, len(x.told) // 4)):].sum(0)
    return t / np.maximum(t.sum(1, keepdims=True), 1), t.sum(1)


def rate(x, name, k=None):
    """[body, period]: a count per moment lived, or a mean over the moments."""
    a = x.stats[name] if k is None else x.stats[name][:, :, k]
    return a / np.maximum(x.stats["moments"], 1)
