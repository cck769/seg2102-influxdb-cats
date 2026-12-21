"""Draft-3 experiments (statistical rigour and sensitivity analysis).

  E11  repeated independent trials (n = 10 ingest, n = 30 query) for
       significance testing: Welch t-test, Mann-Whitney U / Wilcoxon,
       Cohen's d, bootstrap 95 % CI
  E12  parameter sensitivity: batch size sweep and rollup-granularity sweep
  E13  incremental (cumulative) ablation S0 -> S5
  E14  descriptive profile of the synthetic dataset

Requires bucket "iot" holding one day (python load_day1.py).
Run:  python bench3.py [e14 e11 e12 e13]
"""
import json
import os
import random
import sqlite3
import statistics as st
import time

import numpy as np
from scipy import stats

from bench import (BATCH, DAY, lp_naive, lp_proposed, sqlite_fresh,
                   sqlite_ingest)
from bench2 import influx_ingest_parallel, lp_ns, tsm_mb
from common import (INFLUX_ORG, RESULTS_DIR, START_EPOCH, _req, bucket_id,
                    flux, generate, org_id, parse_csv, recreate_bucket, save,
                    write_lines)

SQLITE_PATH = os.path.join(RESULTS_DIR, "bench.sqlite")
RNG = np.random.default_rng(2102)


# ------------------------------------------------------------- statistics --
def boot_ci(a, b, fn=np.median, n=5000):
    """Bootstrap 95 % CI of fn(a) / fn(b)."""
    a, b = np.asarray(a), np.asarray(b)
    r = [fn(RNG.choice(a, a.size)) / fn(RNG.choice(b, b.size)) for _ in range(n)]
    return [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]


def cohen_d(a, b):
    a, b = np.asarray(a), np.asarray(b)
    sp = np.sqrt(((a.size - 1) * a.var(ddof=1) + (b.size - 1) * b.var(ddof=1))
                 / (a.size + b.size - 2))
    return float((a.mean() - b.mean()) / sp) if sp else float("inf")


def compare(a, b, paired=False):
    """a = proposed, b = baseline (same units)."""
    a, b = list(map(float, a)), list(map(float, b))
    out = {"n_a": len(a), "n_b": len(b),
           "mean_a": st.mean(a), "sd_a": st.stdev(a),
           "mean_b": st.mean(b), "sd_b": st.stdev(b),
           "median_ratio": st.median(a) / st.median(b),
           "ratio_ci95": boot_ci(a, b), "cohen_d": cohen_d(a, b)}
    if paired:
        out["t_test"] = "paired t"
        out["t_p"] = float(stats.ttest_rel(a, b).pvalue)
        out["np_test"] = "Wilcoxon signed-rank"
        out["np_p"] = float(stats.wilcoxon(a, b).pvalue)
    else:
        out["t_test"] = "Welch t"
        out["t_p"] = float(stats.ttest_ind(a, b, equal_var=False).pvalue)
        out["np_test"] = "Mann-Whitney U"
        out["np_p"] = float(stats.mannwhitneyu(a, b, alternative="two-sided").pvalue)
    return out


# ------------------------------------------------------------------- E14 --
def e14():
    rows = list(generate(1_728_000))
    temp = np.array([r[5] for r in rows])
    co2 = np.array([r[7] for r in rows])
    power = np.array([r[8] for r in rows])
    hum = np.array([r[6] for r in rows])
    hours = (np.array([r[0] for r in rows]) - START_EPOCH) / 3600.0
    hourly = {}
    for name, v in (("temp", temp), ("co2", co2), ("power", power), ("hum", hum)):
        hourly[name] = [float(v[(hours >= h) & (hours < h + 1)].mean()) for h in range(24)]
    desc = {}
    for name, v in (("temp", temp), ("hum", hum), ("co2", co2), ("power", power)):
        desc[name] = {"mean": float(v.mean()), "sd": float(v.std(ddof=1)),
                      "min": float(v.min()), "p50": float(np.median(v)),
                      "max": float(v.max())}
    dev = [r for r in rows if r[1] == "dev0042"]
    out = {"points": len(rows), "devices": 200, "values": len(rows) * 5,
           "describe": desc, "hourly_mean": hourly,
           "dev0042_temp": [r[5] for r in dev[::30]],
           "hist_temp": np.histogram(temp, bins=40)[0].tolist(),
           "hist_edges": np.histogram(temp, bins=40)[1].tolist()}
    print("E14", {k: round(v["mean"], 2) for k, v in desc.items()}, flush=True)
    save("e14_dataset.json", out)


# ------------------------------------------------------------------- E11 --
def e11():
    out = {}
    n = 216_000
    rows = list(generate(n))
    cats = [lp_proposed(r) for r in rows]
    naive = [lp_naive(r) for r in rows]
    sq_rows = [tuple(r) for r in rows]
    tp = {"cats": [], "sqlite": [], "naive": []}
    for rep in range(10):            # interleave systems to spread drift evenly
        recreate_bucket("sig")
        tp["cats"].append(n / influx_ingest_parallel("sig", cats, 1))
        con = sqlite_fresh(SQLITE_PATH)
        t = time.perf_counter()
        sqlite_ingest(con, sq_rows)
        tp["sqlite"].append(n / (time.perf_counter() - t))
        con.close()
        recreate_bucket("sig_naive")
        tp["naive"].append(n / influx_ingest_parallel("sig_naive", naive, 1))
        print(f"E11 rep {rep} cats={tp['cats'][-1]:,.0f} sqlite={tp['sqlite'][-1]:,.0f} "
              f"naive={tp['naive'][-1]:,.0f}", flush=True)
    _req("DELETE", f"/api/v2/buckets/{bucket_id('sig_naive')}")
    out["ingest_216k"] = {"samples": tp,
                          "cats_vs_sqlite": compare(tp["cats"], tp["sqlite"]),
                          "cats_vs_naive": compare(tp["cats"], tp["naive"])}
    # ---- queries on one day: rebuild SQLite day 1 (iot already loaded)
    con = sqlite_fresh(SQLITE_PATH)
    sqlite_ingest(con, [tuple(r) for r in generate(1_728_000)])
    con.execute("ANALYZE")
    t0 = START_EPOCH + 12 * 3600
    qs = {
        "Q3": (f'from(bucket:"iot") |> range(start: {t0}, stop: {t0 + 6 * 3600}) '
               f'|> filter(fn:(r)=> r.building=="B1" and (r._field=="temp" or r._field=="co2")) '
               f'|> aggregateWindow(every: 5m, fn: mean, createEmpty: false)',
               f"SELECT device_id,(ts/300)*300 b,avg(temp),avg(co2) FROM readings "
               f"WHERE building='B1' AND ts>={t0} AND ts<{t0 + 6 * 3600} GROUP BY device_id,b"),
        "Q4": ('from(bucket:"iot") |> range(start: 0) '
               '|> filter(fn:(r)=> r._field=="temp") |> max()',
               "SELECT device_id, max(temp) FROM readings GROUP BY device_id"),
        "Q1": ('from(bucket:"iot") |> range(start: 0) '
               '|> filter(fn:(r)=> r._measurement=="iot" and r.device=="dev0042") |> last()',
               "SELECT * FROM readings WHERE device_id='dev0042' ORDER BY ts DESC LIMIT 1"),
    }
    for name, (fq, sq) in qs.items():
        for _ in range(2):
            flux(fq)
            con.execute(sq).fetchall()
        a, b = [], []
        for i in range(30):
            t = time.perf_counter()
            flux(fq)
            a.append((time.perf_counter() - t) * 1000)
            t = time.perf_counter()
            con.execute(sq).fetchall()
            b.append((time.perf_counter() - t) * 1000)
        out[f"{name}_latency_ms"] = {"samples": {"influx": a, "sqlite": b},
                                     "influx_vs_sqlite": compare(a, b, paired=True)}
        print("E11", name, round(st.median(a), 1), round(st.median(b), 1), flush=True)
    con.close()
    # ---- dashboard raw vs rollup (paired by iteration)
    recreate_bucket("iot_1m_v2")
    flux(f'from(bucket: "iot") |> range(start: {START_EPOCH}, stop: {START_EPOCH + DAY}) '
         f'|> filter(fn: (r) => r._measurement == "iot" and r._field != "seq") '
         f'|> aggregateWindow(every: 1m, fn: mean, createEmpty: false, timeSrc: "_start") '
         f'|> to(bucket: "iot_1m_v2", org: "{INFLUX_ORG}")')
    time.sleep(45)
    raw_q = ('from(bucket:"iot") |> range(start: 0) |> filter(fn:(r)=> r._field=="temp") '
             '|> aggregateWindow(every: 1h, fn: mean, createEmpty: false)')
    ds_q = raw_q.replace('"iot"', '"iot_1m_v2"')
    for q in (raw_q, ds_q):
        flux(q)
        flux(q)
    a, b = [], []
    for i in range(30):
        for q, xs in ((ds_q, a), (raw_q, b)):
            t = time.perf_counter()
            flux(q)
            xs.append((time.perf_counter() - t) * 1000)
    out["dashboard_latency_ms"] = {"samples": {"rollup": a, "raw": b},
                                   "rollup_vs_raw": compare(a, b, paired=True)}
    print("E11 dashboard", round(st.median(a), 1), round(st.median(b), 1), flush=True)
    save("e11_significance.json", out)


# ------------------------------------------------------------------- E12 --
def e12():
    out = {"batch": [], "rollup": []}
    n = 216_000
    lines = [lp_proposed(r) for r in generate(n)]
    for bsz in (100, 500, 1000, 2500, 5000, 10000, 20000):
        xs = []
        for rep in range(3):
            recreate_bucket("sens")
            xs.append(n / influx_ingest_parallel("sens", lines, 1, bsz))
        out["batch"].append({"batch": bsz, "pts_per_s": xs})
        print("E12 batch", bsz, round(st.median(xs)), flush=True)
    # rollup granularity: storage, 24-h dashboard latency, error of mean and max
    raw_mean = ('from(bucket:"iot") |> range(start: 0) |> filter(fn:(r)=> r._field=="temp") '
                '|> aggregateWindow(every: 1h, fn: {fn}, createEmpty: false)')
    truth = {}
    for fn in ("mean", "max"):
        truth[fn] = {(r["device"], r["_time"]): float(r["_value"])
                     for r in parse_csv(flux(raw_mean.format(fn=fn))[1])}
    for every in ("30s", "1m", "5m", "15m", "1h"):
        bk = f"roll_{every}"
        recreate_bucket(bk)
        flux(f'from(bucket: "iot") |> range(start: {START_EPOCH}, stop: {START_EPOCH + DAY}) '
             f'|> filter(fn: (r) => r._measurement == "iot" and r._field == "temp") '
             f'|> aggregateWindow(every: {every}, fn: mean, createEmpty: false, timeSrc: "_start") '
             f'|> to(bucket: "{bk}", org: "{INFLUX_ORG}")')
        time.sleep(40)
        q_mean = raw_mean.replace('"iot"', f'"{bk}"')
        lat = []
        for i in range(12):
            t = time.perf_counter()
            res = flux(q_mean.format(fn="mean"))[1]
            if i >= 2:
                lat.append((time.perf_counter() - t) * 1000)
        got_mean = {(r["device"], r["_time"]): float(r["_value"]) for r in parse_csv(res)}
        got_max = {(r["device"], r["_time"]): float(r["_value"])
                   for r in parse_csv(flux(q_mean.format(fn="max"))[1])}
        err_mean = max(abs(got_mean[k] - truth["mean"][k]) for k in got_mean if k in truth["mean"])
        err_max = max(abs(got_max[k] - truth["max"][k]) for k in got_max if k in truth["max"])
        rec = {"every": every, "tsm_mb": tsm_mb(bk), "median_ms": st.median(lat),
               "p95_ms": sorted(lat)[int(0.95 * (len(lat) - 1))],
               "max_err_mean": err_mean, "max_err_max": err_max}
        out["rollup"].append(rec)
        print("E12 rollup", rec, flush=True)
        _req("DELETE", f"/api/v2/buckets/{bucket_id(bk)}")
    save("e12_sensitivity.json", out)


# ------------------------------------------------------------------- E13 --
def e13():
    """Cumulative ablation: add one CATS rule per stage."""
    n = 216_000
    rows = list(generate(n))
    rng = random.Random(7)

    def lp_naive_ns(r):
        ts, did, b, f, seq, t, h, c, p = r
        ns = ts * 1_000_000_000 + rng.randrange(0, 1_000_000)
        return (f"iot,building={b},floor={f},device={did},reading_id={seq} "
                f"temp={t},hum={h},co2={c},power={p} {ns}")

    stages = [
        ("S0", "Naive: unbounded tag, batch 100, ns, raw, all-access",
         [lp_naive_ns(r) for r in rows], 100, "ns"),
        ("S1", "+ Rule 1 bounded tags", [lp_ns(r, rng) for r in rows], 100, "ns"),
        ("S2", "+ Rule 2a batch 5,000", [lp_ns(r, rng) for r in rows], BATCH, "ns"),
        ("S3", "+ Rule 2b second precision", [lp_proposed(r) for r in rows], BATCH, "s"),
    ]
    q = ('from(bucket:"abl3") |> range(start: 0) |> filter(fn:(r)=> r._field=="temp") '
         '|> group(columns:["device"]) |> aggregateWindow(every: 1h, fn: mean, createEmpty: false)')
    out = []
    for sid, desc, lines, bsz, prec in stages:
        xs = []
        for rep in range(3):
            recreate_bucket("abl3")
            xs.append(n / influx_ingest_parallel("abl3", lines, 1, bsz, prec))
        time.sleep(75)
        lat = []
        for i in range(7):
            t = time.perf_counter()
            flux(q)
            if i >= 2:
                lat.append((time.perf_counter() - t) * 1000)
        rec = {"stage": sid, "desc": desc, "pts_per_s": xs, "tsm_mb": tsm_mb("abl3"),
               "query_ms": st.median(lat)}
        out.append(rec)
        print("E13", sid, round(st.median(xs)), round(rec["tsm_mb"], 2),
              round(rec["query_ms"]), flush=True)
    save("e13_incremental.json", out)


if __name__ == "__main__":
    import sys
    for w in sys.argv[1:] or ["e14", "e11", "e12", "e13"]:
        globals()[w]()
