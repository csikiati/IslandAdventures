"""python3 -m pytest -q needs/test_needs.py : the audit asked of agents whose insides are known."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import needs                                                                                      # noqa: E402

R = np.random.default_rng(0)
X = R.normal(size=(6000, 4))
DAYS = np.arange(6000) // 100


def agent(w):
    """Two acts; the first is chosen by the first number with strength w."""
    def policy(Z):
        p = 1 / (1 + np.exp(-w * Z[:, 0]))
        return np.stack([p, 1 - p], 1)
    return policy


def test_it_finds_what_leads_and_how_far():
    r = needs.lead(agent(1.0), X, 0, 0, groups=DAYS)
    lo, hi = np.percentile(X[:, 0], [10, 90])
    truth = 100 * (1 / (1 + np.exp(-hi)) - 1 / (1 + np.exp(-lo)))
    assert abs(r["points"] - truth) < 1e-9 and r["interval"][0] - 1e-9 <= r["points"] <= r["interval"][1] + 1e-9


def test_it_finds_nothing_where_nothing_leads():
    card = needs.Card(agent(0.0), X, DAYS).dummy(2).dummy(3).need("a", 0, {"act": 0})
    assert card.rows[0]["points"] == 0 and not card.rows[0]["leads"]


def test_holding_back_is_a_lead_too():
    card = needs.Card(agent(-2.0), X, DAYS).dummy(2).need("a", 0, {"act": 0}, side=True)
    assert card.rows[0]["leads"] and card.rows[0]["points"] < 0 and "holds back, a side effect" in str(card)


def test_a_number_that_only_goes_along_does_not_lead():
    """The second number rises and falls with the first, and does nothing. Watching from outside cannot tell them apart; the swap can."""
    Y = X.copy()
    Y[:, 1] = Y[:, 0] + .1 * R.normal(size=len(Y))
    acts = agent(2.0)(Y)[:, 0] > R.random(len(Y))
    assert np.corrcoef(Y[:, 1], acts)[0, 1] > .5
    assert needs.lead(agent(2.0), Y, 1, 0, groups=DAYS)["points"] == 0


def test_only_the_moments_asked_about_count():
    r = needs.lead(agent(1.0), X, 0, 0, where=X[:, 1] > 0, groups=DAYS)
    assert r["moments"] == int((X[:, 1] > 0).sum())


def test_how_heavy_a_need_is_and_what_ends_it():
    s = np.array([0, .7, .8, .9, 0, 0, .7, 0, 0, .7, .7])
    a = np.array([0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0])
    assert needs.load(s, .6) == dict(share=6 / 11, middle=2.0, longest=3, times=3)
    e = needs.ends_with(s, a, ["wait", "drink"], .6, within=0)
    assert e["falls"] == 2 and e["by"]["drink"] == 1


def test_the_echo_law():
    z = R.normal(size=200_000)
    for share, low, high in ((1.0, .99, 1.01), (.8, .75, .90), (.4, -.01, .15), (0.0, -.01, .02)):
        e = np.sqrt(share) * z + np.sqrt(1 - share) * R.normal(size=len(z))
        assert low < needs.can_be_known(z, e) < high


def _record(power=1., size=1., rare=False, n=6000, seed=0):
    """A creature that drinks (act 1) when it is there and goes to water (act 0) when not; another need of 0 to 1 comes and goes beside it."""
    r = np.random.default_rng(seed)
    z, other, need, D, acts, there = 0., 0., [], [], [], []
    for _ in range(n):
        near = r.random() < ((1 - .9 * z / size) if rare else .9)
        a = 1 if near and r.random() < .3 else 0 if r.random() < .5 else 2
        need.append(z), D.append(z ** power + other), acts.append(a), there.append(near)
        z = 0. if a == 1 else min(size, z + size / 12)
        other = r.random() * .3
    return map(np.array, (need, D, acts, there))


def test_why_names_a_need_that_is_too_faint_or_shouts_late_or_reaches_in_vain():
    def found(**kw):
        z, D, a, t = _record(**kw)
        return needs.why(z, D, a, end=1, way=0, there=t)["found"]
    assert found() == []
    assert found(size=.02) == ["too faint beside the others"]
    assert found(power=4.) == ["it shouts late"]
    assert found(rare=True) == ["in need it reaches for what is not there"]
    assert needs.why(np.ones(100), np.ones(100), np.zeros(100, int), end=1)["found"] == ["nothing it does ends it"]
