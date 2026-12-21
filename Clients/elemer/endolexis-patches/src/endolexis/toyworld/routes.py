"""Routes between words: the first step toward a concept space (3 December 2026).

An Olvasó's words are landmarks: each knows what tends to be felt after it, nothing about the other words. Here a
mind also keeps routes between its words, from what actually happened to it (decided with the user, 3 Dec 2026):

  * A route a -> b: word b began after word a began. Succession only, for now (before/after); "inside" and the
    body's own directions come later.
  * Its LENGTH is the experiences in between: how many conscious experiences lay between a and b, not the time it
    took. An experience is a word beginning that reads a state (reading a state is being conscious of it); a word
    that begins without reading anything passes unnoticed, and so does a word that simply goes on. A long
    uneventful wait is a short route. A mind conscious of little has a compressed map; it unfolds as reading grows.
  * Its STRENGTH is how often b came after a, and how much more often than b comes after anything (the lift:
    times(a,b) * all / (times a led anywhere * times anything led to b)). A route lasts only if b follows a more
    than by chance (lift >= `min_lift`): words that merely happen in the same stretch of time are not a route.
    Length and strength are kept apart.
  * The reach: a route is counted only while at most `reach` conscious experiences lie in between.
  * Routes are counted while awake and settled in sleep (`settle`): a route met on `route_min` occasions lasts. A
    word with no lasting route is an orphan; an orphan's first lasting route is a click, logged with its moment.
  * The map's first use: a word that cannot read yet may read the present feeling THROUGH a neighbour on a short,
    lasting route, borrowing the neighbour's meaning at the same delay. The neighbour's meaning must pass every
    check a reading needs, and the route must have held when tried (its borrowed readings fit more often than not,
    over `trial_min` tries), or it may not lend. Borrowed readings are marked (`borrowed_via`) and counted apart.
  * along=True (3 Dec 2026, second try): read ALONG a route, not beside it. Only forward routes lend: if v usually
    begins about D moments after w (and does so steadily), then w seen L moments ago reads the present through v's
    meaning at delay L - D: "after this comes that, and after that comes this feeling". The control (shuffle) keeps
    each word's delays but gives them random words.
"""
from collections import Counter, deque, defaultdict

import numpy as np

from .olvaso import Olvaso


class MappedOlvaso(Olvaso):
    def __init__(self, *a, map_on=True, borrow=False, reach=3, route_min=3, max_len=1.0, trial_min=10,
                 trial_hold=0.5, min_lift=2.0, shuffle=False, along=False, max_dt_spread=0.5, **kw):
        super().__init__(*a, **kw)
        self.map_on, self.borrow = map_on, borrow
        self.reach, self.route_min, self.max_len = reach, route_min, max_len
        self.trial_min, self.trial_hold = trial_min, trial_hold
        self.min_lift = min_lift
        self.along, self.max_dt_spread = along, max_dt_spread
        self.fwd = {}                          # word -> [(next word, typical delay in moments)] (along)
        self.shuffle = shuffle                 # a control: each word gets as many neighbours, but random ones
        self.shuffle_rng = np.random.default_rng(12345)
        self.routes = {}                       # (a, b) -> [times, sum of lengths, last moment]
        self.pending = deque()                 # onsets not yet settled: [word, moment, conscious]
        self.settled = deque(maxlen=64)        # settled onsets, oldest first
        self.last_word = -1
        self.neigh = defaultdict(list)         # word -> lasting short neighbours (both directions)
        self.linked = set()                    # words with a lasting route
        self.clicks = []                       # (moment, word)
        self.trials = defaultdict(lambda: [0, 0])   # (word, neighbour, felt) -> [tries, fits]
        self.borrowed_via = np.full(self.nf, -1)
        self.conscious_onsets = 0

    # --- reading, with the map --------------------------------------------------------------------------------------
    def _eligible(self, words, lags):
        cnt = self.cnt[words, lags]
        var = self.m2[words, lags] / np.maximum(cnt - 1, 1)
        ok = (cnt >= self.min_count) & (var < self.consistency)
        ok &= (self.word_episodes[words] >= self.min_episodes)[:, None]
        if self.doubt_memory is not None:
            ok &= (self.dn[words, lags] >= self.doubt_min) & (self.dvar[words, lags] < self.doubt_limit)
        if getattr(self, "min_occasions", None):
            ok &= (self._occasions()[words, lags] >= self.min_occasions)[:, None]
        return ok

    def _read(self, f_z):
        readings = super()._read(f_z)
        self.borrowed_via = np.full(self.nf, -1)
        if not (self.map_on and self.borrow) or self.fnorm.n < 200:
            return readings
        unread = readings == -1
        if self.along:
            return self._read_along(f_z, readings, unread)
        if not unread.any() or not self.neigh:
            return readings
        words, lags = self._candidates()
        if words is None:
            return readings
        own_ok = self._eligible(words, lags)
        best = np.full(self.nf, np.inf)
        pick = [None] * self.nf
        for i, (w, lag) in enumerate(zip(words, lags)):
            nb = self.neigh.get(int(w))
            if not nb:
                continue
            need = unread & ~own_ok[i]
            if not need.any():
                continue
            vs = np.array(nb)
            ok = self._eligible(vs, np.full(len(vs), lag))
            if self.slow_fit and self.doubt_memory is not None:
                ok &= (self.dmean[vs, lag] - f_z[None, :]) ** 2 < self.fit
            err = (self.mean[vs, lag] - f_z[None, :]) ** 2
            for j, v in enumerate(vs):
                for d in np.nonzero(need & ok[j])[0]:
                    tr = self.trials[(int(w), int(v), int(d))]
                    fits = err[j, d] < self.fit
                    tr[0] += 1                              # the route is tried: does the neighbour's meaning fit?
                    tr[1] += fits
                    if fits and tr[0] >= self.trial_min and tr[1] / tr[0] >= self.trial_hold and err[j, d] < best[d]:
                        best[d], pick[d] = err[j, d], (int(w), int(v))
        for d in range(self.nf):
            if pick[d] is not None:
                readings[d] = pick[d][0]
                self.borrowed_via[d] = pick[d][1]
        if self.adapt is not None:                          # habituated states stay disregarded
            first = self.nf_in if self.adapt_mode == "both" else 0
            quiet = np.abs(f_z[first:]) < self.salience
            sub = readings[first:]
            sub[quiet & (sub >= 0) & (self.borrowed_via[first:] >= 0)] = -2
        return readings

    def _read_along(self, f_z, readings, unread):
        if not unread.any() or not self.fwd:
            return readings
        words, lags = self._candidates()
        if words is None:
            return readings
        own_ok = self._eligible(words, lags)
        best = np.full(self.nf, np.inf)
        pick = [None] * self.nf
        for i, (w, lag) in enumerate(zip(words, lags)):
            nxt = self.fwd.get(int(w))
            if not nxt:
                continue
            need = unread & ~own_ok[i]
            if not need.any():
                continue
            for v, d in nxt:
                lag2 = int(lag) - d
                if lag2 < 0 or lag2 > self.max_lag:
                    continue
                ok = self._eligible(np.array([v]), np.array([lag2]))[0]
                if self.slow_fit and self.doubt_memory is not None:
                    ok &= (self.dmean[v, lag2] - f_z) ** 2 < self.fit
                err = (self.mean[v, lag2] - f_z) ** 2
                for dd in np.nonzero(need & ok)[0]:
                    tr = self.trials[(int(w), int(v), int(dd))]
                    fits = err[dd] < self.fit
                    tr[0] += 1
                    tr[1] += fits
                    if fits and tr[0] >= self.trial_min and tr[1] / tr[0] >= self.trial_hold and err[dd] < best[dd]:
                        best[dd], pick[dd] = err[dd], (int(w), int(v))
        for dd in range(self.nf):
            if pick[dd] is not None:
                readings[dd] = pick[dd][0]
                self.borrowed_via[dd] = pick[dd][1]
        return readings

    # --- living: onsets, consciousness, routes ---------------------------------------------------------------------
    def live(self, sensed, felt):
        brightness, readings = super().live(sensed, felt)
        if not self.map_on:
            return brightness, readings
        t = self.t - 1
        w = int(self.sensed_word)
        if w >= 0 and w != self.last_word:
            self.pending.append([w, t, False])
        self.last_word = w
        read_words = set(int(x) for x in readings[readings >= 0])
        for o in self.pending:                               # a beginning word that reads is a conscious experience
            if not o[2] and o[0] in read_words:
                o[2] = True
        while self.pending and t - self.pending[0][1] >= self.window:
            b = self.pending.popleft()
            self.conscious_onsets += b[2]
            between = 0
            for a in reversed(self.settled):                 # most recent first
                if a[0] != b[0]:
                    r = self.routes.get((a[0], b[0]))
                    dt = b[1] - a[1]
                    if r is None:
                        self.routes[(a[0], b[0])] = [1, between, t, dt, dt * dt]
                    else:
                        r[0] += 1
                        r[1] += between
                        r[2] = t
                        r[3] += dt
                        r[4] += dt * dt
                between += a[2]
                if between > self.reach:
                    break
            self.settled.append(b)
        return brightness, readings

    def settle(self, forget_after=20000):
        """Done in sleep: routes met often enough last; the rest wait, or fade if long unmet. Returns clicks."""
        if not self.map_on:
            return []
        t = self.t
        for k in [k for k, r in self.routes.items() if r[0] < self.route_min and t - r[2] > forget_after]:
            del self.routes[k]
        neigh = defaultdict(list)
        linked = set()
        out, inn = defaultdict(int), defaultdict(int)
        for (a, b), (n, *_) in self.routes.items():
            out[a] += n
            inn[b] += n
        total = max(sum(out.values()), 1)
        self.lift = {}
        fwd = defaultdict(list)
        for (a, b), (n, s, _, sdt, sdt2) in self.routes.items():
            if n < self.route_min or not (self.alive[a] and self.alive[b]):
                continue
            lift = n * total / (out[a] * inn[b])
            self.lift[(a, b)] = lift
            if lift < self.min_lift:
                continue
            linked.update((a, b))
            if s / n <= self.max_len:
                neigh[a].append(b)
                neigh[b].append(a)
                mdt = sdt / n
                sd = np.sqrt(max(sdt2 / n - mdt * mdt, 0.0))
                if sd <= self.max_dt_spread * max(mdt, 1.0):      # v follows w at a steady delay
                    fwd[a].append((b, int(round(mdt))))
        new = [(t, w) for w in linked - self.linked]
        self.clicks += new
        self.neigh = {w: sorted(set(v)) for w, v in neigh.items()}
        self.fwd = dict(fwd)
        if self.shuffle:
            alive = np.nonzero(self.alive[:self.n_words])[0]
            self.fwd = {w: [(int(self.shuffle_rng.choice(alive)), d) for _, d in v] for w, v in self.fwd.items()}
            self.neigh = {w: sorted(set(int(x) for x in self.shuffle_rng.choice(alive, len(v)))) for w, v in
                          self.neigh.items()}
        self.linked = linked
        return new

    def lasting(self):
        """(a, b, times, mean length) for every lasting route."""
        lift = getattr(self, "lift", {})
        return [(a, b, n, s / n) for (a, b), (n, s, *_) in self.routes.items()
                if n >= self.route_min and lift.get((a, b), 0) >= self.min_lift]


class WordMap:
    """(3 December 2026) The same routes, for a mind of many vocabularies (the island minds), only watched: the mind
    does not use them. Words are in shared numbering (all vocabularies); routes may run from a word of one sense to a
    word of another. Words that begin in the same moment are not a succession (that would be "together", for later).

    observe() each waking moment with the words sensed now (one per vocabulary) and the readings (the words reading
    each felt state); settle() as the mind falls asleep.

    (5 December 2026) The second relation, "together": words that begin within `together_within` moments of each
    other (half a second) are linked, in any two senses, whichever came first. A link lasts like a route: met
    `route_min` times, and more often than chance (lift over how often each word begins). A heard syllable and what
    is seen at the same time can now be kept together: for the hearer, the nearest thing to joint attention. Each word also keeps where the body was when it began
    (for comparing the map with the island from outside)."""

    def __init__(self, window=6, reach=3, route_min=3, min_lift=2.0, keep=48, forget_after=2400, together_within=2):
        self.window, self.reach, self.route_min, self.min_lift = window, reach, route_min, min_lift
        self.forget_after = forget_after
        self.routes = {}                       # (a, b) -> [times, sum of lengths, last moment, sum of delays]
        self.pending = deque()                 # [word, moment, conscious]
        self.settled = deque(maxlen=keep)
        self.last = None
        self.lasting_ = []
        self.linked = set()
        self.clicks = []                       # (moment, word)
        self.conscious, self.onsets = 0, 0
        self.place = {}                        # word -> [onsets, sum x, sum z]
        self.together_within = together_within
        self.together = {}                     # a << 21 | b (a < b) -> times << 32 | last moment (plain ints)
        self.tog_v = 2
        self.begun = defaultdict(int)          # word -> how many times it began (settled)
        self.together_lasting = []

    def observe(self, t, words, readings, pos=None):
        if self.last is None or len(self.last) != len(words):
            self.last = [-1] * len(words)
        for i, w in enumerate(words):
            if w >= 0 and w != self.last[i]:
                self.pending.append([int(w), t, False])
                if pos is not None:
                    p = self.place.setdefault(int(w), [0, 0.0, 0.0])
                    p[0] += 1
                    p[1] += float(pos[0])
                    p[2] += float(pos[2])
            self.last[i] = w
        read = set(int(x) for x in np.asarray(readings) if x >= 0)
        for o in self.pending:
            if not o[2] and o[0] in read:
                o[2] = True
        while self.pending and t - self.pending[0][1] >= self.window:
            b = self.pending.popleft()
            self.onsets += 1
            self.conscious += b[2]
            if not hasattr(self, "together"):            # a map from before "together" (5 Dec 2026)
                self.together, self.begun, self.together_lasting = {}, defaultdict(int), []
                self.together_within = 2
            if getattr(self, "tog_v", 1) < 2:
                # (5 Dec 2026) kept as plain numbers, not small lists: tens of thousands of lists kept Python's garbage
                # collector busy (up to 0.25 s at a time in the first run with "together")
                self.together = {(a << 21) | b: (n << 32) | last for (a, b), (n, last) in self.together.items()}
                self.tog_v = 2
            self.begun[b[0]] += 1
            for a in reversed(self.settled):              # words that began together with this one
                if b[1] - a[1] > self.together_within:
                    break
                if a[0] != b[0]:
                    k = (a[0] << 21) | b[0] if a[0] < b[0] else (b[0] << 21) | a[0]
                    v = self.together.get(k, 0)
                    self.together[k] = (((v >> 32) + 1) << 32) | t
            between = 0
            for a in reversed(self.settled):
                if a[1] < b[1] and a[0] != b[0]:
                    k = (a[0], b[0])
                    r = self.routes.get(k)
                    if r is None:
                        self.routes[k] = [1, between, t, b[1] - a[1]]
                    else:
                        r[0] += 1
                        r[1] += between
                        r[2] = t
                        r[3] += b[1] - a[1]
                between += a[2]
                if between > self.reach:
                    break
            self.settled.append(b)

    def settle(self, t, alive):
        """In sleep: unconfirmed routes fade, the rest are weighed (met often enough, and more than by chance).
        Done all at once (the toy world); on the island it is spread over the sleep (begin_settle, then step)."""
        self.begin_settle(t, alive)
        while self.step(10 ** 9):
            pass

    def begin_settle(self, t, alive):
        """(4 Dec 2026) The night run showed a whole settling at once held the island up for 0.1-0.6 s, longer as the
        routes grew. It is now spread over the sleep: a little in each moment the mind sleeps."""
        self._job = self._settling(t, np.asarray(alive))

    def step(self, budget=4000):
        """Go on settling for about `budget` routes; False when done (or nothing to do)."""
        job = getattr(self, "_job", None)
        if job is None:
            return False
        try:
            next(job)
            job.send(budget)
            return True
        except StopIteration:
            self._job = None
            return False

    def _settling(self, t, alive):
        budget = yield
        ok = lambda w: w < len(alive) and alive[w]
        items = list(self.routes.items())
        out, inn = defaultdict(int), defaultdict(int)
        gone, done = [], 0
        for k, r in items:
            if (r[0] < self.route_min and t - r[2] > self.forget_after) or not (ok(k[0]) and ok(k[1])):
                gone.append(k)
            else:
                out[k[0]] += r[0]
                inn[k[1]] += r[0]
            done += 1
            if done >= budget:
                yield
                budget = yield
                done = 0
        for k in gone:
            self.routes.pop(k, None)
        total = max(sum(out.values()), 1)
        lasting, linked = [], set()
        gone = set(gone)
        for k, (n, s, _, sdt) in items:
            if k not in gone and n >= self.route_min and n * total / (out[k[0]] * inn[k[1]]) >= self.min_lift:
                lasting.append((k[0], k[1], n, s / n, sdt / n))
                linked.update(k)
            done += 1
            if done >= budget:
                yield
                budget = yield
                done = 0
        tog = getattr(self, "together", {})
        if getattr(self, "tog_v", 1) < 2:
            tog = self.together = {(a << 21) | b: (n << 32) | last for (a, b), (n, last) in tog.items()}
            self.tog_v = 2
        begun = getattr(self, "begun", {})
        all_begun = max(sum(begun.values()), 1)
        tl, gone_t = [], []
        M21, M32 = (1 << 21) - 1, (1 << 32) - 1
        for key, v in list(tog.items()):
            k, n, last = (key >> 21, key & M21), v >> 32, v & M32
            if (n < self.route_min and t - last > self.forget_after) or not (ok(k[0]) and ok(k[1])):
                gone_t.append(k)
            elif n >= self.route_min:
                # chance: how often the two would begin within the same half second if they began independently
                expect = begun.get(k[0], 0) * begun.get(k[1], 0) * (2 * self.together_within + 1) / all_begun
                # more often than chance: twice as often, and clearly beyond chance's own scatter (3 sd)
                if n >= self.min_lift * max(expect, 1e-9) and n >= expect + 3 * np.sqrt(max(expect, 1e-9)):
                    tl.append((k[0], k[1], n))
                    linked.update(k)
            done += 1
            if done >= budget:
                yield
                budget = yield
                done = 0
        for k in gone_t:
            tog.pop((k[0] << 21) | k[1], None)
        for w in [w for w in list(begun) if not ok(w)]:
            del begun[w]
        # (5 Dec 2026, night) kept as arrays, not tens of thousands of tuples, which kept the garbage collector busy;
        # and only the last 5000 clicks are kept (with a running count)
        self.together_lasting = np.array(tl, dtype=np.int64).reshape(-1, 3)
        new = [(t, w) for w in linked - self.linked]
        self.n_clicks = getattr(self, "n_clicks", len(self.clicks)) + len(new)
        self.clicks = (self.clicks + new)[-5000:]
        self.lasting_ = np.array(lasting, dtype=float).reshape(-1, 5)
        self.linked = linked
        for w in [w for w in self.place if not ok(w)]:
            del self.place[w]

    def __getstate__(self):
        d = dict(self.__dict__)
        d.pop("_job", None)                   # a settling in progress is not saved; the next sleep settles again
        return d

    def summary(self, offsets=None, letters=None, alive=None, clicks_since=0):
        L = np.asarray(self.lasting_, dtype=float).reshape(-1, 5)
        lengths = L[:, 3] if len(L) else np.zeros(1)
        out = {"routes_counted": len(self.routes), "routes_lasting": len(L), "words_linked": len(self.linked),
               "length_mean": round(float(lengths.mean()), 3),
               "length_quartiles": [round(float(q), 2) for q in np.quantile(lengths, [0.25, 0.5, 0.75])],
               "conscious_share_of_onsets": round(self.conscious / max(self.onsets, 1), 3),
               "clicks": len([c for c in self.clicks if c[0] >= clicks_since])}
        TL = np.asarray(getattr(self, "together_lasting", []), dtype=np.int64).reshape(-1, 3)
        out["together_counted"] = len(getattr(self, "together", {}))
        out["together_lasting"] = len(TL)
        if alive is not None:
            n_alive = int(np.sum(alive))
            out["orphans"] = round(1 - len(self.linked) / max(n_alive, 1), 3)
        if offsets is not None and letters is not None and len(L):
            part = lambda w: letters[int(np.searchsorted(offsets, w, side="right") - 1)]
            pairs = Counter(part(a) + part(b) for a, b, *_ in L)
            out["across_senses"] = round(sum(v for k, v in pairs.items() if k[0] != k[1]) / len(L), 3)
            out["most_common_sense_pairs"] = dict(pairs.most_common(8))
            if len(TL):
                tp = Counter("".join(sorted(part(a) + part(b))) for a, b, _ in TL)
                out["together_across_senses"] = round(sum(v for k, v in tp.items() if k[0] != k[1]) / len(TL), 3)
                out["together_most_common"] = dict(tp.most_common(8))
        return out

    def dump(self, offsets=None, letters=None):
        """The lasting routes and where each word tends to begin, for comparing maps afterwards."""
        part = (lambda w: letters[int(np.searchsorted(offsets, w, side="right") - 1)]) if letters else (lambda w: "")
        TL = np.asarray(getattr(self, "together_lasting", []), dtype=np.int64).reshape(-1, 3)
        L = np.asarray(self.lasting_, dtype=float).reshape(-1, 5)
        words = ({int(w) for a, b, *_ in L for w in (a, b)} | {int(w) for a, b, _ in TL for w in (a, b)}
                 | set(self.place))
        return {"routes": [[int(a), int(b), int(n), round(float(l), 3), round(float(d), 1)] for a, b, n, l, d in L],
                "together": [[int(a), int(b), int(n)] for a, b, n in TL],
                "words": {int(w): {"sense": part(w), "onsets": self.place.get(w, [0])[0],
                                   "x": round(self.place[w][1] / self.place[w][0], 1) if self.place.get(w, [0])[0] else None,
                                   "z": round(self.place[w][2] / self.place[w][0], 1) if self.place.get(w, [0])[0] else None}
                          for w in words}}
