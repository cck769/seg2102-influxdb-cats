"""Draft 4 front sections, structured to follow the SEG2102 brief (sections
1-4), the marking rubric and the sample report: Abstract, I Introduction,
II Literature Review (with per-article reviews), III Research Methodology
(brief's 4.1-4.7 headings), IV System Implementation."""

import report_front as F

# ---------------------------------------------------------------- reviews --
# One paragraph per reviewed study: problem, method, findings, relevance/limit.
ARTICLE_REVIEWS = [
    ("Benchmarking time-series databases", [
        "Grzesik and Mrozek [@grzesik20] addressed the choice of a data store "
        "for low-power sensor networks whose aggregation nodes have little "
        "memory and storage. They benchmarked TimescaleDB, InfluxDB, Riak TS, "
        "PostgreSQL and SQLite on a Raspberry Pi storing environmental sensor "
        "readings, and found that single-board computers are viable aggregation "
        "nodes and that PostgreSQL and InfluxDB gave the best read performance. "
        "The study is the closest in spirit to this study because it "
        "includes SQLite and PostgreSQL alongside InfluxDB, but it evaluates "
        "each engine with a single schema and does not consider security.",
        "Hao et al. [@hao21] observed that existing benchmarks did not model "
        "IoT monitoring, in which data is injected continuously while queries "
        "run. Their TS-Benchmark uses a wind-farm data model (farm, device, "
        "sensor, timestamp, value) and a stress mode that writes and queries "
        "concurrently, and showed that mixed workloads expose differences that "
        "load-only tests hide. The mixed-workload experiment of this study "
        "(E8) follows the same idea.",
        "Shah et al. [@shah22] questioned whether synthetic benchmarks predict "
        "behaviour on real data. Applying TS-Benchmark with real datasets to "
        "InfluxDB, TimescaleDB, Druid and Cassandra, they ranked InfluxDB first "
        "overall, about 5\u00d7 faster than TimescaleDB on the IoT workload, "
        "and reported significant differences between real and synthetic "
        "results—a caution that applies to the synthetic workload used here.",
        "Mostafa et al. [@mostafa22] studied how TSDB ingestion behaves as "
        "stored data grows in scientific and industrial IoT settings. SciTS "
        "combines a scaling workload with five practical queries on ClickHouse, "
        "InfluxDB, TimescaleDB and PostgreSQL; InfluxDB's LSM-style engine gave "
        "about a 3.5\u00d7 ingestion speed-up, while ClickHouse led overall.",
        "Barez et al. [@barez23] compared kdb+, InfluxDB, TimescaleDB and "
        "ClickHouse for high-frequency financial data. kdb+ was the fastest "
        "system, whereas InfluxDB achieved the best compression ratio "
        "(83.73%), showing that the strongest system depends on the workload "
        "and the metric.",
        "Simanjuntak and Surantha [@simanjuntak22] addressed the reliability "
        "of an IoT sleep-monitoring platform that stored all services' data in "
        "one relational database. Their microservice design with several "
        "InfluxDB instances improved isolation, and PostgreSQL took "
        "46.9–77.6% longer than InfluxDB for time-windowed aggregation.",
        "Khelifati et al. [@khelifati23], the base paper, proposed TSM-Bench for "
        "monitoring applications, with queries drawn from a water-monitoring "
        "use case and a data generator based on generative adversarial networks "
        "and locality-sensitive hashing. Across seven systems, LSM-based engines "
        "gave the best query performance under high insertion rates. Althaus et "
        "al. [@althaus24] turned TSM-Bench into SEER, a configurable toolkit "
        "that recommends a system per use case.",
        "Mostafa et al. [@mostafa26] argued that existing benchmarks cover too "
        "few workload dimensions. SciTSv2 evaluates InfluxDB 2.1.1, TimescaleDB, "
        "ClickHouse and DataLayerTS on connection parallelism, batch ingestion, "
        "time-series regularity, multi-variate series, mixed workloads and "
        "system metrics. InfluxDB was CPU-bound (up to 98%) during ingestion, "
        "and its raw multi-field query (Q1-B) latency rose from 23.69 ms to "
        "698.3 ms as fields per point grew from 1 to 24, which the authors "
        "attribute to tag-based indexing. Its limitations are examined in "
        "Section {S:Addressing the Limitations}.",
    ]),
    ("Storage engines and file formats", [
        "Luo and Carey [@luo20] surveyed log-structured merge (LSM) trees, the "
        "structure behind InfluxDB's TSM engine, and showed that their write "
        "efficiency is paid for with compaction work and read amplification "
        "that must be tuned to the workload.",
        "Wang et al. [@wang21heracles] found that Prometheus-style monitoring "
        "stores duplicate timestamps across metrics and flush memory "
        "inefficiently. Heracles shares timestamps and uses a two-level epoch "
        "memory manager, outperforming LevelDB- and Parquet-based alternatives "
        "inside Prometheus; the gain, however, requires a new storage engine.",
        "Wang and Shao [@wang22timeunion] addressed time-series management on "
        "hybrid cloud storage with TimeUnion, a unified data model and "
        "architecture that places hot and cold time partitions on different "
        "tiers. It motivates the raw/rollup tiering of CATS, which achieves a "
        "similar separation inside a single unmodified engine.",
        "Wang et al. [@wang23iotdb] designed Apache IoTDB for IoT requirements "
        "such as evolving device schemas, delayed arrivals and highly "
        "concurrent ingestion, and reported that it outperformed InfluxDB, "
        "TimescaleDB, KairosDB, Parquet and ORC on real loads. Zhao et al. "
        "[@zhao24] described its TsFile format, which organises data by device "
        "with device-level indexes.",
        "Fang et al. [@fang23] observed that co-sampled series duplicate "
        "timestamp columns and proposed grouping correlated series into shared "
        "columns, reducing storage and improving query performance.",
    ]),
    ("Compression and data reduction", [
        "Pelkonen et al. [@pelkonen15] introduced Gorilla, whose delta-of-delta "
        "timestamp encoding and XOR floating-point encoding reach about 1.37 "
        "bytes per point; TSM files use related techniques [@influx_tsm].",
        "Liakos et al. [@liakos22] showed that floating-point series compress "
        "poorly with general codecs and proposed Chimp, a streaming refinement "
        "of Gorilla's XOR scheme with higher compression at similar speed.",
        "Li et al. [@li23elf] noted that XOR encoding leaves many non-zero "
        "trailing bits; Elf erases low-order mantissa bits before encoding and "
        "restores them losslessly, outperforming nine competitors on 22 datasets.",
        "Xiao et al. [@xiao22] asked which encoding suits which series and "
        "found, in Apache IoTDB, that scale, delta, repetition and monotonicity "
        "determine the best choice. Xia et al. [@xia24] extended that study into "
        "a learned encoding recommender. Tang et al. [@tang25] operated directly "
        "on compressed data in CompressIoTDB and reported a 53.4% throughput "
        "gain and a 20% memory reduction.",
        "Chiarot and Silvestri [@chiarot23] surveyed time-series compression, "
        "grouped methods into five families and concluded that no single codec "
        "dominates. Abduvakhobov et al. [@abduvakhobov24] scaled ModelarDB, "
        "which stores error-bounded models instead of raw points, to massive "
        "wind-turbine data.",
    ]),
    ("Cardinality and security", [
        "Hou et al. [@hou24] identified that high series cardinality makes "
        "InfluxDB decompress too many series into memory. Their modified engine, "
        "M-InfluxDB, buffers fewer series and used 23.9% of the original memory "
        "at a concurrency of 100,000; the remedy, however, requires changing "
        "the engine, whereas CATS changes only the schema.",
        "Bagher et al. [@bagher23] addressed the leakage of access patterns "
        "when time-series queries are outsourced. TimeClave runs inside an "
        "Intel SGX enclave with a read-optimised oblivious RAM and achieved up "
        "to 2.5\u00d7 lower latency than an ORAM baseline, about 22,000 queries "
        "per second. It protects against a compromised server, which is a "
        "stronger threat model than the token separation tested here.",
    ]),
]


def front_matter():
    B = []
    p = B.append

    # ------------------------------------------------------------ abstract --
    p(("abstract",
       "Time-series databases (TSDBs) such as InfluxDB are widely used for "
       "Internet of Things (IoT) telemetry, and recent benchmarks, including "
       "TSM-Bench and SciTSv2, compare them under one fixed schema. They do not "
       "measure how schema design, data retention and access control change "
       "the same engine, although unbounded series cardinality is a documented "
       "cause of InfluxDB failures. This paper proposes Cardinality-Aware "
       "Tiered Storage (CATS), four schema-level rules for InfluxDB 2.7, with "
       "measurable objectives: quantify ingestion, storage and query gains over "
       "a relational baseline; quantify the cost of unbounded cardinality; "
       "bound the error of a rollup tier; and verify integrity and "
       "access-control behaviour. Fifteen experiments on a reproducible "
       "200-device workload of up to 1.73 million points compared CATS with "
       "SQLite, a TSM-Bench-style baseline and a high-cardinality schema, "
       "using ablation and corrected significance tests. {ABSTRACT_FINDINGS} "
       "Schema design, not engine choice alone, determines whether a TSDB "
       "scales, and CATS offers a reproducible pattern for IoT platforms. "
       "Code and data: {REPO}."))
    p(("keywords", F.KEYWORDS))

    # ------------------------------------------------------------------ I --
    p(("h1", "Introduction"))
    p(("h2", "Background"))
    p(("p",
       "Database Management Systems (DBMSs) underpin almost every information "
       "system, and for decades the relational model has been the default "
       "choice because of its mature query language, integrity constraints and "
       "transaction semantics. Telemetry from the Internet of Things (IoT), "
       "infrastructure monitoring and industrial control has a different "
       "profile: data arrives continuously, is appended in time order, is "
       "rarely updated and is mostly read as aggregates over time windows "
       "[@jensen17]. Time-series databases (TSDBs) are NoSQL systems designed "
       "for this profile. Gorilla showed that specialised encodings can store "
       "a point in under two bytes [@pelkonen15], and Apache IoTDB was designed "
       "around delayed arrivals and highly concurrent ingestion [@wang23iotdb]."))
    p(("p",
       "InfluxDB is one of the most widely deployed open-source TSDBs "
       "[@influxdb_oss]. Its data model organises points into measurements, "
       "indexed string tags and non-indexed typed fields. Its Time-Structured "
       "Merge (TSM) engine is a log-structured merge (LSM) design: writes are "
       "buffered in a write-ahead log (WAL) and an in-memory cache, then "
       "compacted into compressed, columnar files [@influx_tsm,@luo20]. "
       "Independent benchmarks report strong ingestion and compression for "
       "InfluxDB [@shah22,@mostafa22,@barez23]. TSM-Bench [@khelifati23], its "
       "toolkit SEER [@althaus24] and SciTSv2 [@mostafa26] have become "
       "references for comparing TSDBs."))
    p(("h2", "Problem Statement"))
    p(("p",
       "These advantages depend on how data is modelled. Every unique "
       "combination of measurement and tag set forms a separate series, and "
       "InfluxDB maintains index entries, cache structures and compressed "
       "blocks per series. When unbounded identifiers such as request or "
       "sequence numbers are stored as tags, cardinality grows with data volume "
       "rather than with the number of devices, and memory use, throughput and "
       "query latency degrade [@influx_card,@hou24]. Raw high-frequency data "
       "accumulates without bound, so long-range dashboards scan ever more "
       "points, and many deployments give one all-access token to every gateway. "
       "Existing benchmarks [@khelifati23,@shah22,@mostafa22,@mostafa26] "
       "compare engines under a single schema and measure speed only. A "
       "decision maker planning a fleet of thousands of devices therefore has no "
       "evidence on how schema, retention and access-control choices affect "
       "cost, consistency and security over the system's lifetime."))
    p(("h2", "Significance of the Problem"))
    p(("p",
       "The telemetry storage model is a long-term organisational decision: "
       "once thousands of devices write to a schema, changing it requires "
       "migrating historical data and rewriting dashboards and alerts. Poor "
       "decisions lead to out-of-memory failures, delayed alerts and growing "
       "storage costs, and an over-privileged token on a compromised gateway "
       "can expose or delete an organisation's data. A validated method that "
       "quantifies these trade-offs is relevant to smart buildings, utilities, "
       "manufacturing and healthcare monitoring [@simanjuntak22,@grzesik20]."))
    p(("h2", "Objectives"))
    p(("p", "The study pursues four research questions (RQ), each tied to a "
            "measurable objective (O):"))
    p(("bullets", [
        "RQ1/O1 – Measure whether InfluxDB with CATS ingests, stores and "
        "queries telemetry more efficiently than a tuned relational baseline as "
        "data volume (0.216–1.728 million points), client concurrency (1–8 "
        "writers) and query selectivity (1–200 devices, 1–24 h) vary, in "
        "points/s, MB, median and p95 latency, CPU and RAM.",
        "RQ2/O2 – Quantify how series cardinality (200–216,000 series) "
        "changes throughput, storage and latency, and whether Rule 1 removes "
        "the cost.",
        "RQ3/O3 – Quantify the storage reduction, latency gain and maximum "
        "aggregate error of a rollup tier.",
        "RQ4/O4 – Verify with pass/fail tests that idempotent re-delivery, "
        "last-write-wins, type enforcement and scoped tokens behave as required.",
    ]))
    p(("h2", "Contributions"))
    p(("bullets", [
        "CATS, a schema-level method for InfluxDB expressed as four rules and "
        "two algorithms that need no engine modification.",
        "A controlled, statistically validated evaluation against a relational "
        "baseline and a TSM-Bench-style baseline across volume, concurrency, "
        "selectivity and mixed workloads, with two ablation designs.",
        "An analytical model of cardinality, storage, batching and rollup "
        "error, fitted to and validated against the measurements.",
        "Experiments that address the stated limitations of SciTSv2 "
        "[@mostafa26], and a public, reproducible benchmark package.",
    ]))
    p(("h2", "Scope of the Report"))
    p(("p",
       "Section II reviews 23 studies and identifies the research gaps. Section "
       "III describes the methodology, Section IV the system implementation, "
       "Section V the results and discussion, and Section VI the conclusions "
       "and future work. The study is limited to a single-node InfluxDB 2.7 "
       "OSS deployment; clustered and cloud deployments are outside its scope."))

    # ----------------------------------------------------------------- II --
    p(("h1", "Literature Review"))
    p(("h2", "Introduction"))
    p(("p",
       "This review examines how recent research has evaluated and improved "
       "time-series storage, focusing on the factors that matter for the "
       "problem statement: ingestion under load, storage efficiency, series "
       "cardinality, long-term data management and security. Studying this "
       "area matters because TSDB choice and configuration decisions are made "
       "early and are costly to reverse."))
    p(("h2", "Selection Criteria and Organisation"))
    p(("p",
       "Sources were retrieved from IEEE Xplore, the ACM Digital Library, "
       "SpringerLink, ScienceDirect, the PVLDB archive, DBLP and arXiv using "
       "combinations of “time series database”, “InfluxDB”, "
       "“benchmark”, “cardinality”, “compression” and "
       "“IoT storage”. Inclusion criteria were peer-reviewed publication "
       "from 2020 onward, a time-series storage or benchmarking focus and an "
       "experimental evaluation; vendor white papers were excluded. Three arXiv "
       "preprints [@barez23,@bagher23,@mostafa26] were retained because they "
       "cover financial workloads, secure processing and the most recent "
       "multi-dimensional benchmark, and three earlier works "
       "[@pelkonen15,@jensen17,@luo20] are cited as foundations. Twenty-three "
       "studies were retained. The review is organised by theme: benchmarking, "
       "storage engines, compression, and cardinality and security; within "
       "each theme, studies are reviewed individually in Section "
       "{S:Article Reviews} and compared in Table {T:lit}."))
    p(("h2", "Base Paper: TSM-Bench and SEER"))
    p(("p",
       "TSM-Bench [@khelifati23] (PVLDB 2023) was selected as the base paper "
       "because it is a recent, peer-reviewed benchmark from a leading database "
       "venue that evaluates InfluxDB for monitoring workloads, describes its "
       "queries and provides a public artifact. SEER [@althaus24] (PVLDB 2024) "
       "extends it. Three limitations motivate this study. First, each engine "
       "is evaluated with one fixed schema, so modelling decisions such as tag "
       "cardinality are not measured. Second, the evaluation addresses "
       "performance only, not integrity or access control. Third, the artifact "
       "requires Ubuntu 22 and 128 GB of RAM and states no license, which "
       "prevented it from being executed or redistributed in this study "
       "(Section {S:Literature Review and Analysis})."))
    p(("h2", "Thematic Analysis"))
    p(("p",
       "Four themes structure the field. Benchmarking studies "
       "[@grzesik20,@hao21,@shah22,@mostafa22,@barez23,@simanjuntak22,"
       "@khelifati23,@althaus24,@mostafa26] compare engines on ingestion and "
       "query speed and mostly favour LSM-based TSDBs for write-heavy "
       "telemetry. Storage-engine work [@luo20,@wang21heracles,@wang22timeunion,"
       "@wang23iotdb,@zhao24,@fang23] redesigns data layout and memory "
       "management. Compression work [@pelkonen15,@liakos22,@li23elf,@xiao22,"
       "@xia24,@tang25,@chiarot23,@abduvakhobov24] reduces the bytes stored per "
       "value. Cardinality and security work [@hou24,@bagher23] addresses "
       "memory blow-up and confidentiality. Across the themes the evaluation "
       "unit is usually the engine, and the design decisions that operators "
       "control are rarely varied."))
    p(("h2", "Article Reviews"))
    p(("p",
       "Each study is summarised below by the problem it addresses, its method "
       "and its key findings, together with its relevance to this study."))
    for theme, paras in ARTICLE_REVIEWS:
        p(("h3", theme[0].upper() + theme[1:]))
        for t in paras:
            p(("p", t))
    p(("h2", "Comparison of Reviewed Studies"))
    p(("p",
       "Table {T:lit} compares the 23 studies by problem statement, method and "
       "key findings; Table {T:pub} in Section V adds the DBMS, workload, "
       "metric and reported outcome of the most comparable studies and places "
       "the measurements of this study beside them."))
    p(("littable",))
    p(("h2", "Synthesis, Gaps and Opportunities"))
    p(("p",
       "Three patterns emerge. First, benchmarks consistently report that "
       "log-structured TSDBs ingest and compress telemetry better than "
       "general-purpose systems [@mostafa22,@shah22,@khelifati23,@barez23], "
       "although a tuned relational system remains competitive for simple reads "
       "[@grzesik20]. Second, most optimisation work targets engine "
       "internals—encodings [@liakos22,@li23elf,@xiao22,@xia24,@tang25], "
       "memory management [@wang21heracles,@hou24] and layout "
       "[@fang23,@wang23iotdb,@zhao24]—which users of a packaged product "
       "cannot change. Third, almost every benchmark measures speed and size "
       "only."))
    p(("p",
       "The findings also conflict: InfluxDB was ranked first in [@shah22] but "
       "behind ClickHouse in [@mostafa22], kdb+ in [@barez23] and IoTDB in "
       "[@wang23iotdb], and PostgreSQL was competitive for reads in "
       "[@grzesik20]. These differences follow from different workloads, "
       "hardware and engine versions and, critically, from schema and "
       "configuration choices that are rarely reported. SciTSv2 [@mostafa26] "
       "illustrates the point. It attributes InfluxDB's latency growth to tag "
       "indexing but states its cardinality claim without measuring it. It "
       "also does not describe how variables map to fields, and it uses random "
       "integers whose compressibility may differ from that of real sensor "
       "data."))
    p(("p",
       "Three gaps follow. G1: the effect of schema design on cardinality, "
       "throughput, memory and latency is not quantified "
       "[@khelifati23,@mostafa26,@hou24,@influx_card]. G2: the storage, latency "
       "and accuracy effects of retention-plus-rollup tiers are rarely "
       "measured [@chiarot23,@wang22timeunion]. G3: integrity semantics and "
       "access control are seldom tested alongside performance "
       "[@bagher23,@althaus24]. The opportunity is a method that operators can "
       "apply to an unmodified engine and that is evaluated on all three."))
    p(("h2", "Summary of Literature Review"))
    p(("p",
       "The literature establishes that TSDBs suit IoT workloads and offers "
       "many engine-level optimisations, but it lacks a tested, schema-level "
       "method that keeps InfluxDB efficient, consistent and secure as data "
       "grows. This study adopts the workload categories of the base paper "
       "[@khelifati23], addresses G1–G3, and tests the claims of SciTSv2 "
       "[@mostafa26] that the latter leaves unmeasured."))

    # ---------------------------------------------------------------- III --
    p(("h1", "Research Methodology"))
    p(("h2", "Introduction to the Methodology"))
    p(("p",
       "This section explains how the objectives were turned into repeatable "
       "experiments: the research design and its justification, the steps "
       "followed, the evaluation metrics, the tools, a flow diagram, and the "
       "challenges and limitations. Every number in Section V can be "
       "reproduced from the public scripts."))
    p(("h2", "Research Design"))
    p(("p",
       "The study uses a quantitative, experimental and comparative design. "
       "Comparative benchmarking is the established method in TSDB research "
       "[@hao21,@mostafa22,@khelifati23,@mostafa26] because it isolates the "
       "effect of one variable at a time under controlled conditions, which "
       "suits objectives O1–O3. Ablation, standard for attributing an effect "
       "to a component of a composite method, separates the contribution of "
       "each CATS rule. Functional pass/fail tests suit O4 because integrity "
       "and authorisation are binary properties rather than performance "
       "quantities. A structured literature review supplies the criteria and "
       "the published results used for triangulation, and corrected "
       "significance tests guard against interpreting run-to-run noise as an "
       "effect."))
    p(("h2", "Steps Involved in the Methodology"))
    p(("p", "Fig. {F:method} summarises the steps, which are detailed below."))
    p(("h3", "Identification of Research Objectives"))
    p(("p",
       "The objectives O1–O4 in Section I were derived from the problem "
       "statement. The primary objective is to determine whether schema-level "
       "rules let InfluxDB realise its advantages for telemetry while keeping "
       "integrity and access control correct, and where the method's limits "
       "lie."))
    p(("h3", "Literature Review and Analysis"))
    p(("p",
       "Existing solutions were collected as described in Section II. The base "
       "paper's artifact (github.com/eXascaleInfolab/TSM-Bench), inspected on "
       "1 December 2026, requires Ubuntu 22 and 128 GB of RAM and states no "
       "license. The available machine cannot meet these requirements, and "
       "unlicensed code cannot be redistributed. The base paper was therefore "
       "reproduced at the workload level. Its InfluxDB setting (one series per "
       "sensor with bounded tags, default write path, queries on raw data, one "
       "operator token) became the TSM-Bench-style baseline. Its query "
       "categories were mapped to the queries of this study (selection → Q1, "
       "filtering → Q2, aggregation → Q3/Q4, downsampling → rollup query). "
       "The proposed solution is novel relative to this literature because it "
       "changes neither the engine [@hou24,@wang21heracles,@tang25] nor the "
       "encoding [@liakos22,@li23elf]. Instead, it changes the data model, "
       "retention and authorisation, and it evaluates all three together."))
    p(("h3", "Proposed Method: Cardinality-Aware Tiered Storage"))
    p(("p", "CATS consists of four rules that use only standard InfluxDB 2.7 "
            "features:"))
    p(("bullets", [
        "Rule 1 – Bounded tags. Only metadata with a bounded, known domain "
        "(building, floor, device) is stored as tags; unbounded values such as "
        "the reading sequence number are stored as fields.",
        "Rule 2 – Batched, coarse-precision writes: (a) 5,000 points per "
        "request and (b) second-precision timestamps matching the 10 s "
        "sampling interval.",
        "Rule 3 – Tiered retention with continuous downsampling: raw data "
        "in bucket iot (7-day retention in production) and one-minute means in "
        "bucket iot_1m (365-day retention) written by an hourly task "
        "[@influx_tasks].",
        "Rule 4 – Least-privilege tokens: write-only tokens for gateways and "
        "read-only tokens for dashboards, each scoped to one bucket "
        "[@influx_tokens].",
    ]))
    p(("p",
       "Series cardinality, the number of distinct series keys (measurement "
       "plus tag set), is bounded under Rule 1 by the product of the tag "
       "domains, where T is the set of tag keys and |dom(t)| the number of "
       "distinct values of tag t:"))
    p(("math", "bound"))
    p(("p",
       "The bound of 4,000 assumes that every combination of building, floor and "
       "device can occur. Because each device belongs to exactly one building "
       "and floor, only 200 combinations occur, so the measured cardinality is "
       "S = 200. Section IV gives the implementation as Algorithms 1 and 2."))
    p(("h3", "Criteria for Comparison"))
    p(("p",
       "Following [@hao21,@mostafa22,@khelifati23], solutions were compared on "
       "ingestion throughput, storage footprint, query latency (median and "
       "p95), scalability with volume, clients and selectivity, server CPU and "
       "memory, series cardinality, rollup error, and pass/fail integrity and "
       "access-control outcomes; the metrics are defined in Section "
       "{S:Evaluation Metrics}."))
    p(("h3", "Baselines"))
    p(("p",
       "Three baselines were used. The relational baseline is SQLite, a widely "
       "deployed relational engine already used in edge studies [@grzesik20]. "
       "Its table readings(ts, device_id, building, floor, seq, temp, hum, co2, "
       "power) is declared WITHOUT ROWID with primary key (device_id, ts) and "
       "has indexes on ts and (building, ts); write-ahead logging and "
       "synchronous=NORMAL are enabled. The TSM-Bench-style baseline applies "
       "Rules 1 and 2 but queries raw data and uses one operator token. The "
       "high-cardinality baseline stores an identifier as a tag, the "
       "anti-pattern described in [@influx_card]."))
    p(("h3", "Data Collection"))
    p(("p",
       "A deterministic generator (seed 2102) simulates a smart campus with 200 "
       "devices in 4 buildings and 5 floors, each reporting temperature (°C), "
       "humidity (%), CO₂ (ppm) and power (W) every 10 s with a sequence "
       "number. Values follow a daily occupancy cycle (08:00–18:00) with "
       "Gaussian noise (σ = 0.15 °C for temperature). One day contains "
       "1,728,000 points (8.64 million stored values), emitted timestamp-major "
       "as a gateway forwards them. Synthetic data was chosen because it is "
       "reproducible and lets cardinality be controlled exactly; unlike the "
       "uniform random integers of SciTSv2 [@mostafa26], it follows the daily "
       "structure and noise level of real sensor signals. The Yahoo! Cloud Serving Benchmark (YCSB) was "
       "considered but not used, because its key-value operations cannot "
       "express time-window aggregation."))
    p(("h3", "Experimental Setup"))
    p(("p", "{SETUP_TEXT}"))
    p(("h3", "Implementation of Solutions"))
    p(("p",
       "CATS and the three baselines were implemented as described in Section "
       "IV and applied to identical data in freshly created buckets or "
       "databases. Reused components are InfluxDB OSS 2.7.11 (MIT License) "
       "[@influxdb_oss], SQLite (public domain), NumPy, SciPy, Matplotlib and "
       "python-docx; the generator, CATS rules and algorithms, experiment "
       "scripts, ablation harness and analysis scripts were written for this "
       "study."))
    p(("h3", "Evaluation and Comparison"))
    p(("p",
       "Fifteen experiments were run. Unless stated otherwise, ingestion "
       "results are the median of three independent runs, and query results "
       "the median and p95 of 15 runs after two warm-up executions."))
    p(("bullets", [
        "E1 – Data volume: 0.216–1.728 million points; throughput and storage.",
        "E2 – Query latency on one day: Q0 trivial query (fixed overhead), "
        "Q1 latest reading of one device, Q2 one-minute means over 1 h for one "
        "device, Q3 five-minute means of two fields over 6 h for 50 devices, "
        "Q4 daily maximum per device for 200 devices.",
        "E3 – Schema: high-cardinality vs. CATS on 216,000 points.",
        "E4 – Rollup tier: storage, 24-h dashboard latency and error.",
        "E5 – Integrity: re-delivery, overwrite, late write, type conflict, "
        "cross-system equality.",
        "E6 – Access control: read-only, write-only and invalid tokens.",
        "E7 – Concurrency: 1–8 writers with CPU and peak memory.",
        "E8 – Mixed workload: Q3 latency during ingestion.",
        "E9 – Selectivity: 1–200 devices × 1–24 h.",
        "E10/E13 – Leave-one-out and cumulative ablation of the rules.",
        "E11 – Repeated trials for significance testing.",
        "E12 – Sensitivity: batch size and rollup interval.",
        "E14 – Descriptive profile of the workload.",
        "E15 – Tests of the limitations of SciTSv2 [@mostafa26]: a "
        "cardinality sweep (200–216,000 series), a fields-per-point sweep "
        "(1–24) and a data-realism comparison.",
    ]))
    p(("p",
       "Throughput samples were compared with Welch's t-test and the "
       "Mann–Whitney U test; paired latency samples with the paired t-test "
       "and the Wilcoxon signed-rank test, used for the decision because "
       "latency is skewed. The six principal comparisons were corrected with "
       "the Holm–Bonferroni method at α = 0.05, and effect sizes are "
       "reported as Cohen's d and as ratios of medians with 95% bootstrap "
       "confidence intervals (5,000 resamples)."))
    p(("h3", "Validation of Results"))
    p(("p",
       "Correctness was confirmed before measuring performance: both systems "
       "held identical row counts and returned identical per-device maxima "
       "(E5). Results were further validated by repeated runs with dispersion "
       "reported, fixed seeds, corrected significance tests (E11), the fit of "
       "the analytical model in Section {S:Analytical Model} to the "
       "measurements, and triangulation with published studies."))
    p(("h2", "Evaluation Metrics"))
    p(("p",
       "Five metrics were computed for every experiment. Ingestion throughput "
       "\u0398 is the number of points N divided by the ingestion time t_{ingest}, "
       "excluding data generation:"))
    p(("math", "thr"))
    p(("p",
       "Storage efficiency is the compressed size B_{TSM} of the TSM files divided "
       "by the number of stored values, where V = 5 values per point (four "
       "sensor fields and the sequence number):"))
    p(("math", "bpv"))
    p(("p",
       "Speed-ups are ratios of medians, oriented so that R > 1 always favours "
       "CATS: for throughput the CATS median is divided by the baseline median, "
       "and for latency T the baseline median is divided by the CATS median:"))
    p(("math", "speed"))
    p(("p",
       "The 95th-percentile latency is the r-th smallest of n runs, where "
       "\u230ax\u2309 denotes rounding to the nearest integer; E12 used truncation "
       "instead of rounding, which can select a rank one lower:"))
    p(("math", "p95"))
    p(("p",
       "The rollup error is the largest absolute difference, over all "
       "device-hour windows w, between an hourly aggregate f (mean or maximum) "
       "computed from the rollup and the same aggregate computed from raw data:"))
    p(("math", "err"))
    p(("p",
       "In addition, series cardinality was measured with "
       "influxdb.cardinality(), CPU as influxd CPU time divided by wall time and "
       "logical cores, memory as the peak working set, and security outcomes as "
       "HTTP status codes."))
    p(("h2", "Tools and Technologies Used"))
    p(("p",
       "InfluxDB OSS 2.7.11 (NoSQL TSDB, Flux, HTTP API); SQLite through "
       "Python's sqlite3 module; Python for generation, benchmarking and "
       "analysis; NumPy and SciPy for statistics and model fitting; Matplotlib "
       "for figures; python-docx for the report; Windows PowerShell for "
       "process sampling."))
    p(("h2", "Flow Diagram"))
    p(("p", "Fig. {F:method} shows the sequence of steps from objectives to "
            "conclusions."))
    p(("fig", "fig1_methodology.png", "Methodology flowchart."))
    p(("h2", "Design Decisions for Integrity, Access Control and Scalability"))
    p(("p",
       "Data integrity: InfluxDB identifies a point by measurement, tag set, "
       "field and timestamp, so Rule 1 also defines the identity of a reading, "
       "and second precision (Rule 2b) makes re-sent readings collide with "
       "rather than duplicate stored ones. Access control: Rule 4 maps least "
       "privilege onto bucket-scoped read and write permissions. Scalability: "
       "Rule 1 bounds index growth, and Rule 3 bounds the raw tier through "
       "retention. Transactions and row-level security are not available in "
       "InfluxDB 2 and are discussed as limitations rather than tested."))
    p(("h2", "Challenges and Limitations"))
    p(("p",
       "The main limitation is synthetic, regularly sampled data on one "
       "laptop; [@shah22] cautions that synthetic results can differ from real "
       "ones. SQLite runs in-process whereas InfluxDB is reached over HTTP, so "
       "each InfluxDB query includes a fixed overhead, measured explicitly "
       "(Q0). Laptop power management caused run-to-run and session-to-session "
       "variation, which is reported rather than hidden. The base paper's "
       "artifact could not be executed (Section {S:Literature Review and Analysis}), "
       "and an early bug in the cardinality sweep, which gave each device only one "
       "tag value, was detected by the cardinality check and corrected before "
       "the reported run."))
    p(("h2", "Summary"))
    p(("p",
       "The methodology links each research question to experiments (RQ1: E1, "
       "E2, E7–E9; RQ2: E3, E15; RQ3: E4, E12; RQ4: E5, E6), attributes "
       "effects to individual rules with two ablation designs, tests the main "
       "differences for significance, and documents every configuration "
       "needed for replication."))

    # ----------------------------------------------------------------- IV --
    p(("h1", "System Implementation"))
    p(("p",
       "This section describes how CATS, the baselines and the benchmark were "
       "implemented, so that the design can be reproduced and audited."))
    p(("h2", "Architecture Overview"))
    p(("p",
       "Fig. {F:arch} shows the deployment. Gateways hold write-only tokens and "
       "send batched line-protocol requests to the raw bucket iot. An hourly "
       "task aggregates the raw data into the rollup bucket iot_1m. Dashboards "
       "hold read-only tokens and read the rollup for fleet-wide panels and the "
       "raw bucket for single-series drill-down. The relational baseline runs "
       "as an embedded SQLite file accessed by the same benchmark harness."))
    p(("fig", "fig2_architecture.png",
       "CATS architecture: scoped tokens, raw bucket and rollup tier."))
    p(("h2", "Component Implementation"))
    p(("h3", "Workload Generator"))
    p(("p",
       "common.py generates readings deterministically from seed 2102 and "
       "assigns each device a building and floor, so the same data can be "
       "regenerated for every system and run without storing it."))
    p(("h3", "Write Path"))
    p(("p",
       "Algorithm 1 implements Rules 1, 2 and 4. Tag keys outside the bounded "
       "domain are demoted to fields, and timestamps are truncated to seconds. "
       "Full batches are posted with a write-only token and retried on server "
       "errors, which is safe because writes are idempotent (E5)."))
    p(("algo", "Algorithm 1", "CATS Write Path (Rules 1, 2 and 4)", F.ALGO1))
    p(("h3", "Rollup Task"))
    p(("p",
       "Algorithm 2 implements Rule 3, and Listing 1 shows the corresponding "
       "InfluxDB task. The timeSrc parameter stamps each window with its start, "
       "which Section {S:Analytical Model} shows is required for exact hourly "
       "means."))
    p(("algo", "Algorithm 2", "CATS Rollup Task (Rule 3)", F.ALGO2))
    p(("code",
       'option task = {name: "downsample_iot_1m", every: 1h, offset: 1m}\n'
       'from(bucket: "iot")\n'
       '  |> range(start: -task.every)\n'
       '  |> filter(fn: (r) => r._measurement == "iot"\n'
       '                   and r._field != "seq")\n'
       '  |> aggregateWindow(every: 1m, fn: mean,\n'
       '                     createEmpty: false, timeSrc: "_start")\n'
       '  |> to(bucket: "iot_1m", org: "seg2102")',
       "Listing 1. Flux task implementing the rollup tier (Rule 3)."))
    p(("h3", "Token Provisioning"))
    p(("p",
       "Rule 4 tokens are created through the /api/v2/authorizations endpoint "
       "with a single permission each: action write on bucket iot for gateways "
       "and action read on bucket iot (or iot_1m) for dashboards. The operator "
       "token is used only by the harness to create buckets and is never "
       "given to a device."))
    p(("h3", "Relational Baseline and Benchmark Harness"))
    p(("p",
       "The SQLite schema is created fresh for each run with the DDL in "
       "Section {S:Baselines}. The harness (bench.py–bench4.py) times "
       "ingestion with a monotonic clock, excludes data generation, waits for "
       "compaction before measuring storage, samples influxd CPU time and "
       "working set through PowerShell, and writes every raw sample to JSON."))
    p(("h2", "Query Execution Flow"))
    p(("p",
       "An InfluxDB query travels over HTTP to the Flux planner. The planner "
       "uses the time-series index (TSI) to resolve tag predicates to series "
       "keys and opens only the TSM blocks of the requested fields whose time "
       "range overlaps the query. The blocks are decoded, aggregated per window "
       "and streamed to the client as CSV. Cost therefore grows with the "
       "number of series and blocks touched, plus a fixed planning and "
       "transfer overhead. A SQLite query, in contrast, descends the clustered "
       "B-tree or a secondary index and reads complete rows. This explains the "
       "pattern in Section V. SQLite wins when a B-tree descent reaches a few "
       "rows, and InfluxDB wins when many rows must be aggregated, because it "
       "reads only the required columns."))
    p(("h2", "Visualisation and Benchmarking Pipeline"))
    p(("p",
       "The experiment scripts write every raw sample to results/*.json. "
       "make_figures.py draws every figure from these files, and "
       "build_report.py writes every table and number in this report from the "
       "same files, so the text cannot drift from the data. make_dashboard.py "
       "creates an operational dashboard in the InfluxDB web interface "
       "(Appendix C)."))
    return B
