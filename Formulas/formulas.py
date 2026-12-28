"""Push, lead, be known, tell: the formulas, in one file. Needs numpy and nothing else.

    from formulas import *
    lead(policy, X, column=3, act=0)              # how far a state moves an act, in points: any agent that can be given a moment and answers with the chance of each act
    can_be_known(state, sign)                     # how often a state could be told from a sign, from a record of both
    company_needed(usual=.2)                      # how much company a word (an alarm, a signal) needs to be used, and to be believed
    word_lives_on(stays, learning)                # does a word, or a practice, outlive those who have it?
    share_enough(relief, spread)                  # how much of another's need must be felt before all of its relief is, for one whose own life goes up and down so much?
    still_done(chance, cost(need, price), spread, temperature)      # how much is left of an act that has a price, for one who lacks so much of what it is paid in?

Every function says what it takes. The text beside it (formulas.md) says where each comes from, how well it held, and where it ends."""
from math import ceil, erf, sqrt

import numpy as np


def _root(f, lo, hi):
    """Where f, which changes its sign once between lo and hi, is nought."""
    a = f(lo)
    for _ in range(200):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (a > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# --- 1. Three jobs, as measurements ----------------------------------------------------------------------------------------------------
def lead(policy, X, column, act=None, open=None, groups=None, draws=1000, seed=0):
    """The swap test. policy(X) gives [moments, acts], the chance of each act at each moment; X holds moments that the agent has lived. At every moment the number in `column` is put to the agent's own low
    (what it goes below one time in ten) and to its own high, and nothing else is touched. Returns the points by which the chance of the act rises, and the 95% interval (`groups`, such as days or lives,
    are drawn anew, never single moments). `open`: at which moments the act could be chosen at all. act None: all acts at once, which add up to nought."""
    X = np.asarray(X, float)
    keep = np.ones(len(X), bool) if open is None else np.asarray(open, bool)
    X, g = X[keep], (np.arange(keep.sum()) // 50 if groups is None else np.unique(np.asarray(groups)[keep], return_inverse=True)[1])
    a, b = X.copy(), X.copy()
    a[:, column], b[:, column] = np.percentile(X[:, column], [10, 90])
    d = np.asarray(policy(b)) - np.asarray(policy(a))
    if act is None:
        return 100 * d.mean(0)
    d = d[:, act]
    n, s = np.bincount(g), np.bincount(g, d)
    pick = np.random.default_rng(seed).integers(len(n), size=(draws, len(n)))
    return 100 * d.mean(), tuple(100 * np.percentile(s[pick].sum(1) / n[pick].sum(1), [2.5, 97.5]))


def push(rate, X, column):
    """The same for how often it acts at all. rate(X) gives, for each moment, how many acts a moment brings. Returns the factor from the agent's own low to its own high."""
    X = np.asarray(X, float)
    a, b = X.copy(), X.copy()
    a[:, column], b[:, column] = np.percentile(X[:, column], [10, 90])
    return float(np.mean(rate(b)) / np.mean(rate(a)))


def known(state, said, near=.35, high=.8):
    """In what part of the moments with a strong state (above its `high` quantile) does what the agent says of it fit? `said`: its own report or reading, not a number where it says nothing.
    It fits when its squared distance from the state is under `near` of the state's usual spread, squared."""
    z, m = np.asarray(state, float), np.asarray(said, float)
    return float((np.isfinite(m) & (np.nan_to_num(m - z, nan=np.inf) ** 2 < near * z.var()))[z > np.quantile(z, high)].mean())


# --- 2. The first door: relief ---------------------------------------------------------------------------------------------------------
def acts_until_led(X, speed):
    """The law of credit: after how many acts of a kind 63% of the lead is there (or has gone, once the act eases no longer). X: what the choices were made from, each number against its own usual."""
    return float((np.asarray(X, float) ** 2).sum(1).mean() / speed)


def eases(discomfort, ended):
    """The law of enough: by how much an act that ends the need lowers the discomfort, counted in the changes that are usual from one act to the next. Under 1 the need is neglected, over 1 it leads.
    discomfort: at each choice, in order; ended: at which of them the act was chosen that ends the need."""
    fall = np.r_[-np.diff(np.asarray(discomfort, float)), np.nan]
    return float(np.nanmedian(fall[np.asarray(ended, bool)]) / np.nanstd(fall))


def vain(there_when_low, there_when_high, answered=1., unanswered=0.):
    """The law of the empty hand: how much a need seems to speak against reaching, only because there is seldom anything to reach when it is high (what is learned of the act at the high need less that at the low)."""
    return (answered - unanswered) * (there_when_high - there_when_low)


# --- 3. The second door: the echo ------------------------------------------------------------------------------------------------------
def echo(shared, alike=.35, near=.35):
    """The law of the echo: in what part of the moments a state can be told from a sign that shares this part of its movement (their correlation, squared; both plain).
    alike=1 gives the most that any reader can do who has only this sign."""
    return 0. if 1 - shared > alike else 1. if shared >= 1 else erf(sqrt(near / (2 * (1 - shared))))


def can_be_known(state, sign, alike=.35, near=.35, bins=60):
    """The same from a record of both, whatever their shape."""
    z = np.asarray(state, float)
    z = (z - z.mean()) / z.std()
    e = np.asarray(sign, float)
    b = np.searchsorted(np.unique(np.quantile(e, np.linspace(0, 1, bins + 1)[1:-1])), e)
    n = np.maximum(np.bincount(b), 1)
    m = np.bincount(b, z) / n
    v = np.bincount(b, (z - m[b]) ** 2) / np.maximum(n - 1, 1)
    return float(((v[b] < alike) & ((z - m[b]) ** 2 < near)).mean())


# --- 4. Two bodies: words, calls, alarms -----------------------------------------------------------------------------------------------
def told_lead(naming, heard, heeding):
    """How far what stands out for one leads what another does, by way of what is said. naming[u]: the chance that the caller says u when the thing stands out for it, less the chance when it does not;
    heeding[u]: the chance of the act when the other hears u (and has not the thing before it), less the chance when it hears some other sound; heard: the chance that a sound arrives. In points."""
    return 100 * heard * float(np.dot(naming, heeding))


def strength(company, usual):
    """How much a word says: 0, no more than usual; 1, always. company: in what part of the hearings that it learned from the hearer had the thing itself; usual: how often it has it anyway."""
    return (company - usual) / (1 - usual)


def company_needed(usual, margin=.2, alike=.35):
    """The law of company: from which company on a word is used, and from which on it is believed."""
    used, room = usual + margin * (1 - usual), alike * usual * (1 - usual)
    return used, max(used, .5 + sqrt(.25 - room)) if room < .25 else used


def news_for_a_lesson(usual, near_weight=1., far_weight=1., **strict):
    """How many pieces of news a word can carry for each lesson before it is used no longer, and before it is believed no longer, by hearers who cannot tell the two apart."""
    return tuple(near_weight / far_weight * (1 - q) / q for q in company_needed(usual, **strict))


def lessons_needed(margin=.2, doubt=5.):
    """How many clear hearings until a word is used at all."""
    return ceil(doubt * margin / (1 - margin) - 1e-9)


def feeling_shared_enough(mean, spread, margin=.6, alike=.35):
    """How far a feeling with no outer sign must be shared (the correlation between two bodies) to get a common word, and to have it believed. mean, spread: the mean and the variance of the caller's feeling at the
    moments when it speaks of it, in the feeling's own spreads. margin: by how many spreads the hearer must feel more than usual for the word to be worth using (0.6 is the 0.2 of the village's mood)."""
    used = margin / mean
    return used, max(used, sqrt((1 - alike) / (1 - spread))) if spread < alike else used


# --- 5. A word and those who have it ---------------------------------------------------------------------------------------------------
def time_there(stays):
    """The average time that those who are there have been there, from the lengths of their whole stays. (It is also the average time that they have still before them.) Equal stays T give T/2."""
    t = np.asarray(stays, float)
    return float((t ** 2).mean() / (2 * t.mean()))


def word_lives_on(stays, learning):
    """Does a word, or a practice, live on in a group whose members come and go? stays: the lengths of whole stays; learning: the time a newcomer takes to get it among people who all have it.
    One who has it passes it on, one who has not cannot. Returns whether it lives on, and the part of the members who have it."""
    t = np.sort(np.atleast_1d(np.asarray(stays, float)))
    if time_there(t) <= learning:
        return False, 0.
    return True, _root(lambda x: x - 1 + (-np.expm1(-x * t / learning)).mean() * learning / (x * t.mean()), 1e-9 + .5 * _small(t, learning), 1.)


def _small(t, learning):
    """The part just above the edge, to first order: a place from which to look for the root."""
    return min(.5, (time_there(t) / learning - 1) * 6 * t.mean() * learning ** 2 / (t ** 3).mean() * .5)


# --- 6. For somebody else --------------------------------------------------------------------------------------------------------------
def for_whom(policy, X, column, act, open=None):
    """How many times as likely an act is if another needs it as if it does not. As in lead, but divided: `column` holds the other's need, and X the moments at which the agent does not need the thing itself."""
    X = np.asarray(X, float)
    X = X if open is None else X[np.asarray(open, bool)]
    a, b = X.copy(), X.copy()
    a[:, column], b[:, column] = np.percentile(X[:, column], [10, 90])
    return float(np.asarray(policy(b))[:, act].mean() / np.asarray(policy(a))[:, act].mean())


def felt(share, relief, spread, others=1, most=3.):
    """The law of the share: what part of the most that can be felt is felt of another's relief by one who has this share in its discomfort. relief: by how much the other's discomfort falls when it is eased (one number
    or many); spread: the usual spread of the falls of one's own from one act to the next; others: among how many the share is divided; most: beyond so many usual changes the teacher feels no more."""
    s, r = share / others, np.asarray(relief, float)
    return float(np.minimum(1, s * r / (most * spread * np.sqrt(1 + others * s * s))).mean())


def share_enough(relief, spread, most=3.):
    """The share from which on all is felt that can be felt of another's relief (between two). Infinite where the relief is too small against one's own usual ups and downs."""
    e = relief / spread
    return most / sqrt(e * e - most * most) if e > most else float("inf")


# --- 7. To ask, and what it costs ------------------------------------------------------------------------------------------------------
def cost(need, price, discomfort=np.square):
    """By how much a price raises the discomfort of one who already lacks so much of what it is paid in. (An effort that is the same for all needs no such function: it is its own cost.)"""
    need = np.asarray(need, float)
    return discomfort(need + price) - discomfort(need)


def still_done(chance, cost, spread, temperature):
    """The law of a price: how often an act is still done that costs so much discomfort at once, and was done with this chance when it cost nothing. spread: the usual spread of the falls of one's discomfort from one act
    to the next; temperature: the smaller, the more decidedly one chooses. (For learners that credit the last act alone, or learn slowly. Those that credit many acts and learn fast may do it less.)"""
    c = np.asarray(chance, float)
    odds = c / (1 - c) * np.exp(-np.asarray(cost, float) / (spread * temperature))
    return odds / (1 + odds)


def half_silent(need, spread, temperature):
    """The price, paid in what one lacks, at which the odds of an act are half of what they were (where the discomfort is the square of the need)."""
    return np.sqrt(np.square(need) + np.log(2) * spread * temperature) - need
