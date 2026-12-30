import pandas as pd

COLUMNS = {
    "Timestamp": "timestamp",
    "Machine ID": "machine_id",
    "Product ID": "product_id",
    "Cycle Time": "cycle_time",
    "Production Status": "status",
    "Defect Count": "defect_count",
    "Temperature": "temperature",
}
NUMERIC_COLUMNS = ["cycle_time", "defect_count", "temperature"]
PRODUCTION_STATUSES = ["Completed", "Rejected"]
VALID_STATUSES = PRODUCTION_STATUSES + ["Downtime"]
TEMPERATURE_RANGE = (0, 100)


def read_records(path):
    """Read the CSV as text, indexed by its line number in the file."""
    raw = pd.read_csv(path, dtype=str)
    missing = [column for column in COLUMNS if column not in raw.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    if raw.empty:
        raise ValueError("The input file has no records")

    raw = raw[list(COLUMNS)].rename(columns=COLUMNS)
    raw = raw.apply(lambda column: column.str.strip()).replace("", None)
    raw.index = pd.RangeIndex(2, len(raw) + 2, name="row_number")
    return raw


def parse_records(raw):
    """Convert text to dates and numbers. Values that cannot be converted become null."""
    parsed = raw.copy()
    parsed["timestamp"] = pd.to_datetime(
        raw["timestamp"], format="%Y-%m-%d %H:%M:%S", errors="coerce"
    )
    for column in NUMERIC_COLUMNS:
        parsed[column] = pd.to_numeric(raw[column], errors="coerce")
    return parsed


def find_issues(raw, parsed):
    """Return one row per problem found: where it is, what it is and the original value."""
    checks = []
    for column in COLUMNS.values():
        checks.append((column, "missing", raw[column].isna()))
        checks.append((column, "invalid_format", raw[column].notna() & parsed[column].isna()))

    low, high = TEMPERATURE_RANGE
    temperature = parsed["temperature"]
    checks += [
        ("status", "unknown_value", raw["status"].notna() & ~raw["status"].isin(VALID_STATUSES)),
        ("cycle_time", "negative", parsed["cycle_time"] < 0),
        ("defect_count", "negative", parsed["defect_count"] < 0),
        ("defect_count", "not_an_integer", parsed["defect_count"] % 1 > 0),
        ("temperature", "out_of_range", (temperature < low) | (temperature > high)),
        ("record", "duplicate", raw.duplicated()),
    ]

    issues = [
        pd.DataFrame(
            {
                "row_number": raw.index[failed],
                "column": column,
                "issue": issue,
                "value": None if column == "record" else raw.loc[failed, column].to_numpy(),
            }
        )
        for column, issue, failed in checks
        if failed.any()
    ]
    if not issues:
        return pd.DataFrame(columns=["row_number", "column", "issue", "value"])
    return pd.concat(issues).sort_values("row_number", ignore_index=True)


def clean_records(parsed, issues):
    """Blank out only the invalid values and drop duplicated rows."""
    cleaned = parsed.copy()
    for column in COLUMNS.values():
        invalid_rows = issues.loc[issues["column"] == column, "row_number"]
        cleaned.loc[invalid_rows, column] = None

    duplicates = issues.loc[issues["issue"] == "duplicate", "row_number"]
    return cleaned.drop(index=duplicates).astype({"defect_count": "Int64"})
