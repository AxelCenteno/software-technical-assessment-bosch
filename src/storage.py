import sqlite3
from contextlib import closing

SCHEMA = """
DROP TABLE IF EXISTS production_records;
DROP TABLE IF EXISTS data_quality_issues;
DROP TABLE IF EXISTS anomalies;

CREATE TABLE production_records (
    row_number   INTEGER PRIMARY KEY,
    timestamp    TEXT,
    machine_id   TEXT,
    product_id   TEXT,
    cycle_time   REAL CHECK (cycle_time >= 0),
    status       TEXT CHECK (status IN ('Completed', 'Rejected', 'Downtime')),
    defect_count INTEGER CHECK (defect_count >= 0),
    temperature  REAL
);

CREATE TABLE data_quality_issues (
    row_number INTEGER NOT NULL,
    "column"   TEXT NOT NULL,
    issue      TEXT NOT NULL,
    value      TEXT
);

CREATE TABLE anomalies (
    row_number     INTEGER NOT NULL,
    machine_id     TEXT NOT NULL,
    feature        TEXT NOT NULL,
    value          REAL NOT NULL,
    machine_median REAL NOT NULL,
    score          REAL NOT NULL
);
"""


def load_database(path, cleaned, issues, anomalies):
    """Rebuild the database from scratch, so running twice gives the same result."""
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript(SCHEMA)
        cleaned.to_sql("production_records", connection, if_exists="append")
        issues.to_sql("data_quality_issues", connection, if_exists="append", index=False)
        anomalies.to_sql("anomalies", connection, if_exists="append", index=False)
