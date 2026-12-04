"""Conceptual schematics for the five taxonomy dimensions of Section 4.

One figure per dimension, one panel per characteristic. The figures show what
each characteristic means (the decision rules of Appendix D), not how many
systems fall into it: Table 4 and the taxonomy tree give the counts.

    python3 scripts/bibliometrics/make_dimension_figures.py

Writes figures/fig_dim_{role,coordination,memory,optimisation,span}.pdf/.png
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Ellipse, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figstyle as fs  # noqa: E402

AGENT = fs.PRIMARY          # agents: filled blue
MODEL = "#E9E8E4"           # conventional components: light grey
MODEL_EDGE = fs.INK_MUTED
ACCENT = fs.SERIES[1]       # orange: signals, perturbations
OK = fs.SERIES[2]           # aqua: recommendation outcome / learning signal
TXT = 6.0
YLIM = (1.2, 9.0)


# ----------------------------------------------------------------- primitives
def panel(ax, title, ylim=YLIM):
    ax.set_xlim(0, 10)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.text(5, ylim[0] - 0.15, title, ha="center", va="top", size=7.4, color=fs.INK)


def agent(ax, x, y, r=0.75, label=""):
    ax.add_patch(Circle((x, y), r, fc=AGENT, ec="white", lw=0.8, zorder=3))
    if label:
        ax.text(x, y, label, ha="center", va="center", size=TXT - 0.6, color="white",
                weight="bold", zorder=4)


def box(ax, x, y, w, h, text="", fc=MODEL, ec=MODEL_EDGE, size=TXT, ls="-", color=None):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.35",
                                fc=fc, ec=ec, lw=0.7, ls=ls, zorder=2))
    if text:
        ax.text(x, y, text, ha="center", va="center", size=size,
                color=color or fs.INK, zorder=4, linespacing=1.05)


def arrow(ax, p, q, color=fs.INK_2, both=False, rad=0.0, lw=0.8, ls="-", r1=0.0, r2=0.0):
    """Arrow from p to q, trimmed by r1 / r2 data units so heads clear circles."""
    import math
    dx, dy = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dy) or 1.0
    gap = 0.15
    p = (p[0] + dx / d * (r1 + gap * bool(r1)), p[1] + dy / d * (r1 + gap * bool(r1)))
    q = (q[0] - dx / d * (r2 + gap * bool(r2)), q[1] - dy / d * (r2 + gap * bool(r2)))
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=6.0, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", zorder=5,
                                 shrinkA=0, shrinkB=0))


def user(ax, x, y, s=1.0, color=fs.INK_2, label="User"):
    ax.add_patch(Circle((x, y + 0.55 * s), 0.38 * s, fc=color, ec="none", zorder=3))
    ax.add_patch(FancyBboxPatch((x - 0.6 * s, y - 0.75 * s), 1.2 * s, 0.95 * s,
                                boxstyle="round,pad=0,rounding_size=0.45",
                                fc=color, ec="none", zorder=3))
    if label:
        ax.text(x, y - 1.15 * s, label, ha="center", va="top", size=TXT - 0.4, color=fs.INK_2)


def item_list(ax, x, y, n=3, color=fs.INK_2):
    for i in range(n):
        ax.add_patch(Rectangle((x - 0.55, y + 0.7 - i * 0.55), 1.1, 0.38,
                               fc="white", ec=color, lw=0.6, zorder=2))


def cylinder(ax, x, y, w=2.0, h=2.0, text=""):
    ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc=MODEL, ec="none", zorder=2))
    for yy, fill in ((y - h / 2, MODEL), (y + h / 2, "#F4F3F0")):
        ax.add_patch(Ellipse((x, yy), w, 0.55, fc=fill, ec=MODEL_EDGE, lw=0.7, zorder=2))
    ax.plot([x - w / 2] * 2, [y - h / 2, y + h / 2], color=MODEL_EDGE, lw=0.7, zorder=2)
    ax.plot([x + w / 2] * 2, [y - h / 2, y + h / 2], color=MODEL_EDGE, lw=0.7, zorder=2)
    if text:
        ax.text(x, y - 0.1, text, ha="center", va="center", size=TXT - 0.8, zorder=4)


def grid_axes(rows, cols, height):
    fig, axes = plt.subplots(rows, cols, figsize=(fs.LINEWIDTH_IN, height))
    fig.subplots_adjust(wspace=0.08, hspace=0.30, left=0.005, right=0.995, top=0.995, bottom=0.06)
    return fig, axes.ravel() if hasattr(axes, "ravel") else [axes]


# ----------------------------------------------------------- 1. agentic role
def fig_role():
    fig, ax = grid_axes(2, 3, 3.05)
    # In-loop recommender
    a = ax[0]; panel(a, "In-loop recommender")
    user(a, 1.3, 5.2)
    agent(a, 5.0, 6.6); agent(a, 4.1, 4.4); agent(a, 5.9, 4.4)
    arrow(a, (2.0, 5.4), (3.3, 5.4), both=True)
    item_list(a, 8.7, 5.2); arrow(a, (6.7, 5.4), (8.0, 5.4))
    a.text(8.7, 3.3, "list", ha="center", size=TXT - 0.6, color=fs.INK_2)
    # Agent-assisted
    a = ax[1]; panel(a, "Agent-assisted")
    user(a, 1.2, 5.0)
    box(a, 5.1, 5.0, 3.6, 2.0, "conventional\nrecommender")
    agent(a, 4.0, 8.0, 0.6); arrow(a, (4.0, 8.0), (4.0, 6.0), r1=0.6)
    agent(a, 6.2, 8.0, 0.6); arrow(a, (6.2, 8.0), (6.2, 6.0), r1=0.6)
    arrow(a, (1.9, 5.0), (3.3, 5.0))
    item_list(a, 8.9, 4.8); arrow(a, (6.9, 5.0), (8.3, 5.0))
    a.text(5.1, 2.9, "agents act around the model", ha="center", size=TXT - 0.6, color=fs.INK_2)
    # User simulator
    a = ax[2]; panel(a, "User simulator")
    agent(a, 1.8, 6.6, 0.62); agent(a, 3.1, 5.2, 0.62); agent(a, 1.7, 3.8, 0.62)
    a.text(2.3, 2.5, "simulated users", ha="center", size=TXT - 0.6, color=fs.INK_2)
    box(a, 7.4, 5.2, 3.6, 2.0, "recommender\nunder test")
    arrow(a, (3.1, 5.2), (5.6, 5.2), both=True, r1=0.62)
    # Benchmark or environment
    a = ax[3]; panel(a, "Benchmark or environment")
    box(a, 5.0, 5.1, 9.4, 7.2, "", fc="#F4F3F0", ec=AGENT)
    a.text(5.0, 7.95, "tasks, rewards and protocol built by agents", ha="center", size=TXT - 0.7, color=AGENT)
    agent(a, 2.0, 6.3, 0.55); agent(a, 8.0, 6.3, 0.55)
    box(a, 5.0, 4.3, 3.6, 2.0, "recommender\nunder test", fc="white")
    # Adversary
    a = ax[4]; panel(a, "Adversary")
    agent(a, 1.3, 5.2)
    box(a, 3.9, 5.2, 2.4, 1.8, "fake profile\nor item text", fc="#FBE3D9", ec=ACCENT, size=TXT - 0.6)
    box(a, 8.0, 5.2, 3.2, 1.8, "recommender")
    arrow(a, (1.3, 5.2), (2.7, 5.2), color=ACCENT, r1=0.75)
    arrow(a, (5.1, 5.2), (6.4, 5.2), color=ACCENT)
    a.text(6.0, 3.3, "aims to change what it recommends", ha="center", size=TXT - 0.6, color=fs.INK_2)
    # Optimiser
    a = ax[5]; panel(a, "Optimiser of the recommender")
    agent(a, 1.6, 6.8); agent(a, 1.6, 3.8)
    box(a, 7.0, 5.3, 4.4, 2.4, "recommender\n(code, architecture)")
    arrow(a, (1.6, 6.8), (4.8, 5.8), color=ACCENT, r1=0.75)
    arrow(a, (1.6, 3.8), (4.8, 4.8), color=ACCENT, r1=0.75)
    a.text(7.0, 7.9, "redesign and retrain", ha="center", size=TXT - 0.6, color=ACCENT)
    fs.save(fig, "fig_dim_role")


# ----------------------------------------------------------- 2. coordination
def fig_coordination():
    fig, ax = grid_axes(2, 4, 2.55)
    R = 0.8
    # Role pipeline
    a = ax[0]; panel(a, "Role pipeline")
    xs = (1.6, 5.0, 8.4)
    for i, x in enumerate(xs):
        agent(a, x, 5.6, R, str(i + 1))
        if i: arrow(a, (xs[i - 1], 5.6), (x, 5.6), r1=R, r2=R)
    a.text(5.0, 3.4, "fixed order, set by the designer", ha="center", size=TXT - 0.6, color=fs.INK_2)
    # Orchestrated roles
    a = ax[1]; panel(a, "Orchestrated roles")
    box(a, 5.0, 7.5, 3.6, 1.3, "coordinator", fc=AGENT, ec=AGENT, color="white", size=TXT - 0.4)
    for x in (2.0, 5.0, 8.0):
        agent(a, x, 4.3, 0.7)
        arrow(a, (5.0 + (x - 5.0) * 0.35, 6.85), (x, 4.3), both=True, r2=0.7)
    a.text(5.0, 2.6, "chooses the next agent at run time", ha="center", size=TXT - 0.6, color=fs.INK_2)
    # Single agent
    a = ax[2]; panel(a, "Single agent")
    agent(a, 5.0, 6.7, 1.0)
    for x, y in ((1.8, 3.6), (5.0, 3.1), (8.2, 3.6)):
        box(a, x, y, 2.0, 1.1, "tool", size=TXT - 0.6)
        arrow(a, (5.0, 6.7), (x, y + 0.6), both=True, r1=1.0)
    # Entity or population agents
    a = ax[3]; panel(a, "Entity or population agents")
    a.plot([1.3, 8.7], [8.2, 8.2], color=fs.INK_MUTED, lw=0.7)
    a.text(5.0, 8.5, "distributed control", ha="center", va="bottom", size=TXT - 0.6, color=fs.INK_2)
    for x in (2.0, 5.0, 8.0):
        a.plot([x, x], [8.2, 6.8], color=fs.INK_MUTED, lw=0.7)
        agent(a, x, 6.1, 0.7)
        box(a, x, 3.7, 2.2, 1.1, "entity", size=TXT - 0.6)
        arrow(a, (x, 6.1), (x, 4.3), r1=0.7)
    # User and item agents
    a = ax[4]; panel(a, "User and item agents")
    us = ((2.0, 7.0), (2.0, 3.6)); its = ((8.0, 8.0), (8.0, 5.3), (8.0, 2.6))
    for x, y in us: agent(a, x, y, R, "U")
    for x, y in its: agent(a, x, y, R, "I")
    for u in us:
        for i in its:
            arrow(a, u, i, both=True, lw=0.55, color=fs.INK_MUTED, r1=R, r2=R)
    # Peer or adversarial
    a = ax[5]; panel(a, "Peer or adversarial")
    pts = ((5.0, 7.7), (2.3, 3.6), (7.7, 3.6))
    for x, y in pts: agent(a, x, y, R)
    for i in range(3):
        for j in range(i + 1, 3):
            arrow(a, pts[i], pts[j], both=True, lw=0.7, r1=R, r2=R)
    a.text(5.0, 1.9, "debate, critique or bidding; no controller", ha="center", size=TXT - 0.6, color=fs.INK_2)
    # Composite or other (residual)
    a = ax[6]; panel(a, "Composite or other (residual)")
    box(a, 5.0, 5.1, 9.4, 7.4, "", fc="none", ec=fs.INK_MUTED, ls="--")
    for x in (2.6, 5.0, 7.4):
        agent(a, x, 6.9, 0.65)
        arrow(a, (x, 6.9), (5.0 + (x - 5.0) * 0.35, 4.45), r1=0.65, lw=0.7)
    box(a, 5.0, 3.85, 3.6, 1.1, "shared reward", size=TXT - 0.6)
    a.text(5.0, 2.35, "e.g. value decomposition", ha="center", size=TXT - 0.6, color=fs.INK_2)
    ax[7].set_axis_off()
    fs.save(fig, "fig_dim_coordination")


# ----------------------------------------------------------------- 3. memory
def fig_memory():
    fig, ax = grid_axes(1, 5, 1.75)
    a = ax[0]; panel(a, "None")
    agent(a, 5.0, 6.4, 1.0)
    box(a, 5.0, 3.0, 7.0, 1.3, "current context only", fc="white", size=TXT - 0.6)
    a = ax[1]; panel(a, "Flat profile")
    agent(a, 2.6, 5.0, 1.0)
    box(a, 7.0, 5.0, 3.6, 3.6, "", fc="white")
    for i in range(4):
        a.plot([5.7, 8.3], [6.1 - i * 0.75] * 2, color=fs.INK_MUTED, lw=0.8)
    arrow(a, (3.7, 5.0), (5.1, 5.0), both=True)
    a = ax[2]; panel(a, "Tiered")
    agent(a, 2.4, 5.0, 1.0)
    box(a, 7.0, 6.9, 3.8, 1.4, "short term", size=TXT - 0.8)
    box(a, 7.0, 5.0, 3.8, 1.4, "preference", size=TXT - 0.8)
    box(a, 7.0, 3.1, 3.8, 1.4, "long term", size=TXT - 0.8)
    arrow(a, (3.5, 5.0), (5.0, 5.0), both=True)
    a = ax[3]; panel(a, "External store")
    agent(a, 2.4, 5.0, 1.0)
    cylinder(a, 7.3, 5.0, 3.6, 3.0, "corpus, KB\nor buffer")
    arrow(a, (3.5, 5.6), (5.7, 5.6)); arrow(a, (5.7, 4.4), (3.5, 4.4))
    a.text(4.6, 6.2, "query", ha="center", size=TXT - 1.0, color=fs.INK_2)
    a = ax[4]; panel(a, "Graph or collaborative")
    us = ((2.0, 7.4), (2.0, 4.6), (2.0, 1.8)); it = ((8.0, 7.4), (8.0, 4.6), (8.0, 1.8))
    for (ux, uy), links in zip(us, ((0, 1), (1, 2), (0, 2))):
        for k in links:
            a.plot([ux, it[k][0]], [uy, it[k][1]], color=fs.INK_MUTED, lw=0.7, zorder=1)
    for x, y in us:
        agent(a, x, y, 0.7, "U")
    for x, y in it:
        box(a, x, y, 1.3, 1.1, "I", size=TXT - 0.6)
    fs.save(fig, "fig_dim_memory")


# ----------------------------------------------------------- 4. optimisation
def fig_optimisation():
    fig, ax = grid_axes(1, 3, 2.1)
    for a, title, signal, colour, learn in (
            (ax[0], "Against the recommendation objective", "clicks, ratings,\nreward, revenue", OK, True),
            (ax[1], "Against a proxy objective", "labels, tool traces,\nsimulation fidelity", ACCENT, True),
            (ax[2], "Not optimised", "", None, False)):
        panel(a, title)
        agent(a, 2.0, 6.4, 0.75); agent(a, 3.8, 6.4, 0.75)
        item_list(a, 8.0, 6.4)
        arrow(a, (4.7, 6.4), (7.3, 6.4))
        if learn:
            box(a, 6.6, 2.7, 4.4, 1.9, signal, fc="white", ec=colour, size=TXT - 0.9)
            if colour == OK:
                arrow(a, (8.0, 5.0), (7.8, 3.7), color=fs.INK_MUTED)
            arrow(a, (4.3, 2.7), (2.8, 5.5), color=colour, lw=1.0)
            a.text(2.0, 3.0, "update", ha="center", size=TXT - 0.8, color=colour)
        else:
            box(a, 2.9, 2.8, 4.4, 1.9, "frozen; prompt, tools,\nmemory schema set\nby the designer",
                fc="white", ec=fs.INK_MUTED, size=TXT - 1.0)
            a.text(7.4, 2.8, "no update\nfrom outcomes", ha="center", size=TXT - 0.8, color=fs.INK_2)
    fs.save(fig, "fig_dim_optimisation")


# -------------------------------------------------------------------- 5. span
def fig_span():
    fs.apply()
    fig, a = plt.subplots(figsize=(fs.LINEWIDTH_IN, 1.95))
    a.set_xlim(0, 100); a.set_ylim(0, 30); a.set_axis_off()
    stages = ["Preference\nacquisition", "Candidate\ngeneration", "Ranking or\nselection", "Delivery or\nexecution"]
    xs = [30, 47, 64, 81]
    for x, s in zip(xs, stages):
        a.text(x, 28.6, s, ha="center", va="top", size=TXT, color=fs.INK)
    rows = [("One stage", {2}), ("Two stages", {0, 2}), ("Three stages", {0, 1, 2}), ("Four stages", {0, 1, 2, 3})]
    for r, (lab, on) in enumerate(rows):
        y = 20.5 - r * 5.2
        a.text(14, y, lab, ha="right", va="center", size=TXT + 0.2, color=fs.INK)
        for i, x in enumerate(xs):
            agentic = i in on
            a.add_patch(FancyBboxPatch((x - 7.2, y - 1.8), 14.4, 3.6,
                                       boxstyle="round,pad=0,rounding_size=1.0",
                                       fc=AGENT if agentic else MODEL,
                                       ec=AGENT if agentic else MODEL_EDGE, lw=0.6))
            a.text(x, y, "agents" if agentic else "conventional", ha="center", va="center",
                   size=TXT - 0.9, color="white" if agentic else fs.INK_2)
            if i:
                a.annotate("", xy=(x - 7.4, y), xytext=(x - 9.6, y),
                           arrowprops=dict(arrowstyle="-|>", color=fs.INK_MUTED, lw=0.6, mutation_scale=5))
    a.text(55.5, 0.4, "Example placements; span counts the stages under agent control, whichever they are.",
           ha="center", size=TXT - 0.8, color=fs.INK_2, style="italic")
    fs.save(fig, "fig_dim_span")


def main():
    fs.apply()
    fig_role()
    fig_coordination()
    fig_memory()
    fig_optimisation()
    fig_span()


if __name__ == "__main__":
    main()
