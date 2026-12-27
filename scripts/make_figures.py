"""Draw results/hero.png and results/tradeoff.png from results/summary.json (run analyze.py first)."""
import json
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from run_tabpfn import ROOT

PAPER, INK, SOFT, GRID, OFF, ON = "#fff6f3", "#1d1a1f", "#6a5d60", "#f0d0c8", "#257de0", "#c94f10"
FONT = {}
for weight in (400, 600):  # matplotlib can't read a variable font's weights, so cut two fixed ones
    f = instancer.instantiateVariableFont(TTFont(ROOT / "docs" / "Fredoka.ttf"), {"wght": weight, "wdth": 100})
    for rec in f["name"].names:
        if rec.nameID in (1, 16):
            rec.string = f"Fredoka{weight}"
    path = f"{tempfile.mkdtemp()}/{weight}.ttf"
    f.save(path)
    font_manager.fontManager.addfont(path)
BOLD = {"fontfamily": "Fredoka600"}
plt.rcParams.update({"font.family": "Fredoka400", "font.size": 15, "text.color": INK, "axes.labelcolor": SOFT,
                     "xtick.color": SOFT, "ytick.color": INK, "figure.facecolor": PAPER, "axes.facecolor": PAPER})
S = json.loads((ROOT / "results" / "summary.json").read_text())
A = S["arms"]


def bare(ax):
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)


def hero():
    panels = [("Beats only", [("raw_normal", "Plain"), ("raw_normal_ids", "+ name tag"), ("raw_think_ids", "+ name tag + Thinking")]),
              ("Beats + each person's own rhythm", [("normal", "Plain"), ("normal_scrambled", "+ shuffled name tag"), ("think", "+ Thinking"),
                                                    ("normal_ids", "+ name tag"), ("think_ids", "+ name tag + Thinking")])]
    fig, axes = plt.subplots(2, 1, figsize=(12, 7.6), height_ratios=[3, 5], sharex=True)
    for ax, (title, rows) in zip(axes, panels):
        for i, (arm, name) in enumerate(rows):
            v = A[arm]["per_person"]
            ax.barh(-i, v, height=.62, color=ON if "think" in arm else OFF)
            ax.text(v + 6, -i, f"{v:.0f}", va="center", fontsize=17, **BOLD)
            ax.text(640, -i, f"{A[arm]['tokens'] / 4000:.0f}k", va="center", ha="right", color=SOFT)
        ax.set_yticks([-i for i in range(len(rows))], [n for _, n in rows], fontsize=15)
        ax.set_title(title, loc="left", fontsize=16, **BOLD, pad=8)
        ax.set_xlim(0, 645); ax.set_xticks([]); bare(ax)
    axes[0].text(640, .62, "tokens per run", ha="right", color=SOFT, fontsize=13)
    fig.suptitle("It wasn't the thinking. It was the name tag.", x=.03, ha="left", fontsize=27, **BOLD, y=.985)
    fig.text(.03, .895, "Early heartbeats caught per 1,000 in people the model never met, at 10 false flags per 1,000 other beats", color=SOFT)
    fig.legend(handles=[Patch(color=OFF, label="Thinking off"), Patch(color=ON, label="Thinking on (60 s)")], loc="lower left",
               bbox_to_anchor=(.02, 0), ncols=2, frameon=False)
    fig.subplots_adjust(left=.235, right=.97, top=.83, bottom=.07, hspace=.3)
    fig.savefig(ROOT / "results" / "hero.png", dpi=150)


def tradeoff():
    fig, ax = plt.subplots(figsize=(11, 6.4))
    label = {"raw_normal": ("Plain", 1), "raw_normal_ids": ("Name tag", 1), "raw_think_ids": ("Name tag + Thinking", 1),
             "normal": ("Plain", 1), "normal_ids": ("Name tag", 1), "think": ("Thinking", 1), "think_ids": ("Name tag + Thinking", 1)}
    for arm, (name, _) in label.items():
        x, y, raw = A[arm]["tokens"] / 4000, A[arm]["per_person"], arm.startswith("raw")
        c = ON if "think" in arm else OFF
        ax.plot(x, y, "o", ms=15, mfc=PAPER if raw else c, mec=c, mew=3, zorder=3)
        ax.annotate(f"{name}, {y:.0f}", (x, y), xytext=(14, 0), textcoords="offset points", va="center")
    ax.set_xlim(0, 160); ax.set_ylim(300, 560)
    ax.set_xlabel("Thousand tokens to fit once and score about 71,000 beats"); ax.set_ylabel("Early beats caught per 1,000")
    ax.grid(axis="y", color=GRID); ax.set_axisbelow(True); bare(ax)
    ax.legend(handles=[Line2D([], [], marker="o", ls="", ms=11, color=OFF, label="Thinking off"), Line2D([], [], marker="o", ls="", ms=11, color=ON, label="Thinking on (60 s)"),
                       Line2D([], [], marker="o", ls="", ms=11, mfc=PAPER, mec=SOFT, mew=2.5, label="hollow: beats only"),
                       Line2D([], [], marker="o", ls="", ms=11, color=SOFT, label="solid: plus own rhythm")], frameon=False, loc="lower center",
              bbox_to_anchor=(.5, .02), fontsize=13)
    fig.suptitle("Thinking moved the cost, not the catch", x=.03, ha="left", fontsize=24, **BOLD)
    fig.subplots_adjust(left=.09, right=.98, top=.89, bottom=.12)
    fig.savefig(ROOT / "results" / "tradeoff.png", dpi=150)


if __name__ == "__main__":
    hero()
    tradeoff()
