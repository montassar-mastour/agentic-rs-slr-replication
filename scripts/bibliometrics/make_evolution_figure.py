"""Introduction figure: two lineages toward agentic recommender systems (Section 1.2).

Vertical flow with one icon per stage and a short name, so the figure carries the
structure and the text carries the detail. Two lineages, not one
language-model-centred path. Colours follow fig_lineage_evolution
(orange: reinforcement learning, blue: language models).

    python3 scripts/bibliometrics/make_evolution_figure.py
"""
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import (Circle, Ellipse, FancyArrowPatch, FancyBboxPatch,
                                Polygon, Rectangle)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figstyle as fs  # noqa: E402

RL, RL_BG = fs.SERIES[1], "#FBE3D9"
LM, LM_BG = fs.SERIES[0], "#DCEAFB"
GREY, GREY_BG = fs.INK_MUTED, "#ECEBE7"
DARK = fs.RAMP[-1]
LABEL = 7.6


# ------------------------------------------------------------------ helpers
def tile(ax, x, y, fc, ec, s=6.4):
    ax.add_patch(FancyBboxPatch((x - s, y - s), 2 * s, 2 * s,
                                boxstyle="round,pad=0,rounding_size=2.2",
                                fc=fc, ec=ec, lw=1.0, zorder=1))


def label(ax, x, y, text, color=fs.INK, ha="center"):
    ax.text(x, y, text, ha=ha, va="top", size=LABEL, color=color, linespacing=1.05)


def arrow(ax, p, q, color):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, color=color,
                                 lw=1.1, zorder=0, shrinkA=0, shrinkB=0))


def agent(ax, x, y, r, color):
    ax.add_patch(Circle((x, y), r, fc=color, ec="white", lw=0.6, zorder=3))


def gear(ax, x, y, r, color, teeth=8, hole="white"):
    pts = []
    for i in range(teeth * 2):
        a = math.pi * i / teeth
        rr = r if i % 2 == 0 else r * 0.72
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    ax.add_patch(Polygon(pts, closed=True, fc=color, ec="none", zorder=3))
    ax.add_patch(Circle((x, y), r * 0.3, fc=hole, ec="none", zorder=4))


def star(ax, x, y, r, color):
    pts = []
    for i in range(10):
        a = math.pi / 2 + math.pi * i / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    ax.add_patch(Polygon(pts, closed=True, fc=color, ec="none", zorder=3))


def bubble(ax, x, y, w, h, color, lines=3):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=0.9",
                                fc="white", ec=color, lw=0.9, zorder=3))
    tail = [(x - w * 0.22, y - h / 2), (x - w * 0.36, y - h / 2 - 1.4), (x - w * 0.04, y - h / 2)]
    ax.add_patch(Polygon(tail, closed=True, fc="white", ec="none", zorder=4))
    ax.plot([p[0] for p in tail], [p[1] for p in tail], color=color, lw=0.9, zorder=4)
    for i in range(lines):
        ly = y + h / 2 - (i + 1) * h / (lines + 1)
        ax.plot([x - w * 0.32, x + w * (0.32 if i < lines - 1 else 0.08)], [ly, ly],
                color=color, lw=0.9, zorder=4)


def cylinder(ax, x, y, w, h, color, top):
    ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc=color, ec="none", zorder=3))
    ax.add_patch(Ellipse((x, y - h / 2), w, w * 0.45, fc=color, ec="none", zorder=3))
    ax.add_patch(Ellipse((x, y + h / 2), w, w * 0.45, fc=top, ec="none", zorder=4))


# -------------------------------------------------------------------- icons
def icon_cf(ax, x, y):
    """User-item matrix with observed interactions."""
    filled = {(0, 0), (0, 2), (1, 1), (2, 0), (2, 3), (3, 2), (1, 3)}
    c = 1.9
    for i in range(4):
        for j in range(4):
            ax.add_patch(Rectangle((x - 2 * c + j * c, y + c - i * c), c * 0.88, c * 0.88,
                                   fc=GREY if (i, j) in filled else "white", ec=GREY, lw=0.6, zorder=3))


def icon_dl(ax, x, y):
    """Small neural network."""
    layers = [(-3.6, (-2.4, 0, 2.4)), (0, (-3.2, -1.1, 1.1, 3.2)), (3.6, (-1.2, 1.2))]
    for (x1, ys1), (x2, ys2) in zip(layers, layers[1:]):
        for a in ys1:
            for b in ys2:
                ax.plot([x + x1, x + x2], [y + a, y + b], color=GREY, lw=0.45, zorder=2)
    for lx, ys in layers:
        for ly in ys:
            ax.add_patch(Circle((x + lx, y + ly), 0.78, fc=GREY, ec="white", lw=0.5, zorder=3))


def icon_rl(ax, x, y):
    """Agent and environment in an action-reward loop."""
    agent(ax, x - 2.6, y, 1.8, RL)
    ax.add_patch(FancyBboxPatch((x + 1.0, y - 1.8), 3.6, 3.6, boxstyle="round,pad=0,rounding_size=0.6",
                                fc="white", ec=RL, lw=0.9, zorder=3))
    for p, q in (((x - 2.0, y + 2.1), (x + 2.6, y + 2.2)), ((x + 2.6, y - 2.2), (x - 2.0, y - 2.1))):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", connectionstyle="arc3,rad=-0.55",
                                     mutation_scale=6, color=RL, lw=0.9, zorder=4))


def icon_marl(ax, x, y):
    """Several agents sharing one reward."""
    star(ax, x, y - 2.4, 1.7, RL)
    for dx in (-3.4, 0, 3.4):
        ax.plot([x + dx, x], [y + 1.0, y - 1.2], color=RL, lw=0.8, zorder=2)
        agent(ax, x + dx, y + 2.1, 1.3, RL)


def icon_lm(ax, x, y):
    """Language: a text bubble."""
    bubble(ax, x, y + 0.7, 8.4, 5.6, LM)


def icon_lmagent(ax, x, y):
    """A language-model agent that talks and calls tools."""
    agent(ax, x - 2.5, y - 1.7, 1.9, LM)
    bubble(ax, x + 1.3, y + 2.4, 5.6, 3.6, LM, lines=2)
    gear(ax, x + 2.9, y - 2.5, 1.8, LM, hole=LM_BG)


def icon_agentic(ax, x, y):
    """Coordinated agents with a tool and a memory."""
    nodes = ((-5.2, 1.6), (-1.8, 2.6), (-3.4, -1.4))
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            ax.plot([x + a[0], x + b[0]], [y + a[1], y + b[1]], color="white", lw=0.7, zorder=2)
    for dx, dy in nodes:
        agent(ax, x + dx, y + dy, 1.35, "white")
    gear(ax, x + 1.9, y + 0.9, 1.6, "white", hole=DARK)
    cylinder(ax, x + 5.4, y + 0.6, 2.4, 2.8, "white", "#9EC5F4")


# --------------------------------------------------------------------- main
def main():
    fs.apply()
    fig, ax = plt.subplots(figsize=(3.0, 4.95))
    ax.set_aspect("equal")
    ax.set_axis_off()
    xm, xl, xr = 30, 14, 46
    y1, y2, y3, y4, y5 = 80, 61, 39, 13, -16

    # shared start
    tile(ax, xm, y1, GREY_BG, GREY); icon_cf(ax, xm, y1)
    label(ax, xm + 8.2, y1 + 2.4, "Collaborative\nfiltering", ha="left")
    tile(ax, xm, y2, GREY_BG, GREY); icon_dl(ax, xm, y2)
    label(ax, xm + 8.2, y2 + 2.4, "Deep\nlearning", ha="left")
    arrow(ax, (xm, y1 - 6.6), (xm, y2 + 6.6), GREY)

    # two lineages
    tile(ax, xl, y3, RL_BG, RL); icon_rl(ax, xl, y3)
    label(ax, xl, y3 - 7.2, "Reinforcement\nlearning", RL)
    tile(ax, xr, y3, LM_BG, LM); icon_lm(ax, xr, y3)
    label(ax, xr, y3 - 7.2, "Language\nmodels", LM)
    arrow(ax, (xm - 3.5, y2 - 6.6), (xl + 2.5, y3 + 6.6), RL)
    arrow(ax, (xm + 3.5, y2 - 6.6), (xr - 2.5, y3 + 6.6), LM)

    tile(ax, xl, y4, RL_BG, RL); icon_marl(ax, xl, y4)
    label(ax, xl, y4 - 7.2, "Multi-agent\nreinforcement\nlearning", RL)
    tile(ax, xr, y4, LM_BG, LM); icon_lmagent(ax, xr, y4)
    label(ax, xr, y4 - 7.2, "Language-model\nagents", LM)
    arrow(ax, (xl, y3 - 14.0), (xl, y4 + 6.6), RL)
    arrow(ax, (xr, y3 - 14.0), (xr, y4 + 6.6), LM)

    # convergence
    ax.add_patch(FancyBboxPatch((xm - 18.5, y5 - 8.0), 37, 15.5,
                                boxstyle="round,pad=0,rounding_size=2.4", fc=DARK, ec=DARK, zorder=1))
    icon_agentic(ax, xm, y5 + 2.6)
    ax.text(xm, y5 - 1.9, "Agentic\nrecommender systems", ha="center", va="top", size=LABEL,
            color="white", weight="bold", linespacing=1.05, zorder=5)
    arrow(ax, (xl, y4 - 17.2), (xl + 3.5, y5 + 7.7), RL)
    arrow(ax, (xr, y4 - 14.2), (xr - 3.5, y5 + 7.7), LM)

    ax.set_xlim(0, 60)
    ax.set_ylim(y5 - 8.6, y1 + 6.9)
    fs.save(fig, "fig_evolution")


if __name__ == "__main__":
    main()
