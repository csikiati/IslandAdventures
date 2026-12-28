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


# --- one word between two bodies ------------------------------------------------------------------------------------------------------
# A word means what went with it. Of the moments in which a hearer hears it and writes, let the hearer itself have the thing in the part q of them ("company"); let `usual` be how often it has it anyway.
# Three things keep q under 1: not everybody can see the thing (law of the common world), the feeling is not the same in two bodies (law of the shared feeling), and the word is mostly heard where the
# thing is not (law of lessons and news). They are one law.
def sure(q, usual, weight=np.inf, doubt=5.):
    """How surely a word says a thing, 0 (no more than usual) to 1, when it went with the word in the part `q` of so much weight of hearings."""
    q = usual + (q - usual) * (1 if np.isinf(weight) else weight / (weight + doubt))
    return (q - usual) / (1 - usual)


def company(usual, margin=.2, alike=.35):
    """How much company a word needs: the least q with which it is used, and the least with which it is believed."""
    used, room = usual + margin * (1 - usual), alike * usual * (1 - usual)
    return used, max(used, .5 + np.sqrt(.25 - room)) if room < .25 else used


def lessons_needed(margin=.2, doubt=5.):
    """How many clear hearings until a word is used at all: the least whole number of them that lifts it over the margin."""
    return int(np.ceil(doubt * margin / (1 - margin) - 1e-9))


# the common world
def thing(public, usual, noise=0., chance=0.):
    """A thing that this part of the bodies can see, as the word for it is written by a hearer who sees the caller stand at it.
    `noise`: the part of the word's hearings that came from elsewhere, `chance`: how often the thing is there then. Returns (sure, spread in the usual one)."""
    q = (1 - noise) * public + noise * chance
    return sure(q, usual), q * (1 - q) / (usual * (1 - usual))


# lessons and news
def news_for_a_lesson(usual, near_weight=1., far_weight=1., margin=.2, alike=.35):
    """A hearing is a lesson when the hearer has the thing too, and news when it has not. If both are written, how many pieces of news can a word carry for every lesson before nobody uses it any more,
    and before nobody believes it?"""
    return tuple(near_weight / far_weight * (1 - q) / q for q in company(usual, margin, alike))


# the shared feeling
def at_the_voice(stands_out=1.5, urge=.15, breath=12):
    """The mean and the variance of a plain state (0, 1) in the moments when it is voiced: it is voiced the more the further it stands out, and with a pause after each voice."""
    z = np.linspace(stands_out, stands_out + 6, 20001)
    p = np.minimum(1, urge * (z - stands_out))
    w = np.exp(-z * z / 2) * p / (1 + p * breath)
    m = (w * z).sum() / w.sum()
    return m, (w * (z - m) ** 2).sum() / w.sum()


def feeling(shared, noise=0., **voice):
    """A plain feeling with no sign outside, whose movement in two bodies goes together so far (their correlation, `shared`), written by a hearer when another voices it. In the village's mood the usual is 0.5
    and one spread a sixth. Returns (sure, spread in the usual one)."""
    m, v = at_the_voice(**voice)
    mean, var = shared * m, 1 - shared ** 2 * (1 - v)
    mix = (1 - noise) * mean, (1 - noise) * var + noise + noise * (1 - noise) * mean ** 2
    return sure(.5 + mix[0] / 6, .5), mix[1]


def shared_enough(margin=.2, alike=.35, **voice):
    """How far a feeling must be shared to get a common word (a mood of the village's make), and to have that word believed, in closed form."""
    m, v = at_the_voice(**voice)
    used = 3 * margin / m
    return used, max(used, np.sqrt((1 - alike) / (1 - v)))


# --- a word and its speakers -------------------------------------------------------------------------------------------------------------
def has_word(life, learning):
    """In a village whose bodies come and go, each staying `life` moments: what part of them has a word, if a newcomer among bodies that all have it takes `learning` moments on average to get it?
    One who has it teaches it, one who has not cannot. The part p solves p = 1 - (1 - exp(-a p)) / (a p) with a = life / learning; for a <= 2 only p = 0 does."""
    a = life / learning
    return 0. if a <= 2 else brentq(lambda p: p - 1 - np.expm1(-a * p) / (a * p), 3 * (a / 2 - 1) / a ** 2, 1)


def has_word_by_lot(life, learning):
    """The same where who goes is drawn by lot, so that stays are of every length and `life` is only their mean: x = 1 - 1/a, and a word dies out for a <= 1. (Nowak's law of a word, 2000.)"""
    return max(0., 1 - learning / life)


# --- a call that is meant ----------------------------------------------------------------------------------------------------------------
def part_felt(share, reliefs, spread, others=1, most=3.):
    """How much of another's relief a body feels that has this share in the needs of the others. A relief is felt against the usual spread of one's own, and never as more than `most` spreads. So when one of the
    others, in need, drinks, the body feels min(most, s r / (spread sqrt(1 + others s^2))) with s = share / others, and this is the mean of that over the reliefs r, as a part of the most that can be felt."""
    s, r = share / others, np.asarray(reliefs, float)
    return float(np.minimum(most, s * r / (spread * np.sqrt(1 + others * s * s))).mean() / most)


LEAD = .53, 1.78                                                  # from the trial runs (pairs, eleven shares from 0 to 4): the lead of the other's need where nothing is shared, and what is added where all of a relief is felt


def lead_of_the_need(share, reliefs, spread, others=1):
    """How much oftener a useful word is said when the other needs the thing: ln of the chance when it does over the chance when it does not."""
    return LEAD[0] + LEAD[1] * part_felt(share, reliefs, spread, others)


# --- what a word costs -------------------------------------------------------------------------------------------------------------------
def price_felt(price, need, spread):
    """What a price is worth to the hands of a body that has this need of what it has to pay with. The discomfort of a need n is n^2, so a price p raises it by p (2 n + p); it is felt against the usual spread of one's
    own ups and downs, and at once."""
    return price * (2 * np.asarray(need, float) + price) / spread


def priced(chance, price, need, spread, temp):
    """How often words are said at this price, if they were said with this chance when they cost nothing: their odds fall by exp(-felt / temp). (Where need can still grow. At its top a price takes nothing.)"""
    odds = np.asarray(chance, float) / (1 - np.asarray(chance, float)) * np.exp(-price_felt(price, need, spread) / temp)
    return odds / (1 + odds)


def with_effort(chance, effort, spread, temp):
    """The same for a price that is an effort: so much discomfort, whatever one needs. It falls on all alike."""
    odds = np.asarray(chance, float) / (1 - np.asarray(chance, float)) * np.exp(-effort / (spread * temp))
    return odds / (1 + odds)


def half_price(need, spread, temp):
    """The price at which the odds of a word are half of what they were."""
    return np.sqrt(need ** 2 + np.log(2) * temp * spread) - need
