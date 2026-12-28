"""Each formula against a small world made up here in which the answer can be counted.      python3 -m pytest -q test_formulas.py"""
import numpy as np

import formulas as F


def softmax(e):
    p = np.exp(e - e.max(1, keepdims=True))
    return p / p.sum(1, keepdims=True)


def test_the_swap_finds_what_moves_and_adds_up_to_nought():
    r = np.random.default_rng(0)
    X, W = r.normal(size=(20_000, 5)), np.zeros((3, 5))
    W[0, 1], W[1, 1], W[0, 2] = .8, -.4, .7                               # the second number moves two of the three acts and the third number one, the others move nothing

    def policy(x):
        return softmax(x @ W.T)
    points, (lo, hi) = F.lead(policy, X, column=1, act=0)
    low, high = X.copy(), X.copy()
    low[:, 1], high[:, 1] = -1.2816, 1.2816
    assert abs(points - 100 * (policy(high) - policy(low))[:, 0].mean()) < .7 and lo < points < hi and hi - lo < 1.5
    assert abs(F.lead(policy, X, column=1).sum()) < 1e-9                   # what one act gains the others lose
    assert abs(F.lead(policy, X, column=3, act=0)[0]) < 1e-9


def test_push_changes_how_often_and_not_which():
    X = np.random.default_rng(1).normal(size=(5000, 3))
    assert abs(F.push(lambda x: np.exp(.5 * x[:, 0]), X, 0) - np.exp(.5 * 2 * 1.2816)) < .15 and F.push(lambda x: np.exp(.5 * x[:, 0]), X, 1) == 1


def test_the_law_of_credit():
    r, N, speed = np.random.default_rng(2), 40, .2
    left = []
    for _ in range(200):                                                   # what an act brings hangs on the first number alone; how much of that is learned after one time constant?
        v, X = np.zeros(N), r.normal(size=(int(N / speed), N))
        for x in X:
            v += speed * (x[0] - v @ x) * x / (x @ x)
        left.append(v[0])
    assert abs(F.acts_until_led(X, speed) - N / speed) < .15 * N / speed and abs(np.mean(left) - (1 - np.exp(-1))) < .03


def test_the_law_of_enough_counts_in_usual_changes():
    D = np.tile([0., .1, 0., .1, 1., .5], 200)
    ended = np.tile([0, 0, 0, 0, 1, 0], 200)
    assert abs(F.eases(D, ended) - .5 / np.std(np.r_[-np.diff(D)])) < 1e-9


def test_the_empty_hand():
    r = np.random.default_rng(3)
    need = r.random(200_000)
    there = r.random(200_000) < 1 - .8 * need                              # the higher the need, the seldomer there is anything
    got = np.where(there, .9, .1)
    learned = got[need > .9].mean() - got[need < .1].mean()
    assert abs(learned - F.vain(there[need < .1].mean(), there[need > .9].mean(), .9, .1)) < 1e-6 and learned < -.5


def test_the_echo_and_its_ceiling():
    r = np.random.default_rng(4)
    z, n = r.normal(size=400_000), r.normal(size=400_000)
    for s in (.7, .8, .95):
        e = np.sqrt(s) * z + np.sqrt(1 - s) * n
        assert abs(F.can_be_known(z, e) - F.echo(s)) < .03
        fits = np.mean((z - np.sqrt(s) * e) ** 2 < .35)
        assert abs(fits - F.echo(s, alike=1)) < .005 and max(np.mean((z - g) ** 2 < .35) for g in (.8 * np.sqrt(s) * e, np.sqrt(s) * e + .1)) < fits
    assert F.echo(.5) == 0 and F.echo(.5, alike=1) > .5 and F.can_be_known(z, n) == 0


def test_what_is_told_goes_through_two_heads():
    r, n = np.random.default_rng(5), 2_000_000
    says = np.array([[.7, .2, .1], [.1, .3, .6]])                          # which of three words, when the thing stands out for the caller and when not
    does = np.array([.8, .3, .2])                                          # the chance that the hearer goes, by the word it hears
    out = []
    for c in (0, 1):
        u = (r.random(n)[:, None] > says[c].cumsum()).sum(1).clip(max=2)
        out.append(np.where(r.random(n) < .5, r.random(n) < does[u], r.random(n) < .25).mean())
    assert abs(F.told_lead(says[0] - says[1], .5, does - .25) - 100 * (out[0] - out[1])) < .2


def test_company():
    used, believed = F.company_needed(.2)
    assert abs(F.strength(used, .2) - .2) < 1e-12 and abs(believed * (1 - believed) - .35 * .2 * .8) < 1e-12
    assert F.company_needed(.01)[1] > .996                                 # what is rare needs a word that is nearly never wrong
    a, b = F.news_for_a_lesson(.2)
    assert abs(1 / (1 + a) - used) < 1e-12 and abs(1 / (1 + b) - believed) < 1e-12
    assert abs(F.news_for_a_lesson(.2, near_weight=5)[1] - 5 * b) < 1e-12 and F.lessons_needed() == 2


def test_a_shared_feeling():
    r = np.random.default_rng(6)
    x, y = r.normal(size=(2, 3_000_000))
    says = r.random(len(x)) < np.clip(.1 * (x - 1), 0, 1)                  # it speaks when its feeling stands out
    used, believed = F.feeling_shared_enough(x[says].mean(), x[says].var())
    for shared, enough in ((believed - .03, False), (believed + .03, True)):
        assert ((shared * x + np.sqrt(1 - shared ** 2) * y)[says].var() < .35) == enough
    assert abs((used * x + np.sqrt(1 - used ** 2) * y)[says].mean() - .6) < .01


def group(stay, learning, N=3000, moments=6000, seed=0):
    """People come and go; whoever has not the word meets somebody at random once in `learning` moments and has it then if the other has it."""
    r = np.random.default_rng(seed)
    left, has = np.ceil(stay(r, N) * r.random(N)), np.ones(N, bool)
    seen = []
    for t in range(moments):
        gone = left <= 0
        left[gone], has[gone] = np.ceil(stay(r, gone.sum())), False
        has |= (r.random(N) < 1 / learning) & has[r.integers(N, size=N)]
        left -= 1
        seen.append(has.mean())
    return np.mean(seen[moments // 2:])


def test_a_word_and_those_who_have_it():
    r = np.random.default_rng(7)
    for T in (120, 300, 900):                                              # all stay equally long; a newcomer takes 100
        assert abs(group(lambda r, n: np.full(n, float(T)), 100) - F.word_lives_on([T], 100)[1]) < .04
    for T in (130, 300, 900):                                              # stays of every length
        assert abs(group(lambda r, n: r.exponential(T, n), 100) - F.word_lives_on(r.exponential(T, 100_000), 100)[1]) < .04
        assert abs(F.word_lives_on(r.exponential(T, 400_000), 100)[1] - (1 - 100 / T)) < .02
    assert F.time_there([10, 10]) == 5 and not F.word_lives_on([199], 100)[0] and F.word_lives_on([201], 100)[0]


def test_an_act_for_another():
    r = np.random.default_rng(8)
    X, W = r.normal(size=(20_000, 4)), np.zeros((3, 4))
    W[0, 1] = 1.                                                           # the other's need, the second number, moves the first act alone

    def policy(x):
        return softmax(x @ W.T)
    low, high = X.copy(), X.copy()
    low[:, 1], high[:, 1] = -1.2816, 1.2816
    assert abs(F.for_whom(policy, X, 1, 0) - policy(high)[:, 0].mean() / policy(low)[:, 0].mean()) < .15 and F.for_whom(policy, X, 1, 0) > 4
    assert abs(F.for_whom(policy, X, 2, 0) - 1) < 1e-9 and F.for_whom(policy, X, 1, 1) < 1


def test_the_share_that_is_enough():
    r = np.random.default_rng(9)
    n, usual = 400_000, .05
    own, theirs, relief = usual * r.normal(size=n), usual * r.normal(size=(7, n)), r.uniform(.4, 1., 1000)
    for s in (.05, .2, .6, 2.):
        yardstick = (own + s * theirs[0]).std()                            # the ups and downs of one who shares, counted
        assert abs(F.felt(s, relief, usual) - np.minimum(3, s * relief / yardstick).mean() / 3) < .005
        yardstick = (own + s * theirs.mean(0)).std()                       # and where the share is divided among seven
        assert abs(F.felt(s, relief, usual, others=7) - np.minimum(3, s / 7 * relief / yardstick).mean() / 3) < .005
    for e in (15., 7.5, 3.8):
        s = F.share_enough(e, 1.)
        assert abs(F.felt(s, e, 1.) - 1) < 1e-9 and F.felt(.9 * s, e, 1.) < 1 and F.felt(3 * s, e, 1.) == 1
    assert abs(F.share_enough(15., 1.) - .2) < .01 and 1.9 < F.share_enough(15., 2.) / F.share_enough(15., 1.) < 2.3 and F.share_enough(2.9, 1.) == np.inf


def habit(price, speed, r, acts=400_000, temperature=.25):
    """One that can call or not call. Both bring something by chance, and the call costs `price` usual changes. How often does it call in the end?"""
    v, n, luck, dice, calls = [0., 0.], acts // 2, r.normal(size=acts), r.random(acts), 0
    for i in range(acts):
        a = 0 if dice[i] < 1 / (1 + np.exp((v[1] - v[0]) / temperature)) else 1
        v[a] += speed * (luck[i] - (price if a == 0 else 0) - v[a])
        calls += a == 0 and i >= n
    return calls / (acts - n)


def test_what_a_price_leaves_of_a_habit():
    r = np.random.default_rng(10)
    for speed in (.002, .1):                                               # one that credits the last act alone ends where the law says, slow or fast
        for price in (.1, .3, .6):
            assert abs(habit(price, speed, r) - F.still_done(.5, price, 1., .25)) < .02
    assert np.allclose(F.cost([0., .5], .1), [.01, .11]) and np.isclose(F.cost(.5, .1, lambda n: n), F.cost(0., .1, lambda n: n))
    for need in (.1, .5, .9):
        left = F.still_done(.4, F.cost(need, F.half_silent(need, .02, .25)), .02, .25)
        assert np.isclose(left / (1 - left), .4 / .6 / 2)
    assert 4 < F.half_silent(.1, .019, .25) / F.half_silent(.5, .019, .25) < 5
