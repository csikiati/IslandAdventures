# The village

Eight bodies in a field, with thirst and hunger, hands that learn from relief, a voice, and a dictionary that writes down what goes with the syllables of others. No syllable means anything
beforehand, and no relief is ever credited to a voice. Do they come to words? For what, and what are the words worth? Where do words end?

What came out is told in paper 10 (`../Studies/leading-and-knowing/papers/10-a-village-finds-its-words.md`). The formulas stand by themselves in `../Formulas`.

| | |
|---|---|
| `src/village.h`, `src/village.c` | the world with the readers inside, in C. Every number of it is in `Params`, with a line that says what it does |
| `village.py` | whole lives from Python, many side by side (`run`), or one moment by moment (`watch`). It reads the structures from the header |
| `laws.py` | what should come out, worked out beforehand from the readers' own rules |
| `measures.py` | what is asked of a life |
| `PREDICTIONS.md` | what we expected, written down and made public before each run |
| `experiments.py`, `results/` | the runs W1 to W17 and what came out, one line for each village |
| `judge.py`, `RESULTS.md` | the one held against the other: 66 marks, 55 met, 11 missed |
| `figures.py` | the figures of the paper |
| `tests/` | the C code against its rules written again in plain Python, and what must follow from them |
| `page/` | the same C code in the browser, to watch a village find its words (`village.html` is ready to open; also at https://claude.ai/artifact/9iM7g3umVPKtx25WUiyQd8, once it is shared) |

```python
import village as V, measures as A
x = V.life(V.params(moments=100_000))                       # one village; about half a second
V.agree(x)[-1]                                               # how many pairs have the same word for: water, fruit, flower, grey thing, thirst, hunger, (two needs that do not exist), mood
S = A.stack(V.run(V.params(moments=400_000), range(20), keep=A.summary, deaf=1))        # twenty deaf villages
S["discomfort"].mean()
```

    python3 -m pytest -q tests               # about a minute
    python3 experiments.py W1                # or W3 ... W17, or all of them (an hour on two cores)
    python3 judge.py

It needs gcc, numpy and scipy. A life of 400,000 moments for eight bodies takes about two seconds on one core.

Written with the help of artificial intelligence (Claude, Anthropic); Attila Csiki is responsible for it.
