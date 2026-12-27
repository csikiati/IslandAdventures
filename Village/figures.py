"""The figures of paper 10, from results/.      python3 figures.py  writes them to Studies/leading-and-knowing/papers/figures"""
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
if __name__ == "__main__":
    plt.rcParams.update({"font.size": BASE, "axes.titlesize": BASE, "axes.labelsize": BASE, "xtick.labelsize": SMALL, "ytick.labelsize": SMALL, "legend.fontsize": SMALL, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    for draw in ALL:
        fig, name = draw()
        fig.savefig(OUT / name)
        plt.close(fig)
        print(name)
