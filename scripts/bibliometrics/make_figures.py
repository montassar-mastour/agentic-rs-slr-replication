#!/usr/bin/env python3
"""Generate every figure in Section 3 from the project's own data files.

Nothing here is hand-entered: each figure recomputes its numbers from the
screened records (Data/prisma/screened_records.csv, written from the latest search
data by scripts/preprocessing/build_screened_records.py; see screened.py) or from
the included reports, so a figure can never drift from the PRISMA counts or the
tables in the manuscript.

    python3 scripts/bibliometrics/make_figures.py            # all figures
    python3 scripts/bibliometrics/make_figures.py lift network

Figures written to figures/ as vector PDF (for \\includegraphics) and
300 dpi PNG (for slides).

    fig_annual_production   growth of the screened records          records screened
    fig_source_contribution where the records came from             records screened
    fig_tradition_lift      vocabularies that avoid one another     records screened
    fig_keyword_network     the same result, as a co-word network   records screened
    fig_bradford            venue dispersion                        records with a venue
    fig_corpus_profile      the reviewed corpus, four dimensions    included reports
    fig_lineage_evolution   the two lineages over time              records / systems
    fig_publishers          where the work is published             records / reports

Run from the repository root.
"""
from __future__ import annotations
import csv, io, os, re, sys, collections, pathlib
import numpy as np
import matplotlib.pyplot as plt
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import figstyle as fs
import screened

POOL  = screened.SCREENED     # records screened (PRISMA), latest search data
NOTES = "obsidian/papers"


# ==========================================================================
# Data access
# ==========================================================================
def load_pool() -> list[dict]:
    return screened.load()


def load_corpus() -> list[dict]:
    """The 67 included reports, read from the extraction notes' frontmatter."""
    out = []
    for fn in sorted(os.listdir(NOTES)):
        m = re.match(r"^(\d+)_", fn)
        if not fn.endswith(".md") or not m:
            continue
        t = io.open(os.path.join(NOTES, fn), encoding="utf-8", errors="replace").read(4000)
        g = lambda k: (re.search(rf"^{k}:\s*\"?([^\"\n]*)\"?\s*$", t, re.M) or [None, ""])[1]
        cat = (g("category") or "").strip()
        if cat in ("P", "S"):
            out.append({"n": int(m.group(1)), "cat": cat, "year": g("year").strip(),
                        "venue": g("venue"), "score": g("quality_score").strip()})
    return out


# ==========================================================================
# 1. Annual production
# ==========================================================================
def fig_annual_production() -> None:
    rows = load_pool()
    c = screened.year_counts(rows)        # closes on the PRISMA count
    years = sorted(c)
    vals = [c[y] for y in years]

    fig, ax = fs.figure(height=2.9)
    fs.grid(ax)
    bars = ax.bar(years, vals, width=0.62, color=fs.PRIMARY, zorder=3)
    # The final year is truncated at the retrieval date -- mark it, do not hide it.
    bars[-1].set_color(fs.RAMP[2])
    bars[-1].set_hatch("///")
    bars[-1].set_edgecolor(fs.SURFACE)
    bars[-1].set_linewidth(0.8)

    ax.set_ylim(0, max(vals) * 1.16)
    fs.label_bars(ax, bars, vals)
    ax.set_ylabel("Records screened")
    ax.set_xlabel("")
    ax.tick_params(axis="x", length=0)
    # A short label directly above the hatched bar, narrow enough that it cannot
    # reach the neighbouring bar. The full explanation lives in the caption --
    # earlier drafts put two lines of grey text across the 2025 bar, unreadable.
    ax.text(len(years) - 1, vals[-1] + max(vals) * 0.085, "partial year",
            ha="center", va="bottom", fontsize=7.5, color=fs.INK_MUTED,
            style="italic")
    fs.save(fig, "fig_annual_production")


# ==========================================================================
# 2. Source contribution
# ==========================================================================
def fig_source_contribution() -> None:
    rows = load_pool()
    c = collections.Counter(r["SOURCE_DB"].strip() for r in rows if r["SOURCE_DB"].strip())
    items = c.most_common()
    labels = [k for k, _ in items][::-1]
    vals = [v for _, v in items][::-1]
    total = sum(vals)

    fig, ax = fs.figure(height=2.6)
    fs.grid(ax, axis="x")
    bars = ax.barh(labels, vals, height=0.6, color=fs.PRIMARY, zorder=3)
    ax.set_xlim(0, max(vals) * 1.22)
    for b, v in zip(bars, vals):
        ax.text(b.get_width() + max(vals) * 0.018, b.get_y() + b.get_height() / 2,
                f"{v}   {100*v/total:.1f}%", va="center", ha="left",
                color=fs.INK_2, size=8)
    ax.set_xlabel("Records contributed to the screened pool")
    ax.tick_params(axis="y", length=0)
    fs.save(fig, "fig_source_contribution")


# ==========================================================================
# 3. Tradition lift -- the analytical figure
# ==========================================================================
ANCHORS = {
    "language-model":      r"\b(large language model|llm|gpt|chatgpt|prompt|transformer backbone|foundation model)\b",
    "reinforcement-learn": r"\b(reinforcement learning|markov decision process|mdp|q-learning|policy gradient|actor.critic|reward function)\b",
    "multi-agent/MAS":     r"\b(multi.agent|marl|agent.based model|swarm|coordination game)\b",
    "recommendation-task": r"\b(recommender system|recommendation system|user.item|collaborative filtering|top.k recommendation)\b",
}
SHORT = {"language-model": "language model", "reinforcement-learn": "reinforcement learning",
         "multi-agent/MAS": "multi-agent / ABM", "recommendation-task": "recommendation task"}


def _anchor_hits(rows):
    hits = {k: set() for k in ANCHORS}
    for i, r in enumerate(rows):
        t = " ".join([r.get("TI") or "", r.get("DE") or "", r.get("AB") or ""]).lower()
        for k, pat in ANCHORS.items():
            if re.search(pat, t):
                hits[k].add(i)
    return hits


def fig_tradition_lift() -> None:
    rows = load_pool()
    N = len(rows)
    hits = _anchor_hits(rows)
    keys = list(ANCHORS)
    pairs = []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            obs = len(hits[a] & hits[b])
            exp = len(hits[a]) * len(hits[b]) / N
            pairs.append((f"{SHORT[a]}  ×  {SHORT[b]}", obs, exp, obs / exp))
    pairs.sort(key=lambda p: p[3])

    labels = [p[0] for p in pairs]
    lifts = [p[3] for p in pairs]
    y = np.arange(len(pairs))

    fig, ax = fs.figure(height=3.4)
    ax.axvline(1.0, color=fs.NEUTRAL, lw=1.2, zorder=2)
    for yi, lift in zip(y, lifts):
        col = fs.DIVERGE_HI if lift >= 1 else fs.DIVERGE_LO
        ax.plot([1.0, lift], [yi, yi], color=col, lw=2.0, solid_capstyle="round", zorder=3)
        ax.plot([lift], [yi], "o", color=col, ms=7, zorder=4,
                markeredgecolor=fs.SURFACE, markeredgewidth=1.2)

    for yi, (lab, obs, exp, lift) in zip(y, pairs):
        off = 0.045 if lift >= 1 else -0.045
        ax.text(lift + off, yi, f"{lift:.2f}", va="center",
                ha="left" if lift >= 1 else "right",
                color=fs.INK, size=8.5, fontweight="bold")
        # Right-aligned column at the axis edge: never collides with the value label,
        # however long the lollipop is.
        ax.text(2.12, yi, f"observed {obs},  expected {exp:.0f}",
                va="center", ha="right", color=fs.INK_MUTED, size=7.5)

    ax.set_yticks(y); ax.set_yticklabels(labels)
    ax.set_xlim(0.0, 2.15); ax.set_ylim(-0.6, len(pairs) - 0.4)
    ax.set_xticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xlabel("Lift  (observed co-occurrence ÷ expected under independence)")
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", zorder=0); ax.set_axisbelow(True)
    ax.text(1.0, len(pairs) - 0.32, "independence", ha="center", va="bottom",
            color=fs.INK_MUTED, size=7.5)
    ax.text(0.06, -0.42, "← vocabularies avoid one another", color=fs.DIVERGE_LO, size=7.5)
    ax.text(2.12, -0.42, "co-occur →", color=fs.DIVERGE_HI, size=7.5, ha="right")
    fs.save(fig, "fig_tradition_lift")


# ==========================================================================
# 4. Keyword co-occurrence network
# ==========================================================================
DROP = {"na", "computer science", "psychology", "business", "medicine", "engineering",
        "political science", "sociology", "mathematics", "economics", "philosophy",
        "biology", "physics", "geography", "history", "art", "chemistry",
        "materials science", "key (lock)", "context (archaeology)", "systems"}
ALIAS = {"llm": "large language model", "llms": "large language model",
         "large language models": "large language model",
         "recommender systems": "recommender system", "recommendation system": "recommender system",
         "recommendation systems": "recommender system", "recommendation": "recommender system",
         "recommender": "recommender system", "multi-agent systems": "multi-agent system",
         "multiagent systems": "multi-agent system", "multi agent system": "multi-agent system",
         "conversational recommender systems": "conversational recommender system",
         "graph neural networks": "graph neural network", "agents": "agent",
         "ai agents": "agent", "llm agents": "llm agent",
         "reinforcement learning (rl)": "reinforcement learning",
         "generative artificial intelligence": "generative ai",
         "retrieval augmented generation": "retrieval-augmented generation",
         "rag": "retrieval-augmented generation"}


def _keywords(row):
    d = (row.get("DE") or "").strip()
    if not d:
        return set()
    parts = re.split(r"[;|]", d)
    if len(parts) == 1:
        parts = d.split(",")
    out = set()
    for p in parts:
        k = re.sub(r"\((llms?|llm)\)", "", p.strip().lower()).strip()
        k = re.sub(r"\s+", " ", k)
        k = ALIAS.get(k, k)
        if k and k not in DROP and len(k) > 2:
            out.add(k)
    return out


def fig_keyword_network(min_freq: int = 10, min_edge: int = 4) -> None:
    """Co-word network over the screened pool, on a circular layout.

    A force-directed layout cannot guarantee label separation for 24 labelled
    nodes at manuscript width -- the hubs collapse together and their labels
    stack. A circle ordered by community places every label on its own radius,
    so the figure stays readable in print, and it makes community membership
    legible in the node order rather than only in the colour.

    Read this figure as an illustration. The evidence for tradition separation
    is the lift table; modularity here is weak and the caption says so.
    """
    import networkx as nx
    rows = load_pool()
    docs = [k for k in (_keywords(r) for r in rows) if len(k) >= 2]
    freq = collections.Counter(k for d in docs for k in d)
    vocab = {k for k, v in freq.items() if v >= min_freq}

    co = collections.Counter()
    for d in docs:
        ks = sorted(d & vocab)
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                co[(ks[i], ks[j])] += 1

    G = nx.Graph()
    for k in vocab:
        G.add_node(k, freq=freq[k])
    for (a, b), w in co.items():
        if w >= min_edge:
            G.add_edge(a, b, weight=w)
    G.remove_nodes_from([n for n in list(G) if G.degree(n) <= 1])

    comms = list(nx.community.greedy_modularity_communities(G, weight="weight"))
    comms.sort(key=len, reverse=True)
    modularity = nx.community.modularity(G, comms, weight="weight")

    # Node order: grouped by community, most frequent first within each group.
    order, colour = [], {}
    for i, c in enumerate(comms):
        members = sorted(c, key=lambda n: -freq[n])
        order += members
        for n in members:
            colour[n] = fs.SERIES[i] if i < len(fs.SERIES) else fs.INK_MUTED

    N = len(order)
    ang = {n: 2 * np.pi * i / N + np.pi / 2 for i, n in enumerate(order)}
    pos = {n: (np.cos(a), np.sin(a)) for n, a in ang.items()}

    fig, ax = fs.figure(height=5.9)
    wmax = max(d["weight"] for *_, d in G.edges(data=True))
    for a, b, d in G.edges(data=True):
        # Chords bowed toward the centre keep the interior from becoming a solid block.
        x0, y0 = pos[a]; x1, y1 = pos[b]
        t = np.linspace(0, 1, 60)
        bx = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * 0.12 * (x0 + x1) + t ** 2 * x1
        by = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * 0.12 * (y0 + y1) + t ** 2 * y1
        ax.plot(bx, by, color="#DCDBD7", lw=0.3 + 1.9 * d["weight"] / wmax, zorder=1)

    fmax = max(freq[n] for n in G)
    marker_area = {n: 40 + 520 * (freq[n] / fmax) ** 0.6 for n in order}
    for n in order:
        ax.scatter(*pos[n], s=marker_area[n], color=colour[n], zorder=3,
                   edgecolors=fs.SURFACE, linewidths=1.2)

    # Every node labelled on its own radius: no two labels can collide, and the
    # aqua slot's sub-3:1 contrast is relieved by a visible label as required.
    for n in order:
        a = ang[n]
        deg = np.degrees(a) % 360
        # Every label must read outward from its own node. On the left half of the
        # circle the text is flipped and right-anchored so it still runs away from
        # the centre; without this, labels at the top read mirrored and labels at
        # the bottom run inward across the chords.
        if 90 < deg <= 270:
            rot, ha = deg - 180, "right"
        else:
            rot, ha = deg, "left"
        # Offset in POINTS by this node's own radius, not by a fixed radius in
        # data units: the two hub markers are several times the area of the
        # smallest, and a constant gap left their labels sitting inside them.
        pad = np.sqrt(marker_area[n] / np.pi) + 4.5
        ax.annotate(n, (np.cos(a), np.sin(a)),
                    xytext=(pad * np.cos(a), pad * np.sin(a)),
                    textcoords="offset points",
                    rotation=rot, rotation_mode="anchor",
                    ha=ha, va="center", fontsize=7.0, color=fs.INK_2, zorder=4)

    ax.set_aspect("equal")
    ax.set_axis_off()
        # Asymmetric limits: the longest labels sit at the bottom of the circle and
    # need clearance from the footnote beneath them.
    ax.set_xlim(-2.05, 2.05); ax.set_ylim(-2.15, 1.85)
    ax.set_title(f"Keyword co-occurrence, {N} terms at frequency \u2265 {min_freq}, "
                 f"grouped by detected community", color=fs.INK, pad=16)
    fs.save(fig, "fig_keyword_network")


# ==========================================================================
# 5. Bradford dispersion
# ==========================================================================
def fig_bradford() -> None:
    rows = load_pool()
    c = collections.Counter(r["SO"].strip() for r in rows if r["SO"].strip())
    counts = np.array([v for _, v in c.most_common()])
    cum = np.cumsum(counts) / counts.sum() * 100
    x = np.arange(1, len(counts) + 1)

    zone = np.searchsorted(cum, [100 / 3, 200 / 3]) + 1

    fig, ax = fs.figure(height=3.0)
    fs.grid(ax)
    ax.plot(x, cum, color=fs.PRIMARY, lw=1.8, zorder=3)
    ax.fill_between(x, 0, cum, color=fs.PRIMARY, alpha=0.07, zorder=2)
    for zx, lab in zip(zone, ["core zone", "second zone"]):
        ax.axvline(zx, color=fs.NEUTRAL, lw=0.9, ls=(0, (3, 3)), zorder=2)
        ax.annotate(f"{lab}\n{zx} venues", xy=(zx, 8), xytext=(zx + len(counts) * 0.02, 8),
                    fontsize=7.5, color=fs.INK_MUTED, va="bottom", ha="left")
    ax.set_xscale("log")
    ax.set_xlim(1, len(counts))
    ax.set_ylim(0, 102)
    ax.set_xlabel(f"Venues, ranked by output (log scale; {len(counts):,} distinct venues)")
    ax.set_ylabel("Cumulative share of records (%)")
    fs.save(fig, "fig_bradford")


# ==========================================================================
# 6. Corpus profile -- small multiples
# ==========================================================================
def _tier(v: str) -> str:
    v = v.lower()
    if any(x in v for x in ("preprint", "arxiv", "zenodo", "preprints.org")):
        return "Preprint"
    # "Workshop and Conference" is a conference name (e.g. IEEE CCWC), not a
    # workshop track -- match the track, not the word.
    if "workshop and conference" in v:
        return "Conference"
    if any(x in v for x in ("workshop", "companion", "doctoral")):
        return "Workshop"
    if any(x in v for x in ("journal", "ieee trans", "transactions", "elsevier",
                            "springer", "neural networks", "machine learning (")):
        return "Journal"
    return "Conference"


def fig_corpus_profile() -> None:
    corpus = load_corpus()
    n = len(corpus)
    panels = [
        ("Publication year", collections.Counter(c["year"] for c in corpus), True),
        ("Publication status", collections.Counter(_tier(c["venue"]) for c in corpus), False),
        ("Stratum", collections.Counter("Primary" if c["cat"] == "P" else "Secondary"
                                        for c in corpus), False),
        ("Evidence appraisal", collections.Counter(f"Level {c[chr(39)+chr(39)]}" if False else ("Level "+c["score"]) for c in corpus
                                                   if c["score"].isdigit()), True),
    ]
    # Panels hold different numbers of categories. Pad every panel to the same
    # number of slots so bar thickness is identical across the four -- otherwise
    # the two-category panel reads as heavier than the six-category one.
    slots = max(len(c) for _, c, _ in panels)

    fig, axes = plt.subplots(1, 4, figsize=(fs.LINEWIDTH_IN, 2.6))
    for ax, (title, counter, ordered) in zip(axes, panels):
        keys = sorted(counter) if ordered else [k for k, _ in counter.most_common()]
        vals = [counter[k] for k in keys]
        ax.barh(range(len(keys))[::-1], vals, height=0.62, color=fs.PRIMARY, zorder=3)
        ax.set_ylim(-0.7, slots - 0.3)
        ax.set_yticks(range(len(keys))[::-1]); ax.set_yticklabels(keys, fontsize=8)
        ax.set_xlim(0, max(vals) * 1.34)
        for i, v in zip(range(len(keys))[::-1], vals):
            ax.text(v + max(vals) * 0.05, i, f"{v}", va="center", ha="left",
                    color=fs.INK_2, size=7.5)
        ax.set_title(title, fontsize=8.5, color=fs.INK, pad=5)
        ax.tick_params(axis="y", length=0)
        ax.tick_params(axis="x", labelsize=7)
        ax.grid(axis="x", zorder=0); ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
    fig.suptitle(f"The reviewed corpus (n = {n})", fontsize=9.5, color=fs.INK, y=1.04)
    fig.tight_layout(w_pad=1.8)
    fs.save(fig, "fig_corpus_profile")


# ==========================================================================
# 7. Lineage evolution -- retrieved literature and reviewed systems
# ==========================================================================
TAXONOMY = "Data/synthesis/_taxonomy_coded.csv"


def fig_lineage_evolution() -> None:
    rows = load_pool()
    hits = _anchor_hits(rows)
    rec = hits["recommendation-task"]
    lm, rl = collections.Counter(), collections.Counter()
    for i in rec:
        y = rows[i]["PY"].strip()
        if i in hits["language-model"]:
            lm[y] += 1
        elif i in hits["reinforcement-learn"] or i in hits["multi-agent/MAS"]:
            rl[y] += 1
    years = sorted(set(lm) | set(rl))

    with open(TAXONOMY) as fh:
        tax = [r for r in csv.DictReader(fh) if r["classified"] == "True"]
    with open(LANDSCAPE) as fh:
        pub_year = {r["n"]: r["year"] for r in csv.DictReader(fh)}
    sys_lm = collections.Counter(pub_year[r["n"]] for r in tax if r["llm"] == "True")
    sys_rl = collections.Counter(pub_year[r["n"]] for r in tax if r["llm"] != "True")

    fig, (a, b) = plt.subplots(1, 2, figsize=(fs.LINEWIDTH_IN, 2.8),
                               gridspec_kw={"width_ratios": [1.35, 1]})
    x = np.arange(len(years))
    for ax in (a, b):
        fs.grid(ax)
        ax.set_xticks(x, years)
        ax.tick_params(axis="x", length=0)

    # (a) recommendation-task records, by vocabulary. The partial final year is dashed.
    for vals, col, lab in (([lm[y] for y in years], fs.SERIES[0], "language-model vocabulary"),
                           ([rl[y] for y in years], fs.SERIES[1], "RL / multi-agent, no language model")):
        a.plot(x[:-1], vals[:-1], color=col, lw=1.8, marker="o", ms=3.5, zorder=3, label=lab)
        a.plot(x[-2:], vals[-2:], color=col, lw=1.4, ls=(0, (3, 2)), zorder=3)
        a.plot(x[-1], vals[-1], color=col, marker="o", ms=3.5, mfc=fs.SURFACE, zorder=4)
    a.set_ylabel("Records on the recommendation task")
    a.set_title("(a) Screened records", fontsize=8.5, color=fs.INK_2, loc="left")
    a.legend(loc="upper left", fontsize=7.2, frameon=False)

    # (b) classified systems, by lineage
    v_lm = np.array([sys_lm[y] for y in years])
    v_rl = np.array([sys_rl[y] for y in years])
    b.bar(x, v_rl, width=0.62, color=fs.SERIES[1], zorder=3, label="no language model")
    b.bar(x, v_lm, width=0.62, bottom=v_rl, color=fs.SERIES[0], zorder=3, label="language model")
    b.set_ylabel("Classified systems")
    b.set_title("(b) Reviewed systems", fontsize=8.5, color=fs.INK_2, loc="left")
    b.legend(loc="upper left", fontsize=7.2, frameon=False)
    b.set_ylim(0, max(v_lm + v_rl) * 1.2)

    fig.tight_layout(w_pad=2.0)
    fs.save(fig, "fig_lineage_evolution")


# ==========================================================================
# 8. Publishers -- screened pool against included reports
# ==========================================================================
LANDSCAPE = "Data/synthesis/landscape.csv"
PUBLISHER_PREFIX = {    # finer than make_source_flow.py: names the AI venues
    "10.1109": "IEEE", "10.1145": "ACM", "10.1007": "Springer Nature",
    "10.1038": "Springer Nature", "10.1016": "Elsevier", "10.18653": "ACL Anthology",
    "10.1609": "AAAI", "10.48550": "arXiv preprint",
}
PUBLISHER_ORDER = ["ACM", "arXiv preprint", "IEEE", "ACL Anthology", "AAAI",
                   "Springer Nature", "Elsevier", "Other publishers"]


def _publisher(doi: str, venue: str) -> str:
    doi = (doi or "").strip().lower()
    if doi in ("", "na", "nan", "none stated"):
        v = (venue or "").lower()
        if "arxiv" in v:
            return "arXiv preprint"
        if "ieee" in v:
            return "IEEE"
        if "acm" in v:
            return "ACM"
        return "Other publishers"
    return PUBLISHER_PREFIX.get(doi.split("/")[0], "Other publishers")


def fig_publishers() -> None:
    rows = load_pool()
    pool = collections.Counter(_publisher(r["DI"], r["SO"]) for r in rows)
    with open(LANDSCAPE) as fh:
        inc = collections.Counter(_publisher(r["doi"], r["venue"]) for r in csv.DictReader(fh)
                                  if r["category"] in ("P", "S"))
    n_pool, n_inc = sum(pool.values()), sum(inc.values())
    labels = PUBLISHER_ORDER[::-1]
    p = np.array([100 * pool[k] / n_pool for k in labels])
    q = np.array([100 * inc[k] / n_inc for k in labels])

    fig, ax = fs.figure(height=3.3)
    fs.grid(ax, axis="x")
    y = np.arange(len(labels))
    h = 0.38
    ax.barh(y + h / 2, q, height=h, color=fs.PRIMARY, zorder=3, label=f"Included reports (n = {n_inc})")
    ax.barh(y - h / 2, p, height=h, color=fs.RAMP[1], zorder=3, label=f"Screened records (n = {screened.prisma_count():,})")
    # whole percent: a finer label could depend on the record or two by which the
    # screened-records file and the PRISMA count may differ (screened.share_label)
    for yy, v in zip(y, q):
        ax.text(v + 0.5, yy + h / 2, f"{v:.0f}", va="center", size=7.2, color=fs.INK_2)
    for yy, v, k in zip(y, p, labels):
        ax.text(v + 0.5, yy - h / 2, screened.share_label(pool[k], n_pool),
                va="center", size=7.2, color=fs.INK_MUTED)
    ax.set_yticks(y, labels)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, max(p.max(), q.max()) * 1.15)
    ax.set_xlabel("Share of records (%)")
    # centre right: the long bars (ACM, IEEE, other publishers) sit at the top and bottom
    ax.legend(loc="center right", fontsize=7.5, frameon=False)
    fs.save(fig, "fig_publishers")
    for k in PUBLISHER_ORDER:
        print(f"    {k:16} pool {pool[k]:4} ({100*pool[k]/n_pool:4.1f}%)   included {inc[k]:3} ({100*inc[k]/n_inc:4.1f}%)")


# ==========================================================================
FIGURES = {
    "annual":   fig_annual_production,
    "sources":  fig_source_contribution,
    "lift":     fig_tradition_lift,
    "network":  fig_keyword_network,
    "bradford": fig_bradford,
    "corpus":   fig_corpus_profile,
    "lineage":  fig_lineage_evolution,
    "publishers": fig_publishers,
}

if __name__ == "__main__":
    if not pathlib.Path(POOL).exists():
        sys.exit(f"Run from the repository root: {POOL} not found.")
    fs.apply()
    wanted = sys.argv[1:] or list(FIGURES)
    unknown = [w for w in wanted if w not in FIGURES]
    if unknown:
        sys.exit(f"Unknown figure(s): {unknown}. Choose from {list(FIGURES)}")
    print(f"Generating {len(wanted)} figure(s) into figures/\n")
    for w in wanted:
        FIGURES[w]()
    print("\nDone.")
