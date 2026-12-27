# The village

Eight bodies in a field, with thirst and hunger, hands that learn from relief, a voice, and a dictionary that writes down what goes with the syllables of others. No syllable means anything
beforehand, and in the first part no relief is ever credited to a voice. Do they come to words? For what, and what are the words worth? Where do words end?

In a second part the voice and the look are left to the hands, and each body gets a share in what the others need. Does a call then come to be meant? Does anybody learn to look to a caller? How much must be shared?

What came out is told in papers 10 and 11 (`../Studies/leading-and-knowing/papers/10-a-village-finds-its-words.md`, `11-a-call-that-is-meant.md`). The formulas stand by themselves in `../Formulas`.

| | |
|---|---|
| `src/village.h`, `src/village.c` | the world with the readers inside, in C. Every number of it is in `Params`, with a line that says what it does |
| `village.py` | whole lives from Python, many side by side (`run`), or one moment by moment (`watch`). It reads the structures from the header |
| `laws.py` | what should come out, worked out beforehand from the readers' own rules |
| `measures.py` | what is asked of a life |
| `PREDICTIONS.md` | what we expected, written down and made public before each run |
| `experiments.py`, `results/` | the runs W1 to W17 (words) and W18 to W30 (looking and calling as acts), and what came out, one line for each village |
| `judge.py`, `RESULTS.md` | the one held against the other: 66 marks for the first part, 55 met; 47 for the second, 46 met |
| `figures.py` | the figures of the two papers |
| `tests/` | the C code against its rules written again in plain Python, and what must follow from them |
| `page/` | the same C code in the browser. `village.html`: watch a village find its words (also at https://claude.ai/artifact/9iM7g3umVPKtx25WUiyQd8, once it is shared). `meant.html`: two bodies that share each other's needs; set how much is felt and how rough life is, and hold the pairs against the law (https://claude.ai/artifact/N2r7TqBrNoTM5Kao8qqoME) |

```python
import village as V, measures as A
x = V.life(V.params(moments=100_000))                       # one village; about half a second
V.agree(x)[-1]                                               # how many pairs have the same word for: water, fruit, flower, grey thing, thirst, hunger, (two needs that do not exist), mood
S = A.stack(V.run(V.params(moments=400_000), range(20), keep=A.summary, deaf=1))        # twenty deaf villages
S["discomfort"].mean()

import experiments as E                                      # two bodies, every word an act of its own, and a share of a half in what the other needs
S = A.stack(V.run(E.PAIR, range(4001, 4011), keep=A.called, share=.5))
S["led"].mean(0)[0, 0]                                       # the chance that a body at the water, which needs none, says "water" if the other is thirsty, and if it is not
```

    python3 -m pytest -q tests               # about a minute
    python3 experiments.py W1                # or W3 ... W30, or all of them (two hours on two cores)
    python3 judge.py

It needs gcc, numpy and scipy. A life of 400,000 moments for eight bodies takes about two seconds on one core.

Written with the help of artificial intelligence (Claude, Anthropic); Attila Csiki is responsible for it.
