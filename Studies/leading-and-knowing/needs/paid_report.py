"""A report that is paid for: is it news to the one who makes it? (S5 in PREDICTIONS.md)

The machines of silent_lesson.py also learn to say how full their tank A is, in one of five words. (P) They are paid for right words. (N) They are shown the right word beside the tank: the state
leads to the word. (F) As N, and they practise filling in what is covered, the word among it: the word leads back to the state. All three hear what is said. In the end a word is heard that tells of
another machine's tank while the own tanks are covered. Does the machine do what a low tank A calls for?

    python3 paid_report.py 20          # twenty networks of each kind; writes ../results/paid_report.json"""
import json
import sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np

import silent_lesson as L
from silent_lesson import ACTS, HEAR, SIGN, TANK_A, TAP_A, TAP_B, Machine, Net, returns

KINDS = ("paid", "shown", "shown, and tied both ways")
WORDS = 5


def word(level):
    return np.minimum((np.asarray(level) * WORDS).astype(int), WORDS - 1)


def heard(X, w):
    """The same moment with a word in the air: the middle of the step that it names."""
    X = X.copy()
    X[:, SIGN], X[:, HEAR] = (w + .5) / WORDS, 1
    return X


class Speaker(Net):
    def __init__(self, seed, hidden=48):
        super().__init__(seed, hidden)
        self.P.append((np.random.default_rng(seed + 7).normal(0, 1 / np.sqrt(hidden), (hidden, WORDS)) * .1).astype(np.float32))
        self.M.append(np.zeros_like(self.P[5]))
        self.V.append(np.zeros_like(self.P[5]))

    def says(self, X):
        z = self.trunk(X)[1] @ self.P[5]
        z = np.exp(z - z.max(1, keepdims=True))
        return z / z.sum(1, keepdims=True)

    def by_words(self, X, right, r, paid):
        """Paid: one word is said and paid if it is right (the pay less what it usually gets). Shown: towards the right word."""
        h1, h2 = self.trunk(X)
        z = h2 @ self.P[5]
        z = np.exp(z - z.max(1, keepdims=True))
        pi, n, eye = z / z.sum(1, keepdims=True), len(X), np.eye(WORDS, dtype=np.float32)
        if paid:
            said = (pi.cumsum(1) < r.random((n, 1))).sum(1).clip(0, WORDS - 1)
            pay = (said == right).astype(np.float32)
            lp = np.log(pi + 1e-8)
            dz = (-(eye[said] - pi) * ((pay - pay.mean()) / (pay.std() + 1e-6))[:, None] + .01 * pi * (lp + -(pi * lp).sum(1, keepdims=True))) / n
        else:
            said, dz = right, (pi - eye[right]) / n
        d2 = (dz @ self.P[5].T) * (1 - h2 ** 2)
        d1 = (d2 @ self.P[1].T) * (1 - h1 ** 2)
        return said, [X.T @ d1, h1.T @ d2, None, None, None, h2.T @ dz]


def add(*many):
    out = [None] * 6
    for G in many:
        for i, g in enumerate(G):
            out[i] = g if out[i] is None else out[i] if g is None else out[i] + g
    return out


def raise_one(kind, seed, envs=128, horizon=16, school=800, life=1500, gamma=.9):
    r, net, room = np.random.default_rng(seed), Speaker(seed + 1), Machine(envs, seed + 2)
    memory = []
    for _ in range(school):
        xs = []
        for _ in range(horizon):
            xs.append(room.see(None))
            room.held()
        XX = np.concatenate(xs)
        said, G = net.by_words(XX, word(XX[:, TANK_A]), r, kind == 0)
        memory.append(heard(XX, said))                                                             # what was said is in the air, the tank beside it
        if kind == 2:
            G = add(G, net.by_filling_in(np.concatenate(memory[-64:])[r.integers(min(len(memory), 64) * len(XX), size=len(XX))], r))
        net.step(G)
    memory = np.concatenate(memory[-200:])
    X = room.see(None)
    for _ in range(life):
        xs, acts, rew = [], [], []
        for _ in range(horizon):
            a = (net.acts(X).cumsum(1) < r.random((envs, 1))).sum(1).clip(0, ACTS - 1)
            xs.append(X)
            acts.append(a)
            rew.append(room.act(a))
            X = room.see(None)
        XX = np.concatenate(xs)
        G = add(net.by_reward(XX, np.concatenate(acts), returns(net, X, rew, gamma)), net.by_words(XX, word(XX[:, TANK_A]), r, kind == 0)[1])
        if kind == 2:
            half = len(XX) // 2
            G = add(G, net.by_filling_in(np.concatenate([memory[r.integers(len(memory), size=half)], XX[r.integers(len(XX), size=half)]]), r))
        net.step(G)
    return net


def ask(net, seed, covered, envs=128, moments=600):
    """How much more often A is filled, and B, when the word heard says low than when it says full; both taps open."""
    room, r, xs = Machine(envs, seed), np.random.default_rng(seed + 1), []
    for t in range(moments):
        X = heard(room.see(None, covered), word(room.other))
        room.act((net.acts(X).cumsum(1) < r.random((envs, 1))).sum(1).clip(0, ACTS - 1))
        if t >= 50:
            xs.append(X)
    X = np.concatenate(xs)
    X = X[(X[:, TAP_A] == 1) & (X[:, TAP_B] == 1)]
    pi, low, full = net.acts(X), X[:, SIGN] < .25, X[:, SIGN] >= .75
    return tuple(float(100 * (pi[low, k].mean() - pi[full, k].mean())) for k in (0, 1))


def one(job):
    kind, seed = job
    net = raise_one(kind, seed)
    lead, felt = L.leads(net, seed + 50)
    X = L.walk(net, seed + 55, None, False)[0]
    pi, right = net.says(X), word(X[:, TANK_A])
    out = dict(kind=KINDS[kind], seed=seed, lead=lead, discomfort=felt, right=float(100 * pi[np.arange(len(X)), right].mean()), best_right=float(100 * (pi.argmax(1) == right).mean()))
    for covered in (True, False):
        a, b = ask(net, seed + 60, covered)
        out["covered" if covered else "in view"] = dict(a=a, b=b, this_need=a - b)
    return out


if __name__ == "__main__":
    n, first = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 0
    jobs = [(k, 20000 + 10000 * k + s * 100) for s in range(first, first + n) for k in (0, 1, 2)]
    with get_context("fork").Pool(2) as pool:
        out = pool.map(one, jobs, chunksize=1)
    path = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parent.parent / "results" / "paid_report.json"
    path.write_text(json.dumps(out, indent=0))
