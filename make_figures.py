"""Draw every figure in the report from results/*.json with one shared style
(figstyle.py). Diagrams and charts use the same palette and typography."""
import json
import os
import statistics as st

import numpy as np
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon

import figstyle as S
from figstyle import (AMBER, AMBER_L, BLUE, BLUE_L, BLUE_XL, GREY, GREY_L, H1, H2,
                      INK, MUTED, TEAL, TEAL_L, VERM, VERM_L, W1, plt)

S.apply()
HERE = os.path.dirname(os.path.abspath(__file__))
R_DIR = os.path.join(HERE, "results")
F = os.path.join(HERE, "figures")
os.makedirs(F, exist_ok=True)
md = st.median


def load(n):
    with open(os.path.join(R_DIR, n)) as fh:
        return json.load(fh)


def save(fig, name):
    fig.savefig(os.path.join(F, name))
    plt.close(fig)


def linfit(x, y):
    A = np.vstack([np.ones(len(x)), np.asarray(x, float)]).T
    (a, b), *_ = np.linalg.lstsq(A, np.asarray(y, float), rcond=None)
    return a, b


# =================================================================== diagrams
def rbox(ax, x, y, w, h, title, sub=None, fc=BLUE_XL, ec=BLUE, tsize=6.6, lw=0.9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.018",
                                fc=fc, ec=ec, lw=lw, zorder=2))
    if sub:
        ax.text(x + w / 2, y + h * 0.63, title, ha="center", va="center",
                fontsize=tsize, fontweight="bold", color=INK, zorder=3)
        ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center",
                fontsize=tsize - 0.9, color=MUTED, zorder=3)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=tsize, color=INK, zorder=3)


def arrow(ax, a, b, color=MUTED, ls="-", lw=0.9, rad=0.0, label=None, lpos=0.5,
          loff=(0, 0.018), lsize=5.4):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7,
                                 color=color, lw=lw, ls=ls, zorder=1,
                                 connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=0, shrinkB=0))
    if label:
        x = a[0] + (b[0] - a[0]) * lpos + loff[0]
        y = a[1] + (b[1] - a[1]) * lpos + loff[1]
        ax.text(x, y, label, ha="center", va="bottom", fontsize=lsize, color=MUTED,
                style="italic", zorder=4)


def badge(ax, x, y, text, fc=AMBER, r=0.024, size=5.2, tc="white"):
    wi, hi = ax.figure.get_size_inches()       # keep the badge a true circle
    ax.add_patch(Ellipse((x, y), 2 * r * hi / wi, 2 * r, fc=fc, ec="white", lw=0.6,
                         zorder=5))
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=tc,
            fontweight="bold", zorder=6)


def fig_methodology():
    fig = plt.figure(figsize=(W1, 4.7))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    steps = [
        ("Define research questions", "RQ1–RQ4 with measurable objectives O1–O4"),
        ("Review the literature", "23 studies; base paper TSM-Bench; gaps G1–G3"),
        ("Design CATS and baselines", "4 rules, Algorithms 1–2; SQLite, TSM-Bench-style, high-card."),
        ("Generate the workload", "200 devices, 4 fields, 10 s, seed 2102"),
        ("Correctness checks pass?", None),
        ("Run experiments E1–E15", "volume, queries, clients, selectivity, cardinality"),
        ("Ablation, sensitivity, statistics", "E10, E13 ablation; E12 sweeps; E11 Holm-corrected tests"),
        ("Model, compare, conclude", "fit analytical model; compare with literature"),
    ]
    phases = [("Plan", 0, 1, AMBER), ("Design", 2, 3, BLUE), ("Experiment", 4, 6, TEAL),
              ("Analyse", 7, 7, GREY)]
    top, step_h, gap = 0.975, 0.092, 0.029
    ys = [top - i * (step_h + gap) - step_h for i in range(len(steps))]
    x0, w = 0.17, 0.73
    for name, a, b, c in phases:
        y_lo, y_hi = ys[b], ys[a] + step_h
        ax.add_patch(FancyBboxPatch((0.02, y_lo), 0.075, y_hi - y_lo,
                                    boxstyle="round,pad=0.004,rounding_size=0.012",
                                    fc=c, ec="none", alpha=0.9, zorder=1))
        ax.text(0.0575, (y_lo + y_hi) / 2, name, rotation=90, ha="center", va="center",
                fontsize=6.4, color="white", fontweight="bold")
    for i, ((title, sub), y) in enumerate(zip(steps, ys)):
        cx = x0 + w / 2
        if sub is None:     # decision diamond
            dy = step_h / 2
            ax.add_patch(Polygon([(cx - 0.2, y + dy), (cx, y + step_h + 0.008),
                                  (cx + 0.2, y + dy), (cx, y - 0.008)],
                                 closed=True, fc=AMBER_L, ec=AMBER, lw=0.9, zorder=2))
            ax.text(cx, y + dy, title, ha="center", va="center", fontsize=6.3,
                    fontweight="bold")
            ax.annotate("", xy=(x0 + w - 0.005, ys[3] + step_h / 2),
                        xytext=(cx + 0.2, y + dy),
                        arrowprops=dict(arrowstyle="-|>", color=AMBER, lw=0.9, ls="--",
                                        connectionstyle="angle,angleA=0,angleB=90,rad=0",
                                        mutation_scale=7))
            ax.text(cx + 0.27, y + dy + 0.012, "no: fix and\nre-run", fontsize=5.3,
                    color=AMBER, ha="center", va="bottom", style="italic")
            ax.text(cx + 0.025, y - 0.017, "yes", fontsize=5.3, color=MUTED,
                    style="italic", va="center")
        else:
            rbox(ax, x0, y, w, step_h, title, sub)
        badge(ax, x0 + 0.002, y + step_h - 0.004, str(i + 1), fc=BLUE, r=0.021, size=5.6)
        if i < len(steps) - 1:
            yb = y - (0.008 if sub is None else 0)
            arrow(ax, (cx, yb), (cx, ys[i + 1] + step_h + (0.008 if steps[i + 1][1] is None else 0)))
    save(fig, "fig1_methodology.png")


def fig_architecture():
    fig = plt.figure(figsize=(W1, 2.75))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    lanes = [("Edge", 0.01, 0.225, AMBER_L), ("InfluxDB 2.7 server", 0.25, 0.50, BLUE_XL),
             ("Consumers", 0.765, 0.225, TEAL_L)]
    for name, x, w, c in lanes:
        ax.add_patch(FancyBboxPatch((x, 0.17), w, 0.79,
                                    boxstyle="round,pad=0.004,rounding_size=0.02",
                                    fc=c, ec="none", zorder=0))
        ax.text(x + w / 2, 0.915, name, ha="center", va="center", fontsize=6.6,
                fontweight="bold", color=MUTED)
    top, bot, h = 0.60, 0.24, 0.20
    # edge
    rbox(ax, 0.03, top, 0.185, h, "Sensors", "200 devices\n4 fields", "white", AMBER)
    rbox(ax, 0.03, bot, 0.185, h, "Gateway", "batches\nreadings", "white", AMBER)
    arrow(ax, (0.1225, top), (0.1225, bot + h), label="every 10 s", lpos=0.5,
          loff=(0.0, -0.01))
    # server: bucket iot (bottom-left) -> task (top-left) -> iot_1m (top-right)
    rbox(ax, 0.275, bot, 0.205, h, "Bucket iot", "raw, 7 d", "white", BLUE)
    rbox(ax, 0.275, top, 0.205, h, "Rollup task", "hourly, 1-min mean", "white", BLUE)
    rbox(ax, 0.515, top, 0.205, h, "Bucket iot_1m", "1-min, 365 d", "white", BLUE)
    arrow(ax, (0.215, bot + h / 2), (0.275, bot + h / 2))
    arrow(ax, (0.3775, bot + h), (0.3775, top))
    arrow(ax, (0.48, top + h / 2), (0.515, top + h / 2))
    ax.text(0.6175, bot + h - 0.005, "storage engine:\nWAL \u2192 TSM files,\nTSI series index",
            ha="center", va="top", fontsize=5.3, color=MUTED, style="italic")
    # consumers
    rbox(ax, 0.78, top, 0.195, h, "Dashboard", "fleet panels", "white", TEAL)
    rbox(ax, 0.78, bot, 0.195, h, "Drill-down", "one series", "white", TEAL)
    arrow(ax, (0.72, top + h / 2), (0.78, top + h / 2), label="Flux", lpos=0.5,
          loff=(0, 0.012), lsize=5.0)
    arrow(ax, (0.48, bot + 0.035), (0.78, bot + 0.035), color=BLUE_L, ls="--",
          label="Flux (raw)", lpos=0.5, loff=(0, 0.008), lsize=5.0)
    # rule badges
    badge(ax, 0.205, bot + h - 0.01, "R1")
    badge(ax, 0.245, bot + h / 2 - 0.045, "R2")
    badge(ax, 0.47, top + h - 0.01, "R3")
    badge(ax, 0.04, bot + h - 0.01, "R4", fc=VERM)
    badge(ax, 0.79, top + h - 0.01, "R4", fc=VERM)
    badge(ax, 0.79, bot + h - 0.01, "R4", fc=VERM)
    # legend strip
    items = [("R1", AMBER, "bounded tags"), ("R2", AMBER, "batch 5,000, s precision"),
             ("R3", AMBER, "rollup tier"), ("R4", VERM, "scoped W / R tokens")]
    xs = [0.02, 0.235, 0.545, 0.735]
    for (t, c, lab), x in zip(items, xs):
        badge(ax, x + 0.02, 0.075, t, fc=c, r=0.022, size=4.8)
        ax.text(x + 0.05, 0.075, lab, va="center", fontsize=5.5, color=INK)
    save(fig, "fig2_architecture.png")


# ===================================================================== charts
def fig_ingest(e1):
    x = np.array([r["points"] / 1e6 for r in e1])
    fig, ax = plt.subplots(figsize=(W1, H1))
    for key, k in (("influx_pts_per_s", "cats"), ("sqlite_pts_per_s", "sqlite")):
        med = np.array([md(r[key]) for r in e1]) / 1e3
        lo = np.array([min(r[key]) for r in e1]) / 1e3
        hi = np.array([max(r[key]) for r in e1]) / 1e3
        S.line(ax, x, med, k, lo=lo, hi=hi)
    big = e1[-1]
    r = md(big["influx_pts_per_s"]) / md(big["sqlite_pts_per_s"])
    ax.annotate(f"{r:.1f}×", xy=(x[-1], md(big["sqlite_pts_per_s"]) / 1e3),
                xytext=(x[-1], md(big["influx_pts_per_s"]) / 1e3),
                ha="center", va="bottom", fontsize=6.5, color=BLUE, fontweight="bold",
                arrowprops=dict(arrowstyle="<->", color=MUTED, lw=0.6))
    ax.set_xlabel("Points ingested (millions)")
    ax.set_ylabel("Throughput (k points/s)")
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.13))
    save(fig, "fig3_ingest.png")


def fig_storage(e1, sd):
    labels = [f"{r['points'] / 1e6:.2f}M" for r in e1]
    x = np.arange(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(W1, H1))
    b1 = ax.bar(x - w / 2, [r["sqlite_mb"] for r in e1], w, color=VERM, label="SQLite file")
    tsm = np.array([s["tsm_mb"] + s["index_mb"] for s in sd["e1"]])
    ser = np.array([s["series_mb"] for s in sd["e1"]])
    b2 = ax.bar(x + w / 2, tsm, w, color=BLUE, label="InfluxDB data + index")
    ax.bar(x + w / 2, ser, w, bottom=tsm, color=BLUE_XL, edgecolor=BLUE_L, lw=0.5,
           hatch="////", label="InfluxDB fixed series file")
    S.bar_labels(ax, b1)
    for xi, t, s_ in zip(x, tsm, ser):
        ax.text(xi + w / 2, t + s_ + 1.5, f"{t:.0f}", ha="center", va="bottom",
                fontsize=5.8, color=BLUE)
    ax.set_xticks(x, labels)
    ax.set_xlabel("Dataset size (points)")
    ax.set_ylabel("On-disk size (MB)")
    ax.legend(loc="upper left", fontsize=6)
    save(fig, "fig4_storage.png")


def fig_queries(e2):
    names = list(e2)
    short = [n.split(" ")[0] for n in names]
    x = np.arange(len(names))
    w = 0.36
    fig, ax = plt.subplots(figsize=(W1, H1))
    sq = [e2[n]["sqlite"]["median_ms"] for n in names]
    inf = [e2[n]["influx"]["median_ms"] for n in names]
    ax.bar(x - w / 2, sq, w, color=VERM, label="SQLite")
    ax.bar(x + w / 2, inf, w, color=BLUE, label="InfluxDB (CATS)")
    ax.set_yscale("log")
    ax.set_ylim(0.01, max(sq + inf) * 12)
    for xi, a, b in zip(x, sq, inf):
        fast = "InfluxDB" if b < a else "SQLite"
        r = a / b if b < a else b / a
        ax.text(xi, max(a, b) * 1.8, f"{r:,.0f}×" if r >= 10 else f"{r:.1f}×",
                ha="center", fontsize=5.8, color=BLUE if fast == "InfluxDB" else VERM,
                fontweight="bold")
    ax.set_xticks(x, short)
    ax.set_ylabel("Median latency (ms, log)")
    ax.legend(loc="upper left", ncol=2)
    save(fig, "fig5_queries.png")


def fig_concurrency(e7):
    fig, ax = plt.subplots(figsize=(W1, H1))
    for sysname, k in (("influx", "cats"), ("sqlite", "sqlite")):
        ws = sorted(e7[sysname], key=int)
        x = np.array([int(w) for w in ws])
        med = np.array([md(e7[sysname][w]["pts_per_s"]) for w in ws]) / 1e3
        lo = np.array([min(e7[sysname][w]["pts_per_s"]) for w in ws]) / 1e3
        hi = np.array([max(e7[sysname][w]["pts_per_s"]) for w in ws]) / 1e3
        S.line(ax, x, med, k, lo=lo, hi=hi)
        if sysname == "influx":
            for xi, yi, w in zip(x, med, ws):
                cpu = md(e7["influx"][w]["cpu_pct"])
                ax.annotate(f"CPU {cpu:.0f}%", (xi, yi), xytext=(0, 5),
                            textcoords="offset points", ha="center", fontsize=5.4,
                            color=MUTED)
    ax.set_xscale("log", base=2)
    ax.set_xticks([1, 2, 4, 8], ["1", "2", "4", "8"])
    ax.set_xlabel("Concurrent writer clients")
    ax.set_ylabel("Throughput (k points/s)")
    ax.set_ylim(0, None)
    ax.legend(loc="upper left")
    save(fig, "fig6_concurrency.png")


def fig_selectivity(e9):
    fig, axs = plt.subplots(1, 3, figsize=(W1, H2 - 0.2), sharey=True)
    for ax, h, letter in zip(axs, (1, 6, 24), "abc"):
        rs = [r for r in e9 if r["hours"] == h]
        x = [r["devices"] for r in rs]
        S.line(ax, x, [r["sqlite"]["median_ms"] for r in rs], "sqlite")
        S.line(ax, x, [r["influx"]["median_ms"] for r in rs], "cats", label="InfluxDB")
        ax.set_xscale("log")
        ax.set_yscale("log")
        S.ptitle(ax, letter, f"{h} h range")
        ax.set_xticks([1, 10, 50, 200], ["1", "10", "50", "200"])
        ax.set_xlabel("Devices")
    axs[0].set_ylabel("Median latency (ms)")
    axs[0].legend(loc="upper left", fontsize=5.8)
    fig.tight_layout(w_pad=0.6)
    save(fig, "fig7_selectivity.png")


def fig_dataset(e14):
    fig, axs = plt.subplots(2, 2, figsize=(W1, H2 + 0.25), sharex=True)
    h = np.arange(24)
    for ax, (key, lab), letter in zip(axs.flat, (("temp", "Temperature (°C)"),
                                                 ("hum", "Humidity (%)"),
                                                 ("co2", "CO₂ (ppm)"),
                                                 ("power", "Power (W)")), "abcd"):
        ax.axvspan(8, 18, color=AMBER_L, lw=0, zorder=0)
        y = np.array(e14["hourly_mean"][key])
        ax.plot(h, y, color=BLUE, lw=1.3, zorder=3, marker="o", ms=2,
                markeredgecolor="white", markeredgewidth=0.3)
        S.ptitle(ax, letter, lab)
        ax.set_xticks([0, 6, 12, 18, 23])
        ax.margins(y=0.15)
    axs[0, 0].text(13, axs[0, 0].get_ylim()[0], "occupied", ha="center", va="bottom",
                   fontsize=5.4, color=AMBER, style="italic")
    for ax in axs[1]:
        ax.set_xlabel("Hour of day")
    fig.tight_layout(h_pad=0.6, w_pad=0.8)
    save(fig, "fig8_dataset.png")


def _box(ax, data, keys, labels, log=False):
    rng = np.random.default_rng(1)
    bp = ax.boxplot(data, tick_labels=labels, widths=0.55, patch_artist=True,
                    showfliers=False, medianprops=dict(color="white", lw=1.2))
    for patch, k in zip(bp["boxes"], keys):
        c = S.METHOD[k][0]
        patch.set(facecolor=c, edgecolor=c, alpha=0.85)
    for wh in bp["whiskers"] + bp["caps"]:
        wh.set(color=MUTED, lw=0.7)
    for i, (d, k) in enumerate(zip(data, keys), 1):
        ax.scatter(i + rng.uniform(-0.18, 0.18, len(d)), d, s=3, color=INK,
                   alpha=0.45, lw=0, zorder=4)
    if log:
        ax.set_yscale("log")


def fig_box(e11):
    fig, axs = plt.subplots(1, 3, figsize=(W1, H2))
    ing = e11["ingest_216k"]["samples"]
    _box(axs[0], [np.array(ing[k]) / 1e3 for k in ("sqlite", "naive", "cats")],
         ["sqlite", "naive", "cats"], ["SQLite", "High-c.", "CATS"])
    S.ptitle(axs[0], "a", "Ingest, k pts/s", 6.4)
    q4 = e11["Q4_latency_ms"]["samples"]
    _box(axs[1], [q4["sqlite"], q4["influx"]], ["sqlite", "cats"], ["SQLite", "InfluxDB"], log=True)
    S.ptitle(axs[1], "b", "Q4, ms", 6.4)
    ds = e11["dashboard_latency_ms"]["samples"]
    _box(axs[2], [ds["raw"], ds["rollup"]], ["tsm", "cats"], ["Raw", "Rollup"])
    S.ptitle(axs[2], "c", "Dashboard, ms", 6.4)
    for ax in axs:
        ax.tick_params(axis="x", labelsize=6)
    fig.tight_layout(w_pad=0.5)
    save(fig, "fig9_box.png")


def fig_batch(e12):
    b = e12["batch"]
    x = np.array([r["batch"] for r in b], float)
    med = np.array([md(r["pts_per_s"]) for r in b]) / 1e3
    lo = np.array([min(r["pts_per_s"]) for r in b]) / 1e3
    hi = np.array([max(r["pts_per_s"]) for r in b]) / 1e3
    tp, tr = linfit(1 / x, 1 / (med * 1e3))
    xs = np.logspace(np.log10(80), np.log10(25000), 200)
    model = 1 / (tp + tr / xs) / 1e3
    fig, ax = plt.subplots(figsize=(W1, H1))
    ax.axvspan(2500, 20000, color=AMBER_L, lw=0, zorder=0)
    ax.text(7000, 4, "plateau", ha="center", fontsize=5.6, color=AMBER, style="italic")
    ax.plot(xs, model, color=MUTED, lw=0.9, ls="--", zorder=2,
            label=f"model (9): $t_r$={tr * 1e3:.1f} ms, $t_p$={tp * 1e6:.1f} µs")
    S.line(ax, x, med, "cats", label="measured (median, min–max)", lo=lo, hi=hi)
    ax.axvline(5000, color=BLUE, lw=0.7, ls=":")
    ax.text(5000, med.max() * 1.05, " CATS default", fontsize=5.6, color=BLUE, va="bottom")
    ax.set_xscale("log")
    ax.set_ylim(0, med.max() * 1.25)
    ax.set_xlabel("Batch size (points per request, log)")
    ax.set_ylabel("Throughput (k points/s)")
    ax.legend(loc="upper left", fontsize=5.8)
    save(fig, "fig10_batch.png")


def fig_rollup(e12):
    r = e12["rollup"]
    lab = [x["every"] for x in r]
    fig, axs = plt.subplots(1, 3, figsize=(W1, H2 - 0.1))
    bars = axs[0].bar(lab, [x["tsm_mb"] for x in r], color=BLUE, width=0.62)
    S.bar_labels(axs[0], bars, "{:.2f}", size=5.2)
    S.ptitle(axs[0], "a", "Storage, MB", 6.4)
    bars = axs[1].bar(lab, [x["median_ms"] for x in r], color=BLUE_L, width=0.62)
    S.bar_labels(axs[1], bars, "{:.0f}", size=5.2)
    S.ptitle(axs[1], "b", "Dashboard, ms", 6.4)
    bars = axs[2].bar(lab, [x["max_err_max"] for x in r], color=AMBER, width=0.62)
    S.bar_labels(axs[2], bars, "{:.2f}", size=5.2)
    S.ptitle(axs[2], "c", "Max error, °C", 6.4)
    for ax, letter in zip(axs, "abc"):
        ax.tick_params(axis="x", labelsize=5.8, rotation=0)
        ax.set_xlabel("Rollup interval", fontsize=6)
        ax.margins(y=0.18)
    fig.tight_layout(w_pad=0.4)
    save(fig, "fig11_rollup.png")


def _method_metrics(R):
    e11 = R["e11_significance"]
    ing = e11["ingest_216k"]["samples"]
    sd = R["storage_detail"]
    e1 = R["e1_ingestion"]
    abl = R["e10_ablation"]
    sc = R["e10b_scoped_gateway"]
    allc = abl["- Rule 4 (all-access token on gateway)"]["actions"]
    q4 = e11["Q4_latency_ms"]["samples"]
    q1 = e11["Q1_latency_ms"]["samples"]
    ds = e11["dashboard_latency_ms"]["samples"]
    nai = R["e3_schema"]["naive"]
    misuse = lambda d: sum(1 for c in d.values() if 200 <= int(c) < 300)
    names = ["SQLite", "High-cardinality", "TSM-Bench-style", "CATS"]
    keys = ["sqlite", "naive", "tsm", "cats"]
    cols = ["Ingest\nk pts/s ↑", "Storage\nMB ↓", "Q4\nms ↓", "Q1\nms ↓",
            "Dashboard\nms ↓", "Misuse\nallowed ↓"]
    raw = [
        [md(ing["sqlite"]) / 1e3, e1[-1]["sqlite_mb"], md(q4["sqlite"]), md(q1["sqlite"]),
         np.nan, np.nan],
        [md(ing["naive"]) / 1e3, np.nan, np.nan, np.nan, nai["query"]["median_ms"], misuse(allc)],
        [md(ing["cats"]) / 1e3, sd["e1"][-1]["tsm_mb"], md(q4["influx"]), md(q1["influx"]),
         md(ds["raw"]), misuse(allc)],
        [md(ing["cats"]) / 1e3, sd["e1"][-1]["tsm_mb"], md(q4["influx"]), md(q1["influx"]),
         md(ds["rollup"]), misuse(sc)],
    ]
    hb = [True, False, False, False, False, False]
    return names, keys, cols, np.array(raw, float), hb


def fig_heatmap(R):
    names, keys, cols, raw, hb = _method_metrics(R)
    score = np.full(raw.shape, np.nan)
    for j in range(raw.shape[1]):
        c = raw[:, j]
        ok = ~np.isnan(c)
        if ok.sum() < 2 or np.nanmax(c) == np.nanmin(c):
            score[ok, j] = 1.0
            continue
        v = (c - np.nanmin(c)) / (np.nanmax(c) - np.nanmin(c))
        score[:, j] = v if hb[j] else 1 - v
    fig, ax = plt.subplots(figsize=(W1, H1 + 0.1))
    ax.imshow(np.ma.masked_invalid(score), cmap=S.BLUES, vmin=-0.1, vmax=1, aspect="auto")
    ax.set_xticks(range(len(cols)), cols, fontsize=5.8)
    ax.set_yticks(range(len(names)), names, fontsize=6.5)
    for lbl, k in zip(ax.get_yticklabels(), keys):
        lbl.set_color(S.METHOD[k][0])
        lbl.set_fontweight("bold")
    ax.grid(False)
    ax.tick_params(length=0)
    for s_ in ax.spines.values():
        s_.set_visible(False)
    ax.set_xticks(np.arange(-.5, len(cols)), minor=True)
    ax.set_yticks(np.arange(-.5, len(names)), minor=True)
    ax.grid(which="minor", color="white", lw=1.5)
    ax.tick_params(which="minor", length=0)
    for i in range(raw.shape[0]):
        for j in range(raw.shape[1]):
            v = raw[i, j]
            t = "n/m" if np.isnan(v) else (f"{v:.0f}" if v >= 10 else f"{v:.2g}")
            dark = not np.isnan(score[i, j]) and score[i, j] > 0.6
            ax.text(j, i, t, ha="center", va="center", fontsize=6,
                    color="white" if dark else (MUTED if np.isnan(v) else INK),
                    fontweight="bold" if dark else "normal")
    ax.add_patch(plt.Rectangle((-0.48, 2.52), len(cols) - 0.04, 0.96, fill=False,
                               ec=AMBER, lw=1.4))
    ax.text(len(cols) - 0.5, -0.75, "darker = better within column; n/m = not measured",
            ha="right", fontsize=5.3, color=MUTED, style="italic")
    save(fig, "fig12_heatmap.png")


def fig_radar(R):
    names, keys, cols, raw, hb = _method_metrics(R)
    keep = [0, 2, 3, 4, 5]
    labels = [cols[j].replace("\n", " ").replace(" ↑", "").replace(" ↓", "")
              for j in keep]
    ang = np.linspace(0, 2 * np.pi, len(keep), endpoint=False).tolist()
    ang += ang[:1]
    fig = plt.figure(figsize=(W1, 2.7))
    ax = fig.add_subplot(polar=True)
    for row, k in ((2, "tsm"), (3, "cats")):
        sc = []
        for j in keep:
            col = raw[2:4, j]
            lo, hi = np.nanmin(col), np.nanmax(col)
            v = 0.6 if hi == lo else (raw[row, j] - lo) / (hi - lo) * 0.8 + 0.2
            sc.append(v if hb[j] else 1.2 - v)
        sc += sc[:1]
        c, m, lab = S.METHOD[k]
        ax.plot(ang, sc, color=c, lw=1.4, marker=m, ms=3.5, label=lab)
        ax.fill(ang, sc, color=c, alpha=0.15)
    ax.set_xticks(ang[:-1], labels, fontsize=6.3)
    ax.set_yticklabels([])
    ax.set_ylim(0, 1.1)
    ax.spines["polar"].set_color(S.RULE)
    ax.grid(color=S.RULE, lw=0.6)
    ax.legend(loc="upper right", bbox_to_anchor=(1.32, 1.12), fontsize=6.3)
    save(fig, "figA2_radar.png")


def fig_runs(e11):
    ing = e11["ingest_216k"]["samples"]
    fig, ax = plt.subplots(figsize=(W1, H1))
    x = np.arange(1, 11)
    for k in ("cats", "sqlite", "naive"):
        y = np.array(ing[k]) / 1e3
        S.line(ax, x, y, k)
        ax.axhline(np.median(y), color=S.METHOD[k][0], lw=0.6, ls=":", zorder=1)
    ax.set_xlabel("Independent run")
    ax.set_ylabel("Throughput (k points/s)")
    ax.set_xticks(x)
    ax.set_ylim(0, None)
    ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.14))
    ax.text(10.4, np.median(np.array(ing["cats"]) / 1e3), "median", fontsize=5.4,
            color=MUTED, va="center", style="italic")
    save(fig, "figA1_runs.png")


def fig_e15(a, b):
    fig, axs = plt.subplots(1, 2, figsize=(W1, H2 + 0.05))
    tagged = [r for r in a if r["m"] is not None]
    cats = next(r for r in a if r["m"] is None)
    Sx = np.array([r["series"] for r in tagged], float)
    Tf = np.array([md(r["fleet_ms"]) for r in tagged])
    hi = Sx >= 2000
    la, p = linfit(np.log10(Sx[hi]), np.log10(Tf[hi]))
    xs = np.logspace(np.log10(1500), np.log10(3e5), 50)
    ax = axs[0]
    ax.plot(xs, 10 ** la * xs ** p, color=MUTED, ls="--", lw=0.9,
            label=f"fit $T\\propto S^{{{p:.2f}}}$")
    S.line(ax, Sx, Tf, "naive", label="unbounded tag, fleet")
    S.line(ax, Sx, [md(r["one_device_ms"]) for r in tagged], "naive",
           label="unbounded tag, 1 device", ls="--", alpha=0.7)
    ax.plot([cats["series"]], [md(cats["fleet_ms"])], marker="*", ms=9, color=BLUE,
            ls="none", markeredgecolor="white", markeredgewidth=0.5, zorder=5,
            label="CATS, fleet")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Series cardinality")
    ax.set_ylabel("Median latency (ms)")
    ax.legend(loc="upper left", fontsize=5.4, handlelength=1.4)
    S.ptitle(ax, "a", "Cardinality sweep")
    ax = axs[1]
    V = [r["fields"] for r in b]
    ax.plot(V, [md(r["influx_all_ms"]) for r in b], "-o", color=BLUE, markeredgecolor="white",
            markeredgewidth=0.5, label="InfluxDB, all fields")
    ax.plot(V, [md(r["influx_pivot_ms"]) for r in b], "--^", color=BLUE_L,
            markeredgecolor="white", markeredgewidth=0.5, label="InfluxDB, pivoted")
    ax.plot(V, [md(r["influx_one_ms"]) for r in b], ":o", color=BLUE, mfc="white",
            label="InfluxDB, 1 field")
    S.line(ax, V, [md(r["sqlite_ms"]) for r in b], "sqlite")
    ax.set_yscale("log")
    ax.set_xticks([1, 4, 8, 16, 24])
    ax.set_xlabel("Fields per point")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.22), ncol=2, fontsize=5.4,
              handlelength=1.6)
    S.ptitle(ax, "b", "Fields per point (Q1-B)")
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig13_scitsv2.png")


def main():
    R = {n[:-5]: load(n) for n in os.listdir(R_DIR) if n.endswith(".json")}
    fig_methodology()
    fig_architecture()
    fig_ingest(R["e1_ingestion"])
    fig_storage(R["e1_ingestion"], R["storage_detail"])
    fig_queries(R["e2_queries"])
    fig_concurrency(R["e7_concurrency"])
    fig_selectivity(R["e9_selectivity"])
    fig_dataset(R["e14_dataset"])
    fig_box(R["e11_significance"])
    fig_batch(R["e12_sensitivity"])
    fig_rollup(R["e12_sensitivity"])
    fig_heatmap(R)
    fig_radar(R)
    fig_runs(R["e11_significance"])
    if "e15a_cardinality" in R and "e15b_fields" in R:
        fig_e15(R["e15a_cardinality"], R["e15b_fields"])
    print("figures written to", F)


if __name__ == "__main__":
    main()
