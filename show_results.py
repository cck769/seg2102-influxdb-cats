"""Print the results of one part of the study as readable tables.

Every table puts the value printed in the report (results/) next to the value
of the independent re-run recorded for the presentation (results_rerun/).

Run:  python show_results.py <part>      parts: 1-10, or "all"
"""
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.environ.get("REPORT_DIR", os.path.join(HERE, "results"))
RERUN = os.environ.get("RERUN_DIR", os.path.join(HERE, "results_rerun"))
sys.stdout.reconfigure(encoding="utf-8")
md = st.median


def both(name):
    return [json.load(open(os.path.join(d, name + ".json"), encoding="utf-8"))
            for d in (REPORT, RERUN)]


def k(x):
    return f"{x / 1000:.1f}k"


def ms(x):
    return f"{x:,.2f} ms" if x < 10 else f"{x:,.0f} ms"


def table(title, head, rows):
    rows = [[str(c) for c in r] for r in rows]
    w = [max(len(r[i]) for r in [head] + rows) for i in range(len(head))]
    fmt = lambda r: "  " + "  ".join(c.ljust(w[i]) if i == 0 else c.rjust(w[i])
                                     for i, c in enumerate(r))
    print(f"\n{title}\n{fmt(head)}\n  " + "-" * (sum(w) + 2 * (len(w) - 1)))
    for r in rows:
        print(fmt(r))


def pair(title, rows, col="Metric"):
    table(title, [col, "Report", "Re-run"], rows)


def part1():
    a, b = both("e14_dataset")
    pair("Dataset: simulated smart campus, one day",
         [["Points", f"{a['points']:,}", f"{b['points']:,}"],
          ["Devices", a["devices"], b["devices"]],
          ["Stored values", f"{a['values']:,}", f"{b['values']:,}"]])
    pair("Mean of each sensor field", [
        [f, f"{a['describe'][f]['mean']:.2f}", f"{b['describe'][f]['mean']:.2f}"]
        for f in a["describe"]], "Field")


def part2():
    a, b = both("e1_ingestion")
    rows = []
    for x, y in zip(a, b):
        r = []
        for e in (x, y):
            i, s = md(e["influx_pts_per_s"]), md(e["sqlite_pts_per_s"])
            r += [k(i), k(s), f"{i / s:.1f}x"]
        rows.append([f"{x['points']:,}"] + r)
    table("E1 Ingestion, points per second (median of 3)",
          ["Points", "Influx", "SQLite", "R", "Influx*", "SQLite*", "R*"], rows)
    print("  (* = this re-run; R > 1 means InfluxDB is faster)")
    s, t = both("storage_detail")
    pair("Storage at 1,728,000 points", [
        ["InfluxDB TSM data", f"{s['e1'][-1]['tsm_mb']:.1f} MB", f"{t['e1'][-1]['tsm_mb']:.1f} MB"],
        ["SQLite file", f"{a[-1]['sqlite_mb']:.1f} MB", f"{b[-1]['sqlite_mb']:.1f} MB"]], "Store")


def part3():
    a, b = both("e2_queries")
    table("E2 Query latency, median of 15",
          ["Query", "Influx", "SQLite", "Influx*", "SQLite*"],
          [[q.split(" (")[0] if q[1] == "0" else q, ms(a[q]["influx"]["median_ms"]),
            ms(a[q]["sqlite"]["median_ms"]), ms(b[q]["influx"]["median_ms"]),
            ms(b[q]["sqlite"]["median_ms"])] for q in a])
    print("  (* = this re-run)")


def part4():
    a, b = both("e3_schema")
    f = lambda e, m: [
        f"{e[m]['series_cardinality']:,}", k(md(e[m]["pts_per_s"])),
        f"{e[m]['disk_mb']:.1f} MB", ms(e[m]["query"]["median_ms"])]
    rows = [[lab, *f(e, m)] for lab, e, m in (
        ("Reading ID as TAG  (report)", a, "naive"), ("Reading ID as TAG  (re-run)", b, "naive"),
        ("CATS: ID as FIELD  (report)", a, "proposed"), ("CATS: ID as FIELD  (re-run)", b, "proposed"))]
    table("E3 Same 216,000 points, two schemas",
          ["Schema", "Series", "Points/s", "Disk", "Hourly query"], rows)


def part5():
    a, b = both("e4v2_downsampling")
    pair("E4 Rollup tier: 1-minute means", [
        ["Raw data size", f"{a['tsm_raw_mb']:.1f} MB", f"{b['tsm_raw_mb']:.1f} MB"],
        ["Rollup size", f"{a['tsm_ds_mb']:.1f} MB", f"{b['tsm_ds_mb']:.1f} MB"],
        ["24-h dashboard, raw", ms(a["latency"]["raw"]["median_ms"]), ms(b["latency"]["raw"]["median_ms"])],
        ["24-h dashboard, rollup", ms(a["latency"]["downsampled_v2"]["median_ms"]),
         ms(b["latency"]["downsampled_v2"]["median_ms"])],
        ["Device-hours compared", f"{a['matched_windows']:,}", f"{b['matched_windows']:,}"],
        ["Largest error of the hourly mean", f"{a['max_abs_err']:.0e} °C", f"{b['max_abs_err']:.0e} °C"]])


def part6():
    a, b = both("e5_integrity")
    f = lambda e: [
        f"{e['duplicate_redelivery']['before']:,} -> {e['duplicate_redelivery']['after']:,}",
        f"{e['last_write_wins']['old']} -> {e['last_write_wins']['stored']}",
        f"HTTP {e['out_of_order_write_status']}", f"HTTP {e['type_conflict']['status']}",
        f"{e['q4_equal_devices']}/{e['q4_total_devices']}"]
    names = ["Resend 5,000 stored points", "Overwrite one point", "Late data accepted",
             "Text into a number field refused", "Devices equal in both databases"]
    pair("E5 Data integrity", [[n, x, y] for n, x, y in zip(names, f(a), f(b))], "Test")
    a, b = both("e6_access")
    rows = []
    for tok in ("dashboard (read iot)", "gateway (write iot)"):
        rows.append([tok + " report", *a[tok].values()])
        rows.append([tok + " re-run", *b[tok].values()])
    table("E6 Access control (HTTP codes; 2xx = allowed, 4xx = refused)",
          ["Token", "read", "write", "read other", "write other", "new bucket"], rows)


def part7():
    a, b = both("e7_concurrency")
    g = lambda e, s, c: k(md(e[s][c]["pts_per_s"])) if c in e[s] else "-"
    table("E7 Concurrent writers, points per second",
          ["Writers", "Influx", "SQLite", "Influx*", "SQLite*"],
          [[c, g(a, "influx", c), g(a, "sqlite", c), g(b, "influx", c), g(b, "sqlite", c)]
           for c in ("1", "2", "4", "8")])
    a, b = both("e8_mixed")
    pair("E8 Read latency while data is being written", [
        [f"{n} {t}", ms(a[s][m]["median_ms"]), ms(b[s][m]["median_ms"])]
        for s, n in (("influx", "InfluxDB"), ("sqlite", "SQLite"))
        for m, t in (("idle", "idle"), ("under_write", "under write load"))], "System")
    a, b = both("e9_selectivity")
    table("E9 Selectivity, 24-hour range", ["Devices", "Influx", "SQLite", "Influx*", "SQLite*"],
          [[x["devices"], ms(x["influx"]["median_ms"]), ms(x["sqlite"]["median_ms"]),
            ms(y["influx"]["median_ms"]), ms(y["sqlite"]["median_ms"])]
           for x, y in zip(a, b) if x["hours"] == 24])
    print("  (* = this re-run)")


def part8():
    a, b = both("e10_ablation")
    table("E10 Remove one rule at a time",
          ["Variant", "Points/s", "Query", "Points/s*", "Query*"],
          [[v.replace("- ", "without "), k(md(a[v]["pts_per_s"])), ms(a[v]["query"]["median_ms"]),
            k(md(b[v]["pts_per_s"])), ms(b[v]["query"]["median_ms"])]
           for v in a if "pts_per_s" in a[v]])
    a, b = both("e13_incremental")
    names = {"S0": "S0 no rules", "S1": "S1 + bounded tags", "S2": "S2 + batching",
             "S3": "S3 + second precision"}
    table("E13 Add the rules one by one", ["Stage", "Points/s", "Query", "Points/s*", "Query*"],
          [[names[x["stage"]], k(md(x["pts_per_s"])), ms(x["query_ms"]),
            k(md(y["pts_per_s"])), ms(y["query_ms"])] for x, y in zip(a, b)])
    print("  (* = this re-run)")
    a, b = both("e10b_scoped_gateway")
    pair("Rule 4: misuse attempts with the scoped gateway token",
         [[act, f"HTTP {a[act]}", f"HTTP {b[act]}"] for act in a], "Attempt")


def holm(ps):
    order, out, m = sorted(range(len(ps)), key=ps.__getitem__), [0] * len(ps), 0
    for i, j in enumerate(order):
        m = max(m, min(1, ps[j] * (len(ps) - i)))
        out[j] = m
    return out


def part9():
    comps = [("CATS vs SQLite, ingest", "ingest_216k", "cats_vs_sqlite", 1),
             ("CATS vs high-card., ingest", "ingest_216k", "cats_vs_naive", 1),
             ("InfluxDB vs SQLite, Q3", "Q3_latency_ms", "influx_vs_sqlite", 0),
             ("InfluxDB vs SQLite, Q4", "Q4_latency_ms", "influx_vs_sqlite", 0),
             ("InfluxDB vs SQLite, Q1", "Q1_latency_ms", "influx_vs_sqlite", 0),
             ("Rollup vs raw dashboard", "dashboard_latency_ms", "rollup_vs_raw", 0)]
    cols = []
    for e in both("e11_significance"):
        adj = holm([e[g][c]["np_p"] for _, g, c, _ in comps])
        col = []
        for (_, g, c, up), p in zip(comps, adj):
            r = e[g][c]["median_ratio"]
            r = r if up else 1 / r
            col.append((f"{r:.2f}x" if r > .1 else f"{r:.4f}x", "yes" if p < .05 else "NO"))
        cols.append(col)
    table("E11 Repeated trials (n = 10 and 30), Holm-Bonferroni, alpha = 0.05",
          ["Comparison", "R", "Signif.", "R*", "Signif.*"],
          [[c[0], *x, *y] for c, x, y in zip(comps, *cols)])
    print("  (* = this re-run; R > 1 favours the first system)")
    a, b = both("e12_sensitivity")
    pair("E12 Batch size", [[f"{x['batch']:,} points", k(md(x["pts_per_s"])) + " pts/s",
                             k(md(y["pts_per_s"])) + " pts/s"]
                            for x, y in zip(a["batch"], b["batch"])], "Batch")


def part10():
    a, b = both("e15a_cardinality")
    table("E15a More series, same 216,000 points",
          ["Configuration", "Series", "Fleet query", "Fleet query*"],
          [[x["label"], f"{x['series']:,}", ms(md(x["fleet_ms"])), ms(md(y["fleet_ms"]))]
           for x, y in zip(a, b)])
    a, b = both("e15b_fields")
    table("E15b More fields per point", ["Fields", "All fields", "One field", "All fields*", "One field*"],
          [[x["fields"], ms(md(x["influx_all_ms"])), ms(md(x["influx_one_ms"])),
            ms(md(y["influx_all_ms"])), ms(md(y["influx_one_ms"]))] for x, y in zip(a, b)])
    print("  (* = this re-run)")
    a, b = both("e15c_realism")
    pair("E15c Storage per value", [[n, f"{a[s]['bytes_per_value']:.2f} bytes",
                                     f"{b[s]['bytes_per_value']:.2f} bytes"]
                                    for s, n in (("sensor", "Sensor-like values"),
                                                 ("random", "Random 32-bit integers"))], "Data")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    for n in (range(1, 11) if arg == "all" else [int(arg)]):
        globals()[f"part{n}"]()
