import json
import sqlite3
from contextlib import closing

import pytest

from main import ROOT, run_pipeline


@pytest.fixture(scope="module")
def pipeline(tmp_path_factory):
    folder = tmp_path_factory.mktemp("output")
    arguments = (ROOT / "data" / "sample_data.csv", folder, folder / "index.html")
    run_pipeline(*arguments)
    return run_pipeline(*arguments), folder


def query(folder, sql):
    with closing(sqlite3.connect(folder / "production.db")) as connection:
        return connection.execute(sql).fetchall()


def test_sample_data_metrics(pipeline):
    results, _ = pipeline
    assert results["metrics"] == {
        "total_input_records": 2500,
        "average_cycle_time": 60.65,
        "total_defects": 383,
        "production_count_by_machine": {
            "MC-001": 291,
            "MC-002": 301,
            "MC-003": 294,
            "MC-004": 293,
            "MC-005": 299,
            "MC-006": 298,
            "MC-007": 305,
            "MC-008": 301,
            "UNASSIGNED": 2,
        },
        "error_percentage": 0.72,
    }
    assert results["data_quality"]["records_with_errors"] == 18


def test_sql_returns_the_same_metrics(pipeline):
    results, folder = pipeline
    metrics = results["metrics"]
    produced = "status IN ('Completed', 'Rejected')"

    assert query(folder, f"SELECT ROUND(AVG(cycle_time), 2) FROM production_records WHERE {produced}") == [
        (metrics["average_cycle_time"],)
    ]
    assert query(folder, "SELECT SUM(defect_count) FROM production_records") == [(metrics["total_defects"],)]
    by_machine = query(
        folder,
        "SELECT COALESCE(machine_id, 'UNASSIGNED'), COUNT(*) FROM production_records "
        f"WHERE {produced} GROUP BY machine_id",
    )
    assert dict(by_machine) == metrics["production_count_by_machine"]


def test_running_twice_does_not_duplicate_records(pipeline):
    _, folder = pipeline
    assert query(folder, "SELECT COUNT(*) FROM production_records") == [(2499,)]
    assert query(folder, "SELECT COUNT(*) FROM data_quality_issues") == [(18,)]


def test_detector_finds_the_impossible_readings_without_the_rules(pipeline):
    results, _ = pipeline
    anomalies = results["anomaly_detection"]["anomalies"]
    assert [(anomaly["row_number"], anomaly["value"]) for anomaly in anomalies] == [
        (335, -5.0),
        (668, 145.0),
        (1446, -5.0),
        (1890, 145.0),
    ]
    assert all(anomaly["found_by_validation"] for anomaly in anomalies)


def test_result_files_match(pipeline):
    results, folder = pipeline
    assert json.loads((folder / "results.json").read_text()) == results
    assert "__RESULTS__" not in (folder / "index.html").read_text()
