"""The numbers from the big world in papers 2 and 4: six bodies, two series of twelve sessions (grid_life16; then grid_life17, the same six with their relief teachers exchanged).

    python3 big_world.py <folder of the first series> <folder of the second>      reads the sessions' own records and writes data/big_world.json (a few minutes)
    python3 big_world.py                                                          prints the tables from data/big_world.json

The records themselves (<session>/<body>/session_report.json, acts.jsonl, moments.jsonl; 260 MB) are not in this repository."""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data" / "big_world.json"
BODIES, GIVEN, TAKEN = "ABCDEF", "ACE", "BDF"                                                     # relief given, and taken away, between the two series
THIRST, TENSION = 6, 2                                                                             # places in "felt_true"


def session(job):
    """One body in one session: what its own report says, how long it was thirsty and waited, what it did when another body was in sight, and how its tries to go to water went."""
    series, number, folder, body = job
    d = Path(folder) / body
    report = json.loads((d / "session_report.json").read_text())
    swap, points = report["audit"]["swap"], lambda q: 100 * (q[1] - q[0])
    t, thirst, tension, bodies, awake = [], [], [], [], []
    for line in open(d / "moments.jsonl"):
        m = json.loads(line)
        t.append(m["t"]), thirst.append(m["felt_true"][THIRST]), tension.append(m["felt_true"][TENSION]), awake.append(m["states"] != "s")
        bodies.append(int(line[line.find('"bodies": ') + 10:].split(",")[0].split("}")[0]))
    at = {x: i for i, x in enumerate(t)}
    acts = [json.loads(line) for line in open(d / "acts.jsonl")]
    thirst, slept = np.array(thirst), np.r_[0, np.cumsum(awake)]
    drinks = np.array([at[a["t"]] for a in acts if a["kind"] == "Drink" and not a["refused"] and a["t"] in at])
    waits = []
    for i in np.where((thirst[1:] >= .3) & (thirst[:-1] < .3))[0] + 1:                            # from the moment a mouth gets dry to the drink, waking moments only
        j = np.searchsorted(drinks, i)
        if j < len(drinks):
            waits.append(int(slept[drinks[j]] - slept[i]))
    seen = dict(choices=0, toward=0, tense=0, away_when_tense=0)
    tries = []
    for a in acts:
        i = at.get(a["t"])
        if i is None:
            continue
        if bodies[i] > 0:
            tense = tension[i] >= .3
            seen["choices"] += 1; seen["toward"] += a["kind"] == "Toward-body"; seen["tense"] += tense; seen["away_when_tense"] += tense and a["kind"] == "Away-body"
        if a.get("key"):
            tries.append((round(float(thirst[i]), 3), int(a["kind"] == "Toward-water"), int(a.get("aim") == "nothing seen")))
    other = np.array(bodies) > 0
    z = np.array(tries)
    return dict(series=series, session=number, body=body, says_go=swap["Toward-water"].get("relief_says"), go=points(swap["Toward-water"]["thirst"]), go_slow=points(swap["Toward-water"]["slow"]),
                go_drift=points(swap["Toward-water"]["drift"]), drink=points(swap["Drink"]["thirst"]), eat=points(swap["Eat"]["hunger"]), thirsty=float((thirst >= .3).mean()), waits=waits, seen=seen,
                tension_seen=float(np.mean(np.array(tension)[other])), tension_alone=float(np.mean(np.array(tension)[~other])),
                tries=[z[:, 0].tolist(), z[:, 1].tolist(), z[:, 2].tolist()])


def in_vain(rows):
    """Of a body's tries to go to water, how many were for nothing: when it was least thirsty (lowest three tenths of its choices) and most thirsty."""
    z, go, vain = (np.concatenate([np.array(r["tries"][k]) for r in rows]) for k in range(3))
    low, high = z <= np.quantile(z, .3), z >= np.quantile(z, .7)
    return [100 * float(vain[on & (go == 1)].mean()) for on in (low, high)]


def make(first, second):
    jobs = [(k + 1, i + 1, str(s), b) for k, folder in enumerate((first, second)) for i, s in enumerate(sorted(p for p in Path(folder).iterdir() if p.is_dir())) for b in BODIES]
    with Pool(2) as pool:
        rows = pool.map(session, jobs, chunksize=1)
    late = [r for r in rows if r["session"] > 6]
    out = dict(in_vain={b: in_vain([r for r in late if r["body"] == b]) for b in BODIES}, rows=rows)
    for r in rows:
        del r["tries"]
    DATA.write_text(json.dumps(out))


def tables():
    d = json.loads(DATA.read_text())
    late = lambda k, b: [r for r in d["rows"] if r["series"] == k and r["body"] == b and r["session"] > 6]        # noqa: E731
    mean = lambda k, b, n: np.mean([r[n] for r in late(k, b)])                                                   # noqa: E731
    print("Paper 2, section 4 (last six sessions of each series, first -> second)")
    for b in GIVEN + TAKEN:
        w = [np.median(sum((r["waits"] for r in late(k, b)), [])) for k in (1, 2)]
        print(f"  {b} relief {'given' if b in GIVEN else 'taken'}: relief's say {mean(1, b, 'says_go'):.2f} -> {mean(2, b, 'says_go'):.2f} | going by thirst {mean(1, b, 'go'):.0f} -> {mean(2, b, 'go'):.0f} points | thirsty {100 * mean(1, b, 'thirsty'):.0f} -> "
              f"{100 * mean(2, b, 'thirsty'):.0f}% | waits {w[0]:.0f} -> {w[1]:.0f} | two states linked to nothing {mean(1, b, 'go_slow'):.1f}, {mean(1, b, 'go_drift'):.1f} -> {mean(2, b, 'go_slow'):.1f}, {mean(2, b, 'go_drift'):.1f}")
    print("Paper 2, section 9: of all tries to go to water in vain, least and most thirsty: " + ", ".join(f"{b} {x:.0f}, {y:.0f}%" for b, (x, y) in d["in_vain"].items()))
    print("Paper 4, section 3 (choices with another body in sight; without relief, with relief)")
    n = 0
    for b in BODIES:
        s = {}
        for k in (1, 2):
            q = [r["seen"] for r in late(k, b)]
            s[(b in TAKEN) == (k == 1)] = [sum(x[i] for x in q) for i in ("choices", "toward", "tense", "away_when_tense")]
            n += s[(b in TAKEN) == (k == 1)][0]
        print(f"  {b}: toward the other {100 * s[False][1] / s[False][0]:.1f}, {100 * s[True][1] / s[True][0]:.1f}% | away when tense {100 * s[False][3] / s[False][2]:.0f}, {100 * s[True][3] / s[True][2]:.0f}%")
    q = [r for r in d["rows"] if r["session"] > 6]
    by = [np.mean([r["tension_seen"] for r in q if r["body"] == b and r["series"] == k]) for b in BODIES for k in (1, 2)]
    print(f"  {n} choices; tension with another in sight {min(by):.2f} to {max(by):.2f}, alone at most {max(np.mean([r['tension_alone'] for r in q if r['body'] == b and r['series'] == k]) for b in BODIES for k in (1, 2)):.4f}")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        make(*sys.argv[1:])
    tables()
