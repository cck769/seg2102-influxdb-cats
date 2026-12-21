"""Reload the 1-day dataset into bucket "iot" (needed by bench2.py) without re-measuring."""
from bench import influx_ingest, lp_proposed
from common import generate, recreate_bucket

if __name__ == "__main__":
    recreate_bucket("iot")
    influx_ingest("iot", [lp_proposed(r) for r in generate(1_728_000)])
    print("loaded")
