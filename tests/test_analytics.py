from analytics import calculate_metrics, summarize_machines
from processing import clean_records, find_issues, parse_records, read_records


def metrics_for(path):
    raw = read_records(path)
    parsed = parse_records(raw)
    issues = find_issues(raw, parsed)
    cleaned = clean_records(parsed, issues)
    return calculate_metrics(raw, cleaned, issues, summarize_machines(cleaned))


def test_metrics_on_a_small_file(write_csv):
    metrics = metrics_for(
        write_csv(
            "2026-11-02 06:00:00,MC-001,PRD-001,40,Completed,0,40",
            "2026-11-02 06:03:00,MC-001,PRD-001,60,Rejected,2,40",
            "2026-11-02 06:06:00,MC-002,PRD-001,0,Downtime,0,40",
            "2026-11-02 06:09:00,,PRD-001,80,Completed,1,40",
        )
    )
    assert metrics == {
        "total_input_records": 4,
        "average_cycle_time": 60.0,
        "total_defects": 3,
        "production_count_by_machine": {"MC-001": 2, "MC-002": 0, "UNASSIGNED": 1},
        "error_percentage": 25.0,
    }


def test_row_with_two_errors_counts_once(write_csv):
    metrics = metrics_for(
        write_csv(
            "2026-11-02 06:00:00,MC-001,PRD-001,-5,Completed,-1,40",
            "2026-11-02 06:03:00,MC-001,PRD-001,60,Completed,0,40",
        )
    )
    assert metrics["error_percentage"] == 50.0
    assert metrics["average_cycle_time"] == 60.0
    assert metrics["total_defects"] == 0


def test_average_is_null_without_production(write_csv):
    metrics = metrics_for(write_csv("2026-11-02 06:00:00,MC-001,PRD-001,0,Downtime,0,40"))
    assert metrics["average_cycle_time"] is None
