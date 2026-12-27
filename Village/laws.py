"""What should come out, worked out beforehand from the readers' rules alone.

Nothing here looks at a life. Each function takes the numbers that a village is built with (and, where a law needs it, how often a thing is
usually in sight) and says where a word should begin to be used, and where it should begin to be believed."""
import numpy as np
from scipy.optimize import brentq


# --- one reader (papers 1 to 3) ------------------------------------------------------------------------------------------------------
def echo(shared, alike=.35, near=.35):
    """The law of the echo: how much of a state can be read from a sign that shares this part of its movement (both plain)."""
    from math import erf, sqrt
    return 0. if 1 - shared >= alike else 1. if shared >= 1 else erf(sqrt(near / (2 * (1 - shared))))


def credit(numbers_in_view, eta):
    """The law of credit: how many acts of one kind until a lead is two thirds of the way there."""
    return numbers_in_view / eta


# --- two bodies ----------------------------------------------------------------------------------------------------------------------
def sure(m, usual, weight=np.inf, doubt=4.):
    """How surely a word says a column, 0 (no more than usual) to 1, when `m` of it went with the word over so much weight of hearings."""
    m = usual + (m - usual) * (1 if np.isinf(weight) else weight / (weight + doubt))
    return (m - usual) / (1 - usual)


def thing(public, usual, noise=0., chance=0.):
    """A thing that this part of the bodies can see, as the word for it is written by a hearer who sees the caller stand at it.
    `noise`: the part of the word's hearings that came from elsewhere, `chance`: how often the thing is there then. Returns (sure, spread in the usual one)."""
    m = (1 - noise) * public + noise * chance
    return sure(m, usual), m * (1 - m) / (usual * (1 - usual))


def at_the_voice(stands_out=1.5, urge=.15, breath=12):
    """The mean and the variance of a plain state (0, 1) in the moments when it is voiced: it is voiced the more the further it stands out, and with a pause after each voice."""
    z = np.linspace(stands_out, stands_out + 6, 20001)
    q = np.minimum(1, urge * (z - stands_out))
    w = np.exp(-z * z / 2) * q / (1 + q * breath)
    m = (w * z).sum() / w.sum()
    return m, (w * (z - m) ** 2).sum() / w.sum()


def feeling(shared, noise=0., **voice):
    """A feeling with no sign outside, of which two bodies have this part in common (their correlation), written by a hearer when another voices it. `shared` as in the village's
    mood: usual 0.5, one spread a sixth. Returns (sure, spread in the usual one)."""
    m, v = at_the_voice(**voice)
    mean, var = shared * m, 1 - shared ** 2 * (1 - v)
    mix = (1 - noise) * mean, (1 - noise) * var + noise + noise * (1 - noise) * mean ** 2
    return sure(.5 + mix[0] / 6, .5), mix[1]


def _falls_below(f, level, lo, hi):
    """Where f, which falls from lo to hi, gets under a level: lo if it is under it already, not a number if it never is."""
    return lo if f(lo) < level else np.nan if f(hi) >= level else brentq(lambda x: f(x) - level, lo, hi)


def word_for_a_thing(usual, margin=.2, alike=.35, noise=0., chance=0.):
    """How public a thing must be to get a common word, and to have that word believed."""
    used = _falls_below(lambda q: -thing(q, usual, noise, chance)[0], -margin, 0, 1)
    return used, _falls_below(lambda q: thing(q, usual, noise, chance)[1], alike, max(.5, used), 1)          # from one half on: a coin's toss is as unlike as things can be


def word_for_a_feeling(margin=.2, alike=.35, noise=0., **voice):
    """How far a feeling must be shared to get a common word, and to have that word believed."""
    used = _falls_below(lambda s: -feeling(s, noise, **voice)[0], -margin, 0, 1)
    return used, _falls_below(lambda s: feeling(s, noise, **voice)[1], alike, used, 1)


def news_for_a_lesson(usual, near_weight, far_weight, margin=.2, alike=.35):
    """A word is a lesson when the hearer sees the thing too, and news when it does not. If hearings of both kinds are written, how many pieces of news can a word carry for
    every lesson before nobody uses it any more, and before nobody believes it?"""
    used = usual + margin * (1 - usual)
    believed = .5 + np.sqrt(.25 - alike * usual * (1 - usual)) if alike * usual * (1 - usual) < .25 else used
    return tuple(near_weight / far_weight * (1 - q) / q for q in (used, max(used, believed)))


def spread_of_a_word(lessons, lifetime, needed):
    """A word in a village where bodies come and go: `lessons` in it that a body gets in a moment when everybody knows it, `lifetime` in moments, `needed`: lessons until it is used.
    Returns how many newcomers one who knows it teaches in its life, and the part of the bodies that should know it."""
    r = lessons * lifetime / needed
    return r, max(0., 1 - 1 / r)
