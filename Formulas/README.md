# The formulas

Push, lead, be known, tell: the formal part of the twelve papers in `../Studies/leading-and-knowing/papers`, by itself, so that it can be used without our creatures.

| | |
|---|---|
| `formulas.md` | the text: measures, what follows from them, laws; how well each held, and where not; how to use them on an agent, an animal, a person or a group |
| `formulas.pdf` | the same text with its formulas set, for reading and for an archive (`make_pdf.py` makes it) |
| `formulas.py` | the same as code. One file, needs numpy and nothing else |
| `test_formulas.py` | each function against a small made-up world in which the answer can be counted |

```python
from formulas import *
company_needed(usual=.2)                      # (0.36, 0.94): from here on a word (an alarm, a signal) is used, and from here on believed
news_for_a_lesson(usual=.2)                   # (1.78, 0.06): how much news it can carry for each lesson before that ends
word_lives_on(stays, learning)                # does a word, or a practice, outlive those who have it?
share_enough(relief=.7, spread=.046)          # 0.2: how much of another's need must be felt before all of its relief is
still_done(.4, cost(need=.5, price=.015), spread=.019, temperature=.25)      # 0.03: what is left of an act that was done in 40 of 100 choices
```

    python3 -m pytest -q test_formulas.py     # a few seconds

Written with the help of artificial intelligence (Claude, Anthropic); Attila Csiki is responsible for it.
