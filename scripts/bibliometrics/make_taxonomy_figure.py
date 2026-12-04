"""Taxonomy tree of agentic recommender systems -> figures/fig_taxonomy.pdf/.png

Draws the five framework dimensions of Table 4 as a top-down tree: the field
at the root, one column per dimension, and its characteristics below in the
table's order. Each characteristic box is shaded in proportion to the share of
the 55 classified systems that hold it; residual categories are grey and
italic. Counts are read from Data/synthesis/_taxonomy_coded.csv (primary,
classified systems) and checked against the published table before drawing.

    python3 scripts/bibliometrics/make_taxonomy_figure.py
"""
from __future__ import annotations
import sys, pathlib, textwrap
from pathlib import Path
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import figstyle as fs

SRC = "Data/synthesis/_taxonomy_coded.csv"

# (dimension, column, [(code value, label, residual?)]) -- order as in Table 4
DIMS = [
    ("Agentic role", "agent_role", [
        ("agent-as-recommender", "In-loop recommender", False),
        ("agent-as-simulator", "User simulator", False),
        ("agent-as-benchmark", "Benchmark or environment", False),
        ("agent-assisted", "Agent-assisted recommender", False),
        ("agent-as-adversary", "Adversary", False),
        ("agent-as-optimiser", "Recommender optimiser", False),
    ]),
    ("Coordination", "coord", [
        ("Role pipeline", "Role pipeline", False),
        ("Single agent", "Single agent", False),
        ("Orchestrated roles", "Orchestrated roles", False),
        ("Composite / other", "Composite or other", True),
        ("User/item agents", "User and item agents", False),
        ("Entity/population agents", "Entity or\npopulation agents", False),
        ("Peer / adversarial", "Peer or adversarial", False),
    ]),
    ("Memory", "memory_g", [
        ("Flat profile", "Flat profile", True),
        (None, "None", False),
        ("Tiered", "Tiered", False),
        ("External store", "External store", False),
        ("Graph / collaborative", "Graph or collaborative", False),
    ]),
    ("Optimisation", "optimisation", [
        ("none", "Not optimised", False),
        ("rec", "Recommendation objective", False),
        ("proxy", "Proxy objective", False),
    ]),
    ("Agentic span", "span_n", [
        (1.0, "One stage", False),
        (2.0, "Two stages", False),
        (3.0, "Three stages", False),
        (4.0, "Four stages", False),
        (None, "Not applicable", False),
    ]),
]
# Published counts (Table 4), checked so the figure cannot drift from the text.
EXPECTED = {
    # 81 systems: 55 core + 26 from the supplementary RL search (Nov-Dec 2026)
    "Agentic role": [60, 5, 4, 9, 2, 1],
    "Coordination": [20, 16, 10, 20, 5, 8, 2],
    "Memory": [25, 40, 6, 6, 4],
    "Optimisation": [28, 42, 11],
    "Agentic span": [29, 23, 16, 12, 1],
}


def count(df, col, val):
    return int(df[col].isna().sum()) if val is None else int((df[col] == val).sum())


def main() -> None:
    d = pd.read_csv(SRC)
    d = d[(d["category"] == "P") & (d["classified"] == True)]  # noqa: E712
    total = len(d)
    assert total == 81, total  # 55 core + 26 supplementary
    lm = d[d["llm"].astype(str) == "True"]
    tree = []
    for dim, col, leaves in DIMS:
        ns = [count(d, col, v) for v, _, _ in leaves]
        nl = [count(lm, col, v) for v, _, _ in leaves]
        assert ns == EXPECTED[dim], (dim, ns)
        assert sum(ns) == total, (dim, sum(ns))
        tree.append((dim, [(lab, n, res, k) for (_, lab, res), n, k in zip(leaves, ns, nl)]))

    write_tikz(tree, total, len(lm))


# One guiding question per dimension (Section 4.2), shown under each header.
QUESTIONS = {
    "Agentic role": r"What do the agents produce?",
    "Coordination": r"How is the work divided among agents?",
    "Memory": r"What persists between decisions?",
    "Optimisation": r"What are the agents tuned toward?",
    "Agentic span": r"How many stages do agents control?",
}
# Conceptual order of the characteristics (Table 9 gives them by frequency).
ORDER = {
    "Agentic role": ["In-loop recommender", "Agent-assisted recommender", "User simulator",
                     "Benchmark or environment", "Adversary", "Recommender optimiser"],
    "Coordination": ["Single agent", "Role pipeline", "Orchestrated roles", "Peer or adversarial",
                     "User and item agents", "Entity or\npopulation agents", "Composite or other"],
    "Memory": ["None", "Flat profile", "Tiered", "External store", "Graph or collaborative"],
    "Optimisation": ["Not optimised", "Proxy objective", "Recommendation objective"],
    "Agentic span": ["One stage", "Two stages", "Three stages", "Four stages", "Not applicable"],
}
ICONS = {"Agentic role": "theater-masks", "Coordination": "sitemap", "Memory": "database",
         "Optimisation": "bullseye", "Agentic span": "route"}
SRC_TEX = Path("figures/src/fig_taxonomy.tex")


def tex(s: str) -> str:
    return s.replace("&", r"\&").replace("\n", r"\\")


def write_tikz(tree, total, n_lm) -> None:
    """Morphological box: one row per dimension, one cell per characteristic in conceptual
    order. Each cell holds a bar over the full cell width (= all classified systems) whose
    filled part is the share of systems with that characteristic, split by lineage."""
    W, head, gap, rowh, rgap = 159.0, 33.0, 1.2, 15.0, 2.2      # mm
    L = [r"""% GENERATED by scripts/bibliometrics/make_taxonomy_figure.py -- do not edit by hand.
\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{fontawesome5}
\usetikzlibrary{calc}
\hyphenpenalty=10000 \exhyphenpenalty=10000
\definecolor{dark}{HTML}{0B4F51}
\definecolor{lmc}{HTML}{0F7C7E}
\definecolor{rlc}{HTML}{D98E1E}
\definecolor{track}{HTML}{ECEBE7}
\definecolor{cell}{HTML}{FAFAF8}
\definecolor{ink}{HTML}{0B0B0B}
\definecolor{ink2}{HTML}{52514E}
\definecolor{rule}{HTML}{C9C8C4}
\begin{document}
\begin{tikzpicture}[x=1mm, y=1mm, font=\footnotesize, text=ink]"""]
    for r, (dim, leaves) in enumerate(tree):
        y1 = -r * (rowh + rgap)                     # top of the row
        y0 = y1 - rowh
        # row header: dimension, icon, guiding question
        L.append(rf"\fill[dark, rounded corners=1.8pt] (0,{y0:.2f}) rectangle ({head:.2f},{y1:.2f});")
        L.append(rf"\node[anchor=north west, text=white, font=\footnotesize\bfseries, inner sep=0pt] "
                 rf"at (2.2,{y1 - 2.4:.2f}) {{\faIcon{{{ICONS[dim]}}}\enspace {dim}}};")
        L.append(rf"\node[anchor=north west, text=white, font=\scriptsize\itshape\linespread{{0.9}}\selectfont, "
                 rf"text width={head - 4.4:.1f}mm, align=left, inner sep=0pt] at (2.2,{y1 - 7.2:.2f}) "
                 rf"{{{QUESTIONS[dim]}}};")
        rank = {lab: i for i, lab in enumerate(ORDER[dim])}
        leaves = sorted(leaves, key=lambda t: rank[t[0]])
        k = len(leaves)
        cw = (W - head - gap * k) / k
        for i, (lab, n, res, nl) in enumerate(leaves):
            x0 = head + gap + i * (cw + gap)
            L.append(rf"\draw[rule, fill=cell, line width=0.4pt, rounded corners=1.2pt{', dashed' if res else ''}] "
                     rf"({x0:.2f},{y0:.2f}) rectangle ({x0 + cw:.2f},{y1:.2f});")
            style = r"\itshape\color{ink2}" if res else ""
            L.append(rf"\node[anchor=north, text width={cw - 2.0:.2f}mm, align=center, inner sep=0pt, "
                     rf"font=\scriptsize\linespread{{0.9}}\selectfont{style}] at ({x0 + cw / 2:.2f},{y1 - 1.6:.2f}) "
                     rf"{{{tex(lab)}}};")
            # bar: full width = all classified systems; teal = language-model, amber = other systems
            bx, by, bw, bh = x0 + 1.4, y0 + 2.2, cw - 7.2, 1.6      # count sits right of the bar
            L.append(rf"\fill[track] ({bx:.2f},{by:.2f}) rectangle ++({bw:.2f},{bh:.2f});")
            if nl:
                L.append(rf"\fill[lmc] ({bx:.2f},{by:.2f}) rectangle ++({bw * nl / total:.2f},{bh:.2f});")
            if n - nl:
                L.append(rf"\fill[rlc] ({bx + bw * nl / total:.2f},{by:.2f}) rectangle "
                         rf"++({bw * (n - nl) / total:.2f},{bh:.2f});")
            L.append(rf"\node[anchor=east, inner sep=0pt, font=\scriptsize\bfseries] "
                     rf"at ({x0 + cw - 1.2:.2f},{by + bh / 2:.2f}) {{{n}}};")
    yl = -len(tree) * (rowh + rgap) + rgap - 5.2
    L.append(rf"\fill[lmc] (0,{yl:.2f}) rectangle ++(3,1.6);")
    L.append(rf"\node[anchor=west, font=\scriptsize, inner sep=0pt] at (4,{yl + 0.8:.2f}) "
             rf"{{language-model systems ({n_lm})}};")
    L.append(rf"\fill[rlc] (46,{yl:.2f}) rectangle ++(3,1.6);")
    L.append(rf"\node[anchor=west, font=\scriptsize, inner sep=0pt] at (50,{yl + 0.8:.2f}) "
             rf"{{systems without a language model ({total - n_lm})}};")
    L.append(rf"\node[anchor=west, font=\scriptsize, text=ink2, inner sep=0pt] at (104,{yl + 0.8:.2f}) "
             rf"{{bar width = all {total} systems}};")
    L.append(r"\end{tikzpicture}")
    L.append(r"\end{document}")
    SRC_TEX.parent.mkdir(parents=True, exist_ok=True)
    SRC_TEX.write_text("\n".join(L) + "\n", encoding="utf-8")
    import shutil
    import subprocess
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", SRC_TEX.name],
                   cwd=SRC_TEX.parent, check=True, stdout=subprocess.DEVNULL)
    shutil.copy(SRC_TEX.with_suffix(".pdf"), "figures/fig_taxonomy.pdf")
    for ext in (".aux", ".log", ".pdf"):
        SRC_TEX.with_suffix(ext).unlink(missing_ok=True)
    subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", "figures/fig_taxonomy.pdf",
                    "figures/fig_taxonomy"], check=True)
    print("  wrote figures/fig_taxonomy.pdf  + .png  (TikZ morphological box)")


if __name__ == "__main__":
    main()
