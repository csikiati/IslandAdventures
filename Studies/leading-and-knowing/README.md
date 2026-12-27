# Leading and knowing

What a feeling can do in a small mind: push it, lead it, be known to it. The predictions, the experiments, the results and the papers of December 2026.

| | |
|---|---|
| `PREDICTIONS.md` | what was expected, written and pushed before each run; what failed stays here as it was |
| `RESULTS.md` | what came, judged against it |
| `papers/` | the eleven papers and an overview in plain words. Papers 10 and 11 are about `../../Village`; the formulas of all eleven stand by themselves in `../../Formulas` |
| `src/`, `meadow.py` | the meadow: a small fast world with ELEMER's hands and teachers, in C |
| `src/reader.c`, `readers.py` | ELEMER's reader (Olvasó) in C |
| `big_world.py` | the numbers of the living bodies in papers 2 and 4, counted from the sessions' own records (`data/big_world.json`) |
| `experiments.py` | the runs in the meadow: `python3 experiments.py M1 M2 ...` (names as in the predictions) |
| `known.py` | the reader alone, on made-up feelings and on six recorded lives (`data/`): K1, K2, K3 |
| `needs/` | the audit for any agent, and why a need fails (W1); the sixty robots (S1), the silent lesson (S3), the empty hand (S4) and the report that is paid for (S5) for ordinary learners |
| `voices.py` | what passes between the bodies of the big world by voice (paper 9, section 2; `data/voices.json`); V1 to V4 in `experiments.py` ask the rest in the meadow |
| `diag_far_water.py` | where water is rare, is thirst a sign of being out of its sight? (the premise of M10) |
| `lamp/` | the program of the lamp that goes out when you drink, its tests, a sketch for an Arduino (never run on a device) |
| `results/` | what every world gave: arrays [world, arm, session, count] |
| `tests/` | the C code against ELEMER's own Python (`ENDOLEXIS=<folder> pytest tests`), and what the added parts do |

Needs Python with numpy, and gcc. A hundred worlds of twelve sessions take about four minutes on two cores.

**Doing it again.** The same seeds give the same lives, on the same processor. On another one the last digit is sometimes rounded differently; then, one day, a choice falls the other
way and the rest is another life. Single worlds can differ for that reason, the means and intervals do not. What was run after 03:05 on 27 December ran on another processor than what
was run before (M1, M2, M4, M5, K1 to K3, S1 and the first of M3).
