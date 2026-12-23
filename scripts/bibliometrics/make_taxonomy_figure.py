"""Figure 8: taxonomy of agentic recommender systems, by lineage -> figures/fig_taxonomy.pdf/.png

Butterfly chart in TikZ: the characteristics of the five framework dimensions run down the
centre; bars give the share of language-model systems (left) and of systems without a
language model (right) holding each characteristic, within lineage. Counts are read from
Data/synthesis/_taxonomy_coded.csv (primary, classified systems) and checked against the
published table before drawing.

    python3 scripts/bibliometrics/make_taxonomy_figure.py
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd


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
        ("Role pipeline", "Sequential", False),
        ("Single agent", "Solo", False),
        ("Orchestrated roles", "Coordinator-led", False),
        ("Jointly trained agents", "Cooperative learning", False),
        ("Composite / other", "Hybrid", True),
        ("User/item agents", "User-item society", False),
        ("Entity/population agents", "Population", False),
        ("Peer / adversarial", "Deliberative", False),
    ]),
    ("Memory", "memory_g", [
        ("Flat profile", "User profile", True),
        (None, "Stateless", False),
        ("Tiered", "Hierarchical memory", False),
        ("External store", "Retrieval store", False),
        ("Graph / collaborative", "Collaborative graph", False),
    ]),
    ("Optimisation", "optimisation", [
        ("none", "Frozen", False),
        ("rec", "Outcome-optimised", False),
        ("proxy", "Proxy-optimised", False),
    ]),
    ("Agentic span", "span_n", [
        (1.0, "Single component", False),
        (2.0, "Partial pipeline", False),
        (3.0, "Extended pipeline", False),
        (4.0, "Whole pipeline", False),
        (None, "External to pipeline", False),
    ]),
]
# Published counts (Table 4), checked so the figure cannot drift from the text.
EXPECTED = {
    # 248 systems: the 211 of the December searches, less 8 excluded under the revised
    # criteria, plus 45 from the corrected keyword rule and the RL update (V3 revision)
    "Agentic role": [166, 24, 12, 25, 9, 12],
    "Coordination": [58, 70, 33, 22, 5, 11, 40, 9],
    "Memory": [47, 46, 27, 112, 16],
    "Optimisation": [109, 111, 28],
    "Agentic span": [57, 53, 45, 36, 57],
}


def count(df, col, val):
    return int(df[col].isna().sum()) if val is None else int((df[col] == val).sum())


def main() -> None:
    d = pd.read_csv(SRC)
    d = d[(d["category"] == "P") & (d["classified"] == True)]  # noqa: E712
    total = len(d)
    assert total == 248, total  # 211 classified systems - 8 excluded under the revised criteria + 45 (V3 revision)
    lm = d[d["llm"].astype(str) == "True"]
    tree = []
    for dim, col, leaves in DIMS:
        ns = [count(d, col, v) for v, _, _ in leaves]
        nl = [count(lm, col, v) for v, _, _ in leaves]
        assert ns == EXPECTED[dim], (dim, ns)
        assert sum(ns) == total, (dim, sum(ns))
        tree.append((dim, [(lab, n, res, k) for (_, lab, res), n, k in zip(leaves, ns, nl)]))

    write_butterfly(tree, total, len(lm))


# Conceptual order of the characteristics (Table 9 gives them by frequency).
ORDER = {
    "Agentic role": ["In-loop recommender", "Agent-assisted recommender", "User simulator",
                     "Benchmark or environment", "Adversary", "Recommender optimiser"],
    "Coordination": ["Solo", "Sequential", "Coordinator-led", "Deliberative",
                     "User-item society", "Population", "Cooperative learning", "Hybrid"],
    "Memory": ["Stateless", "User profile", "Hierarchical memory", "Retrieval store", "Collaborative graph"],
    "Optimisation": ["Frozen", "Proxy-optimised", "Outcome-optimised"],
    "Agentic span": ["Single component", "Partial pipeline", "Extended pipeline", "Whole pipeline", "External to pipeline"],
}
ICONS = {"Agentic role": "theater-masks", "Coordination": "sitemap", "Memory": "database",
         "Optimisation": "bullseye", "Agentic span": "route"}
SRC_TEX = Path("figures/src/fig_taxonomy.tex")


def tex(s: str) -> str:
    return s.replace("&", r"\&").replace("\n", r"\\")


def write_butterfly(tree, total, n_lm) -> None:
    """Butterfly chart: characteristics in the centre, the share of language-model systems
    to the left and the share of systems without a language model to the right. Shares are
    within lineage, so the two sides are comparable despite their different sizes."""
    W, lab_w, row, dimh = 159.0, 44.0, 3.8, 8.0      # mm
    cx = W / 2
    lx, rx = cx - lab_w / 2, cx + lab_w / 2                     # inner bar origins
    span = lx - 9.0                                             # 100 % bar length
    n_rl = total - n_lm
    L = [r"""% GENERATED by scripts/bibliometrics/make_taxonomy_figure.py -- do not edit by hand.
\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{fontawesome5}
\hyphenpenalty=10000 \exhyphenpenalty=10000
\definecolor{dark}{HTML}{0B4F51}
\definecolor{lmc}{HTML}{0F7C7E}
\definecolor{rlc}{HTML}{D98E1E}
\definecolor{ink}{HTML}{0B0B0B}
\definecolor{ink2}{HTML}{52514E}
\definecolor{rule}{HTML}{C9C8C4}
\definecolor{track}{HTML}{F1F0ED}
\begin{document}
\begin{tikzpicture}[x=1mm, y=1mm, font=\footnotesize, text=ink]"""]
    # column heads, centred over their bar tracks
    for xc, col, txt in ((lx - 1.5 - span / 2, "lmc", f"Language-model systems ({n_lm})"),
                         (rx + 1.5 + span / 2, "rlc", f"Systems without a language model ({n_rl})")):
        L.append(rf"\node[anchor=south, text={col}, font=\footnotesize\bfseries, inner sep=0pt] "
                 rf"at ({xc:.2f},1.5) {{{txt}}};")
    y = 0.0
    for r, (dim, leaves) in enumerate(tree):
        y -= dimh
        L.append(rf"\draw[rule, line width=0.4pt] (0,{y + dimh - 1.2:.2f}) -- ({W:.2f},{y + dimh - 1.2:.2f});")
        L.append(rf"\node[text=dark, font=\footnotesize\bfseries, inner sep=0pt] at ({cx:.2f},{y + 2.6:.2f}) "
                 rf"{{\faIcon{{{ICONS[dim]}}}\enspace {dim}}};")
        rank = {lab: i for i, lab in enumerate(ORDER[dim])}
        for lab, n, res, nl in sorted(leaves, key=lambda t: rank[t[0]]):
            y -= row
            yc = y + row / 2
            style = r"\itshape\color{ink2}" if res else ""
            L.append(rf"\node[font=\scriptsize{style}, inner sep=0pt] at ({cx:.2f},{yc:.2f}) "
                     rf"{{{lab.replace(chr(10), ' ')}}};")
            for k, base, sgn, col in ((nl, n_lm, -1, "lmc"), (n - nl, n_rl, 1, "rlc")):
                x0 = lx - 1.5 if sgn < 0 else rx + 1.5
                share = k / base
                L.append(rf"\fill[track] ({x0:.2f},{yc - row * 0.32:.2f}) rectangle "
                         rf"++({sgn * span:.2f},{row * 0.64:.2f});")
                if k:
                    L.append(rf"\fill[{col}] ({x0:.2f},{yc - row * 0.32:.2f}) rectangle "
                             rf"++({sgn * span * share:.2f},{row * 0.64:.2f});")
                anchor = "east" if sgn < 0 else "west"
                txt = rf"{round(100 * share)}\%"
                tcol = "ink" if k else "rule"
                L.append(rf"\node[anchor={anchor}, inner sep=0pt, text={tcol}, font=\scriptsize] "
                         rf"at ({x0 + sgn * (span + 1.0):.2f},{yc:.2f}) {{{txt}}};")
    L.append(rf"\draw[rule, line width=0.4pt] (0,{y - 1.2:.2f}) -- ({W:.2f},{y - 1.2:.2f});")
    L.append(r"\end{tikzpicture}")
    L.append(r"\end{document}")
    _compile(L)


def _compile(L) -> None:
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
    print("  wrote figures/fig_taxonomy.pdf  + .png  (TikZ butterfly)")


if __name__ == "__main__":
    main()
