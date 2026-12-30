import pandas as pd
import pytest

from processing import clean_records, find_issues, parse_records, read_records

VALID_ROW = "2026-11-02 06:00:00,MC-001,PRD-001,47.72,Completed,0,42.16"


def process(path):
    raw = read_records(path)
    parsed = parse_records(raw)
    issues = find_issues(raw, parsed)
    return issues, clean_records(parsed, issues)


def test_valid_row_has_no_issues(write_csv):
    issues, cleaned = process(write_csv(VALID_ROW))
    assert issues.empty
    assert cleaned.loc[2, "cycle_time"] == 47.72
    assert cleaned.loc[2, "timestamp"] == pd.Timestamp("2026-11-02 06:00:00")


@pytest.mark.parametrize(
    "row, column, issue",
    [
        ("not_a_date,MC-001,PRD-001,47.7,Completed,0,42.1", "timestamp", "invalid_format"),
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
def test_invalid_value_is_reported_and_blanked(write_csv, row, column, issue):
    issues, cleaned = process(write_csv(row))
    assert issues[["row_number", "column", "issue"]].values.tolist() == [[2, column, issue]]
    assert pd.isna(cleaned.loc[2, column])
    assert cleaned.loc[2].isna().sum() == 1


@pytest.mark.parametrize("temperature", ["0", "100"])
def test_temperature_limits_are_valid(write_csv, temperature):
    issues, _ = process(write_csv(f"2026-11-02 06:00:00,MC-001,PRD-001,47.7,Completed,0,{temperature}"))
    assert issues.empty


def test_zero_cycle_time_during_downtime_is_valid(write_csv):
    issues, _ = process(write_csv("2026-11-02 06:00:00,MC-001,PRD-001,0.0,Downtime,0,42.1"))
    assert issues.empty


def test_duplicate_keeps_the_first_row(write_csv):
    issues, cleaned = process(write_csv(VALID_ROW, VALID_ROW))
    assert issues[["row_number", "issue"]].values.tolist() == [[3, "duplicate"]]
    assert cleaned.index.tolist() == [2]


def test_missing_column_is_rejected(write_csv):
    with pytest.raises(ValueError, match="Missing columns: Temperature"):
        read_records(write_csv("1,2", header="Timestamp,Machine ID,Product ID,Cycle Time,Production Status,Defect Count"))


def test_empty_file_is_rejected(write_csv):
    with pytest.raises(ValueError, match="no records"):
        read_records(write_csv())
