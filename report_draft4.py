"""Draft-4 additions: analytical model (fitted to measurements), E15 results
addressing SciTSv2's limitations, separate strengths / weaknesses relative
to existing solutions, overall discussion and visual-representation text."""
import json
import os
import statistics as st

import numpy as np

md = st.median


def k(x):
    return f"{x / 1000:,.1f}k"


def linfit(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    A = np.vstack([np.ones_like(x), x]).T
    (a, b), *_ = np.linalg.lstsq(A, y, rcond=None)
    pred = a + b * x
    ss_res = float(((y - pred) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return float(a), float(b), (1 - ss_res / ss_tot) if ss_tot else 1.0


# ------------------------------------------------------------ analytical --
def model_numbers(R):
    out = {}
    # (A) batching model: 1/theta = t_{p} + t_{r} / B
    b = R["e12_sensitivity"]["batch"]
    B_ = [x["batch"] for x in b]
    inv = [1 / md(x["pts_per_s"]) for x in b]
    tp, tr, r2 = linfit([1 / v for v in B_], inv)
    out["batch"] = {"t_point_us": tp * 1e6, "t_req_ms": tr * 1e3, "r2": r2,
                    "plateau": 1 / tp if tp > 0 else float("nan")}
    # (B) storage linearity
    sd = R["storage_detail"]["e1"]
    bpv = [x["bytes_per_value_tsm"] for x in sd]
    out["bpv_mean"], out["bpv_cv"] = st.mean(bpv), st.stdev(bpv) / st.mean(bpv)
    # (C) cardinality model from E15a
    a = [r for r in R["e15a_cardinality"] if r["m"] is not None]
    S = [r["series"] for r in a]
    Tf = [md(r["fleet_ms"]) for r in a]
    la, pexp, r2c = linfit(np.log10(S), np.log10(Tf))
    hi = [(s_, t_) for s_, t_ in zip(S, Tf) if s_ >= 2000]
    _, phi, r2hi = linfit(np.log10([h[0] for h in hi]), np.log10([h[1] for h in hi]))
    tsm = [r["tsm_mb"] for r in a]
    m0, ms, r2s = linfit(S, tsm)
    out["card"] = {"p": pexp, "r2": r2c, "p_hi": phi, "r2_hi": r2hi,
                   "bytes_per_series": ms * 1e6, "r2_tsm": r2s}
    # (D) selectivity model from E9: T = T0 + k * points scanned
    e9 = R["e9_selectivity"]
    pts = [r["points_scanned"] for r in e9]
    ti0, ki, r2i = linfit(pts, [r["influx"]["median_ms"] for r in e9])
    ts0, ks, r2s9 = linfit(pts, [r["sqlite"]["median_ms"] for r in e9])
    multi = sorted((r for r in e9 if r["devices"] >= 10), key=lambda r: r["points_scanned"])
    sq_win = [r["points_scanned"] for r in multi
              if r["sqlite"]["median_ms"] <= r["influx"]["median_ms"]]
    in_win = [r["points_scanned"] for r in multi
              if r["influx"]["median_ms"] < r["sqlite"]["median_ms"]]
    out["sel"] = {"influx_us_per_pt": ki * 1e3, "influx_r2": r2i,
                  "sqlite_us_per_pt": ks * 1e3, "sqlite_r2": r2s9,
                  "sq_last": max(sq_win) if sq_win else 0,
                  "in_first": min(in_win) if in_win else 0}
    return out


def analytical(R):
    m = model_numbers(R)
    bt, cd, sl = m["batch"], m["card"], m["sel"]
    roll = R["e12_sensitivity"]["rollup"]
    B = []
    p = B.append
    p(("h2", "Analytical Model and Mathematical Validation"))
    p(("p",
       "Before presenting the measurements, this subsection derives simple "
       "models of the four effects that CATS targets and fits them to the "
       "measured data. Agreement between model and measurement supports the "
       "explanation of the results, and the fitted coefficients make the "
       "results transferable to other deployment sizes."))
    p(("h3", "Cardinality Bound"))
    p(("p",
       "Let a measurement have tag keys T with domains dom(t). The number of "
       "series S is bounded by ({E:bound}). If an additional tag takes m "
       "distinct values per device, and D is the number of devices, then"))
    p(("math", "dm"))
    p(("p",
       "An identifier that is unique per reading (m equal to the readings per "
       "device) therefore makes S grow linearly with the data volume. Under "
       "Rule 1 the identifier is a field, so m = 1 and S = D = 200 regardless "
       "of volume. The measured cardinality matched ({E:dm}) exactly in every "
       "configuration of E15a (Table {T:card})."))
    p(("h3", "Latency and Storage as Functions of Cardinality"))
    p(("p",
       "InfluxDB keeps one index entry and one block chain per series. Storage "
       "B should therefore grow linearly with S, and query latency T should "
       "follow a power law whose exponent p distinguishes polynomial from "
       "exponential growth:"))
    p(("math", "card"))
    p(("p",
       f"Here B\u2080 is the size at the minimum cardinality, \u03b2 the bytes added per "
       f"series, and a a scale constant. A least-squares fit to E15a gives "
       f"\u03b2 = {cd['bytes_per_series']:.0f} bytes per additional series "
       f"(R\u00b2 = {cd['r2_tsm']:.3f}), roughly the cost of one block header plus "
       f"one index entry. A log\u2013log fit of latency gives p = {cd['p']:.2f} "
       f"(R\u00b2 = {cd['r2']:.3f}) over the whole range and p = {cd['p_hi']:.2f} "
       f"above 2,000 series, where the fixed query overhead no longer dominates. "
       f"An exponent near one means that latency grows roughly in proportion to "
       f"the number of series, polynomially rather than exponentially."))
    p(("h3", "Batching Throughput Model"))
    p(("p",
       "Let each request cost t_{r} regardless of its size and each point cost "
       "t_{p}. The throughput \u0398 for batch size B then satisfies"))
    p(("math", "batch"))
    p(("p",
       f"so \u0398 approaches 1/t_{{p}} as B grows. Fitting ({{E:batch}}) to the batch "
       f"sweep of E12 gives t_{{r}} = {bt['t_req_ms']:.1f} ms per request and "
       f"t_{{p}} = {bt['t_point_us']:.1f} \u00b5s per point (R\u00b2 = {bt['r2']:.3f}), so "
       f"the predicted ceiling is {k(bt['plateau'])} points/s. At B = 100 the "
       f"request term dominates ({bt['t_req_ms'] / 100 * 1000:.0f} \u00b5s per point "
       f"against {bt['t_point_us']:.1f} \u00b5s), which explains the 91% loss in the "
       f"ablation. At B = 5,000 it falls to {bt['t_req_ms'] / 5000 * 1000:.1f} \u00b5s, "
       f"close to the plateau. This agrees with SciTSv2's observation that "
       f"InfluxDB saturates at batch sizes of about 15,000 [@mostafa26]."))
    p(("h3", "Storage Linearity"))
    p(("p",
       f"Across the four data volumes of E1, the compressed data occupied "
       f"b = {m['bpv_mean']:.2f} bytes per stored value ({{E:bpv}}) with a "
       f"coefficient of variation of {m['bpv_cv'] * 100:.1f}%. Storage under CATS "
       f"is therefore linear in volume, B \u2248 {m['bpv_mean']:.2f}\u00b7N\u00b7V bytes "
       f"plus the fixed series file, which lets operators size disks from the "
       f"expected ingestion rate."))
    p(("h3", "Selectivity Model"))
    p(("p",
       "Query time is modelled as a fixed cost T\u2080 plus a marginal cost \u03ba "
       "per point scanned, P:"))
    p(("math", "sel"))
    p(("p",
       f"Fitting ({{E:sel}}) to E9 gives \u03ba = {sl['influx_us_per_pt']:.2f} \u00b5s "
       f"per point for InfluxDB and {sl['sqlite_us_per_pt']:.2f} \u00b5s per point for "
       f"SQLite (R\u00b2 = {sl['influx_r2']:.2f} and {sl['sqlite_r2']:.2f}). InfluxDB's "
       f"marginal cost is {sl['sqlite_us_per_pt'] / sl['influx_us_per_pt']:.0f}\u00d7 lower "
       f"because it reads only the requested field columns, but it pays a fixed "
       f"overhead of about 20 ms (Q0). SQLite's single-device queries do not "
       f"follow the linear model, because the clustered primary key reaches one "
       f"device's rows directly; the fit is therefore used only for the marginal "
       f"costs. Empirically, for multi-device queries SQLite was at least as "
       f"fast up to {sl['sq_last']:,} points scanned, and InfluxDB was faster from "
       f"{sl['in_first']:,} points. This locates the crossover reported in "
       f"Section {{S:Query Selectivity}}."))
    p(("h3", "Exactness of the Rollup (Proof)"))
    p(("p",
       "Proposition 1. Let an hour be partitioned into k windows of equal "
       "length, each holding n readings x\u1d62\u2c7c, and let m\u1d62 be the mean of "
       "window i. Then the mean of the window means equals the hourly mean:"))
    p(("math", "prop1"))
    p(("p",
       "Proof. Each window mean is m\u1d62 = (1/n)\u03a3\u2c7c x\u1d62\u2c7c. Substituting "
       "it into the left-hand side of ({E:prop1}) gives (1/k)\u03a3\u1d62(1/n)\u03a3\u2c7c "
       "x\u1d62\u2c7c = (1/kn)\u03a3\u1d62\u03a3\u2c7c x\u1d62\u2c7c, which is the hourly mean. \u220e "
       "The proof requires every window to be assigned to the hour that "
       "contains it. This holds only when windows are stamped with their start "
       "(timeSrc = \"_start\"); stamping with the end moves the last window into "
       "the next hour, which caused the 0.024 \u00b0C error of the first "
       "implementation."))
    p(("p", "Proposition 2. The maximum cannot be recovered from window means:"))
    p(("math", "prop2"))
    p(("p",
       f"Equality in ({{E:prop2}}) holds only if every reading in the window "
       f"containing the maximum equals that maximum. A single transient above "
       f"the window mean is therefore lost. E12 confirms this: the hourly maximum "
       f"computed from rollups underestimated the true maximum by "
       f"{roll[0]['max_err_max']:.2f}\u2013{roll[-1]['max_err_max']:.2f} \u00b0C, "
       f"while the hourly mean stayed exact at every interval."))
    return B


# ------------------------------------------------------------------ E15 --
def _pivot_phrase(r):
    dlt = md(r["influx_pivot_ms"]) - md(r["influx_all_ms"])
    if dlt < 0:
        return (f"reduced the 24-field latency by {-dlt:.0f} ms, because one wide "
                f"row per timestamp is cheaper to encode as CSV than one row per value.")
    return f"added {dlt:.0f} ms at 24 fields."

def e15(R):
    a = R["e15a_cardinality"]
    b = R["e15b_fields"]
    c = R["e15c_realism"]
    cats = next(r for r in a if r["m"] is None)
    tagged = [r for r in a if r["m"] is not None]
    worst = tagged[-1]
    b1, b24 = b[0], b[-1]
    per_val = [md(r["influx_all_ms"]) / r["values_returned"] * 1000 for r in b]
    sq_per_val = [md(r["sqlite_ms"]) / r["values_returned"] * 1000 for r in b]
    B = []
    p = B.append
    p(("h3", "Addressing the Limitations of SciTSv2"))
    p(("p",
       "SciTSv2 [@mostafa26] is the most recent benchmark of InfluxDB and the "
       "closest to this study. Section II identified three limitations. First, "
       "its claim that latency grows with cardinality is not measured. Second, "
       "its “exponential” latency growth for multi-field reads is attributed "
       "to tag indexing without checking whether it simply follows the result "
       "size. Third, its random 32-bit integer values may not reflect the "
       "compressibility of real sensor data. Experiment E15 tested each "
       "limitation on InfluxDB 2.7.11, which is newer than the 2.1.1 release "
       "used in SciTSv2."))
    rows = []
    for r in a:
        lab = ("CATS (identifier as field)" if r["m"] is None else
               f"Extra tag, {r['m']:,} value" + ("" if r["m"] == 1 else "s"))
        rows.append([lab, f"{r['series']:,}", k(md(r["pts_per_s"])),
                     f"{r['tsm_mb']:.1f}", f"{max(r['peak_rss_mb']):.0f}",
                     f"{md(r['fleet_ms']):,.0f}", f"{md(r['one_device_ms']):,.0f}"])
    p(("p",
       f"Cardinality (L1). Table {{T:card}} and Fig. {{F:e15}}a hold the data "
       f"fixed at 216,000 points and vary only an extra tag. Latency of the "
       f"fleet-wide query grew from {md(tagged[0]['fleet_ms']):.0f} ms at "
       f"{tagged[0]['series']:,} series to {md(worst['fleet_ms']):,.0f} ms at "
       f"{worst['series']:,} series, throughput fell from "
       f"{k(md(tagged[0]['pts_per_s']))} to {k(md(worst['pts_per_s']))} points/s and "
       f"compressed data grew from {tagged[0]['tsm_mb']:.1f} to {worst['tsm_mb']:.1f} MB. "
       f"This confirms the claim that SciTSv2 cites but does not itself measure, and "
       f"({{E:card}}) describes the growth as approximately linear in S. Storing the identifier as a "
       f"field (CATS Rule 1) kept S at {cats['series']} and the fleet query at "
       f"{md(cats['fleet_ms']):.0f} ms with no loss of information; the two "
       f"200-series configurations ({md(tagged[0]['fleet_ms']):.0f} and "
       f"{md(cats['fleet_ms']):.0f} ms) differ only by the variation of the fixed "
       f"query overhead. The cardinality "
       f"cost is therefore a property of the schema rather than an unavoidable "
       f"property of the engine."))
    p(("table", ["Configuration", "Series", "Ingest pts/s", "TSM MB", "Peak RSS MB",
                 "Fleet ms", "1-device ms"], rows,
       "Cardinality Sweep at 216,000 Points (E15a, Median)",
       [1.35, 0.75, 0.8, 0.6, 0.75, 0.65, 0.75], 7.5, "wide"))
    brow = []
    for r, pv, spv in zip(b, per_val, sq_per_val):
        brow.append([r["fields"], f"{r['values_returned']:,}",
                     f"{md(r['influx_all_ms']):.1f}", f"{md(r['influx_one_ms']):.1f}",
                     f"{md(r['influx_pivot_ms']):.1f}", f"{md(r['sqlite_ms']):.1f}",
                     f"{pv:.2f}", f"{spv:.3f}"])
    growth = md(b24["influx_all_ms"]) / md(b1["influx_all_ms"])
    vgrowth = b24["values_returned"] / b1["values_returned"]
    p(("p",
       f"Fields per point (L2). Table {{T:fields}} and Fig. {{F:e15}}b repeat "
       f"SciTSv2's Q1-B (raw values of all fields of ten devices over one hour) "
       f"for 1–24 fields. InfluxDB latency rose {growth:.1f}×, from "
       f"{md(b1['influx_all_ms']):.1f} to {md(b24['influx_all_ms']):.1f} ms, while the "
       f"number of returned values rose {vgrowth:.0f}\u00d7, so the cost per "
       f"returned value fell from {per_val[0]:.2f} to {per_val[-1]:.2f} µs. The "
       f"growth is therefore linear or sub-linear in the result size and is "
       f"explained by encoding and transferring more values, not by tag "
       f"indexing, which is identical for every field count. Projecting only "
       f"the field that is needed (Q1-A) kept the latency between "
       f"{min(md(r['influx_one_ms']) for r in b):.1f} and "
       f"{max(md(r['influx_one_ms']) for r in b):.1f} ms for every field count. "
       f"Pivoting to wide rows, the shape a relational client expects, "
       f"{_pivot_phrase(b24)} "
       f"SQLite returned the same wide rows in {md(b1['sqlite_ms']):.1f}–"
       f"{md(b24['sqlite_ms']):.1f} ms. The practical remedy is to query only the "
       f"fields a panel needs, which the CATS dashboards already do."))
    p(("table", ["Fields", "Values", "Influx all ms", "Influx 1 field ms",
                 "Influx pivot ms", "SQLite ms", "Influx µs/value",
                 "SQLite µs/value"], brow,
       "Fields-per-Point Sweep, SciTSv2 Q1-B (E15b, Median of 15)",
       [0.5, 0.65, 0.8, 0.9, 0.85, 0.7, 0.85, 0.85], 7.5, "wide"))
    s, rnd = c["sensor"], c["random"]
    ratio = rnd["bytes_per_value"] / s["bytes_per_value"]
    p(("p",
       f"Data realism (L3). Storing the same 4-field, 6-hour workload as "
       f"sensor-like floats occupied {s['bytes_per_value']:.2f} bytes per value, "
       f"against {rnd['bytes_per_value']:.2f} bytes for the uniform random 32-bit "
       f"integers used by SciTSv2, a difference of only {(ratio - 1) * 100:.0f}%. "
       f"The concern is therefore not confirmed for noisy floating-point sensors: "
       f"measurement noise in the low-order digits limits XOR-based compression "
       f"almost as much as randomness does, which is the observation that "
       f"motivated Elf [@li23elf]. The smoother main workload of E1 compressed "
       f"to 5.39 bytes per value, so data realism affects storage results "
       f"moderately rather than decisively."))
    p(("fig", "fig13_scitsv2.png",
       "E15: (a) latency vs. series cardinality (log–log); (b) Q1-B latency vs. fields per point."))
    return B


# -------------------------------------------------- comparative analysis --
def metrics_considered():
    return [("p",
             "The comparison uses the metrics defined in Section "
             "{S:Evaluation Metrics}. Performance is measured by ingestion "
             "throughput ({E:thr}) and its scaling with volume and clients, "
             "storage per value ({E:bpv}), and median and p95 latency ({E:p95}) "
             "for narrow and wide queries; all speed-ups are oriented as in "
             "({E:speed}), so that values above 1 favour CATS. Resource use is "
             "measured by CPU, memory and series cardinality, accuracy by the "
             "rollup error ({E:err}), and correctness by the pass/fail "
             "integrity and security outcomes. "
             "No single metric decides the comparison, because the methods "
             "trade them differently.")]


def strengths_weaknesses(R, d):
    e11 = R["e11_significance"]
    q1r = e11["Q1_latency_ms"]["influx_vs_sqlite"]["median_ratio"]
    a = R["e15a_cardinality"]
    worst = [r for r in a if r["m"] is not None][-1]
    cats = next(r for r in a if r["m"] is None)
    roll = R["e12_sensitivity"]["rollup"]
    ing = e11["ingest_216k"]["cats_vs_sqlite"]
    B = []
    p = B.append
    p(("h2", "Strengths of CATS over Existing Solutions"))
    p(("p", "Each strength is stated against the closest existing solution and "
            "supported by a measurement from this study."))
    p(("bullets", [
        f"No engine modification. M-InfluxDB [@hou24], Heracles [@wang21heracles] "
        f"and CompressIoTDB [@tang25] require a modified or new engine. CATS "
        f"removes the cardinality cost on stock InfluxDB, cutting the fleet "
        f"query from {md(worst['fleet_ms']):,.0f} ms to {md(cats['fleet_ms']):.0f} ms "
        f"on the same data (E15a), so any operator can adopt it.",
        f"Measured rather than cited cardinality effect. SciTSv2 [@mostafa26] "
        f"cites the cardinality effect from earlier work and the vendor guidance "
        f"[@influx_card] describes it qualitatively; this study measures it on a "
        f"current release under controlled conditions, models it with ({{E:card}}) and "
        f"tests its remedy.",
        f"Fewer points per query, complementary to compression. Chimp, Elf and "
        f"ModelarDB [@liakos22,@li23elf,@abduvakhobov24] reduce bytes per point; "
        f"the rollup tier reduces the points a dashboard reads, giving a "
        f"{d['ds_speedup']:.1f}× faster 24-hour query with exact means "
        f"(Proposition 1).",
        f"Joint evaluation of performance, integrity and security. TSM-Bench, "
        f"SciTS and SciTSv2 [@khelifati23,@mostafa22,@mostafa26] measure speed "
        f"and size only; CATS was also verified for idempotent re-delivery, "
        f"type enforcement and least privilege, where a scoped token blocked "
        f"all four misuse actions that an all-access token allowed.",
        f"Consistent with, and stronger than, published TSDB advantages. The "
        f"ingestion ({d['tp_ratio_big']:.1f}×) and storage "
        f"({d['tsm_ratio']:.1f}×) gains over SQLite agree in direction with "
        f"[@mostafa22,@shah22,@barez23] and widen with volume, and the "
        f"aggregation advantage matches [@simanjuntak22].",
    ]))
    p(("h2", "Weaknesses of CATS Relative to Existing Solutions"))
    p(("p", "Each weakness is likewise stated against an existing solution."))
    p(("bullets", [
        f"Narrow lookups. As in [@grzesik20], a relational engine was faster "
        f"for single-device reads: InfluxDB took {q1r:.0f}× as long as SQLite "
        f"for Q1 (significant, Section {{S:Statistical Validation}}), because of "
        f"its fixed HTTP and planning overhead.",
        f"Non-decomposable aggregates. ModelarDB [@abduvakhobov24] bounds the "
        f"error of arbitrary queries; the CATS rollup is exact only for means "
        f"and underestimated hourly maxima by up to "
        f"{max(x['max_err_max'] for x in roll):.2f} °C (Proposition 2).",
        f"Small-scale ingestion. At 216,000 points the advantage over SQLite "
        f"was not significant (95% CI {ing['ratio_ci95'][0]:.2f}–"
        f"{ing['ratio_ci95'][1]:.2f}); TSM-Bench and SciTS "
        f"[@khelifati23,@mostafa22] evaluate larger volumes, where the benefit "
        f"is clearer.",
        "Weaker integrity guarantees. Unlike a relational DBMS, InfluxDB offers "
        "no multi-point transactions, foreign keys or CHECK constraints, and "
        "last-write-wins lets a faulty device overwrite a correct value.",
        "Coarser security model. Tokens give bucket-level, not row- or "
        "tag-level, separation, and they do not protect against a compromised "
        "server as enclave processing does [@bagher23].",
        "Evidence base. The evaluation is single-node and synthetic, whereas "
        "[@hao21,@khelifati23,@shah22] use larger or real datasets, and the "
        "base paper's artifact could not be executed.",
    ]))
    return B


def replication():
    """Summary of the complete re-run stored in results_rerun/."""
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_rerun")
    N = {n: json.load(open(os.path.join(d, n + ".json"), encoding="utf-8")) for n in
         ("e1_ingestion", "e3_schema", "e4v2_downsampling", "e8_mixed", "e11_significance")}
    e1 = N["e1_ingestion"][-1]
    r1 = md(e1["influx_pts_per_s"]) / md(e1["sqlite_pts_per_s"])
    e3 = {k_: v["query"]["median_ms"] for k_, v in N["e3_schema"].items()}
    lat = N["e4v2_downsampling"]["latency"]
    ds = lat["raw"]["median_ms"] / lat["downsampled_v2"]["median_ms"]
    c = N["e11_significance"]["ingest_216k"]["cats_vs_sqlite"]
    rise = {s_: (v["under_write"]["median_ms"] / v["idle"]["median_ms"] - 1) * 100
            for s_, v in N["e8_mixed"].items()}
    return ("Replication. All experiments were run again on 26 December 2026 on a new, "
            "empty InfluxDB installation. The re-run is reported here only as a check; every other "
            "value in this report comes from the original sessions. The main effects "
            f"were reproduced: ingestion at 1.73 million points was again {r1:.1f}\u00d7 "
            "faster than SQLite, compressed storage was unchanged, the unbounded tag raised the "
            f"hourly query from {e3['proposed']:.0f} to {e3['naive']:,.0f} ms, the rollup was "
            f"{ds:.1f}\u00d7 faster, and the integrity and access-control outcomes were "
            "identical. Two results changed. The ingestion advantage at 216,000 points was "
            f"significant in the re-run (R = {c['median_ratio']:.2f}, 95% CI "
            f"{c['ratio_ci95'][0]:.2f}\u2013{c['ratio_ci95'][1]:.2f}), so its size is sensitive "
            "to the session. Under write load, InfluxDB's median read latency rose by "
            f"{rise['influx']:.0f}% against {rise['sqlite']:.0f}% for SQLite, although InfluxDB "
            "remained faster in absolute terms; the smaller slowdown seen in the original "
            "session should therefore not be generalised.")


def overall(R, d, repo):
    return [
        ("h2", "Overall Discussion"),
        ("p",
         "Summary of findings. InfluxDB with CATS was the more scalable and "
         "compact store for telemetry and the faster engine for multi-series "
         "analytics, while SQLite kept an advantage for narrow lookups. The "
         "analytical model explains each effect: cardinality costs grow roughly in proportion to "
         "the number of series, batching amortises a fixed "
         "per-request cost, storage is linear in volume, and the rollup is "
         "exact for decomposable aggregates."),
        ("p",
         "Implications. For organisations planning IoT telemetry, choosing a "
         "TSDB is necessary but not sufficient: bounded tags, batched writes, a "
         "retention-plus-rollup tier and scoped tokens should be decided before "
         "the first device is connected, because changing them later requires "
         "migration. Workloads dominated by single-entity lookups or needing "
         "multi-entity transactions remain better served by a relational store "
         "or a hybrid of relational metadata and TSDB telemetry."),
        ("p", replication()),
        ("p",
         "Limitations. The results come from synthetic data on one laptop over "
         "several sessions; absolute numbers varied between sessions, so "
         "comparisons were made within sessions and the main ones were "
         "confirmed by corrected significance tests. All code, raw results and "
         f"logs are available at {repo}."),
    ]


def visual():
    return [
        ("h2", "Visual Representation of Results"),
        ("p",
         "Tables give exact values and figures show trends. Line charts show "
         "scaling with volume, clients, selectivity, batch size and cardinality "
         "(Figs. {F:ingest}, {F:conc}, {F:sel}, {F:batch} and {F:e15}). Bar "
         "charts compare methods (Figs. {F:storage}, {F:query} and {F:roll}). "
         "Box plots show run-to-run variation (Fig. {F:box}), and a heatmap "
         "summarises all methods across six metrics (Fig. {F:heat}). Every table "
         "and figure is generated directly from the result files, and every "
         "figure uses the same colour for each method."),
    ]
