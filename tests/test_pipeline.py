import json
import sqlite3

import pytest

from main import ROOT, run_pipeline


@pytest.fixture(scope="module")
def output(tmp_path_factory):
    path = tmp_path_factory.mktemp("output")
    for _ in range(2):
        run_pipeline(ROOT / "data" / "sample_data.csv", path, path / "index.html")
    return path


@pytest.fixture(scope="module")
def results(output):
    return json.loads((output / "results.json").read_text())


def query(output, sql):
    connection = sqlite3.connect(output / "production.db")
    rows = connection.execute(sql).fetchall()
    connection.close()
    return rows


def test_metrics(results):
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


@pytest.mark.parametrize(
    "table, rows",
    [
        ("bronze_records", 2500),
        ("silver_records", 2499),
        ("silver_issues", 18),
        ("gold_metrics", 1),
        ("gold_machines", 9),
        ("gold_anomalies", 4),
    ],
)
def test_running_twice_does_not_duplicate_rows(output, table, rows):
    assert query(output, f"SELECT COUNT(*) FROM {table}") == [(rows,)]


def test_bronze_keeps_the_original_value(output):
    assert query(output, "SELECT cycle_time FROM bronze_records WHERE row_number = 335") == [("-5.0",)]
    assert query(output, "SELECT cycle_time FROM silver_records WHERE row_number = 335") == [(None,)]


def test_gold_matches_silver(output):
    gold = query(output, "SELECT average_cycle_time, total_defects FROM gold_metrics")
    silver = query(
        output,
        """
        SELECT ROUND(AVG(CASE WHEN status <> 'Downtime' THEN cycle_time END), 2), SUM(defect_count)
        FROM silver_records
        """,
    )
    assert gold == silver


def test_anomalies(results):
    anomalies = results["anomaly_detection"]["anomalies"]
    assert [[row["row_number"], row["value"]] for row in anomalies] == [
        [335, -5.0],
        [668, 145.0],
        [1446, -5.0],
        [1890, 145.0],
    ]


def test_page_has_the_results(output):
    page = (output / "index.html").read_text(encoding="utf-8")
    assert "__RESULTS__" not in page
    assert "60.65" in page
