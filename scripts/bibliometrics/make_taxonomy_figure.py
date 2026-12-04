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
    tree = []
    for dim, col, leaves in DIMS:
        ns = [count(d, col, v) for v, _, _ in leaves]
        assert ns == EXPECTED[dim], (dim, ns)
        assert sum(ns) == total, (dim, sum(ns))
        tree.append((dim, [(lab, n, res) for (_, lab, res), n in zip(leaves, ns)]))

    write_tikz(tree, total)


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


def write_tikz(tree, total) -> None:
    """Write the TikZ source with the counts above, then compile it to figures/fig_taxonomy.pdf."""
    colw, gap = 30.0, 2.25                          # mm; 5 columns span the 159 mm text width
    L = [r"""% GENERATED by scripts/bibliometrics/make_taxonomy_figure.py -- do not edit by hand.
\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{fontawesome5}
\usetikzlibrary{calc}
\hyphenpenalty=10000 \exhyphenpenalty=10000
\definecolor{dark}{HTML}{0B4F51}
\definecolor{mid}{HTML}{0F7C7E}
\definecolor{bar}{HTML}{9CCFCE}
\definecolor{resid}{HTML}{C9C8C4}
\definecolor{ink}{HTML}{0B0B0B}
\definecolor{ink2}{HTML}{52514E}
\definecolor{rule}{HTML}{8A8985}
\begin{document}
\begin{tikzpicture}[x=1mm, y=1mm, font=\footnotesize, text=ink]"""]
    width = 5 * colw + 4 * gap
    L.append(rf"\node[fill=dark, rounded corners=2pt, minimum width=62mm, minimum height=7.5mm, "
             rf"text=white, font=\small\bfseries] (root) at ({width / 2:.2f}, 0) {{Agentic recommender systems}};")
    L.append(rf"\draw[rule, line width=0.6pt] (root.south) -- ({width / 2:.2f}, -7);")
    L.append(rf"\draw[rule, line width=0.6pt] ({colw / 2:.2f}, -7) -- ({width - colw / 2:.2f}, -7);")
    for k, (dim, leaves) in enumerate(tree):
        x0 = k * (colw + gap)
        cx = x0 + colw / 2
        L.append(rf"\draw[rule, line width=0.6pt] ({cx:.2f}, -7) -- ({cx:.2f}, -10);")
        L.append(rf"\node[fill=mid, rounded corners=2pt, minimum width={colw}mm, minimum height=7mm, "
                 rf"text=white, font=\footnotesize\bfseries, anchor=north] at ({cx:.2f}, -10) "
                 rf"{{\faIcon{{{ICONS[dim]}}}\enspace {dim}}};")
        L.append(rf"\node[anchor=north, inner sep=0pt, text width={colw - 1}mm, align=center, "
                 rf"font=\scriptsize\itshape\linespread{{0.92}}\selectfont, text=ink2] "
                 rf"(Q{k}) at ({cx:.2f}, -18.6) {{{QUESTIONS[dim]}}};")
        rank = {lab: i for i, lab in enumerate(ORDER[dim])}
        leaves = sorted(leaves, key=lambda t: rank[t[0]])
        prev = None
        for i, (lab, n, res) in enumerate(leaves):
            nm, bn = f"L{k}x{i}", f"B{k}x{i}"
            style = r"\itshape\color{ink2}" if res else ""
            at = (f"({x0 + 0.8:.2f}, -28.0)" if prev is None   # same start row in every column
                  else f"($({prev}.south west)+(0,-2.0)$)")
            # label, count on its first line, and a share bar placed under the label as set
            L.append(rf"\node[anchor=north west, inner sep=0pt, text width=23.8mm, align=left, "
                     rf"font=\footnotesize\linespread{{0.92}}\selectfont{style}] ({nm}) at {at} "
                     rf"{{{tex(lab)}}};")
            L.append(rf"\node[anchor=north east, inner sep=0pt, font=\footnotesize\bfseries] "
                     rf"at ({x0 + colw - 0.6:.2f}, 0 |- {nm}.north) {{{n}}};")
            L.append(rf"\node[anchor=north west, inner sep=0pt, fill={'resid' if res else 'bar'}, "
                     rf"minimum height=1mm, minimum width={max((colw - 1.4) * n / total, 0.4):.2f}mm] "
                     rf"({bn}) at ($({nm}.south west)+(0,-1.1)$) {{}};")
            prev = bn
    L.append(r"\end{tikzpicture}")
    L.append(r"\end{document}")
    SRC_TEX.parent.mkdir(parents=True, exist_ok=True)
    SRC_TEX.write_text("\n".join(L) + "\n", encoding="utf-8")
    import shutil
    import subprocess
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", SRC_TEX.name],
                   cwd=SRC_TEX.parent, check=True, stdout=subprocess.DEVNULL)
    shutil.copy(SRC_TEX.with_suffix(".pdf"), "figures/fig_taxonomy.pdf")
    for ext in (".aux", ".log"):
        SRC_TEX.with_suffix(ext).unlink(missing_ok=True)
    subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", "figures/fig_taxonomy.pdf",
                    "figures/fig_taxonomy"], check=True)
    print("  wrote figures/fig_taxonomy.pdf  + .png  (TikZ)")


if __name__ == "__main__":
    main()
