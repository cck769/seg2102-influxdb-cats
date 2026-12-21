"""Draft-3 additions: descriptive results, parameter sensitivity, statistical
validation, incremental ablation, multi-metric heatmap and appendix."""
import statistics as st

md = st.median


def k(x):
    return f"{x / 1000:,.1f}k"


def pfmt(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def holm(pvals):
    """Holm-Bonferroni adjusted p-values (same order as input)."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj, run = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvals[i]))
        adj[i] = run
    return adj


# ---------------------------------------------------------------- blocks --
def descriptive(R):
    e = R["e14_dataset"]
    D = e["describe"]
    h = e["hourly_mean"]
    B = []
    p = B.append
    p(("h3", "Descriptive Results"))
    p(("p",
       f"Table {{T:desc}} profiles the workload used in all experiments: {e['points']:,} "
       f"readings from {e['devices']} devices over one simulated day "
       f"({e['values']:,} stored values). Fig. {{F:data}} shows the hourly campus means. "
       f"All four signals follow the occupancy window (08:00–18:00, shaded). "
       f"Mean CO₂ rises from {min(h['co2']):.0f} ppm at night to "
       f"{max(h['co2']):.0f} ppm during the day, power from {min(h['power']):.0f} W "
       f"to {max(h['power']):.0f} W, and temperature from {min(h['temp']):.2f} "
       f"°C to {max(h['temp']):.2f} °C, while humidity falls. Values change "
       f"slowly between consecutive 10 s samples, which is the property that "
       f"delta and XOR encodings exploit [@pelkonen15,@liakos22], and the regular "
       f"sampling interval favours delta-of-delta timestamp encoding. The step "
       f"changes at 08:00 and 18:00 are a simplification of real occupancy, "
       f"which is discussed as a limitation."))
    rows = [[lab, f"{D[k_]['mean']:.2f}", f"{D[k_]['sd']:.2f}", f"{D[k_]['min']:.2f}",
             f"{D[k_]['p50']:.2f}", f"{D[k_]['max']:.2f}"]
            for k_, lab in (("temp", "Temperature (°C)"), ("hum", "Humidity (%)"),
                            ("co2", "CO₂ (ppm)"), ("power", "Power (W)"))]
    p(("table", ["Field", "Mean", "SD", "Min", "Median", "Max"], rows,
       "Descriptive Statistics of the Workload (1,728,000 Readings)",
       [1.0, 0.45, 0.45, 0.45, 0.5, 0.45]))
    p(("fig", "fig8_dataset.png",
       "Hourly campus means of the four fields (shaded: occupancy window)."))
    return B


def sensitivity(R):
    e = R["e12_sensitivity"]
    b, r = e["batch"], e["rollup"]
    best = max(b, key=lambda x: md(x["pts_per_s"]))
    b5k = next(x for x in b if x["batch"] == 5000)
    b100 = next(x for x in b if x["batch"] == 100)
    r1m = next(x for x in r if x["every"] == "1m")
    r1h = next(x for x in r if x["every"] == "1h")
    B = []
    p = B.append
    p(("h3", "Parameter Sensitivity (Tuning of CATS)"))
    p(("p",
       f"CATS has two tunable parameters: the write batch size (Rule 2a) and the "
       f"rollup interval (Rule 3). Table {{T:batch}} and Fig. {{F:batch}} sweep the batch size from "
       f"100 to 20,000 points per request (216,000 points, median of three runs). "
       f"Throughput rose from {k(md(b100['pts_per_s']))} points/s at 100 to "
       f"{k(md(b5k['pts_per_s']))} at 5,000, and the highest median was "
       f"{k(md(best['pts_per_s']))} at {best['batch']:,}. Small batches are dominated "
       f"by per-request HTTP and parsing cost; beyond a few thousand points the "
       f"curve flattens because the engine, not the request rate, becomes the "
       f"limit. The default of 5,000 lies on this plateau while keeping each "
       f"request small enough to be retried cheaply after a network failure, "
       f"which matters for the idempotent re-delivery of Algorithm 1 (lines 10\u201312)."))
    p(("fig", "fig10_batch.png",
       "Batch-size sensitivity of ingestion throughput (median; band: min–max) with the fitted model ({E:batch})."))
    rows = [[f"{x['batch']:,}", k(md(x["pts_per_s"])), k(min(x["pts_per_s"])),
             k(max(x["pts_per_s"])), f"{md(x['pts_per_s']) / md(b5k['pts_per_s']):.2f}"]
            for x in b]
    p(("table", ["Batch size", "Median pts/s", "Min", "Max", "Relative to 5,000"],
       rows, "Batch-Size Sensitivity (E12, 216,000 Points, n = 3)",
       [0.65, 0.7, 0.6, 0.6, 0.75]))
    lat = [x["median_ms"] for x in r]
    p(("p",
       f"Table {{T:roll}} and Fig. {{F:roll}} sweep the rollup interval from 30 s "
       f"to 1 h for the 24-hour dashboard. Storage falls almost in proportion to "
       f"the interval, from {r[0]['tsm_mb']:.2f} MB at 30 s to {r1h['tsm_mb']:.3f} MB "
       f"at 1 h. Latency, in contrast, varied only between {min(lat):.0f} and "
       f"{max(lat):.0f} ms without a monotonic trend. Every rollup query returns "
       f"the same 4,800 rows and is dominated by the fixed overhead measured by "
       f"Q0, so the latency benefit of a rollup therefore saturates at "
       f"short intervals. The hourly mean is exact at every interval (maximum "
       f"error {max(x['max_err_mean'] for x in r):.1e} \u00b0C) because the mean "
       f"is decomposable. The hourly maximum is not: computed from rolled-up "
       f"means it underestimates the true maximum by {r[0]['max_err_max']:.2f} "
       f"\u00b0C even at 30 s, rising to {r1h['max_err_max']:.2f} \u00b0C at 1 h. "
       f"Inspection showed that the error is driven by a one-sample transient: the "
       f"occupancy model switches on inclusively at 18:00:00, producing a single "
       f"elevated reading per device that any averaging window smooths away. "
       f"This is exactly the kind of short event that alerting depends on, so "
       f"the interval alone cannot bound the error of non-decomposable "
       f"aggregates. The one-minute default (storage {r1m['tsm_mb']:.2f} MB) is "
       f"retained for means, and the rollup task should additionally store "
       f"max() and min() for each window where extremes are monitored."))
    p(("fig", "fig11_rollup.png",
       "Rollup-interval trade-off: storage, dashboard latency and error of the hourly maximum."))
    rows = [[x["every"], f"{x['tsm_mb']:.2f}", f"{x['median_ms']:.0f}",
             f"{x['p95_ms']:.0f}", f"{x['max_err_mean']:.1e}", f"{x['max_err_max']:.3f}"]
            for x in r]
    p(("table", ["Interval", "TSM MB", "Median ms", "p95 ms", "Mean error °C",
                 "Max error °C"], rows,
       "Rollup-Interval Sensitivity (E12, 24-h Dashboard, Temperature)",
       [0.5, 0.5, 0.55, 0.5, 0.65, 0.6]))
    return B


def _nonsig_text(nonsig, ing):
    if not nonsig:
        return ""
    return (f"The exception is {', '.join(nonsig)}: at 216,000 points the "
            f"median ratio was {ing['median_ratio']:.2f} but its confidence "
            f"interval ({ing['ratio_ci95'][0]:.2f}\u2013{ing['ratio_ci95'][1]:.2f}) "
            f"includes 1, so no ingestion advantage over SQLite can be claimed at "
            f"this size. This agrees with E1, where the gap was smallest at "
            f"216,000 points and widened only as SQLite's B-tree outgrew the page "
            f"cache; repeating the trials at 1.73 million points (about 15 min per "
            f"SQLite run) was outside the available time. ")


def statistics_section(R):
    e = R["e11_significance"]
    comps = [
        ("CATS vs SQLite", "Ingest pts/s", e["ingest_216k"]["cats_vs_sqlite"], True),
        ("CATS vs high-card.", "Ingest pts/s", e["ingest_216k"]["cats_vs_naive"], True),
        ("InfluxDB vs SQLite", "Q3 ms", e["Q3_latency_ms"]["influx_vs_sqlite"], False),
        ("InfluxDB vs SQLite", "Q4 ms", e["Q4_latency_ms"]["influx_vs_sqlite"], False),
        ("InfluxDB vs SQLite", "Q1 ms", e["Q1_latency_ms"]["influx_vs_sqlite"], False),
        ("Rollup vs raw", "Dashboard ms", e["dashboard_latency_ms"]["rollup_vs_raw"], False),
    ]
    adj = holm([c[2]["np_p"] for c in comps])
    B = []
    p = B.append
    p(("h3", "Statistical Validation"))
    desc_rows = []
    for name, metric, c, higher in comps:
        desc_rows.append([name, metric, f"{c['n_a']}/{c['n_b']}",
                          f"{c['mean_a']:,.1f} ± {c['sd_a']:,.1f}",
                          f"{c['mean_b']:,.1f} ± {c['sd_b']:,.1f}"])
    sig_rows = []
    nsig = 0
    for (name, metric, c, higher), pa in zip(comps, adj):
        sig = pa < 0.05
        nsig += sig
        sig_rows.append([f"{name} ({metric})", c["np_test"].split()[0], pfmt(c["t_p"]),
                         pfmt(c["np_p"]), pfmt(pa),
                         f"{c['median_ratio']:.2f} [{c['ratio_ci95'][0]:.2f}, {c['ratio_ci95'][1]:.2f}]",
                         f"{c['cohen_d']:+.1f}", "Yes" if sig else "No"])
    nonsig = [f"{n} ({m})" for (n, m, c, h), pa in zip(comps, adj) if pa >= 0.05]
    q1 = e["Q1_latency_ms"]["influx_vs_sqlite"]
    ing = e["ingest_216k"]["cats_vs_sqlite"]
    q4 = e["Q4_latency_ms"]["influx_vs_sqlite"]
    ds = e["dashboard_latency_ms"]["rollup_vs_raw"]
    p(("p",
       "To establish that the main differences are not caused by run-to-run "
       "noise, the key comparisons were repeated as independent trials. Each "
       "method was ingested ten times, with the systems interleaved within each "
       "round to spread laptop drift evenly. Each query was executed thirty "
       "times, alternating the two systems within each iteration. Table "
       "{T:trials} reports mean ± SD, and Fig. {F:box} shows the distributions. "
       "Throughput samples are independent, so Welch's t-test and the "
       "Mann–Whitney U test were applied. Query samples are paired by "
       "iteration, so the paired t-test and the Wilcoxon signed-rank test were "
       "applied. Because six comparisons were "
       "made, the non-parametric p-values were adjusted with the Holm–Bonferroni "
       "method at α = 0.05. Effect sizes are reported as Cohen's d and as the "
       "ratio of medians with a 95% bootstrap confidence interval (5,000 "
       "resamples)."))
    p(("table", ["Comparison", "Metric", "n", "Proposed (mean ± SD)",
                 "Baseline (mean ± SD)"], desc_rows,
       "Repeated-Trial Results (E11, Mean ± SD)", [1.6, 1.0, 0.6, 1.9, 1.9], 7.5, "wide"))
    p(("p",
       f"Table {{T:sig}} shows that {nsig} of the {len(comps)} comparisons remain "
       f"significant after correction. {_nonsig_text(nonsig, ing)}CATS ingested {ing['median_ratio']:.2f}× "
       f"as many points/s as SQLite (95% CI {ing['ratio_ci95'][0]:.2f}–"
       f"{ing['ratio_ci95'][1]:.2f}, d = {ing['cohen_d']:+.1f}); InfluxDB's Q4 "
       f"latency was {q4['median_ratio']:.3f} of SQLite's (CI "
       f"{q4['ratio_ci95'][0]:.3f}–{q4['ratio_ci95'][1]:.3f}); and the rollup "
       f"answered the dashboard in {ds['median_ratio']:.2f} of the raw-data time "
       f"(CI {ds['ratio_ci95'][0]:.2f}–{ds['ratio_ci95'][1]:.2f}). The Q1 "
       f"comparison is also significant but in the opposite direction: InfluxDB "
       f"took {q1['median_ratio']:.0f}× as long as SQLite for a single-device "
       f"lookup, which confirms the weakness reported in Section {{S:Query Latency}} rather "
       f"than an artefact of noise. A ratio above 1 favours the proposed side "
       f"for throughput and the baseline side for latency."))
    p(("table", ["Comparison", "Test", "t p", "Non-param. p", "Holm p",
                 "Median ratio [95% CI]", "Cohen d", "Sig."], sig_rows,
       "Significance Tests (Holm–Bonferroni, α = 0.05)",
       [1.5, 0.95, 0.65, 0.8, 0.65, 1.45, 0.6, 0.4], 7.5, "wide"))
    p(("fig", "fig9_box.png",
       "Distributions of repeated trials: ingestion (n = 10), Q4 and dashboard latency (n = 30)."))
    return B


def incremental(R):
    e = R["e13_incremental"]
    s0 = e[0]
    v2 = R["e4v2_downsampling"]
    abl = R["e10_ablation"]
    allc = abl["- Rule 4 (all-access token on gateway)"]["actions"]
    sc = R["e10b_scoped_gateway"]
    mis = lambda d: sum(1 for c in d.values() if 200 <= int(c) < 300)
    rows = []
    for x in e:
        rows.append([x["stage"], x["desc"], k(md(x["pts_per_s"])),
                     f"{md(x['pts_per_s']) / md(s0['pts_per_s']):.1f}×",
                     f"{x['tsm_mb']:.1f}" if x["tsm_mb"] > 0 else "n/m",
                     f"{x['query_ms']:,.0f}", f"{mis(allc)}/4"])
    last = e[-1]
    rows.append(["S4", "+ Rule 3 rollup (24-h dashboard)", k(md(last["pts_per_s"])),
                 f"{md(last['pts_per_s']) / md(s0['pts_per_s']):.1f}×",
                 f"{v2['tsm_ds_mb']:.1f}‡",
                 f"{v2['latency']['downsampled_v2']['median_ms']:.0f}‡", f"{mis(allc)}/4"])
    rows.append(["S5", "+ Rule 4 scoped tokens = CATS", k(md(last["pts_per_s"])),
                 f"{md(last['pts_per_s']) / md(s0['pts_per_s']):.1f}×",
                 f"{v2['tsm_ds_mb']:.1f}‡",
                 f"{v2['latency']['downsampled_v2']['median_ms']:.0f}‡", f"{mis(sc)}/4"])
    B = []
    p = B.append
    p(("p",
       f"Table {{T:inc}} complements the leave-one-out view with a cumulative "
       f"ablation in which the rules are added one at a time, starting from a "
       f"configuration that violates all of them (S0). Stage S1 (bounded tags) "
       f"changed the hourly query from {s0['query_ms']:,.0f} ms to "
       f"{e[1]['query_ms']:,.0f} ms; S2 (batching) raised throughput from "
       f"{k(md(e[1]['pts_per_s']))} to {k(md(e[2]['pts_per_s']))} points/s; and S3 "
       f"(second precision) reduced compressed data from {e[2]['tsm_mb']:.1f} to "
       f"{e[3]['tsm_mb']:.1f} MB. From S0 to S3, throughput rose "
       f"{md(last['pts_per_s']) / md(s0['pts_per_s']):.1f}\u00d7 and the query "
       f"became {s0['query_ms'] / last['query_ms']:.0f}\u00d7 faster. S4 and S5 "
       f"(marked ‡) take their values from the one-day rollup measurement and "
       f"the token tests, because the rollup benefit only appears on long ranges "
       f"and the token rule changes security rather than speed. Every stage "
       f"improved its target metric substantially; S3 also changed throughput "
       f"by {(md(e[3]['pts_per_s']) / md(e[2]['pts_per_s']) - 1) * 100:+.0f}% and the "
       f"query by {e[3]['query_ms'] - e[2]['query_ms']:+.0f} ms, differences of the "
       f"same size as run-to-run variation (Table {{T:batch}})."))
    p(("table", ["Stage", "Configuration", "Ingest pts/s", "vs S0", "TSM MB",
                 "Query ms", "Misuse"], rows,
       "Cumulative Ablation of CATS (E13, 216,000 Points; ‡ = 1-Day Rollup)",
       [0.5, 2.6, 0.8, 0.55, 0.65, 0.7, 0.55], 7, "wide"))
    return B


def heatmap(R):
    return [
        ("p",
         "Fig. {F:heat} summarises all methods across six metrics on one view. Cells "
         "are shaded within each column from worst (light) to best (dark), with "
         "the measured value printed; dashes mark metrics that were not measured "
         "for a method rather than estimated. SQLite is best on single-device "
         "lookup (Q1) and worst on fleet-wide aggregation and storage; the "
         "high-cardinality configuration is worst on ingestion and dashboard "
         "latency; and CATS (outlined) is best or tied-best on every metric "
         "except Q1."),
        ("fig", "fig12_heatmap.png",
         "Multi-metric comparison of all methods (shading normalised per column; CATS outlined)."),
    ]


def appendix(R, repo):
    e11 = R["e11_significance"]
    ing = e11["ingest_216k"]["samples"]
    above = sum(1 for a, b in zip(ing["cats"], ing["sqlite"]) if a > b)
    B = []
    p = B.append
    p(("appendix", "Appendix"))
    p(("h2", "Run Stability and Radar View"))
    p(("p",
       f"Fig. A1 plots each of the ten independent ingestion runs of E11. CATS "
       f"exceeded SQLite in {above} of 10 runs and the high-cardinality schema in "
       f"every run, and no method showed a monotonic drift across runs, which "
       f"supports treating the runs as independent samples. Fig. A2 is a radar "
       f"view of the TSM-Bench-style baseline against CATS on the five metrics "
       f"measured for both. The two coincide on ingestion, storage and query "
       f"metrics, and CATS dominates on dashboard latency and misuse prevention, "
       f"the dimensions contributed by Rules 3 and 4."))
    p(("figA", "figA1_runs.png", "Fig. A1. Throughput of each independent ingestion run (E11)."))
    p(("figA", "figA2_radar.png",
       "Fig. A2. Radar comparison of the TSM-Bench-style baseline and CATS (outer = better)."))
    p(("h2", "Submitted Code and Data"))
    p(("p",
       f"All code and raw results are in the public repository {repo}. "
       f"common.py contains the workload generator (seed 2102) and the InfluxDB "
       f"HTTP helpers. bench.py runs E1–E6, storage_detail.py the storage "
       f"decomposition, bench2.py E4v2 and E7–E10, bench3.py E11–E14 and "
       f"bench4.py E15. make_figures.py and build_report.py regenerate every "
       f"figure, table and number in this report from results/*.json, and "
       f"make_dashboard.py and fig_dashboard.py create and "
       f"render the dashboard of Fig. A3. "
       f"No external dataset is required, and no credentials other than local "
       f"test values are stored."))
    p(("h2", "InfluxDB Monitoring Dashboard"))
    p(("p",
       "A dashboard named CATS Smart-Campus Monitor was created in the "
       "InfluxDB 2.7 web interface through its API (make_dashboard.py). Fig. A3 "
       "shows its eight cells, rendered by executing each cell's stored Flux "
       "query against the server (fig_dashboard.py), because the evaluation "
       "browser could not register the service worker that the web interface "
       "uses to display query results. Four single-stat cells (stored readings, series "
       "cardinality, campus mean temperature and peak CO₂) sit above four "
       "time-series cells. Three cells show mean temperature, CO₂ and total "
       "power per building from the one-minute rollup tier, and the fourth "
       "shows the raw 10 s temperature of one device. The dashboard "
       "demonstrates the intended use of the two tiers: fleet-wide panels read the compact rollup, and drill-down "
       "panels read raw data for a single series."))
    p(("figA", "figA3_dashboard.png",
       "Fig. A3. CATS Smart-Campus Monitor dashboard (cells rendered from their stored Flux queries)."))
    return B
