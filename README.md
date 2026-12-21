# CATS: Cardinality-Aware Tiered Storage for IoT Telemetry on InfluxDB

Repository: <https://github.com/cck769/seg2102-influxdb-cats>

Code, raw results and figures for the SEG2102 Database Management Systems report
*"Cardinality-Aware Tiered Storage: A Schema-Level Method for Scalable, Consistent and
Access-Controlled IoT Telemetry in InfluxDB"*.

**What it does:** compares InfluxDB 2.7 (NoSQL time-series database) using the proposed CATS
schema rules against SQLite (relational baseline), a TSM-Bench-style InfluxDB baseline and a
high-cardinality InfluxDB schema, in 15 experiments on a synthetic smart-campus workload
(200 devices, 4 sensor fields, one reading every 10 s, up to 1.728 million readings).

CATS is four rules:

1. **Bounded tags.** Only building, floor and device are tags; unbounded values are fields.
2. **Batched, second-precision writes.** 5,000 points per request, timestamps in seconds.
3. **Rollup tier.** Raw data plus a continuously downsampled one-minute bucket.
4. **Least-privilege tokens.** Write-only tokens for gateways, read-only for dashboards.

---

## Key results

All numbers below are taken from the JSON files in [`results/`](results/).

| Experiment | Result | File |
|---|---|---|
| Ingestion, 1.728 M points (median of 3) | InfluxDB 40.4k pts/s vs SQLite 13.3k pts/s (3.0×) | `e1_ingestion.json` |
| Storage, 1.728 M points | InfluxDB TSM data 46.6 MB vs SQLite 174.0 MB (3.7× smaller) | `storage_detail.json` |
| Fleet-wide query Q4 (200 devices, 24 h) | InfluxDB 113 ms vs SQLite 7,009 ms (session 1); 59 vs 528 ms (session 3) | `e2_queries.json`, `e11_significance.json` |
| Single-device lookup Q1 | SQLite faster: 0.16 ms vs 20.3 ms | `e2_queries.json` |
| Schema: unbounded tag vs CATS | 216,000 vs 200 series; hourly query 13,210 ms vs 108 ms | `e3_schema.json` |
| Rollup tier (24-h dashboard) | 106 ms raw vs 56 ms rollup; hourly-mean error 5×10⁻¹⁴ °C | `e4v2_downsampling.json` |
| Concurrency, 1 → 8 writers | 68k → 250k pts/s | `e7_concurrency.json` |
| Mixed read/write | Q3 median +12% (InfluxDB) vs +23% (SQLite) while ingesting | `e8_mixed.json` |
| Query selectivity | SQLite wins for 1 device; InfluxDB wins for 10+ devices, up to 38× | `e9_selectivity.json` |
| Integrity tests | Duplicates idempotent, last-write-wins, late writes accepted, type conflicts rejected | `e5_integrity.json` |
| Access control | Scoped tokens refused all misuse actions; an all-access token allowed 4 of 4 | `e6_access.json`, `e10_ablation.json`, `e10b_scoped_gateway.json` |
| Leave-one-out ablation | Each rule removed in turn | `e10_ablation.json` |
| Cumulative ablation S0 → S3 | 4.5k → 96k pts/s; 113 → 6.0 MB; 12,819 → 65 ms | `e13_incremental.json` |
| Parameter sensitivity | Batch size 100–20,000; rollup interval 30 s–1 h | `e12_sensitivity.json` |
| Cardinality sweep (E15a, vs. SciTSv2) | 200 → 216,000 series: fleet query 45 ms → 11,527 ms (power-law exponent ≈ 1); CATS stays at 200 series, 94 ms | `e15a_cardinality.json` |
| Fields-per-point sweep (E15b, SciTSv2 Q1-B) | 1 → 24 fields: latency ×9.3 while values ×24, so cost per value falls | `e15b_fields.json` |
| Data realism (E15c) | Sensor floats 6.65 B/value vs random int32 7.01 B/value | `e15c_realism.json` |
| Significance (Holm–Bonferroni, α = 0.05) | 5 of 6 comparisons significant; ingestion at 216k points vs SQLite was **not** (95% CI 0.86–2.00) | `e11_significance.json` |

Run logs for every session are in `results/run_log*.txt`. `e3_schema_firstrun.json` is the
first E3 run, whose cardinality query failed; it was fixed and re-run (`e3_schema.json`), and
both are kept for transparency.

---

## Repository structure

| Path | Purpose |
|---|---|
| `common.py` | Synthetic workload generator (seed 2102) and InfluxDB HTTP helpers |
| `bench.py` | E1–E6: volume, queries, schema, rollup, integrity, access control |
| `storage_detail.py` | On-disk size breakdown (TSM data, index, series file, WAL) |
| `bench2.py` | E4v2, E7 concurrency, E8 mixed workload, E9 selectivity, E10/E10b ablation |
| `bench3.py` | E11 significance trials, E12 sensitivity, E13 cumulative ablation, E14 dataset profile |
| `bench4.py` | E15: tests the stated limitations of SciTSv2 (cardinality sweep, fields sweep, data realism) |
| `load_day1.py` | Reloads one day of data into bucket `iot` (needed before `bench2.py` / `bench3.py`) |
| `make_dashboard.py` | Creates the "CATS Smart-Campus Monitor" dashboard in the InfluxDB web UI |
| `fig_dashboard.py` | Renders that dashboard's cells from their stored Flux queries |
| `make_figures.py` | Builds every figure in `figures/` from `results/*.json` |
| `build_report.py`, `report_*.py` | Regenerate the Word report (latest draft) from the results |
| `results/` | Raw JSON results and run logs |
| `figures/` | All report figures (PNG, 300 dpi) |

---

## Environment used

- Laptop: Intel Core i5-1235U (10 cores / 12 threads), 8 GB RAM, KIOXIA 512 GB NVMe SSD, Windows 11 Home
- InfluxDB OSS 2.7.11 (single local node, TSM/TSI engine)
- SQLite 3.53.4 via Python's `sqlite3` module
- Python 3.15; library versions in `requirements.txt`

---

## How to reproduce

1. **Download InfluxDB OSS 2.7** for your OS from <https://www.influxdata.com/downloads/> and start it:

   ```bash
   influxd --engine-path ./influxdata/engine --bolt-path ./influxdata/influxd.bolt \
     --storage-cache-snapshot-write-cold-duration 5s \
     --storage-compact-full-write-cold-duration 15s
   ```

2. **Initial setup** (creates org `seg2102`, bucket `iot` and a local test token):

   ```bash
   curl -X POST http://127.0.0.1:8086/api/v2/setup -H "Content-Type: application/json" \
     -d '{"username":"benchuser","password":"benchpass123","org":"seg2102","bucket":"iot","token":"seg2102-local-test-token"}'
   ```

   These are throw-away test values for a local instance only. Do not reuse them anywhere else.

3. **Install dependencies and run:**

   ```bash
   pip install -r requirements.txt
   export INFLUX_ENGINE=./influxdata/engine   # used to measure on-disk size
   python bench.py            # E1-E6 (or e.g. "python bench.py e3 e5" for single experiments)
   python storage_detail.py
   python load_day1.py        # only if bucket "iot" is empty
   python bench2.py           # E4v2, E7-E10
   python bench2.py e10b
   python bench3.py           # E11-E14
   python bench4.py           # E15 (SciTSv2 limitations)
   python make_dashboard.py
   python fig_dashboard.py
   python make_figures.py
   python build_report.py     # needs Microsoft Word's MML2OMML.XSL for equations (set MML2OMML=path if elsewhere)
   ```

Runtime is about 1.5 hours in total on the laptop above, mostly the SQLite loads in E1 and E11.
Absolute numbers will differ on other hardware; the direction of each result should not.

---

## Base paper and reused components

- Base paper: A. Khelifati et al., "TSM-Bench: Benchmarking Time Series Database Systems for
  Monitoring Applications," *PVLDB* 16(11), 2023, doi:10.14778/3611479.3611532. Its artifact
  (github.com/eXascaleInfolab/TSM-Bench) requires Ubuntu 22 and 128 GB RAM and states no license,
  so its workload was re-implemented here; no TSM-Bench code is included.
- Reused software: InfluxDB OSS 2.7.11 (MIT License), SQLite (public domain), NumPy, SciPy,
  Matplotlib, python-docx. All other code in this repository was written for this study.
