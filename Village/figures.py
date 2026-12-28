"""The figures of papers 10 to 12, from results/.      python3 figures.py  writes them to Studies/leading-and-knowing/papers/figures"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import experiments as E
import judge as J
import laws as L
import measures as A

OUT = Path(__file__).resolve().parents[1] / "Studies" / "leading-and-knowing" / "papers" / "figures"
WATER, FRUIT, FLOWER, GREY, INK = "#0062a8", "#c03d0c", "#a4117f", "#6b6b6b", "#1a1a1a"
BASE, SMALL = 9, 8


def letter(ax, s, dx=-.16):
    ax.text(dx, 1.06, s, transform=ax.transAxes, fontweight="bold", fontsize=BASE + 1, va="bottom")


def words_and_worth():
    r = E.load("W1_W2")
    ears = r["ears"]
    agree, t = J.col(ears, "agree"), np.arange(1, 401)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.05, 2.75), layout="constrained", width_ratios=[1.25, 1.05, 1])
    for k, name, colour, dash in ((J.FRUIT, "fruit", FRUIT, "--"), (J.WATER, "water", WATER, "-"), (J.FLOWER, "a flower that\nnobody needs", FLOWER, "-."), (J.SECRET, "a thing that only\none or two can see", GREY, ":")):
        lo, mid, hi = np.percentile(100 * agree[:, :40, k], [25, 50, 75], 0)
        a.fill_between(np.r_[0, t[:40]], np.r_[0, lo], np.r_[0, hi], color=colour, alpha=.16, lw=0)
        a.plot(np.r_[0, t[:40]], np.r_[0, mid], dash, color=colour, lw=1.8, label=name)
    a.legend(loc="center right", bbox_to_anchor=(1.02, .5), handlelength=2.1, labelspacing=.6, borderaxespad=0)
    a.set(xlim=(0, 40), ylim=(-3, 104), xlabel="thousand moments", ylabel="pairs with the same word, %", xticks=[0, 10, 20, 30, 40], yticks=[0, 25, 50, 75, 100])
    a.set_title("Words come about")
    n = J.col(ears, "by_need").sum(0)
    p = 100 * n[..., 0] / n[..., 1]
    for k, (name, colour, mark) in enumerate((("thirsty", WATER, "o"), ("hungry", FRUIT, "s"), ("neither", GREY, "^"))):
        b.plot(np.arange(3) + (k - 1) * .2, p[:, k], mark, color=colour, ms=6, label=name)
    b.set(xlim=(-.5, 2.5), ylim=(0, 104), xticks=[0, 1, 2], xticklabels=["water", "fruit", "a flower"], xlabel="told of", ylabel="sets out for it, % of choices", yticks=[0, 25, 50, 75, 100])
    b.legend(loc="upper right", bbox_to_anchor=(1.02, .93), handletextpad=.1, borderaxespad=0)
    b.set_title("The need decides")
    rng = np.random.default_rng(0)
    for k, (name, colour) in enumerate((("ears", WATER), ("given", GREY), ("scrambled", GREY), ("deaf", INK))):
        d = J.col(r[name], "discomfort")
        c.plot(k + rng.uniform(-.24, .24, len(d)), d, "o", color=colour, ms=2.6, alpha=.45, mew=0)
        c.plot([k - .32, k + .32], [np.median(d)] * 2, color=colour, lw=2.2)
    c.set(xlim=(-.6, 3.6), ylim=(0, .65), xticks=range(4), ylabel="discomfort", yticks=[0, .2, .4, .6])
    c.set_xticks(range(4), ["their\nown", "ours", "by\nchance", "deaf"])
    c.set_title("What they are worth")
    for ax, s in zip((a, b, c), "abc"):
        letter(ax, s, -.2)
    return fig, "words_and_worth.png"


def law_cells():
    """Every setting in which a law was asked where a word ends: [(what takes the company away, strength by law, needed, strength counted, shared, unlikeness by law, allowed, believed)]"""
    out = []
    for x in J.cells(E.load("W4"), ("eye", "alike", "margin", "public")):
        s, v = L.thing(x["company"], x["usual"])
        out.append(("thing", s, x["margin"], x["sure"], x["agree"], v, x["alike"], x["believed"]))
    rows = [dict(eye=x["eye"], faint=x["faint"], teach=x["teach"], word=w, **x[w]) for x in E.load("W6") for w in E.WORDS]
    for x in J.cells(rows, ("eye", "faint", "teach", "word")):
        s, v = L.thing(x["company"], x["usual"])
        out.append(("news", s, E.U["margin"], x["sure"], x["agree"], v, E.U["alike"], x["believed"]))
    for x in J.cells(E.load("W16"), ("mishear", "stands_out", "alike", "shared")):
        s, v = L.feeling(x["shared"], noise=x["noise"], stands_out=x["stands_out"], urge=E.U["urge"], breath=E.U["breath"])
        out.append(("feeling", s, E.U["margin"], x["sure"], x["agree"], v, x["alike"], x["believed"]))
    return out


KINDS = (("thing", "not all can see it", WATER, "o"), ("news", "it is also news", FRUIT, "s"), ("feeling", "a feeling partly shared", FLOWER, "^"))


def company():
    c = law_cells()
    fig, (a, b, d) = plt.subplots(1, 3, figsize=(7.05, 2.95), layout="constrained")
    a.plot([0, 1], [0, 1], color=GREY, lw=1, zorder=0)
    for k, name, colour, mark in KINDS:
        x = np.array([[float(v) for v in q[1:]] for q in c if q[0] == k])
        kw = dict(color=colour, ms=4.6, alpha=.75, mew=0, ls="none")
        a.plot(x[:, 0], x[:, 2], mark, label=name, **kw)
        b.plot(np.clip(x[:, 0] / x[:, 1], .15, None), 100 * x[:, 3], mark, **kw)
        d.plot(np.clip(x[:, 4] / x[:, 5], .02, None), 100 * x[:, 6], mark, **kw)
    a.set(xlim=(0, 1.03), ylim=(0, 1.03), xlabel="strength of the word, by the law", ylabel="strength of the word, counted", xticks=[0, .25, .5, .75, 1], yticks=[0, .25, .5, .75, 1])
    a.set_xticks([0, .25, .5, .75, 1], ["0", "0.25", "0.5", "0.75", "1"])
    a.set_yticks([0, .25, .5, .75, 1], ["0", "0.25", "0.5", "0.75", "1"])
    a.set_title("How much it says")
    for ax, lab, ylab, title, lim, ticks in ((b, "strength / strength needed", "pairs with the same word, %", "Is it used?", (.13, 13), (.2, .5, 1, 2, 5, 10)), (d, "unlikeness / unlikeness allowed", "bodies that believe it, %", "Is it believed?", (.016, 20), (.02, .1, .5, 1, 2, 10))):
        ax.axvline(1, color=GREY, lw=1, zorder=0)
        ax.set(xscale="log", xlim=lim, ylim=(-4, 105), xlabel=lab, ylabel=ylab, yticks=[0, 25, 50, 75, 100])
        ax.set_xticks(ticks, [f"{v:g}" for v in ticks])
        ax.minorticks_off()
        ax.set_title(title)
    fig.legend(*a.get_legend_handles_labels(), loc="outside lower center", ncols=3, handletextpad=.2)
    for ax, s in zip((a, b, d), "abc"):
        letter(ax, s, -.2)
    return fig, "company.png"


def speakers():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.05, 2.9), layout="constrained", width_ratios=[1.35, 1])
    x = np.geomspace(1.001, 34, 400)
    a.plot(x, [100 * L.has_word(v, 1) for v in x], "-", color=INK, lw=1.6)
    a.plot(x, [100 * L.has_word_by_lot(v, 1) for v in x], "--", color=FLOWER, lw=1.6)
    c7 = [q for q in _speakers(E.load("W7")) if q["wake"] == -1]
    c14 = _speakers(E.load("W14"))
    a.plot([q["a"] for q in c7] + [q["a"] for q in c14 if not q["lot"]], [100 * q["has"] for q in c7] + [100 * q["has"] for q in c14 if not q["lot"]], "o", color=INK, ms=4, alpha=.6, mew=0)
    a.plot([q["a"] for q in c14 if q["lot"]], [100 * q["has"] for q in c14 if q["lot"]], "^", color=FLOWER, ms=5, alpha=.75, mew=0)
    a.set(xscale="log", xlim=(.43, 36), ylim=(-3, 104), xlabel="average stay / time a newcomer takes to learn the word", ylabel="bodies that have the village’s word, %", yticks=[0, 25, 50, 75, 100])
    a.set_xticks([.5, 1, 2, 5, 10, 20], ["0.5", "1", "2", "5", "10", "20"])
    a.minorticks_off()
    a.text(5.4, 60, "all stay equally long", color=INK, fontsize=SMALL)
    a.text(1.75, 66, "who goes is\ndrawn by lot", color=FLOWER, fontsize=SMALL, ha="right")
    a.set_title("Words and those who have them")
    r = E.load("W10")
    at, names = np.arange(7), ["2.5", "5", "10", "20", "40", "80", "160"]
    for k, name, colour, dash, mark, y in (("deaf", "among deaf bodies", INK, "--", "s", .70), ("ears", "among bodies that speak", WATER, "-", "o", .185)):
        d = np.array([[np.nan if v is None else v for v in q["early"]] for q in r[k]])
        m, lo, hi = A.ci(d)
        b.fill_between(at, lo, hi, color=colour, alpha=.2, lw=0)
        b.plot(at, m, dash, marker=mark, color=colour, ms=4, lw=1.6)
        b.text(6.1, y, name, color=colour, fontsize=SMALL, ha="right")
    b.set(xlim=(-.3, 6.3), ylim=(0, 1.08), xticks=at, xticklabels=names, xlabel="age of the newcomer, up to … thousand moments", ylabel="its discomfort", yticks=[0, .25, .5, .75, 1])
    b.set_yticks([0, .25, .5, .75, 1], ["0", "0.25", "0.5", "0.75", "1"])
    b.set_title("The first days of a newcomer")
    letter(a, "a", -.13)
    letter(b, "b", -.18)
    return fig, "speakers.png"


def _speakers(rows):
    out = []
    for x in rows:
        for w in E.WORDS:
            out.append(dict(wake=x.get("wake", -1), lot=x.get("lot", 0), bodies=x.get("bodies", 8), word=w, life=x["life"], a=x["life"] / x["learning"][w], has=x[w + " has"]))
    return J.cells(out, ("wake", "lot", "bodies", "word", "life"))


def first_reader():
    r = E.load("W12")
    fig, a = plt.subplots(figsize=(3.4, 2.9), layout="constrained")
    rng = np.random.default_rng(1)
    shared = sorted({x["shared"] for x in r if x["ear"] == "word"})
    law = [100 * np.mean([x["law"] for x in r if x["ear"] == "word" and x["shared"] == s]) for s in shared]
    a.plot(shared, law, "-", color=GREY, lw=1.6)
    for s in shared:
        y = [100 * x["high"] for x in r if x["ear"] == "word" and x["shared"] == s]
        a.plot(s + rng.uniform(-.018, .018, len(y)), y, "o", color=WATER, ms=3.6, alpha=.6, mew=0)
    y = [100 * x["high"] for x in r if x["ear"] == "elsewhere"]
    a.plot(1 + rng.uniform(-.018, .018, len(y)), y, "x", color=INK, ms=4.5, mew=1.1)
    a.text(.66, 47, "the law of the echo,\nfrom the record", color=GREY, fontsize=SMALL, ha="right", va="center")
    a.text(.9, 10, "another\nvillage’s word", color=INK, fontsize=SMALL, ha="center", va="center")
    a.set(xlim=(-.05, 1.05), ylim=(-4, 104), xlabel="how much of their movement two moods share", ylabel="its own strong mood is read, % of moments", yticks=[0, 25, 50, 75, 100])
    a.set_xticks([0, .25, .5, .75, 1], ["0", "0.25", "0.5", "0.75", "1"])
    return fig, "first_reader.png"


def late_ferry():
    r = E.load("W17")
    same = {k: 100 * J.col(v, "across")[:, :, :2].mean(2) for k, v in r.items()}                                       # [village, period]: pairs across the river with the same word, water and fruit
    got = 100 * J.col(r["late"], "understood")[:, :, :2].mean(2)
    t = (np.arange(30) + .5) * 20
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.05, 2.7), layout="constrained")
    for y, name, colour, dash in ((got, "understood", WATER, "-"), (same["late"], "the same word", FRUIT, "--")):
        m, lo, hi = A.ci(y)
        a.fill_between(t, lo, hi, color=colour, alpha=.16, lw=0)
        a.plot(t, m, dash, color=colour, lw=1.7, label=name)
    for y, name, colour, dash in ((same["first_day"], "ferry from the first day", INK, "-"), (same["late_short_memory"], "late, memory of 30 hearings", FLOWER, "-."), (same["late"], "late, 300", FRUIT, "--"),
                                  (same["late_long_memory"], "late, 1,000", GREY, ":")):
        b.plot(t, y.mean(0), dash, color=colour, lw=1.7, label=name)
    for ax in (a, b):
        ax.axvline(100, color=GREY, lw=.8)
        ax.set(xlim=(0, 600), ylim=(-3, 104), xlabel="thousand moments", yticks=[0, 25, 50, 75, 100], xticks=[0, 100, 200, 300, 400, 500, 600])
    a.set_ylabel("% of what is told, and of pairs")
    b.set_ylabel("pairs with the same word, %")
    a.set_title("A late ferry: understood first")
    b.set_title("What holds the old word is memory")
    a.legend(loc="lower right", bbox_to_anchor=(1.0, .1), handlelength=2.3)
    fig.legend(*b.get_legend_handles_labels(), loc="outside lower center", ncols=4, handlelength=2.3, columnspacing=1.4)
    letter(a, "a")
    letter(b, "b")
    return fig, "late_ferry.png"


ALL = (words_and_worth, company, speakers, late_ferry, first_reader)
# --- paper 11: looking and calling left to the hands ---------------------------------------------------------------------------------------------
def middle(a, draws=4000):
    """A mean over villages and its 95% interval."""
    return A.ci(np.asarray(a, float), draws=draws)


def each_chance(rows):
    """[village, (if needed, if not)]: water and fruit together."""
    a = J.col(rows, "led")
    return np.stack([(a[:, 0, 0, 0] + a[:, 1, 1, 0]) / 2, (a[:, 0, 0, 1] + a[:, 1, 1, 1]) / 2], 1)


def for_whom():
    r, seen = E.load("W19"), J.around_the_drink(E.load("W29")["share"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.05, 2.95), layout="constrained", width_ratios=[1.15, 1])
    t = np.arange(-60, 60, 5) + 2.5
    for k, word, colour, dash in ((0, "\"water\"", WATER, "-"), (1, "\"fruit\"", FRUIT, "--"), (2, "\"flower\"", FLOWER, "-.")):
        lo, mid, hi = np.nanpercentile(100 * seen[:, k], [25, 50, 75], 0)
        a.fill_between(t, lo, hi, color=colour, alpha=.14, lw=0)
        a.plot(t, mid, dash, color=colour, lw=1.8, label=word)
    a.axvline(0, color=INK, lw=.9)
    a.text(2, 101, "the other drinks (eats)", va="top", ha="left")
    a.set(xlim=(-60, 60), ylim=(0, 104), xlabel="moments", ylabel="says it, % of its choices there", xticks=[-60, -40, -20, 0, 20, 40, 60], xticklabels=["\u221260", "\u221240", "\u221220", "0", "20", "40", "60"], yticks=[0, 25, 50, 75, 100])
    a.legend(loc="center right", bbox_to_anchor=(1.0, .62), handlelength=2.2, borderaxespad=0)
    a.set_title("It is said until the other has drunk")
    lead = J.col(r["share"], "lead")
    for g, (k, colour) in enumerate(((0, WATER), (1, FRUIT), (2, FLOWER))):
        for q, (j, mark) in enumerate(((0, "o"), (1, "s"), (3, "^"))):
            mid, lo, hi = np.exp(middle(lead[:, k, j]))
            x = g + (q - 1) * .23
            b.plot([x, x], [lo, hi], color=colour, lw=1.2)
            b.plot(x, mid, mark, color=colour, ms=6, mec="white", mew=.5)
    b.axhline(1, color=GREY, lw=.8, ls=":")
    b.set(yscale="log", ylim=(.3, 30), xlim=(-.5, 2.5), ylabel="times as likely, high against low", yticks=[.5, 1, 2, 5, 10, 20], yticklabels=["0.5", "1", "2", "5", "10", "20"])
    b.minorticks_off()
    b.set_xticks(range(3), ["\"water\"", "\"fruit\"", "\"flower\""])
    b.legend([plt.Line2D([], [], marker=q, ls="", color=INK, ms=6) for q in "os^"], ["thirst", "hunger", "a number that\nmeans nothing"], loc="upper right", bbox_to_anchor=(1.03, 1.02), title="the other's", alignment="left", handletextpad=.1, borderaxespad=0)
    b.set_title("Each word goes with its own need")
    letter(a, "a", -.17)
    letter(b, "b", -.2)
    return fig, "for_whom.png"


def what_it_takes():
    r = E.load("W19")
    rows = (("share", "share it, and hear"), (None, ""), ("nothing_shared", "share nothing"), (None, ""), ("deaf", "share it, and nobody hears"), ("chance_syllables", "share it, syllables by chance"), ("reach_no_hands", "share it, words move nobody"), (None, ""),
            ("one_hand", "share it, one hand for all words"), ("in_sight_only", "share only what they see"), ("relief_at_random", "relief at random"))
    fig, a = plt.subplots(figsize=(7.05, 3.3), layout="constrained")
    y, ticks, names = 0., [], []
    for key, name in rows:
        if key is None:
            y += .4
            continue
        m = middle(each_chance(r[key]))
        colour = WATER if key == "share" else INK
        a.plot([m[0][1], m[0][0]], [y, y], color=colour, lw=2.4 if key == "share" else 1.1, alpha=.45, zorder=1)
        for j, face in ((1, "white"), (0, colour)):
            a.plot([m[1][j], m[2][j]], [y, y], color=colour, lw=1, zorder=2)
            a.plot(m[0][j], y, "o", ms=6, mfc=face, mec=colour, mew=1.3, zorder=3)
        ticks.append(y)
        names.append(name)
        y += 1
    m = middle(each_chance(r["share"]))[0]
    a.text(m[0], .42, "if the other needs it", ha="center", va="top", color=WATER)
    a.text(m[1], .42, "if not", ha="center", va="top", color=WATER)
    a.set(xlim=(0, 1), ylim=(y - .4, -.6), xlabel="chance that a useful word is said", xticks=[0, .25, .5, .75, 1], xticklabels=["0", "0.25", "0.5", "0.75", "1"])
    a.set_yticks(ticks, names)
    a.tick_params(axis="y", length=0)
    return fig, "what_it_takes.png"


def how_much_shared():
    r, x, rough = E.load("W20"), J.W20(), J.W30()
    fig, (a, c, b) = plt.subplots(1, 3, figsize=(7.05, 3.0), layout="constrained", width_ratios=[1.25, 1.1, 1])
    s = np.geomspace(.0185, 4.9, 200)
    zero = E.load("W19")["nothing_shared"]

    def law(rows, top, colour, dash, others=1):
        own = np.array(J.col(rows, "reliefs")).ravel(), J.of(rows, "spread")
        return [100 * L.part_felt(q, *own, others=others) / L.part_felt(top, *own, others=others) for q in s], dash, colour

    def draw(ax, line, dash, colour, way, mark, name):
        ax.plot(s, line, color=colour, lw=1.4, ls=dash)
        ax.plot(list(way), [100 * v for v in way.values()], mark, color=colour, ms=5.5, mec="white", mew=.5, label=name)

    calm = {k: (v - L.LEAD[0]) / L.LEAD[1] for k, v in x["pairs"][0].items()}
    draw(a, *law(zero, 3., WATER, "-"), calm, "o", "calm")
    draw(a, *law(E.load("W30")["0.2"]["0.0"], 3., FRUIT, "--"), rough["0.2"][0], "s", "twice as rough")
    draw(a, *law(E.load("W30")["0.5"]["0.0"], 3., FLOWER, "-."), rough["0.5"][0], "^", "four times")
    draw(c, *law(r["slow"]["0.0"], 2., GREY, "--"), x["slow"][0], "s", "two, slower needs")
    draw(c, *law(r["eight"]["0.0"], 7., INK, "-", others=7), x["eight"][0], "D", "eight")
    for ax in (a, c):
        ax.set(xscale="log", xlim=(.018, 5), ylim=(-6, 148), xlabel="share in what the others need", yticks=[0, 25, 50, 75, 100])
        ax.set_xticks([.03, .1, .3, 1, 3], ["0.03", "0.1", "0.3", "1", "3"])
        ax.minorticks_off()
        ax.legend(loc="upper left", bbox_to_anchor=(.0, 1.02), handletextpad=.2, borderaxespad=0, labelspacing=.35)
    a.set(ylabel="part of the way to the full lead, %")
    a.set_title("A rough life needs more")
    c.set_title("Among eight the law is ahead")
    keys = ("-1.5", "-0.75", "-0.35", "-0.1")
    got = {k: middle(each_chance(r[k]))[0] for k in keys}
    got["0"] = middle(each_chance(zero))[0]
    for k in ("0.03", "0.12", "0.35", "1.5"):
        got[k] = middle(each_chance(r[k]))[0]
    q = np.arange(len(got))
    b.plot(q, [v[0] for v in got.values()], "o-", color=WATER, ms=5, lw=1.4)
    b.plot(q, [v[1] for v in got.values()], "o--", color=WATER, mfc="white", ms=5, lw=1.2)
    b.text(8.3, .9, "if needed", color=WATER, ha="right", va="center")
    b.text(8.3, .053, "if not", color=WATER, ha="right", va="center")
    b.axvline(4, color=GREY, lw=.8, ls=":")
    b.set(ylim=(0, 1), ylabel="chance that it says the word", xlabel="share", yticks=[0, .25, .5, .75, 1], yticklabels=["0", "0.25", "0.5", "0.75", "1"])
    b.set_xticks(q, [k.replace("-", "\u2212") for k in got], rotation=60)
    b.set_title("Below 0 it is kept back")
    letter(a, "a", -.2)
    letter(c, "b", -.12)
    letter(b, "c", -.3)
    return fig, "how_much_shared.png"


def comes_and_goes():
    r, w = {int(k): v for k, v in E.load("W27").items()}, E.load("W21")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.05, 3.15), layout="constrained")
    t = np.array(list(r)) / 1000
    for key, name, colour, dash in (("same", "have the same word", INK, "-"), ("believed", "believe it", GREY, "--")):
        a.plot(t, [100 * np.mean(J.of(v, key)[:2]) for v in r.values()], dash, marker="o", ms=4, color=colour, lw=1.5, label=name)
    c = np.array([middle(each_chance(v))[0] for v in r.values()])
    a.fill_between(t, 100 * c[:, 1], 100 * c[:, 0], color=WATER, alpha=.18, lw=0)
    a.plot(t, 100 * c[:, 0], "-", marker="o", ms=4, color=WATER, lw=1.8, label="say it if it is needed")
    a.plot(t, 100 * c[:, 1], "--", marker="o", ms=4, mfc="white", color=WATER, lw=1.3, label="say it if it is not")
    a.set(xscale="log", ylim=(0, 104), xlabel="thousand moments", ylabel="%", yticks=[0, 25, 50, 75, 100])
    a.set_xticks([10, 20, 40, 80, 160, 320, 640], ["10", "20", "40", "80", "160", "320", "640"])
    a.minorticks_off()
    a.legend(loc="upper center", bbox_to_anchor=(.48, -.2), ncols=2, handlelength=2.2, borderaxespad=0, labelspacing=.35, columnspacing=1.4)
    a.set_title("First the word, then belief, then the call")
    x = np.arange(5)
    for key, name, colour, dash, mark in (("as_before", "all as before", INK, "-", "o"), ("nothing_shared", "nothing is shared any more", FRUIT, "--", "s"), ("nobody_hears", "nobody hears any more", WATER, "-", "^")):
        m = np.array([middle(each_chance(v)[:, 0]) for v in w[key].values()])
        b.fill_between(x, m[:, 1], m[:, 2], color=colour, alpha=.14, lw=0)
        b.plot(x, m[:, 0], dash, marker=mark, ms=5, color=colour, lw=1.5, label=name)
    b.set(ylim=(0, 1), xlabel="thousand moments after the change", ylabel="says it if it is needed", yticks=[0, .25, .5, .75, 1], yticklabels=["0", "0.25", "0.5", "0.75", "1"])
    b.set_xticks(x, ["0", "2", "20", "100", "400"])
    b.legend(loc="upper center", bbox_to_anchor=(.48, -.2), ncols=2, handlelength=2.2, borderaxespad=0, labelspacing=.35, columnspacing=1.4)
    b.set_title("It ends with what it was good for")
    letter(a, "a", -.14)
    letter(b, "b", -.2)
    return fig, "comes_and_goes.png"


def worth_to_whom():
    r = E.load("W28")
    fig, axes = plt.subplots(1, 3, figsize=(7.05, 2.9), layout="constrained", sharey=True)
    rng = np.random.default_rng(0)
    groups = (("sounds by\nitself", "nothing_shared_by_itself", "share_by_itself"), ("is an\nact", "nothing_shared", "share"), ("is an act,\nunheard", "nothing_shared_deaf", "share_deaf"))
    top = 1.2
    for a, (size, name) in zip(axes, (("two", "Two bodies"), ("four", "Four"), ("eight", "Eight"))):
        for g, (label, *keys) in enumerate(groups):
            for q, (key, colour, mark) in enumerate(zip(keys, ("#8a5a00", WATER), "sD")):
                d, x = J.col(r[size][key], "discomfort"), g + (q - .5) * .42
                a.plot(x + rng.uniform(-.13, .13, len(d)), np.minimum(d, top), mark, color=colour, ms=3, alpha=.45, mew=0)
                a.plot([x - .18, x + .18], [np.median(d)] * 2, color=colour, lw=2.4, solid_capstyle="butt")
        a.set(xlim=(-.55, 2.55), ylim=(0, top + .04), yticks=[0, .25, .5, .75, 1])
        a.set_xticks(range(3), [g[0] for g in groups])
        a.set_title(name)
    axes[0].set(ylabel="discomfort", yticklabels=["0", "0.25", "0.5", "0.75", "1"])
    axes[1].set_xlabel("a word")
    fig.legend([plt.Line2D([], [], marker=m, ls="", color=c, ms=5) for c, m in (("#8a5a00", "s"), (WATER, "D"))], ["share nothing", "share what the others need"], loc="outside lower center", ncols=2, handletextpad=.1)
    return fig, "worth_to_whom.png"


ELEVEN = for_whom, what_it_takes, how_much_shared, comes_and_goes, worth_to_whom


def pairs(ax, x, v, colour, mark="o", rng=np.random.default_rng(0)):
    """Every pair as a small mark, their mean as a bar with its 95% interval (pairs drawn again), in percent."""
    v = 100 * np.asarray(v, float)
    v = v[~np.isnan(v)]
    ax.plot(x + rng.uniform(-.13, .13, len(v)), v, mark, color=colour, ms=2.8, alpha=.38, mew=0)
    ax.plot([x, x], np.percentile([v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)], [2.5, 97.5]), color=colour, lw=1.3)
    ax.plot([x - .19, x + .19], [v.mean()] * 2, color=colour, lw=2.4, solid_capstyle="butt")


def who_asks():
    r, w = E.load("W35"), E.load("W36")
    got = lambda v, k: np.array([np.array(x[k], float) for x in v])
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.05, 3.1), layout="constrained", width_ratios=[1, .95, 1.4])
    for x, (key, colour) in enumerate((("usual", WATER), ("deaf", GREY), ("granted", FRUIT))):
        pairs(a, x, got(r[key], "asks")[:, 0], colour)
    a.set(ylim=(0, 100), xlim=(-.5, 2.5), ylabel="in need, says so, % of its choices", yticks=[0, 25, 50, 75, 100])
    a.set_xticks(range(3), ["they\nhear", "they\ndo not", "one in ten\nis granted"])
    a.set_title("Alone, nobody asks")
    a.tick_params(axis="x", labelsize=SMALL - .5)
    two = (WATER, "o"), (GREY, "s")
    for g, key in enumerate(("usual", "nothing_shared")):
        for q, (colour, mark) in enumerate(two):
            pairs(b, g + (q - .5) * .44, got(r[key], "says")[:, q], colour, mark)
    b.set(ylim=(0, 100), xlim=(-.55, 1.55), ylabel="would say \"water\" at the water, %", yticks=[0, 25, 50, 75, 100])
    b.set_xticks(range(2), ["share the\nother's need", "share\nnothing"])
    b.set_title("Who cares answers")
    for g, key in enumerate(("strangers", "care", "deaf")):
        for q, (colour, mark) in enumerate(two):
            pairs(c, g + (q - .5) * .44, got(w[key], "would")[:, q], colour, mark)
    c.set(ylim=(0, 100), xlim=(-.55, 2.55), ylabel="would say \"water\" at the well, %", yticks=[0, 25, 50, 75, 100])
    c.set_xticks(range(3), ["strangers", "share, and\nsee the face", "deaf"])
    c.set_title("Where a well needs two, they ask")
    for ax, names in ((b, ("has heard \"thirsty\"", "has not")), (c, ("if it were thirsty", "if it were not"))):
        ax.legend([plt.Line2D([], [], marker=m, ls="", color=k, ms=5) for k, m in two], names, loc="upper right", handletextpad=.1, borderaxespad=.1, labelspacing=.3)
    for ax, s, dx in zip((a, b, c), "abc", (-.27, -.27, -.17)):
        letter(ax, s, dx)
    return fig, "who_asks.png"


def law_of_a_price():
    r, flat = E.load("W33"), E.load("W38")
    fig, axes = plt.subplots(1, 3, figsize=(7.05, 3.2), layout="constrained", sharey=True)
    fig.get_layout_engine().set(wspace=.05)
    t = np.arange(10) / 10 + .05
    looks = (INK, "o", "-"), ("#8a5a00", "s", (0, (5, 1.5))), (WATER, "^", (0, (3, 1.2, 1, 1.2))), (FRUIT, "D", (0, (1.2, 1.2)))
    for ax, (life, title) in zip(axes, ((r["slow"], "Water, in a calm life"), (r["rough"], "Water, in a rough life"), (flat, "Effort, in a calm life"))):
        out, chance, thirst, spread = J.price_table(life)
        ax.axvspan(.6, 1, color=GREY, alpha=.10, lw=0)
        for (p, v), (colour, mark, dash) in zip(out.items(), looks):
            if p:
                law = L.with_effort(chance, p, spread, .25) if ax is axes[2] else L.priced(chance, p, thirst, spread, .25)
                ax.plot(t[:6], 100 * law[:6], ls=dash, color=colour, lw=1.5)
            ax.plot(t, 100 * v[0], mark, color=colour, ms=4.8, mec="white", mew=.4, label=f"{p:.3f}" if p else "0")
        ax.set(xlim=(0, 1), ylim=(-2, 80), xlabel="thirst", xticks=[0, .2, .4, .6, .8, 1], xticklabels=["0", "0.2", "0.4", "0.6", "0.8", "1"], yticks=[0, 20, 40, 60])
        ax.legend(title="a word costs", loc="upper center", bbox_to_anchor=(.5, -.24), ncols=4, handletextpad=0, columnspacing=.6, borderaxespad=0)
        ax.set_title(title)
    axes[0].set_ylabel("words, % of its choices")
    for ax, s in zip(axes, "abc"):
        letter(ax, s, -.22 if ax is axes[0] else -.115)
    return fig, "law_of_a_price.png"


def part(k, n):
    """k of n with Wilson's 95% interval, in percent."""
    z, p = 1.96, k / n
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return 100 * p, 100 * (mid - half), 100 * (mid + half)


def what_a_price_does():
    r, h = E.load("W34"), E.load("W37")
    well = lambda v: part(int((J.col(v, "need") < .35).sum()), len(v))
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.05, 3.3), layout="constrained", width_ratios=[1, 1.45])
    for key, name, colour, mark, dash, dx in (("later", "taken from the next drink", WATER, "s", "--", -.05), ("at once", "paid at once", FRUIT, "o", "-", .05)):
        m, x = np.array([well(r["none"])] + [well(r[f"{p} {key}"]) for p in (.004, .015, .04)]), np.arange(4) + dx
        a.vlines(x, m[:, 1], m[:, 2], color=colour, lw=1.2)
        a.plot(x, m[:, 0], dash, marker=mark, color=colour, ms=5.5, lw=1.4, label=name)
    a.set(ylim=(0, 104), xlim=(-.4, 3.4), xlabel="price of a word, in full thirsts", ylabel="pairs that live well, %", yticks=[0, 25, 50, 75, 100])
    a.set_xticks(range(4), ["0", "0.004", "0.015", "0.04"])
    a.legend(loc="upper center", bbox_to_anchor=(.45, -.23), handlelength=2.4, borderaxespad=0, labelspacing=.3)
    a.set_title("The same water, now or later")
    rows = ("none", "no price", INK), ("later", "water, from the next drink", WATER), ("effort_6", "an effort of 0.006", FLOWER), ("effort_12", "an effort of 0.012", FLOWER), ("felt", "water, only felt", FRUIT), ("taken", "water, only taken", FRUIT), ("both", "water, taken and felt", FRUIT)
    for y, (key, name, colour) in enumerate(rows):
        p, lo, hi = well(h[key])
        n = np.sum([x["words"] for x in h[key]], 0)[:6]
        b.plot([lo, hi], [y, y], color=colour, lw=1.3)
        b.plot(p, y, "o", color=colour, ms=6)
        b.text(112, y, f"{100 * n[:, 0].sum() / n[:, 1].sum():.0f}", va="center", ha="center", fontsize=SMALL)
    b.text(112, -.75, "words,\n%", va="bottom", ha="center", fontsize=SMALL)
    b.set(xlim=(0, 100), ylim=(len(rows) - .5, -.5), xlabel="pairs that live well, %", xticks=[0, 25, 50, 75, 100])
    b.set_yticks(range(len(rows)), [x[1] for x in rows])
    b.grid(axis="x", color=GREY, alpha=.2, lw=.6)
    b.set_axisbelow(True)
    b.set_title("What does the harm? (a price of 0.015)")
    letter(a, "a", -.22)
    letter(b, "b", -.55)
    return fig, "what_a_price_does.png"


TWELVE = who_asks, law_of_a_price, what_a_price_does


if __name__ == "__main__":
    plt.rcParams.update({"font.size": BASE, "axes.titlesize": BASE, "axes.labelsize": BASE, "xtick.labelsize": SMALL, "ytick.labelsize": SMALL, "legend.fontsize": SMALL, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    for draw in ALL + ELEVEN + TWELVE:
        fig, name = draw()
        fig.savefig(OUT / name)
        plt.close(fig)
        print(name)
