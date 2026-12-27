"""The empty hand asked of strangers (S4 in PREDICTIONS.md): whose law is it?

The machine with two tanks of silent_lesson.py, and no lesson. A tap is open three moments in ten: in short spells (each moment anew), or in long ones, so that a tank runs low mostly while
its tap is shut. Whether a tap is open is shown plainly (one light: on or off), or as a riddle (two lights: open when just one of them is on), which no sum over the lights can tell.
Two makes of learner. In one the worth of an act is a sum over what is seen, as in ELEMER, and it has ELEMER's two teachers: relief, and whether the act was answered (something was filled,
some work was done). The other is a network with two hidden layers, taught by relief. Two kinds of hands: any act at any time, or filling only while the tap is open.
Asked at the end, at moments with both taps open: how much more often is A filled when it is low (0.1) than when it is full (0.9)?

    python3 empty_hand.py 10 0 ../results/empty_hand.json        # ten learners of each kind, five networks (an hour on one core)"""
import json
import sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import silent_lesson as L                                                                          # noqa: E402

L.D = D = 11                                                                                       # two more lights
from silent_lesson import ACTS, TANK_A, TAP_A, TAP_B, Machine, Net, returns                        # noqa: E402
RIDDLE_A, RIDDLE_B = 9, 10


class Spells(Machine):
    """Taps that stay as they are for a while: shut for `shut` moments on average, open for 3/7 of that."""
    shut, riddle = 0, False

    def see(self, sign, covered=False):
        X = super().see(sign, covered)
        if self.riddle:
            u = self.r.random((self.e, 2)) < .5
            X[:, TAP_A], X[:, TAP_B], X[:, RIDDLE_A], X[:, RIDDLE_B] = u[:, 0], u[:, 1], u[:, 0] ^ self.taps[:, 0], u[:, 1] ^ self.taps[:, 1]
        return X

    def drain(self):
        taps = self.taps
        super().drain()
        if self.shut:
            change = self.r.random((self.e, 2)) < np.where(taps, 7 / (3 * self.shut), 1 / self.shut)
            self.taps = taps ^ change


MAKES = ("sums", "two hidden layers")


def is_open(X, riddle):
    """Which taps are open, read off what was shown."""
    return np.stack([(X[:, TAP_A] > 0) ^ (X[:, RIDDLE_A] > 0), (X[:, TAP_B] > 0) ^ (X[:, RIDDLE_B] > 0)] if riddle else [X[:, TAP_A] > 0, X[:, TAP_B] > 0], 1)


def allowed(X, hands, riddle):
    M = np.ones((len(X), ACTS), bool)
    if hands:
        M[:, :2] = is_open(X, riddle)
    return M


def masked(p, M):
    p = p * M
    return p / p.sum(1, keepdims=True)


class Adder:
    """The worth of an act is a sum over what is seen; the more it is worth, the more often it is done. V: relief. W: was the act answered?"""
    def __init__(self, temp=.1, lr=.02):
        self.V, self.W, self.temp, self.lr = np.zeros((D, ACTS)), np.zeros((D, ACTS)), temp, lr

    def acts(self, X):
        q = X @ (self.V + self.W) / self.temp
        q = np.exp(q - q.max(1, keepdims=True))
        return q / q.sum(1, keepdims=True)


def raise_one(make, shut, hands, riddle, seed, envs=128, horizon=16, life=1500, gamma=.9):
    r, room = np.random.default_rng(seed), Spells(envs, seed + 2)
    room.shut, room.riddle = shut, riddle
    net = Net(seed + 1) if make else Adder()
    X = room.see(None)
    draw = lambda X: (masked(net.acts(X), allowed(X, hands, riddle)).cumsum(1) < r.random((len(X), 1))).sum(1).clip(0, ACTS - 1)     # noqa: E731
    a = draw(X)
    for _ in range(life):
        xs, acts, rew = [], [], []
        for _ in range(horizon):
            xs.append(X), acts.append(a)
            did = (a == 2) | (a == 0) & room.taps[:, 0] & (room.a < .97) | (a == 1) & room.taps[:, 1] & (room.b < .97)
            q = room.act(a)
            rew.append(q)
            Y = room.see(None)
            b = draw(Y)
            if not make:                                                                          # learned from the act taken next, as ELEMER's
                miss = q + gamma * (Y @ net.V)[np.arange(envs), b] - (X @ net.V)[np.arange(envs), a]
                wrong = did - (X @ net.W)[np.arange(envs), a]
                for k in range(ACTS):
                    on = a == k
                    if on.any():
                        net.V[:, k] += net.lr * (miss[on] @ X[on]) / on.sum()
                        net.W[:, k] += net.lr * (wrong[on] @ X[on]) / on.sum()
            X, a = Y, b
        if make:
            XX = np.concatenate(xs)
            net.step(net.by_reward(XX, np.concatenate(acts), returns(net, X, rew, gamma)))
    return net


def one(job):
    make, shut, hands, riddle, seed = job
    net = raise_one(make, shut, hands, riddle, seed)
    room, r, xs, felt = Spells(256, seed + 50), np.random.default_rng(seed + 51), [], []
    room.shut, room.riddle = shut, riddle
    for t in range(800):
        X = room.see(None)
        room.act((masked(net.acts(X), allowed(X, hands, riddle)).cumsum(1) < r.random((256, 1))).sum(1).clip(0, ACTS - 1))
        if t >= 100:
            xs.append(X)
            felt.append(room.need().mean())
    X = np.concatenate(xs)
    low, full = X[:, TANK_A] < .25, X[:, TANK_A] >= .75
    on = is_open(X, riddle)
    out = dict(open_when_low=float(on[low, 0].mean()), open_when_full=float(on[full, 0].mean()))
    X = X[on.all(1)]
    lo, hi = X.copy(), X.copy()
    lo[:, TANK_A], hi[:, TANK_A] = .1, .9
    p, q = net.acts(lo)[:, 0].mean(), net.acts(hi)[:, 0].mean()
    return dict(make=MAKES[make], shown=("plainly", "as a riddle")[riddle], shut=shut, hands=("any time", "only while open")[hands], seed=seed, low=float(100 * p), full=float(100 * q),
                lead=float(100 * (p - q)), discomfort=float(np.mean(felt)), **out)


if __name__ == "__main__":
    n, first = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 0
    jobs = [(m, s, h, q, 100000 + 10000 * m + 1000 * (s > 0) + 500 * h + 5000 * q + k) for m in (0, 1) for k in range(first, first + (n // 2 if m else n)) for q in (0, 1) for s in (0, 15) for h in ((0,) if m else (0, 1))]
    with get_context("fork").Pool(2) as pool:
        out = pool.map(one, jobs, chunksize=1)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(out, indent=0))
    seen = []
    for o in out:
        key = (o["make"], o["shown"], o["shut"], o["hands"])
        if key in seen:
            continue
        seen.append(key)
        q = [x for x in out if (x["make"], x["shown"], x["shut"], x["hands"]) == key]
        f = lambda k: np.mean([x[k] for x in q])                                                   # noqa: E731
        print(f"{key[0]:18} shown {key[1]:12} shut {key[2]:3} fills {key[3]:16} lead {f('lead'):6.1f} ({min(x['lead'] for x in q):.0f} to {max(x['lead'] for x in q):.0f}) | fills A low {f('low'):5.1f} full {f('full'):5.1f} | open when A low {f('open_when_low'):.2f} full {f('open_when_full'):.2f} | discomfort {f('discomfort'):.2f}")
