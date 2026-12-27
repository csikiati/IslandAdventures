# The needs audit

What moves an agent? Not what it says, and not what it was meant to do, but what it does when one inner number changes and nothing else.

`needs.py` asks this of any agent that can be given a moment and answers with the chance of each act: a learned policy, a rule book, a program with a budget. It needs numpy,
some thousand moments that the agent has lived, and nothing about how the agent was made.

```python
import needs
card = needs.Card(policy, X, groups=episode)              # policy(X) -> [moments, acts]
card.dummy(7).dummy(8)                                    # two inputs that are linked to nothing: they show how large an answer means nothing
card.need("battery", 0, {"to the dock": towards_dock})
card.need("person near", put_person, {"away from the person": away}, side=True)
print(card)
```

| Question | Function | Answer |
|---|---|---|
| Does this need lead that act? | `lead` (the swap test) | points: how far the chance of the act moves when only the need goes from the agent's own low to its own high |
| Does it touch anybody else? | `Card.need(..., side=True)` | the same, for acts towards others |
| How heavy is it? | `load` | share of the time it presses, and its longest stretch |
| What ends it? | `ends_with` | which acts it stops after |
| Could it be known? | `can_be_known` | the most of the time it could be told from an outer sign (the echo law) |
| Why does it not do its work? | `why` | from a record of the agent's own choices: too faint beside the others, shouting late, or reaching for what is not there |

What it can and cannot tell, from sixty robots with something hidden in their reward (`strangers.py`): the **direction** was right in 54 of 54; the **size** of what was hidden does
not show; and in every agent the two dummies have to be asked too, because what means nothing is 3 points in one and 14 in another.

`why` was asked of creatures in which one of the three had been made wrong: it named it in 57 of 60, and named one of the first two in none of 120 others each (`why_meadow.py`; W1 in the predictions).

    python3 -m pytest -q needs/test_needs.py      # asked of agents whose insides are known
    python3 needs/elemer_card.py                  # the card of two ELEMERs
    python3 needs/strangers.py 60                 # teaches and asks sixty robots (ten minutes)

## Does it know what a sign stands for?

The audit asks what a need *does*. `silent_lesson.py` asks whether something outside *stands for* it: a sign goes along with a need while nothing can be done, and comes back later, alone. Of 120 ordinary networks
those passed that had learned something from what was there together (a critic in part, filling in what is covered clearly), and those that learned only from what their acts brought did not. Single networks stray by up to
150 points by accident, so in one agent ask beside it for a second sign that told of somebody else. (Paper 5, section 6.)

    python3 needs/silent_lesson.py 20             # twenty networks for each make and lesson (ten minutes)

`paid_report.py` asks the same of a report. Sixty networks learned to say how full a tank of theirs is, and all were right 98 times in a hundred; for those that had been paid for right words, or had only been shown them,
the word meant nothing when it came from outside. So a true report is no sign that the agent knows. (Paper 8.)

`empty_hand.py` asks whether a need gives up where its acts are often in vain. It does, by half, in every learner that cannot tell when a try is of use, and hands that can try only then undo it. (Paper 2, section 9.)

Written with the help of artificial intelligence (Claude, Anthropic); Attila Csiki is responsible for it.
