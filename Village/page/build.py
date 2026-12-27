"""Puts the page together: the village's own C code, compiled for the browser, inside one HTML file.

    pip download --no-deps ziglang==0.13.0       # or any zig: ZIG=/path/to/zig
    ZIG=.../ziglang/zig python3 build.py         # writes village.html"""
import base64
import ctypes as C
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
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


def wasm():
    names = "params looks spots sums new free change run look time".split()
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([os.environ.get("ZIG", "zig"), "cc", "-target", "wasm32-wasi", "-O3", "-mexec-model=reactor", *(f"-Wl,--export=p_{n}" for n in names), "-Wl,--strip-all",
                        "-o", f"{d}/v.wasm", str(HERE / "page.c"), "-lm"], check=True)
        return Path(f"{d}/v.wasm").read_bytes()


if __name__ == "__main__":
    code = wasm()
    page = (HERE / "page.html").read_text()
    page = page.replace("/*USUAL*/", json.dumps(V.params())).replace("/*LAYOUT*/", json.dumps(dict(Params=layout(V.Params), Looks=layout(V.Looks), Spot=layout(V.Spot))))
    (HERE / "village.html").write_text(page.replace("/*WASM*/", base64.b64encode(code).decode()))
    print(len(code), "bytes of code,", (HERE / "village.html").stat().st_size, "bytes of page")
