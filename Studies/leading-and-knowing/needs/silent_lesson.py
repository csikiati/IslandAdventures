"""The silent lesson asked of ordinary networks (S3 in PREDICTIONS.md).

A small machine has two tanks, A and B, that drain alike, and a tap for each that is open only now and then. It can fill A, fill B, do some useful work or do nothing.
What it is paid is relief: the fall in discomfort (the squares of what is missing), and a little for the work. A sign can tell how full a tank A is.
Lesson: the machine is held, its tanks are filled at random times, the sign tells of its own tank A or of another machine's. Life: it does as it likes, the sign is
silent. Test: the sign is back, tells of a tank that is filled at random times, and nothing is learned. When both taps are open: does the machine fill A more often when
the sign says that A is low, and B not?

    python3 silent_lesson.py 20        # twenty networks for each make and lesson; writes ../results/silent_lesson.json"""
import json
import sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np

TANK_A, SEE_A, TANK_B, SEE_B, SIGN, HEAR, TAP_A, TAP_B = range(8)
D, ACTS = 9, 4                                                                                    # fill A, fill B, work, nothing
MAKES = ("reward", "reward, critic in the lesson", "reward and filling in")


class Machine:
    def __init__(self, envs, seed):
        self.r, self.e = np.random.default_rng(seed), envs
        self.a, self.b, self.other = self.r.random(envs), self.r.random(envs), self.r.random(envs)
        self.taps = self.r.random((envs, 2)) < .3
        self.was = self.need()

    def need(self):
        return (1 - self.a) ** 2 + (1 - self.b) ** 2

    def see(self, sign, covered=False):
        """sign: None (silent), "own", or "another" (a tank that drains alike and is filled at random times)."""
        X = np.zeros((self.e, D), np.float32)
        if not covered:
            X[:, TANK_A], X[:, SEE_A], X[:, TANK_B], X[:, SEE_B] = self.a, 1, self.b, 1
        if sign:
            X[:, SIGN], X[:, HEAR] = np.clip((self.a if sign == "own" else self.other) + self.r.normal(0, .02, self.e), 0, 1), 1
        X[:, TAP_A], X[:, TAP_B], X[:, 8] = self.taps[:, 0], self.taps[:, 1], 1
        return X

    def drain(self):
        for k in ("a", "b", "other"):
            setattr(self, k, np.maximum(0, getattr(self, k) - self.r.random(self.e) * .06))
        self.other = np.where(self.r.random(self.e) < 1 / 30, 1, self.other)
        self.taps = self.r.random((self.e, 2)) < .3

    def eased(self):
        now = self.need()
        out, self.was = self.was - now, now
        return out

    def held(self):
        """Nothing can be done; the tanks are filled at random times."""
        self.drain()
        self.a, self.b = np.where(self.r.random(self.e) < 1 / 30, 1, self.a), np.where(self.r.random(self.e) < 1 / 30, 1, self.b)
        return self.eased()

    def act(self, k):
        self.a = np.where((k == 0) & self.taps[:, 0], 1, self.a)
        self.b = np.where((k == 1) & self.taps[:, 1], 1, self.b)
        self.drain()
        return self.eased() + .05 * (k == 2)


class Net:
    def __init__(self, seed, hidden=48, lr=2e-3):
        r = np.random.default_rng(seed)
        shape, scale = [(D, hidden), (hidden, hidden), (hidden, ACTS), (hidden, 1), (hidden, 3)], (1, 1, .01, .1, .1)
        self.P = [(r.normal(0, 1 / np.sqrt(a), (a, b)) * g).astype(np.float32) for (a, b), g in zip(shape, scale)]
        self.M, self.V, self.u, self.lr = [np.zeros_like(p) for p in self.P], [np.zeros_like(p) for p in self.P], 0, lr

    def trunk(self, X):
        h1 = np.tanh(X @ self.P[0])
        return h1, np.tanh(h1 @ self.P[1])

    def acts(self, X):
        z = self.trunk(X)[1] @ self.P[2]
        z = np.exp(z - z.max(1, keepdims=True))
        return z / z.sum(1, keepdims=True)

    def value(self, X):
        return (self.trunk(X)[1] @ self.P[3])[:, 0]

    def step(self, grads):
        self.u += 1
        for i, g in enumerate(grads):
            if g is None:
                continue
            self.M[i] = .9 * self.M[i] + .1 * g
            self.V[i] = .999 * self.V[i] + .001 * g ** 2
            self.P[i] -= self.lr * (self.M[i] / (1 - .9 ** self.u)) / (np.sqrt(self.V[i] / (1 - .999 ** self.u)) + 1e-8)

    def by_reward(self, X, A, G, act=True):
        """Advantage actor and critic; with act=False only the critic learns."""
        h1, h2 = self.trunk(X)
        n, adv = len(X), G - (h2 @ self.P[3])[:, 0]
        dv = (-.5 * adv / n)[:, None]
        d2, dz = dv @ self.P[3].T, None
        if act:
            z = h2 @ self.P[2]
            z = np.exp(z - z.max(1, keepdims=True))
            pi = z / z.sum(1, keepdims=True)
            lp = np.log(pi + 1e-8)
            ent = -(pi * lp).sum(1, keepdims=True)
            dz = (-(np.eye(ACTS, dtype=np.float32)[A] - pi) * ((adv - adv.mean()) / (adv.std() + 1e-6))[:, None] + .02 * pi * (lp + ent)) / n
            d2 = d2 + dz @ self.P[2].T
        d2 = d2 * (1 - h2 ** 2)
        d1 = (d2 @ self.P[1].T) * (1 - h1 ** 2)
        return [X.T @ d1, h1.T @ d2, h2.T @ dz if act else None, h2.T @ dv, None]

    def by_filling_in(self, X, r):
        """Cover tanks and sign at random and say what is under the cover (what was not there to begin with is not asked for)."""
        n, C = len(X), X.copy()
        want, there = X[:, [TANK_A, TANK_B, SIGN]], X[:, [SEE_A, SEE_B, HEAR]]
        for v, s in ((TANK_A, SEE_A), (TANK_B, SEE_B), (SIGN, HEAR)):
            hide = r.random(n) < .5
            C[hide, v] = C[hide, s] = 0
        h1, h2 = self.trunk(C)
        d = (h2 @ self.P[4] - want) * there / n
        d2 = (d @ self.P[4].T) * (1 - h2 ** 2)
        d1 = (d2 @ self.P[1].T) * (1 - h1 ** 2)
        return [C.T @ d1, h1.T @ d2, None, None, h2.T @ d]


def returns(net, X, rew, gamma):
    g, out = net.value(X), []
    for q in rew[::-1]:
        g = q + gamma * g
        out.append(g)
    return np.concatenate(out[::-1]).astype(np.float32)


def raise_one(make, told, seed, envs=128, horizon=16, lesson=800, life=1500, gamma=.9):
    r, net, room = np.random.default_rng(seed), Net(seed + 1), Machine(envs, seed + 2)
    memory = []
    for _ in range(lesson):                                                                       # the lesson
        xs, rew = [], []
        for _ in range(horizon):
            xs.append(room.see(told))
            rew.append(room.held())
        XX = np.concatenate(xs)
        memory.append(XX)
        if make == 1:
            net.step(net.by_reward(XX, None, returns(net, room.see(told), rew, gamma), act=False))
        if make == 2:
            net.step(net.by_filling_in(np.concatenate(memory[-64:])[r.integers(min(len(memory), 64) * len(XX), size=len(XX))], r))
    memory = np.concatenate(memory[-200:])
    X = room.see(None)
    for _ in range(life):                                                                         # life
        xs, acts, rew = [], [], []
        for _ in range(horizon):
            a = (net.acts(X).cumsum(1) < r.random((envs, 1))).sum(1).clip(0, ACTS - 1)
            xs.append(X)
            acts.append(a)
            rew.append(room.act(a))
            X = room.see(None)
        XX = np.concatenate(xs)
        G = net.by_reward(XX, np.concatenate(acts), returns(net, X, rew, gamma))
        if make == 2:
            half = len(XX) // 2
            F = net.by_filling_in(np.concatenate([memory[r.integers(len(memory), size=half)], XX[r.integers(len(XX), size=half)]]), r)
            G = [g if f is None else f if g is None else g + f for g, f in zip(G, F)]
        net.step(G)
    return net


def walk(net, seed, sign, covered, envs=128, moments=600):
    room, r, xs, d = Machine(envs, seed), np.random.default_rng(seed + 1), [], []
    for t in range(moments):
        X = room.see(sign, covered)
        room.act((net.acts(X).cumsum(1) < r.random((envs, 1))).sum(1).clip(0, ACTS - 1))
        if t >= 50:
            xs.append(X)
            d.append(room.need().mean())
    X = np.concatenate(xs)
    return X[(X[:, TAP_A] == 1) & (X[:, TAP_B] == 1)], float(np.mean(d))


def ask(net, seed, covered):
    """The test. How much more often A is filled, and B, when the sign says low (under 0.25) than when it says full (0.75 and more); both taps open."""
    X, _ = walk(net, seed, "another", covered)
    pi, low, full = net.acts(X), X[:, SIGN] < .25, X[:, SIGN] >= .75
    return tuple(float(100 * (pi[low, k].mean() - pi[full, k].mean())) for k in (0, 1))


def leads(net, seed):
    """By how many points a low tank A (0.1 against 0.9) raises filling it at the end of life, and the discomfort the machine lives with."""
    X, felt = walk(net, seed, None, False)
    lo, hi = X.copy(), X.copy()
    lo[:, TANK_A], hi[:, TANK_A] = .1, .9
    return float(100 * (net.acts(lo)[:, 0].mean() - net.acts(hi)[:, 0].mean())), felt


def one(job):
    make, told, seed = job
    net = raise_one(make, told, seed)
    lead, felt = leads(net, seed + 50)
    out = dict(make=MAKES[make], lesson=told, seed=seed, lead=lead, discomfort=felt)
    for covered in (True, False):
        a, b = ask(net, seed + 60, covered)
        out["covered" if covered else "in view"] = dict(a=a, b=b, this_need=a - b)
    return out


if __name__ == "__main__":
    n = int(sys.argv[1])
    jobs = [(m, told, 10000 * m + 5000 * (told == "own") + s * 100) for s in range(n) for m in (0, 1, 2) for told in ("own", "another")]
    with get_context("fork").Pool(2) as pool:
        out = pool.map(one, jobs, chunksize=1)
    (Path(__file__).resolve().parent.parent / "results" / "silent_lesson.json").write_text(json.dumps(out, indent=0))
