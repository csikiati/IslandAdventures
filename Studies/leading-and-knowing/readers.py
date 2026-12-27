"""One vocabulary of an Olvasó lives a recorded life again (src/reader.c, tested to be the engine's own reader)."""
import ctypes as C

import numpy as np

import meadow as M


def read_life(X, F, awake, words=10, consistency=.35, fit=.35, memory=300, doubt_memory=3000, doubt_limit=.1, min_occasions=5):
    """X [n, senses], F [n, felt] and awake [n]: which felt states are read, moment by moment, and how many words there are."""
    M.build()
    lib, D, U = C.CDLL(str(M.LIB)), C.POINTER(C.c_double), C.POINTER(C.c_ubyte)
    lib.rd_new.restype = C.c_void_p
    lib.rd_new.argtypes = [C.c_int, C.c_int, C.c_int, C.c_double]
    lib.rd_life.argtypes = [C.c_void_p, C.c_long, D, D, U, U]
    lib.rd_set.argtypes = [C.c_void_p] + [C.c_double] * 5 + [C.c_int]
    lib.rd_words.argtypes = lib.rd_free.argtypes = [C.c_void_p]
    X, F = np.ascontiguousarray(X, float), np.ascontiguousarray(F, float)
    X = X[:, None] if X.ndim == 1 else X
    a, out = np.ascontiguousarray(awake, np.uint8), np.zeros(F.shape, np.uint8)
    r = lib.rd_new(X.shape[1], F.shape[1], words, 3.0 * np.sqrt(X.shape[1] / 3))
    lib.rd_set(r, consistency, fit, memory, doubt_memory, doubt_limit, min_occasions)
    lib.rd_life(r, len(X), X.ctypes.data_as(D), F.ctypes.data_as(D), a.ctypes.data_as(U), out.ctypes.data_as(U))
    n = lib.rd_words(r)
    lib.rd_free(r)
    return out.astype(bool), n


def why_life(X, F, awake, k, words=10, consistency=.35, fit=.35, memory=300, doubt_memory=3000, doubt_limit=.1, min_occasions=5):
    """For the felt state k: 0 read, 1 nothing near, 2 near but unsteady, 3 near and steady but doubted, 4 what is trusted does not fit, 9 asleep;
    and the state as the reader feels it."""
    M.build()
    lib, D, U = C.CDLL(str(M.LIB)), C.POINTER(C.c_double), C.POINTER(C.c_ubyte)
    lib.rd_new.restype = C.c_void_p
    lib.rd_new.argtypes = [C.c_int, C.c_int, C.c_int, C.c_double]
    lib.rd_life_why.argtypes = [C.c_void_p, C.c_long, D, D, U, C.c_int, U, C.POINTER(C.c_float)]
    lib.rd_set.argtypes = [C.c_void_p] + [C.c_double] * 5 + [C.c_int]
    lib.rd_free.argtypes = [C.c_void_p]
    X, F = np.ascontiguousarray(X, float), np.ascontiguousarray(F, float)
    X = X[:, None] if X.ndim == 1 else X
    a, why, z = np.ascontiguousarray(awake, np.uint8), np.zeros(len(F), np.uint8), np.zeros(len(F), np.float32)
    r = lib.rd_new(X.shape[1], F.shape[1], words, 3.0 * np.sqrt(X.shape[1] / 3))
    lib.rd_set(r, consistency, fit, memory, doubt_memory, doubt_limit, min_occasions)
    lib.rd_life_why(r, len(X), X.ctypes.data_as(D), F.ctypes.data_as(D), a.ctypes.data_as(U), k, why.ctypes.data_as(U), z.ctypes.data_as(C.POINTER(C.c_float)))
    lib.rd_free(r)
    return why, z
