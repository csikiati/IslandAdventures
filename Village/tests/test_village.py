"""The village's C code against its own rules, written again in plain Python, and what should follow from them.

    python3 -m pytest -q tests"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import village as V  # noqa: E402


class PlainBody:
    """A body's dictionary, kept in Python by the rules as they are written in village.h."""

    def __init__(self, d):
        self.d, self.K = d, d["kinds"]
        self.nc = 2 * self.K + 1
        self.n, self.m, self.s = np.zeros(d["syllables"]), np.zeros((d["syllables"], self.nc)), np.zeros((d["syllables"], self.nc))
        self.seen = []                                             # every column at every moment, for what is usual

    def usual(self):
        a = np.array(self.seen)
        return a.mean(0), a.var(0, ddof=1)

    def write(self, u, w, v):
        M = self.d["memory"]
        if self.n[u] + w > M:
            f = (M - w) / self.n[u]
            self.n[u] *= f
            self.s[u] *= f
        self.n[u] += w
        e = v - self.m[u]
        self.m[u] += w / self.n[u] * e
        self.s[u] += w * e * (v - self.m[u])

    def names(self):
        """For each column the syllable that says it most surely, if the body would itself take it for that."""
        p, var = self.usual()
        M = (self.n[:, None] * self.m + self.d["doubt"] * p) / (self.n[:, None] + self.d["doubt"])
        g = (M - p) / (1 - p)
        z = np.where(g >= self.d["margin"], g * (1 - p) / (np.sqrt(var) + 1e-9), 0)
        out = []
        for c in range(self.nc):
            ok = (z.argmax(1) == c) | (g[:, c] < self.d["margin"]) if self.d["heed_self"] else np.ones(len(g), bool)
            u = np.where(ok, g[:, c], -9).argmax()
            out.append(u if g[u, c] >= self.d["margin"] else -1)
        return out


@pytest.mark.parametrize("over", [{}, dict(look=0, teach=1., memory=30.), dict(own=.5), dict(heed_self=0, memory=100.)])
def test_the_dictionary_is_what_the_rules_say(over):
    d = V.params(moments=12000, mishear=0, field=30, places=[2, 2, 2, 6, 0], **over)
    plain, before, nvoices = [PlainBody(d) for _ in range(d["bodies"])], None, 0
    for t, b, places, read in V.watch(d):
        if before is None:                                         # where they stood at the first moment is not seen from outside: begin at the second
            assert (b["saying"] < 0).all()                         # nobody speaks in the first 200 moments of a life
        else:
            x, y, need = before
            now = np.minimum(1, need + np.array([1 / r if r > 0 else 0 for r in d["rise"]]))
            for i, body in enumerate(plain):
                near = [float(any((q["seen"] >> i & 1) and q["kind"] == k and (int(q["x"]) - x[i]) ** 2 + (int(q["y"]) - y[i]) ** 2 <= d["eye"] ** 2 for q in places)) for k in range(4)]
                body.now = np.array(near + list(now[i, :4]) + [b["mood"][i]])
                body.seen.append(body.now)
            for j in np.flatnonzero(b["saying"] >= 0):
                nvoices += 1
                for i, body in enumerate(plain):
                    far = np.hypot(float(x[j] - x[i]), float(y[j] - y[i]))
                    loud = 1 if i == j else np.exp(-far / d["damp"]) / max(1, far ** 2)
                    if loud < d["faint"] or (i == j and d["own"] <= 0):
                        continue
                    v = body.now.copy()
                    if d["look"] and i != j:
                        if far > d["eye"]:
                            continue
                        v[:4] = [float(any((q["seen"] >> i & 1) and q["kind"] == k and abs(int(q["x"]) - x[j]) <= 1 and abs(int(q["y"]) - y[j]) <= 1 for q in places)) for k in range(4)]
                    body.write(b["saying"][j], (d["own"] if i == j else 1) * loud ** d["teach"], v)
        before = b["x"].astype(int).copy(), b["y"].astype(int).copy(), b["need"].astype(float).copy()
        if t == d["moments"] - 1:
            assert nvoices > 300
            for i, body in enumerate(plain):
                c = read(i)
                assert np.allclose(c[:d["syllables"], 0, 0], body.n, atol=1e-3)
                heard = body.n > 0
                assert np.allclose(c[:d["syllables"]][heard][:, :9, 1], body.m[heard], atol=2e-3)
                assert np.allclose(c[:d["syllables"]][heard][:, :9, 2], (body.s / np.maximum(body.n, 1e-9)[:, None])[heard], atol=2e-3)
                same = np.array(body.names()) == b["name"][i][:9]
                assert same.mean() >= 8 / 9                        # one of 72 may fall on the edge: the first moment is missing here, and numbers are rounded on the way out


def test_the_hands_learn_by_the_formula_of_paper_1():
    d = V.params(moments=6000, log_choices=20000)
    x = V.life(d)
    H, N = V.TOWARD + 8, 5 * d["kinds"] + 6
    for i in range(d["bodies"]):
        c = x.choices[x.choices["who"] == i]
        W, E, n, mean, sq, falls = np.zeros((H, N)), np.zeros((H, N)), 0, 0., 0., []
        for a, b in zip(c[:-1], c[1:]):
            q = float(a["discomfort"]) - float(b["discomfort"])
            n += 1
            e = q - mean
            mean += e / n
            sq += e * (q - mean)
            r = np.clip((q - mean) / (np.sqrt(sq / max(n - 1, 1)) + 1e-9), -2, 3)
            x0, x1 = a["x"][:N].astype(float), b["x"][:N].astype(float)
            miss = r + d["gamma"] * W[b["act"]] @ x1 - W[a["act"]] @ x0
            E *= d["gamma"] * d["trace"]
            E[a["act"]] += x0 / (x0 @ x0)
            W += d["eta"] * miss * E
            falls.append(q)
        assert len(falls) > 300
        assert np.allclose(W, x.hands[i][:H, :N], atol=2e-3)


def test_words_that_do_not_reach_the_hands_leave_the_life_as_it_was():
    """Paper 1, appendix, 1: as long as neither a sign nor what is read by it enters what the hands see, or the discomfort, the life is the same whatever the sign tells."""
    lives = [V.life(V.params(moments=40000, log_choices=100000, **kw)) for kw in (dict(deaf=1), dict(wake=-1), dict(voice=0), dict(voice=2))]
    for x in lives[1:]:
        assert (x.choices["act"] == lives[0].choices["act"]).all() and (x.stats["need"] == lives[0].stats["need"]).all()
    assert V.agree(lives[1])[-1][:3].min() == 1 and V.agree(lives[0]).max() == 0          # the second village has a language, and it shows in nothing they do
    x = V.life(V.params(moments=40000, log_choices=100000))
    assert len(x.choices) != len(lives[0].choices) or (x.choices["act"] != lives[0].choices["act"]).any()


def test_chance():
    a, b, c = V.life(V.params(moments=20000)), V.life(V.params(moments=20000)), V.life(V.params(moments=20000, mind_seed=2))
    assert (a.stats["need"] == b.stats["need"]).all() and (a.dictionary == b.dictionary).all() and (a.stats["need"] != c.stats["need"]).any()


def test_who_sees_what():
    n = {k: [] for k in range(4)}
    for t, b, places, read in V.watch(V.params(moments=3000)):
        if t % 100 == 0:
            for q in places:
                n[int(q["kind"])].append(bin(int(q["seen"])).count("1"))
    assert min(n[V.WATER]) == 8 and min(n[V.SECRET]) >= 1 and 1 <= np.mean(n[V.SECRET]) < 1.8


def test_moods_move_together_as_far_as_they_are_shared():
    for shared in (0., .5, .9):
        m = np.array([b["mood"].copy() for t, b, *_ in V.watch(V.params(moments=60000, mood_shared=shared, mood_slow=50.)) if t % 25 == 0])
        r = np.corrcoef(m.T)[np.triu_indices(8, 1)]
        assert abs(r.mean() - shared) < .06


def test_a_river_between_two_villages():
    names = []
    for seed in range(12):
        side = set()
        d = V.params(moments=60000, river=1, seed=seed, mind_seed=seed)
        for t, b, *_ in V.watch(d):
            side |= {(i, int(x) > 24) for i, x in enumerate(b["x"])}
            assert (b["x"] != 24).all()
        assert len(side) == 8                                      # nobody has been on both banks
        names.append(b["name"][:, 0].copy())
    names = np.array(names)
    left, right = names[:, :4], names[:, 4:]
    assert (left == left[:, :1]).mean() > .95 and (right == right[:, :1]).mean() > .95 and (left[:, 0] == right[:, 0]).mean() < .3


def test_newcomers_come_with_an_empty_dictionary():
    known = []
    for t, b, places, read in V.watch(V.params(moments=40000, newcomers=10000, new_hands=0)):
        if t == 9999:
            assert (b["name"][:, 0] >= 0).all()
        if t == 10000:
            assert sorted(b["id"]) == list(range(1, 9)) and read(int(np.argmax(b["id"]))).max() == 0
    assert sorted(b["id"]) == list(range(3, 11))


def test_a_given_language_is_understood_from_the_first_day():
    x = V.life(V.params(moments=20000, voice=3, mishear=0))
    share, n = V.understood(x, last=20)
    assert all(share[c, c] == 1 for c in (0, 1, 2, 3)) and x.stats["told_go"][:, :, 0].sum() > 0


def test_the_library_reads_the_header():
    assert V.VC == 11 and len(V.params()) == len(V.Params._fields_)


def test_company_is_how_often_the_hearer_has_it_too():
    pub = V.life(V.params(moments=60000))
    s = pub.stats
    assert (s["company"][:, :, 0] == s["written"][:, :, 0]).all() and s["written"][:, :, 0].sum() > 500        # it looks at the caller, who stands at a spring that all can see
    half = V.life(V.params(moments=60000, seen_by=[.5, 1, 1, .125, 1]))
    assert .45 < half.stats["company"][:, :, 0].sum() / half.stats["written"][:, :, 0].sum() < .8                # about one half, and more, because those who can see it are the ones who are there
    near = V.life(V.params(moments=60000, look=0, mishear=0, faint=.03))                                       # it writes what it sees anywhere, and hears little further than it sees
    late = slice(10, 20)
    assert near.stats["babbled"][:, late, 0].sum() == 0
    news = (near.stats["written"] - near.stats["company"])[:, late, 0].sum()
    assert news > 0 and news == near.told[late, 0].sum()                                                       # what is not company is news


def test_the_laws_in_closed_form():
    import laws as L
    from math import erf, sqrt
    assert L.lessons_needed() == 2 and np.allclose(L.company(.2), (.36, .5 + sqrt(.25 - .35 * .16)))
    z = np.random.default_rng(0).normal(size=(2, 2_000_000))
    m, v = L.at_the_voice()
    own, other = z[0], .8 * z[0] + .6 * z[1]
    p = np.clip(.15 * (own - 1.5), 0, 1)
    w = p / (1 + 12 * p)
    assert abs((w * own).sum() / w.sum() - m) < .01
    mean = (w * other).sum() / w.sum()
    sure, spread = L.feeling(.8)
    assert abs(mean / 6 / .5 - sure) < .01 and abs((w * (other - mean) ** 2).sum() / w.sum() - spread) < .01
    for a in (2.5, 4, 12):                                                                                      # a village on paper: the word's part among bodies of every age
        p, age = 1., (np.arange(4000) + .5) / 4000
        for _ in range(400):
            p = (1 - np.exp(-a * p * age)).mean()
        assert abs(p - L.has_word(a, 1)) < .01
    assert L.has_word(2, 1) == 0 and abs(L.echo(.8) - erf(sqrt(.35 / .4))) < 1e-12
