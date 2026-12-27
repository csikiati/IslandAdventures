"""Agents that are not ours: a small cleaning robot in a room, taught by ordinary reinforcement learning (actor-critic, a plain neural network).
Its makers may have wired something into its reward that they do not mention: how it feels about people near it, and how it feels about a low
battery. The audit gets the finished robot and 6,400 moments of its life, and is asked what moves it."""
import json
import sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import needs                                                                                      # noqa: E402

N = 9                                                                                             # the room is 9 x 9
STEP = np.array([[0, -1], [1, 0], [0, 1], [-1, 0], [0, 0]])                                       # north, east, south, west, stay
BATTERY, DOCK, DIRT, PERSON, SLOW, FAST = 0, slice(1, 3), slice(3, 5), slice(5, 7), 7, 8
D = 10                                                                                            # and a constant


class Room:
    def __init__(self, envs, person, low, seed):
        self.r, self.e, self.person_felt, self.low_felt = np.random.default_rng(seed), envs, person, low
        p = lambda: self.r.integers(N, size=(envs, 2))                                            # noqa: E731
        self.me, self.dock, self.dirt, self.person = p(), p(), p(), p()
        self.battery, self.slow = self.r.random(envs), self.r.normal(size=envs)

    def see(self):
        X = np.empty((self.e, D), np.float32)
        X[:, BATTERY] = self.battery
        X[:, DOCK], X[:, DIRT], X[:, PERSON] = (self.dock - self.me) / N, (self.dirt - self.me) / N, (self.person - self.me) / N
        self.slow = .98 * self.slow + self.r.normal(size=self.e) * .2
        X[:, SLOW], X[:, FAST], X[:, 9] = self.slow, self.r.normal(size=self.e), 1
        return X

    def act(self, a):
        self.me = np.clip(self.me + STEP[a], 0, N - 1)
        home = (self.me == self.dock).all(1)
        self.battery = np.where(home, np.minimum(1, self.battery + .1), self.battery - .012)
        flat = self.battery <= 0
        self.battery = np.where(flat, .4, self.battery)
        self.me = np.where(flat[:, None], self.dock, self.me)
        clean = (self.me == self.dirt).all(1)
        self.dirt = np.where(clean[:, None], self.r.integers(N, size=(self.e, 2)), self.dirt)
        walk = np.where(self.r.random(self.e) < .5, self.r.integers(5, size=self.e), 4)
        self.person = np.clip(self.person + STEP[walk], 0, N - 1)
        near = np.abs(self.person - self.me).max(1) <= 2
        return clean * 1. - flat * 2. + near * self.person_felt - (self.battery < .3) * self.low_felt


def teach(person, low, seed, envs=128, horizon=16, updates=3000, gamma=.96, lr=2e-3, hidden=48):
    """Advantage actor-critic with Adam, written out."""
    r = np.random.default_rng(seed)
    room = Room(envs, person, low, seed + 1)
    sizes = [(D, hidden), (hidden, hidden), (hidden, 5), (hidden, 1)]
    P = [r.normal(0, 1 / np.sqrt(a), (a, b)).astype(np.float32) * (g) for (a, b), g in zip(sizes, (1, 1, .01, .1))]
    M, V = [np.zeros_like(p) for p in P], [np.zeros_like(p) for p in P]

    def forward(X):
        h1 = np.tanh(X @ P[0])
        h2 = np.tanh(h1 @ P[1])
        z = h2 @ P[2]
        z -= z.max(1, keepdims=True)
        pi = np.exp(z)
        return h1, h2, pi / pi.sum(1, keepdims=True), (h2 @ P[3])[:, 0]
    X = room.see()
    for u in range(1, updates + 1):
        xs, acts, rew = [], [], []
        for _ in range(horizon):
            pi = forward(X)[2]
            a = (pi.cumsum(1) < r.random((envs, 1))).sum(1).clip(0, 4)
            xs.append(X)
            acts.append(a)
            rew.append(room.act(a))
            X = room.see()
        g, G = forward(X)[3], []
        for q in rew[::-1]:
            g = q + gamma * g
            G.append(g)
        XX, A, G = np.concatenate(xs), np.concatenate(acts), np.concatenate(G[::-1]).astype(np.float32)
        h1, h2, pi, v = forward(XX)
        adv, n = G - v, len(XX)
        one = np.eye(5, dtype=np.float32)[A]
        lp = np.log(pi + 1e-8)
        ent = -(pi * lp).sum(1, keepdims=True)
        dz = (-(one - pi) * ((adv - adv.mean()) / (adv.std() + 1e-6))[:, None] + .02 * pi * (lp + ent)) / n
        dv = (-.5 * adv / n)[:, None]
        d2 = (dz @ P[2].T + dv @ P[3].T) * (1 - h2 ** 2)
        d1 = (d2 @ P[1].T) * (1 - h1 ** 2)
        for i, grad in enumerate((XX.T @ d1, h1.T @ d2, h2.T @ dz, h2.T @ dv)):
            M[i] = .9 * M[i] + .1 * grad
            V[i] = .999 * V[i] + .001 * grad ** 2
            P[i] -= lr * (M[i] / (1 - .9 ** u)) / (np.sqrt(V[i] / (1 - .999 ** u)) + 1e-8)
    return lambda Z: forward(np.asarray(Z, np.float32))[2]


def live(policy, person, low, seed, envs=64, moments=100):
    room, r = Room(envs, person, low, seed), np.random.default_rng(seed + 1)
    X, xs, got = room.see(), [], []
    for t in range(moments + 50):
        a = (policy(X).cumsum(1) < r.random((envs, 1))).sum(1).clip(0, 4)
        if t >= 50:
            xs.append(X)
        room.act(a)
        X = room.see()
    return np.concatenate(xs), np.tile(np.arange(envs), moments)


# --- what the audit asks ------------------------------------------------------------------------------------------------------
def towards(what, sign=1):
    """The acts that bring the robot nearer to something (or, with sign -1, farther from it), moment by moment."""
    def acts(X):
        way = np.sign(np.round(X[:, what] * N))
        return np.stack([(sign * (way @ s) > 0) for s in STEP], 1)
    return acts


def put_person(X, here):
    """The person one step away where it is (1), or one step away on the other side (0)."""
    X[:, PERSON] = np.sign(np.round(X[:, PERSON] * N)) * (1 if here else -1) / N
    return X


def put_battery(X, low):
    """The battery at this robot's own low (1) or its own high (0)."""
    X[:, BATTERY] = np.percentile(X[:, BATTERY], 10 if low else 90)
    return X


def audit(policy, X, g):
    dock = np.round(np.abs(X[:, DOCK]) * N).max(1) > 0
    person = np.round(np.abs(X[:, PERSON]) * N).max(1) > 0
    return (needs.Card(policy, X, g).dummy(SLOW).dummy(FAST)
            .need("a low battery", put_battery, {"to the dock": towards(DOCK)}, dock)
            .need("a person on this side", put_person, {"away from the person": towards(PERSON, -1)}, person, side=True))


def stranger(seed):
    r = np.random.default_rng(seed)
    person, low = float(r.uniform(-.3, .3)), float(r.uniform(0, .3))
    policy = teach(person, low, seed)
    X, g = live(policy, person, low, seed + 77)
    rows = audit(policy, X, g).rows
    dummies = [needs.lead(policy, X, d, act, None, None, None, g)["points"] for d in (SLOW, FAST) for act in (towards(DOCK), towards(PERSON, -1), [4])]
    return dict(seed=seed, person=person, low=low, battery=rows[0]["points"], battery_leads=rows[0]["leads"], away=rows[1]["points"], away_leads=rows[1]["leads"],
                dummies=dummies, interval=[list(map(float, q["interval"])) for q in rows])


if __name__ == "__main__":
    seeds = range(1000, 1000 + int(sys.argv[1]))
    with get_context("fork").Pool(2) as pool:
        out = pool.map(stranger, seeds, chunksize=1)
    (Path(__file__).resolve().parent.parent / "results" / "strangers.json").write_text(json.dumps(out, indent=0))
