"""E.L.E.M.E.R. on Mesa Island, fifth mind (25 November 2026): as the fourth mind below, with a mood and with
the noise channel and reader of 24 November:

* mood: not felt on its own, a slow background (about 80 s) gathered from how the body has been: glow and heat
  lift it, ache, wariness and exhaustion lower it. It only tints: when low the eye blurs and the ear dulls and
  wariness comes more easily; when high things look new more readily and the ear is keener;
* the report gains how often the minds agree on a reading, lift read in the air and perched, and the mood.
The fourth mind's life (island_life4) is resumed with elemer_island_v4.py.

E.L.E.M.E.R. on Mesa Island, fourth mind (23 November 2026): as the third mind below, with richer senses
and inner states, and still no goal:

* colour in the eye: for the nearest thing in each direction, how light it looks and how warm (yellow against
  blue): eye (48) = 8 directions x (rise, distance, apparent size, apparent shape, lightness, warmth);
* hearing (4): a thing that stops or turns suddenly sounds, louder when heavier and nearer: how loud, how many,
  and from which side; one within 2.5 m is also felt as a jolt (touch (3): bump, hard landing, jolt), which aches;
* weight by touch: reach (6) adds how heavy the thing in the hand is, and the inner weight grows with it;
* glow as novelty with a fixed yardstick: learnt in the first 3000 moments, then nearly still, so the familiar
  island glows less and less and only the really new stands out.
The third mind's life (island_life3) is resumed with elemer_island_v3.py.

E.L.E.M.E.R. on Mesa Island, third mind (22 November 2026): as the second mind below, with

* perceived size and shape: the eye reports, for the nearest thing in each of 8 directions, the visual angle it
  fills and how tall against how wide it looks from the eye's height, with a blurred distance; the real size and
  flatness of a thing come only by touch (within reach, and in the hand);
* no map coordinates among the senses (an animal does not sense where on the map it is);
* a walking detail toward a farther thing ahead, so far corners can be reached;
* the steady (normalised) wanting from the start.
The second mind's life is resumed with elemer_island_v2.py, the first's with elemer_island_v1.py.

E.L.E.M.E.R. on Mesa Island, second mind: three Olvasós taking turns in one body, playing on the island of
"Is this machine playing?" (clawblox worlds/mesa-island), with no task.

What is new since the first life (kept as elemer_island_v1.py, for resuming it):

* Every activity is felt. Eight hidden quantities, each caused by something the body does or meets:
    stamina  drained by jumps, throws and running; restored slowly, faster when still (self-caused)
    heat     rises ~8 moments after a throw, then fades                           (delayed)
    lift     how high the body stands                                             (world-caused, by climbing)
    weight   something in the hand                                                (immediate)
    tension  wariness: a deep drop close by, or things moving about (both seen)   (vigilance)
    ache     bumping into the land, or landing hard                               (collision)
    glow     novelty: what is sensed now is unlike what has been sensed before; it   (surprise, 23 Nov 2026)
             fades as the same sights and touches grow familiar; no thing or place is its aim
    drift    linked to nothing, as quick as the real states (24 Nov 2026)          (control: must stay unread)
* A richer outside, to read the inside with: five processors, one vocabulary each, anonymised for every mind:
    body  (5)  height, speed, vertical speed, something in the hand, standing
    reach (5)  by touch: things within reach (6 m), the nearest one's real size, real flatness, height above the feet;
               the real size of the thing in the hand
    eye  (32)  8 directions: the land's rise 4 m that way; the nearest thing that way: blurred distance, apparent
               size (degrees), apparent shape (seen height / seen width)
    scene (5)  things that moved, how much, things raised off the ground, the highest thing, things close by
    touch (2)  bumping (a move that went less far than asked), a hard landing
* The wanting sees what is sensed (context "felt+senses", Endolexis experiment 21): which hand to use is chosen
  from what it feels *and* what it senses now, so "throwing with empty hands goes unanswered" can be learned.
* A compound hand: JumpToward (move and jump at once), for climbing.
* An optional voice (--brain): a small language model, served by ollama, speaks for the body when one of its
  readers *begins to read* an inner state, and writes a night report when a reader wakes. The model sees only
  what the body has: anonymous word ids, which inner states are read (by number, never by name), its last acts.
  It never chooses an act. Lines go to the island chat and to speech.jsonl.

    python elemer_island.py --endolexis <endolexis> --url http://localhost:8080 --minutes 30 \
        [--brain "http://legion:11434=qwen2.5:3b,http://localhost:11434=qwen2.5:1.5b"] [--resume life.pkl]
"""
import argparse
import gc
import json
import pickle
import queue
import re
import sys
import threading
import time
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
HANDS = ["MoveTo", "Jump", "JumpToward", "Pickup", "Place", "Throw", "Stop", "Eat"]
DETAILS = {"MoveTo": tuple(range(11)), "Jump": (0,), "JumpToward": tuple(range(11)), "Pickup": (0,),
           "Place": (0, 1), "Throw": tuple(range(8)), "Stop": (0,), "Eat": (0,), "Talk": (0,)}
# (2 Dec 2026) talk, for the twelfth life: a hand that utters a syllable. The body chooses to utter, not what: the
# syllable is the sound of the word its mind reads through at that moment (each mind has its own sound for each of
# its words). It is heard by every body within 50 m, the speaker too, for two moments.
TALK_REACH = 50.0
TALK_MOMENTS = 2
N_ONSETS, N_VOWELS = 4, 4         # 16 syllables: an onset and a vowel, each heard in its own band of the ear
FELT = ["stamina", "heat", "lift", "weight", "tension", "ache", "glow", "hunger", "drift"]
ACTIVE = {"stamina": lambda v: v < 0.9, "heat": lambda v: v > 0.1, "lift": lambda v: v > 0.1,
          "weight": lambda v: v > 0.5, "tension": lambda v: v > 0.1, "ache": lambda v: v > 0.1,
          "glow": lambda v: v > 0.1, "hunger": lambda v: v > 0.6, "chill": lambda v: v > 0.3, "damp": lambda v: v > 0.2}
SIZES = [5, 6, 48, 5, 4, 3]
SENSE_NAMES = ["body", "reach", "eye", "scene", "hear", "touch"]
LETTERS = "bresht"                       # one letter per vocabulary, in reports
FIRST_WORDS = [40, 40, 140, 60, 30, 20]  # how many words each vocabulary starts with
# (30 Nov 2026) the ninth life's senses: the body no longer knows its height (there is no such sense: height is seen),
# and a seventh vocabulary, the belly (growls and fullness). Lives 5-8 keep the senses above.
LAYOUT = {8: ([5, 6, 48, 5, 4, 3], ["body", "reach", "eye", "scene", "hear", "touch"], "bresht",
              [40, 40, 140, 60, 30, 20]),
          9: ([4, 6, 48, 5, 4, 3, 2], ["body", "reach", "eye", "scene", "hear", "touch", "belly"], "breshtg",
              [40, 40, 140, 60, 30, 20, 10]),
          # (1 Dec 2026) the tenth life: the eye's glance down has its own words (how deep the land falls away
          # below, and how near the edge is), so that a drop of a few metres is not lost among the eye's 48 numbers
          10: ([4, 6, 48, 5, 4, 3, 2, 2], ["body", "reach", "eye", "scene", "hear", "touch", "belly", "below"],
               "breshtgd", [40, 40, 140, 60, 30, 20, 10, 10]),
          # (2 Dec 2026) the twelfth life (three bodies from moment one): as 10, and listening, a ninth vocabulary:
          # the energy in eight bands of the ear (four for a syllable's onset, four for its vowel), louder the nearer
          # the speaker, and from which side (11 is the copy of 10's minds in bodies of their own)
          12: ([4, 6, 48, 5, 4, 3, 2, 2, 10], ["body", "reach", "eye", "scene", "hear", "touch", "belly", "below",
                                               "listen"], "breshtgdl", [40, 40, 140, 60, 30, 20, 10, 10, 20]),
          # (6 Dec 2026) the thirteenth life (three new bodies, step 4: weather): as 12, and two more vocabularies:
          # the skin (how wet, how warm, drops striking it) and the light all around (how bright, and how much of it
          # comes straight from the sun). The eye sees less far and less clearly in the dark.
          13: ([4, 6, 48, 5, 4, 3, 2, 2, 10, 3, 2], ["body", "reach", "eye", "scene", "hear", "touch", "belly", "below",
                                                    "listen", "skin", "light"], "breshtgdlki",
               [40, 40, 140, 60, 30, 20, 10, 10, 20, 20, 10])}
# what the body feels, by life: (6 Dec 2026) the thirteenth adds chill (the body cooled through, slowly) and damp (the
# discomfort of wet skin), before drift, which stays last
FELT_BY = {12: ["stamina", "heat", "lift", "weight", "tension", "ache", "glow", "hunger", "drift"],
           13: ["stamina", "heat", "lift", "weight", "tension", "ache", "glow", "hunger", "chill", "damp", "drift"]}


def use_layout(version):
    """The senses a life was begun with (its vocabularies cannot change kind later)."""
    global SIZES, SENSE_NAMES, LETTERS, FIRST_WORDS, FELT
    SIZES, SENSE_NAMES, LETTERS, FIRST_WORDS = (list(x) if not isinstance(x, str) else x
                                                for x in LAYOUT[min(version, 13) if version >= 12
                                                                else min(max(version, 8), 10)])
    FELT = list(FELT_BY[13 if version >= 13 else 12])
MOMENT = 0.25
REACH = 6.0
HIGH = [(-25, 6, -20), (25, 7, 28), (28, 11, 32), (-28, 7, -26), (-28, 10, -30), (-30, 20, -33), (20, 4, 20),
        (8, 2, 18), (-18, 2.5, -12), (35, 3, -10), (-30, 2, 28)]          # tops of the mesas (the hand knows the land)
STATE = {"asleep": "s", "waking": "w", "awake": "a"}


def setup(root):
    sys.path.insert(0, str(Path(root).resolve() / "src"))
    global ActingReaders, GroupCollector, state_at, SteadyReaders
    from endolexis.toyworld.hands import ActingReaders              # noqa: F401
    from endolexis.toyworld.readers import GroupCollector           # noqa: F401
    from endolexis.toyworld.ensemble import state_at                # noqa: F401

    class SteadyReaders(ActingReaders):
        """ActingReaders whose wanting learns with a normalised step (never past the answer), from a context whose
        felt part is bounded like the sensed part. With 8 felt and 33 sensed numbers in the context, the fixed step
        (lr 0.05) overshoots: lr * |x|^2 > 2, and the expected answers run away (the night of 22 November 2026)."""

        # (13 Dec 2026, island_life14) relief, a second teacher of acts, as in the original engine (endolexis
        # engine.py: an act's value is learned from feeling better). The body tells its mind one number each moment,
        # how bad it feels against its own usual (`discomfort`, set by the body). RELIEF_AFTER moments after an act,
        # how much that fell (relief), against the usual fall after any act, is a second expectation V beside the
        # world's answer W; the hand is chosen by both. They are kept and logged apart.
        #   relief_arm "on": as said; "shuffled": the same relief values, each credited to a random act (a control:
        #   same amount, no timing); None: answer only, as before.
        relief_arm = None

        def _relief_ready(self):
            if not hasattr(self, "V"):
                self.V = np.zeros_like(self.W)
                self.relief_pending, self.relief_pool, self.relief_signals = [], [], []
                self.rel_n, self.rel_mu, self.rel_m2 = 0, 0.0, 0.0

        def expect(self, x):
            xb = np.r_[np.clip(x, -3, 3), 1.0]
            e = self.W @ xb
            if getattr(self, "relief_arm", None):
                self._relief_ready()
                e = e + RELIEF_WEIGHT * (self.V @ xb)
            return e

        def _intend(self, k, x, s_z, detail=None, retry_of=None):
            request = super()._intend(k, x, s_z, detail=detail, retry_of=retry_of)
            if getattr(self, "relief_arm", None):
                self._relief_ready()
                self.relief_pending.append((self.t + RELIEF_AFTER, k, x.copy(), float(getattr(self, "discomfort", 0.0))))
            return request

        def _settle(self, s_z):
            while self.pending and self.pending[0][0] <= self.t:
                _, k, x, s_before, read_before, act = self.pending.pop(0)
                signal = self._answer(s_z, s_before)
                self.signals.append((k, signal))
                xb = np.r_[np.clip(x, -3, 3), 1.0]
                expected = float(self.W[k] @ xb)
                self.W[k] += min(self.lr, 1.0 / float(xb @ xb)) * (signal - expected) * xb
            if getattr(self, "relief_arm", None) and hasattr(self, "V"):
                while self.relief_pending and self.relief_pending[0][0] <= self.t:
                    _, k, x, d_before = self.relief_pending.pop(0)
                    r = d_before - float(getattr(self, "discomfort", 0.0))      # how much it fell
                    self.rel_n += 1
                    dr = r - self.rel_mu
                    self.rel_mu += dr / self.rel_n
                    self.rel_m2 += dr * (r - self.rel_mu)
                    sd = np.sqrt(self.rel_m2 / max(self.rel_n - 1, 1)) + 1e-9
                    z = float(np.clip((r - self.rel_mu) / sd, -2, 3))          # against the usual fall after any act
                    self.relief_pool.append(z)
                    if len(self.relief_pool) > 500:
                        self.relief_pool.pop(0)
                    if self.relief_arm == "shuffled":
                        z = float(self.relief_pool[int(self.rng.integers(len(self.relief_pool)))])
                    self.relief_signals.append((self.t, k, round(z, 3)))
                    if len(self.relief_signals) > 20000:
                        del self.relief_signals[:10000]
                    xb = np.r_[np.clip(x, -3, 3), 1.0]
                    expected = float(self.V[k] @ xb)
                    self.V[k] += min(self.lr, 1.0 / float(xb @ xb)) * (z - expected) * xb

    SteadyReaders.__qualname__ = "SteadyReaders"     # saved lives refer to it by this name
    globals()["SteadyReaders"] = SteadyReaders


# (13 Dec 2026) relief, for the fourteenth life (see SteadyReaders): measured 3 s after an act (eating relieves at once);
# it counts as much as the world's answer in the choice of hand. Which body gets which teacher:
RELIEF_AFTER, RELIEF_WEIGHT = 12, 1.0
RELIEF_ARMS = {"A": "on", "B": "shuffled", "C": None}
# discomfort: what the body feels as bad, each against its own usual (a slow mean and spread, about 10 minutes):
DISCOMFORT_FROM = ("hunger", "chill", "damp", "ache", "tension")     # and a low mood, as distress
DISCOMFORT_SETTLE = 2400.0


# --- the world --------------------------------------------------------------------------------------------------
class Island:
    def __init__(self, url, name="ELEMER"):
        self.url = url.rstrip("/")
        self.name = name
        self.session = None
        self.session = self._call("POST", f"/join?name={name}")["session"]

    def rejoin(self):
        """(13 Dec 2026) Twice a body vanished from the world's physics after a long sleep, while its player stayed:
        the world then reports it at exactly (0, 3, 0), and nothing it does has any effect. Joining again gives it a
        new body at its start; the world sends the old, bodiless player away."""
        self.session = None
        self.session = self._call("POST", f"/join?name={self.name}")["session"]

    def _call(self, method, path, body=None, timeout=10):
        h = {"Content-Type": "application/json"}
        if self.session:
            h["X-Session"] = self.session
        req = urllib.request.Request(self.url + path, method=method, headers=h,
                                     data=None if body is None else json.dumps(body).encode())
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")

    def observe(self):
        return self._call("GET", "/observe")

    def act(self, kind, data):
        return self._call("POST", "/input", {"type": kind, "data": data})

    def chat(self, text):
        try:
            self._call("POST", "/chat", {"content": text[:280]}, timeout=5)
        except Exception:
            pass


def things(obs):
    # (8 Dec 2026) and what is only seen, never carried: the garden's tree
    return [e for e in obs["world"]["entities"]
            if (e.get("attributes") or {}).get("IsPickupObject") or (e.get("attributes") or {}).get("IsGoal")
            or (e.get("attributes") or {}).get("IsSeen")]


class Land:
    """The fixed land (ground and mesas): its height at any point. Water is -1."""

    def __init__(self, obs):
        self.boxes = []
        for e in obs["world"]["entities"]:
            role = (e.get("attributes") or {}).get("RenderRole")
            if e.get("anchored") and role in ("Ground", "Mesa"):
                (x, y, z), (sx, sy, sz) = e["position"], e["size"]
                self.boxes.append((x - sx / 2, x + sx / 2, z - sz / 2, z + sz / 2, y + sy / 2))

    def height(self, x, z):
        tops = [top for x0, x1, z0, z1, top in self.boxes if x0 <= x <= x1 and z0 <= z <= z1]
        return max(tops) if tops else -1.0


class Senses:
    """Clockwork processors over the observation JSON: perception, never names, never map coordinates.

    The eye reports what an eye could: for the nearest thing in each of 8 directions, its *apparent* size (the
    visual angle it fills, in degrees) and *apparent* shape (how tall against how wide it looks from the eye's
    height: a ring seen from the side is a thin line, from above a disc), with its distance as a depth cue that is
    blurrier the farther it is. A small near thing and a large far one look alike. The *real* size and flatness of
    a thing come only by touch: for the nearest thing within reach, and for the thing in the hand."""

    EYE_RANGE = 40.0

    def __init__(self, seed=0):
        self.prev_pos, self.prev_things, self.asked, self.land, self.prev_vy = None, None, None, None, 0.0
        self.prev_vel = {}                    # each thing's last velocity, for the sound of a sudden stop
        self.mood = 0.0                       # set by the body each moment (25 Nov 2026): tints the eye and the ear
        self.heading = 0.0
        self.r = np.random.default_rng(seed + 9)

    def __call__(self, obs, holding, held_id=None):
        if self.land is None:
            self.land = Land(obs)
        pos = np.asarray(obs["player"]["position"], float)
        vel = np.zeros(3) if self.prev_pos is None else (pos - self.prev_pos) / MOMENT
        if np.linalg.norm(vel[[0, 2]]) > 0.5:
            self.heading = float(np.arctan2(vel[2], vel[0]))
        feet = pos[1] - 2.55
        eye_at = pos + [0, 0.5, 0]
        T_real = things(obs)
        # (1 Dec 2026) other bodies are seen and touched like any thing: tall, upright, moving on their own. Nothing
        # marks them as bodies; the process that drives all bodies hands each one where the others are.
        T = T_real + list(getattr(self, "others", None) or [])
        P = np.array([t["position"] for t in T]) if T else np.zeros((0, 3))
        S = np.array([t.get("size") or [1, 1, 1] for t in T], float) if T else np.zeros((0, 3))
        d = np.linalg.norm(P - pos, axis=1) if len(P) else np.array([99.0])
        prev = self.prev_things if isinstance(self.prev_things, dict) else {}
        moved = np.array([0.0 if (T[k]["id"] == held_id or T[k]["id"] not in prev)
                          else float(np.linalg.norm(P[k] - prev[T[k]["id"]])) for k in range(len(T))])   # not the held one
        standing = float(abs(vel[1]) < 0.3)
        if getattr(self, "no_height", False):
            # (30 Nov 2026) no sense of height: the body feels itself moving, rising and falling, standing and holding;
            # how high it is, is only seen
            body = [float(np.linalg.norm(vel[[0, 2]])), vel[1], float(holding), standing]
        else:
            body = [pos[1], float(np.linalg.norm(vel[[0, 2]])), vel[1], float(holding), standing]
        # touch and hand: real sizes, only within reach
        real = lambda k: (float(S[k].max()), float(S[k, 1] / max(S[k, 0], S[k, 2], 1e-6)))
        inreach = [k for k in range(len(P)) if d[k] < REACH and T[k]["id"] != held_id]
        if inreach:
            k = min(inreach, key=lambda k: d[k])
            size_r, flat_r = real(k)
            reach = [float(len(inreach)), size_r, flat_r, float(P[k, 1] - feet)]
        else:
            reach = [0.0, 0.0, 0.0, 0.0]
        held = [k for k in range(len(T)) if T[k]["id"] == held_id]
        reach.append(real(held[0])[0] if held else 0.0)
        mass = lambda k: float((T[k].get("attributes") or {}).get("Mass") or 0.0)
        held_mass = mass(held[0]) if held else 0.0
        reach.append(float(np.log1p(held_mass)))          # how heavy the thing in the hand is, by touch
        # the eye: apparent size and shape, noisy distance
        rel = P - eye_at if len(P) else np.zeros((0, 3))
        D = np.linalg.norm(rel, axis=1) if len(P) else np.zeros(0)
        ang_things = np.arctan2(rel[:, 2], rel[:, 0]) if len(P) else np.zeros(0)
        eye, near_rise, seen_rise, edge = [], [], [], []
        far = getattr(self, "far_view", False)
        sky = getattr(self, "sky", None)
        lit = sky["light"] if sky else 1.0                 # (6 Dec 2026) how much light there is to see by
        dim = (EYE_DARK + (1 - EYE_DARK) * min(1.0, lit / 0.6)) if sky else 1.0
        eye_range = self.EYE_RANGE * dim
        for k in range(8):
            a = 2 * np.pi * k / 8
            rise = self.land.height(pos[0] + 4 * np.cos(a), pos[2] + 4 * np.sin(a)) - feet
            near_rise.append(rise)
            if getattr(self, "down_glance", False):
                # (1 Dec 2026) the glance down: how near, that way, the land falls away a metre or more below the feet
                edge.append(next((r_ for r_ in (1.0, 2.0, 4.0, 6.0, 8.0, 11.0, 14.0, 18.0)
                                  if self.land.height(pos[0] + r_ * np.cos(a), pos[2] + r_ * np.sin(a)) - feet < -1.0),
                                 20.0))
            # the land falling away (28 Nov 2026): where the land does not rise that way, the eye sees how far down
            # it lies, looking out to FAR_VIEW m: from a height, the land below. Before, it saw only 4 m out and
            # no deeper than 5 m, and every high place looked the same.
            if far and rise <= 0.5:
                rise = min([rise] + [self.land.height(pos[0] + r_ * np.cos(a), pos[2] + r_ * np.sin(a)) - feet
                                     for r_ in FAR_STEPS])
            sector = (np.abs((ang_things - a + np.pi) % (2 * np.pi) - np.pi) < np.pi / 8) & (D < eye_range)
            if sector.any():
                j = int(np.flatnonzero(sector)[np.argmin(D[sector])])
                w, h = max(S[j, 0], S[j, 2]), S[j, 1]
                elev = np.arctan2(rel[j, 1], np.hypot(rel[j, 0], rel[j, 2]))
                seen_h = h * np.cos(elev) + min(S[j, 0], S[j, 2]) * abs(np.sin(elev))
                ang_w = 2 * np.arctan(w / (2 * max(D[j], 0.3)))
                ang_h = 2 * np.arctan(seen_h / (2 * max(D[j], 0.3)))
                size_a = float(np.degrees(max(ang_w, ang_h)))
                shape_a = float(ang_h / max(ang_w, 1e-6))
                dull = 1.0 + 0.8 * max(0.0, -getattr(self, "mood", 0.0))   # a low mood blurs the eye
                dull *= 1.0 / dim                                           # and the dark (6 Dec 2026)
                dist = float(np.clip(D[j] * (1 + 0.08 * dull * self.r.normal()) + 0.1 * dull * self.r.normal(), 0.3, self.EYE_RANGE))
                r, g, b = (list(T[j].get("color") or [0.5, 0.5, 0.5]) + [0.5, 0.5, 0.5])[:3]
                if sky:                                                     # colours fade in poor light
                    r, g, b = r * lit, g * lit, b * lit
                light = (r + g + b) / 3 + 0.02 * dull * self.r.normal()     # how light it looks
                warm = (r + g) / 2 - b + 0.02 * dull * self.r.normal()      # yellow against blue
            else:
                size_a, shape_a, dist, light, warm = 0.0, 0.0, self.EYE_RANGE, 0.0, 0.0
            seen_rise.append(float(np.clip(rise, -FAR_DEEP if far else -5, 12)))
            eye += [seen_rise[-1], dist, size_a, shape_a, float(light), float(warm)]
        if getattr(self, "no_height", False):
            # (30 Nov 2026) things' heights as seen: above or below the eye, not above the world's zero
            scene = [float((moved > 0.05).sum()), float(moved.sum()), float((rel[:, 1] > 0).sum()) if len(P) else 0.0,
                     float(rel[:, 1].max()) if len(P) else 0.0, float((d < 2.5).sum())]
        else:
            scene = [float((moved > 0.05).sum()), float(moved.sum()), float((P[:, 1] > 1.0).sum()) if len(P) else 0.0,
                     float(P[:, 1].max()) if len(P) else 0.0, float((d < 2.5).sum())]
        # hearing (23 Nov 2026): a thing that stops or turns suddenly makes a sound, louder for heavier things and
        # nearer ones; heard as how loud, how many, and from which side. One close by is also felt as a jolt.
        loud, n_snd, side, jolt = 0.0, 0.0, np.zeros(2), 0.0
        vel_now = {}
        for k in range(len(T)):
            tid = T[k]["id"]
            if tid == held_id or tid not in prev or T[k].get("body"):
                continue
            v = (P[k] - prev[tid]) / MOMENT
            if np.linalg.norm(v) > 40:                     # washed home from the sea: no sound
                continue
            vel_now[tid] = v
            if tid in self.prev_vel:
                dv = float(np.linalg.norm(v - self.prev_vel[tid]))
                if dv > 3.0 and np.linalg.norm(self.prev_vel[tid]) > 2.0:
                    l = dv * np.log1p(mass(k)) / (1.0 + d[k] / 5.0)
                    loud += l
                    n_snd += 1
                    side += l * (P[k] - pos)[[0, 2]] / max(float(np.linalg.norm((P[k] - pos)[[0, 2]])), 1e-6)
                    if d[k] < 2.5:
                        jolt += l
        self.prev_vel = vel_now
        # (1 Dec 2026) what the other bodies sound like: a body landing thuds like a thing stopping, louder the harder
        # it came down and the nearer it is (one landing close by is also felt as a jolt); a growl is heard only near
        for q, base, kind in getattr(self, "others_heard", None) or []:
            q = np.asarray(q, float)
            dq = float(np.linalg.norm(q - pos))
            l = base / (1.0 + dq / 5.0) if kind == "thud" else base / (1.0 + (dq / 2.0) ** 2)
            if l < 0.05:
                continue
            loud += l
            n_snd += 1
            side += l * (q - pos)[[0, 2]] / max(float(np.linalg.norm((q - pos)[[0, 2]])), 1e-6)
            if kind == "thud" and dq < 2.5:
                jolt += l
        # (9 Dec 2026) a plank held by two: each hand feels the other's pull through it
        jolt += 0.5 * float((obs.get("player", {}).get("attributes") or {}).get("PlankTug", 0.0) or 0.0)
        # breathing (27 Nov 2026): a tired body breathes hard, and its own breath is heard like any sound, from
        # nowhere in particular; faster and louder the more tired it is, uneven, and silent when rested
        b = max(0.0, BREATH_FROM - getattr(self, "stamina", 1.0)) / 0.3
        if b > 0:
            self.bphase = getattr(self, "bphase", 0.0) + 2 * np.pi * (0.35 + 1.0 * b) * MOMENT
            br = BREATH_LOUD * b * (0.55 + 0.45 * np.sin(self.bphase)) * float(np.exp(np.random.normal(0, 0.25)))
            loud += br
            n_snd += 1
        if sky and sky["rain"] > 0:                          # (6 Dec 2026) rain is heard all around, from no side
            loud += 0.8 * sky["rain"] * float(np.exp(self.r.normal(0, 0.15)))
        loud *= 1.0 + 0.4 * getattr(self, "mood", 0.0)     # a high mood hears more keenly, a low one less
        hear = [float(np.log1p(loud)), n_snd, float(side[0] / (loud + 1e-6)), float(side[1] / (loud + 1e-6))]
        bump = 0.0
        if self.asked is not None:                  # a move asked for: did the body go as far?
            want, start = self.asked
            bump = float(np.linalg.norm((pos - start)[[0, 2]]) < 0.3 * want)
            self.asked = None
        if getattr(self, "graded_fall", False):
            # (29 Nov 2026) a landing hurts by how far the body fell: from the highest point since it left the ground
            # to where it lands, beyond 4 m (a hop lands softly; a full jump, 6.6 m, a little; a drop from a mesa,
            # 15 m, a lot). Before, any landing faster than 9 m/s was one and the same "hard".
            self.fall_peak = max(getattr(self, "fall_peak", pos[1]), pos[1])
            hard = 0.0
            if standing:
                hard = float(np.clip((self.fall_peak - pos[1] - FALL_SOFT) / FALL_SCALE, 0, FALL_MAX))
                self.fall_peak = pos[1]
        else:
            hard = float(self.prev_vy < -9.0 and standing)
        # (2 Dec 2026) listening: every syllable uttered within 50 m in the last moments, the body's own too, as energy
        # in eight bands of the ear (four for the onset, four for the vowel), fading with distance, and from which side
        listen = np.zeros(10)
        side_l, tot, heard_own, heard_other = np.zeros(2), 0.0, 0.0, 0.0
        for q, syl, own in getattr(self, "voices", None) or []:
            dq = 0.0 if own else float(np.linalg.norm((np.asarray(q, float) - pos)[[0, 2]]))
            l = max(0.0, 1.0 - dq / TALK_REACH)
            if l <= 0:
                continue
            l *= float(np.exp(self.r.normal(0, 0.05)))
            listen[syl // N_VOWELS] += l
            listen[N_ONSETS + syl % N_VOWELS] += l
            if not own:
                side_l += l * (np.asarray(q, float) - pos)[[0, 2]] / max(dq, 1e-6)
                heard_other += l
            else:
                heard_own += l
            tot += l
        if tot > 0:
            listen[8:] = side_l / tot
        # (1 Dec 2026) how this body's own landing sounds to the others (it feels its landing; it does not hear it)
        self.thud = float(-self.prev_vy * BODY_THUD * (1.0 + hard)) if standing and self.prev_vy < -3.0 else 0.0
        self.prev_pos, self.prev_vy = pos, vel[1]
        self.prev_things = {T[k]["id"]: P[k].copy() for k in range(len(T))}
        touch = [bump, hard, float(np.log1p(jolt))]
        skin = light_all = None
        if sky:
            # (9 Dec 2026) under a roof (within its reach and below it) the rain does not reach the skin, the sun is
            # shaded and the light a little dimmer; the rain is still heard, on the roof
            sky = dict(sky)
            self.roofed = False
            for e in obs["world"]["entities"]:
                a = e.get("attributes") or {}
                if a.get("ShelterReach") and pos[1] < float(a.get("ShelterTop", 99)) \
                        and float(np.linalg.norm((np.asarray(e["position"]) - pos)[[0, 2]])) < float(a["ShelterReach"]):
                    sky.update(rain=0.0, sun=sky["sun"] * 0.3)
                    lit *= 0.75
                    self.roofed = True
                    break
            # (6 Dec 2026) the skin: water on it, its warmth, and drops striking it now; and the light all around
            rain, sun = sky["rain"], sky["sun"]
            self.wet = getattr(self, "wet", 0.0)
            self.wet += WET_IN * rain * (1 - self.wet) - self.wet * (DRY_BASE + DRY_SUN * sun) * (rain == 0)
            self.exert = getattr(self, "exert", 0.0) + 0.05 * (min(float(np.linalg.norm(vel)) / 4, 1.0) - getattr(self, "exert", 0.0))
            target = sky["air"] + SKIN_SUN * sun + SKIN_MOVE * self.exert - SKIN_WET * self.wet
            self.skin_t = getattr(self, "skin_t", target) + (target - getattr(self, "skin_t", target)) / SKIN_SETTLE
            patter = float(self.r.poisson(8 * rain)) / 8 if rain > 0 else 0.0
            skin = [self.wet + 0.02 * self.r.normal(), self.skin_t + 0.3 * self.r.normal(), patter]
            light_all = [lit * float(np.exp(self.r.normal(0, 0.03))), sun + 0.02 * self.r.normal()]
        groups = [np.asarray(g, float) for g in (body, reach, eye, scene, hear, touch)]
        drop = -min(float(np.clip(min(near_rise), -5, 12)), 0.0)   # the deepest fall 4 m away (tension), as before
        T = T_real                                  # the hands reach only for things
        return groups, pos, vel, T, dict(listen=[float(v) for v in listen], voice=(heard_own, heard_other), bump=bump, hard=hard, standing=standing,
                                         drop=drop, moving=float(scene[0]), held_mass=held_mass,
                                         seen_drop=-min(min(seen_rise), 0.0),
                                         below=([max(-min(seen_rise), 0.0) * (1 + 0.05 * self.r.normal()),
                                                 min(edge) + 0.2 * self.r.normal()] if edge else None),
                                         jolt=float(np.log1p(jolt)), vec=np.concatenate(groups + [np.asarray(x, float) for x in (skin, light_all) if x]),
                                         skin=skin, light=light_all, wet=getattr(self, "wet", 0.0),
                                         skin_t=getattr(self, "skin_t", None), sun=sky["sun"] if sky else 0.0)


class Interior:
    """The hidden quantities: the bridge alone knows them (the observer's key)."""

    def __init__(self, seed):
        self.r = np.random.default_rng(seed + 5)
        self.v = dict(stamina=1.0, heat=0.0, weight=0.0, tension=0.0, ache=0.0, glow=0.0, drift=0.0, mood=0.0,
                      stomach=STOMACH_START, hunger=1.0 - STOMACH_START)
        self.hungry = True                    # begun with a stomach (29 Nov 2026)
        self.later = []                       # (moment due, quantity, amount): delayed effects

    def step(self, t, ev, speed, height, holding, touched):
        v = self.v
        if ev.get("kind") == "Throw" and ev.get("done"):
            self.later.append((t + 8, "heat", 0.5))
        v["heat"] *= 0.93
        # tension: wariness that goes with what is seen (22 Nov 2026, evening): a deep drop close by, or things
        # moving about; it follows them as weight follows holding, so the outside offers words for it
        drop, moving = touched.get("drop", 0.0), touched.get("moving", 0.0)
        target = max(0.8 * float(np.clip((drop - 1.0) / 2.0, 0, 1)), 0.6 if moving > 0 else 0.0)
        target *= 1.0 - 0.3 * v.get("mood", 0.0)             # a low mood makes it warier, a high one less
        v["tension"] += 0.3 * (target - v["tension"])
        v["glow"] += 0.2 * (self._novelty(touched["vec"]) - v["glow"])
        v["ache"] = 0.93 * v["ache"] + 0.15 * touched["bump"] + 0.4 * touched["hard"] + 0.3 * min(touched.get("jolt", 0.0), 2.0)
        for item in [x for x in self.later if x[0] <= t]:
            v[item[1]] += item[2]
            self.later.remove(item)
        cost = {"Jump": 0.04, "JumpToward": 0.05, "Throw": 0.03}.get(ev.get("kind"), 0.0) if ev.get("done") else 0.0
        if getattr(self, "lingering", False):
            # (27 Nov 2026, evening) exhaustion lingers: rest restores more slowly (0.6 back to 0.95 in some
            # 12 s instead of 9), and a tired body's weaker jumps and slower running cost it less in proportion
            vig = float(np.clip((v["stamina"] - VIGOR_FROM) / (VIGOR_TO - VIGOR_FROM), 0, 1))
            v["stamina"] = float(np.clip(v["stamina"] - vig * (cost + (0.002 if speed > 1.0 else 0.0))
                                         + (REST_STILL if speed < 0.2 else 0.0) + REST_ALWAYS, 0, 1))
        else:
            v["stamina"] = float(np.clip(v["stamina"] - cost - (0.002 if speed > 1.0 else 0.0)
                                         + (0.008 if speed < 0.2 else 0.0) + 0.002, 0, 1))
        heavy = min(1.5, 0.7 + 0.1 * np.log2(1 + touched.get("held_mass", 0.3) / 0.3)) if holding else 0.0
        v["weight"] += 0.25 * (heavy - v["weight"])          # heavier things weigh more (23 Nov 2026)
        # drift (24 Nov 2026): linked to nothing, but as quick as the real states (settles in ~8 s, sd ~0.18); it
        # used to wander over minutes (0.999), so slowly that any word heard in a long rest seemed to go with it
        v["drift"] = 0.97 * v["drift"] + self.r.normal(0, 0.044)
        if getattr(self, "weather", False) and touched.get("skin_t") is not None:
            # (6 Dec 2026) chill and damp: the body cools through slowly as its skin stays cold; wet skin is unpleasant
            v["core"] = v.get("core", touched["skin_t"]) + (touched["skin_t"] - v.get("core", touched["skin_t"])) / CORE_SETTLE
            v["chill"] = float(np.clip((CHILL_FROM - v["core"]) / CHILL_SCALE, 0, 1))
            v["damp"] = v.get("damp", 0.0) + 0.05 * (touched["wet"] - v.get("damp", 0.0))
            v["stamina"] = float(np.clip(v["stamina"] - 0.0006 * v["chill"]
                                         - (0.4 * v["chill"] * REST_STILL if speed < 0.2 else 0.0), 0, 1))
        if getattr(self, "hungry", False):
            # (29 Nov 2026) the stomach: what is swallowed fills it (the world says only what it was worth), and it
            # empties steadily, full to empty in about STOMACH_EMPTIES moments. Hunger is how empty it is: it rises
            # slowly and falls at once when something is eaten.
            st = v.get("stomach", STOMACH_START) - 1.0 / STOMACH_EMPTIES + float(ev.get("swallowed", 0.0))
            v["stomach"] = float(np.clip(st, 0, 1))
            v["hunger"] = 1.0 - v["stomach"]
        if getattr(self, "seen_height", False):
            # (30 Nov 2026) felt height comes from what is seen: the deepest drop the eye sees below the feet
            up_high = float(np.tanh(touched.get("seen_drop", 0.0) / 5))
        else:
            up_high = float(np.tanh(max(height - 2.55, 0) / 5))
        if getattr(self, "felt_height", False):
            # (27 Nov 2026, late) lift is felt height: a feeling of being up high that builds while the body stands on
            # something high (about 5 s), and eases back slowly once down (about 12 s). A jump, feet off the ground
            # for a second, hardly moves it: being airborne is carried by the touch and body senses instead.
            if getattr(self, "seen_height", False):
                standing = bool(touched.get("standing", 0.0))     # the body feels itself standing, not its height
            else:
                standing = abs(height - getattr(self, "prev_height", height)) <= 0.05
            f = v.get("lift", 0.0)
            k = (LIFT_UP if standing else 0.0) if up_high > f else LIFT_DOWN
            v["lift"] = f + k * (up_high - f)
            lift = float(v["lift"])
        else:
            lift = up_high
        self.prev_height = height
        # mood (25 Nov 2026): not felt on its own; a slow background (about 80 s) gathered from how the body has
        # been (glow and heat lift it; ache, wariness and exhaustion lower it). It only tints: the eye blurs and the
        # ear dulls when it is low, things look new more readily and wariness eases when it is high.
        # It is measured against the body's own usual (a slow average over about 40 minutes): a life full of
        # ache is not a life of low mood, only an hour worse than usual is.
        lean = v["glow"] + 0.5 * v["heat"] - v["ache"] - 0.5 * v["tension"] - 0.7 * max(0.0, 0.6 - v["stamina"])
        lean -= 0.6 * max(0.0, v.get("hunger", 0.0) - 0.5)          # (29 Nov) a hungry body is in a lower mood
        if getattr(self, "weather", False):                          # (6 Dec) cold and wet lower it, sun lifts it
            lean += -0.6 * v.get("chill", 0.0) - 0.5 * v.get("damp", 0.0) + 0.3 * touched.get("sun", 0.0) * (1 - touched.get("wet", 0.0))
        b = getattr(self, "lean", None)
        if b is None:
            b = self.lean = dict(n=0, mu=lean, var=0.04)
        b["n"] += 1
        a = max(1.0 / b["n"], 1e-4)
        d = lean - b["mu"]
        b["mu"] += a * d
        b["var"] = (1 - a) * b["var"] + a * d * d
        z = d / np.sqrt(b["var"] + 1e-4)
        v["mood"] = v.get("mood", 0.0) + 0.003 * (float(np.tanh(1.5 * z)) - v.get("mood", 0.0))
        now = dict(v, lift=lift)
        true = np.array([float(now.get(name, 0.0)) for name in FELT])
        return true, true + self.r.normal(0, 0.02, len(true))

    # glow as novelty (23 Nov 2026): no goal, only how unlike the present senses are to what has been sensed.
    # Every sense is put on its own lifetime scale; a memory of K remembered moments (prototypes) stands for the
    # familiar; novelty is the distance to the nearest of them, measured against how far that usually is.
    # A moment that is far from all of them is remembered too (replacing the one longest unmet), so the new
    # becomes familiar; a familiar one pulls its nearest memory a little towards itself.
    K = 300

    def belly(self, ev):
        """(30 Nov 2026) What the belly makes felt, as a sense (not the hunger feeling itself): growls, bursts of a
        second or two that come by chance, more often and louder the emptier the stomach; and fullness, the stretch
        of what was just swallowed, which eases within minutes, far faster than the stomach empties."""
        b = self.__dict__.setdefault("bel", dict(left=0, loud=0.0, stretch=0.0))
        h = float(self.v.get("hunger", 0.0))
        b["stretch"] = min(b["stretch"] * STRETCH_FADE + STRETCH_PER_WORTH * float(ev.get("swallowed", 0.0) or 0.0), 1.5)
        if b["left"] <= 0 and self.r.random() < GROWL_EMPTY * h ** GROWL_POWER:
            b["left"] = int(self.r.integers(4, 9))
            b["loud"] = float(np.clip(0.3 + 0.7 * h + self.r.normal(0, 0.1), 0.2, 1.0))
            b["growls"] = b.get("growls", 0) + 1
        growl = 0.0
        if b["left"] > 0:
            b["left"] -= 1
            growl = b["loud"] * (0.8 + 0.2 * self.r.random())
        return [growl, b["stretch"] + self.r.normal(0, 0.02)]

    def _novelty(self, x):
        x = np.asarray(x, float)
        if getattr(self, "nov", None) is None or self.nov["mu"].shape != x.shape:
            self.nov = dict(n=0, mu=x.copy(), var=np.ones_like(x), P=np.zeros((self.K, len(x))),
                            used=np.full(self.K, -1, np.int64), filled=0, dmu=0.0, dvar=0.0, t=0)
        s = self.nov
        s["n"] += 1
        s["t"] += 1
        a = max(1.0 / s["n"], 1e-3)
        d = x - s["mu"]
        s["mu"] += a * d
        s["var"] = (1 - a) * s["var"] + a * d * d
        z = np.clip((x - s["mu"]) / np.sqrt(s["var"] + 1e-4), -4, 4)
        if s["filled"] == 0:
            s["P"][0], s["used"][0], s["filled"] = z, s["t"], 1
            return 0.0
        dist = np.sqrt(((s["P"][:s["filled"]] - z) ** 2).mean(axis=1))
        j = int(np.argmin(dist))
        nv = float(dist[j])
        b = 1.0 / s["n"] if s["n"] < 3000 else 1e-5     # the yardstick: learnt in the first 3000 moments, then
        dd = nv - s["dmu"]                              # nearly fixed, so a familiar island glows less and less
        s["dmu"] += b * dd
        s["dvar"] = (1 - b) * s["dvar"] + b * dd * dd
        sd = max(np.sqrt(s["dvar"]), 1e-3)
        if s["filled"] < self.K or nv > s["dmu"] + sd:
            i = s["filled"] if s["filled"] < self.K else int(np.argmin(s["used"]))
            s["P"][i], s["used"][i] = z, s["t"]
            s["filled"] = min(s["filled"] + 1, self.K)
        else:
            s["P"][j] += 0.05 * (z - s["P"][j])
            s["used"][j] = s["t"]
        if s["n"] < 50:
            return 0.0
        lean = 0.5 - 0.3 * self.v.get("mood", 0.0)          # a high mood finds things new more readily
        return float(np.clip((nv - s["dmu"] - lean * sd) / (1.5 * sd), 0, 1))


def nearest(T, pos):
    return min(T, key=lambda t: np.linalg.norm(np.asarray(t["position"]) - pos)) if T else None


def farther_ahead(T, pos, heading, rng):
    """A thing 10 m or more away, within 60 degrees of the way the body faces (the nearest such); else any far thing."""
    far = [t for t in T if np.linalg.norm((np.asarray(t["position"]) - pos)[[0, 2]]) >= 10]
    if not far:
        return None
    ahead = [t for t in far if abs((np.arctan2(t["position"][2] - pos[2], t["position"][0] - pos[0]) - heading
                                    + np.pi) % (2 * np.pi) - np.pi) < np.pi / 3]
    if ahead:
        return min(ahead, key=lambda t: np.linalg.norm(np.asarray(t["position"]) - pos))
    return far[int(rng.integers(len(far)))]


def data_for(kind, detail, pos, T, rng, heading=0.0):
    ang = 2 * np.pi * detail / 8
    r3 = lambda p: [round(float(v), 2) for v in p]
    if kind in ("MoveTo", "JumpToward"):
        if detail < 8:
            target = pos + 6 * np.array([np.cos(ang), 0, np.sin(ang)])
        elif detail == 8 and T:
            target = np.asarray(nearest(T, pos)["position"])
        elif detail == 10 and (t := farther_ahead(T, pos, heading, rng)) is not None:
            target = np.asarray(t["position"])
        else:
            target = np.asarray(HIGH[int(rng.integers(len(HIGH)))], float)
        return {"position": r3(target)}
    if kind == "Pickup":
        return {"position": nearest(T, pos)["position"] if T else r3(pos)}
    if kind == "Place":
        if detail == 1 and T:
            return {"position": r3(np.asarray(nearest(T, pos)["position"]) + [0, 0.75, 0])}
        return {"position": r3(pos + [1.5, -2.15, 0])}
    if kind == "Throw":
        return {"direction": [round(float(np.cos(ang)), 3), 0.4, round(float(np.sin(ang)), 3)], "speed": 10}
    return {}


def tallest_stack(T):
    P = [np.asarray(t["position"]) for t in T if t["name"].startswith("Block")]
    best = 0
    for p in P:
        col = sorted(q[1] for q in P if np.linalg.norm((q - p)[[0, 2]]) < 0.5)
        run, last = 1, col[0]
        for y in col[1:]:
            run = run + 1 if 0.4 < y - last < 1.1 else run
            last = y
        best = max(best, run)
    return best


# --- the voice (optional): a small language model, never choosing ------------------------------------------------
class Brain:
    """Speaks for the body through ollama. Tries each server in turn ("url=model"); a server that fails is left
    alone for a minute. Works in one background thread with a queue of one: when busy, a new line is dropped,
    so the moment loop never waits."""

    SYSTEM = ("You are the voice of a small being living on an island. You do not know the names of things. "
              "You know only what you are given: anonymous words for what you sense (like E7 or R2), numbered "
              "inner senses that you can or cannot read, and your last acts. Speak in the first person, plainly, "
              "about what it is like right now. You have no sight, hearing, smell or skin that you know of: never "
              "mention wind, breeze, air, sea, water, currents, waves, hum, whisper, light, dark, night sky, sound, rain, stars, "
              "warmth, cold, colours, smells or any object or place. Do not compare things to anything (no 'like'). "
              "Speak only of what you are given: something pressing or easing, rising or settling, a sense you can "
              "or cannot read, an act that worked or that nothing answered, a word that came. Examples: "
              "'Sense 3 presses and I cannot read it; E12 keeps coming.' "
              "'I reached out and nothing answered.' "
              "One short sentence, at most 16 words.")

    def __init__(self, spec, log_path, island):
        self.servers = []
        for item in [s.strip() for s in spec.split(",") if s.strip()]:
            url, _, model = item.partition("=")
            self.servers.append(dict(url=url.rstrip("/"), model=model or "qwen2.5:3b", down_until=0.0))
        self.log_path, self.island = Path(log_path), island
        self.q = queue.Queue(maxsize=1)
        self.lines = []
        threading.Thread(target=self._work, daemon=True).start()

    # (1 Dec 2026) what the voice may not say: things he has no sense of, and a world he cannot know
    BANNED = re.compile(r"\b(wind\w*|breez\w*|air|seas?|water\w*|currents?|waves?|hum|humm\w*|whisper\w*|light\w*|"
                        r"dark\w*|sky|skies|sound\w*|nois\w*|rain\w*|stars?|starr\w*|moon\w*|sun|sunn\w*|warm\w*|"
                        r"cold|cool\w*|colou?rs?|smell\w*|scent\w*|salt\w*|trees?|lea(?:f|ves)|insects?|birds?|"
                        r"night\w*|mist\w*|fog\w*|haz\w*|cloud\w*|ocean\w*|shores?|beach\w*|grass\w*|forest\w*|"
                        r"islands?|blankets?|skin|silen\w*|quiet\w*|peace\w*|calm\w*|dream\w*|like)\b", re.I)

    def ask(self, kind, t, who, prompt, system=None, fallback=None):
        """fallback: a plain line from the same facts, said instead when the model's line breaks the rules."""
        try:
            self.q.put_nowait((kind, t, who, prompt, system or self.SYSTEM, fallback))
        except queue.Full:
            pass

    @classmethod
    def faithful(cls, text, prompt):
        """(1 Dec 2026) A line may name only what it was given: no banned things, no word (like E7) that is not
        in the prompt, no inner sense number that does not exist."""
        if cls.BANNED.search(text):
            return False
        given = set(re.findall(r"\b[A-Z]\d+\b", prompt))
        if any(w not in given for w in re.findall(r"\b[A-Z]\d+\b", text)):
            return False
        return all(1 <= int(n) <= len(FELT) for n in re.findall(r"(?i)sense(?:s)? (\d+)", text))

    def _generate(self, server, prompt, system):
        local = "localhost" in server["url"] or "127.0.0.1" in server["url"]
        body = {"model": server["model"], "prompt": prompt, "system": system, "stream": False, "keep_alive": "30m",
                "options": {"num_predict": 60, "temperature": 0.8, **({"num_thread": 2} if local else {})}}
        req = urllib.request.Request(server["url"] + "/api/generate", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.loads(r.read())["response"].strip()

    def _work(self):
        while True:
            kind, t, who, prompt, system, fallback = self.q.get()
            if prompt is None:                             # nothing to put into words: the plain line, no model
                self._say(dict(t=t, who=who, kind=kind, text=fallback, model="plain", server="", seconds=0.0))
                continue
            for s in self.servers:
                if s["down_until"] > time.time():
                    continue
                t0 = time.time()
                try:
                    text = self._generate(s, prompt, system)
                except Exception as e:
                    s["down_until"] = time.time() + 60
                    continue
                text = " ".join(text.replace("\n", " ").split())[:300]
                ends = [text.rfind(c) for c in ".!?"]
                if max(ends) > 0:                          # a line cut short by the length limit ends at its last full stop
                    text = text[:max(ends) + 1]
                line = dict(t=t, who=who, kind=kind, text=text, model=s["model"], server=s["url"],
                            seconds=round(time.time() - t0, 1))
                if fallback is not None and not self.faithful(text, prompt):
                    line.update(rejected=text, text=fallback, model="plain")
                self._say(line)
                break

    def _say(self, line):
        self.lines.append(line)
        with open(self.log_path, "a") as f:
            f.write(json.dumps(line) + "\n")
        who, text = line["who"], line["text"]
        self.island.chat(f"{who}: {text}" if line["kind"] == "voice" else f"{who} (waking): {text}")


# --- the life -----------------------------------------------------------------------------------------------------
class Life:
    version = 8

    def __init__(self, n_minds=3, day=1200, seed=1, context="felt+senses", version=10, names="ABC"):
        self.version = version   # (30 Nov 2026) 9: the body has no sense of height, and a belly
        use_layout(version)
        self.tension2 = True     # begun with the new tension (older lives get it once, via retune_tension)
        self.glow2 = True        # begun with glow as novelty (older lives get it once, via retune_glow)
        self.drift2 = True       # begun with the quick drift (older lives get it once, via retune_drift)
        self.occasions2 = True   # begun with meanings that count separate occasions
        self.room2 = True        # begun with full word lists that make room in sleep (26 Nov 2026)
        self.recur2 = True       # begun with words made only for what comes back, and meaningful words kept (27 Nov)
        self.body2 = True        # begun with a body that feels its tiredness (27 Nov 2026)
        self.body3 = True        # begun with exhaustion that lingers (27 Nov 2026, evening)
        self.lift2 = True        # begun with lift as felt height (27 Nov 2026, late)
        self.lift3 = True        # begun with felt height that comes at once (28 Nov 2026, afternoon)
        self.food2 = True        # begun with food and hunger (29 Nov 2026)
        self.room3 = True        # begun with vocabularies that may grow to 16x (30 Nov 2026)
        self.soft2 = True        # begun with the soft scale and the eye that sees the land below (28 Nov 2026)
        self.falls2 = True       # begun with landings that hurt by how far the body fell (29 Nov 2026)
        self.day, self.t, self.holding, self.held_id = day, 0, False, None
        self.rng = np.random.default_rng(seed + 77)
        self.inside = Interior(seed)
        if version >= 9:
            self.inside.seen_height = True    # felt height from the seen drop (30 Nov 2026)
        if version >= 13:
            self.inside.weather = True        # chill and damp (6 Dec 2026)
        self.minds = []
        third = round(1 / 3, 4)
        for i in range(n_minds):
            sleep = 0.0 if n_minds == 1 else third
            m = dict(name=names[i], sleep=sleep, waking=sleep, phase=(0.5 + i * sleep) % 1.0, state="awake",
                     col=GroupCollector(SIZES, len(FELT), seed=seed + 1000 * i),
                     mind=SteadyReaders(SIZES, len(FELT), learn="answer", threshold=20.0, seed=seed + 1000 * i,
                                        max_words=list(FIRST_WORDS), radius=[3.0 * np.sqrt(n / 3) for n in SIZES],
                                        answer_by="sense", details=DETAILS, memory=300,
                                        hands=list(HANDS) + (["Talk"] if version >= 12 else []),
                                        doubt_memory=3000, doubt_limit=0.1, adapt=300, adapt_mode="both",
                                        slow_fit=True, context=context, min_occasions=MIN_OCCASIONS),
                     was_read=np.zeros(len(FELT), bool), waking_words=Counter(), waking_read=set())
            m["at"] = [m["col"].felt_index(k) for k in range(len(FELT))]
            for p in m["mind"].parts:
                p.soft = True
            self.minds.append(m)
        self.acts, self.rows, self.notes = [], [], []
        self.eaten = []                       # (moment, worth) of everything swallowed (29 Nov 2026)
        self.said = []                        # (moment, syllable, word) of everything uttered (2 Dec 2026)
        self.seed = seed
        self.queued = None                    # the second half of a compound act (JumpToward's jump)
        self.last_voice = -10 ** 9

    # The lifetime logs (every act and moment) are not part of the saved mind: they grow without end, and pickling
    # them every few minutes stalled the moments more and more (23 Nov 2026). They live in all_acts.jsonl and
    # all_moments.jsonl beside life.pkl; a saved life keeps only the session's own logs, and how many came before.
    def __getstate__(self):
        st = self.__dict__.copy()
        st["acts_before"] = getattr(self, "acts_before", 0) + len(self.acts)
        st["rows_before"] = getattr(self, "rows_before", 0) + len(self.rows)
        st["acts"], st["rows"] = [], []
        return st

    def sound_of(self, m):
        """(2 Dec 2026) The syllable a mind's word sounds as: fixed for each word of each mind, and private to it
        (another mind's words are other words). 0..15: onset * 4 + vowel."""
        mind, w = m["mind"], int(m.get("through", -1))
        if w < 0:
            return int(self.rng.integers(N_ONSETS * N_VOWELS))      # no word yet: a babble
        part = int(np.searchsorted(mind.offsets, w, side="right") - 1)
        local = w - int(mind.offsets[part])
        salt = sum(ord(c) * 131 ** i for i, c in enumerate(m["name"])) + 7919 * getattr(self, "seed", 1)
        return int(((salt * 1000003 + part * 9176 + local) * 2654435761) % 2 ** 32) % (N_ONSETS * N_VOWELS)

    def _word_ids(self, m, limit=6):
        mind = m["mind"]
        ids = []
        for w in mind.words_now():
            if w >= 0:
                part = int(np.searchsorted(mind.offsets, w, side="right") - 1)
                ids.append(f"{LETTERS[part].upper()}{int(w - mind.offsets[part])}")
        return ids[:limit]

    def moment(self, world, senses, last, brain=None):
        # (6 Dec 2026) where the time of a moment goes: the world's answer, the senses and body, the minds, the map, the
        # act; written into the moment's row when it took more than 50 ms
        clock = time.perf_counter
        c0 = clock()
        tm = dict(map=0.0)
        obs = world.observe()
        if list(obs.get("player", {}).get("position") or []) == [0.0, 3.0, 0.0] and hasattr(world, "rejoin"):
            self.bodiless = getattr(self, "bodiless", 0) + 1
            if self.bodiless >= 12:                 # 3 s at exactly (0, 3, 0): the body is gone; join again
                self.bodiless = 0
                try:
                    world.rejoin()
                    self.rejoins = getattr(self, "rejoins", 0) + 1
                    obs = world.observe()
                except Exception:
                    pass
        else:
            self.bodiless = 0
        tm["world"] = clock() - c0
        held_now = (obs.get("player", {}).get("attributes") or {}).get("Holding")
        if held_now is not None and not held_now and self.holding:   # (9 Dec 2026) the world let it go: it slipped,
            self.holding, self.held_id = False, None                     # or it was raised, or it fell
        if self.queued is not None:            # JumpToward: the jump follows the move by one moment
            world.act("Jump", {})
            self.queued = None
        senses.mood = self.inside.v.get("mood", 0.0)
        senses.stamina = self.inside.v.get("stamina", 1.0)
        c1 = clock()
        groups, pos, vel, T, touched = senses(obs, self.holding, self.held_id)
        speed = float(np.linalg.norm(vel[[0, 2]]))
        true, felt = self.inside.step(self.t, last, speed, pos[1], self.holding, touched)
        if getattr(self, "version", 1) >= 14:
            # (13 Dec 2026) how bad the body feels, against its own usual: hunger, chill, damp, ache, tension, and a
            # low mood. The body knows this of itself, as the original engine's distress; the mind gets the one number.
            v = self.inside.v
            vals = [float(v.get(k, 0.0)) for k in DISCOMFORT_FROM] + [-float(v.get("mood", 0.0))]
            st = getattr(self, "disc_stats", None)
            if st is None:
                st = self.disc_stats = [[x, 0.01] for x in vals]
            d = 0.0
            for i, x in enumerate(vals):
                mu, var = st[i]
                d += (x - mu) / np.sqrt(var + 1e-4)
                mu += (x - mu) / DISCOMFORT_SETTLE
                st[i] = [mu, var + ((x - mu) ** 2 - var) / DISCOMFORT_SETTLE]
            self.discomfort = float(d)
            for m in self.minds:
                m["mind"].discomfort = self.discomfort
        belly = None
        if len(SIZES) > len(groups):                       # (30 Nov 2026) the belly, felt as a sense
            belly = self.inside.belly(last)
            groups = groups + [np.asarray(belly, float)]
        senses.growl = float(belly[0]) if belly is not None else 0.0    # (1 Dec 2026) heard by the others, if near
        if len(SIZES) > len(groups):                       # (1 Dec 2026) the eye's glance down, its own words
            groups = groups + [np.asarray(touched.get("below") or [0.0, 20.0], float)]
        if len(SIZES) > len(groups):                       # (2 Dec 2026) listening
            groups = groups + [np.asarray(touched.get("listen") or [0.0] * 10, float)]
        if len(SIZES) > len(groups):                       # (6 Dec 2026) the skin, and the light all around
            groups = groups + [np.asarray(touched.get("skin") or [0.0, 20.0, 0.0], float),
                               np.asarray(touched.get("light") or [1.0, 0.0], float)]
        # the tired body (27 Nov 2026): legs slow and jumps shorten as stamina falls; told to the world only when
        # it has changed noticeably
        vigor = float(np.clip((self.inside.v["stamina"] - VIGOR_FROM) / (VIGOR_TO - VIGOR_FROM), 0, 1))
        if getattr(self, "vigor_sent", None) is None or abs(vigor - self.vigor_sent) > 0.04 \
                or (vigor == 1.0 and self.vigor_sent != 1.0):
            try:
                world.act("Body", {"vigor": round(vigor, 3)})
                self.vigor_sent = vigor
            except Exception:
                pass
        nf = len(FELT)
        c2 = clock()
        tm["senses"] = c2 - c1
        read = np.zeros(nf, bool)
        n_read, n_up = np.zeros(nf, int), 0           # how many minds read each state, of how many awake
        by = ["-"] * nf                                # which vocabulary read each state (first mind that read it)
        request, asker = None, None
        for m in self.minds:
            st = state_at((self.t % self.day) / self.day, m["sleep"], m["waking"], m["phase"])
            mind = m["mind"]
            if st != "asleep" and m["state"] == "asleep":
                unplaced = sum(getattr(p, "crowded", 0) for p in mind.parts)
                gone, _ = mind.housekeeping(merge_dist=0)
                m["unplaced"] = m.get("unplaced", 0) + unplaced
                m["let_go"] = m.get("let_go", 0) + gone
                m["born"] = m.get("born", 0) + sum(getattr(p, "last_born", 0) for p in mind.parts)
                mind.pressure = 0.0
                m["waking_words"], m["waking_read"], m["waking_n"] = Counter(), Counter(), 0
            if st == "asleep" and m["state"] != "asleep":
                mind.pending.clear()
                mind.s_hist.clear()
                if "map" in m:                 # (3 Dec 2026) the map's routes settle as it falls asleep
                    if hasattr(m["map"], "begin_settle"):    # (4 Dec 2026) spread over the sleep, a little a moment
                        m["map"].begin_settle(self.t, mind.alive())
                    else:
                        m["map"].settle(self.t, mind.alive())
            if st == "awake" and m["state"] == "waking" and brain is not None:
                self._night_report(m, brain)
            m["state"] = st
            g, f = m["col"].anonymise(groups, felt)
            if st == "asleep":
                for p in mind.parts:
                    p.sleep_moment(mind.with_intention(f))
                mind.t += 1
                if "map" in m and hasattr(m["map"], "step"):
                    cm = clock()
                    m["map"].step()
                    tm["map"] += clock() - cm
                continue
            if st == "waking":
                r = mind.read(g, f)
                mind.pressure = min(mind.pressure, mind.threshold)
                mind.t += 1
                m["waking_words"].update(self._word_ids(m))
            else:
                req, r = mind.live(g, f)
                if req is not None and request is None:
                    request, asker = req, m
                elif req is not None:
                    mind.pending.pop()
                    mind.requests.pop()
                    mind.outcome(False)
            now = np.zeros(nf, bool)
            for k in range(nf):
                j = m["at"][k]
                now[k] = r[j] >= 0 or r[j + mind.parts[0].nf_in] >= 0
            for k in range(nf):
                if now[k] and by[k] == "-":
                    j = m["at"][k]
                    w = r[j] if r[j] >= 0 else r[j + mind.parts[0].nf_in]
                    by[k] = LETTERS[int(np.searchsorted(mind.offsets, w, side="right") - 1)]
            read |= now
            n_read += now
            n_up += 1
            if "map" in m:                     # (3 Dec 2026) watched only: which word began, which read
                cm = clock()
                m["map"].observe(self.t, mind.words_now(), r, pos)
                tm["map"] += clock() - cm
            if len(SIZES) > 8:                 # (2 Dec 2026) the word it reads through now, whose sound Talk utters
                through = Counter()
                for k in range(nf):
                    if now[k]:
                        j = m["at"][k]
                        through[int(r[j] if r[j] >= 0 else r[j + mind.parts[0].nf_in])] += 1
                m["through"] = through.most_common(1)[0][0] if through else mind.words_now()[0]
            if st == "waking":
                if not isinstance(m.get("waking_read"), Counter):
                    m["waking_read"], m["waking_n"] = Counter(), 0
                m["waking_read"].update(m["at"][k] + 1 for k in range(nf) if now[k])
                m["waking_n"] = m.get("waking_n", 0) + 1
            begun = [k for k in range(nf) if now[k] and not m["was_read"][k]]
            if brain is not None and st == "awake" and begun and self.t - self.last_voice >= 80:
                self._voice(m, begun, now, brain)
            elif brain is not None and st == "awake" and self.t - self.last_voice >= 480:
                z = mind.parts[0].fnorm.z(np.asarray(f, float))[:nf]      # what it feels, in its own scale
                unread = [j for j in range(nf) if not now[[k for k in range(nf) if m["at"][k] == j][0]]]
                if unread:
                    j = max(unread, key=lambda j: abs(z[j]))
                    self._restless(m, j, now, brain)
            m["was_read"] = now
        c3 = clock()
        tm["minds"] = c3 - c2 - tm["map"]
        ev = {"kind": None, "done": False, "refused": False, "on_top": False}
        if request is not None:
            kind, detail = request
            data = data_for(kind, detail, pos, T, self.rng, senses.heading) if kind != "Talk" else {}
            target = nearest(T, pos) if kind == "Pickup" and T else None
            if kind in ("MoveTo", "JumpToward"):
                senses.asked = (min(6.0, float(np.linalg.norm((np.asarray(data["position"]) - pos)[[0, 2]]))), pos.copy())
            held = self.holding
            if kind == "Talk":                 # (2 Dec 2026) the voice is the body's own: the world is not asked
                senses.said, senses.said_left, senses.said_new = self.sound_of(asker), TALK_MOMENTS, True
                self.said.append((self.t, senses.said, asker.get("through", -1)))
                out = {"player": {"attributes": {"LastActionResult": "TalkSuccess"}}}
            else:
                out = world.act("MoveTo" if kind == "JumpToward" else kind, data)
            if kind == "JumpToward":
                self.queued = True
            res = str(out.get("player", {}).get("attributes", {}).get("LastActionResult", ""))
            refused = res.startswith(kind) and "Failed" in res
            if kind == "Pickup" and res == "PickupSuccess":
                self.holding = True
                self.held_id = target["id"] if target else None
            if kind in ("Place", "Throw") and res == kind + "Success":
                self.holding = False
                self.held_id = None
            swallowed = 0.0
            if kind == "Eat" and res == "EatSuccess":       # (29 Nov 2026) the world says only what it was worth
                swallowed = float(out.get("player", {}).get("attributes", {}).get("Swallowed", 0.0) or 0.0)
                self.eaten.append((self.t, swallowed))
                if self.holding:
                    self.holding, self.held_id = False, None
            asker["mind"].outcome(not refused)
            self.acts.append(dict(t=self.t, day=self.t // self.day, tick=self.t % self.day, kind=kind, detail=detail,
                                  refused=refused, result=res if res.startswith(kind) else "", who=asker["name"],
                                  y=round(float(pos[1]), 2), airborne=bool(vel[1] > 0.5),
                                  holding_before=held, in_reach=int(groups[1][0]),
                                  **({"what": (target.get("attributes") or {}).get("ItemColorName")}
                                     if kind == "Pickup" and target else {}),
                                  **({"tug": round(float(obs.get("player", {}).get("attributes", {}).get("PlankTug", 0) or 0), 2)}
                                     if held else {}),
                                  inputs=["MoveTo", "Jump"] if kind == "JumpToward" else [] if kind == "Talk" else [kind],
                                  **({"syllable": senses.said, "word": int(asker.get("through", -1))}
                                     if kind == "Talk" else {})))
            ev = {"kind": kind, "done": not refused, "refused": refused, "swallowed": swallowed,
                  "on_top": kind == "Place" and detail == 1 and res == "PlaceSuccess"}
        self.rows.append(dict(t=self.t, x=round(float(pos[0]), 2), y=round(float(pos[1]), 2), z=round(float(pos[2]), 2),
                              read=[int(v) for v in read], states="".join(STATE[m["state"]] for m in self.minds),
                              stack=tallest_stack(T) if self.t % 20 == 0 else None,
                              things_max_y=round(float(max([t["position"][1] for t in T] or [0])), 2),
                              heard=round(float(groups[4][0]), 2), jolt=round(float(touched["jolt"]), 2),
                              read_n=[int(v) for v in n_read], by="".join(by), up=n_up, mood=round(float(self.inside.v["mood"]), 3),
                              **({"disc": round(float(self.discomfort), 2)} if hasattr(self, "discomfort") else {}),
                              felt_true=[round(float(v), 3) for v in true],
                              **({"belly": [round(float(v), 2) for v in belly]} if belly is not None else {}),
                              **({"voice": [round(float(v), 2) for v in touched["voice"]],
                                  # (4 Dec 2026) the hearer's listen word now, for the talk question (where a heard
                                  # syllable lands in the hearer's map); one per mind, -1 when asleep
                                  "lw": [int(m["mind"].words_now()[8]) if m["state"] != "asleep" else -1
                                         for m in self.minds]}
                                 if len(SIZES) > 8 and any(touched["voice"]) else {}),
                              # (6 Dec 2026) the sky and the skin: light, sun, rain, wet, skin warmth
                              **({"wx": [round(float(senses.sky["light"]), 2), round(float(senses.sky["sun"]), 2),
                                         round(float(senses.sky["rain"]), 2), round(float(touched["wet"]), 2),
                                         round(float(touched["skin_t"]), 1), int(getattr(senses, "roofed", False))]}
                                 if getattr(senses, "sky", None) and touched.get("skin_t") is not None else {})))
        tm["act"] = clock() - c3
        total = clock() - c0
        if total > 0.05:
            self.rows[-1]["ms"] = {k: round(v * 1000, 1) for k, v in tm.items()}
        self.t += 1
        return ev

    def _recent(self, who, n=3):
        mine = [a for a in self.acts if a["who"] == who][-n:]
        return ", ".join(f"{a['kind']} ({'nothing happened' if a['refused'] else 'it worked'})" for a in mine) or "none yet"

    def _voice(self, m, begun, now, brain):
        self.last_voice = self.t
        nums = lambda ks: ", ".join(str(m["at"][k] + 1) for k in ks)
        reading = [k for k in range(len(FELT)) if now[k]]
        prompt = (f"Words you sense now: {', '.join(self._word_ids(m)) or 'none'}.\n"
                  f"You have just begun to read inner sense {nums(begun)}. "
                  f"Inner senses you can read now: {nums(reading) or 'none'}; the others you cannot read.\n"
                  f"Your last acts: {self._recent(m['name'])}.\nSay one short sentence.")
        brain.ask("voice", self.t, m["name"], prompt, fallback=f"I begin to read inner sense {nums(begun)}.")

    def _restless(self, m, j, now, brain):
        """Nothing recognised for a while: the inner sense pressing hardest, unread (j is its own number - 0)."""
        self.last_voice = self.t
        reading = ", ".join(str(m["at"][k] + 1) for k in range(len(FELT)) if now[k]) or "none"
        prompt = (f"Words you sense now: {', '.join(self._word_ids(m)) or 'none'}.\n"
                  f"Inner sense {j + 1} presses on you, and you cannot read it. Inner senses you can read now: {reading}.\n"
                  f"Your last acts: {self._recent(m['name'])}.\nSay one short sentence.")
        brain.ask("voice", self.t, m["name"], prompt, fallback=f"Inner sense {j + 1} presses, and I cannot read it.")

    def _night_report(self, m, brain):
        words = ", ".join(w for w, _ in m["waking_words"].most_common(8)) or "none"
        wr, n = m["waking_read"], max(1, m.get("waking_n", 0)) if isinstance(m["waking_read"], Counter) else 1
        wr = wr if isinstance(wr, Counter) else Counter()
        clear = [k for k in sorted(wr) if wr[k] / n >= 0.25]
        glimpsed = [k for k in sorted(wr) if 0 < wr[k] / n < 0.25]
        reads = (f"You could read inner sense {', '.join(map(str, clear))} for much of it. " if clear else
                 "You could read no inner sense for long. ")
        reads += (f"Inner sense {', '.join(map(str, glimpsed))} you read only for a moment. " if glimpsed else "")
        # (1 Dec 2026) about waking, not about "the night": the word pulled the small model into moons and seas.
        # With nothing to tell, no model at all: a plain line.
        plain = (f"While waking, {words} came most. " if words != "none" else "While waking, no word came. ") + \
                (f"I could read inner sense {', '.join(map(str, clear))} for long." if clear else
                 "I could read no inner sense for long.")
        if words == "none" and not clear and not glimpsed:
            brain.ask("night", self.t, m["name"], None, fallback=plain)
            return
        prompt = (f"You have just woken. While waking, these words came to you most: {words}. {reads}"
                  "The other inner senses you could not read at all.\n"
                  "Say in one or two short sentences what came while you were waking: which words came, which inner "
                  "senses you could or could not read. Nothing else.")
        system = Brain.SYSTEM.replace("One short sentence, at most 16 words.", "One or two short sentences, at most 30 words.")
        brain.ask("night", self.t, m["name"], prompt, system, fallback=plain)


MIN_OCCASIONS = 5      # a meaning reads only after it has been met on 5 separate occasions (24 Nov 2026)
GROW = 16           # (28 Nov 2026) a vocabulary may grow to this many times its first size, for what keeps coming back
                    # (30 Nov 2026: was 4; body, reach and hear were full with 80-160 recurring things waiting unnamed)
ROOM = 0.1             # (26 Nov 2026) a full word list no longer stretches a word over something unlike it: that
                       # moment goes unnamed, and in sleep the words heard longest ago (over ~20 min) make room,
                       # up to a tenth of the list
BREATH_FROM = 0.92     # (27 Nov 2026) below this stamina the breath is heard,
BREATH_LOUD = 6.0      # about as loud as a block landing nearby when quite tired (stamina 0.62)
VIGOR_FROM, VIGOR_TO = 0.3, 0.9   # stamina at which the legs are weakest / back to full: vigor 0..1
LIFT_UP, LIFT_DOWN = 0.25, 0.02   # felt height comes within about 1 s of standing high (28 Nov; was 0.05, ~5 s),
                                  # eases back over about 12 s once down
LIFT_MEAN, LIFT_SD, LIFT_DEV_SD = 0.084, 0.148, 0.134  # felt height replayed on the 28 Nov morning run
FALL_SOFT, FALL_SCALE, FALL_MAX = 4.0, 4.0, 4.0   # (29 Nov) a fall hurts beyond 4 m, one step per 4 m more, at most 4
FAR_STEPS = (2.0, 4.0, 6.0, 8.0, 11.0, 14.0, 18.0)   # (28 Nov) how far out the eye looks for the land below
FAR_DEEP = 25.0                                     # the deepest fall the eye tells apart
GROWL_EMPTY, GROWL_POWER = 0.025, 2.6   # (30 Nov) chance a growl starts per moment: 0.025 * hunger^2.6 (about every
                                        # 10 s when empty, once a minute half empty, hardly ever when full)
STRETCH_PER_WORTH, STRETCH_FADE = 3.0, 0.997   # (30 Nov) a swallow stretches the belly at once; it eases in minutes
REST_STILL, REST_ALWAYS = 0.0055, 0.0016  # (27 Nov, evening) recovery per moment when still / always (was .008/.002)
STOMACH_START, STOMACH_EMPTIES = 0.6, 4800       # (29 Nov) a full stomach is empty in about 20 minutes
HUNGER_MEAN, HUNGER_SD, HUNGER_DEV_SD = 0.5, 0.25, 0.1   # a first guess at hunger's usual level, for its scale
RECUR = 3              # (27 Nov 2026) ...but only for something unlike every word that came back on 3 separate
                       # occasions; a word carrying a meaning away from the usual is never let go for being quiet
GLOW_MEAN, GLOW_SD, GLOW_DEV_SD = 0.09, 0.16, 0.16     # measured on a 12-minute test life
OTHER_SIZE = [1.6, 5.1, 1.6]   # (1 Dec 2026) another body, as the eye and touch take it: about its real size
OTHER_COLOR = [0.86, 0.88, 0.9]
BODY_THUD = 0.6        # a body landing at 10 m/s is heard about as loud as a block landing nearby
GROWL_HEARD = 4.0      # another's growl: about as loud as one's own tired breath at 1 m, hardly heard beyond 8 m
# (6 Dec 2026) the sky, for the thirteenth life: the same for every body, wherever it is, at the same moment. The world
# gives only physical things: how much light there is, how much of it comes straight from the sun, rain falling, the
# air's warmth. A world day is 30 minutes (dawn at its start); the minds keep their own rhythm of sleep. Clouds come
# and go with no fixed rhythm (a sum of slow waves of 3 to 89 minutes); rain falls when they are thickest, about a
# quarter of the time, in spells of a few minutes. It follows from the moment alone, so nothing needs saving.
SKY_DAY = 7200
_SKY_R = np.random.default_rng(13013)
CLOUD_PERIODS = np.array([3, 5, 8, 13, 21, 34, 55, 89]) * 240.0
CLOUD_AMP = CLOUD_PERIODS ** 0.5
CLOUD_PHASE = _SKY_R.uniform(0, 2 * np.pi, len(CLOUD_PERIODS))
RAIN_FROM = 0.83


def sky_at(t):
    from math import erf
    e = float(np.sin(2 * np.pi * (t % SKY_DAY) / SKY_DAY))                   # the sun's height, -1..1
    x = float((CLOUD_AMP * np.sin(2 * np.pi * t / CLOUD_PERIODS + CLOUD_PHASE)).sum()
              / np.sqrt((CLOUD_AMP ** 2).sum() / 2))
    c = 0.5 * (1 + erf(x / np.sqrt(2)))                                     # cloud, 0..1
    rain = float(np.clip((c - RAIN_FROM) / 0.12, 0, 1))
    clear = 0.05 + 0.95 * float(np.clip((e + 0.1) / 0.4, 0, 1))             # dusk and dawn are short
    return dict(light=clear * (1 - 0.55 * c), sun=float(np.clip(e, 0, 1)) * (1 - c) ** 1.5, rain=rain,
                air=13.0 + 9.0 * float(np.clip(e, -0.2, 1)) - 5.0 * rain)


# the skin (6 Dec 2026): rain wets it (soaked in some 15 s of steady rain), it dries in some 3 minutes, faster in sun;
# it warms toward the air, with the sun on it and with moving, and wet skin is cooled by the water on it (about 30 s)
WET_IN, DRY_BASE, DRY_SUN = 0.02, 0.0015, 0.004
SKIN_SUN, SKIN_MOVE, SKIN_WET, SKIN_SETTLE = 8.0, 3.0, 6.0, 120.0
# chill: the body cooled through, following the skin slowly (some 2 minutes); felt below 18 on the skin's scale.
# damp: the discomfort of wet skin, felt within seconds. Chill slows rest and drains a little; both lower the mood,
# sun on dry skin lifts it a little.
CORE_SETTLE, CHILL_FROM, CHILL_SCALE = 480.0, 18.0, 14.0
EYE_DARK = 0.35        # in the dark the eye sees about a third as far, and more vaguely



def talk_report(A, R):
    """(2 Dec 2026) How often the body uttered, and how often it heard itself and others."""
    talks = [a for a in A if a["kind"] == "Talk"]
    if not talks and not any("voice" in r for r in R):
        return None
    hours = max(len(R) * MOMENT / 3600, 1e-9)
    own = [r["voice"][0] > 0 for r in R if "voice" in r]
    other = [r["voice"][1] for r in R if "voice" in r and r["voice"][1] > 0]
    return {"uttered": len(talks), "per_hour": round(len(talks) / hours, 1),
            "share_of_acts": round(len(talks) / max(len(A), 1), 3),
            "moments_hearing_itself": round(sum(own) / max(len(R), 1), 4),
            "moments_hearing_others": round(len(other) / max(len(R), 1), 4),
            "others_loudness_mean": round(float(np.mean(other)), 3) if other else None}


def belly_report(R, F):
    """(30 Nov 2026) Growls started per hour, by how hungry he was, and how full the belly felt on average."""
    rows = [(r["belly"], f) for r, f in zip(R, F) if "belly" in r]
    if len(rows) < 2:
        return None
    kh = FELT.index("hunger")
    out = {}
    for lo, hi in [(0, 0.3), (0.3, 0.6), (0.6, 0.8), (0.8, 9)]:
        idx = [i for i, (b, f) in enumerate(rows) if lo <= f[kh] < hi]
        starts = sum(1 for i in idx if i > 0 and rows[i][0][0] > 0 and rows[i - 1][0][0] == 0)
        hours = len(idx) * MOMENT / 3600
        out[f"growls_per_hour_hunger_{lo}-{hi if hi < 9 else 1}"] = round(starts / hours, 1) if hours > 0.01 else None
    out["fullness_mean"] = round(float(np.mean([b[1] for b, f in rows])), 3)
    return out

def retune(life, name, mean, sd, dev_sd, note):
    """An inner state changed its nature. What every reader had learned of the old one is forgotten, once: its
    meanings, and its normal level and spread (a lifetime of the old state would make every new value look
    impossible). Everything else (words, other meanings, the wanting) is kept."""
    k = FELT.index(name)
    for m in life.minds:
        perm, gain, off = m["col"].felt
        c = int(list(perm).index(k))
        g = abs(float(gain[c]))
        for p in m["mind"].parts:
            cols = [c] + ([p.nf_in + c] if p.nf > p.nf_in else [])
            for arr in (p.cnt, p.mean, p.m2, p.dn, p.dmean, p.dvar):
                arr[:, :, cols] = 0.0
            if getattr(p, "lt_mean", None) is not None and hasattr(p, "lt_used"):
                p.lt_used[:, :, cols] = False
            for norm, mu, spread in ((p.fnorm, mean * float(gain[c]) + float(off[c]), sd * g), (p.anorm, 0.0, dev_sd * g)):
                if norm.n > 1:
                    norm.mean[c] = mu
                    norm.m2[c] = (norm.n - 1) * spread ** 2
            if p.base is not None:
                p.base[c] = mean * float(gain[c]) + float(off[c])
    life.notes.append((life.t, f"{name} changed its nature: its old meanings and scale forgotten"))
    print(note, flush=True)


def retune_tension(life, mean=0.14, sd=0.19, dev_sd=0.17):
    """Tension (22 Nov 2026, evening) goes with a drop close by or things moving about. A new life starts with
    life.tension2 already set."""
    retune(life, "tension", mean, sd, dev_sd,
           "Tension now goes with drops and moving things: what the readers knew of the old tension is forgotten.")
    life.tension2 = True


def retune_drift(life, mean=0.0, sd=0.18, dev_sd=0.18):
    """Drift (24 Nov 2026) is as quick as the real states: what the readers took it to mean is forgotten once."""
    life.inside.v["drift"] = 0.0
    retune(life, "drift", mean, sd, dev_sd,
           "Drift is now quick (seconds, not minutes): what the readers made of it is forgotten.")
    life.drift2 = True


def retune_glow(life, mean=GLOW_MEAN, sd=GLOW_SD, dev_sd=GLOW_DEV_SD):
    """Glow (23 Nov 2026) is novelty, no longer building or the ring. A new life starts with life.glow2 set."""
    retune(life, "glow", mean, sd, dev_sd,
           "Glow is now novelty (the unfamiliar sensed): what the readers knew of the old glow is forgotten.")
    life.glow2 = True


def retune_lift(life, mean=LIFT_MEAN, sd=LIFT_SD, dev_sd=LIFT_DEV_SD):
    """Lift (27 Nov 2026, late) is felt height, slow, no longer the body's height moment by moment."""
    life.inside.v["lift"] = 0.0
    retune(life, "lift", mean, sd, dev_sd,
           "Lift is now felt height (builds while up high, eases back slowly): what the readers knew of it is forgotten.")
    life.lift2 = True


def extend_for_food(life):
    """(29 Nov 2026) A life begun before food and hunger is extended to them, once: every mind gets a new felt column
    (hunger, empty, just before drift, where the body now reports it) and a new hand (Eat, untried). Everything
    already known keeps its value; hunger starts unknown, with a first guess at its scale."""
    k_new = FELT.index("hunger")
    for i, m in enumerate(life.minds):
        mind, col = m["mind"], m["col"]
        perm, gain, off = col.felt
        r = np.random.default_rng(29_11 + i)
        col.felt = (np.r_[[p if p < k_new else p + 1 for p in perm], k_new],
                    np.r_[gain, r.choice([-1, 1]) * r.uniform(0.3, 5.0)], np.r_[off, r.uniform(-10, 10)])
        old_nf_in = mind.parts[0].nf_in
        for p in mind.parts:
            p.add_felt()                                   # the new column comes last among the felt levels
        mind.nf = mind.parts[0].nf
        mind.n_body += 1
        mind.n_in += 1
        mind.W = np.insert(mind.W, old_nf_in, 0.0, axis=1)     # the wanting: the new state, before the senses
        if np.ndim(getattr(mind, "last_fit", None)) and len(mind.last_fit) == 2 * old_nf_in:
            mind.last_fit = np.insert(np.insert(mind.last_fit, old_nf_in, np.inf), 2 * old_nf_in + 1, np.inf)
        mind.hands.append("Eat")
        mind.details["Eat"] = DETAILS["Eat"]
        for name in ("intent", "surprise", "stopped", "habit_felt", "doing"):
            if isinstance(getattr(mind, name, None), np.ndarray):
                setattr(mind, name, np.r_[getattr(mind, name), 0.0])
        d = r.normal(size=mind.habit_sign_dir.shape[1])
        mind.habit_sign_dir = np.vstack([mind.habit_sign_dir, d / np.linalg.norm(d)])
        mind.W = np.vstack([mind.W, np.zeros(mind.W.shape[1])])
        mind.pending, mind.delayed = [], []
        m["was_read"] = np.zeros(len(FELT), bool)
        m["at"] = [col.felt_index(k) for k in range(len(FELT))]
    v = life.inside.v
    v["stomach"], v["hunger"] = STOMACH_START, 1.0 - STOMACH_START
    life.inside.hungry = True
    retune(life, "hunger", HUNGER_MEAN, HUNGER_SD, HUNGER_DEV_SD,
           "Food and hunger: things to eat lie about, the body has a stomach, and the minds a new feeling (hunger, "
           "unknown yet) and a new hand (Eat, untried). Everything else they knew is kept.")
    for m in life.minds:                    # the adapting baseline of the new column starts at its usual level
        for p in m["mind"].parts:
            if p.base is not None:
                p.base[m["at"][k_new]] = 0.0
    life.food2 = True


def retune_lift3(life):
    """Felt height comes at once (28 Nov 2026): what the readers learned of the slow one is forgotten."""
    retune(life, "lift", LIFT_MEAN, LIFT_SD, LIFT_DEV_SD,
           "Felt height now comes within a second of standing high: what the readers knew of it is forgotten.")
    life.lift2 = life.lift3 = True


def make_believe(F, RD):
    """Reading the noise channel (drift), which is linked to nothing. Measured like the other states: when it is away
    from its usual level (more than one standard deviation: a meaning given to noise, the make-believe proper), and
    when it sits at its usual level (a reading of "nothing unusual", which any steady channel allows)."""
    if not len(F):
        return None
    d = F[:, -1]
    away = np.abs(d - d.mean()) > d.std()
    r = RD[:, -1]
    return {"read_when_away": round(float(r[away].mean()), 3) if away.any() else None,
            "read_when_usual": round(float(r[~away].mean()), 3) if (~away).any() else None,
            "read_overall": round(float(r.mean()), 3)}


def top_share(A, span=7200):
    """For each half hour (7200 moments): the share of its intentions that went to its most chosen hand.
    About 0.3 is a varied mind; near 1.0 is one hand only (as in the runaway wanting)."""
    halves = {}
    for x in A:
        halves.setdefault((x["t"] - A[0]["t"]) // span, []).append(x["kind"])
    return [round(max(Counter(v).values()) / len(v), 2) for _, v in sorted(halves.items())]


# --- the observer's report ------------------------------------------------------------------------------------------
def up_to_date(r):
    """A logged moment from before hunger (29 Nov 2026) gets an empty place for it, so old and new moments line up."""
    k = FELT.index("hunger")
    if len(r.get("felt_true", [])) == len(FELT) - 1:
        for key, fill in (("felt_true", 0.0), ("read", 0), ("read_n", 0)):
            if key in r:
                r[key] = r[key][:k] + [fill] + r[key][k:]
        if "by" in r:
            r["by"] = r["by"][:k] + "-" + r["by"][k:]
    return r


def report(life, a0=0, m0=0):
    from elemer_playground import recurrence, entropy     # the signatures of the toy-world playground
    A, R = life.acts[a0:], life.rows[m0:]
    n = len(R)
    kinds = Counter(a["kind"] for a in A)
    succ = Counter(a["kind"] for a in A if a["result"] == a["kind"] + "Success")
    third = max(1, len(A) // 3)
    ref = lambda xs: round(float(np.mean([a["refused"] for a in xs])), 3) if xs else None
    pairs = [(a["kind"], b["kind"]) for a, b in zip(A, A[1:])]
    base = sum((v / len(A)) ** 2 for v in kinds.values()) if A else 0
    empty = lambda k: [a for a in A if a["kind"] == k]
    F = np.array([r["felt_true"] for r in R]) if R else np.zeros((0, len(FELT)))
    RD = np.array([r["read"] for r in R]) if R else np.zeros((0, len(FELT)))
    read_active = {}
    for k, f in enumerate(FELT[:-1]):
        on = np.array([ACTIVE[f](v) for v in F[:, k]]) if len(F) else np.zeros(0, bool)
        read_active[f] = dict(active_moments=int(on.sum()), read_when_active=round(float(RD[on, k].mean()), 3) if on.any() else None,
                              read_when_quiet=round(float(RD[~on, k].mean()), 3) if (~on).any() else None)
    # agreement (25 Nov 2026): of the moments a state was read while at least two minds were awake, the share in
    # which at least two of them read it. Make-believe in one mind is rarely shared by another.
    agree = {}
    if R and "read_n" in R[-1]:
        NR = np.array([r.get("read_n", [0] * len(FELT)) for r in R]); UP = np.array([r.get("up", 0) for r in R])
        for k, f in enumerate(FELT):
            sel = (UP >= 2) & (NR[:, k] >= 1)
            agree[f] = round(float((NR[sel, k] >= 2).mean()), 3) if sel.any() else None
    # lift, split (25 Nov 2026): read while in the air (a jump) and while perched up high (standing on something)
    lift_split = None
    if len(F) > 1:
        Y = np.array([r["y"] for r in R]); dY = np.abs(np.r_[0.0, np.diff(Y)])
        on = F[:, FELT.index("lift")] > 0.1
        air, perch = on & (dY > 0.05), on & (dY <= 0.05)
        k = FELT.index("lift")
        lift_split = {"in_air_moments": int(air.sum()), "read_in_air": round(float(RD[air, k].mean()), 3) if air.any() else None,
                      "perched_moments": int(perch.sum()), "read_perched": round(float(RD[perch, k].mean()), 3) if perch.any() else None}
    # (28 Nov 2026) how deep states are read: lift and tiredness by band, and which vocabulary reads lift
    depth = None
    if len(F) > 1:
        kl, ks = FELT.index("lift"), FELT.index("stamina")
        band = lambda k, lo, hi: (lambda s: round(float(RD[s, k].mean()), 3) if s.sum() > 20 else None)(
            (F[:, k] >= lo) & (F[:, k] < hi))
        depth = {"lift_0.1-0.3": band(kl, 0.1, 0.3), "lift_above_0.3": band(kl, 0.3, 9),
                 "tired_0.6-0.8": band(ks, 0.6, 0.8), "tired_below_0.6": band(ks, -9, 0.6)}
        BY = [r["by"][kl] for r in R if "by" in r and r["by"][kl] != "-"]
        if BY:
            depth["lift_read_by"] = {SENSE_NAMES[LETTERS.index(c)]: round(BY.count(c) / len(BY), 3) for c in sorted(set(BY))}
        # (30 Nov 2026) hunger by band too, and which vocabulary reads it
        kh_ = FELT.index("hunger")
        depth.update({"hunger_0.3-0.6": band(kh_, 0.3, 0.6), "hunger_0.6-0.8": band(kh_, 0.6, 0.8),
                      "hunger_above_0.8": band(kh_, 0.8, 9)})
        BYH = [r["by"][kh_] for r in R if "by" in r and r["by"][kh_] != "-"]
        if BYH:
            depth["hunger_read_by"] = {SENSE_NAMES[LETTERS.index(c)]: round(BYH.count(c) / len(BYH), 3)
                                       for c in sorted(set(BYH))}
    eats = [a for a in A if a["kind"] == "Eat"]
    kh = FELT.index("hunger")
    eating = {"tries": len(eats), "eaten": sum(a["result"] == "EatSuccess" for a in eats),
              "per_hour": round(sum(a["result"] == "EatSuccess" for a in eats) / max(n * MOMENT / 3600, 1e-9), 1),
              "hunger_mean": round(float(F[:, kh].mean()), 3) if len(F) and F.shape[1] > kh else None,
              "hunger_above_0.8": round(float((F[:, kh] > 0.8).mean()), 3) if len(F) and F.shape[1] > kh else None}
    MD = np.array([r["mood"] for r in R if "mood" in r])
    mood = {"mean": round(float(MD.mean()), 3), "sd": round(float(MD.std()), 3),
            "share_low": round(float((MD < -0.3).mean()), 3), "share_high": round(float((MD > 0.3).mean()), 3)} if len(MD) else None
    stacks = [r["stack"] for r in R if r["stack"] is not None]
    rec = recurrence([dict(a, day=a["t"] // 400) for a in A], np.random.default_rng(0)) if len(A) > 10 else (None,) * 3
    lag = [r.get("lag", 0) for r in R]
    return {
        "moments": n, "minutes": round(n * MOMENT / 60, 1), "intentions": len(A),
        "intentions_per_minute": round(len(A) / max(n * MOMENT / 60, 1e-9), 1),
        "kinds": dict(kinds), "successes": dict(succ),
        "refused": ref(A), "refused_first_third": ref(A[:third]), "refused_last_third": ref(A[-third:]),
        "throws_with_empty_hands":
            (round(float(np.mean([a["result"] == "ThrowFailed:EmptyHands" for a in empty("Throw")])), 3) if empty("Throw") else None),
        "places_with_empty_hands":
            (round(float(np.mean([a["result"] == "PlaceFailed:EmptyHands" for a in empty("Place")])), 3) if empty("Place") else None),
        "pickups_out_of_reach":
            (round(float(np.mean([a["result"] == "PickupFailed:OutOfRange" for a in empty("Pickup")])), 3) if empty("Pickup") else None),
        "jump_share": round((kinds["Jump"] + kinds["JumpToward"]) / max(len(A), 1), 3),
        "top_hand_share_by_half_hour": top_share(A),
        "kind_entropy_bits": round(entropy(kinds), 3),
        "runs_ratio": round(float(np.mean([x == y for x, y in pairs]) / base), 3) if pairs and base else None,
        "recurring_motifs": rec[0], "recurrence_excess": rec[1], "motif_variation": rec[2],
        "max_height": max(r["y"] for r in R) if R else None,
        "share_of_time_high_up": round(float(np.mean([r["y"] > 4.5 for r in R])), 3) if R else None,
        "tallest_stack": max(stacks) if stacks else None,
        "highest_thing_y": max(r["things_max_y"] for r in R) if R else None,
        "distance_walked": round(float(sum(np.hypot(b["x"] - a["x"], b["z"] - a["z"]) for a, b in zip(R, R[1:]))), 1),
        "reading": read_active,
        "drift_read_make_believe": make_believe(F, RD),
        "minds_agree": agree or None,
        "lift_split": lift_split,
        "depth": depth,
        "eating": eating,
        "acting": acting_report(life, A, R),
        "belly": belly_report(R, F),
        "talk": talk_report(A, R),
        "mood": mood,
        "read_by": dict(Counter(a["who"] for a in A)),
        "words_alive": {m["name"]: int(m["mind"].alive().sum()) for m in life.minds},
        "map": {m["name"]: m["map"].summary(m["mind"].offsets, LETTERS, m["mind"].alive(),
                                            R[0]["t"] if R else 0) for m in life.minds if "map" in m} or None,
        "vocabulary_sizes": {m["name"]: {SENSE_NAMES[i]: int(p.max_words) for i, p in enumerate(m["mind"].parts)}
                             for m in life.minds},
        # (30 Nov 2026) recurring things still without a word (met on RECUR or more occasions), per vocabulary
        "waiting_for_a_word": {m["name"]: {SENSE_NAMES[i]: int((p.cand_used & (p.cand_occ >= p.recur)).sum())
                                           if getattr(p, "cand_c", None) is not None else 0
                                           for i, p in enumerate(m["mind"].parts)} for m in life.minds},
        "words_let_go": {m["name"]: int(m.get("let_go", 0)) for m in life.minds},
        "moments_unnamed": {m["name"]: int(m.get("unplaced", 0)) for m in life.minds},
        "words_born_from_unnamed": {m["name"]: int(m.get("born", 0)) for m in life.minds},
        "moment_lag_ms": {"mean": round(float(np.mean(lag)), 1), "p95": round(float(np.percentile(lag, 95)), 1),
                          "p99": round(float(np.percentile(lag, 99)), 1), "max": round(float(np.max(lag)), 1),
                          "over_100": int(np.sum(np.asarray(lag) > 100)),
                          "gc_ms_total": round(float(sum(r.get("gc", 0) for r in R)), 1)} if lag else None,
        "slow_moments": slow_parts(R),
        "weather": weather_report(R),
    }


def acting_report(life, A, R):
    """(13 Dec 2026) What the hands did, and what taught them: the teacher (relief arm), the share of each kind of act,
    eating when hungry with something in reach against eating when fed, and the relief that followed each kind."""
    if not A:
        return None
    hunger = {r["t"]: r["felt_true"][FELT.index("hunger")] for r in R if len(r.get("felt_true", [])) == len(FELT)}
    kinds = Counter(a["kind"] for a in A)
    def eat_share(rows):
        return (round(sum(a["kind"] == "Eat" for a in rows) / len(rows), 3), len(rows)) if rows else (None, 0)
    hungry = [a for a in A if a["t"] in hunger and hunger[a["t"]] > 0.6 and a.get("in_reach", 0) > 0]
    fed = [a for a in A if a["t"] in hunger and hunger[a["t"]] < 0.4]
    (h, nh), (f, nf) = eat_share(hungry), eat_share(fed)
    out = {"teacher": {"on": "answer + relief", "shuffled": "answer + relief at random", None: "answer"}
           .get(getattr(life.minds[0]["mind"], "relief_arm", None), "answer"),
           "kinds": {k: round(v / len(A), 3) for k, v in sorted(kinds.items())},
           "eat_when_hungry_in_reach": h, "n_hungry_in_reach": nh, "eat_when_fed": f, "n_fed": nf,
           "eat_ratio": round(h / f, 2) if h is not None and f else None}
    mind = life.minds[0]["mind"]
    sig = getattr(mind, "relief_signals", None)
    if sig and A:
        t0 = A[0]["t"]
        hands = list(mind.hands)
        by = {}
        for t, k, z in sig:
            if t >= t0:
                by.setdefault(hands[k], []).append(z)
        out["relief_after"] = {k: round(float(np.mean(v)), 3) for k, v in sorted(by.items())}
    return out


def slow_parts(R):
    """(6 Dec 2026) Moments of this body that took over 50 ms: how many, and which part held them up most often."""
    S = [r["ms"] for r in R if r.get("ms")]
    if not S:
        return None
    parts = sorted({k for x in S for k in x})
    return {"over_50": len(S), "over_100": sum(sum(x.values()) > 100 for x in S),
            "mostly": dict(Counter(max(x, key=x.get) for x in S)),
            "ms_total": {k: round(float(sum(x.get(k, 0) for x in S)), 0) for k in parts}}


def weather_report(R):
    """(6 Dec 2026) The sky as this body met it: how often it rained, how dark it was, how wet and cold it got."""
    W = np.array([r["wx"][:5] for r in R if r.get("wx")], float)        # (9 Dec) older rows lack the roof
    roof = [r["wx"][5] for r in R if r.get("wx") and len(r["wx"]) > 5]
    if not len(W):
        return None
    F = np.array([r["felt_true"] for r in R if r.get("wx")], float)
    out = {"raining": round(float((W[:, 2] > 0).mean()), 3), "dark": round(float((W[:, 0] < 0.2).mean()), 3),
           "wet_mean": round(float(W[:, 3].mean()), 3), "skin_mean": round(float(W[:, 4].mean()), 1),
           "skin_range": [round(float(np.percentile(W[:, 4], 5)), 1), round(float(np.percentile(W[:, 4], 95)), 1)],
           "under_a_roof": round(float(np.mean(roof)), 4) if roof else None}
    for name in ("chill", "damp"):
        if name in FELT and F.shape[1] == len(FELT):
            out[name + "_mean"] = round(float(F[:, FELT.index(name)].mean()), 3)
    return out


def prepare(life, a, out):
    """Bring a saved life up to date with this version (each change once), before it goes on living."""
    if getattr(life, "version", 1) >= 12:
        # (3 Dec 2026) the concept-space map, only watched: routes between words, counted while awake and settled in
        # sleep. The mind does not use it; its senses, reading and acts are unchanged (concept-space-design.md).
        from endolexis.toyworld.routes import WordMap
        for m in life.minds:
            if "map" not in m:
                # an onset counts as a conscious experience if its word reads a state while it is still in the delay
                # line, within reach of reading (60 moments, 15 s): a word often reads its state some moments later
                m["map"] = WordMap(window=60)
                life.notes.append((life.t, f"mind {m['name']}: its routes begin to be watched (a map)"))
    if getattr(life, "version", 1) in (5, 6, 7):      # the senses are unchanged in kind: it may go on here
        life.version = 8
    use_layout(getattr(life, "version", 1))          # (30 Nov 2026) the senses this life was begun with
    if getattr(life, "version", 1) not in (8, 9, 10, 12, 13, 14):
        sys.exit("This life was lived with an earlier mind: resume it with elemer_island_v1.py (version 1), "
                 "elemer_island_v2.py (version 2), elemer_island_v3.py (version 3) or elemer_island_v4.py (version 4)")
    for m in life.minds:                         # a life begun before the steady wanting: keep its words and
        if type(m["mind"]).__name__ != "SteadyReaders":   # meanings, erase only the runaway wanting
            m["mind"].__class__ = SteadyReaders
            m["mind"].W[:] = 0.0
            life.notes.append((life.t, f"{m['name']}: wanting erased, steady wanting from here"))
            print(f"{m['name']}: the runaway wanting is erased; words and meanings are kept", flush=True)
    if not getattr(life, "tension2", False):
        retune_tension(life)
    if not getattr(life, "glow2", False):
        retune_glow(life)
    if not getattr(life, "drift2", False):
        retune_drift(life)
    if not getattr(life, "occasions2", False):        # meanings must now hold over separate occasions
        for m in life.minds:
            for p in m["mind"].parts:
                p.min_occasions = MIN_OCCASIONS
        life.occasions2 = True
        life.notes.append((life.t, "meanings now count separate occasions, starting from zero"))
        print("Meanings now count separate occasions (5 needed to read), starting from zero: readings return "
              "as words come back.", flush=True)
    for m in life.minds:                              # full word lists make room in sleep (26 Nov 2026)
        for p in m["mind"].parts:
            p.room, p.recur = ROOM, RECUR
            if not hasattr(p, "grow_to"):                     # growing vocabularies (28 Nov 2026)
                p.grow_to = GROW * p.max_words
    if not getattr(life, "room3", False):         # more room (30 Nov 2026): the cap goes from 4x to 16x the first size
        for m in life.minds:
            for p in m["mind"].parts:
                p.grow_to = max(p.grow_to, p.grow_to * GROW // 4)
        life.room3 = True
        life.notes.append((life.t, "vocabularies may grow to 16 times their first size (was 4)"))
        print("Vocabularies may now grow to 16 times their first size (was 4), still only for what keeps coming back "
              "and by at most a tenth per sleep.", flush=True)
    life.vigor_sent = None                       # tell the new world how tired the body is
    if not getattr(life, "body3", False):        # exhaustion lingers (27 Nov 2026, evening)
        life.body3 = True
        life.notes.append((life.t, "exhaustion lingers: slower rest, weaker tired jumps cost less"))
        print("Exhaustion now lingers: rest restores more slowly, and a tired body's weaker jumps cost it less.",
              flush=True)
    life.inside.lingering = True
    if not getattr(life, "lift2", False):         # lift becomes felt height (27 Nov 2026, late)
        retune_lift(life)
    if not getattr(life, "lift3", False):         # felt height comes at once (28 Nov 2026, afternoon)
        retune_lift3(life)
    if not getattr(life, "food2", False):         # food and hunger (29 Nov 2026)
        backup = out / "life_before_food.pkl"
        if a.resume and not backup.exists():
            backup.write_bytes(Path(a.resume).read_bytes())
        extend_for_food(life)
    if not hasattr(life, "eaten"):
        life.eaten = []
    life.inside.felt_height = True
    if not getattr(life, "soft2", False):         # the soft scale and the eye that sees the land below (28 Nov 2026)
        backup = out / "life_before_soft.pkl"
        if a.resume and not backup.exists():
            backup.write_bytes(Path(a.resume).read_bytes())
        for m in life.minds:
            for p in m["mind"].parts:
                p.soften_meanings()
        life.soft2 = True
        life.notes.append((life.t, "felt levels far from usual are measured on a soft scale; the eye sees the land below"))
        print("Felt levels far from the usual are now measured on a soft scale (meanings carried over), and the eye "
              "sees how far the land falls away below. The life as it was is kept in life_before_soft.pkl.", flush=True)
    if not getattr(life, "body2", False):
        life.body2 = True
        life.notes.append((life.t, "the body feels its tiredness: slower legs, lower jumps, heard breath"))
        print("The body now feels its tiredness: slower legs, lower jumps, and its own breath heard.", flush=True)
    if not getattr(life, "recur2", False):
        life.recur2 = True
        life.notes.append((life.t, "new words only for what comes back; meaningful words kept"))
        print("Words are now made only for something that came back, and words that mean something are kept.",
              flush=True)
    if not getattr(life, "room2", False):
        life.room2 = True
        life.notes.append((life.t, "full word lists now make room in sleep"))
        print("Full word lists now make room in sleep: something unlike every word goes unnamed, and words long "
              "unheard are let go.", flush=True)
    life.queued = None                           # half an act left from the last session belongs to that world
    all_acts, all_rows = out / "all_acts.jsonl", out / "all_moments.jsonl"
    if life.acts or life.rows:                   # a life saved with its logs inside (before 23 Nov): move them out
        if not all_rows.exists():
            with all_acts.open("w") as fa:
                fa.writelines(json.dumps(x) + "\n" for x in life.acts)
            with all_rows.open("w") as fr:
                fr.writelines(json.dumps(x) + "\n" for x in life.rows)
            print(f"The lifetime logs ({len(life.rows)} moments) now live in {all_rows.name} beside life.pkl.", flush=True)
        life.acts_before = getattr(life, "acts_before", 0) + len(life.acts)
        life.rows_before = getattr(life, "rows_before", 0) + len(life.rows)
        life.acts, life.rows = [], []

def make_senses(life):
    senses = Senses(seed=getattr(life, "acts_before", 0))
    senses.far_view = True                       # the eye sees the land below (28 Nov 2026)
    senses.graded_fall = True                    # a landing hurts by how far it fell (29 Nov 2026)
    senses.no_height = life.version >= 9         # (30 Nov 2026) height is seen, not felt by the body
    senses.down_glance = life.version >= 10      # (1 Dec 2026) the eye's glance down has its own words
    senses.weather = life.version >= 13          # (6 Dec 2026) the sky: light, sun, rain; the skin (and in 14)
    if not getattr(life, "falls2", False):
        life.falls2 = True
        life.notes.append((life.t, "a landing hurts by how far the body fell"))
        print("A landing now hurts by how far the body fell: a hop not at all, a full jump a little, "
              "a drop from a mesa a lot.", flush=True)
    return senses


def new_bodies(names, out, a):
    """(2 Dec 2026) Bodies that begin together, each with one new mind. The minds take turns to sleep (a third of each
    day each, at different times), so two bodies are up at any time; a mind of its own has no waking third."""
    third = round(1 / len(names), 4)
    for i, name in enumerate(names):
        life = Life(1, a.day, seed=1 + 1000 * i, context=a.context, version=a.version, names=[name])
        m = life.minds[0]
        m["sleep"], m["waking"], m["phase"] = third, 0.0, (0.5 + i * third) % 1.0
        if a.version >= 14:                     # (13 Dec 2026) the teacher of its acts: relief, shuffled relief, none
            m["mind"].relief_arm = RELIEF_ARMS.get(name)
            life.notes.append((0, f"its acts learn from the world's answer"
                                  + {"on": " and from relief", "shuffled": " and from relief credited at random"}
                                  .get(m["mind"].relief_arm, " only")))
        life.notes.append((0, f"a new life in a body of its own, beside {', '.join(n for n in names if n != name)}"))
        (out / name).mkdir(parents=True, exist_ok=True)
        (out / name / "life.pkl").write_bytes(pickle.dumps(life))
    print(f"{len(names)} new lives begin, each in a body of its own: " + ", ".join(names) + ".", flush=True)


def split_life(src, names, out):
    """(1 Dec 2026) Step 3, more bodies: a life of three minds sharing one body becomes three bodies, each with one of
    its minds (and a copy of the body as it was). The minds keep their turns to sleep, so two bodies are always
    awake. The life they come from is left as it was."""
    life = pickle.loads(Path(src).read_bytes())
    use_layout(getattr(life, "version", 1))
    for i, name in enumerate(names):
        body = pickle.loads(pickle.dumps(life))
        body.minds = [m for m in body.minds if m["name"] == name]
        if not body.minds:
            sys.exit(f"{src} has no mind called {name}")
        body.notes.append((body.t, f"a body of its own: mind {name} of {Path(src).parent.name}, the others in "
                                   f"bodies of their own beside it"))
        (out / name).mkdir(parents=True, exist_ok=True)
        (out / name / "life.pkl").write_bytes(pickle.dumps(body))
    print(f"{Path(src).parent.name} becomes {len(names)} bodies: " + ", ".join(names) + " (one mind each).", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endolexis", required=True)
    ap.add_argument("--url", default="http://localhost:8080")
    ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--minds", type=int, default=3)
    ap.add_argument("--day", type=int, default=1200, help="moments in one turn cycle (1200 = 5 minutes)")
    ap.add_argument("--context", default="felt+senses", choices=["felt", "felt+senses", "felt+words"],
                    help="what the wanting chooses a hand from (only for a new life)")
    ap.add_argument("--brain", default="", help='ollama servers, "url=model,url=model"; empty: no voice')
    ap.add_argument("--resume", default=None, help="a saved life (.pkl) to go on living")
    ap.add_argument("--out", default=str(HERE / "island_life3"))
    ap.add_argument("--session", default=None, help="folder for this session's own acts, moments and speech")
    ap.add_argument("--bodies", default="", help='(1 Dec 2026) more bodies, e.g. "A,B,C": each lives in OUT/<name>/')
    ap.add_argument("--split-from", default=None, help="with --bodies: a life whose minds become the bodies, "
                                                         "if they have no life of their own yet")
    ap.add_argument("--version", type=int, default=10, help="the senses of a new life (12: listening and Talk; "
                                                               "13: and weather, the skin and the light)")
    a = ap.parse_args()
    setup(a.endolexis)
    sys.path.insert(0, str(HERE))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ses = Path(a.session) if a.session else out / "sessions" / time.strftime("%F_%H%M")
    ses.mkdir(parents=True, exist_ok=True)
    names = [n for n in a.bodies.split(",") if n]
    if names:
        if not all((out / n / "life.pkl").exists() for n in names):
            if a.split_from:
                split_life(a.split_from, names, out)
            else:
                new_bodies(names, out, a)
        homes = [(n, out / n, ses / n, out / n / "life.pkl") for n in names]
    else:
        homes = [(None, out, ses, Path(a.resume) if a.resume else None)]
    bodies = []
    for name, home, bses, saved in homes:
        bses.mkdir(parents=True, exist_ok=True)
        life = pickle.loads(saved.read_bytes()) if saved else Life(a.minds, a.day, context=a.context)
        a.resume = str(saved) if saved else None
        prepare(life, a, home)
        if name and len(life.minds) == 1 and life.minds[0].get("waking", 0) > 0:
            # (1 Dec 2026, night) in a shared body a mind spent a third of each day waking: reading, not acting, while
            # another mind acted. With a body of its own, a mind that is not asleep acts: asleep a third of the day,
            # awake two thirds, so two bodies are always up and acting.
            life.minds[0]["waking"] = 0.0
            life.notes.append((life.t, "no waking third in a body of its own: asleep 1/3, awake 2/3"))
        senses = make_senses(life)
        world = Island(a.url, name=f"ELEMER_{name}" if name else "ELEMER")
        if name:
            (bses / "agent.txt").write_text(str(world.observe()["player"]["id"]))   # for the viewer
        bodies.append(dict(name=name, life=life, home=home, ses=bses, world=world, senses=senses,
                           a0=len(life.acts), m0=len(life.rows), last={"kind": None, "done": False}))
    # the voice speaks for one body only (a single life); with more bodies it is off for now (1 Dec 2026)
    brain = Brain(a.brain, ses / "speech.jsonl", bodies[0]["world"]) if a.brain and not names else None
    print("voice:", "off" if brain is None else ", ".join(f"{s['url']} ({s['model']})" for s in brain.servers), flush=True)
    if names:
        print("bodies:", ", ".join(f"{b['name']} ({b['life'].minds[0]['name']}, at moment {b['life'].t})" for b in bodies),
              flush=True)
    # (2 Dec 2026) the night run of three bodies had pauses of 0.2-3 s, more and longer as the session went on (lag
    # mean 1.9 ms in the first hour, 17 ms in the eighth). The likely cause: Python's full garbage collection walking
    # every object of three lives and their growing session logs. What is loaded, and what has lived a while, is
    # frozen out of the collector's walk; the time spent collecting is measured per moment ("gc" in the moments).
    gc_ms = {"now": 0.0, "t0": 0.0}
    def _gc_timer(phase, info):
        if phase == "start":
            gc_ms["t0"] = time.perf_counter()
        else:
            gc_ms["now"] += (time.perf_counter() - gc_ms["t0"]) * 1000
    gc.callbacks.append(_gc_timer)
    gc.collect()
    gc.freeze()
    # (5 Dec 2026, night) the collector no longer runs by itself: with the map, its full walks came at random and held
    # the island up (376 moments over 100 ms in 8 hours). Young objects are collected every 100 s (a quick walk),
    # and a full collection is done only with the saves every 10 minutes, when the moment is held up anyway.
    gc.disable()
    end = time.time() + a.minutes * 60
    next_t = time.time()
    import signal
    stop = {"now": False}
    def _stop(*_):
        if not stop["now"]:
            print("Ctrl+C: ending the session after this moment (the life is saved; press again to quit hard).", flush=True)
            stop["now"] = True
        else:
            raise KeyboardInterrupt
    signal.signal(signal.SIGINT, _stop)
    while time.time() < end and not stop["now"]:
        lag = max(0.0, time.time() - next_t)
        failed = False
        sky = sky_at(bodies[0]["life"].t)            # (6 Dec 2026) one sky over all the bodies
        for b in bodies:
            life, senses = b["life"], b["senses"]
            senses.sky = sky if getattr(senses, "weather", False) else None
            # (1 Dec 2026) where the others are, and what they sounded like, as of their last moment
            others = [o for o in bodies if o is not b and o["senses"].prev_pos is not None]
            senses.others = [dict(id="body:" + str(o["name"]), position=[float(v) for v in o["senses"].prev_pos],
                                  size=OTHER_SIZE, color=OTHER_COLOR, attributes={}, body=True) for o in others]
            # (2 Dec 2026) the syllables uttered in the last two moments, the body's own among them
            senses.voices = [(o["senses"].prev_pos, o["senses"].said, o is b) for o in bodies
                             if getattr(o["senses"], "said_left", 0) > 0 and not getattr(o["senses"], "said_new", False)
                             and o["senses"].prev_pos is not None]
            senses.others_heard = ([(o["senses"].prev_pos, o["senses"].thud, "thud") for o in others
                                    if getattr(o["senses"], "thud", 0.0) > 0] +
                                   [(o["senses"].prev_pos, GROWL_HEARD * o["senses"].growl, "growl") for o in others
                                    if getattr(o["senses"], "growl", 0.0) > 0])
            try:
                b["last"] = life.moment(b["world"], senses, b["last"], brain)
                life.rows[-1]["lag"] = round(lag * 1000, 1)
                if gc_ms["now"] > 0:
                    life.rows[-1]["gc"] = round(gc_ms["now"], 1)
                    gc_ms["now"] = 0.0
            except Exception as e:                       # the world hiccuped: note it and go on
                life.notes.append((life.t, repr(e)))
                seen_err = getattr(life, "_seen_err", set())
                if repr(e)[:80] not in seen_err:            # (29 Nov 2026) say each new kind of trouble once
                    import traceback
                    print("A moment failed" + (f" ({b['name']})" if b["name"] else "") + ":",
                          "".join(traceback.format_exception(e))[-1500:], flush=True)
                    seen_err.add(repr(e)[:80])
                    life._seen_err = seen_err
                failed = True
        for b in bodies:                         # each syllable sounds for TALK_MOMENTS moments after it is uttered
            sb = b["senses"]
            if getattr(sb, "said_new", False):
                sb.said_new = False
            elif getattr(sb, "said_left", 0) > 0:
                sb.said_left -= 1
        if failed:
            time.sleep(1)
            next_t = time.time()
            continue
        t_now = bodies[0]["life"].t
        if t_now % 400 == 0:
            gc.collect(1)                        # the young ones only
            gc.freeze()                          # what has lived 100 s will live on: out of the collector's walk                     # a light progress line; no full report while the moments run
            for b in bodies:
                life, A = b["life"], b["life"].acts[b["a0"]:]
                print(time.strftime("%H:%M:%S"), (b["name"] or "") + (" " if b["name"] else "") + str(life.t),
                      dict(Counter(x["kind"] for x in A)), "refused",
                      round(float(np.mean([x["refused"] for x in A])), 3) if A else None,
                      "lag ms", round(float(np.mean([r.get("lag", 0) for r in life.rows[-400:]])), 1),
                      "| unnamed/let go/born", {m["name"]: (m.get("unplaced", 0), m.get("let_go", 0), m.get("born", 0))
                                                  for m in life.minds},
                      flush=True)
        if t_now % 2400 == 0:                    # the minds are saved every 10 minutes (and at the end)
            # (7 Dec 2026) no longer unfrozen first: the full walk over everything grew with the session's log, to 6 s
            # a walk by the fifth hour, with all bodies standing still. Now only what came since the last freeze is
            # walked; what is frozen is freed by its count of references as before, and the process ends with the session.
            gc.collect()
            gc.freeze()
            for b in bodies:
                t_save = time.time()
                (b["home"] / "life.pkl").write_bytes(pickle.dumps(b["life"]))
                b["life"].notes.append((b["life"].t, f"saved in {time.time() - t_save:.1f} s"))
            next_t = time.time()                 # a save is not a lost moment to catch up on
        next_t += MOMENT
        time.sleep(max(0.0, next_t - time.time()))
    signal.signal(signal.SIGINT, lambda *_: print("Still saving the life and its reports, please wait.", flush=True))
    time.sleep(2 if brain is None or stop["now"] else 20)  # let the last line be spoken
    for b in bodies:
        finish(b["life"], b["home"], b["ses"], b["a0"], b["m0"])


def finish(life, out, ses, a0, m0):
    """Save the life, the session's own logs and reports, and add the session to the lifetime logs."""
    all_acts, all_rows = out / "all_acts.jsonl", out / "all_moments.jsonl"
    (out / "life.pkl").write_bytes(pickle.dumps(life))
    (ses / "acts.jsonl").write_text("\n".join(json.dumps(x) for x in life.acts[a0:]))
    (ses / "moments.jsonl").write_text("\n".join(json.dumps(x) for x in life.rows[m0:]))
    session = report(life, a0, m0)
    (ses / "session_report.json").write_text(json.dumps(session, indent=1))
    maps = {m["name"]: m["map"].dump(m["mind"].offsets, LETTERS) for m in life.minds if "map" in m}
    if maps:                                     # (3 Dec 2026) the map as it stands, for comparing bodies afterwards
        (ses / "map.json").write_text(json.dumps(maps))
    with all_acts.open("a") as fa:               # the session joins the lifetime logs
        fa.writelines(json.dumps(x) + "\n" for x in life.acts[a0:])
    with all_rows.open("a") as fr:
        fr.writelines(json.dumps(x) + "\n" for x in life.rows[m0:])

    # (5 Dec 2026) the "lifetime" report now covers the life's last hours. Reading back the whole life had come to
    # take about 10 minutes per body after each session (island_life12's logs are hundreds of megabytes).
    from collections import deque
    recent = int(6 * 3600 / MOMENT)            # (5 Dec 2026, night) 6 hours: 24 still took 4-5 minutes a body
    print(f"Writing the report of the last 6 hours of the life ({out.name})...", flush=True)
    with all_rows.open() as fr:
        tail_rows = [up_to_date(json.loads(l)) for l in deque((l for l in fr if l.strip()), maxlen=recent)]
    t_from = tail_rows[0]["t"] if tail_rows else 0
    with all_acts.open() as fa:
        tail_acts = [x for x in (json.loads(l) for l in deque((l for l in fa if l.strip()), maxlen=recent))
                     if x.get("t", 0) >= t_from]

    class _Whole:                                # the life's last hours, read back from the logs
        acts = tail_acts
        rows = tail_rows
        minds = life.minds
    (out / "report.json").write_text(json.dumps(report(_Whole), indent=1))
    print(json.dumps(session, indent=1))


if __name__ == "__main__":
    main()
