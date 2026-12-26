"""Render the 'CATS Smart-Campus Monitor' dashboard cells to a PNG in the
report's shared style (figstyle.py). Each cell runs exactly the Flux query
stored in the InfluxDB dashboard (make_dashboard.CELLS)."""
import os
from datetime import datetime

import matplotlib.dates as mdates

import figstyle as S
from common import flux, parse_csv
from figstyle import AMBER, BLUE, BLUE_XL, INK, MUTED, TEAL, VERM, plt
from make_dashboard import CELLS

S.apply()
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "figures", "dashboard_rendered.png")
SERIES = [BLUE, TEAL, AMBER, VERM]


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def main():
    fig = plt.figure(figsize=(7.0, 4.9))
    gs = fig.add_gridspec(5, 4, height_ratios=[1.6, 2, 2, 2, 2], hspace=0.95, wspace=0.3)
    fig.text(0.01, 0.995, "CATS Smart-Campus Monitor", fontsize=11, fontweight="bold",
             va="top")
    fig.text(0.99, 0.995, "InfluxDB 2.7.11  ·  2026-01-01 00:00–24:00", fontsize=7,
             color=MUTED, va="top", ha="right")
    stats, series = CELLS[:4], CELLS[4:]
    for i, (name, *_r, props) in enumerate(stats):
        ax = fig.add_subplot(gs[0, i])
        rows = parse_csv(flux(props["queries"][0]["text"])[1])
        val = float(rows[0]["_value"]) if rows else float("nan")
        txt = f"{val:,.{props['decimalPlaces']['digits']}f}{props['suffix']}"
        ax.set_facecolor(BLUE_XL)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.text(0.06, 0.86, name, transform=ax.transAxes, fontsize=6.3, color=MUTED, va="top")
        ax.text(0.5, 0.3, txt, transform=ax.transAxes, fontsize=10, color=BLUE,
                fontweight="bold", ha="center", va="center")
    pos = [(slice(1, 3), slice(0, 2)), (slice(1, 3), slice(2, 4)),
           (slice(3, 5), slice(0, 2)), (slice(3, 5), slice(2, 4))]
    for (name, *_r, props), (r, c), letter in zip(series, pos, "abcd"):
        ax = fig.add_subplot(gs[r, c])
        rows = parse_csv(flux(props["queries"][0]["text"])[1])
        groups = {}
        for row in rows:
            key = row.get("building") or row.get("device") or "total"
            groups.setdefault(key, []).append((ts(row["_time"]), float(row["_value"])))
        for j, (g, pts) in enumerate(sorted(groups.items())):
            pts.sort()
            ax.plot([p[0] for p in pts], [p[1] for p in pts], lw=1.0 if len(groups) > 1 else 0.7,
                    color=SERIES[j % 4], label=g)
        ax.axvspan(datetime.fromisoformat("2026-01-01T08:00:00+00:00"),
                   datetime.fromisoformat("2026-01-01T18:00:00+00:00"),
                   color=S.AMBER_L, lw=0, zorder=0)
        S.ptitle(ax, letter, name, 7)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        ax.xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 6, 12, 18]))
        ax.set_ylabel(props["axes"]["y"]["label"])
        ax.margins(y=0.12)
        if len(groups) > 1:
            ax.legend(loc="center", ncol=4, fontsize=6, handlelength=1.2)
    fig.savefig(OUT)
    print("written", OUT)


if __name__ == "__main__":
    main()
