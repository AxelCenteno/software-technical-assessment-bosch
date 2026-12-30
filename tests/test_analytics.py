from analytics import calculate_metrics, summarize_machines
from processing import change_types, clean_data, find_issues, read_data


def get_metrics(path):
    bronze = read_data(path)
    typed = change_types(bronze)
    issues = find_issues(bronze, typed)
    silver = clean_data(typed, issues)
    return calculate_metrics(bronze, silver, issues, summarize_machines(silver))


def test_metrics(create_csv):
    rows = [
        "2026-11-02 06:00:00,MC-001,PRD-001,40,Completed,0,40",
        "2026-11-02 06:03:00,MC-001,PRD-001,60,Rejected,2,40",
        "2026-11-02 06:06:00,MC-002,PRD-001,0,Downtime,0,40",
        "2026-11-02 06:09:00,,PRD-001,80,Completed,1,40",
    ]
    assert get_metrics(create_csv(rows)) == {
        "total_input_records": 4,
        "average_cycle_time": 60.0,
        "total_defects": 3,
        "production_count_by_machine": {"MC-001": 2, "MC-002": 0, "UNASSIGNED": 1},
        "error_percentage": 25.0,
    }


def test_row_with_two_errors_counts_once(create_csv):
    rows = [
        "2026-11-02 06:00:00,MC-001,PRD-001,-5,Completed,-1,40",
        "2026-11-02 06:03:00,MC-001,PRD-001,60,Completed,0,40",
    ]
    metrics = get_metrics(create_csv(rows))
    assert metrics["error_percentage"] == 50.0
    assert metrics["average_cycle_time"] == 60.0
    assert metrics["total_defects"] == 0


def test_file_without_production(create_csv):
    metrics = get_metrics(create_csv(["2026-11-02 06:00:00,MC-001,PRD-001,0,Downtime,0,40"]))
    assert metrics["average_cycle_time"] is None
