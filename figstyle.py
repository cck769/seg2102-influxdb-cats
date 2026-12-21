"""One visual style for every figure and diagram in the report.

Semantic colours (identical meaning in every chart and diagram):
  CATS / InfluxDB (proposed) .... BLUE
  SQLite (relational baseline) .. VERMILION
  TSM-Bench-style baseline ...... TEAL
  High-cardinality schema ....... GREY
  Highlight / occupancy / default AMBER
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

BLUE, BLUE_L, BLUE_XL = "#1F4E89", "#6C98C9", "#E6EEF8"
VERM, VERM_L = "#C8553D", "#FBE9E4"
TEAL, TEAL_L = "#2A9D8F", "#E3F4F1"
GREY, GREY_L = "#7F7F7F", "#F0F0F0"
AMBER, AMBER_L = "#E9A23B", "#FDF3E1"
INK, MUTED, RULE = "#222222", "#5A5A5A", "#E3E3E3"

METHOD = {  # colour, marker, label
    "cats": (BLUE, "o", "CATS (InfluxDB)"),
    "influx": (BLUE, "o", "InfluxDB"),
    "sqlite": (VERM, "s", "SQLite"),
    "tsm": (TEAL, "^", "TSM-Bench-style"),
    "naive": (GREY, "D", "High-cardinality"),
}

W1 = 3.4          # single IEEE column (inches)
H1 = 2.15         # single-panel height
H2 = 2.35         # multi-panel height

BLUES = LinearSegmentedColormap.from_list("cats_blues", ["#FFFFFF", BLUE_XL, BLUE_L, BLUE])


def apply():
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "font.size": 7.5, "axes.titlesize": 7.5, "axes.labelsize": 7.5,
        "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5,
        "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
        "ytick.color": MUTED, "text.color": INK, "axes.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": RULE,
        "grid.linewidth": 0.5, "axes.axisbelow": True,
        "legend.frameon": False, "legend.handlelength": 1.8,
        "lines.linewidth": 1.3, "lines.markersize": 3.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
    })


def panel(ax, letter, x=-0.02, y=1.06):
    ax.text(x, y, f"({letter})", transform=ax.transAxes, fontsize=7.5,
            fontweight="bold", ha="left", va="bottom")


def ptitle(ax, letter, text, size=6.8):
    """Panel title with its letter, used identically in every multi-panel figure."""
    ax.set_title(f"({letter}) {text}", loc="left", fontsize=size, pad=4)


def line(ax, x, y, key, label=None, lo=None, hi=None, ls="-", **kw):
    c, m, lab = METHOD[key]
    ax.plot(x, y, ls, color=c, marker=m, markeredgecolor="white",
            markeredgewidth=0.5, label=label or lab, zorder=3, **kw)
    if lo is not None:
        ax.fill_between(x, lo, hi, color=c, alpha=0.15, lw=0, zorder=2)


def bar_labels(ax, bars, fmt="{:.0f}", inside=False, size=5.8, color=INK):
    for b in bars:
        h = b.get_height()
        if h != h:      # NaN
            continue
        y = b.get_y() + (h / 2 if inside else h)
        ax.annotate(fmt.format(h), (b.get_x() + b.get_width() / 2, y),
                    xytext=(0, 0 if inside else 1.5), textcoords="offset points",
                    ha="center", va="center" if inside else "bottom",
                    fontsize=size, color=color)
