"""Puts the two pages together: the village's own C code, compiled for the browser, inside one HTML file each.

    pip download --no-deps ziglang==0.13.0       # or any zig: ZIG=/path/to/zig
    ZIG=.../ziglang/zig python3 build.py         # writes village.html (from page.c, page.html) and meant.html (from call.c, call.html)
    python3 build.py --site FOLDER               # puts the two built pages into a copy of the website readingourselves.com"""
import base64
import ctypes as C
import json
import os
import re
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


ROOMS = {"village": ("village.html", "a-call-that-is-meant", "A call that is meant", "Eight small bodies call out syllables that mean nothing at first. Watch words for water, fruit and flowers come about, and change one thing at a time."),
         "a-call-that-is-meant": ("meant.html", "village", "A village finds its words", "Two small bodies, each feeling a part of what the other lacks. Does the one at the water call when the other is thirsty? Set how much it feels, and see.")}
WAY = """<nav id="way" aria-label="Site"><a href="../index.html">← Reading Ourselves</a><a href="../{to}/index.html">{name}</a></nav>
<style>#way{{display:flex;flex-wrap:wrap;gap:0 24px;justify-content:space-between;max-width:1240px;margin:0 auto 10px}}#way a{{color:var(--ink);font-weight:700;padding-block:10px;text-underline-offset:3px}}</style>
"""


def for_the_site(folder):
    """The same two pages as rooms of the website: with its sign, a way back, a way to the other room, and the counter that its front page carries."""
    counter = re.search(r"<!-- Default Statcounter code.*?<!-- End of Statcounter Code -->", (Path(folder) / "index.html").read_text(encoding="utf-8"), re.S)
    for room, (source, to, name, about) in ROOMS.items():
        text = (HERE / source).read_text(encoding="utf-8")
        for old, new in ((re.search(r'<meta name="claude:search" content="[^"]*">', text)[0], f'<meta name="description" content="{about}">\n<link rel="icon" href="../favicon.svg" type="image/svg+xml">'),
                         ('<section class="band" id="sheet"><div class="in">\n', '<section class="band" id="sheet">' + WAY.format(to=to, name=name) + '<div class="in">\n'), ("</body></html>", (counter[0] if counter else "") + "\n</body></html>")):
            assert text.count(old) == 1, (room, old[:60])
            text = text.replace(old, new)
        (Path(folder) / room).mkdir(exist_ok=True)
        (Path(folder) / room / "index.html").write_text(text, encoding="utf-8")
        print(Path(folder) / room / "index.html", len(text.encode()), "bytes")


if __name__ == "__main__":
    if "--site" in sys.argv:
        for_the_site(sys.argv[sys.argv.index("--site") + 1])
        sys.exit()
    page("page.html", "village.html", wasm("page.c", "params looks spots sums new free change run look time"), USUAL=V.params())
    page("call.html", "meant.html", wasm("call.c", "params looks spots sums asked new change run look time ask"), PAIR={**E.PAIR, "moments": 2_000_000_000, "periods": 1, "log_from": 0, "log_choices": 30_000}, LAW=law())
