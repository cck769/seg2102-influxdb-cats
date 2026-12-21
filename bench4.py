"""E15: addressing the limitations of SciTSv2 (Mostafa et al., arXiv:2608.01459).

  E15a  series-cardinality sweep (claimed but not measured in SciTSv2):
        200 / 2,000 / 20,000 / 216,000 series at a fixed 216,000 points,
        unbounded extra tag vs CATS Rule 1 (identifier stored as a field)
  E15b  fields-per-point sweep (SciTSv2 Sec. 6.2.2, 1-24 variables):
        Q1-B latency, latency per returned value, field projection, pivot,
        and the same query on SQLite
  E15c  data realism: bytes per stored value for random uniform 32-bit
        integers (SciTSv2 generator) vs sensor-like floats

Run:  python bench4.py [e15a e15b e15c]
"""
import os
import random
import sqlite3
import statistics as st
import sys
import time

from bench import BATCH, lp_proposed, sqlite_fresh
from bench2 import RssSampler, influx_ingest_parallel, tsm_mb
from common import (RESULTS_DIR, START_EPOCH, bucket_id, flux, generate,
                    influxd_rss_mb, parse_csv, recreate_bucket, save)

SQLITE_PATH = os.path.join(RESULTS_DIR, "bench_e15.sqlite")


def timed_flux(q, n=7, warm=2):
    xs = []
    for i in range(n + warm):
        t = time.perf_counter()
        code, body = flux(q)
        dt = (time.perf_counter() - t) * 1000
        assert code == 200, body[:200]
        if i >= warm:
            xs.append(dt)
    return xs, body


def cardinality(bucket):
    rows = parse_csv(flux('import "influxdata/influxdb"\n'
                          f'influxdb.cardinality(bucket: "{bucket}", '
                          'start: 1970-01-01T00:00:00Z)')[1])
    return int(rows[0]["_value"]) if rows else -1


# ------------------------------------------------------------------ E15a --
def e15a():
    n = 216_000
    rows = list(generate(n))
    fleet_q = ('from(bucket:"card") |> range(start: 0) |> filter(fn:(r)=> r._field=="temp") '
               '|> group(columns:["device"]) '
               '|> aggregateWindow(every: 1h, fn: mean, createEmpty: false)')
    one_q = ('from(bucket:"card") |> range(start: 0) '
             '|> filter(fn:(r)=> r.device=="dev0042" and r._field=="temp") '
             '|> aggregateWindow(every: 1h, fn: mean, createEmpty: false)')
    out = []
    configs = [("CATS (id as field)", None)] + [(f"extra tag, {m} values", m)
                                                for m in (1, 10, 100, 1080)]
    for label, m in configs:
        if m is None:
            lines = [lp_proposed(r) for r in rows]
        else:
            # rid cycles with the timestamp, so each device gets m distinct values
            lines = [(f"iot,building={b},floor={f},device={d},rid={(seq // 200) % m} "
                      f"temp={t},hum={h},co2={c},power={p} {ts}")
                     for ts, d, b, f, seq, t, h, c, p in rows]
        tps, rss = [], []
        for rep in range(3):
            recreate_bucket("card")
            s = RssSampler()
            s.start()
            tps.append(n / influx_ingest_parallel("card", lines, 1))
            rss.append(s.stop())
        time.sleep(60)
        fleet, _ = timed_flux(fleet_q, n=5)
        one, _ = timed_flux(one_q, n=7)
        rec = {"label": label, "m": m, "series": cardinality("card"),
               "pts_per_s": tps, "peak_rss_mb": rss, "tsm_mb": tsm_mb("card"),
               "rss_after_mb": influxd_rss_mb(),
               "fleet_ms": fleet, "one_device_ms": one}
        out.append(rec)
        print("E15a", label, rec["series"], round(st.median(tps)), round(rec["tsm_mb"], 1),
              round(st.median(fleet)), round(st.median(one)), flush=True)
        save("e15a_cardinality.json", out)


# ------------------------------------------------------------------ E15b --
def wide_rows(n_fields, hours=1, seed=15, kind="sensor"):
    rng = random.Random(seed)
    base = [[20 + rng.random() * 10 for _ in range(n_fields)] for _ in range(200)]
    for step in range(hours * 360):
        ts = START_EPOCH + step * 10
        for d in range(200):
            dev, b, f = f"dev{d:04d}", f"B{d % 4}", f"F{(d // 4) % 5}"
            if kind == "sensor":
                vals = [round(base[d][k] + 0.002 * step + rng.gauss(0, 0.15), 3)
                        for k in range(n_fields)]
            else:  # SciTSv2 generator: uniform 0..2^31-1
                vals = [rng.randint(0, 2_147_483_647) for _ in range(n_fields)]
            yield ts, dev, b, f, vals


def lp_wide(r, kind):
    ts, dev, b, f, vals = r
    suf = "i" if kind == "random" else ""
    fs = ",".join(f"v{k}={v}{suf}" for k, v in enumerate(vals))
    return f"wide,building={b},floor={f},device={dev} {fs} {ts}"


def e15b():
    out = []
    t0, t1 = START_EPOCH, START_EPOCH + 3600
    for V in (1, 4, 8, 16, 24):
        rows = list(wide_rows(V))
        recreate_bucket("wide")
        influx_ingest_parallel("wide", [lp_wide(r, "sensor") for r in rows], 1)
        # SQLite with the same V columns, clustered by (device, ts)
        for ext in ("", "-wal", "-shm"):
            if os.path.exists(SQLITE_PATH + ext):
                os.remove(SQLITE_PATH + ext)
        con = sqlite3.connect(SQLITE_PATH)
        cols = ", ".join(f"v{k} REAL" for k in range(V))
        con.executescript(f"CREATE TABLE w(ts INTEGER, device TEXT, building TEXT, "
                          f"floor TEXT, {cols}, PRIMARY KEY(device, ts)) WITHOUT ROWID;"
                          f"CREATE INDEX w_bf ON w(building, floor, ts);")
        ph = ",".join("?" * (4 + V))
        with con:
            con.executemany(f"INSERT INTO w VALUES ({ph})",
                            [(ts, d, b, f, *v) for ts, d, b, f, v in rows])
        time.sleep(30)
        base = (f'from(bucket:"wide") |> range(start: {t0}, stop: {t1}) '
                f'|> filter(fn:(r)=> r.building=="B1" and r.floor=="F0"')
        q_all = base + ")"                                   # Q1-B, long format
        q_one = base + ' and r._field=="v0")'                # Q1-A / projection
        q_piv = q_all + (' |> pivot(rowKey:["_time","device"], columnKey:["_field"], '
                         'valueColumn:"_value")')            # wide rows, as SQL
        q_sql = (f"SELECT ts, device, {', '.join(f'v{k}' for k in range(V))} FROM w "
                 f"WHERE building='B1' AND floor='F0' AND ts>={t0} AND ts<{t1}")
        rec = {"fields": V, "rows_returned": 0, "values_returned": 0}
        for name, q in (("influx_all", q_all), ("influx_one", q_one), ("influx_pivot", q_piv)):
            xs, body = timed_flux(q, n=15)
            rec[name + "_ms"] = xs
        sq = []
        for i in range(17):
            t = time.perf_counter()
            res = con.execute(q_sql).fetchall()
            if i >= 2:
                sq.append((time.perf_counter() - t) * 1000)
        con.close()
        rec["sqlite_ms"] = sq
        rec["rows_returned"] = len(res)
        rec["values_returned"] = len(res) * V
        out.append(rec)
        print("E15b", V, len(res), round(st.median(rec["influx_all_ms"]), 1),
              round(st.median(rec["influx_one_ms"]), 1), round(st.median(rec["influx_pivot_ms"]), 1),
              round(st.median(sq), 2), flush=True)
        save("e15b_fields.json", out)


# ------------------------------------------------------------------ E15c --
def e15c():
    out = {}
    V = 4
    for kind in ("sensor", "random"):
        rows = list(wide_rows(V, hours=6, kind=kind))
        recreate_bucket("realism")
        influx_ingest_parallel("realism", [lp_wide(r, kind) for r in rows], 1)
        time.sleep(75)
        mb = tsm_mb("realism")
        vals = len(rows) * V
        out[kind] = {"points": len(rows), "values": vals, "tsm_mb": mb,
                     "bytes_per_value": mb * 1e6 / vals}
        print("E15c", kind, out[kind], flush=True)
    save("e15c_realism.json", out)


if __name__ == "__main__":
    for w in sys.argv[1:] or ["e15a", "e15b", "e15c"]:
        globals()[w]()
