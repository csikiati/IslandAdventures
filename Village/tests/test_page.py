"""The page asks its pair the question that the study asks: page/call.c against measures.py, on the same lives."""
import ctypes as C
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import experiments as E  # noqa: E402
import measures as A  # noqa: E402
import village as V  # noqa: E402


def test_the_page_asks_what_the_study_asks(tmp_path):
    subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", str(tmp_path / "call.so"), str(V.HERE / "page" / "call.c"), "-lm"], check=True)
    lib = C.CDLL(str(tmp_path / "call.so"))
    lib.p_params.restype, lib.p_asked.restype = C.POINTER(V.Params), C.POINTER(C.c_double * 12)
    for seed, over in ((1, dict(share=1.)), (2, dict(share=.2, ache=.5))):
        d = {**E.PAIR, **over, "seed": seed, "mind_seed": seed + 5_000_000, "moments": 150_000, "log_from": 100_000}
        led = A.told_for(V.life(d))["led"][:3, :2]                            # of the last 25,000 moments
        lib.p_params()[0] = V._fill({**d, "moments": 2_000_000_000, "periods": 1, "log_from": 0, "log_choices": 30_000})
        lib.p_new(0)
        for _ in range(6):
            lib.p_run(0, 25_000)
            lib.p_ask(0)
        assert np.abs(np.array(lib.p_asked()[0][:]).reshape(3, 2, 2) - led).max() < 1e-5
