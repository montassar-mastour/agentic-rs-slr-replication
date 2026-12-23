"""Shared figure style for the bibliometric figures in Section 3.

One place for palette, typography and geometry, so every figure in the
manuscript reads as one system. Import this before plotting:

    import figstyle as fs
    fs.apply()
    fig, ax = fs.figure(height=3.0)
    ...
    fs.save(fig, "annual_production")

DESIGN DECISIONS, and why
-------------------------
Palette      Teal / amber / green (palette B, chosen Dec 2026), shared with the
             TikZ figures in figures/src/: teal = language-model lineage and the
             single-series hue, amber = reinforcement-learning lineage, green =
             third series. Do not add a fourth categorical hue.

Single hue   Most figures here plot ONE series. A single series gets one hue
             and no legend; the caption names it. Legends appear only where
             two or more series share an axis.

Diverging    Used only for the lift figure, where the data has a genuine
             neutral point (lift = 1, independence). Teal above, amber below,
             grey reference line. Never used for magnitude.

Type         Latin Modern Roman, the manuscript's body font (lmodern), so figure
             text matches the surrounding paragraphs. Falls back to Nimbus Roman
             on machines without the TeX fonts.

Output       PDF (vector) for LaTeX, plus PNG at 300 dpi for slides.
             Sized to \\linewidth of an a4paper article with 1in margins,
             so \\includegraphics[width=\\linewidth] needs no scaling.
"""
from __future__ import annotations
import pathlib
import matplotlib as mpl
import matplotlib.pyplot as plt

# --------------------------------------------------------------------------
# Palette -- roles, not raw hex, at every call site
# --------------------------------------------------------------------------
SURFACE   = "#FCFCFB"
INK       = "#0B0B0B"   # primary text
INK_2     = "#52514E"   # secondary text: axis labels, annotations
INK_MUTED = "#8A8985"   # tertiary: grid, spines, footnotes

PRIMARY   = "#0F7C7E"   # the single-series hue
SERIES    = ["#0F7C7E", "#D98E1E", "#3F8F3A"]   # categorical, fixed order

DIVERGE_HI = "#0F7C7E"  # above the neutral point
DIVERGE_LO = "#D98E1E"  # below it
NEUTRAL    = "#C9C8C4"  # the neutral point itself

# Sequential ramp, light -> dark, one hue. For ordered magnitude only.
RAMP = ["#DDF0EF", "#B4DEDC", "#86C8C6", "#55AFAE", "#2A9596", "#0F7C7E", "#0B4F51"]

# Geometry: \linewidth for a4paper + margin=1in
LINEWIDTH_IN = 6.27

FIGDIR = pathlib.Path("figures")


LM_DIR = pathlib.Path("/usr/share/texmf/fonts/opentype/public/lm")
LM_FILES = ["lmroman10-regular.otf", "lmroman10-bold.otf", "lmroman10-italic.otf",
            "lmroman10-bolditalic.otf"]


def _register_latin_modern() -> None:
    """Make Latin Modern Roman, the manuscript's body font (lmodern), available."""
    from matplotlib import font_manager
    for name in LM_FILES:
        if (LM_DIR / name).exists():
            font_manager.fontManager.addfont(str(LM_DIR / name))


def apply() -> None:
    """Install the shared rcParams. Call once, before creating any figure."""
    _register_latin_modern()
    mpl.rcParams.update({
        # -- type ------------------------------------------------------
        "font.family": "serif",
        "font.serif": ["Latin Modern Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"],
        "mathtext.fontset": "cm",
        "pdf.fonttype": 42,      # embed as OpenType, not Type 3 (journal PDF checks)
        "font.size": 9,
        "axes.titlesize": 9.5,
        "axes.labelsize": 9,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.5,
        # -- ink -------------------------------------------------------
        "text.color": INK,
        "axes.labelcolor": INK_2,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        # -- recessive chrome -----------------------------------------
        "axes.edgecolor": INK_MUTED,
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "grid.color": "#E6E5E2",
        "grid.linewidth": 0.6,
        # -- surfaces --------------------------------------------------
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
        # -- marks -----------------------------------------------------
        "lines.linewidth": 1.6,
        "lines.markersize": 5,
        "patch.linewidth": 0,
        "legend.frameon": False,
        "figure.dpi": 120,
    })


def figure(height: float = 3.2, width: float = LINEWIDTH_IN):
    """A single-axes figure at manuscript width."""
    fig, ax = plt.subplots(figsize=(width, height))
    return fig, ax


def grid(ax, axis: str = "y") -> None:
    """Recessive grid, behind the marks, on one axis only."""
    ax.grid(axis=axis, zorder=0)
    ax.set_axisbelow(True)


def label_bars(ax, bars, values, fmt="{:,.0f}", pad=0.01, horizontal=False,
               color=INK_2, size=8) -> None:
    """Direct-label every bar. Used where the value matters more than the axis."""
    span = (ax.get_xlim()[1] if horizontal else ax.get_ylim()[1])
    for b, v in zip(bars, values):
        if horizontal:
            ax.text(b.get_width() + span * pad, b.get_y() + b.get_height() / 2,
                    fmt.format(v), va="center", ha="left", color=color, size=size)
        else:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + span * pad,
                    fmt.format(v), ha="center", va="bottom", color=color, size=size)


def note(ax, text: str) -> None:
    """A footnote under the axes, for protocol caveats the caption cannot hold."""
    ax.annotate(text, xy=(0, -0.20), xycoords="axes fraction",
                fontsize=7.5, color=INK_MUTED, va="top", ha="left")


def save(fig, stem: str, png: bool = True) -> None:
    """Write vector PDF for LaTeX and, optionally, 300 dpi PNG for slides."""
    FIGDIR.mkdir(exist_ok=True)
    # no creation date: an unchanged figure rebuilds to identical bytes
    fig.savefig(FIGDIR / f"{stem}.pdf", metadata={"CreationDate": None})
    if png:
        fig.savefig(FIGDIR / f"{stem}.png", dpi=300, metadata={"Software": None})
    plt.close(fig)
    print(f"  wrote figures/{stem}.pdf" + ("  + .png" if png else ""))
