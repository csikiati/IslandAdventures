"""Puts the two pages together: the village's own C code, compiled for the browser, inside one HTML file each.

    pip download --no-deps ziglang==0.13.0       # or any zig: ZIG=/path/to/zig
    ZIG=.../ziglang/zig python3 build.py         # writes village.html (from page.c, page.html) and meant.html (from call.c, call.html)"""
import base64
import ctypes as C
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import experiments as E  # noqa: E402
import judge as J  # noqa: E402
import laws as L  # noqa: E402
import village as V  # noqa: E402

KIND = {C.c_int: "i32", C.c_uint: "u32", C.c_long: "i32", C.c_float: "f32", C.c_double: "f64", C.c_ulonglong: "u64"}


def layout(struct):
    """Where each field stands in the browser's memory. There a long has four bytes, so the places are counted anew."""
    out, at, widest = {}, 0, 1
    for name, t in struct._fields_:
        one, n = (t._type_, t._length_) if hasattr(t, "_length_") else (t, 0)
        size = 4 if one is C.c_long else C.sizeof(one)
        at = (at + size - 1) // size * size
        widest = max(widest, size)
        out[name] = [KIND[one], at, n]
        at += size * max(n, 1)
    return dict(size=(at + widest - 1) // widest * widest, fields=out)


def wasm(source, names):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([os.environ.get("ZIG", "zig"), "cc", "-target", "wasm32-wasi", "-O3", "-mexec-model=reactor", *(f"-Wl,--export=p_{n}" for n in names.split()), "-Wl,--strip-all",
                        "-o", f"{d}/v.wasm", str(HERE / source), "-lm"], check=True)
        return Path(f"{d}/v.wasm").read_bytes()


def law():
    """What the law of the share is worked out from, for three kinds of life (W19 and W20, W30): the reliefs of one in need (50 of them, from the smallest to the largest), the usual spread of one's own falls, and where the
    lead begins and ends. For the calm life the two ends are those of the trial runs, as in the paper."""
    rough = E.load("W30")
    rows = [E.load("W19")["nothing_shared"], rough["0.2"]["0.0"], rough["0.5"]["0.0"]]
    return dict(ache=[0, .2, .5], spread=[round(float(J.of(r, "spread")), 5) for r in rows], reliefs=[np.round(np.nanmean(J.col(r, "reliefs"), 0), 3).tolist() for r in rows],
                low=[L.LEAD[0]] + [round(float(J.lead(rough[a]["0.0"]).mean()), 3) for a in ("0.2", "0.5")], high=[sum(L.LEAD)] + [round(float(J.lead(rough[a]["3.0"]).mean()), 3) for a in ("0.2", "0.5")])


def page(source, out, code, **data):
    text = (HERE / source).read_text().replace("/*LAYOUT*/", json.dumps(dict(Params=layout(V.Params), Looks=layout(V.Looks), Spot=layout(V.Spot))))
    for name, d in data.items():
        text = text.replace(f"/*{name}*/", json.dumps(d))
    (HERE / out).write_text(text.replace("/*WASM*/", base64.b64encode(code).decode()))
    print(out, len(code), "bytes of code,", (HERE / out).stat().st_size, "bytes of page")


if __name__ == "__main__":
    page("page.html", "village.html", wasm("page.c", "params looks spots sums new free change run look time"), USUAL=V.params())
    page("call.html", "meant.html", wasm("call.c", "params looks spots sums asked new change run look time ask"), PAIR={**E.PAIR, "moments": 2_000_000_000, "periods": 1, "log_from": 0, "log_choices": 30_000}, LAW=law())
