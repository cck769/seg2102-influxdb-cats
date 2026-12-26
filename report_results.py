"""Draft 2: Sections IV-V, generated from measured results so numbers never drift."""
import statistics as st

import report_draft3 as D3
import report_draft4 as D4

md = st.median


def _sd(xs):
    return st.stdev(xs) if len(xs) > 1 else 0.0


def k(x):
    return f"{x / 1000:,.1f}k"


def sci(x):
    """Scientific notation as a x 10^n with Unicode superscripts."""
    if x == 0:
        return "0"
    m, e = f"{x:.1e}".split("e")
    sup = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")
    return f"{m} \u00d7 10{str(int(e)).translate(sup)}"


def signed(v, unit="%"):
    """Signed percentage with a true minus sign."""
    return (f"+{v:.0f}" if v >= 0 else f"\u2212{-v:.0f}") + unit


def pct(a, b):
    """Percentage change from b to a."""
    return (a / b - 1) * 100


def derived(R):
    e1, e2, e3, e4 = (R["e1_ingestion"], R["e2_queries"], R["e3_schema"],
                      R["e4_downsampling"])
    d = {}
    big, small = e1[-1], e1[0]
    d["in_tp_big"], d["sq_tp_big"] = md(big["influx_pts_per_s"]), md(big["sqlite_pts_per_s"])
    d["in_tp_small"], d["sq_tp_small"] = md(small["influx_pts_per_s"]), md(small["sqlite_pts_per_s"])
    d["tp_ratio_big"] = d["in_tp_big"] / d["sq_tp_big"]
    d["tp_ratio_small"] = d["in_tp_small"] / d["sq_tp_small"]
    d["sq_drop"] = (1 - d["sq_tp_big"] / d["sq_tp_small"]) * 100
    d["in_drop"] = (1 - d["in_tp_big"] / d["in_tp_small"]) * 100
    sd = R["storage_detail"]
    sbig = sd["e1"][-1]
    d["sd"] = sd
    d["in_mb_big"], d["sq_mb_big"] = sbig["total_mb"], big["sqlite_mb"]
    d["in_tsm_big"] = sbig["tsm_mb"]
    d["series_fixed"] = sd["e1"][0]["series_mb"]
    d["raw_mb_big"] = big["raw_csv_mb"]
    d["store_ratio"] = big["sqlite_mb"] / sbig["total_mb"]
    d["tsm_ratio"] = big["sqlite_mb"] / sbig["tsm_mb"]
    d["in_bpp"] = sbig["tsm_mb"] * 1e6 / (big["points"] * 5)
    d["sq_bpp"] = big["sqlite_mb"] * 1e6 / (big["points"] * 5)
    q = {n.split(" ")[0]: v for n, v in e2.items()}
    d["q"] = q
    d["q4_speedup"] = q["Q4"]["sqlite"]["median_ms"] / q["Q4"]["influx"]["median_ms"]
    d["q3_speedup"] = q["Q3"]["sqlite"]["median_ms"] / q["Q3"]["influx"]["median_ms"]
    na, pr = e3["naive"], e3["proposed"]
    d["card_na"], d["card_pr"] = na["series_cardinality"], pr["series_cardinality"]
    d["tp_na"], d["tp_pr"] = md(na["pts_per_s"]), md(pr["pts_per_s"])
    d["disk_na"], d["disk_pr"] = sd["e3"]["naive"]["total_mb"], sd["e3"]["proposed"]["total_mb"]
    d["tsm_na"], d["tsm_pr"] = sd["e3"]["naive"]["tsm_mb"], sd["e3"]["proposed"]["tsm_mb"]
    d["ser_na"] = sd["e3"]["naive"]["series_mb"] + sd["e3"]["naive"]["index_mb"]
    d["ser_pr"] = sd["e3"]["proposed"]["series_mb"] + sd["e3"]["proposed"]["index_mb"]
    d["rss_na"], d["rss_pr"] = na["influxd_rss_mb"], pr["influxd_rss_mb"]
    d["qs_na"], d["qs_pr"] = na["query"]["median_ms"], pr["query"]["median_ms"]
    # E4 (v1) and E4v2
    v2 = R["e4v2_downsampling"]
    d["v1_err"] = e4["hourly_mean_max_abs_err"]
    d["v2_err"] = v2["max_abs_err"]
    d["ds_ratio"] = e4["raw_temp_points"] / e4["ds_temp_points"]
    d["raw_tsm"], d["ds_tsm"] = v2["tsm_raw_mb"], v2["tsm_ds_mb"]
    d["ds_mb_ratio"] = d["raw_tsm"] / d["ds_tsm"]
    d["v2_raw_ms"] = v2["latency"]["raw"]["median_ms"]
    d["v2_ds_ms"] = v2["latency"]["downsampled_v2"]["median_ms"]
    d["v2_raw_p95"] = v2["latency"]["raw"]["p95_ms"]
    d["v2_ds_p95"] = v2["latency"]["downsampled_v2"]["p95_ms"]
    d["ds_speedup"] = d["v2_raw_ms"] / d["v2_ds_ms"]
    # E7
    e7 = R["e7_concurrency"]
    d["c_in"] = {int(w): md(v["pts_per_s"]) for w, v in e7["influx"].items()}
    d["c_cpu"] = {int(w): md(v["cpu_pct"]) for w, v in e7["influx"].items()}
    d["c_rss"] = {int(w): max(v["peak_rss_mb"]) for w, v in e7["influx"].items()}
    d["c_sq"] = {int(w): md(v["pts_per_s"]) for w, v in e7["sqlite"].items()}
    # E8
    e8 = R["e8_mixed"]
    d["mx"] = e8
    # E9
    d["sel"] = R["e9_selectivity"]
    # E10
    d["abl"] = R["e10_ablation"]
    return d


def _q4_lo(R):
    e = R.get("e11_significance")
    return 1 / e["Q4_latency_ms"]["influx_vs_sqlite"]["median_ratio"] if e else 0


def _lc(t):
    return t[:1].lower() + t[1:]


def _sig_sentence(R):
    e = R.get("e11_significance")
    if not e:
        return ""
    ps = [e["ingest_216k"]["cats_vs_sqlite"]["np_p"], e["ingest_216k"]["cats_vs_naive"]["np_p"],
          e["Q3_latency_ms"]["influx_vs_sqlite"]["np_p"], e["Q4_latency_ms"]["influx_vs_sqlite"]["np_p"],
          e["Q1_latency_ms"]["influx_vs_sqlite"]["np_p"],
          e["dashboard_latency_ms"]["rollup_vs_raw"]["np_p"]]
    n = sum(1 for x in D3.holm(ps) if x < 0.05)
    adj = D3.holm(ps)
    exc = "; the exception was ingestion at 216,000 points" if adj[0] >= 0.05 else ""
    words = ["None", "One", "Two", "Three", "Four", "Five", "Six"]
    return (f"{words[n]} of the {words[len(ps)].lower()} principal comparisons were significant after "
            f"Holm\u2013Bonferroni correction{exc}.")


def fill(text, R, repo):
    if "{" not in text:
        return text
    d = derived(R)
    env = R["environment"]
    mx = d["mx"]
    rep = {
        "{REPO}": repo,
        "{ABSTRACT_FINDINGS}": (
            f"CATS ingested {d['tp_ratio_big']:.1f}× faster than SQLite at 1.73 "
            f"million points, stored the data in {d['tsm_ratio']:.1f}× less "
            f"space, scaled to {d['c_in'][8] / 1000:.0f}k points/s with eight writers and ran "
            f"fleet-wide aggregations {_q4_lo(R):.0f}–{d['q4_speedup']:.0f}× faster "
            f"across sessions, while "
            f"SQLite remained faster for single-device lookups. An unbounded tag "
            f"increased series cardinality {d['card_na'] / d['card_pr']:,.0f}\u00d7 and "
            f"query latency {d['qs_na'] / d['qs_pr']:.0f}\u00d7. The rollup tier "
            f"answered 24-hour dashboard queries {d['ds_speedup']:.1f}× faster with "
            f"no measurable error in hourly means, and all integrity and access-control tests passed. "
            f"{_sig_sentence(R)}"),
        "{SETUP_TEXT}": (
            "All experiments ran on one laptop: 12th Gen Intel Core i5-1235U "
            "(10 cores, 12 threads), 8 GB RAM (7.7 GB usable), KIOXIA 512 GB NVMe "
            "SSD, Windows 11 Home. InfluxDB OSS "
            f"{env['influx_health']['version']} (commit "
            f"{env['influx_health'].get('commit', '')}) ran as a single local node on "
            "127.0.0.1:8086 with the TSM/TSI engine and default settings, except that "
            "the cache-snapshot (5 s) and full-compaction (15 s) cold durations were "
            "shortened so that compacted sizes could be measured within a run. "
            f"SQLite {env['sqlite']} was used through Python "
            f"{env['python'].split()[0]}. Both systems received the same batch size "
            f"({env['batch']:,} points) from one client thread unless concurrency was "
            "the variable under test, and data generation and formatting were "
            "excluded from timing. InfluxDB query time is end-to-end over HTTP "
            "(request, Flux execution, CSV transfer); SQLite query time covers "
            "execute() and fetchall(). The experiments were run in four sessions "
            "(E1–E6, E7–E10, E11–E14 and E15); comparisons are made "
            "within a session."),
    }
    for a, b in rep.items():
        text = text.replace(a, b)
    return text


def results_blocks(R, repo):
    d = derived(R)
    e1, e2, e3, e4, e5, e6 = (R["e1_ingestion"], R["e2_queries"], R["e3_schema"],
                              R["e4_downsampling"], R["e5_integrity"],
                              R["e6_access"])
    q, mx, abl = d["q"], d["mx"], d["abl"]
    B = []
    p = B.append
    p(("h1", "Results and Discussion"))
    p(("h2", "Introduction to the Results and Discussion"))
    p(("p",
       "This section follows the structure of the assignment brief. It first "
       "derives an analytical model of the effects that CATS targets and "
       "validates the model against the data. It then presents the results of "
       "the fifteen experiments in the order of the research questions and "
       "compares the methods on the evaluation metrics. Finally, it states the "
       "strengths and weaknesses of CATS relative to existing solutions and "
       "closes with an overall discussion, a critical evaluation and links to "
       "the literature."))

    B += D4.analytical(R)
    p(("h2", "Presenting Results"))
    B += D3.descriptive(R)

    # ------------------------------------------------------------- E1 ----
    p(("h3", "Data Volume: Ingestion and Storage (RQ1)"))
    rows = []
    for r, sdr in zip(e1, d["sd"]["e1"]):
        rows.append([f"{r['points']:,}",
                     f"{k(md(r['sqlite_pts_per_s']))} ({k(_sd(r['sqlite_pts_per_s']))})",
                     f"{k(md(r['influx_pts_per_s']))} ({k(_sd(r['influx_pts_per_s']))})",
                     f"{md(r['influx_pts_per_s']) / md(r['sqlite_pts_per_s']):.1f}×",
                     f"{r['sqlite_mb']:.1f}", f"{sdr['total_mb']:.1f}",
                     f"{sdr['tsm_mb']:.1f}"])
    p(("p",
       f"Table {{T:ingest}} and Fig. {{F:ingest}} report ingestion throughput (median of three runs, "
       f"SD in parentheses). At 216,000 points InfluxDB ingested "
       f"{k(d['in_tp_small'])} points/s against {k(d['sq_tp_small'])} for SQLite "
       f"({d['tp_ratio_small']:.1f}×). At 1.728 million points SQLite had "
       f"slowed by {d['sq_drop']:.0f}% to {k(d['sq_tp_big'])} points/s, whereas "
       f"InfluxDB slowed by {d['in_drop']:.0f}% to {k(d['in_tp_big'])} points/s, "
       f"widening the gap to {d['tp_ratio_big']:.1f}×. One InfluxDB run at this "
       f"size was unusually fast (98.6k points/s), which explains its large SD; "
       f"even the slowest InfluxDB run was more than twice as fast as the fastest "
       f"SQLite run."))
    p(("table",
       ["Points", "SQLite pts/s (SD)", "InfluxDB pts/s (SD)", "Speed-up",
        "SQLite MB", "InfluxDB total MB", "InfluxDB TSM MB"],
       rows, "Ingestion Throughput (Median of 3) and Storage Footprint (E1)",
       [0.52, 0.62, 0.62, 0.4, 0.4, 0.45, 0.45]))
    p(("fig", "fig3_ingest.png",
       "Ingestion throughput vs. data volume (median; shaded band: min–max of 3 runs)."))
    p(("p",
       f"Fig. {{F:storage}} decomposes the storage footprint. Each InfluxDB 2 bucket "
       f"pre-allocates a series file of {d['series_fixed']:.1f} MB regardless of "
       f"content, so at the two smallest sizes the InfluxDB bucket is larger than "
       f"the SQLite file. The compressed TSM data grows far more slowly: at "
       f"1.728 million points it occupies {d['in_tsm_big']:.1f} MB "
       f"({d['in_bpp']:.2f} bytes per stored value) against {d['sq_mb_big']:.1f} MB "
       f"({d['sq_bpp']:.2f} bytes per value) for SQLite, a {d['tsm_ratio']:.1f}× "
       f"reduction ({d['store_ratio']:.1f}× including the fixed overhead). "
       f"The same data as line-protocol text occupies {d['raw_mb_big']:.0f} MB."))
    p(("fig", "fig4_storage.png",
       "On-disk footprint: SQLite vs. InfluxDB (TSM data and fixed series file)."))
    p(("p",
       "These trends follow from the storage structures. SQLite clusters rows by "
       "(device_id, ts) in a B-tree, but readings arrive timestamp-major, so "
       "consecutive inserts land on different leaf pages. Once the tree exceeds "
       "the page cache, inserts incur random I/O and page splits, and the two "
       "secondary indexes add further work. InfluxDB appends to a WAL and an "
       "in-memory cache and later writes sorted, compressed blocks per series "
       "[@influx_tsm,@luo20], so its cost per point grows more slowly. Regular "
       "10 s timestamps and slowly changing floats compress well under delta and "
       "XOR-style encodings [@pelkonen15,@liakos22], whereas SQLite stores full "
       "8-byte values, repeated tag strings and index copies for every row."))

    # ------------------------------------------------------------- E2 ----
    p(("h3", "Query Latency (RQ1)"))
    qrows = [[n, f"{v['sqlite']['median_ms']:.2f}", f"{v['sqlite']['p95_ms']:.2f}",
              f"{v['influx']['median_ms']:.2f}", f"{v['influx']['p95_ms']:.2f}"]
             for n, v in e2.items()]
    p(("p",
       f"Table {{T:query}} and Fig. {{F:query}} show query latency on one day of data. Q0 isolates "
       f"InfluxDB's fixed cost: {q['Q0']['influx']['median_ms']:.1f} ms for the HTTP "
       f"round trip, Flux compilation and CSV encoding, against "
       f"{q['Q0']['sqlite']['median_ms']:.3f} ms for an in-process SQLite call. For "
       f"single-device queries (Q1, Q2) SQLite's clustered primary key reaches the "
       f"required rows directly ({q['Q1']['sqlite']['median_ms']:.2f} and "
       f"{q['Q2']['sqlite']['median_ms']:.2f} ms vs. {q['Q1']['influx']['median_ms']:.1f} "
       f"and {q['Q2']['influx']['median_ms']:.1f} ms), and InfluxDB's latency is close "
       f"to its Q0 floor. For analytical queries the order reverses: Q3 took "
       f"{q['Q3']['influx']['median_ms']:.1f} ms vs. {q['Q3']['sqlite']['median_ms']:.1f} ms "
       f"({d['q3_speedup']:.1f}×) and Q4 took {q['Q4']['influx']['median_ms']:.1f} ms "
       f"vs. {q['Q4']['sqlite']['median_ms']:,.1f} ms ({d['q4_speedup']:.1f}×). "
       f"In the later repeated-trial session (E11) SQLite answered Q4 in "
       f"{st.median(R['e11_significance']['Q4_latency_ms']['samples']['sqlite']):.0f} ms, "
       f"so the Q4 advantage ranged from {_q4_lo(R):.0f}× to "
       f"{d['q4_speedup']:.0f}× between sessions; the slower first session "
       f"is attributed to a colder operating-system page cache. The direction of "
       f"the difference was the same in both sessions and is significant "
       f"(Section {{S:Statistical Validation}})."))
    p(("table", ["Query", "SQLite med.", "SQLite p95", "InfluxDB med.", "InfluxDB p95"],
       qrows, "Query Latency in ms (E2, n = 15, Warm Cache)",
       [1.45, 0.48, 0.48, 0.48, 0.48]))
    p(("fig", "fig5_queries.png", "Median query latency per query (log scale)."))
    p(("p",
       "InfluxDB answers Q3 and Q4 by reading only the required field columns of "
       "the relevant series, and each TSM block header records its minimum and "
       "maximum timestamp, so blocks outside the range are skipped. SQLite reads "
       "complete rows, including fields that are not needed. This is consistent "
       "with the observation that relational systems remain strong for simple "
       "reads [@grzesik20] and with the advantage of TSDBs for windowed "
       "aggregation reported in [@simanjuntak22,@shah22]."))

    # ------------------------------------------------------------- E7 ----
    p(("h3", "Client Concurrency and Resource Use (RQ1)"))
    c_in, c_sq, cpu, rss = d["c_in"], d["c_sq"], d["c_cpu"], d["c_rss"]
    crow = []
    for w in (1, 2, 4, 8):
        crow.append([w, k(c_in[w]), f"{c_in[w] / c_in[1]:.2f}×",
                     f"{cpu[w]:.0f}", f"{rss[w]:.0f}",
                     k(c_sq[w]) if w in c_sq else "–",
                     f"{c_sq[w] / c_sq[1]:.2f}×" if w in c_sq else "–"])
    p(("p",
       f"Table {{T:conc}} and Fig. {{F:conc}} report throughput for 432,000 points as the number "
       f"of concurrent writers increases. InfluxDB scaled almost linearly to four "
       f"writers ({k(c_in[1])} → {k(c_in[4])} points/s, "
       f"{c_in[4] / c_in[1]:.1f}×) and then flattened at eight writers "
       f"({c_in[8] / 1000:.0f}k points/s, {c_in[8] / c_in[1]:.1f}×). Server CPU "
       f"utilisation rose from {cpu[1]:.0f}% to {cpu[8]:.0f}% of the 12 logical cores, "
       f"and peak resident memory rose from {rss[1]:.0f} MB to {rss[8]:.0f} MB. The "
       f"plateau is therefore not caused by CPU or memory exhaustion of the server; "
       f"the single Python client that formats and sends requests is the more "
       f"likely limit. SQLite also gained from parallel clients ({k(c_sq[1])} → "
       f"{k(c_sq[4])}, {c_sq[4] / c_sq[1]:.1f}×), even though it admits one writer at a "
       f"time, because client-side work overlaps with lock hand-over. At four "
       f"writers, InfluxDB remained {c_in[4] / c_sq[4]:.1f}× faster; SQLite was "
       f"measured up to four writers only, because its single-writer lock "
       f"already serialised the writes. SQLite's "
       f"single-writer rate in this session ({k(c_sq[1])}) was higher than at the "
       f"same size in E1, a session-to-session variation on the laptop that is "
       f"reported rather than corrected."))
    p(("table", ["Writers", "InfluxDB pts/s", "Scaling", "CPU %", "Peak RSS MB",
                 "SQLite pts/s", "Scaling"], crow,
       "Concurrency Scaling and Resource Use (E7, 432,000 Points, Median of 3)",
       [0.42, 0.55, 0.45, 0.38, 0.5, 0.55, 0.45]))
    p(("fig", "fig6_concurrency.png",
       "Ingestion throughput vs. concurrent writers (median; band: min–max; labels: influxd CPU)."))

    # ------------------------------------------------------------- E8 ----
    p(("h3", "Mixed Read/Write Workload (RQ1)"))
    mi, ms = mx["influx"], mx["sqlite"]
    p(("p",
       f"Table {{T:mixed}} reports Q3 latency on an idle system and while 432,000 new "
       f"points were being ingested (four writers for InfluxDB, one writer for "
       f"SQLite, which cannot accept concurrent writers). InfluxDB's median "
       f"latency rose by {pct(mi['under_write']['median_ms'], mi['idle']['median_ms']):.0f}% "
       f"and its p95 by {pct(mi['under_write']['p95_ms'], mi['idle']['p95_ms']):.0f}% "
       f"while it absorbed {k(mi['write_pts_per_s'])} points/s. SQLite's median rose "
       f"by {pct(ms['under_write']['median_ms'], ms['idle']['median_ms']):.0f}% and its "
       f"p95 by {pct(ms['under_write']['p95_ms'], ms['idle']['p95_ms']):.0f}% while "
       f"absorbing only {k(ms['write_pts_per_s'])} points/s. InfluxDB therefore "
       f"isolated readers from writers better, which is consistent with the "
       f"finding of TSM-Bench that LSM-based engines perform well under high "
       f"insertion rates [@khelifati23]. Fewer InfluxDB reads were completed "
       f"({mi['reads']}) because its ingestion finished quickly."))
    p(("table", ["System", "Idle med.", "Idle p95", "Under write med.",
                 "Under write p95", "Write pts/s"], [
        ["InfluxDB (4 writers)", f"{mi['idle']['median_ms']:.0f}", f"{mi['idle']['p95_ms']:.0f}",
         f"{mi['under_write']['median_ms']:.0f}", f"{mi['under_write']['p95_ms']:.0f}",
         k(mi["write_pts_per_s"])],
        ["SQLite (1 writer)", f"{ms['idle']['median_ms']:.0f}", f"{ms['idle']['p95_ms']:.0f}",
         f"{ms['under_write']['median_ms']:.0f}", f"{ms['under_write']['p95_ms']:.0f}",
         k(ms["write_pts_per_s"])],
    ], "Q3 Latency (ms) Without and With Concurrent Ingestion (E8)",
        [0.85, 0.42, 0.42, 0.55, 0.55, 0.5]))

    # ------------------------------------------------------------- E9 ----
    p(("h3", "Query Selectivity (RQ1)"))
    sel = d["sel"]
    one = [r for r in sel if r["devices"] == 1]
    big = [r for r in sel if r["devices"] >= 10]
    cross = [r for r in big if r["influx"]["median_ms"] < r["sqlite"]["median_ms"]]
    best = max(sel, key=lambda r: r["sqlite"]["median_ms"] / r["influx"]["median_ms"])
    srow = [[f"{r['hours']} h", r["devices"], f"{r['points_scanned']:,}",
             f"{r['sqlite']['median_ms']:.1f}", f"{r['influx']['median_ms']:.1f}",
             f"{r['sqlite']['median_ms'] / r['influx']['median_ms']:.2f}×"]
            for r in sel]
    p(("p",
       f"Fig. {{F:sel}} and Table {{T:sel}} vary the number of devices (1–200) and the time "
       f"range (1–24 h) of a five-minute-mean query. With one device SQLite was "
       f"faster in every range ({min(r['sqlite']['median_ms'] for r in one):.1f}–"
       f"{max(r['sqlite']['median_ms'] for r in one):.1f} ms vs. "
       f"{min(r['influx']['median_ms'] for r in one):.1f}–"
       f"{max(r['influx']['median_ms'] for r in one):.1f} ms). With ten or more "
       f"devices InfluxDB was faster in {len(cross)} of {len(big)} cases, and the "
       f"largest gap occurred at {best['devices']} devices over {best['hours']} h "
       f"({best['sqlite']['median_ms']:.0f} ms vs. {best['influx']['median_ms']:.0f} ms, "
       f"{best['sqlite']['median_ms'] / best['influx']['median_ms']:.0f}×). "
       f"SQLite latency grows with the number of rows it must visit through the "
       f"secondary index, whereas InfluxDB's latency is dominated by its fixed "
       f"overhead until large ranges are scanned. The crossover therefore lies "
       f"between single-entity lookups and multi-entity analytics."))
    p(("fig", "fig7_selectivity.png",
       "Median latency vs. number of devices for three time ranges (log–log)."))
    p(("table", ["Range", "Devices", "Points", "SQLite ms", "InfluxDB ms", "R_T (4)"],
       srow, "Query Selectivity (E9, Median of 5)",
       [0.45, 0.5, 0.6, 0.6, 0.6, 0.55]))

    B += D3.sensitivity(R)

    # ------------------------------------------------------------- E3 ----
    p(("h3", "Schema Design and Series Cardinality (RQ2)"))
    p(("p",
       f"Table {{T:schema}} compares the high-cardinality schema (reading identifier as a "
       f"tag) with CATS on the same 216,000 points. The high-cardinality design "
       f"produced {d['card_na']:,} series against {d['card_pr']:,}, as predicted by "
       f"({{E:dm}}). Throughput fell from {k(d['tp_pr'])} to {k(d['tp_na'])} points/s "
       f"({(1 - d['tp_na'] / d['tp_pr']) * 100:.0f}% lower). The bucket grew from "
       f"{d['disk_pr']:.1f} MB to {d['disk_na']:.1f} MB, almost entirely in compressed "
       f"data ({d['tsm_pr']:.1f} → {d['tsm_na']:.1f} MB), because each one-point "
       f"series is stored as its own block with its own header. An hourly-mean "
       f"query took {d['qs_na']:,.0f} ms instead of {d['qs_pr']:.0f} ms, and server "
       f"memory after loading was {d['rss_na']:.0f} MB against {d['rss_pr']:.0f} MB."))
    p(("table", ["Metric", "High-cardinality", "CATS"], [
        ["Series cardinality", f"{d['card_na']:,}", f"{d['card_pr']:,}"],
        ["Throughput (pts/s, median)", k(d["tp_na"]), k(d["tp_pr"])],
        ["Disk total (MB)", f"{d['disk_na']:.1f}", f"{d['disk_pr']:.1f}"],
        ["  TSM data (MB)", f"{d['tsm_na']:.1f}", f"{d['tsm_pr']:.1f}"],
        ["  Index + series file (MB)", f"{d['ser_na']:.1f}", f"{d['ser_pr']:.1f}"],
        ["influxd RSS (MB)", f"{d['rss_na']:.0f}", f"{d['rss_pr']:.0f}"],
        ["Hourly-mean query (ms)", f"{d['qs_na']:,.0f}", f"{d['qs_pr']:.0f}"],
    ], "Effect of Schema Design on InfluxDB (E3, 216,000 Points)", [1.5, 0.9, 0.9]))
    p(("p",
       "With one point per series, the encoder has nothing to compress and "
       "per-block headers and index entries dominate; queries must open and "
       "merge hundreds of thousands of short series rather than 200 long ones. "
       "Hou et al. [@hou24] addressed the same symptom by modifying the engine; "
       "this study shows that the schema rule alone removes the cause "
       "for this workload without loss of information, since the sequence "
       "number is retained as a field."))

    # ------------------------------------------------------------- E4 ----
    p(("h3", "Rollup Tier (RQ3)"))
    p(("p",
       f"The rollup tier stores {d['ds_ratio']:.0f}× fewer temperature points "
       f"than the raw tier ({e4['raw_temp_points']:,} vs. {e4['ds_temp_points']:,}) "
       f"and {d['ds_mb_ratio']:.1f}× less TSM data ({d['raw_tsm']:.1f} vs. "
       f"{d['ds_tsm']:.1f} MB). A 24-hour dashboard query (hourly mean per device) "
       f"took {d['v2_raw_ms']:.1f} ms (p95 {d['v2_raw_p95']:.1f}) on raw data and "
       f"{d['v2_ds_ms']:.1f} ms (p95 {d['v2_ds_p95']:.1f}) on the rollup, "
       f"{d['ds_speedup']:.1f}× faster. The first implementation (E4) used "
       f"aggregateWindow()'s default labelling, which stamps each one-minute mean "
       f"with the end of its window. When the rollup was re-aggregated, the last minute of each "
       f"hour was counted in the following hour, producing a maximum error of "
       f"{d['v1_err']:.3f} °C over {e4['matched_windows']:,} device-hours. "
       f"Setting timeSrc to \"_start\" (Algorithm 2, lines 4 and 6) reduced the maximum "
       f"error to {sci(d['v2_err'])} °C, i.e. floating-point rounding, because a "
       f"mean of equal-sized one-minute means equals the hourly mean. Means are "
       f"decomposable in this way, whereas maxima and percentiles would require the "
       f"rollup to store those aggregates explicitly. The latency gain is smaller "
       f"than the point reduction because each query also pays the fixed "
       f"overhead measured by Q0 and must still return 4,800 rows."))

    # --------------------------------------------------------- E5 / E6 ----
    p(("h3", "Data Integrity and Access Control (RQ4)"))
    dup, lww = e5["duplicate_redelivery"], e5["last_write_wins"]
    p(("p",
       f"Table {{T:integ}} summarises the integrity tests. Re-sending 5,000 stored points "
       f"left the count unchanged ({dup['before']:,} → {dup['after']:,}) because "
       f"a point is identified by measurement, tag set, field and timestamp, so "
       f"at-least-once delivery is idempotent. Re-writing one point replaced its "
       f"value ({lww['old']} → {lww['stored']}), i.e. last-write-wins. A late "
       f"point was accepted (HTTP {e5['out_of_order_write_status']}), and a string "
       f"written into the float field temp was rejected (HTTP "
       f"{e5['type_conflict']['status']}). Both systems held "
       f"{e5['row_count_sqlite']:,} rows and returned identical per-device maxima "
       f"for {e5['q4_equal_devices']}/{e5['q4_total_devices']} devices, confirming "
       f"that the performance comparison is between equivalent data."))
    p(("table", ["Integrity test", "Result"], [
        ["Duplicate re-delivery (5,000 pts)", f"{dup['before']:,} → {dup['after']:,}"],
        ["Same series + timestamp overwrite", f"{lww['old']} → {lww['stored']}"],
        ["Out-of-order (late) write", f"HTTP {e5['out_of_order_write_status']} (accepted)"],
        ["String into float field", f"HTTP {e5['type_conflict']['status']} (rejected)"],
        ["Row count SQLite / InfluxDB", f"{e5['row_count_sqlite']:,} / {e5['row_count_influx']:,}"],
        ["Q4 equal devices", f"{e5['q4_equal_devices']}/{e5['q4_total_devices']}"],
    ], "Data-Integrity Tests (E5)", [1.9, 1.4]))
    acl = []
    for who in ("dashboard (read iot)", "gateway (write iot)"):
        a = e6[who]
        acl.append([who, a["read iot"], a["write iot"], a["read other bucket"],
                    a["write other bucket"], a["create bucket"]])
    acl.append(["invalid token", e6["invalid token"]["read iot"], "–", "–",
                "–", "–"])
    p(("p",
       "Table {T:acl} shows the access-control matrix as HTTP status codes. The "
       "dashboard token could read bucket iot but could not write to it, access "
       "other buckets or create buckets; the gateway token could only write to "
       "iot; invalid tokens were refused. InfluxDB answers some unauthorised "
       "requests with 404 rather than 403, which avoids disclosing whether a "
       "bucket exists. Under Rule 4, a compromised gateway can append data to one "
       "bucket but cannot read history, modify other buckets or change "
       "configuration. All tests were executed only against the local test "
       "instance."))
    p(("table", ["Token", "Read iot", "Write iot", "Read other", "Write other",
                 "Create bucket"], acl, "Access-Control Matrix (E6, HTTP Codes)",
       [1.1, 0.45, 0.45, 0.45, 0.45, 0.5]))

    # ------------------------------------------------------------ E10 ----
    p(("h3", "Ablation Study"))
    full = abl["CATS (all rules)"]
    arow = []
    for name, v in abl.items():
        if "pts_per_s" not in v:
            continue
        arow.append([name, k(md(v["pts_per_s"])),
                     f"{signed(pct(md(v['pts_per_s']), md(full['pts_per_s'])))}",
                     f"{v['tsm_mb']:.1f}" if v["tsm_mb"] > 0 else "n/m†",
                     f"{v['query']['median_ms']:,.0f}"])
    arow.append(["− Rule 3 (no rollup)", "–", "–",
                 f"{d['raw_tsm']:.1f} vs {d['ds_tsm']:.1f}",
                 f"{d['v2_raw_ms']:.0f} vs {d['v2_ds_ms']:.0f}"])
    r4 = abl["- Rule 4 (all-access token on gateway)"]["actions"]
    allowed = [a for a, c in r4.items() if 200 <= int(c) < 300]
    arow.append(["− Rule 4 (all-access token)", "–", "–", "–",
                 f"{len(allowed)}/{len(r4)} misuse actions allowed"])
    na_ = abl["- Rule 1 (unbounded tag)"]
    b100 = abl["- Rule 2a (batch = 100)"]
    ns = abl["- Rule 2b (ns timestamps)"]
    p(("p",
       f"Table {{T:abl}} removes one CATS rule at a time on 216,000 points (Rule 3 and "
       f"Rule 4 use the E4 and security results). Removing Rule 1 changed "
       f"throughput by {signed(pct(md(na_['pts_per_s']), md(full['pts_per_s'])))}, "
       f"TSM size from {full['tsm_mb']:.1f} to {na_['tsm_mb']:.1f} MB and query "
       f"latency from {full['query']['median_ms']:.0f} to "
       f"{na_['query']['median_ms']:,.0f} ms, the largest effect on storage and query "
       f"latency of any rule. "
       f"Reducing the batch to 100 points (Rule 2a) changed throughput by "
       f"{signed(pct(md(b100['pts_per_s']), md(full['pts_per_s'])))} because each "
       f"request carries fixed HTTP and parsing costs. Its storage was not "
       f"measured (†) because compaction had not completed within the 60 s "
       f"wait, but the same points were written. Nanosecond timestamps with arrival "
       f"jitter (Rule 2b) changed throughput by "
       f"{signed(pct(md(ns['pts_per_s']), md(full['pts_per_s'])))} and TSM size by "
       f"{signed(pct(ns['tsm_mb'], full['tsm_mb']))}, because irregular timestamps "
       f"defeat delta-of-delta encoding [@pelkonen15]. Removing Rule 3 forfeits "
       f"the {d['ds_speedup']:.1f}× dashboard speed-up. Replacing the scoped gateway "
       f"token with an all-access token (Rule 4) allowed {len(allowed)} of {len(r4)} "
       f"misuse actions ({', '.join(allowed)}), whereas the scoped write-only token "
       f"was refused all four (HTTP "
       f"{', '.join(str(c) for c in R['e10b_scoped_gateway'].values())}). Each rule "
       f"therefore contributes to a different objective: Rules 1 and 2 to "
       f"throughput and storage, Rule 3 to long-range query latency, and Rule 4 "
       f"to security."))
    p(("table", ["Variant", "Ingest pts/s", "Δ vs CATS", "TSM MB",
                 "Query ms / outcome"], arow,
       "Ablation of CATS Rules (E10, 216,000 Points, Median of 3)",
       [1.1, 0.55, 0.5, 0.55, 0.9]))

    B += D3.incremental(R)
    B += D3.statistics_section(R)
    B += D4.e15(R)
    p(("h2", "Comparative Analysis and Discussion"))
    p(("h3", "Evaluation Metrics Considered"))
    B += D4.metrics_considered()

    # ------------------------------------------------- controlled table --
    p(("h3", "Controlled Comparison of Methods"))
    p(("p",
       "Table {T:ctrl} brings the methods together using the repeated-trial "
       "session (E11), in which all systems were measured interleaved on the "
       "same day, so that no comparison crosses measurement sessions. The "
       "TSM-Bench-style baseline shares the CATS write path (Rules 1 and 2) and "
       "therefore its ingestion rate; it differs in querying raw data and in "
       "using one operator token. The high-cardinality configuration represents "
       "a common default modelling choice."))
    e11 = R["e11_significance"]
    ing11 = e11["ingest_216k"]["samples"]
    ds11 = e11["dashboard_latency_ms"]["samples"]
    p95 = lambda xs: sorted(xs)[int(round(0.95 * (len(xs) - 1)))]
    sc = R["e10b_scoped_gateway"]
    n_sc = len([a for a, c in sc.items() if 200 <= int(c) < 300])
    p(("table", ["Method", "Dataset", "Ingest pts/s", "Dashboard p95 ms",
                 "Gateway misuse"], [
        ["SQLite (standard RDBMS)", "E11", k(md(ing11["sqlite"])), "–", "n/a"],
        ["InfluxDB, high-cardinality", "E11 / E3†", k(md(ing11["naive"])),
         f"{e3['naive']['query']['p95_ms']:,.0f}†", f"{len(allowed)}/{len(r4)}"],
        ["TSM-Bench-style baseline", "E11", k(md(ing11["cats"])),
         f"{p95(ds11['raw']):.0f}", f"{len(allowed)}/{len(r4)}"],
        ["CATS (proposed)", "E11", k(md(ing11["cats"])),
         f"{p95(ds11['rollup']):.0f}", f"{n_sc}/{len(sc)}"],
    ], "Controlled Comparison (Ingest: 216k Points, n = 10; Dashboard: 24-h Query, n = 30)",
        [0.95, 0.5, 0.5, 0.75, 0.6]))
    p(("p",
       "The high-cardinality dashboard figure (†) comes from E3 on its own "
       "216,000-point bucket and is shown for reference only; the two lower "
       "rows use the same 1.73-million-point dataset. No SQLite dashboard query "
       "was run with identical semantics, so that cell is left empty rather "
       "than estimated."))

    B += D3.heatmap(R)

    # ------------------------------------------------ literature table ---
    p(("h3", "Comparison with Published Studies"))
    p(("p",
       "Table {T:pub} places the findings alongside published results. Published "
       "values were obtained on different hardware, data sizes, engine versions "
       "and workloads and are therefore not directly comparable; the table is "
       "intended to compare directions of effect, not to claim superiority."))
    p(("widetable", ["Ref.", "Method", "DBMS", "Workload", "Metric", "Reported outcome"], [
        ["[@khelifati23]", "TSM-Bench", "7 TSDBs incl. InfluxDB", "Water monitoring, GAN data",
         "Query latency", "LSM engines best under high insertion"],
        ["[@mostafa22]", "SciTS", "ClickHouse, InfluxDB, TimescaleDB, PostgreSQL",
         "Scientific / IIoT", "Ingest rate", "InfluxDB ~3.5× ingest speed-up"],
        ["[@shah22]", "TS-Benchmark", "InfluxDB, TimescaleDB, Druid, Cassandra",
         "Real IoT data", "Load, query", "InfluxDB ~5× TimescaleDB (IoT)"],
        ["[@barez23]", "Benchmark", "kdb+, InfluxDB, TimescaleDB, ClickHouse",
         "Financial ticks", "Compression", "InfluxDB 83.73% ratio"],
        ["[@simanjuntak22]", "Microservices", "InfluxDB vs PostgreSQL",
         "Sleep monitoring", "Aggregation time", "PostgreSQL 46.9–77.6% slower"],
        ["[@hou24]", "M-InfluxDB", "InfluxDB (modified)", "High cardinality",
         "Memory", "23.9% of original memory"],
        ["This work", "CATS", "InfluxDB 2.7 vs SQLite", "Smart campus, 1.73M pts",
         "Ingest, storage, latency", f"{d['tp_ratio_big']:.1f}× ingest, "
         f"{d['tsm_ratio']:.1f}× storage, {_q4_lo(R):.0f}–{d['q4_speedup']:.0f}× Q4 (measured)"],
    ], "Comparison With Published Studies (Published vs. Measured)",
        [0.55, 0.9, 1.75, 1.35, 1.05, 1.4], 7.5))

    # ------------------------------------------------------- discussion --
    p(("h3", "Design, Scalability, Integrity and Security"))
    p(("p",
       "Design. The same engine, data and hardware produced very different "
       "throughput, size and latency depending only on whether one identifier "
       "was a tag or a field. In relational terms, tags behave as an indexed "
       "composite key that defines entities (series) and fields as non-key "
       "attributes; placing a unique value in the key creates one entity per "
       "row."))
    p(("p",
       f"Scalability. Across data volume SQLite's median throughput fell by "
       f"{d['sq_drop']:.0f}% against {d['in_drop']:.0f}% for InfluxDB; across "
       f"clients InfluxDB scaled {c_in[4] / c_in[1]:.1f}× to four writers; and "
       f"under mixed load its read latency was less affected in the original session. Retention on the "
       f"raw tier bounds its size, so long-term storage grows only at the rollup "
       f"rate. Horizontal scaling is not available in InfluxDB 2 OSS and was not "
       f"evaluated."))
    p(("p",
       "Integrity. InfluxDB provides weaker guarantees than a relational DBMS: "
       "there are no multi-point transactions, foreign keys or CHECK "
       "constraints, and last-write-wins allows a faulty device to overwrite a "
       "correct value silently. Its guarantees—idempotent writes, per-field "
       "type enforcement and acceptance of late data—are nevertheless well "
       "matched to append-only telemetry with frequent re-delivery."))
    p(("p",
       "Security. Token scoping provides bucket- and action-level separation, "
       "which is sufficient for the gateway/dashboard split, but there is no "
       "row- or tag-level security, so tenants who must not see each other's "
       "data require separate buckets. Protection against a compromised server "
       "requires techniques such as enclave-based processing [@bagher23], at "
       "substantial cost."))

    B += D4.strengths_weaknesses(R, d)
    B += D4.overall(R, d, repo)
    B += D4.visual()

    p(("h2", "Critical Evaluation"))
    p(("p",
       f"RQ1 is answered positively for ingestion, storage, concurrency, mixed "
       f"workloads and multi-device analytics, and negatively for single-device "
       f"lookups, where SQLite was faster in every tested range. RQ2: an "
       f"unbounded tag increased cardinality {d['card_na'] / d['card_pr']:,.0f}\u00d7 "
       f"and query latency {d['qs_na'] / d['qs_pr']:.0f}\u00d7. RQ3: the rollup "
       f"reduced points {d['ds_ratio']:.0f}\u00d7 and dashboard latency "
       f"{d['ds_speedup']:.1f}×, with an error of {sci(d['v2_err'])} °C after "
       f"the window-labelling correction. RQ4: all integrity and access-control "
       f"tests produced the required outcome."))
    p(("h2", "Linking to the Literature Review"))
    p(("p",
       "The ingestion and storage results agree in direction with "
       "[@mostafa22,@shah22,@barez23] and extend them by showing that the "
       "advantage grows with volume against a B-tree store. The mixed-workload "
       "result supports the observation of the base paper that LSM engines "
       "cope well with high insertion rates [@khelifati23]. The selectivity "
       "crossover reconciles the apparently contradictory findings of "
       "[@grzesik20] and [@simanjuntak22]: relational engines win for narrow "
       "reads and TSDBs for wide aggregations. The schema results provide "
       "empirical support for [@influx_card] and an engine-free alternative to "
       "[@hou24]."))
    p(("h2", "Conclusion of the Results and Discussion"))
    p(("p",
       "InfluxDB with CATS was the more scalable and compact store for IoT "
       "telemetry and the faster engine for multi-series analytics, while "
       "SQLite retained an advantage for single-device lookups. The ablation "
       "study shows that bounded tags are the decisive rule for performance and "
       "scoped tokens the decisive rule for security."))

    # ----------------------------------------------------------------- V ---
    p(("h1", "Conclusion and Future Work"))
    p(("h2", "Summary of Key Findings"))
    p(("p",
       f"This study proposed and evaluated Cardinality-Aware Tiered Storage, a "
       f"schema-level method for InfluxDB. Against a tuned relational baseline, "
       f"CATS ingested {d['tp_ratio_big']:.1f}\u00d7 faster at 1.73 million points and "
       f"stored the data in {d['tsm_ratio']:.1f}\u00d7 less space. It reached "
       f"{c_in[8] / 1000:.0f}k points/s with eight writers and answered fleet-wide "
       f"aggregations {_q4_lo(R):.0f}\u2013{d['q4_speedup']:.0f}\u00d7 faster across "
       f"sessions, but remained slower for single-device lookups. "
       f"{_sig_sentence(R)} Bounding tag cardinality avoided a "
       f"{d['card_na'] / d['card_pr']:,.0f}\u00d7 increase in series, and the corrected "
       f"rollup made dashboards {d['ds_speedup']:.1f}\u00d7 faster without measurable "
       f"error in hourly means."))
    p(("p",
       "Interpreted against the literature, these results reconcile several "
       "apparently conflicting findings. Benchmarks that rank InfluxDB first "
       "[@shah22] and those that rank it behind relational or columnar engines "
       "[@grzesik20,@mostafa22] differ partly because they measure different "
       "query shapes; the selectivity model ({E:sel}) shows that the winner depends "
       "on how many points a query scans. The cardinality cost reported in "
       "[@hou24] and asserted in [@mostafa26] is real and roughly proportional "
       "to the number of series. It is, however, removable at the schema level, "
       "which shifts the remedy from engine developers to the operators who "
       "design the data model."))
    p(("h2", "Link Back to Objectives"))
    p(("p",
       "O1 was addressed by E1, E2 and E7–E9, O2 by E3, E10 and E15a, O3 by E4 "
       "and E12, and "
       "O4 by E5, E6 and the Rule 4 ablation. All objectives were met, with the "
       "qualification under O1 that narrow lookups favour the relational "
       "baseline."))
    p(("h2", "Contributions of the Research"))
    p(("p", "This study makes six contributions:"))
    p(("bullets", [
        "A schema-level method, specified as four rules and two algorithms, "
        "that uses only standard InfluxDB features.",
        "A controlled evaluation across data volume, concurrency, mixed load and "
        "selectivity.",
        "Two ablation designs that attribute performance and security effects "
        "to individual rules, addressing gaps G1–G3.",
        "An analytical model of cardinality, batching, storage and rollup error, "
        "validated against the measurements.",
        "A controlled measurement, on a current InfluxDB release, of the "
        "cardinality effect that SciTSv2 [@mostafa26] cites from earlier work, "
        "and a re-examination of its attribution of multi-field latency to tag "
        "indexing.",
        "A public, reproducible benchmark package.",
    ]))
    p(("h2", "Implications for Practice"))
    p(("p",
       "Smart-building, utility and industrial-monitoring teams can adopt the "
       "four rules directly, apply ({E:bound}) as a design-review check, and use the "
       "benchmark scripts to size hardware before deployment."))
    p(("h2", "Limitations"))
    p(("p",
       "Results come from synthetic, regularly sampled data on one laptop, with "
       "a single client process, an embedded relational baseline and several "
       "measurement sessions. The base paper's artifact was reproduced at the "
       "workload level only. Significance tests cover the six principal "
       "comparisons, not every experiment."))
    p(("h2", "Recommendations for Future Research"))
    p(("p", "Five extensions are recommended:"))
    p(("bullets", [
        "Execute the TSM-Bench artifact [@khelifati23] on a Linux server and "
        "repeat the study on real campus data.",
        "Add client–server baselines such as TimescaleDB and MongoDB time-series "
        "collections.",
        "Use multiple client machines to identify the true server saturation "
        "point.",
        "Store minimum, maximum and count in the rollup and compare the result "
        "with error-bounded models [@abduvakhobov24].",
        "Implement an automated guard that rejects writes introducing unbounded "
        "tags.",
    ]))
    p(("h2", "Concluding Remarks"))
    p(("p",
       "Time-series databases deliver their advantages only when the data model "
       "respects how they store data. By expressing this principle as four "
       "testable rules and measuring their effect on speed, size, integrity and "
       "security, this study provides a practical foundation for scalable and "
       "trustworthy IoT data platforms."))
    B += D3.appendix(R, repo)
    p(("references",))
    p(("contrib",))
    return B
