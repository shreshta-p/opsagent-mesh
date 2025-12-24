CREATE TABLE IF NOT EXISTS logs (
    service String,
    ts DateTime,
    level String,
    message String,
    trace_id String
) ENGINE = MergeTree()
ORDER BY (service, ts)
PARTITION BY toYYYYMM(ts)
SETTINGS index_granularity = 8192;

CREATE TABLE IF NOT EXISTS metrics_raw (
    service String,
    metric_name String,
    value Float64,
    ts DateTime,
    labels Map(String, String)
) ENGINE = MergeTree()
ORDER BY (service, metric_name, ts)
PARTITION BY toYYYYMM(ts)
SETTINGS index_granularity = 8192;