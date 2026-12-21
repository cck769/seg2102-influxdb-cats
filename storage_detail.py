"""E1b/E3b: break InfluxDB on-disk size into its components.

InfluxDB 2 pre-allocates a per-bucket series file (_series, 8 x 4 MiB segments)
regardless of how much data is stored, so the total bucket size mixes a fixed
overhead with the compressed data. This script loads each dataset once, waits
for full compaction and reports:
  tsm_mb    compressed TSM data files (the data itself)
  index_mb  TSI index + fields.idxl
  series_mb series file (_series)
  wal_mb    write-ahead log
"""
import os
import time

from bench import BATCH, SIZES, influx_ingest, lp_naive, lp_proposed
from common import bucket_id, generate, recreate_bucket, save

ENGINE = os.environ["INFLUX_ENGINE"]


def breakdown(bucket):
    bid = bucket_id(bucket)
    out = {"tsm_mb": 0, "index_mb": 0, "series_mb": 0, "wal_mb": 0}
    for root, _, files in os.walk(os.path.join(ENGINE, "data", bid)):
        for f in files:
            sz = os.path.getsize(os.path.join(root, f)) / 1e6
            if "_series" in root:
                out["series_mb"] += sz
            elif f.endswith(".tsm"):
                out["tsm_mb"] += sz
            else:
                out["index_mb"] += sz
    for root, _, files in os.walk(os.path.join(ENGINE, "wal", bid)):
        out["wal_mb"] += sum(os.path.getsize(os.path.join(root, f))
                             for f in files) / 1e6
    out["total_mb"] = sum(out.values())
    return out


def load_and_measure(bucket, lines, wait=90):
    recreate_bucket(bucket)
    influx_ingest(bucket, lines)
    time.sleep(wait)
    return breakdown(bucket)


if __name__ == "__main__":
    res = {"e1": [], "e3": {}, "e4": {}}
    for n in SIZES:
        rows = list(generate(n))
        b = load_and_measure("storage_probe", [lp_proposed(r) for r in rows])
        b["points"] = n
        b["values"] = n * 5
        b["bytes_per_value_tsm"] = b["tsm_mb"] * 1e6 / (n * 5)
        res["e1"].append(b)
        print("E1b", b, flush=True)
    rows = list(generate(SIZES[0]))
    for label, fmt in (("naive", lp_naive), ("proposed", lp_proposed)):
        res["e3"][label] = load_and_measure(f"probe_{label}",
                                            [fmt(r) for r in rows])
        print("E3b", label, res["e3"][label], flush=True)
    for name in ("iot", "iot_1m"):
        res["e4"][name] = breakdown(name)
    print("E4b", res["e4"], flush=True)
    save("storage_detail.json", res)
