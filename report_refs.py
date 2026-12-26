"""IEEE reference entries. Numbering is assigned by order of first citation.

Formatting follows the IEEE Reference Guide: author initials, article title in
quotation marks (sentence case), journal / proceedings / book title in italics
(marked *...* and rendered in italics by build_report.py), vol., no., pp.,
month and year, then DOI. Web pages carry an access date."""

ACCESSED = "Accessed: Dec. 26, 2026"

REFS = {
    "jensen17": 'S. K. Jensen, T. B. Pedersen, and C. Thomsen, "Time series management systems: A survey," *IEEE Trans. Knowl. Data Eng.*, vol. 29, no. 11, pp. 2581–2600, Nov. 2017, doi: 10.1109/TKDE.2017.2740932.',
    "pelkonen15": 'T. Pelkonen et al., "Gorilla: A fast, scalable, in-memory time series database," *Proc. VLDB Endow.*, vol. 8, no. 12, pp. 1816–1827, Aug. 2015, doi: 10.14778/2824032.2824078.',
    "wang23iotdb": 'C. Wang et al., "Apache IoTDB: A time series database for IoT applications," *Proc. ACM Manage. Data*, vol. 1, no. 2, pp. 1–27, Jun. 2023, doi: 10.1145/3589775.',
    "hou24": 'Z. Hou, Q. Huang, Y. Song, S. Fan, and X. Nie, "A memory optimization method for high cardinality based on InfluxDB," in *Proc. 7th Int. Conf. Big Data Technol. (ICBDT)*, Hangzhou, China, Sep. 2024, pp. 51–57, doi: 10.1145/3698300.3698312.',
    "khelifati23": 'A. Khelifati, M. Khayati, A. Dignös, D. Difallah, and P. Cudré-Mauroux, "TSM-Bench: Benchmarking time series database systems for monitoring applications," *Proc. VLDB Endow.*, vol. 16, no. 11, pp. 3363–3376, Jul. 2023, doi: 10.14778/3611479.3611532.',
    "influx_card": f'InfluxData, "Resolve high series cardinality," *InfluxDB OSS v2 Documentation*. {ACCESSED}. [Online]. Available: https://docs.influxdata.com/influxdb/v2/write-data/best-practices/resolve-high-cardinality/',
    "influx_tsm": f'InfluxData, "InfluxDB storage engine," *InfluxDB OSS v2 Documentation*. {ACCESSED}. [Online]. Available: https://docs.influxdata.com/influxdb/v2/reference/internals/storage-engine/',
    "luo20": 'C. Luo and M. J. Carey, "LSM-based storage techniques: A survey," *VLDB J.*, vol. 29, no. 1, pp. 393–418, Jan. 2020, doi: 10.1007/s00778-019-00555-y.',
    "hao21": 'Y. Hao et al., "TS-Benchmark: A benchmark for time series databases," in *Proc. IEEE 37th Int. Conf. Data Eng. (ICDE)*, Chania, Greece, Apr. 2021, pp. 588–599, doi: 10.1109/ICDE51399.2021.00057.',
    "mostafa22": 'J. Mostafa, S. Wehbi, S. Chilingaryan, and A. Kopmann, "SciTS: A benchmark for time-series databases in scientific experiments and industrial Internet of Things," in *Proc. 34th Int. Conf. Sci. Stat. Database Manage. (SSDBM)*, Copenhagen, Denmark, Jul. 2022, pp. 1–11, doi: 10.1145/3538712.3538723.',
    "shah22": 'B. Shah, P. M. Jat, and K. Sasidhar, "Performance study of time series databases," *Int. J. Database Manage. Syst.*, vol. 14, no. 5, pp. 1–13, Oct. 2022, doi: 10.5121/ijdms.2022.14501.',
    "barez23": 'F. Barez, P. Bilokon, and R. Xiong, "Benchmarking specialized databases for high-frequency data," arXiv:2301.12561, Jan. 2023, doi: 10.48550/arXiv.2301.12561.',
    "grzesik20": 'P. Grzesik and D. Mrozek, "Comparative analysis of time series databases in the context of edge computing for low power sensor networks," in *Computational Science – ICCS 2020* (Lecture Notes in Computer Science, vol. 12141). Cham, Switzerland: Springer, 2020, pp. 371–383, doi: 10.1007/978-3-030-50426-7_28.',
    "simanjuntak22": 'E. Simanjuntak and N. Surantha, "Multiple time series database on microservice architecture for IoT-based sleep monitoring system," *J. Big Data*, vol. 9, no. 1, Nov. 2022, Art. no. 108, doi: 10.1186/s40537-022-00658-4.',
    "wang21heracles": 'Z. Wang, J. Xue, and Z. Shao, "Heracles: An efficient storage model and data flushing for performance monitoring timeseries," *Proc. VLDB Endow.*, vol. 14, no. 6, pp. 1080–1092, Feb. 2021, doi: 10.14778/3447689.3447710.',
    "wang22timeunion": 'Z. Wang and Z. Shao, "TimeUnion: An efficient architecture with unified data model for timeseries management systems on hybrid cloud storage," in *Proc. ACM SIGMOD Int. Conf. Manage. Data*, Philadelphia, PA, USA, Jun. 2022, pp. 1418–1432, doi: 10.1145/3514221.3526175.',
    "fang23": 'C. Fang, S. Song, H. Guan, X. Huang, C. Wang, and J. Wang, "Grouping time series for efficient columnar storage," *Proc. ACM Manage. Data*, vol. 1, no. 1, May 2023, Art. no. 23, doi: 10.1145/3588703.',
    "liakos22": 'P. Liakos, K. Papakonstantinopoulou, and Y. Kotidis, "Chimp: Efficient lossless floating point compression for time series databases," *Proc. VLDB Endow.*, vol. 15, no. 11, pp. 3058–3070, Jul. 2022, doi: 10.14778/3551793.3551852.',
    "li23elf": 'R. Li, Z. Li, Y. Wu, C. Chen, and Y. Zheng, "Elf: Erasing-based lossless floating-point compression," *Proc. VLDB Endow.*, vol. 16, no. 7, pp. 1763–1776, Mar. 2023, doi: 10.14778/3587136.3587149.',
    "xiao22": 'J. Xiao, Y. Huang, C. Hu, S. Song, X. Huang, and J. Wang, "Time series data encoding for efficient storage: A comparative analysis in Apache IoTDB," *Proc. VLDB Endow.*, vol. 15, no. 10, pp. 2148–2160, Jun. 2022, doi: 10.14778/3547305.3547319.',
    "chiarot23": 'G. Chiarot and C. Silvestri, "Time series compression survey," *ACM Comput. Surv.*, vol. 55, no. 10, 2023, Art. no. 198, doi: 10.1145/3560814.',
    "abduvakhobov24": 'A. Abduvakhobov, S. K. Jensen, T. B. Pedersen, and C. Thomsen, "Scalable model-based management of massive high frequency wind turbine data with ModelarDB," *Proc. VLDB Endow.*, vol. 17, no. 13, pp. 4723–4732, Sep. 2024, doi: 10.14778/3704965.3704978.',
    "bagher23": 'K. Bagher, S. Cui, X. Yuan, C. Rudolph, and X. Yi, "TimeClave: Oblivious in-enclave time series processing system," arXiv:2306.16652, Jun. 2023, doi: 10.48550/arXiv.2306.16652.',
    "althaus24": 'L. Althaus, M. Khayati, A. Khelifati, A. Dignös, D. Difallah, and P. Cudré-Mauroux, "SEER: An end-to-end toolkit for benchmarking time series database systems in monitoring applications," *Proc. VLDB Endow.*, vol. 17, no. 12, pp. 4361–4364, Aug. 2024, doi: 10.14778/3685800.3685875.',
    "zhao24": 'X. Zhao, J. Qiao, X. Huang, C. Wang, S. Song, and J. Wang, "Apache TsFile: An IoT-native time series file format," *Proc. VLDB Endow.*, vol. 17, no. 12, pp. 4064–4076, Aug. 2024, doi: 10.14778/3685800.3685827.',
    "xia24": 'T. Xia et al., "Time series data encoding in Apache IoTDB: Comparative analysis and recommendation," *VLDB J.*, vol. 33, no. 3, pp. 727–752, May 2024, doi: 10.1007/s00778-024-00840-5.',
    "tang25": 'Y. Tang et al., "Improving time series data compression in Apache IoTDB," *Proc. VLDB Endow.*, vol. 18, no. 10, pp. 3406–3420, Jun. 2025, doi: 10.14778/3748191.3748204.',
    "mostafa26": 'J. Mostafa, S. Melissano, N. Tan Jerome, S. Chilingaryan, and A. Kopmann, "Six dimensions of benchmarking time-series databases," arXiv:2608.01459, Aug. 2026, doi: 10.48550/arXiv.2608.01459.',
    "influxdb_oss": f'InfluxData, "InfluxDB OSS v2.7.11 (MIT License)," *GitHub*. {ACCESSED}. [Online]. Available: https://github.com/influxdata/influxdb/releases/tag/v2.7.11',
    "influx_tasks": f'InfluxData, "Downsample data in an InfluxDB task," *InfluxDB OSS v2 Documentation*. {ACCESSED}. [Online]. Available: https://docs.influxdata.com/influxdb/v2/process-data/common-tasks/downsample-data/',
    "influx_tokens": f'InfluxData, "Manage API tokens in InfluxDB," *InfluxDB OSS v2 Documentation*. {ACCESSED}. [Online]. Available: https://docs.influxdata.com/influxdb/v2/admin/tokens/',
}
