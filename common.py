"""Shared configuration, synthetic IoT data generator and InfluxDB HTTP helpers.

Scenario: a smart-campus IoT deployment. Every device reports four sensor
fields (temperature, humidity, co2, power) every 10 seconds.
"""
import json
import os
import random
import subprocess
import time
import urllib.error
import urllib.request

INFLUX_URL = os.environ.get("INFLUX_URL", "http://127.0.0.1:8086")
INFLUX_TOKEN = os.environ.get("INFLUX_TOKEN", "seg2102-local-test-token")
INFLUX_ORG = os.environ.get("INFLUX_ORG", "seg2102")

START_EPOCH = 1767225600          # 2026-01-01T00:00:00Z
INTERVAL_S = 10                   # one reading every 10 s
N_DEVICES = 200                   # 4 buildings x 5 floors x 10 rooms
BUILDINGS = 4
FLOORS = 5
SEED = 2102

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(HERE, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


def device_meta(d):
    b = d % BUILDINGS
    f = (d // BUILDINGS) % FLOORS
    return f"dev{d:04d}", f"B{b}", f"F{f}"


def generate(n_points, seed=SEED):
    """Yield (ts, device_id, building, floor, seq, temp, hum, co2, power).

    Points are produced timestamp-major (all devices at t0, then t1, ...)
    exactly as a gateway would forward them.
    """
    rng = random.Random(seed)
    metas = [device_meta(d) for d in range(N_DEVICES)]
    base = [(21 + rng.random() * 4, 45 + rng.random() * 10,
             420 + rng.random() * 80, 100 + rng.random() * 50)
            for _ in range(N_DEVICES)]
    seq = 0
    step = 0
    while seq < n_points:
        ts = START_EPOCH + step * INTERVAL_S
        hour = (step * INTERVAL_S / 3600.0) % 24
        occ = 1.0 if 8 <= hour <= 18 else 0.2   # daily occupancy pattern
        for d in range(N_DEVICES):
            if seq >= n_points:
                break
            t0, h0, c0, p0 = base[d]
            temp = round(t0 + 1.5 * occ + rng.gauss(0, 0.15), 3)
            hum = round(h0 - 3 * occ + rng.gauss(0, 0.5), 3)
            co2 = round(c0 + 350 * occ + rng.gauss(0, 15), 2)
            power = round(p0 * (0.4 + occ) + rng.gauss(0, 3), 2)
            did, b, f = metas[d]
            yield ts, did, b, f, seq, temp, hum, co2, power
            seq += 1
        step += 1


# ---------------------------------------------------------------- InfluxDB --
def _req(method, path, body=None, ctype="application/json", token=None,
         accept=None):
    url = INFLUX_URL + path
    data = body.encode() if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Token {token or INFLUX_TOKEN}")
    if body is not None:
        req.add_header("Content-Type", ctype)
    if accept:
        req.add_header("Accept", accept)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def org_id():
    st, b = _req("GET", f"/api/v2/orgs?org={INFLUX_ORG}")
    return json.loads(b)["orgs"][0]["id"]


def bucket_id(name):
    st, b = _req("GET", f"/api/v2/buckets?name={name}&org={INFLUX_ORG}")
    bs = json.loads(b).get("buckets", [])
    return bs[0]["id"] if bs else None


def recreate_bucket(name, retention_s=0):
    bid = bucket_id(name)
    if bid:
        _req("DELETE", f"/api/v2/buckets/{bid}")
    body = json.dumps({"orgID": org_id(), "name": name,
                       "retentionRules": [{"type": "expire",
                                           "everySeconds": retention_s}]
                       if retention_s else []})
    st, b = _req("POST", "/api/v2/buckets", body)
    assert st == 201, b
    return json.loads(b)["id"]


def write_lines(bucket, lines, token=None):
    st, b = _req("POST",
                 f"/api/v2/write?org={INFLUX_ORG}&bucket={bucket}&precision=s",
                 "\n".join(lines), ctype="text/plain; charset=utf-8",
                 token=token)
    return st, b


def flux(query, token=None):
    st, b = _req("POST", f"/api/v2/query?org={INFLUX_ORG}",
                 json.dumps({"query": query, "type": "flux",
                             "dialect": {"annotations": []}}),
                 token=token, accept="application/csv")
    return st, b.decode("utf-8", "replace")


def parse_csv(text):
    """Return rows (list of dict) from an un-annotated Flux CSV response."""
    rows, header = [], None
    for line in text.splitlines():
        if not line.strip():
            header = None
            continue
        cells = line.rstrip("\r").split(",")
        if header is None:
            header = cells
            continue
        rows.append(dict(zip(header, cells)))
    return rows


def influxd_rss_mb():
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-Process influxd | Measure-Object WorkingSet64 -Sum).Sum"],
        capture_output=True, text=True).stdout.strip()
    try:
        return int(out) / 1e6
    except ValueError:
        return float("nan")


def dir_size_mb(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total / 1e6


def save(name, obj):
    with open(os.path.join(RESULTS_DIR, name), "w") as fh:
        json.dump(obj, fh, indent=2)


def timed(fn, *a, **k):
    t = time.perf_counter()
    r = fn(*a, **k)
    return time.perf_counter() - t, r
