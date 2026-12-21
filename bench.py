"""SEG2102 benchmark: InfluxDB 2.7 (NoSQL TSDB) vs SQLite (relational baseline).

Experiments
  E1  ingestion throughput + storage footprint vs data volume
  E2  query latency (Q1-Q4) on a 1-day, 1.728 M-point dataset
  E3  schema design: naive high-cardinality tags vs proposed schema
  E4  downsampling tier (raw -> 1-minute) : storage + dashboard query latency
  E5  data-integrity checks (upsert, out-of-order, type enforcement, equality)
  E6  access control with scoped API tokens

Run:  python bench.py            (InfluxDB must be running on 127.0.0.1:8086)
"""
import json
import os
import sqlite3
import statistics as st
import sys
import time

from common import (INFLUX_ORG, N_DEVICES, RESULTS_DIR, START_EPOCH, _req,
                    bucket_id, dir_size_mb, flux, generate, influxd_rss_mb,
                    org_id, parse_csv, recreate_bucket, save, write_lines)

ENGINE = os.environ.get("INFLUX_ENGINE")       # path to influxd --engine-path
SIZES = [216_000, 432_000, 864_000, 1_728_000]  # 1.728 M = 1 day @ 10 s
REPS = 3
BATCH = 5000
QREPS = 15
DAY = 86_400


# ------------------------------------------------------------- formatting --
def lp_proposed(r):
    ts, did, b, f, seq, t, h, c, p = r
    return (f"iot,building={b},floor={f},device={did} "
            f"temp={t},hum={h},co2={c},power={p},seq={seq}i {ts}")


def lp_naive(r):
    # anti-pattern: a per-reading identifier stored as a TAG -> 1 series/point
    ts, did, b, f, seq, t, h, c, p = r
    return (f"iot,building={b},floor={f},device={did},reading_id={seq} "
            f"temp={t},hum={h},co2={c},power={p} {ts}")


# ----------------------------------------------------------------- SQLite --
SQLITE_DDL = """
CREATE TABLE readings(
  ts INTEGER NOT NULL, device_id TEXT NOT NULL, building TEXT NOT NULL,
  floor TEXT NOT NULL, seq INTEGER NOT NULL,
  temp REAL NOT NULL, hum REAL NOT NULL, co2 REAL NOT NULL, power REAL NOT NULL,
  PRIMARY KEY (device_id, ts)) WITHOUT ROWID;
CREATE INDEX idx_ts ON readings(ts);
CREATE INDEX idx_building_ts ON readings(building, ts);
"""


def sqlite_fresh(path):
    for ext in ("", "-wal", "-shm"):
        if os.path.exists(path + ext):
            os.remove(path + ext)
    con = sqlite3.connect(path)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.executescript(SQLITE_DDL)
    return con


def sqlite_ingest(con, rows):
    t = time.perf_counter()
    for i in range(0, len(rows), BATCH):
        with con:
            con.executemany(
                "INSERT INTO readings(ts,device_id,building,floor,seq,temp,hum,"
                "co2,power) VALUES (?,?,?,?,?,?,?,?,?)", rows[i:i + BATCH])
    return time.perf_counter() - t


def influx_ingest(bucket, lines):
    t = time.perf_counter()
    for i in range(0, len(lines), BATCH):
        code, body = write_lines(bucket, lines[i:i + BATCH])
        if code != 204:
            raise RuntimeError(f"write failed {code}: {body[:200]}")
    return time.perf_counter() - t


def influx_bucket_disk_mb(bucket):
    if not ENGINE:
        return float("nan")
    bid = bucket_id(bucket)
    return (dir_size_mb(os.path.join(ENGINE, "data", bid)) +
            dir_size_mb(os.path.join(ENGINE, "wal", bid)))


def wait_compaction(seconds=45):
    time.sleep(seconds)


def ms_stats(samples):
    s = sorted(x * 1000 for x in samples)
    p95 = s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]
    return {"median_ms": st.median(s), "mean_ms": st.mean(s),
            "sd_ms": st.stdev(s) if len(s) > 1 else 0.0, "p95_ms": p95}


# ------------------------------------------------------------------- E1 ----
def e1_ingestion():
    out = []
    for n in SIZES:
        rows = list(generate(n))
        lines = [lp_proposed(r) for r in rows]
        sq_rows = [(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8])
                   for r in rows]
        sq_t, in_t = [], []
        for rep in range(REPS):
            con = sqlite_fresh(os.path.join(RESULTS_DIR, "bench.sqlite"))
            sq_t.append(sqlite_ingest(con, sq_rows))
            con.close()
            recreate_bucket("iot")
            in_t.append(influx_ingest("iot", lines))
            print(f"E1 n={n} rep={rep} sqlite={sq_t[-1]:.2f}s "
                  f"influx={in_t[-1]:.2f}s", flush=True)
        # storage after the last repetition
        con = sqlite3.connect(os.path.join(RESULTS_DIR, "bench.sqlite"))
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        con.execute("VACUUM")
        con.close()
        sq_mb = os.path.getsize(os.path.join(RESULTS_DIR, "bench.sqlite")) / 1e6
        wait_compaction()
        in_mb = influx_bucket_disk_mb("iot")
        out.append({
            "points": n,
            "sqlite_s": sq_t, "influx_s": in_t,
            "sqlite_pts_per_s": [n / x for x in sq_t],
            "influx_pts_per_s": [n / x for x in in_t],
            "sqlite_mb": sq_mb, "influx_mb": in_mb,
            "raw_csv_mb": sum(len(l) + 1 for l in lines) / 1e6,
        })
        save("e1_ingestion.json", out)
    return out


# ------------------------------------------------------------------- E2 ----
def queries(bucket="iot"):
    t0 = START_EPOCH + 12 * 3600
    q = {
        "Q0 fixed overhead (trivial query)": (
            'import "array"\narray.from(rows: [{_value: 1}])',
            "SELECT 1"),
        "Q1 latest reading (1 device)": (
            f'from(bucket:"{bucket}") |> range(start: 0) '
            f'|> filter(fn:(r)=> r._measurement=="iot" and r.device=="dev0042") '
            f'|> last()',
            "SELECT * FROM readings WHERE device_id='dev0042' "
            "ORDER BY ts DESC LIMIT 1"),
        "Q2 1-h window, 1-min mean (1 device)": (
            f'from(bucket:"{bucket}") |> range(start: {t0}, stop: {t0 + 3600}) '
            f'|> filter(fn:(r)=> r.device=="dev0042" and r._field=="temp") '
            f'|> aggregateWindow(every: 1m, fn: mean, createEmpty: false)',
            f"SELECT (ts/60)*60 AS b, avg(temp) FROM readings "
            f"WHERE device_id='dev0042' AND ts>={t0} AND ts<{t0 + 3600} "
            f"GROUP BY b"),
        "Q3 6-h, 5-min mean, 1 building (50 devices)": (
            f'from(bucket:"{bucket}") |> range(start: {t0}, stop: {t0 + 6 * 3600}) '
            f'|> filter(fn:(r)=> r.building=="B1" and '
            f'(r._field=="temp" or r._field=="co2")) '
            f'|> aggregateWindow(every: 5m, fn: mean, createEmpty: false)',
            f"SELECT device_id, (ts/300)*300 AS b, avg(temp), avg(co2) "
            f"FROM readings WHERE building='B1' AND ts>={t0} "
            f"AND ts<{t0 + 6 * 3600} GROUP BY device_id, b"),
        "Q4 24-h max per device (all 200)": (
            f'from(bucket:"{bucket}") |> range(start: 0) '
            f'|> filter(fn:(r)=> r._field=="temp") |> max()',
            "SELECT device_id, max(temp) FROM readings GROUP BY device_id"),
    }
    return q


def e2_queries():
    n = SIZES[-1]
    rows = list(generate(n))
    con = sqlite_fresh(os.path.join(RESULTS_DIR, "bench.sqlite"))
    sqlite_ingest(con, [tuple(r) for r in rows])
    con.execute("ANALYZE")
    recreate_bucket("iot")
    influx_ingest("iot", [lp_proposed(r) for r in rows])
    wait_compaction()
    res = {}
    for name, (fq, sq) in queries().items():
        for _ in range(2):                     # warm-up
            flux(fq)
            con.execute(sq).fetchall()
        it, stt = [], []
        for _ in range(QREPS):
            t = time.perf_counter()
            code, body = flux(fq)
            it.append(time.perf_counter() - t)
            assert code == 200, body[:300]
            t = time.perf_counter()
            con.execute(sq).fetchall()
            stt.append(time.perf_counter() - t)
        res[name] = {"influx": ms_stats(it), "sqlite": ms_stats(stt)}
        print("E2", name, res[name], flush=True)
    save("e2_queries.json", res)
    con.close()
    return res


# ------------------------------------------------------------------- E3 ----
def cardinality(bucket):
    code, body = flux(
        'import "influxdata/influxdb"\n'
        f'influxdb.cardinality(bucket: "{bucket}", start: 1970-01-01T00:00:00Z)')
    rows = parse_csv(body)
    return int(rows[0]["_value"]) if rows else -1


def e3_schema():
    n = SIZES[0]
    rows = list(generate(n))
    out = {}
    for label, fmt in (("naive", lp_naive), ("proposed", lp_proposed)):
        lines = [fmt(r) for r in rows]
        ts = []
        for rep in range(REPS):
            recreate_bucket(f"schema_{label}")
            ts.append(_ingest_quiet(f"schema_{label}", lines))
        wait_compaction(90)
        out[label] = {
            "points": n, "ingest_s": ts,
            "pts_per_s": [n / x for x in ts],
            "series_cardinality": cardinality(f"schema_{label}"),
            "disk_mb": influx_bucket_disk_mb(f"schema_{label}"),
            "influxd_rss_mb": influxd_rss_mb(),
        }
        # query cost: hourly mean per device over the bucket
        q = (f'from(bucket:"schema_{label}") |> range(start: 0) '
             f'|> filter(fn:(r)=> r._field=="temp") '
             f'|> group(columns:["device"]) '
             f'|> aggregateWindow(every: 1h, fn: mean, createEmpty: false)')
        lat = []
        for i in range(7):
            t = time.perf_counter()
            code, _ = flux(q)
            if i >= 2:
                lat.append(time.perf_counter() - t)
        out[label]["query"] = ms_stats(lat)
        print("E3", label, out[label], flush=True)
        _req("DELETE", f"/api/v2/buckets/{bucket_id(f'schema_{label}')}") \
            if label == "naive" else None
    save("e3_schema.json", out)
    return out


def _ingest_quiet(bucket, lines):
    return influx_ingest(bucket, lines)


# ------------------------------------------------------------------- E4 ----
TASK_FLUX = '''option task = {name: "downsample_iot_1m", every: 1h, offset: 1m}

from(bucket: "iot")
  |> range(start: -task.every)
  |> filter(fn: (r) => r._measurement == "iot" and r._field != "seq")
  |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
  |> to(bucket: "iot_1m", org: "%s")
''' % INFLUX_ORG


def e4_downsampling():
    # raw bucket "iot" holds 1 day from E2. Retention: raw 7 d, rollup 365 d.
    recreate_bucket("iot_1m", retention_s=0)
    # register the continuous task (runs hourly in production)
    code, body = _req("POST", "/api/v2/tasks",
                      json.dumps({"orgID": org_id(), "flux": TASK_FLUX}))
    task_ok = code == 201
    # one-off backfill of the existing day with the same pipeline
    backfill = TASK_FLUX.split("\n", 2)[2].replace(
        "range(start: -task.every)",
        f"range(start: {START_EPOCH}, stop: {START_EPOCH + DAY})")
    t = time.perf_counter()
    code, body = flux(backfill)
    backfill_s = time.perf_counter() - t
    assert code == 200, body[:300]
    wait_compaction()

    def count(bucket):
        c, b = flux(f'from(bucket:"{bucket}") |> range(start: 0) '
                    f'|> filter(fn:(r)=> r._field=="temp") |> count() '
                    f'|> group() |> sum()')
        return int(parse_csv(b)[0]["_value"])

    raw_q = ('from(bucket:"iot") |> range(start: 0) '
             '|> filter(fn:(r)=> r._field=="temp") '
             '|> aggregateWindow(every: 1h, fn: mean, createEmpty: false)')
    ds_q = raw_q.replace('"iot"', '"iot_1m"')
    lat = {}
    for label, q in (("raw", raw_q), ("downsampled", ds_q)):
        xs = []
        for i in range(QREPS + 2):
            t = time.perf_counter()
            c, _ = flux(q)
            if i >= 2:
                xs.append(time.perf_counter() - t)
        lat[label] = ms_stats(xs)
    # accuracy: max abs error of hourly means, raw vs downsampled
    a = {(r["device"], r["_time"]): float(r["_value"])
         for r in parse_csv(flux(raw_q)[1])}
    b = {(r["device"], r["_time"]): float(r["_value"])
         for r in parse_csv(flux(ds_q)[1])}
    err = max(abs(a[k] - b[k]) for k in a if k in b)
    out = {"task_registered": task_ok, "backfill_s": backfill_s,
           "raw_temp_points": count("iot"), "ds_temp_points": count("iot_1m"),
           "raw_mb": influx_bucket_disk_mb("iot"),
           "ds_mb": influx_bucket_disk_mb("iot_1m"),
           "latency": lat, "hourly_mean_max_abs_err": err,
           "matched_windows": len([k for k in a if k in b])}
    print("E4", out, flush=True)
    save("e4_downsampling.json", out)
    return out


# ------------------------------------------------------------------- E5 ----
def e5_integrity():
    out = {}
    recreate_bucket("integrity")
    rows = list(generate(10_000))
    write_lines("integrity", [lp_proposed(r) for r in rows])

    def cnt():
        c, b = flux('from(bucket:"integrity") |> range(start: 0) '
                    '|> filter(fn:(r)=> r._field=="temp") |> count() '
                    '|> group() |> sum()')
        return int(parse_csv(b)[0]["_value"])

    before = cnt()
    # 1) idempotent re-delivery (at-least-once gateways resend batches)
    write_lines("integrity", [lp_proposed(r) for r in rows[:5000]])
    out["duplicate_redelivery"] = {"before": before, "after": cnt()}
    # 2) last-write-wins on the same series + timestamp
    r0 = rows[0]
    fixed = list(r0)
    fixed[5] = 99.999
    write_lines("integrity", [lp_proposed(fixed)])
    c, b = flux(f'from(bucket:"integrity") |> range(start: {r0[0]}, '
                f'stop: {r0[0] + 1}) |> filter(fn:(r)=> r.device=="{r0[1]}" '
                f'and r._field=="temp")')
    out["last_write_wins"] = {"old": r0[5],
                              "stored": float(parse_csv(b)[0]["_value"])}
    # 3) late / out-of-order data (timestamp one hour earlier than stream)
    late = list(rows[-1])
    late[0] = START_EPOCH - 3600
    code, _ = write_lines("integrity", [lp_proposed(late)])
    out["out_of_order_write_status"] = code
    # 4) field type enforcement (string into a float field)
    code, body = write_lines(
        "integrity", [f'iot,building=B0,floor=F0,device=dev0000 '
                      f'temp="hot" {START_EPOCH + 5}'])
    out["type_conflict"] = {"status": code,
                            "message": body.decode()[:160]}
    # 5) cross-system equality: Q4 results identical in SQLite and InfluxDB
    con = sqlite3.connect(os.path.join(RESULTS_DIR, "bench.sqlite"))
    sq = dict(con.execute(
        "SELECT device_id, max(temp) FROM readings GROUP BY device_id"))
    c, b = flux('from(bucket:"iot") |> range(start: 0) '
                '|> filter(fn:(r)=> r._field=="temp") |> max()')
    inf = {r["device"]: float(r["_value"]) for r in parse_csv(b)}
    out["q4_equal_devices"] = sum(
        1 for d in sq if abs(sq[d] - inf.get(d, 1e9)) < 1e-9)
    out["q4_total_devices"] = len(sq)
    c2, b2 = flux('from(bucket:"iot") |> range(start: 0) '
                  '|> filter(fn:(r)=> r._field=="temp") |> count() '
                  '|> group() |> sum()')
    out["row_count_sqlite"] = con.execute(
        "SELECT count(*) FROM readings").fetchone()[0]
    out["row_count_influx"] = int(parse_csv(b2)[0]["_value"])
    con.close()
    print("E5", out, flush=True)
    save("e5_integrity.json", out)
    return out


# ------------------------------------------------------------------- E6 ----
def e6_access_control():
    oid = org_id()
    iot = bucket_id("iot")
    other = bucket_id("integrity")

    def make(perms, desc):
        body = {"orgID": oid, "description": desc, "permissions": [
            {"action": a, "resource": {"type": "buckets", "id": bid,
                                       "orgID": oid}} for a, bid in perms]}
        c, b = _req("POST", "/api/v2/authorizations", json.dumps(body))
        assert c == 201, b
        return json.loads(b)["token"]

    tokens = {
        "dashboard (read iot)": make([("read", iot)], "dashboard-ro"),
        "gateway (write iot)": make([("write", iot)], "gateway-wo"),
    }
    probe_line = [f"iot,building=B0,floor=F0,device=dev9999 temp=1.0 "
                  f"{START_EPOCH + 3}"]
    read_q = 'from(bucket:"%s") |> range(start: 0) |> limit(n: 1)'
    out = {}
    for name, tok in tokens.items():
        out[name] = {
            "read iot": flux(read_q % "iot", token=tok)[0],
            "write iot": write_lines("iot", probe_line, token=tok)[0],
            "read other bucket": flux(read_q % "integrity", token=tok)[0],
            "write other bucket": write_lines("integrity", probe_line,
                                              token=tok)[0],
            "create bucket": _req("POST", "/api/v2/buckets", json.dumps(
                {"orgID": oid, "name": "rogue"}), token=tok)[0],
        }
    out["invalid token"] = {
        "read iot": flux(read_q % "iot", token="not-a-real-token")[0]}
    # remove the probe point written by the gateway token
    _req("POST", f"/api/v2/delete?org={INFLUX_ORG}&bucket=iot", json.dumps(
        {"start": "2025-12-01T00:00:00Z", "stop": "2026-02-01T00:00:00Z",
         "predicate": 'device="dev9999"'}))
    print("E6", out, flush=True)
    save("e6_access.json", out)
    return out


if __name__ == "__main__":
    which = sys.argv[1:] or ["e1", "e2", "e3", "e4", "e5", "e6"]
    env = {"python": sys.version, "sqlite": sqlite3.sqlite_version,
           "influx_health": json.loads(_req("GET", "/health")[1]),
           "devices": N_DEVICES, "batch": BATCH, "reps": REPS,
           "query_reps": QREPS}
    save("environment.json", env)
    for w in which:
        globals()[{"e1": "e1_ingestion", "e2": "e2_queries",
                   "e3": "e3_schema", "e4": "e4_downsampling",
                   "e5": "e5_integrity", "e6": "e6_access_control"}[w]]()
