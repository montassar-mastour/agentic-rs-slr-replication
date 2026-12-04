"""Introduction figure: how recommendation moved toward agentic systems (Section 1.2).

Two lineages, not one language-model-centred path: reinforcement learning, then
multi-agent reinforcement learning; language models as features, then as agents.
Both converge on agentic recommender systems. Lineage colours follow
fig_lineage_evolution (orange: reinforcement learning, blue: language models).
Example systems are those cited in Section 1.2.

    python3 scripts/bibliometrics/make_evolution_figure.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figstyle as fs  # noqa: E402

RL, RL_BG = fs.SERIES[1], "#FBE3D9"
LM, LM_BG = fs.SERIES[0], "#DCEAFB"
GREY_BG, GREY = "#ECEBE7", fs.INK_MUTED
DARK = fs.RAMP[-1]
T = 7.4       # body text in boxes
S = 7.0       # secondary text


def box(ax, x, y, w, h, title, body, fc, ec, tcolor=fs.INK, bcolor=fs.INK_2, tsize=T):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=1.1",
                                fc=fc, ec=ec, lw=0.8, zorder=2))
    ax.text(x, y + h / 2 - 1.15, title, ha="center", va="top", size=tsize, weight="bold",
            color=tcolor, zorder=3, linespacing=1.05)
    if body:
        ax.text(x, y - h / 2 + 1.0, body, ha="center", va="bottom", size=S,
                color=bcolor, zorder=3, linespacing=1.1)


def arrow(ax, p, q, color=GREY, lw=1.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, color=color,
                                 lw=lw, zorder=1, shrinkA=0, shrinkB=0))


def main():
    fs.apply()
    fig, ax = plt.subplots(figsize=(fs.LINEWIDTH_IN, 2.75))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 44)
    ax.set_axis_off()
    WT, WL, H = 16.0, 21.0, 11.5                 # trunk width, lineage width, height
    yt, yb, ym = 33.0, 9.0, 21.0                 # RL lane, LM lane, shared trunk
    xa, xb, xc, xd = 8.3, 26.8, 47.75, 70.25     # column centres
    xe, we = 91.0, 17.0                          # agentic box

    # shared trunk: conventional and deep-learning recommenders
    box(ax, xa, ym, WT, H, "Conventional\nrecommenders", "collaborative\nfiltering", GREY_BG, GREY)
    box(ax, xb, ym, WT, H, "Deep-learning\nrecommenders", "non-linear,\nsequential", GREY_BG, GREY)
    arrow(ax, (xa + WT / 2, ym), (xb - WT / 2, ym))
    ax.text((xa + xb) / 2, ym - H / 2 - 1.3, "one ranking per request", ha="center", va="top",
            size=S, color=fs.INK_2, style="italic")

    # reinforcement-learning lineage
    ax.text((xc + xd) / 2, yt + H / 2 + 1.0, "Reinforcement-learning lineage", ha="center",
            va="bottom", size=T, color=RL, weight="bold")
    box(ax, xc, yt, WL, H, "Reinforcement\nlearning", "sequential\ndecisions (DRN)", RL_BG, RL)
    box(ax, xd, yt, WL, H, "Multi-agent\nreinforcement learning", "policies divide the\ndecision (POMEE)",
        RL_BG, RL, tsize=6.9)
    arrow(ax, (xc + WL / 2, yt), (xd - WL / 2, yt), RL)

    # language-model lineage
    ax.text((xc + xd) / 2, yb - H / 2 - 1.0, "Language-model lineage", ha="center", va="top",
            size=T, color=LM, weight="bold")
    box(ax, xc, yb, WL, H, "Language-model-\nenhanced", "semantic features,\nexplanations", LM_BG, LM)
    box(ax, xd, yb, WL, H, "Language-model\nagents", "plan, call tools\n(InteRecAgent)", LM_BG, LM)
    arrow(ax, (xc + WL / 2, yb), (xd - WL / 2, yb), LM)

    # split from the trunk, merge into agentic recommender systems
    arrow(ax, (xb + WT / 2, ym + 2.0), (xc - WL / 2, yt - 1.5), RL)
    arrow(ax, (xb + WT / 2, ym - 2.0), (xc - WL / 2, yb + 1.5), LM)
    ax.add_patch(FancyBboxPatch((xe - we / 2, ym - 9.0), we, 18.0,
                                boxstyle="round,pad=0,rounding_size=1.2",
                                fc=DARK, ec=DARK, zorder=2))
    ax.text(xe, ym + 7.0, "Agentic\nrecommender\nsystems", ha="center", va="top",
            size=T + 0.4, weight="bold", color="white", zorder=3, linespacing=1.05)
    ax.text(xe, ym - 7.8, "plan, use tools,\nkeep memory,\ncoordinate",
            ha="center", va="bottom", size=S, color="white", zorder=3, linespacing=1.1)
    arrow(ax, (xd + WL / 2, yt - 1.5), (xe - we / 2, ym + 4.5), RL)
    arrow(ax, (xd + WL / 2, yb + 1.5), (xe - we / 2, ym - 4.5), LM)

    fs.save(fig, "fig_evolution")


if __name__ == "__main__":
    main()
