import pandas as pd
import pytest

from processing import change_types, clean_data, find_issues, read_data

VALID_ROW = "2026-11-02 06:00:00,MC-001,PRD-001,47.72,Completed,0,42.16"


def process(path):
    bronze = read_data(path)
    typed = change_types(bronze)
    issues = find_issues(bronze, typed)
    return issues, clean_data(typed, issues)


def test_valid_row(create_csv):
    issues, silver = process(create_csv([VALID_ROW]))
    assert issues.empty
    assert silver.loc[0, "cycle_time"] == 47.72
    assert silver.loc[0, "timestamp"] == pd.Timestamp("2026-11-02 06:00:00")


@pytest.mark.parametrize(
    "row, column, issue",
    [
        ("invalid,MC-001,PRD-001,47.7,Completed,0,42.1", "timestamp", "invalid_format"),
        ("2026-11-02 06:00:00,,PRD-001,47.7,Completed,0,42.1", "machine_id", "missing"),
        ("2026-11-02 06:00:00,   ,PRD-001,47.7,Completed,0,42.1", "machine_id", "missing"),
        ("2026-11-02 06:00:00,MC-001,PRD-001,,Completed,0,42.1", "cycle_time", "missing"),
        ("2026-11-02 06:00:00,MC-001,PRD-001,abc,Completed,0,42.1", "cycle_time", "invalid_format"),
        ("2026-11-02 06:00:00,MC-001,PRD-001,-5.0,Completed,0,42.1", "cycle_time", "negative"),
        ("2026-11-02 06:00:00,MC-001,PRD-001,47.7,Paused,0,42.1", "status", "unknown_value"),
        ("2026-11-02 06:00:00,MC-001,PRD-001,47.7,Completed,-1,42.1", "defect_count", "negative"),
        ("2026-11-02 06:00:00,MC-001,PRD-001,47.7,Completed,1.5,42.1", "defect_count", "not_an_integer"),
        ("2026-11-02 06:00:00,MC-001,PRD-001,47.7,Completed,0,145.0", "temperature", "out_of_range"),
    ],
)
def test_invalid_value_is_removed(create_csv, row, column, issue):
    issues, silver = process(create_csv([row]))
    assert issues[["row_number", "column", "issue"]].values.tolist() == [[2, column, issue]]
    assert silver.columns[silver.isna().any()].tolist() == [column]


@pytest.mark.parametrize("temperature", [0, 100])
def test_temperature_limits(create_csv, temperature):
    issues, _ = process(create_csv([f"2026-11-02 06:00:00,MC-001,PRD-001,47.7,Completed,0,{temperature}"]))
    assert issues.empty


def test_downtime_with_zero_cycle_time_is_valid(create_csv):
    issues, _ = process(create_csv(["2026-11-02 06:00:00,MC-001,PRD-001,0.0,Downtime,0,42.1"]))
    assert issues.empty


def test_duplicate_keeps_first_row(create_csv):
    issues, silver = process(create_csv([VALID_ROW, VALID_ROW]))
    assert issues[["row_number", "issue"]].values.tolist() == [[3, "duplicate"]]
    assert silver["row_number"].tolist() == [2]


def test_missing_column(create_csv):
    with pytest.raises(ValueError, match="Missing columns"):
        read_data(create_csv(["2026-11-02 06:00:00,MC-001"], header="Timestamp,Machine ID"))


def test_empty_file(create_csv):
    with pytest.raises(ValueError, match="no records"):
        read_data(create_csv([]))
