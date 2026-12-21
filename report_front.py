"""Draft 2 report text: title, abstract, Sections I-III. Citation markers: [@key,key2]."""

TITLE = ("Cardinality-Aware Tiered Storage: A Schema-Level Method for "
         "Scalable, Consistent and Access-Controlled IoT Telemetry in InfluxDB")

KEYWORDS = ("Time-series database, InfluxDB, NoSQL, series cardinality, "
            "downsampling, ablation study, access control")

# (key, problem, method, findings)  -- Table I, sorted by citation number at build
LIT_TABLE = [
    ("grzesik20", "Choosing a store for sensor data on resource-limited edge nodes.",
     "Benchmark of TimescaleDB, InfluxDB, Riak TS, PostgreSQL and SQLite on a Raspberry Pi.",
     "Single-board nodes can aggregate data; PostgreSQL and InfluxDB gave the fastest reads."),
    ("hao21", "No benchmark modelled real IoT monitoring with concurrent ingest and query.",
     "TS-Benchmark: wind-farm data model; stress mode injecting data during queries.",
     "Mixed workloads expose differences that load-only tests hide."),
    ("wang21heracles", "Prometheus-style monitoring stores waste space and flush inefficiently.",
     "Heracles: shared-timestamp storage and a two-level epoch memory manager.",
     "Outperformed LevelDB- and Parquet-based integrations inside Prometheus tsdb."),
    ("mostafa22", "TSDB ingestion behaviour as stored data grows is poorly studied.",
     "SciTS: scaling workload and five scientific/IIoT queries on four engines.",
     "InfluxDB's LSM-style engine gave about 3.5× ingestion speed-up; ClickHouse led overall."),
    ("shah22", "Synthetic benchmarks may misrepresent real workloads.",
     "TS-Benchmark on real data: InfluxDB, TimescaleDB, Druid, Cassandra.",
     "InfluxDB ranked best overall (about 5× TimescaleDB on IoT); real and synthetic results differ."),
    ("simanjuntak22", "A single relational DB for all services reduces reliability of an IoT health system.",
     "Microservice design with multiple TSDB (InfluxDB) instances vs PostgreSQL.",
     "PostgreSQL time-windowed aggregation took 46.9–77.6% longer than InfluxDB."),
    ("wang22timeunion", "TSMS must serve hot and cold data across local and cloud storage.",
     "TimeUnion: unified data model and architecture over hybrid cloud storage.",
     "Design reference for placing hot and cold time partitions on different tiers."),
    ("liakos22", "Floating-point series compress poorly with general codecs.",
     "Chimp: streaming lossless float compression refining Gorilla's XOR scheme.",
     "Higher compression ratio than Gorilla with comparable speed."),
    ("xiao22", "Which encoding suits which kind of series is unclear.",
     "Qualitative and quantitative analysis of encodings in Apache IoTDB by data feature.",
     "Scale, delta, repetition and monotonicity determine the best encoding."),
    ("barez23", "Selecting a database for high-frequency financial data.",
     "Benchmark of kdb+, InfluxDB, TimescaleDB and ClickHouse.",
     "kdb+ fastest; InfluxDB had the best compression ratio (83.73%)."),
    ("khelifati23", "Monitoring workloads lack a realistic, scalable TSDB benchmark.",
     "TSM-Bench (base paper): water-monitoring queries, GAN+LSH data generator, 7 systems.",
     "LSM-based engines give the best query performance under high insertion rates."),
    ("wang23iotdb", "IoT data has evolving schema, delayed arrivals and high concurrency.",
     "Apache IoTDB with the TsFile format and a delayed-data handling engine.",
     "Outperformed InfluxDB, TimescaleDB, KairosDB, Parquet and ORC on real loads."),
    ("fang23", "Many co-sampled series duplicate timestamp columns.",
     "Grouping correlated series to share timestamps in columnar storage.",
     "Grouping reduces storage and improves query performance."),
    ("li23elf", "XOR float compression leaves many non-zero trailing bits.",
     "Elf: erase low-order mantissa bits, then XOR-encode; lossless restore.",
     "Better than nine competitors on 22 datasets."),
    ("chiarot23", "Fragmented knowledge of time-series compression methods.",
     "Survey and taxonomy of lossless and lossy techniques (five families).",
     "No single codec dominates; trade-offs depend on data and query needs."),
    ("bagher23", "Outsourced time-series queries leak access patterns.",
     "TimeClave: SGX enclave with read-optimised ORAM over interval summaries.",
     "Up to 2.5× lower latency than an ORAM baseline, about 22K queries/s."),
    ("althaus24", "Practitioners cannot easily choose a TSDB for their own workload.",
     "SEER: configurable end-to-end toolkit built on TSM-Bench.",
     "Recommends a system per use case from user-defined query portfolios."),
    ("zhao24", "Generic file formats ignore IoT device-oriented access patterns.",
     "Apache TsFile: device-organised file format with device-level indexes.",
     "Evaluated on ingestion rate, latency and compactness for IoT data."),
    ("xia24", "Encoding choice must adapt to each series' features.",
     "Extended IoTDB encoding study with learned encoding recommendation.",
     "Feature-based recommendation selects suitable encodings per series."),
    ("hou24", "High series cardinality causes InfluxDB memory blow-up.",
     "M-InfluxDB: reduce the number of series decompressed into the buffer.",
     "At concurrency 100,000, memory fell to 23.9% of stock InfluxDB."),
    ("abduvakhobov24", "Massive high-frequency wind-turbine data is costly to store.",
     "ModelarDB: model-based (lossy, error-bounded) compression at scale.",
     "Error-bounded model storage scales to massive high-frequency data."),
    ("mostafa26", "Benchmarks test too few workload dimensions to guide TSDB choice.",
     "SciTSv2: six dimensions (parallelism, batching, regularity, multi-variate, mixed, system metrics) on 4 TSDBs.",
     "InfluxDB Q1-B latency rose 23.7 to 698 ms from 1 to 24 fields; CPU-bound up to 98%."),
    ("tang25", "Decompression dominates time-series query and ingest cost.",
     "CompressIoTDB: homomorphic compression integrated into Apache IoTDB.",
     "Average 53.4% throughput gain and 20% memory reduction."),
]

# IEEE "algorithmic" style. Each entry: (kind, indent level, text, comment).
# kind: "req"/"ens" = Require/Ensure lines (unnumbered), "ln" = numbered line.
# Markup: **bold keyword**, *italic variable*, ^SMALL CAPS function^, _{subscript}.
ALGO1 = [
    ("req", 0, "reading *r* = (*ts*, *T*_{r}, *V*) with tag set *T*_{r} and field set *V*; "
               "bounded tag domain *D* = {building, floor, device}; batch size *B*; "
               "write-only token *k*_{w}", ""),
    ("ens", 0, "readings written to bucket *raw* in batches of *B*", ""),
    ("ln", 0, "**procedure** ^CatsWrite^(*r*, *W*)", "*W*: write buffer"),
    ("ln", 1, "**for each** tag key *t* ∈ *T*_{r} **do**", ""),
    ("ln", 2, "**if** *t* ∉ *D* **then**", ""),
    ("ln", 3, "move *t* from *T*_{r} to *V*", "Rule 1"),
    ("ln", 2, "**end if**", ""),
    ("ln", 1, "**end for**", ""),
    ("ln", 1, "*ts* ← ⌊*ts*⌋_{s}", "Rule 2b: second precision"),
    ("ln", 1, "*W* ← *W* ∪ {^LineProtocol^(*r*)}", ""),
    ("ln", 1, "**if** |*W*| ≥ *B* **then**", "Rule 2a"),
    ("ln", 2, "**repeat**", ""),
    ("ln", 3, "*status* ← ^Post^(*W*, precision = s, *k*_{w})", "Rule 4"),
    ("ln", 2, "**until** *status* ∉ 5xx", "idempotent retry"),
    ("ln", 2, "*W* ← ∅", ""),
    ("ln", 1, "**end if**", ""),
    ("ln", 0, "**end procedure**", ""),
]

ALGO2 = [
    ("req", 0, "raw bucket *R* (7-day retention); rollup bucket *M* (365-day retention); "
               "period *P* = 1 h; window Δ = 1 min", ""),
    ("ens", 0, "one-minute mean aggregates of every series written to *M*", ""),
    ("ln", 0, "**procedure** ^Rollup^(*R*, *M*, *P*, Δ)", ""),
    ("ln", 1, "**loop**", "Rule 3: every *P*"),
    ("ln", 2, "*X* ← ^Read^(*R*, [*now* − *P*, *now*)) \\ {seq}", ""),
    ("ln", 2, "**for each** series *s* ∈ *X* **do**", "stamp = window start"),
    ("ln", 3, "**for each** window *w* of length Δ in *s* **do**", ""),
    ("ln", 4, "^Write^(*M*, *s*, ^Start^(*w*), ^Mean^(*w*))", ""),
    ("ln", 3, "**end for**", ""),
    ("ln", 2, "**end for**", ""),
    ("ln", 2, "^Wait^(*P*)", ""),
    ("ln", 1, "**end loop**", ""),
    ("ln", 0, "**end procedure**", ""),
]


from report_front4 import front_matter  # noqa: E402,F401
