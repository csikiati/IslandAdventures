"""E.L.E.M.E.R. in Clawfield (17 Dec 2026): the same minds as on Mesa Island (island_life14: SteadyReaders, the
answer and relief as teachers of acts, three bodies as three arms), living in a new world: Clawfield
(csikiati/IslandAdventures), a 100x100 grid of meadow, water, trees, rocks, weather, day and night.

What is new, against the island:

* The world is stepped, not raced: it stays paused, and the driver moves it on one tick per moment, after every body
  has sensed and acted. A run repeats exactly from the same saved world and lives, and it goes as fast as the
  computer can think: about 20-30 moments a second for three bodies, against 4 on the island.
* Each body joins with the physical profile: the world sends it quantities only, in its own frame (how far ahead and
  to the right), with no names of things, agents, events or feelings, and no judged comfort. An act's answer is only
  whether it worked. It also acts in its own frame: ahead, to the right, behind... never by the compass.
* Senses (eleven vocabularies, 96 numbers): the body (moved, turned, held), touch (the ground underfoot and around,
  things and loose things within reach, a step that did not go), the eye (in 8 directions round the body: the nearest
  thing, its distance, apparent size, lightness, warmth, small spots on it), the ground seen (lightness and blueness,
  ahead, right, behind, left), the scene (bodies, loose things, spotted things seen), the ear (loudness, from where,
  pitch and grain), the air (rain and wind heard, a hum), the skin (warmth felt, wet, rain, snow, sun, wind), the light
  (how bright, how far one sees), taste (sweet, earthy, fresh, fading) and the belly (growls, fullness). From the ninth kind
  on also the mouth (how moist it is).
* Felt (the observer's key, read through the senses): stamina (the world's energy), weight, tension, ache, glow,
  hunger (the body's own stomach, filled by what is swallowed), thirst (the world's hydration), chill, damp, drift.
* Hands: Walk and Run (8 ways round the body, toward the nearest thing, toward the nearest loose or spotted thing,
  toward something far ahead), Take (the nearest thing within reach), Drop, Eat (what is held), Drink, Use (bare
  hands or a tool on the thing within reach), Rest, Sleep, Talk (a syllable: the sound of the word read through).
* A body that dies is given a new one by joining again: the mind goes on. Every death is logged.

    python elemer_grid.py --endolexis ../endolexis --url http://127.0.0.1:4780 --operator OP --moments 20000 \
        --out grid_life1 --bodies A,B,C
"""
import argparse
import gc
import json
import pickle
import signal
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import elemer_island as ei                      # noqa: E402  the minds, the relief teacher, the novelty, the belly

# --- the senses ------------------------------------------------------------------------------------------------------
SIZES = [4, 9, 40, 8, 4, 12, 5, 6, 2, 4, 2]
SENSE_NAMES = ["body", "touch", "eye", "ground", "scene", "ear", "air", "skin", "light", "taste", "belly"]
LETTERS = "bteushakiqg"
FIRST_WORDS = [40, 40, 140, 40, 30, 40, 20, 20, 10, 20, 10]
FELT = ["stamina", "weight", "tension", "ache", "glow", "hunger", "thirst", "chill", "damp", "drift"]
FELT5 = FELT[:-1] + ["slow", "drift"]         # (22 Dec 2026) the fifth kind's: a slow control beside the quick one


def use_kind(kind):
    """What the body feels, by the kind of life (all bodies of a session are of one kind)."""
    global FELT
    if kind >= 5:
        FELT = list(FELT5)

ACTIVE = dict(ei.ACTIVE, thirst=lambda v: v > 0.6, slow=lambda v: v > 0.6)

# --- the hands -------------------------------------------------------------------------------------------------------
REL = ["ahead", "ahead-right", "right", "behind-right", "behind", "behind-left", "left", "ahead-left"]
SIDES = {(1, 0): "ahead", (0, 1): "right", (-1, 0): "behind", (0, -1): "left"}
HANDS = ["Walk", "Run", "Take", "Drop", "Eat", "Drink", "Use", "Rest", "Sleep", "Talk"]
DETAILS = {"Walk": tuple(range(11)), "Run": tuple(range(11)), "Take": (0,), "Drop": (0,), "Eat": (0,),
           "Drink": (0,), "Use": (0,), "Rest": (0,), "Sleep": (0,), "Talk": (0,)}
WORLD_ACT = {"Walk": "walk", "Run": "run", "Take": "take", "Drop": "drop", "Eat": "eat", "Drink": "drink",
             "Use": "use", "Rest": "rest", "Sleep": "sleep", "Talk": "speak"}
WORLD_ACT.update({h: "walk" for h in ("Toward-standing", "Toward-water", "Toward-spots", "Toward-glow", "Toward-body",
                                     "Away-body")})     # (19 Dec 2026) aimed steps are steps
SYLLABLES = [o + v for o in "kptm" for v in "aeiu"]      # 16 sounds a body can utter; their meaning is the hearer's

# --- (19 Dec 2026) the second kind of life (grid_life9 on): an eye for what lasts, aimed hands, a longer horizon ----
# The eye sees standing things (trees, rocks, hollows, the house, a fire's glow) apart from the loose litter, which
# covered them: in 74% of directions the nearest thing seen was loose, and within a world day 82% of those had changed.
# Litter is a coarse sense of its own. The hands can aim at what the eye sees.
SIZES2 = [4, 9, 48, 8, 8, 4, 12, 5, 6, 2, 4, 2]
SENSE_NAMES2 = ["body", "touch", "eye", "litter", "ground", "scene", "ear", "air", "skin", "light", "taste", "belly"]
LETTERS2 = "btelushakiqg"
FIRST_WORDS2 = [40, 40, 160, 30, 40, 30, 40, 20, 20, 10, 20, 10]
# (27 Dec 2026) the ninth kind: the mouth's moistness, one number
MOUTH_SENSE, MOUTH_LETTER, MOUTH_SIZE, MOUTH_WORDS = "mouth", "m", 1, 10
# (24 Dec 2026) the sixth kind: what the hands feel round the body (the wettest and the softest ground they reach, fruit that
# hangs there), and an eye that tells near from far by how large a thing looks (see looks).
SIZES6 = [4, 12, 48, 8, 8, 4, 12, 5, 6, 2, 4, 2]
AIMS = {"Toward-standing": "standing", "Toward-water": "water", "Toward-spots": "spots", "Toward-glow": "glow",
        "Toward-body": "body", "Away-body": "body"}
HANDS2 = ["Walk", "Run", "Toward-standing", "Toward-water", "Toward-spots", "Toward-glow", "Toward-body", "Away-body",
          "Take", "Drop", "Eat", "Drink", "Use", "Rest", "Sleep", "Talk"]
DETAILS2 = {**{h: (0,) for h in HANDS2}, "Walk": tuple(range(8)), "Run": tuple(range(8))}
def watery(c):
    """Ground the eye takes for water: bluer than green and much bluer than red, at any light (no name: a colour)."""
    return c[2] > 0.04 and c[2] > 1.1 * c[1] and c[2] > 1.5 * c[0]
RELIEF_LAGS = (12, 48, 192)             # relief over a longer horizon: the fall in discomfort after 12, 48 and 192
RELIEF_LAG_WEIGHTS = (0.5, 0.3, 0.2)    # moments, weighed: a step toward water earns part of the drink that follows
# (20 Dec 2026) the third kind (grid_life10): relief learned slowly and passed back along the chain of acts. An act's
# worth is the fall in discomfort until the next act (against the usual fall, in its own spread), plus CHAIN_GAMMA times
# the worth of the act that follows. It is learned with a small step (RELIEF_ETA of the error, against 1 before), so
# it is the mean over many acts, not the last few. As in the original engine (SARSA: learned from the act taken next).
CHAIN_GAMMA = 0.9
RELIEF_ETA = 0.01
# (21 Dec 2026) the fourth kind (grid_life11): as the third, but at a choice relief counts only what is special about
# the moment: each hand's worth against its own usual worth (a slow mean over all the body's choices, BASE_RATE). In
# grid_life10 relief taught "eating usually feels good", so A tried Eat everywhere; this keeps "eating feels better now".
BASE_RATE = 0.002
# (22 Dec 2026) the fifth kind (grid_life12), after an audit of what was assumed and never tested:
#   discomfort   each need by its own level, squared (NEED_POWER), added up: the hungrier, the more a meal relieves.
#                Before, each need was counted in units of its own recent spread. That made the quick little ones the
#                loudest (tension and ache were 88% of all relief, hunger 5%, thirst 2%), made a lasting need fade into
#                "the usual", and made a meal worth the same at any hunger.
#   startle      the body's own noise no longer makes it tense: its own running did, and that is what "running feels
#                bad" (grid_life10) was.
#   sleep        all bodies sleep at the world's night. The world's day is 600 moments; the minds kept a day of 1200,
#                each shifted by a third, so A slept mostly by day and C mostly by night, in every life.
#   the chain    relief is not carried over a night: the last act of a day was credited with the whole night's change.
#   relief       learned and used as in the third kind (not against its own usual, as in the fourth).
#   slow         a second control beside drift: linked to nothing, but as slow as hunger. Drift is quick; whether a
#                slow state is read falsely was never tested.
# (24 Dec 2026) the sixth kind (grid_life14): as the fifth, and a dry mouth. In grid_life13 a body was truly thirsty when it
# drank only 1 to 14 times in six sessions, so relief had almost nothing to teach about water. The mouth (the world's:
# dry half a day after the last drink, wet after any) is felt as thirst up to MOUTH_FELT, well under what counts as
# pressing (0.6); the body's real lack of water is felt as before, whichever is more.
# (25 Dec 2026) the seventh kind (grid_life15): as the sixth, and relief that reaches the acts before. In grid_life14 thirst
# led all six bodies to drink where water was, and none to go to water it saw. The relief teacher had learned the worth of a
# drink (about 0.2) and next to nothing of the step before it (0.01), in a voice 25 times quieter than the answer teacher's.
# Now a fall in discomfort is credited to the last few acts, each by TRACE less than the one after it (times CHAIN_GAMMA),
# and learned ten times faster. On 24 recorded sessions no speed alone (0.01 to 0.3) turned thirst toward water; the trace
# did at every speed, and not when relief came at random. No act, feeling or thing is named: it holds for all alike.
TRACE = 0.8
TRACE_ETA = 0.1
# (25 Dec 2026) the eighth kind (grid_life16): as the seventh, and an intention that lasts. The mind chooses about every third
# moment and the body stood still in between, so "toward water" was one cell: in grid_life15 91% of such acts were a
# single step before something else, and what lay four cells off was as good as out of reach on purpose. Now the body goes
# on with an aimed act (toward or away from anything, all alike) until it is there, is stopped, sleeps, or the mind
# chooses again. The mind is as free as before: it chooses as often, and any choice ends what was going on.
# (27 Dec 2026) the ninth kind (grid_life18): as the eighth, and the mouth is a sense too. Thirst leads the acts of a body
# with relief (three series, and living bodies whose teachers were changed over), yet thirst itself was hardly ever read:
# 1 to 7% of the moments it was high, in every body, for 24 sessions. Nothing in the senses went with it: a dry mouth was
# felt and never sensed. Hunger came to be read, after ten sessions or so, through the belly's fullness. Now the mouth's
# moistness is a small sense of its own (one number), beside the belly. How far it tells of this body's own thirst is set
# at birth (--mouths): 1, its own mouth; 0, a mouth that dries just as fast and is wetted at times of its own, after gaps
# like this body's own drinks'; between, a mixture. All else is the same for all. No word is given: only a quantity.
# (27 Dec 2026) the tenth kind: as the ninth, and a hand that goes toward something can be chosen only while that something
# is in sight. Until now a body could reach for water it did not see: nothing happened, and the teacher of answers learned that
# it is no use. Where water is rare a thirsty body is mostly one that sees none, so it learned this of *thirst*, and
# thirst spoke against going even when there was water to be seen. In the meadow with half of the water (Studies/
# leading-and-knowing, M10) thirst led to water it saw by 18 points instead of 4, and the bodies were thirsty for 29%
# of the time instead of 41%. No thing is named and no hand is favoured: what is not there cannot be reached for.
MOUTH_DRIES = 1.0 / 300              # the world's own rate, for the mouth that tells another tale
MOUTH_FIRST_GAPS = (60, 120, 180, 300, 420)     # its wettings, until this body has drunk ten times
MOUTH_FELT = 0.4
NEED_POWER = 2.0
WORLD_DAY, NIGHT_FROM = 600, 512     # ticks; the night is dark from 500 to 125: they sleep a third of the day, 512-112
SLOW_FADE = 900.0

EYE_FAR = 12.0              # what is not seen in a direction is "far" (sight never reaches beyond about 8 cells)
CORE_SETTLE = 60.0          # the body cools through over about an hour of world time (60 ticks)
CHILL_FROM, CHILL_SCALE = 12.0, 15.0     # felt warmth (degrees) below which the body is chilled; fully at -3
STOMACH_EMPTIES = 4800      # as on the island: a full stomach is empty in 4800 moments (8 world days)
STOMACH_RESERVE = 2.0       # a full stomach is 1; the body stores up to 2
SWALLOW_SCALE = 40.0        # (until 18 Dec) worth was the energy gained /40; now it is judged by taste
DISCOMFORT_FROM = ("hunger", "thirst", "chill", "damp", "ache", "tension")     # and a low mood, as distress


def sector(f, r):
    """Which of the 8 directions round the body (f ahead, r right), clockwise from ahead."""
    return int(round(np.degrees(np.arctan2(r, f)) / 45.0)) % 8


def looks(d):
    """(24 Dec 2026) How large something looks at a distance of d cells: 1 beside the body, half at two cells, a quarter at
    four; nothing seen is 0. The kinds before had the distance itself, 12 where nothing was seen: to them 1 and 3 cells
    away were almost the same. Whether water was within reach could hardly be told from all their senses together
    (0.69, where 0.5 is a guess), so no relief could teach them when to drink."""
    return 0.0 if d >= EYE_FAR else float(1.0 / max(d, 0.7))


def lightness(c):
    return float(sum(c) / 3.0)


def warmth(c):
    return float((c[0] + c[1]) / 2.0 - c[2])


def blueness(c):
    return float(c[2] - (c[0] + c[1]) / 2.0)


def seen_things(obs):
    """What the eye picks out round the body: (f, r, d, kind, colour, height, spots). kind: 'thing' (standing),
    'loose' (lying on the ground) or 'body'. The kind is the eye's own split (stands up / lies / moves on its own)."""
    out = []
    for c in (obs.get("sight") or {}).get("cells", []):
        f, r, d = c["f"], c["r"], c["d"]
        if c.get("body"):
            out.append((f, r, d, "body", c["body"]["c"], c["body"]["h"], 0))
        if c.get("thing"):
            th = c["thing"]
            out.append((f, r, d, "thing", th["c"], th["h"], (th.get("spots") or {}).get("n", 0)))
        for it in c.get("loose") or []:
            out.append((f, r, d, "loose", it["c"], it["h"], 0))
        if c.get("glow"):                       # (18 Dec) a patch that gives its own light and flickers: a fire
            out.append((f, r, d, "thing", c["glow"]["c"], c["glow"]["h"], 0))
    return out


class GridSenses:
    """Clockwork processors over the physical observation: never names (there are none), never map coordinates."""

    def __init__(self, seed=0, kind=1):
        self.r = np.random.default_rng(seed + 9)
        self.moved, self.turned, self.bump = 0.0, 0.0, 0.0
        self.mood = 0.0
        self.kind = kind

    def __call__(self, obs):
        return self.second(obs) if getattr(self, "kind", 1) >= 2 else self.first(obs)

    def first(self, obs):
        r = self.r
        dull = 1.0 + 0.8 * max(0.0, -self.mood)                 # a low mood blurs the eye and dulls the ear
        T = seen_things(obs)
        hands = (obs.get("touch") or {}).get("hands") or []
        body = [self.moved, self.turned, float(len(hands)), float(sum(h.get("mass", 0) for h in hands))]
        # touch: the ground underfoot, what stands and lies within reach (here and the four sides)
        cells = (obs.get("touch") or {}).get("cells") or []
        here = next((c for c in cells if c["f"] == 0 and c["r"] == 0), None) or {"ground": {}}
        g = here["ground"]
        around = [c for c in cells if not (c["f"] == 0 and c["r"] == 0)]
        things_around = [c["thing"] for c in around if c.get("thing")]
        touch = [g.get("hard", 0), g.get("soft", 0), g.get("rough", 0), g.get("wet", 0), g.get("temp", 0) / 10.0,
                 float(len(things_around)), float(max([t["hard"] for t in things_around] or [0])),
                 float(sum((c.get("loose") or {}).get("n", 0) for c in cells)), self.bump]
        # the eye: in each of 8 directions round the body, the nearest thing seen
        eye = []
        for k in range(8):
            mine = [t for t in T if sector(t[0], t[1]) == k]
            if mine:
                f, rr, d, kind, c, h, spots = min(mine, key=lambda t: t[2])
                dist = float(np.clip(d * (1 + 0.08 * dull * r.normal()), 0.3, EYE_FAR))
                eye += [dist, float(h) / max(d, 0.5), lightness(c) + 0.02 * dull * r.normal(),
                        warmth(c) + 0.02 * dull * r.normal(), float(spots)]
            else:
                eye += [EYE_FAR, 0.0, 0.0, 0.0, 0.0]
        # the ground seen, ahead, right, behind, left: how light, how blue
        quads = [[], [], [], []]
        for c in (obs.get("sight") or {}).get("cells", []):
            quads[((sector(c["f"], c["r"]) + 1) % 8) // 2].append(c["ground"])
        ground = []
        for q in quads:
            ground += ([float(np.mean([lightness(c) for c in q])), float(np.mean([blueness(c) for c in q]))]
                       if q else [0.0, 0.0])
        bodies = [t for t in T if t[3] == "body"]
        scene = [float(len(bodies)), float(min([t[2] for t in bodies] or [EYE_FAR])),
                 float(sum(t[3] == "loose" for t in T)), float(sum(t[6] > 0 for t in T))]
        # the ear: every sound of the last moments (the body's own from where it stands)
        hearing = obs.get("hearing") or {}
        S = hearing.get("sounds") or []
        loud = sum(s["level"] for s in S) * (1.0 + 0.4 * self.mood)
        startling = sum(s["level"] for s in S if s["f"] or s["r"]) * (1.0 + 0.4 * self.mood)     # not its own noise
        side = np.zeros(2)
        pitch, grain = np.zeros(4), np.zeros(4)
        for s in S:
            side += s["level"] * np.array([s["f"], s["r"]])
            pitch[min(int(s["pitch"] * 4), 3)] += s["level"]
            if s.get("grain", 0) > 0:
                grain[min(int(s["grain"] * 4), 3)] += s["level"]
        ear = [float(np.log1p(4 * loud)), float(len(S)), float(side[0] / (loud + 1e-6)), float(side[1] / (loud + 1e-6))]
        ear += [float(v) for v in pitch] + [float(v) for v in grain]
        w = hearing.get("wind") or {}
        air = [hearing.get("rain", 0), w.get("level", 0), w.get("f", 0), w.get("r", 0), hearing.get("hum", 0)]
        sk = obs.get("skin") or {}
        skin = [sk.get("felt", 15) / 10.0 + 0.03 * r.normal(), sk.get("wet", 0) + 0.02 * r.normal(), sk.get("rain", 0),
                sk.get("snow", 0), sk.get("sun", 0), sk.get("wind", 0)]
        light = [sk.get("light", 1.0) * float(np.exp(r.normal(0, 0.03))), float((obs.get("sight") or {}).get("radius", 0))]
        ta = obs.get("taste")
        if ta:
            fade = float(np.exp(-ta.get("ago", 0) / 30.0))
            taste = [ta["sweet"] * fade, ta["earthy"] * fade, ta["fresh"] * fade, ta["intensity"] * fade]
        else:
            taste = [0.0, 0.0, 0.0, 0.0]
        groups = [np.asarray(x, float) for x in (body, touch, eye, ground, scene, ear, air, skin, light, taste)]
        touched = dict(vec=np.concatenate(groups), T=T, cells=cells, bodies=bodies, loud=loud, startling=startling, bump=self.bump,
                       skin_felt=sk.get("felt", 15.0), wet=sk.get("wet", 0.0), sun=sk.get("sun", 0.0),
                       light=sk.get("light", 1.0), rain=sk.get("rain", 0.0), snow=sk.get("snow", 0.0),
                       held_mass=body[3], holding=len(hands) > 0,
                       in_reach=int(touch[7] + sum(1 for c in around if c.get("thing"))),
                       # the observer's key (18 Dec): something to eat within reach, held, lying, or hanging beside
                       near_glow=int(any(c.get("glow") and c["d"] <= 2.5 for c in (obs.get("sight") or {}).get("cells", []))),
                       food_near=int(len(hands) > 0 or touch[7] > 0 or any((t[0], t[1]) in SIDES and t[6] > 0 for t in T))
                       )
        return groups, touched


def _second_eye(self, obs, T, dull):
    """(19 Dec 2026) In each of 8 directions: the nearest standing thing (or a glow) and the nearest water seen."""
    r = self.r
    standing = [t for t in T if t[3] == "thing"]
    water = [(c["f"], c["r"], c["d"]) for c in (obs.get("sight") or {}).get("cells", []) if watery(c["ground"])]
    eye = []
    for k in range(8):
        mine = [t for t in standing if sector(t[0], t[1]) == k]
        if mine:
            f, rr, d, kind, c, h, spots = min(mine, key=lambda t: t[2])
            dist = float(np.clip(d * (1 + 0.08 * dull * r.normal()), 0.3, EYE_FAR))
            eye += [dist, float(h) / max(d, 0.5), lightness(c) + 0.02 * dull * r.normal(),
                    warmth(c) + 0.02 * dull * r.normal(), float(spots)]
        else:
            eye += [EYE_FAR, 0.0, 0.0, 0.0, 0.0]
        wk = [w[2] for w in water if sector(w[0], w[1]) == k]
        eye.append(float(min(wk)) if wk else EYE_FAR)
    return eye


def _second(self, obs):
    """The second kind of senses: the eye for standing things and water, litter apart, the scene of other bodies."""
    groups, touched = self.first(obs)
    dull = 1.0 + 0.8 * max(0.0, -self.mood)
    T = touched["T"]
    body, touch, _eye, ground, _scene, ear, air, skin, light, taste = groups
    eye = _second_eye(self, obs, T, dull)
    size = looks if self.kind >= 6 else (lambda d: d)
    if self.kind >= 6:                                         # six numbers a direction: the first and the last are distances
        for k in range(8):
            eye[6 * k], eye[6 * k + 5] = looks(eye[6 * k]), looks(eye[6 * k + 5])
        # the world's touch has always reached here and the four sides; only the ground underfoot was passed on
        under = [c["ground"] for c in touched["cells"]] or [{}]
        touch = np.r_[touch, max(g.get("wet", 0) for g in under), max(g.get("soft", 0) for g in under),
                      float(sum(t[6] for t in T if t[6] > 0 and t[2] <= 1.05))]
    loose = [t for t in T if t[3] == "loose"]
    litter = []
    for q in range(4):                                         # ahead, right, behind, left
        mine = [t for t in loose if ((sector(t[0], t[1]) + 1) % 8) // 2 == q]
        litter += [float(len(mine)), float(size(min([t[2] for t in mine] or [EYE_FAR])))]
    bodies = touched["bodies"]
    near = min(bodies, key=lambda t: t[2]) if bodies else None
    scene = [float(len(bodies)), float(size(near[2] if near else EYE_FAR)),
             float(near[0] / max(near[2], 0.5)) if near else 0.0, float(near[1] / max(near[2], 0.5)) if near else 0.0]
    groups = [np.asarray(x, float) for x in (body, touch, eye, litter, ground, scene, ear, air, skin, light, taste)]
    touched["vec"] = np.concatenate(groups)
    touched["glows"] = [(c["f"], c["r"], c["d"]) for c in (obs.get("sight") or {}).get("cells", []) if c.get("glow")]
    touched["water"] = [(c["f"], c["r"], c["d"]) for c in (obs.get("sight") or {}).get("cells", [])
                        if watery(c["ground"])]
    return groups, touched


GridSenses.second = _second


class GridInterior(ei.Interior):
    """The hidden quantities, from the body's own physiology (the world's energy and water, the skin's warmth) and the
    body's own stomach. Glow (novelty), the belly's growls and the mood are the island's."""

    def __init__(self, seed):
        super().__init__(seed)
        self.v.update(thirst=0.0, chill=0.0, damp=0.0)

    def step(self, t, ev, body, touched):
        v = self.v
        v["stamina"] = float(np.clip(body.get("energy", 100) / 100.0, 0, 1))
        v["thirst"] = float(np.clip(1.0 - body.get("hydration", 100) / 100.0, 0, 1))
        if getattr(self, "mouth", False):
            v["thirst"] = max(v["thirst"], MOUTH_FELT * float(body.get("mouth", 0.0)))
        near = any(b[2] <= 2.0 for b in touched["bodies"])
        target = max(0.6 if near else 0.0, 0.5 * float(np.clip(touched["startling" if "slow" in FELT else "loud"] - 0.6, 0, 1)))
        target *= 1.0 - 0.3 * v.get("mood", 0.0)
        v["tension"] += 0.3 * (target - v["tension"])
        v["glow"] += 0.2 * (self._novelty(touched["vec"]) - v["glow"])
        hurt = max(0.0, body.get("hurt", 0.0) - getattr(self, "hurt_was", 0.0))
        self.hurt_was = body.get("hurt", 0.0)
        v["ache"] = 0.93 * v["ache"] + 0.15 * touched["bump"] + 0.5 * hurt
        heavy = min(1.5, 0.7 + 0.1 * np.log2(1 + touched["held_mass"] / 0.3)) if touched["holding"] else 0.0
        v["weight"] += 0.25 * (heavy - v["weight"])
        v["drift"] = 0.97 * v["drift"] + self.r.normal(0, 0.044)
        if "slow" in FELT:                             # linked to nothing; wanders in the range of hunger, as slowly
            z = v.get("slow_z", 0.0) * (1 - 1 / SLOW_FADE) + self.r.normal(0, np.sqrt(2 / SLOW_FADE))
            v["slow_z"], v["slow"] = z, float(np.clip(0.35 + 0.25 * z, 0, 1))
        v["core"] = v.get("core", touched["skin_felt"]) + (touched["skin_felt"] - v.get("core", touched["skin_felt"])) / CORE_SETTLE
        v["chill"] = float(np.clip((CHILL_FROM - v["core"]) / CHILL_SCALE, 0, 1))
        v["damp"] += 0.05 * (touched["wet"] - v["damp"])
        # (19 Dec 2026) the stomach is the world's now: a fixed size (a meal is refused when it is full), digested in
        # about 1200 ticks, half laid by in a slow reserve. Hunger is the empty stomach, softened by a good reserve.
        # (Before: the body's own stomach here, and from 18 Dec a reserve of a second stomach-full.)
        if "stomach" in body:
            v["stomach"] = float(body.get("stomach", 0.6))
            v["reserve"] = float(body.get("reserve", 0.5))
            v["hunger"] = float(np.clip((1.0 - min(1.0, v["stomach"])) * (1.0 - 0.5 * v["reserve"]), 0, 1))
        else:
            st = v.get("stomach", ei.STOMACH_START) - 1.0 / STOMACH_EMPTIES + float(ev.get("swallowed", 0.0))
            v["stomach"] = float(np.clip(st, 0, STOMACH_RESERVE))
            v["hunger"] = float(np.clip(1.0 - v["stomach"], 0, 1))
        lean = v["glow"] - v["ache"] - 0.5 * v["tension"] - 0.7 * max(0.0, 0.6 - v["stamina"])
        lean -= 0.6 * max(0.0, v["hunger"] - 0.5) + 0.6 * max(0.0, v["thirst"] - 0.5)
        lean += -0.6 * v["chill"] - 0.5 * v["damp"] + 0.3 * touched["sun"] * (1 - touched["wet"])
        b = getattr(self, "lean", None)
        if b is None:
            b = self.lean = dict(n=0, mu=lean, var=0.04)
        b["n"] += 1
        a = max(1.0 / b["n"], 1e-4)
        d = lean - b["mu"]
        b["mu"] += a * d
        b["var"] = (1 - a) * b["var"] + a * d * d
        v["mood"] = v.get("mood", 0.0) + 0.003 * (float(np.tanh(1.5 * d / np.sqrt(b["var"] + 1e-4))) - v.get("mood", 0.0))
        true = np.array([float(v.get(name, 0.0)) for name in FELT])
        return true, true + self.r.normal(0, 0.02, len(true))

    def lips(self, body):
        """(27 Dec 2026) What the mouth tells, as a sense: its moistness (0 dry, 1 wet), and, for the observer, how dry this
        body's own mouth is and how dry the other one, which follows nothing of this body. `mouth_true` is the share of
        the tale that is its own. Every body carries both, so all have the same amount of coming and going."""
        o = self.__dict__.setdefault("other_mouth", dict(dry=0.0, left=0, since=0, was=0.0, gaps=[]))
        r = self.__dict__.setdefault("mouth_r", np.random.default_rng(getattr(self, "mouth_seed", 0)))
        own = float(body.get("mouth", 0.0))
        o["since"] += 1
        if own < o["was"]:                             # it has drunk: one more gap to draw the other's wettings from
            o["gaps"] = (o["gaps"] + [o["since"]])[-200:]
            o["since"] = 0
        o["was"] = own
        o["dry"] = min(1.0, o["dry"] + MOUTH_DRIES)
        o["left"] -= 1
        if o["left"] <= 0:
            gaps = o["gaps"] if len(o["gaps"]) >= 10 else MOUTH_FIRST_GAPS
            o["dry"], o["left"] = 0.0, int(gaps[int(r.integers(len(gaps)))])
        share = float(getattr(self, "mouth_true", 1.0))
        return 1.0 - (share * own + (1.0 - share) * o["dry"]) + float(r.normal(0, 0.02)), own, o["dry"]


# --- the world ---------------------------------------------------------------------------------------------------------
class Field:
    """One body's link to Clawfield."""

    def __init__(self, url, name, session=None, name_known=None):
        self.url, self.name, self.session = url.rstrip("/"), name, session
        self.name_now = name
        if self.session:
            try:
                self.observe()
                self.name_now = name_known or name
                return
            except urllib.error.HTTPError:
                self.session = None
        self.join()

    def join(self):
        self.session = None
        joined = self._call("POST", "/join", {"name": self.name, "profile": "physical"})
        self.session, self.name_now = joined["session"], joined.get("name", self.name)

    def _call(self, method, path, body=None, headers=None, timeout=20):
        h = {"Content-Type": "application/json"}
        if self.session:
            h["X-Session"] = self.session
        h.update(headers or {})
        req = urllib.request.Request(self.url + path, method=method, headers=h,
                                     data=None if body is None else json.dumps(body).encode())
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")

    def observe(self):
        return self._call("GET", "/observe")

    def leave(self):
        """(17 Dec 2026) A dead body is taken away before a new one joins: a dead body kept its place among the
        world's agents, and after 13 deaths the world was full (16 agents) and refused the next body."""
        try:
            self._call("POST", "/leave", {})
        except urllib.error.HTTPError:
            pass

    def act(self, kind, data, quiet=True):
        return self._call("POST", "/input", {"type": kind, "data": data, "quiet": quiet})


def operator(url, token, path, body=None, method="POST"):
    req = urllib.request.Request(url.rstrip("/") + path, method=method,
                                 headers={"Content-Type": "application/json", "X-Operator": token},
                                 data=None if method == "GET" else json.dumps(body or {}).encode())
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"{}")


def clear_the_dead(url, token):
    """(17 Dec 2026) Dead bodies of earlier sessions (before bodies left at death) are taken away."""
    gone = []
    import re
    for line in operator(url, token, "/state", method="GET").get("agents", []):
        m = re.match(r"(\S+) at \(.*health (\d+)", str(line))     # "ELEMER_A-3 at (50,51) south | ... health 0 | "
        if m and m.group(1).startswith("ELEMER_") and int(m.group(2)) == 0:
            operator(url, token, "/admin/kick", {"name": m.group(1)})
            gone.append(m.group(1))
    if gone:
        print(f"{len(gone)} dead bodies of earlier sessions are taken away.", flush=True)


# --- the hand: from (kind, detail) to the world's act, in the body's own frame -----------------------------------------
def toward(T, kinds, rng):
    pick = [t for t in T if t[3] in kinds and (t[3] != "spots" or t[6] > 0)]
    if not pick:
        return REL[int(rng.integers(8))]
    t = min(pick, key=lambda t: t[2])
    return REL[sector(t[0], t[1])]


def aim(kind, touched):
    """(19 Dec 2026) An aimed step: toward (or away from) the nearest of what the eye picks out. None: nothing such is
    seen (the act cannot be done); "here": it is already within reach (nothing to do)."""
    T = touched["T"]
    what = AIMS[kind]
    if what in ("water", "glow"):
        seen = touched.get("water" if what == "water" else "glows") or []
        pick = min(seen, key=lambda w: w[2]) if seen else None
    else:
        test = {"standing": lambda t: t[3] == "thing" and t[2] > 1.5,     # the next landmark: one beside is passed by
                "spots": lambda t: t[6] > 0,
                "body": lambda t: t[3] == "body"}[what]
        seen = [t for t in T if test(t)]
        pick = min(seen, key=lambda t: t[2]) if seen else None
    if pick is None:
        return None
    f, r, d = pick[0], pick[1], pick[2]
    if kind == "Away-body":
        return {"dir": REL[(sector(f, r) + 4) % 8]}
    if what in ("water", "spots") and 1.2 < d <= 1.5:
        # (24 Dec 2026) water or fruit on a diagonal is beside the body, but no hand reaches it: drinking, eating and taking
        # go here, ahead, behind and to the sides. Until now the step answered "here" and the body stopped one step short
        # (4 in 10 of those stops at the water). One step to either side of the line brings it within reach.
        blocked = {(c["f"], c["r"]) for c in touched["cells"] if c.get("thing")}
        ways = [(sector(f, r) + turn) % 8 for turn in (1, -1)]
        step = {0: (1, 0), 1: (1, 1), 2: (0, 1), 3: (-1, 1), 4: (-1, 0), 5: (-1, -1), 6: (0, -1), 7: (1, -1)}
        ways.sort(key=lambda w: step[w] in blocked)
        return {"dir": REL[ways[0]]}
    if d <= 1.5:
        return "here"
    return {"dir": REL[sector(f, r)]}


def data_for(kind, detail, touched, rng):
    T, cells = touched["T"], touched["cells"]
    if kind in AIMS:
        return aim(kind, touched)
    if kind in ("Walk", "Run"):
        if detail < 8:
            return {"dir": REL[detail]}
        if detail == 8:                                        # toward the nearest thing standing (or body)
            return {"dir": toward(T, ("thing", "body"), rng)}
        if detail == 9:                                        # toward the nearest loose thing, or a spotted one
            loose = [t for t in T if t[3] == "loose" or t[6] > 0]
            return {"dir": REL[sector(*min(loose, key=lambda t: t[2])[:2])] if loose else REL[int(rng.integers(8))]}
        ahead = [t for t in T if abs(np.degrees(np.arctan2(t[1], t[0]))) < 60 and t[2] >= 3]   # something far ahead
        return {"dir": REL[sector(*max(ahead, key=lambda t: t[2])[:2])] if ahead else REL[int(rng.integers(8))]}
    if kind == "Take":                                         # the nearest within reach: here first, then the sides
        here = next((c for c in cells if c["f"] == 0 and c["r"] == 0), {})
        if (here.get("loose") or {}).get("n"):
            return {}
        sides = [(c["f"], c["r"]) for c in cells if (c["f"], c["r"]) in SIDES and (c.get("loose") or {}).get("n")]
        sides += [(t[0], t[1]) for t in T if (t[0], t[1]) in SIDES and t[6] > 0]
        if sides:
            return {"dir": SIDES[sides[int(rng.integers(len(sides)))]]}
        return {"dir": "ahead"}
    if kind == "Use":                                          # bare hands (or the tool held) on what stands within reach
        sides = [(c["f"], c["r"]) for c in cells if (c["f"], c["r"]) in SIDES and c.get("thing")]
        if (1, 0) in sides:
            return {"dir": "ahead"}
        return {"dir": SIDES[sides[int(rng.integers(len(sides)))]]} if sides else {"dir": "ahead"}
    if kind == "Talk":
        return {"volume": "talk"}
    return {}


# --- (19 Dec 2026) readers whose relief looks further ahead ---------------------------------------------------------------
GridReaders = None


def make_readers():
    """After ei.setup: SteadyReaders whose relief is the fall in discomfort over a longer horizon (RELIEF_LAGS,
    weighed), so that a step toward water can earn part of the relief of the drink some moments later."""
    global GridReaders
    if GridReaders is not None:
        return GridReaders
    Base = ei.SteadyReaders

    def shifted(w, v, temp):
        """(22 Dec 2026) How much relief shifts the choice: the share of the chances over the hands that it moves (0-1).
        `v_turns` says only whether the favourite changed, but the hand is drawn by chance, not the favourite taken."""
        def chances(e):
            p = np.exp((e - e.max()) / temp)
            return p / p.sum()
        return round(float(0.5 * np.abs(chances(w + v) - chances(w)).sum()), 3)

    class GridReaders(Base):
        def expect(self, x):
            """(20 Dec 2026) As SteadyReaders, and the two teachers' parts kept for the observer (how strongly each
            pulls at a choice). Nothing of this goes back into the mind."""
            xb = np.r_[np.clip(x, -3, 3), 1.0]
            w = self.W @ xb
            if getattr(self, "relief_arm", None):
                self._relief_ready()
                v = ei.RELIEF_WEIGHT * (self.V @ xb)
                if getattr(self, "relief_centred", False):
                    base = self.__dict__.get("v_base")
                    if base is None:
                        base = self.__dict__["v_base"] = v.copy()
                    base += BASE_RATE * (v - base)
                    v = v - base
            else:
                v = np.zeros_like(w)
            self.__dict__["last_parts"] = (w, v)
            off = self.__dict__.get("not_offered")
            if off:                                    # (27 Dec 2026) the tenth kind: nothing to go to, nothing to choose
                e = w + v
                e[off] = -1e9
                return e
            return w + v

        def _chain(self, k, x):
            """(20 Dec 2026) Credit the act before with the fall in discomfort since, and a share of this act's worth."""
            d_now = float(getattr(self, "discomfort", 0.0))
            prev = self.__dict__.get("chain_prev")
            self.__dict__["chain_prev"] = (k, x.copy(), d_now)
            if prev is None:
                self.__dict__["trace"] = None                  # a night, or the first act: nothing before it is credited
                return
            k0, x0, d0 = prev
            r = d0 - d_now
            self.rel_n += 1
            dr = r - self.rel_mu
            self.rel_mu += dr / self.rel_n
            self.rel_m2 += dr * (r - self.rel_mu)
            sd = np.sqrt(self.rel_m2 / max(self.rel_n - 1, 1)) + 1e-9
            z = float(np.clip((r - self.rel_mu) / sd, -2, 3))
            self.relief_pool.append(z)
            if len(self.relief_pool) > 500:
                self.relief_pool.pop(0)
            if self.relief_arm == "shuffled":
                z = float(self.relief_pool[int(self.rng.integers(len(self.relief_pool)))])
            self.relief_signals.append((self.t, k0, round(z, 3)))
            if len(self.relief_signals) > 20000:
                del self.relief_signals[:10000]
            xb0 = np.r_[np.clip(x0, -3, 3), 1.0]
            xb = np.r_[np.clip(x, -3, 3), 1.0]
            target = z + CHAIN_GAMMA * float(self.V[k] @ xb)
            if getattr(self, "relief_trace", False):           # (25 Dec 2026) the acts before share in it, fading
                miss = target - float(self.V[k0] @ xb0)
                e = self.__dict__.get("trace")
                e = np.zeros_like(self.V) if e is None else e * (CHAIN_GAMMA * TRACE)
                e[k0] += xb0 / float(xb0 @ xb0)
                self.__dict__["trace"] = e
                self.V += TRACE_ETA * miss * e
                return
            self.V[k0] += RELIEF_ETA / float(xb0 @ xb0) * (target - float(self.V[k0] @ xb0)) * xb0

        def _intend(self, k, x, s_z, detail=None, retry_of=None):
            if getattr(self, "relief_chain", False):
                recent = self.__dict__.setdefault("recent_x", [])     # (24 Dec 2026) what it had in front of it at its last
                off = self.__dict__.get("not_offered") or []          # choices, for the observer's swap test (audit)
                recent.append((self.t, np.asarray(x, "float32")) + ((tuple(off),) if off else ()))
                if len(recent) > 3000:
                    del recent[:1000]
                parts = self.__dict__.get("last_parts")
                if parts is not None:
                    w, v = parts
                    if off:
                        k_ = k - sum(i < k for i in off)              # among the hands that could be chosen
                        w, v = np.delete(w, off), np.delete(v, off)
                    else:
                        k_ = k
                    self.__dict__["last_pull"] = dict(w_spread=round(float(np.std(w)), 3),
                                                      v_spread=round(float(np.std(v)), 3),
                                                      v_turns=int(np.argmax(w + v) != np.argmax(w)),
                                                      v_for_chosen=round(float(v[k_] - v.mean()), 3),
                                                      shift=shifted(w, v, self.temp))
                request = super(Base, self)._intend(k, x, s_z, detail=detail, retry_of=retry_of)
                if getattr(self, "relief_arm", None):
                    self._relief_ready()
                    self._chain(k, x)
                return request
            parts = self.__dict__.get("last_parts")
            if parts is not None:
                w, v = parts
                self.__dict__["last_pull"] = dict(w_spread=round(float(np.std(w)), 3), v_spread=round(float(np.std(v)), 3),
                                                  v_turns=int(np.argmax(w + v) != np.argmax(w)),
                                                  v_for_chosen=round(float(v[k] - v.mean()), 3))
            request = super(Base, self)._intend(k, x, s_z, detail=detail, retry_of=retry_of)
            if getattr(self, "relief_arm", None):
                self._relief_ready()
                self.relief_pending.append((self.t + max(RELIEF_LAGS), k, x.copy(), float(getattr(self, "discomfort", 0.0)), self.t))
            return request

        def _settle(self, s_z):
            arm = getattr(self, "relief_arm", None)
            self.relief_arm = None                       # the answer part, as in SteadyReaders
            try:
                super()._settle(s_z)
            finally:
                self.relief_arm = arm
            hist = self.__dict__.setdefault("disc_hist", {})
            hist[self.t] = float(getattr(self, "discomfort", 0.0))
            if len(hist) > 2 * max(RELIEF_LAGS) + 50:
                for old in sorted(hist)[: len(hist) - 2 * max(RELIEF_LAGS)]:
                    del hist[old]
            if not arm or not hasattr(self, "V") or getattr(self, "relief_chain", False):
                return
            while self.relief_pending and self.relief_pending[0][0] <= self.t:
                entry = self.relief_pending.pop(0)
                _, k, x, d_before = entry[:4]
                t0 = entry[4] if len(entry) > 4 else self.t - max(RELIEF_LAGS)
                now = hist[self.t]
                r = sum(w * (d_before - hist.get(t0 + lag, now)) for lag, w in zip(RELIEF_LAGS, RELIEF_LAG_WEIGHTS))
                self.rel_n += 1
                dr = r - self.rel_mu
                self.rel_mu += dr / self.rel_n
                self.rel_m2 += dr * (r - self.rel_mu)
                sd = np.sqrt(self.rel_m2 / max(self.rel_n - 1, 1)) + 1e-9
                z = float(np.clip((r - self.rel_mu) / sd, -2, 3))
                self.relief_pool.append(z)
                if len(self.relief_pool) > 500:
                    self.relief_pool.pop(0)
                if arm == "shuffled":
                    z = float(self.relief_pool[int(self.rng.integers(len(self.relief_pool)))])
                self.relief_signals.append((self.t, k, round(z, 3)))
                if len(self.relief_signals) > 20000:
                    del self.relief_signals[:10000]
                xb = np.r_[np.clip(x, -3, 3), 1.0]
                expected = float(self.V[k] @ xb)
                self.V[k] += min(self.lr, 1.0 / float(xb @ xb)) * (z - expected) * xb

    GridReaders.__module__ = "elemer_grid"
    GridReaders.__qualname__ = "GridReaders"
    globals()["GridReaders"] = GridReaders
    return GridReaders


# --- a life in Clawfield -----------------------------------------------------------------------------------------------
class GridLife(ei.Life):
    version = 101

    def __init__(self, day=1200, seed=1, context="felt+senses", name="A", kind=1):
        self.version = {1: 101, 2: 102, 3: 103, 4: 104, 5: 105, 6: 106, 7: 107, 8: 108, 9: 109, 10: 110}[kind]
        day = WORLD_DAY if kind >= 5 else day
        self.kind = kind
        sizes, words, hands, details = ((SIZES, FIRST_WORDS, HANDS, DETAILS) if kind == 1 else
                                        (SIZES2 if kind < 6 else SIZES6, FIRST_WORDS2, HANDS2, DETAILS2))
        self.letters, self.sense_names = (LETTERS, SENSE_NAMES) if kind == 1 else (LETTERS2, SENSE_NAMES2)
        if kind >= 9:                           # (27 Dec 2026) the mouth, the last of the senses
            sizes, words = list(sizes) + [MOUTH_SIZE], list(words) + [MOUTH_WORDS]
            self.letters, self.sense_names = LETTERS2 + MOUTH_LETTER, SENSE_NAMES2 + [MOUTH_SENSE]
        Readers = ei.SteadyReaders if kind == 1 else make_readers()
        self.day, self.t, self.seed = day, 0, seed
        self.rng = np.random.default_rng(seed + 77)
        self.inside = GridInterior(seed)
        self.inside.mouth = kind >= 6           # (24 Dec 2026) a dry mouth
        self.inside.mouth_seed = seed + 4321    # (27 Dec 2026) the mouth as a sense: its noise and its other tale
        self.minds = []
        m = dict(name=name, sleep=round(1 / 3, 4), waking=0.0, phase=0.5, state="awake",
                 col=ei.GroupCollector(sizes, len(FELT), seed=seed),
                 mind=Readers(sizes, len(FELT), learn="answer", threshold=20.0, seed=seed,
                                       max_words=list(words), radius=[3.0 * np.sqrt(n / 3) for n in sizes],
                                       answer_by="sense", details=details, memory=300, hands=list(hands),
                                       doubt_memory=3000, doubt_limit=0.1, adapt=300, adapt_mode="both",
                                       slow_fit=True, context=context, min_occasions=ei.MIN_OCCASIONS),
                 was_read=np.zeros(len(FELT), bool))
        m["mind"].relief_chain = kind >= 3      # (20 Dec 2026) relief learned slowly and passed back along the chain
        m["mind"].relief_trace = kind >= 7      # (25 Dec 2026) and credited to the last few acts
        m["mind"].relief_centred = kind == 4    # (21 Dec 2026) and at a choice, each hand against its own usual
        m["at"] = [m["col"].felt_index(k) for k in range(len(FELT))]
        for p in m["mind"].parts:
            p.soft = True
            p.room, p.recur = ei.ROOM, ei.RECUR
            p.grow_to = ei.GROW * p.max_words
        self.minds.append(m)
        self.acts, self.rows, self.notes = [], [], []
        self.eaten, self.said, self.deaths = [], [], []
        self.session_token = None
        self.last_voice = -10 ** 9

    def discomfort_now(self):
        v = self.inside.v
        if self.kind >= 5:
            return float(sum(max(0.0, float(v.get(k, 0.0))) ** NEED_POWER for k in DISCOMFORT_FROM)
                         + max(0.0, -float(v.get("mood", 0.0))) ** NEED_POWER)
        vals = [float(v.get(k, 0.0)) for k in DISCOMFORT_FROM] + [-float(v.get("mood", 0.0))]
        st = getattr(self, "disc_stats", None)
        if st is None:
            st = self.disc_stats = [[x, 0.01] for x in vals]
        d = 0.0
        for i, x in enumerate(vals):
            mu, var = st[i]
            d += (x - mu) / np.sqrt(var + 1e-4)
            mu += (x - mu) / ei.DISCOMFORT_SETTLE
            st[i] = [mu, var + ((x - mu) ** 2 - var) / ei.DISCOMFORT_SETTLE]
        return float(d)

    def moment(self, obs, senses, last, tick):
        """Sense, feel, read; return the act asked for (kind, detail, data) or None. The act is sent by the caller."""
        body = obs.get("body") or {}
        senses.mood = self.inside.v.get("mood", 0.0)
        groups, touched = senses(obs)
        true, felt = self.inside.step(self.t, last, body, touched)
        self.discomfort = self.discomfort_now()
        belly = self.inside.belly(last)
        groups = groups + [np.asarray(belly, float)]
        lips = self.inside.lips(body) if self.kind >= 9 else None
        if lips:
            groups = groups + [np.asarray(lips[:1], float)]
        nf = len(FELT)
        read = np.zeros(nf, bool)
        by = ["-"] * nf
        request = None
        m = self.minds[0]
        mind = m["mind"]
        mind.discomfort = self.discomfort
        clock = tick if self.kind >= 5 and tick is not None else self.t      # (22 Dec) sleep at the world's night
        st = ei.state_at((clock % self.day) / self.day, m["sleep"], m["waking"], m["phase"])
        if st != "asleep" and m["state"] == "asleep":
            unplaced = sum(getattr(p, "crowded", 0) for p in mind.parts)
            gone, _ = mind.housekeeping(merge_dist=0)
            m["unplaced"] = m.get("unplaced", 0) + unplaced
            m["let_go"] = m.get("let_go", 0) + gone
            m["born"] = m.get("born", 0) + sum(getattr(p, "last_born", 0) for p in mind.parts)
            mind.pressure = 0.0
        if st == "asleep" and m["state"] != "asleep":
            mind.pending.clear()
            mind.s_hist.clear()
            if self.kind >= 5:
                mind.__dict__["chain_prev"] = None
        m["state"] = st
        g, f = m["col"].anonymise(groups, felt)
        if st == "asleep":
            for p in mind.parts:
                p.sleep_moment(mind.with_intention(f))
            mind.t += 1
        else:
            if self.kind >= 10:                    # (27 Dec 2026) a hand that goes toward something is there only while it is in sight
                mind.not_offered = [mind.hands.index(h) for h in AIMS if aim(h, touched) is None]
            request, r = mind.live(g, f)
            for k in range(nf):
                j = m["at"][k]
                read[k] = r[j] >= 0 or r[j + mind.parts[0].nf_in] >= 0
                if read[k]:
                    w = r[j] if r[j] >= 0 else r[j + mind.parts[0].nf_in]
                    by[k] = getattr(self, "letters", LETTERS)[int(np.searchsorted(mind.offsets, w, side="right") - 1)]
            through = Counter()
            for k in range(nf):
                if read[k]:
                    j = m["at"][k]
                    through[int(r[j] if r[j] >= 0 else r[j + mind.parts[0].nf_in])] += 1
            m["through"] = through.most_common(1)[0][0] if through else mind.words_now()[0]
        m["was_read"] = read
        self.rows.append(dict(t=self.t, tick=tick, read=[int(x) for x in read], by="".join(by),
                              states=ei.STATE[m["state"]], mood=round(float(self.inside.v["mood"]), 3),
                              disc=round(self.discomfort, 3 if self.kind >= 5 else 2), felt_true=[round(float(x), 3) for x in true],
                              belly=[round(float(x), 2) for x in belly],
                              **({"mouth": [round(float(x), 3) for x in lips]} if lips else {}),
                              body=[body.get("energy"), body.get("hydration"), body.get("health")],
                              wx=[round(float(touched["light"]), 2), round(float(touched["sun"]), 2),
                                  round(float(touched["rain"]), 2), round(float(touched["snow"]), 2),
                                  round(float(touched["wet"]), 2), round(float(touched["skin_felt"]), 1)],
                              holding=int(touched["holding"]), in_reach=touched["in_reach"],
                              food_near=touched["food_near"], near_fire=touched["near_glow"],
                              bodies=len(touched["bodies"]),
                              **({"water_d": round(min([w[2] for w in touched["water"]] or [EYE_FAR]), 1)}
                                 if "water" in touched else {}),
                              **({"gut": body["gut"]} if "gut" in body else {}),
                              **({"key": key} if (key := getattr(self, "key", None)) else {})))
        self.t += 1
        if request is None:
            return None, touched
        kind, detail = request
        data = data_for(kind, detail, touched, self.rng)
        if data is None or data == "here":         # (19 Dec) an aim with nothing seen, or already within reach
            return (kind, detail, data), touched
        if kind == "Talk":
            data["text"] = SYLLABLES[self.sound_of(m)]
        return (kind, detail, data), touched

    def go_on(self, touched):
        """(25 Dec 2026) Between two choices: the next step of the aimed act the body is on, or None."""
        kind = getattr(self, "aiming", None)
        if kind is None or self.kind < 8 or self.minds[0]["state"] == "asleep":
            self.aiming = None
            return None
        data = data_for(kind, 0, touched, self.rng)
        if not isinstance(data, dict):             # it is there, or sees it no more
            self.aiming = None
            return None
        return data

    def settle(self, request, touched, ok, energy_before, energy_after):
        """What the act came to: the mind is told whether it worked; the body what it swallowed."""
        kind, detail, data = request
        data = data if isinstance(data, dict) else {"aim": data or "nothing seen"}
        m = self.minds[0]
        m["mind"].outcome(bool(ok))
        self.aiming = kind if ok and kind in AIMS and self.kind >= 8 else None      # (25 Dec) any choice ends the last aim
        swallowed = 0.0
        if kind == "Eat" and ok and energy_after is not None:
            swallowed = float(energy_after)                     # (18 Dec) worth, by taste: apple 0.36, seed 0.04
            self.eaten.append((self.t, round(swallowed, 3)))
        if kind == "Talk":
            self.said.append((self.t, data.get("text"), int(m.get("through", -1))))
        self.acts.append(dict(t=self.t - 1, kind=kind, detail=detail, dir=data.get("dir"), refused=not ok,
                              who=m["name"], holding_before=int(touched["holding"]), in_reach=touched["in_reach"],
                              food_near=touched["food_near"],
                              **({"key": key} if (key := getattr(self, "key", None)) else {}),
                              **({"aim": data["aim"]} if "aim" in data else {}),
                              **({"pull": m["mind"].__dict__.pop("last_pull")} if "last_pull" in m["mind"].__dict__ else {}),
                              **({"swallowed": round(swallowed, 3)} if kind == "Eat" else {}),
                              **({"text": data.get("text")} if kind == "Talk" else {})))
        return {"kind": kind, "done": bool(ok), "refused": not ok, "swallowed": swallowed}


# a life saved by this script (run as __main__) must load from any other script that imports it, and the reverse
for _cls in (GridSenses, GridInterior, GridLife):
    _cls.__module__ = "elemer_grid"
sys.modules.setdefault("elemer_grid", sys.modules[__name__])


# --- the observer's report ---------------------------------------------------------------------------------------------
def acting(life, A, R):
    if not A:
        return None
    kh = FELT.index("hunger")
    hunger = {r["t"]: r["felt_true"][kh] for r in R}
    kinds = Counter(a["kind"] for a in A)

    def share(rows):
        return (round(sum(a["kind"] == "Eat" for a in rows) / len(rows), 3), len(rows)) if rows else (None, 0)
    # eating needs something in the hand: the measure is taken with something held, hungry against fed
    # (18 Dec 2026) Eat takes an apple within reach too: the base is "food within reach" (held, lying, hanging)
    near = lambda a: a.get("food_near", a["holding_before"])
    hungry = [a for a in A if a["t"] in hunger and hunger[a["t"]] > 0.6 and near(a)]
    fed = [a for a in A if a["t"] in hunger and hunger[a["t"]] < 0.4 and near(a)]
    (h, nh), (f, nfed) = share(hungry), share(fed)
    out = {"base": "food within reach",
           "teacher": {"on": "answer + relief", "shuffled": "answer + relief at random", None: "answer"}
           .get(getattr(life.minds[0]["mind"], "relief_arm", None), "answer"),
           "kinds": {k: round(v / len(A), 3) for k, v in sorted(kinds.items())},
           "refused": {k: round(float(np.mean([a["refused"] for a in A if a["kind"] == k])), 3) for k in sorted(kinds)},
           "eat_when_hungry_near": h, "n_hungry_near": nh, "eat_when_fed_near": f, "n_fed_near": nfed,
           "eat_ratio": round(h / f, 2) if h is not None and f else None}
    mind = life.minds[0]["mind"]
    sig = getattr(mind, "relief_signals", None)
    if sig:
        t0 = A[0]["t"]
        by = {}
        for t, k, z in sig:
            if t >= t0:
                by.setdefault(mind.hands[k], []).append(z)
        out["relief_after"] = {k: round(float(np.mean(v)), 3) for k, v in sorted(by.items())}
    return out


PRESSING = {"hunger": 0.6, "thirst": 0.6, "chill": 0.5, "damp": 0.5}
WELLBEING_MARK = {"free_at_least": 0.5, "health_at_least": 60, "any_one_need_at_most": 0.3}


def wellbeing(R):
    """(18 Dec 2026) How the body lives, absolutely (its mood is measured against its own usual and hides lasting
    misery): the share of moments each need presses, the share free of all of them, health. The mark, set before
    any run: free at least half the time, health at least 60 on average, no one need pressing over 30% of the time."""
    F = np.array([r["felt_true"] for r in R])
    H = np.array([r["body"][2] if r["body"][2] is not None else np.nan for r in R], float)
    on = {k: F[:, FELT.index(k)] > v for k, v in PRESSING.items()}
    anyp = np.any(np.array(list(on.values())), axis=0)
    out = {k: round(float(v.mean()), 3) for k, v in on.items()}
    out["by_a_fire"] = round(float(np.mean([r.get("near_fire", 0) for r in R])), 4)
    out.update(free=round(float(1 - anyp.mean()), 3), health_mean=round(float(np.nanmean(H)), 1),
               health_under_30=round(float(np.nanmean(H < 30)), 3))
    out["meets_mark"] = bool(out["free"] >= WELLBEING_MARK["free_at_least"]
                             and out["health_mean"] >= WELLBEING_MARK["health_at_least"]
                             and max(out[k] for k in PRESSING) <= WELLBEING_MARK["any_one_need_at_most"])
    return out


def places(life, t0):
    """Where the body went (the observer's key, every 100 moments): cells visited, how far it ranged, and the share
    of its walks and runs refused (a body stuck in a nook is refused most of them)."""
    W = [(x, y) for t, x, y in getattr(life, "where", []) if t >= t0]
    if not W:
        return None
    P = np.array(W, float)
    A = [a for a in life.acts if a["t"] >= t0 and a["kind"] in ("Walk", "Run")]
    return {"cells_visited": len(set(W)), "range": round(float(np.sqrt(((P - P.mean(0)) ** 2).sum(1)).max()), 1),
            "moves_refused": round(float(np.mean([a["refused"] for a in A])), 3) if A else None,
            "last_at": list(W[-1])}


def returns(life, A, R):
    """(19 Dec 2026, written before grid_life9 ran) Does the body come back to what lasts? Set before the run:
      thirst_to_water: each time thirst rises past 0.5, the moments until the next drink (median; share within 600).
      aim_water: the share of intentions that step toward water, when thirsty (> 0.5) and when not (< 0.2); and
        the same for food (toward spots) by hunger. A body that aims when it needs is the phenomenon looked for;
        relief arm A against B (shuffled) and C (none) is the test.
      home: per world day (1200 moments) the 5x5 blocks stood in; how many of one day's blocks are the day before's
        (overlap), and the day's range.
      drink_places: the 5x5 block of each drink (the observer's key); the share of drinks at a block drunk at before
        in this session.
    Nothing of this is told to the body."""
    if not R:
        return None
    t0 = R[0]["t"]
    kt, kh = FELT.index("thirst"), FELT.index("hunger")
    th = np.array([r["felt_true"][kt] for r in R])
    hu = np.array([r["felt_true"][kh] for r in R])
    drinks = sorted(a["t"] for a in A if a["kind"] == "Drink" and not a["refused"])
    waits = []
    i = 1
    while i < len(th):
        if th[i] > 0.5 >= th[i - 1]:
            t = t0 + i
            nxt = next((d for d in drinks if d >= t), None)
            waits.append(nxt - t if nxt is not None else None)
        i += 1
    got = [w for w in waits if w is not None]
    out = {"thirsty_episodes": len(waits),
           "thirst_to_water_median": float(np.median(got)) if got else None,
           "reached_within_600": round(float(np.mean([w is not None and w <= 600 for w in waits])), 3) if waits else None}
    need = {a["t"]: a["kind"] for a in A}

    def share(kind, level, cond):
        ts = [t for t in need if cond(level[t - t0]) and 0 <= t - t0 < len(level)]
        return round(float(np.mean([need[t] == kind for t in ts])), 4) if ts else None
    out["aim_water"] = {"thirsty": share("Toward-water", th, lambda v: v > 0.5),
                        "not_thirsty": share("Toward-water", th, lambda v: v < 0.2)}
    out["aim_food"] = {"hungry": share("Toward-spots", hu, lambda v: v > 0.5),
                       "not_hungry": share("Toward-spots", hu, lambda v: v < 0.2)}
    aimed = [a for a in A if a["kind"] in AIMS]
    if aimed:
        out["aimed"] = {k: dict(n=len(mine), stepped=round(float(np.mean([not a["refused"] for a in mine])), 3),
                                unseen=round(float(np.mean([a.get("aim") == "nothing seen" for a in mine])), 3),
                                within_reach=round(float(np.mean([a.get("aim") == "here" for a in mine])), 3))
                        for k in AIMS for mine in [[a for a in aimed if a["kind"] == k]] if mine}
    # (20 Dec 2026, set before grid_life10) the same comparisons where the body stands at the same distance from water:
    # stepping toward water when water is seen 2-8 cells away; drinking when it is within reach.
    wd = np.array([r.get("water_d", np.nan) for r in R], float)
    if np.isfinite(wd).any():
        def share_at(kind, lo_d, hi_d, level, cond):
            ts = [t for t in need if 0 <= t - t0 < len(level) and lo_d <= wd[t - t0] <= hi_d and cond(level[t - t0])]
            return (round(float(np.mean([need[t] == kind for t in ts])), 4), len(ts)) if len(ts) >= 20 else (None, len(ts))
        out["same_distance"] = {
            "toward_water_seen_2_8": {"thirsty": share_at("Toward-water", 2, 8, th, lambda v: v > 0.5),
                                      "not_thirsty": share_at("Toward-water", 2, 8, th, lambda v: v < 0.2)},
            "drink_within_reach": {"thirsty": share_at("Drink", 0, 1.5, th, lambda v: v > 0.5),
                                   "not_thirsty": share_at("Drink", 0, 1.5, th, lambda v: v < 0.2)}}
        # (21 Dec 2026, set before grid_life11) arriving at water after 60 or more moments away: does the body drink
        # within 40 moments, when thirsty (> 0.5) and when not (< 0.2)? Not confounded by the drink itself.
        drank = np.zeros(len(R), bool)
        for a in A:
            if a["kind"] == "Drink" and not a["refused"] and 0 <= a["t"] - t0 < len(R):
                drank[a["t"] - t0] = True
        arr, away = [], 0
        for i in range(len(R)):
            if wd[i] <= 1.5:
                if away >= 60:
                    arr.append((th[i], bool(drank[i:i + 40].any())))
                away = 0
            else:
                away += 1
        hi = [d for v, d in arr if v > 0.5]
        lo = [d for v, d in arr if v < 0.2]
        out["drink_on_arrival"] = {"thirsty": (round(float(np.mean(hi)), 3) if hi else None, len(hi)),
                                   "not_thirsty": (round(float(np.mean(lo)), 3) if lo else None, len(lo))}
    pulls = [a["pull"] for a in A if "pull" in a]
    if pulls:
        out["pull"] = {"answer_spread": round(float(np.mean([p["w_spread"] for p in pulls])), 3),
                       "relief_spread": round(float(np.mean([p["v_spread"] for p in pulls])), 3),
                       "relief_turns_choice": round(float(np.mean([p["v_turns"] for p in pulls])), 3)}
    W = [(t, x, y) for t, x, y in getattr(life, "where", []) if t >= t0]
    if W:
        days = {}
        for t, x, y in W:
            days.setdefault((t - t0) // life.day, []).append((x, y))
        overlap, ranges = [], []
        for d in sorted(days):
            here = {(x // 5, y // 5) for x, y in days[d]}
            if d - 1 in days:
                before = {(x // 5, y // 5) for x, y in days[d - 1]}
                overlap.append(len(here & before) / len(here))
            P = np.array(days[d], float)
            ranges.append(float(np.sqrt(((P - P.mean(0)) ** 2).sum(1).mean())))
        out["home"] = {"days": len(days), "overlap_with_day_before": round(float(np.mean(overlap)), 3) if overlap else None,
                       "range_per_day": round(float(np.mean(ranges)), 1)}
        Wt = np.array([w[0] for w in W])
        seen, again = set(), 0
        for d in drinks:
            j = int(np.argmin(np.abs(Wt - d)))
            if abs(Wt[j] - d) > 25:
                continue
            blk = (W[j][1] // 5, W[j][2] // 5)
            again += blk in seen
            seen.add(blk)
        out["drink_places"] = {"blocks": len(seen), "drinks_placed": again + len(seen),
                               "at_a_block_before": round(again / max(again + len(seen), 1), 3)}
    if getattr(life, "kind", 1) >= 5:              # (22 Dec 2026) withdrawn: they compared rain with dry weather
        for k in ("same_distance", "drink_on_arrival", "drink_places"):
            out.pop(k, None)
    return out


def swap(life, F, t0, key):
    """(24 Dec 2026) The same moments, one feeling changed: at the choices still remembered (the last 2000-3000), only the felt
    need is set to its own low (10th percentile) and its own high (90th); the chance of the act, by the mind as it is now.
    A log shows what goes together (a body is thirsty when it arrives at water after a while); this shows what the
    feeling itself does. The slow control, linked to nothing, gives the size of what means nothing. The other senses
    stay as they were (a growling belly too), so it is a probe of the mind and not of a moment that could be."""
    minds = life.minds[0]
    m, at = minds["mind"], minds["at"]
    rec = [r for r in getattr(m, "recent_x", []) if 0 <= r[0] - t0 < len(F) and key.get(r[0])]
    if len(rec) < 200:
        return None
    off = np.zeros((len(rec), len(m.hands)), bool)             # (27 Dec 2026) the hands that could not be chosen then
    for i, r in enumerate(rec):
        off[i, list(r[2]) if len(r) > 2 else []] = True
    rec = [r[:2] for r in rec]
    X = np.c_[np.clip(np.array([x for _, x in rec], float), -3, 3), np.ones(len(rec))]
    f = F[[t - t0 for t, _ in rec]]
    K = np.array([(list(key[t]) + [1])[:5] for t, _ in rec], float)
    E = m.W + (ei.RELIEF_WEIGHT * m.V if getattr(m, "relief_arm", None) and hasattr(m, "V") else 0.0)
    lips = X.shape[1] - 2 if getattr(life, "kind", 1) >= 9 else None      # the mouth is the last of the senses, before the bias
    places = {"Eat": (K[:, 0] > 0) & (K[:, 1] > 0), "Drink": (K[:, 2] > 0) & (K[:, 4] > 0),
              "Toward-water": (K[:, 2] == 0) & (K[:, 3] >= 0), "Toward-spots": K[:, 0] == 0}
    out = {}
    for hand, need in (("Eat", "hunger"), ("Drink", "thirst"), ("Toward-water", "thirst"), ("Toward-spots", "hunger")):
        sel = places[hand]
        if sel.sum() < 30:
            out[hand] = None
            continue
        row = {"n": int(sel.sum())}
        for name in (need, "slow", "drift") + (("thirst_and_mouth",) if lips and need == "thirst" else ()):
            # (27 Dec 2026) "thirst_and_mouth": a sense that tells of thirst can lead an act in its place, so with a mouth the
            # need is also changed together with it: the mouth moves by as much as it does with thirst in this body's
            # own life (all of it if it is its own mouth, nothing if it tells another tale)
            both, name = name == "thirst_and_mouth", "thirst" if name == "thirst_and_mouth" else name
            c, y = at[FELT.index(name)], X[sel].copy()
            goes_with = float(np.polyfit(X[:, c], X[:, lips], 1)[0]) if both else 0.0
            chance = []
            for q in (10, 90):
                to = np.percentile(X[:, c], q if np.corrcoef(X[:, c], f[:, FELT.index(name)])[0, 1] > 0 else 100 - q)
                if both:
                    y[:, lips] = X[sel, lips] + goes_with * (to - X[sel, c])
                y[:, c] = to
                e = np.where(off[sel], -1e9, y @ E.T)
                p = np.exp((e - e.max(1, keepdims=True)) / m.temp)
                chance.append(round(float((p / p.sum(1, keepdims=True))[:, m.hands.index(hand)].mean()), 4))
            row["thirst_and_mouth" if both else name] = chance
            if both:
                up = np.sign(np.corrcoef(X[:, c], f[:, FELT.index(name)])[0, 1])
                width = up * (np.percentile(X[:, c], 90) - np.percentile(X[:, c], 10))
                row["mouth_goes_with_thirst"] = round(float(np.corrcoef(X[:, c], X[:, lips])[0, 1] ** 2), 3)
                for teacher, M in (("answer_says_with_mouth", m.W), ("relief_says_with_mouth", getattr(m, "V", None))):
                    if M is not None:
                        says = width * (M[:, c] + goes_with * M[:, lips])
                        row[teacher] = round(float((says - says.mean())[m.hands.index(hand)]), 3)
                continue
            if name == need and getattr(m, "relief_arm", None) and hasattr(m, "V"):
                # (25 Dec 2026) what the relief teacher alone says: how much more this act is worth when the need is high,
                # against the other acts (in the units of its own worths; the answer teacher's are about 1)
                up = np.sign(np.corrcoef(X[:, c], f[:, FELT.index(name)])[0, 1])
                width = np.percentile(X[:, c], 90) - np.percentile(X[:, c], 10)
                says = up * width * (m.V[:, c] - m.V[:, c].mean())
                row["relief_says"] = round(float(says[m.hands.index(hand)]), 3)
                # is it this act, or just moving? what it says of the other ways to move, for comparison
                row["relief_says_of"] = {h: round(float(says[m.hands.index(h)]), 3) for h in
                                         ("Walk", "Run", "Toward-standing", "Toward-spots", "Toward-water") if h != hand}
        out[hand] = row
    return out


def audit(life, A, R):
    """(22 Dec 2026, set before grid_life12) Measures that rest on the world's own key (what is truly within reach), not on
    the driver's eye or on "something lies here", and that keep rain and dry weather apart.
      eat: with food within reach and room for it, the share of choices that are Eat, by hunger
      drink: with water within reach, the share that are Drink, by thirst, in and just after rain (50 moments) and dry
      relief_by_need: how much discomfort falls from a meal (a drink) to the next act, by hunger (thirst)
      longest_need: the longest unbroken stretch each need pressed (moments; a world day is 600)
      relief_shift: how much of the choice relief moves (0-1); by how often it changes the favourite, see "pull"
      slow_control: reading a slow state that is linked to nothing, when high and when not (hunger's own test beside it)
      ground_kept: the share of a day's 5x5 blocks also stood in 1, 2, 4 and 8 days before (a home levels off; mere
        wandering keeps falling)
      asleep_in_the_dark: the share of sleep at light under 0.2"""
    t0, n = R[0]["t"], len(R)
    F = np.array([r["felt_true"] for r in R])
    hu, th = F[:, FELT.index("hunger")], F[:, FELT.index("thirst")]
    rain = np.array([r["wx"][2] > 0 for r in R])
    c = np.cumsum(np.r_[0, rain])
    wet = np.array([c[i + 1] - c[max(0, i - 50)] > 0 for i in range(n)])
    disc = np.array([r["disc"] for r in R])
    bands = ((0, .2), (.2, .4), (.4, .6), (.6, 1.01))
    label = lambda b: f"{b[0]:.1f}-{min(b[1], 1):.1f}"
    C = [(a["t"] - t0, a) for a in A if 0 <= a["t"] - t0 < n and a.get("key")]

    def by(level, kind, cond):
        out = {}
        for b in bands:
            sel = [a["kind"] == kind for i, a in C if b[0] <= level[i] < b[1] and cond(i, a)]
            out[label(b)] = [round(float(np.mean(sel)), 4) if len(sel) >= 20 else None, len(sel)]
        return out

    def relief(level, kind):
        out = {}
        for b in bands:
            sel = [disc[i] - disc[j] for (i, a), (j, _) in zip(C[:-1], C[1:])
                   if a["kind"] == kind and not a["refused"] and b[0] <= level[i] < b[1] and j - i < 50]
            out[label(b)] = [round(float(np.mean(sel)), 4) if len(sel) >= 5 else None, len(sel)]
        return out

    def longest(on):
        best = run = 0
        for x in on:
            run = run + 1 if x else 0
            best = max(best, run)
        return best
    out = {"eat": by(hu, "Eat", lambda i, a: a["key"][0] and a["key"][1]),
           "drink_rain": by(th, "Drink", lambda i, a: a["key"][2] and wet[i]),
           "drink_dry": by(th, "Drink", lambda i, a: a["key"][2] and not wet[i]),
           "drink_no_water_rain": by(th, "Drink", lambda i, a: not a["key"][2] and wet[i]),
           "relief_by_need": {"Eat": relief(hu, "Eat"), "Drink": relief(th, "Drink")},
           # (24 Dec 2026) with water within 8 cells but not within reach: the share that are steps toward water
           "toward_water": by(th, "Toward-water", lambda i, a: not a["key"][2] and a["key"][3] >= 0),
           "drink_any": by(th, "Drink", lambda i, a: a["key"][2] and a["key"][4]),
           "swap": swap(life, F, t0, {a["t"]: a["key"] for _, a in C}),
           "longest_need": {k: longest(F[:, FELT.index(k)] > v) for k, v in PRESSING.items()}}
    sh = [a["pull"]["shift"] for a in A if "shift" in (a.get("pull") or {})]
    out["relief_shift"] = round(float(np.mean(sh)), 3) if sh else None
    # (27 Dec 2026) is the need known? The share of waking moments it is read, by how high it is (hunger and thirst hardly ever
    # reach 0.6 now, so "read_when_active" had nothing to count), with the slow control beside them
    up_ = np.array([r["states"] != "s" for r in R])
    out["known"] = {}
    for name in ("hunger", "thirst", "slow"):
        if name in FELT:
            k = FELT.index(name)
            rd = np.array([r["read"][k] for r in R], float)
            row = {}
            for lo, hi in ((0, .1), (.1, .2), (.2, .3), (.3, 1.01)):
                sel = up_ & (F[:, k] >= lo) & (F[:, k] < hi)
                row[f"{lo:.1f}-{min(hi, 1):.1f}"] = [round(float(rd[sel].mean()), 3) if sel.sum() >= 50 else None, int(sel.sum())]
            out["known"][name] = row
    if getattr(life, "kind", 1) >= 9:
        out["mouth_tells_its_own"] = float(getattr(life.inside, "mouth_true", 1.0))
    if "slow" in FELT:
        k = FELT.index("slow")
        s, rd = F[:, k], np.array([r["read"][k] for r in R])
        awake = np.array([r["states"] != "s" for r in R])
        hi, lo = (s > 0.6) & awake, (s <= 0.6) & awake
        out["slow_control"] = {"read_when_high": round(float(rd[hi].mean()), 3) if hi.any() else None, "n_high": int(hi.sum()),
                               "read_when_not": round(float(rd[lo].mean()), 3) if lo.any() else None}
    dark = [r["wx"][0] < 0.2 for r in R if r["states"] == "s"]
    out["asleep_in_the_dark"] = round(float(np.mean(dark)), 3) if dark else None
    days = {}
    for t, x, y in getattr(life, "where", []):
        if t >= t0:
            days.setdefault((t - t0) // WORLD_DAY, set()).add((x // 5, y // 5))
    out["ground_kept"] = {}
    for lag in (1, 2, 4, 8):
        v = [len(days[d] & days[d - lag]) / len(days[d]) for d in days if d - lag in days]
        out["ground_kept"][str(lag)] = round(float(np.mean(v)), 3) if v else None
    return out


def report(life, a0=0, m0=0, seconds=None):
    A, R = life.acts[a0:], life.rows[m0:]
    if not R:
        return {"moments": 0}
    F = np.array([r["felt_true"] for r in R])
    RD = np.array([r["read"] for r in R])
    awake = np.array([r["states"] != "s" for r in R])
    reading = {}
    for k, name in enumerate(FELT[:-1]):
        on = np.array([ACTIVE[name](v) for v in F[:, k]]) & awake
        quiet = ~np.array([ACTIVE[name](v) for v in F[:, k]]) & awake
        reading[name] = dict(active=int(on.sum()), read_when_active=round(float(RD[on, k].mean()), 3) if on.any() else None,
                             read_when_quiet=round(float(RD[quiet, k].mean()), 3) if quiet.any() else None)
    by = {}
    for k, name in enumerate(FELT):
        letters = [r["by"][k] for r in R if r["by"][k] != "-"]
        if letters:
            names_, letters_ = getattr(life, "sense_names", SENSE_NAMES), getattr(life, "letters", LETTERS)
            by[name] = {names_[letters_.index(c)]: round(letters.count(c) / len(letters), 2)
                        for c, _ in Counter(letters).most_common(3)}
    B = np.array([[x if x is not None else np.nan for x in r["body"]] for r in R], float)
    W = np.array([r["wx"] for r in R], float)
    eats = [a for a in A if a["kind"] == "Eat"]
    mind = life.minds[0]
    return {
        "moments": len(R), "world_ticks": R[-1]["tick"] - R[0]["tick"] + 1, "intentions": len(A),
        "moments_per_second": round(len(R) / seconds, 1) if seconds else None,
        "reading": reading, "read_by": by,
        "drift_read_make_believe": ei.make_believe(F[awake], RD[awake]),
        "acting": acting(life, A, R),
        "eating": {"tries": len(eats), "eaten": sum(not a["refused"] for a in eats),
                   "per_1000_moments": round(1000 * sum(not a["refused"] for a in eats) / len(R), 2),
                   "hunger_mean": round(float(F[:, FELT.index("hunger")].mean()), 3)},
        "drinking": {"tries": sum(a["kind"] == "Drink" for a in A),
                     "drunk": sum(a["kind"] == "Drink" and not a["refused"] for a in A),
                     "thirst_mean": round(float(F[:, FELT.index("thirst")].mean()), 3)},
        "body": {"energy_mean": round(float(np.nanmean(B[:, 0])), 1), "hydration_mean": round(float(np.nanmean(B[:, 1])), 1),
                 "health_mean": round(float(np.nanmean(B[:, 2])), 1), "health_min": round(float(np.nanmin(B[:, 2])), 1),
                 "deaths": [d for d in life.deaths if d[0] >= R[0]["t"]]},
        "weather": {"dark": round(float((W[:, 0] < 0.2).mean()), 3), "raining": round(float((W[:, 2] > 0).mean()), 3),
                    "snowing": round(float((W[:, 3] > 0).mean()), 3), "wet_mean": round(float(W[:, 4].mean()), 3),
                    "felt_range": [round(float(np.percentile(W[:, 5], 5)), 1), round(float(np.percentile(W[:, 5], 95)), 1)],
                    "chill_mean": round(float(F[:, FELT.index("chill")].mean()), 3),
                    "damp_mean": round(float(F[:, FELT.index("damp")].mean()), 3)},
        "company": {"others_seen": round(float(np.mean([r["bodies"] > 0 for r in R])), 3),
                    "talked": sum(a["kind"] == "Talk" for a in A)},
        "mood": {"mean": round(float(np.mean([r["mood"] for r in R])), 3)},
        "places": places(life, R[0]["t"]),
        "wellbeing": wellbeing(R),
        "words_alive": int(mind["mind"].alive().sum()),
        "returns": returns(life, A, R),
        **({"audit": audit(life, A, R)} if getattr(life, "kind", 1) >= 5 else {}),
        "vocabulary_sizes": {getattr(life, "sense_names", SENSE_NAMES)[i]: int(p.max_words) for i, p in enumerate(mind["mind"].parts)},
        "words_let_go": int(mind.get("let_go", 0)), "moments_unnamed": int(mind.get("unplaced", 0)),
    }


# (22 Dec 2026) which teachers a body has. Two bodies to an arm from grid_life12 on: with one, what is one body's own way
# cannot be told from what its teacher does.
ARMS = {"A": "on", "B": "shuffled", "C": None, "D": "on", "E": "shuffled", "F": None}


def teachers(text):
    """(23 Dec 2026) Which teacher each new body has, e.g. "A=answer,B=relief,C=random"; ARMS where nothing is said. So a
    second series can hand the teachers round, and a result cannot hang on a body's letter (its seed, its turn)."""
    kinds = {"relief": "on", "random": "shuffled", "answer": None}
    return {**ARMS, **{n: kinds[k] for n, k in (p.split("=") for p in text.split(",") if p)}}


def mouths(text):
    """(27 Dec 2026) How far each new body's mouth tells of its own thirst, e.g. "A=1,B=0,C=0.6"; 1 where nothing is said."""
    return {n: min(1.0, max(0.0, float(v))) for n, v in (p.split("=") for p in text.split(",") if p)}


# --- living ------------------------------------------------------------------------------------------------------------
def hand_over(life, teacher):
    """(26 Dec 2026) A living body gets another teacher of its acts. Nothing it has learned is touched, from either teacher:
    only what is credited from now on. The credit under way is dropped, as at the start of a night."""
    mind = life.minds[0]["mind"]
    if getattr(mind, "relief_arm", None) == teacher:
        return False
    say = {"on": "relief", "shuffled": "relief at random", None: "no relief"}
    life.notes.append((life.t, f"its teacher changes from {say[mind.relief_arm]} to {say[teacher]}"))
    print(f"{life.minds[0]['name']}: from {say[mind.relief_arm]} to {say[teacher]}, at moment {life.t}", flush=True)
    mind.relief_arm = teacher
    mind.__dict__["chain_prev"] = mind.__dict__["trace"] = None
    return True


def new_bodies(names, out, a):
    third = round(1 / len(names), 4) if a.kind < 5 else round(1 / 3, 4)
    for i, name in enumerate(names):
        life = GridLife(a.day, seed=a.mind_seed + 1000 * i, context=a.context, name=name, kind=a.kind)
        m = life.minds[0]
        m["sleep"], m["waking"], m["phase"] = third, 0.0, (0.5 + i * third) % 1.0 if a.kind < 5 else NIGHT_FROM / WORLD_DAY
        m["mind"].relief_arm = teachers(a.teachers).get(name)
        life.notes.append((0, "its acts learn from the world's answer"
                              + {"on": " and from relief", "shuffled": " and from relief credited at random"}
                              .get(m["mind"].relief_arm, " only")))
        if a.kind >= 9:
            life.inside.mouth_true = mouths(a.mouths).get(name, 1.0)
            life.notes.append((0, f"its mouth tells of its own thirst: {life.inside.mouth_true:g} of the tale is its own"))
        life.notes.append((0, f"a new life in Clawfield, beside {', '.join(n for n in names if n != name)}"))
        (out / name).mkdir(parents=True, exist_ok=True)
        (out / name / "life.pkl").write_bytes(pickle.dumps(life))
    print(f"{len(names)} new lives begin in Clawfield, each in a body of its own: " + ", ".join(names) + ".", flush=True)


def finish(b, seconds):
    life, out, ses = b["life"], b["home"], b["ses"]
    life.session_token, life.world_name = b["field"].session, b["field"].name_now
    (out / "life.pkl").write_bytes(pickle.dumps(life))
    (ses / "where.jsonl").write_text("\n".join(json.dumps(w) for w in life.where if w[0] >= b["t0"]))
    (ses / "acts.jsonl").write_text("\n".join(json.dumps(x) for x in life.acts[b["a0"]:]))
    (ses / "moments.jsonl").write_text("\n".join(json.dumps(x) for x in life.rows[b["m0"]:]))
    rep = report(life, b["a0"], b["m0"], seconds)
    (ses / "session_report.json").write_text(json.dumps(rep, indent=1))
    with (out / "all_acts.jsonl").open("a") as fa:
        fa.writelines(json.dumps(x) + "\n" for x in life.acts[b["a0"]:])
    with (out / "all_moments.jsonl").open("a") as fr:
        fr.writelines(json.dumps(x) + "\n" for x in life.rows[b["m0"]:])
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endolexis", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:4780")
    ap.add_argument("--operator", required=True, help="the world's operator token (it is stepped from here)")
    ap.add_argument("--moments", type=int, default=0, help="how many moments to live (0: until --minutes)")
    ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--day", type=int, default=1200, help="moments in a mind's own day (it sleeps a third of it)")
    ap.add_argument("--context", default="felt+senses")
    ap.add_argument("--out", default=str(HERE / "grid_life1"))
    ap.add_argument("--session", default=None)
    ap.add_argument("--bodies", default="A,B,C")
    ap.add_argument("--teachers", default="", help="A=relief,B=random,C=answer,... (only for new lives)")
    ap.add_argument("--hand-over", action="store_true", help="give living bodies the teachers named in --teachers")
    ap.add_argument("--mouths", default="", help="A=1,B=0,C=0.6,...: how far the mouth, as a sense, tells of the body's own "
                    "thirst (kind 9; only for new lives; 1 where nothing is said)")
    ap.add_argument("--mind-seed", type=int, default=1, help="the seed new minds are born from (only for new lives)")
    ap.add_argument("--kind", type=int, default=1, help="1: the first kind of life; 2 (19 Dec 2026): an eye for "
                    "what lasts, aimed hands, relief over a longer horizon; 3 (20 Dec 2026): as 2, relief learned slowly and passed "
                    "back along the chain of acts; 4 (21 Dec 2026): as 3, each hand's relief against its own usual at a choice; "
                    "5 (22 Dec 2026): as 3, after the audit (needs squared, sleep at night, a slow control); "
                    "6 (24 Dec 2026): as 5, and a dry mouth, hands that feel water and fruit in reach, an eye for nearness; "
                    "7 (25 Dec 2026): as 6, and relief credited to the last few acts; "
                    "8 (25 Dec 2026): as 7, and an aimed act goes on until it is there or another is chosen; "
                    "9 (27 Dec 2026): as 8, and the mouth is a sense too (see --mouths) "
                    "(only for new lives)")
    ap.add_argument("--world-save", default=None, help="where the world is saved with the lives (a snapshot)")
    a = ap.parse_args()
    ei.setup(a.endolexis)
    make_readers()
    use_kind(a.kind)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ses = Path(a.session) if a.session else out / "sessions" / time.strftime("%F_%H%M")
    ses.mkdir(parents=True, exist_ok=True)
    names = [n for n in a.bodies.split(",") if n]
    if not all((out / n / "life.pkl").exists() for n in names):
        new_bodies(names, out, a)
    clear_the_dead(a.url, a.operator)
    bodies = []
    for name in names:
        life = pickle.loads((out / name / "life.pkl").read_bytes())
        if a.hand_over:
            hand_over(life, teachers(a.teachers).get(name))
        field = Field(a.url, f"ELEMER_{name}", getattr(life, "session_token", None), getattr(life, "world_name", None))
        life.session_token, life.world_name = field.session, field.name_now
        if not hasattr(life, "where"):
            life.where = []
        bses = ses / name
        bses.mkdir(parents=True, exist_ok=True)
        bodies.append(dict(name=name, life=life, home=out / name, ses=bses, field=field, senses=GridSenses(life.t, kind=getattr(life, "kind", 1)),
                           a0=len(life.acts), m0=len(life.rows), t0=life.t, last={"kind": None, "done": False}))
    print("bodies:", ", ".join(f"{b['name']} (at moment {b['life'].t})" for b in bodies), flush=True)
    stop = {"now": False}

    def _stop(*_):
        if stop["now"]:
            raise KeyboardInterrupt
        print("Ctrl+C: ending the session after this moment (press again to quit hard).", flush=True)
        stop["now"] = True
    signal.signal(signal.SIGINT, _stop)
    gc.collect()
    gc.freeze()
    gc.disable()
    t_start = time.time()
    end = t_start + a.minutes * 60
    n = 0
    tick = None
    spent = Counter()                                 # seconds in the world (observe, act, tick) and in the minds
    lost = 0                                          # moments in a row in which no body could live
    while not stop["now"] and (n < a.moments if a.moments else time.time() < end):
        lived = 0
        turn = n % len(bodies) if a.kind >= 5 else 0       # (22 Dec) who goes first in a moment takes turns
        for b in bodies[turn:] + bodies[:turn]:
            life, field, senses = b["life"], b["field"], b["senses"]
            try:
                c0 = time.perf_counter()
                obs = field.observe()
                spent["observe"] += time.perf_counter() - c0
                body = obs.get("body") or {}
                if not body.get("alive", True):
                    life.deaths.append((life.t, obs.get("tick")))
                    life.notes.append((life.t, "the body died; the mind goes on in a new one"))
                    print(f"{b['name']}: the body died at moment {life.t}; a new body joins", flush=True)
                    field.leave()
                    field.join()
                    obs = field.observe()
                    # a new body is not something an act did: nothing before the death is credited with what follows
                    mind = life.minds[0]["mind"]
                    mind.pending.clear()
                    if hasattr(mind, "relief_pending"):
                        mind.relief_pending.clear()
                    life.inside.hurt_was = 0.0
                    body = obs.get("body") or {}
                tick = obs.get("tick")
                lived += 1
                c0 = time.perf_counter()
                request, touched = life.moment(obs, senses, b["last"], tick)
                spent["mind"] += time.perf_counter() - c0
                senses.moved = senses.turned = senses.bump = 0.0
                if request is None:
                    b["last"] = {"kind": None, "done": False}
                    on = life.go_on(touched)
                    if on is not None:                # (25 Dec 2026) it goes on with what it set out to do
                        c0 = time.perf_counter()
                        ok = bool(field.act("walk", on, quiet=True).get("ok"))
                        spent["act"] += time.perf_counter() - c0
                        if ok:
                            senses.moved = 1.0
                            senses.turned = abs(((REL.index(on["dir"]) + 4) % 8) - 4) / 4.0
                            if life.acts:             # none yet when a session wakes in the middle of an aim
                                life.acts[-1]["went_on"] = life.acts[-1].get("went_on", 0) + 1
                        else:
                            senses.bump, life.aiming = 1.0, None
                    continue
                kind, detail, data = request
                if not isinstance(data, dict):        # (19 Dec) an aim at nothing seen, or at what is within reach
                    b["last"] = life.settle(request, touched, False, body.get("energy"), None)
                    continue
                eat = kind == "Eat"
                c0 = time.perf_counter()
                res = field.act(WORLD_ACT[kind], data, quiet=not eat)
                spent["act"] += time.perf_counter() - c0
                ok = bool(res.get("ok"))
                # (18 Dec 2026) what was swallowed, by what the mouth met (the energy gained is capped at a full
                # body, so a well-fed body's stomach never filled: an apple's taste is 0.9 strong, a seed's 0.3)
                taste = (res.get("observation") or {}).get("taste") if eat else None
                after = 0.45 * taste["intensity"] ** 2 if (taste and taste.get("ago", 9) <= 1) else None
                if kind in ("Walk", "Run") or kind in AIMS:
                    if ok:
                        senses.moved = 1.5 if kind == "Run" else 1.0
                        senses.turned = abs(((REL.index(data["dir"]) + 4) % 8) - 4) / 4.0
                    else:
                        senses.bump = 1.0
                b["last"] = life.settle(request, touched, ok, body.get("energy"), after)
            except Exception as e:                    # the world hiccuped: note it and go on
                life.notes.append((life.t, repr(e)))
                seen = getattr(life, "_seen_err", set())
                if repr(e)[:80] not in seen:
                    import traceback
                    print(f"A moment failed ({b['name']}):", "".join(traceback.format_exception(e))[-1500:], flush=True)
                    seen.add(repr(e)[:80])
                    life._seen_err = seen
        lost = 0 if lived else lost + 1
        if lost >= 100:
            print("No body could live for 100 moments in a row: the session ends here.", flush=True)
            break
        if n % 25 == 0 and a.kind < 5:                # the observer's key: where each body stands (never told it)
            try:
                import re
                for line in operator(a.url, a.operator, "/state", method="GET").get("agents", []):
                    m = re.match(r"(\S+) at \((\d+),(\d+)\)", str(line))
                    for b in bodies:
                        if m and m.group(1) == b["field"].name_now:
                            b["life"].where.append((b["life"].t, int(m.group(2)), int(m.group(3))))
            except Exception:
                pass
        c0 = time.perf_counter()
        stepped = operator(a.url, a.operator, "/admin/tick", {"n": 1, "hash": False, "watch": a.kind >= 5})
        # (22 Dec 2026) the observer's key for the next moment, by the world's own rules (never told to the body): food
        # (an apple or something edible within reach), room for it, water within reach (open or a puddle), the nearest
        for k in stepped.get("key") or []:
            for b in bodies:
                if k["name"] == b["field"].name_now:
                    b["life"].key = [int(k["food"]), int(k["room"]), {"water": 1, "puddle": 2}.get(k.get("water"), 0),
                                     k.get("waterAt", -1), int(k.get("drinks", True))]
                    if n % 25 == 0:
                        b["life"].where.append((b["life"].t, k["x"], k["y"]))
        spent["tick"] += time.perf_counter() - c0
        n += 1
        if n % 1000 == 0:
            gc.collect(1)
            gc.freeze()
            rate = n / max(time.time() - t_start, 1e-9)
            ms = " ".join(f"{k} {1000 * v / 1000:.0f}" for k, v in sorted(spent.items()))   # ms per moment, last 1000
            spent.clear()
            print(time.strftime("%H:%M:%S"), f"moment {n} (world tick {tick}), {rate:.1f}/s [ms: {ms}] |",
                  " | ".join(f"{b['name']} " + " ".join(f"{k}:{v}" for k, v in
                                                       Counter(x["kind"] for x in b["life"].acts[b["a0"]:]).most_common(4))
                             for b in bodies), flush=True)
        if n % 20000 == 0:
            gc.collect()
            gc.freeze()
            for b in bodies:
                b["life"].session_token = b["field"].session
                (b["home"] / "life.pkl").write_bytes(pickle.dumps(b["life"]))
            if a.world_save:
                operator(a.url, a.operator, "/admin/save", {"path": a.world_save})
    seconds = time.time() - t_start
    signal.signal(signal.SIGINT, lambda *_: print("Still saving the lives and the world, please wait.", flush=True))
    if a.world_save:
        operator(a.url, a.operator, "/admin/save", {"path": a.world_save})
    reports = {b["name"]: finish(b, seconds) for b in bodies}
    print(f"{n} moments in {seconds / 60:.1f} minutes ({n / max(seconds, 1e-9):.1f} a second).", flush=True)
    for name, rep in reports.items():
        ac = rep.get("acting") or {}
        print(f"{name}: wellbeing {rep['wellbeing']}", flush=True)
        print(f"{name}: {ac.get('teacher')}; eat_ratio {ac.get('eat_ratio')}; eaten {rep['eating']['eaten']}, "
              f"drunk {rep['drinking']['drunk']}; deaths {len(rep['body']['deaths'])}; make-believe "
              f"{(rep['drift_read_make_believe'] or {}).get('read_when_away')}", flush=True)


if __name__ == "__main__":
    main()
