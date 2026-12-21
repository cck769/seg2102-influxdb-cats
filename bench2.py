"""Draft-2 experiments (added after the course 'Final Assignment Tips').

  E4v2  downsampling task with timeSrc:"_start" (fixes window-label error)
  E7    client concurrency 1/2/4/8 writers + influxd CPU and RAM
  E8    mixed workload: analytical reads while ingesting
  E9    query selectivity: devices (1/10/50/200) x time range (1/6/24 h)
  E10   ablation of the four CATS rules

Requires the 1-day bucket "iot" created by bench.py (E2).
Run:  python bench2.py [e4v2 e7 e8 e9 e10]
"""
import json
import os
import random
import sqlite3
import statistics as st
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from bench import (BATCH, DAY, influx_ingest, lp_naive, lp_proposed, ms_stats,
                   sqlite_fresh, sqlite_ingest)
from common import (INFLUX_ORG, INFLUX_TOKEN, RESULTS_DIR, START_EPOCH, _req,
                    bucket_id, flux, generate, org_id, parse_csv,
                    recreate_bucket, save, write_lines)

ENGINE = os.environ.get("INFLUX_ENGINE")
SQLITE_PATH = os.path.join(RESULTS_DIR, "bench.sqlite")
NCPU = os.cpu_count()


# ------------------------------------------------------------ resources --
def influxd_cpu_s():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-Process influxd).CPU"],
                         capture_output=True, text=True).stdout.strip()
    return float(out.splitlines()[0]) if out else float("nan")


class RssSampler(threading.Thread):
    """Samples influxd working set about once per second."""

    def __init__(self):
        super().__init__(daemon=True)
        self.peak = 0.0
        self.stop_ev = threading.Event()

    def run(self):
        while not self.stop_ev.is_set():
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-Process influxd).WorkingSet64"],
                capture_output=True, text=True).stdout.strip()
            try:
                self.peak = max(self.peak, int(out.splitlines()[0]) / 1e6)
            except (ValueError, IndexError):
                pass
            self.stop_ev.wait(0.5)

    def stop(self):
        self.stop_ev.set()
        self.join()
        return self.peak


def tsm_mb(bucket):
    bid = bucket_id(bucket)
    tot = 0
    for root, _, files in os.walk(os.path.join(ENGINE, "data", bid)):
        if "_series" in root:
            continue
        tot += sum(os.path.getsize(os.path.join(root, f))
                   for f in files if f.endswith(".tsm"))
    return tot / 1e6


def influx_ingest_parallel(bucket, lines, writers, batch=BATCH, precision="s"):
    batches = [lines[i:i + batch] for i in range(0, len(lines), batch)]

    def send(b):
        code, body = _req("POST", f"/api/v2/write?org={INFLUX_ORG}"
                          f"&bucket={bucket}&precision={precision}",
                          "\n".join(b), ctype="text/plain; charset=utf-8")
        if code != 204:
            raise RuntimeError(f"{code} {body[:200]}")

    t = time.perf_counter()
    with ThreadPoolExecutor(max_workers=writers) as ex:
        list(ex.map(send, batches))
    return time.perf_counter() - t


# ----------------------------------------------------------------- E4v2 --
TASK_V2 = '''option task = {name: "downsample_iot_1m_v2", every: 1h, offset: 1m}

from(bucket: "iot")
  |> range(start: -task.every)
  |> filter(fn: (r) => r._measurement == "iot" and r._field != "seq")
  |> aggregateWindow(every: 1m, fn: mean, createEmpty: false, timeSrc: "_start")
  |> to(bucket: "iot_1m_v2", org: "%s")
''' % INFLUX_ORG


def e4v2():
    recreate_bucket("iot_1m_v2")
    code, _ = _req("POST", "/api/v2/tasks",
                   json.dumps({"orgID": org_id(), "flux": TASK_V2}))
    backfill = TASK_V2.split("\n", 2)[2].replace(
        "range(start: -task.every)",
        f"range(start: {START_EPOCH}, stop: {START_EPOCH + DAY})")
    t = time.perf_counter()
    c, b = flux(backfill)
    bf = time.perf_counter() - t
    assert c == 200, b[:300]
    time.sleep(60)
    raw_q = ('from(bucket:"iot") |> range(start: 0) '
             '|> filter(fn:(r)=> r._field=="temp") '
             '|> aggregateWindow(every: 1h, fn: mean, createEmpty: false)')
    ds_q = raw_q.replace('"iot"', '"iot_1m_v2"')
    lat = {}
    for label, q in (("raw", raw_q), ("downsampled_v2", ds_q)):
        xs = []
        for i in range(17):
            t = time.perf_counter()
            flux(q)
            if i >= 2:
                xs.append(time.perf_counter() - t)
        lat[label] = ms_stats(xs)
    a = {(r["device"], r["_time"]): float(r["_value"])
         for r in parse_csv(flux(raw_q)[1])}
    b = {(r["device"], r["_time"]): float(r["_value"])
         for r in parse_csv(flux(ds_q)[1])}
    common = [k for k in a if k in b]
    out = {"task_registered": code == 201, "backfill_s": bf,
           "matched_windows": len(common),
           "max_abs_err": max(abs(a[k] - b[k]) for k in common),
           "tsm_raw_mb": tsm_mb("iot"), "tsm_ds_mb": tsm_mb("iot_1m_v2"),
           "latency": lat}
    print("E4v2", out, flush=True)
    save("e4v2_downsampling.json", out)


# ------------------------------------------------------------------- E7 --
def e7():
    n = 432_000
    rows = list(generate(n))
    lines = [lp_proposed(r) for r in rows]
    out = {"points": n, "influx": {}, "sqlite": {}}
    for w in (1, 2, 4, 8):
        tps, cpu, rss = [], [], []
        for rep in range(3):
            recreate_bucket("conc")
            sampler = RssSampler()
            sampler.start()
            c0 = influxd_cpu_s()
            dt = influx_ingest_parallel("conc", lines, w)
            c1 = influxd_cpu_s()
            rss.append(sampler.stop())
            tps.append(n / dt)
            cpu.append((c1 - c0) / dt / NCPU * 100)
            print(f"E7 influx w={w} rep={rep} {n / dt:,.0f} pts/s "
                  f"cpu={cpu[-1]:.0f}% rss={rss[-1]:.0f}MB", flush=True)
        out["influx"][w] = {"pts_per_s": tps, "cpu_pct": cpu, "peak_rss_mb": rss}
    sq_rows = [tuple(r) for r in rows]
    for w in (1, 2, 4):
        tps = []
        for rep in range(3):
            con = sqlite_fresh(SQLITE_PATH)
            con.close()
            parts = [sq_rows[i::w] for i in range(w)]

            def work(part):
                c = sqlite3.connect(SQLITE_PATH, timeout=120)
                c.execute("PRAGMA synchronous=NORMAL")
                sqlite_ingest(c, part)
                c.close()

            t = time.perf_counter()
            with ThreadPoolExecutor(max_workers=w) as ex:
                list(ex.map(work, parts))
            dt = time.perf_counter() - t
            tps.append(n / dt)
            print(f"E7 sqlite w={w} rep={rep} {n / dt:,.0f} pts/s", flush=True)
        out["sqlite"][w] = {"pts_per_s": tps}
    save("e7_concurrency.json", out)


# ------------------------------------------------------------------- E8 --
Q3_FLUX = ('from(bucket:"iot") |> range(start: {a}, stop: {b}) '
           '|> filter(fn:(r)=> r.building=="B1" and '
           '(r._field=="temp" or r._field=="co2")) '
           '|> aggregateWindow(every: 5m, fn: mean, createEmpty: false)')
Q3_SQL = ("SELECT device_id, (ts/300)*300 AS b, avg(temp), avg(co2) FROM readings "
          "WHERE building='B1' AND ts>={a} AND ts<{b} GROUP BY device_id, b")


def _day2_rows(n):
    for r in generate(n, seed=99):
        r = list(r)
        r[0] += DAY
        yield tuple(r)


def e8():
    t0 = START_EPOCH + 12 * 3600
    rng = dict(a=t0, b=t0 + 6 * 3600)
    day2 = list(_day2_rows(432_000))
    out = {}
    # ---------------- InfluxDB: 4 writers + 1 reader
    lines = [lp_proposed(r) for r in day2]

    def read_loop(fn, stop, xs):
        while not stop.is_set():
            t = time.perf_counter()
            fn()
            xs.append(time.perf_counter() - t)

    idle = []
    for _ in range(17):
        t = time.perf_counter()
        flux(Q3_FLUX.format(**rng))
        idle.append(time.perf_counter() - t)
    stop, busy = threading.Event(), []
    th = threading.Thread(target=read_loop, args=(
        lambda: flux(Q3_FLUX.format(**rng)), stop, busy))
    th.start()
    dt = influx_ingest_parallel("iot", lines, 4)
    stop.set()
    th.join()
    out["influx"] = {"idle": ms_stats(idle[2:]), "under_write": ms_stats(busy),
                     "write_pts_per_s": len(lines) / dt, "reads": len(busy)}
    # clean day-2 data out of iot
    _req("POST", f"/api/v2/delete?org={INFLUX_ORG}&bucket=iot", json.dumps(
        {"start": "2026-01-02T00:00:00Z", "stop": "2026-01-03T00:00:00Z"}))
    print("E8 influx", out["influx"], flush=True)
    # ---------------- SQLite: rebuild day 1, then 1 writer + 1 reader (WAL)
    con = sqlite_fresh(SQLITE_PATH)
    sqlite_ingest(con, [tuple(r) for r in generate(1_728_000)])
    con.execute("ANALYZE")
    con.close()
    rd = sqlite3.connect(SQLITE_PATH, check_same_thread=False, timeout=120)
    idle = []
    for _ in range(9):
        t = time.perf_counter()
        rd.execute(Q3_SQL.format(**rng)).fetchall()
        idle.append(time.perf_counter() - t)
    stop, busy = threading.Event(), []
    th = threading.Thread(target=read_loop, args=(
        lambda: rd.execute(Q3_SQL.format(**rng)).fetchall(), stop, busy))
    th.start()
    wc = sqlite3.connect(SQLITE_PATH, timeout=120)
    t = time.perf_counter()
    sqlite_ingest(wc, day2)
    dt = time.perf_counter() - t
    stop.set()
    th.join()
    wc.execute("DELETE FROM readings WHERE ts >= ?", (START_EPOCH + DAY,))
    wc.commit()
    wc.close()
    out["sqlite"] = {"idle": ms_stats(idle[2:]), "under_write": ms_stats(busy),
                     "write_pts_per_s": len(day2) / dt, "reads": len(busy)}
    print("E8 sqlite", out["sqlite"], flush=True)
    save("e8_mixed.json", out)


# ------------------------------------------------------------------- E9 --
def e9():
    con = sqlite3.connect(SQLITE_PATH)
    sel = {1: ('r.device=="dev0042"', "device_id='dev0042'"),
           10: ('r.building=="B1" and r.floor=="F0"', "building='B1' AND floor='F0'"),
           50: ('r.building=="B1"', "building='B1'"),
           200: ("true", "1=1")}
    t0 = START_EPOCH
    out = []
    for hours in (1, 6, 24):
        for ndev, (fp, sp) in sel.items():
            fq = (f'from(bucket:"iot") |> range(start: {t0}, stop: {t0 + hours * 3600}) '
                  f'|> filter(fn:(r)=> r._field=="temp" and {fp}) '
                  f'|> aggregateWindow(every: 5m, fn: mean, createEmpty: false)')
            sq = (f"SELECT device_id, (ts/300)*300 b, avg(temp) FROM readings "
                  f"WHERE {sp} AND ts>={t0} AND ts<{t0 + hours * 3600} "
                  f"GROUP BY device_id, b")
            fi, si = [], []
            for i in range(7):
                t = time.perf_counter()
                c, _ = flux(fq)
                fi.append(time.perf_counter() - t)
                t = time.perf_counter()
                con.execute(sq).fetchall()
                si.append(time.perf_counter() - t)
            rec = {"hours": hours, "devices": ndev,
                   "points_scanned": ndev * hours * 360,
                   "influx": ms_stats(fi[2:]), "sqlite": ms_stats(si[2:])}
            print("E9", hours, ndev, rec["influx"]["median_ms"],
                  rec["sqlite"]["median_ms"], flush=True)
            out.append(rec)
    con.close()
    save("e9_selectivity.json", out)


# ------------------------------------------------------------------ E10 --
def lp_ns(r, rng):
    ts, did, b, f, seq, t, h, c, p = r
    ns = ts * 1_000_000_000 + rng.randrange(0, 1_000_000)   # arrival jitter
    return (f"iot,building={b},floor={f},device={did} "
            f"temp={t},hum={h},co2={c},power={p},seq={seq}i {ns}")


def e10():
    n = 216_000
    rows = list(generate(n))
    rng = random.Random(7)
    variants = {
        "CATS (all rules)": ([lp_proposed(r) for r in rows], BATCH, "s"),
        "- Rule 1 (unbounded tag)": ([lp_naive(r) for r in rows], BATCH, "s"),
        "- Rule 2a (batch = 100)": ([lp_proposed(r) for r in rows], 100, "s"),
        "- Rule 2b (ns timestamps)": ([lp_ns(r, rng) for r in rows], BATCH, "ns"),
    }
    out = {}
    q = ('from(bucket:"abl") |> range(start: 0) '
         '|> filter(fn:(r)=> r._field=="temp") |> group(columns:["device"]) '
         '|> aggregateWindow(every: 1h, fn: mean, createEmpty: false)')
    for name, (lines, batch, prec) in variants.items():
        tps = []
        for rep in range(3):
            recreate_bucket("abl")
            dt = influx_ingest_parallel("abl", lines, 1, batch, prec)
            tps.append(n / dt)
        time.sleep(60)
        lat = []
        for i in range(7):
            t = time.perf_counter()
            flux(q)
            if i >= 2:
                lat.append(time.perf_counter() - t)
        out[name] = {"pts_per_s": tps, "tsm_mb": tsm_mb("abl"),
                     "query": ms_stats(lat)}
        print("E10", name, round(st.median(tps)), out[name]["tsm_mb"],
              out[name]["query"]["median_ms"], flush=True)
    # Rule 4: what an all-access token on a gateway could do (throw-away bucket)
    recreate_bucket("victim")
    write_lines("victim", [f"iot,device=dev0000 temp=1 {START_EPOCH}"])
    vid = bucket_id("victim")
    acts = {
        "read any bucket": flux('from(bucket:"victim") |> range(start: 0)')[0],
        "delete points": _req("POST", f"/api/v2/delete?org={INFLUX_ORG}&bucket=victim",
                              json.dumps({"start": "1970-01-01T00:00:00Z",
                                          "stop": "2100-01-01T00:00:00Z"}))[0],
        "create token": _req("POST", "/api/v2/authorizations", json.dumps(
            {"orgID": org_id(), "description": "rogue",
             "permissions": [{"action": "read", "resource": {
                 "type": "buckets", "id": vid, "orgID": org_id()}}]}))[0],
        "delete bucket": _req("DELETE", f"/api/v2/buckets/{vid}")[0],
    }
    out["- Rule 4 (all-access token on gateway)"] = {"actions": acts}
    print("E10 rule4", acts, flush=True)
    save("e10_ablation.json", out)


def e10b():
    """Same four misuse actions as E10 Rule 4, attempted with a CATS write-only token."""
    oid = org_id()
    recreate_bucket("victim")
    write_lines("victim", [f"iot,device=dev0000 temp=1 {START_EPOCH}"])
    vid, iot = bucket_id("victim"), bucket_id("iot")
    c, b = _req("POST", "/api/v2/authorizations", json.dumps(
        {"orgID": oid, "description": "gateway-wo", "permissions": [
            {"action": "write", "resource": {"type": "buckets", "id": iot,
                                             "orgID": oid}}]}))
    tok = json.loads(b)["token"]
    acts = {
        "read any bucket": flux('from(bucket:"victim") |> range(start: 0)',
                                token=tok)[0],
        "delete points": _req("POST", f"/api/v2/delete?org={INFLUX_ORG}&bucket=victim",
                              json.dumps({"start": "1970-01-01T00:00:00Z",
                                          "stop": "2100-01-01T00:00:00Z"}),
                              token=tok)[0],
        "create token": _req("POST", "/api/v2/authorizations", json.dumps(
            {"orgID": oid, "description": "rogue", "permissions": [
                {"action": "read", "resource": {"type": "buckets", "id": vid,
                                                "orgID": oid}}]}), token=tok)[0],
        "delete bucket": _req("DELETE", f"/api/v2/buckets/{vid}", token=tok)[0],
    }
    _req("DELETE", f"/api/v2/buckets/{vid}")
    print("E10b scoped gateway", acts, flush=True)
    save("e10b_scoped_gateway.json", acts)


if __name__ == "__main__":
    for w in sys.argv[1:] or ["e4v2", "e7", "e8", "e9", "e10"]:
        globals()[w]()
