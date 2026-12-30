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
NUMERIC = ["cycle_time", "defect_count", "temperature"]
PRODUCED = ["Completed", "Rejected"]
STATUS = ["Completed", "Rejected", "Downtime"]
MIN_TEMPERATURE = 0
MAX_TEMPERATURE = 100


def read_data(path):
    df = pd.read_csv(path, dtype=str)

    missing = [col for col in COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    if df.empty:
        raise ValueError("The file has no records")

    df = df[list(COLUMNS)].rename(columns=COLUMNS)
    for col in df.columns:
        df[col] = df[col].str.strip().replace("", None)

    # Line number in the CSV (line 1 is the header)
    df.insert(0, "row_number", df.index + 2)
    return df


def change_types(bronze):
    df = bronze.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def find_issues(bronze, typed):
    rules = []
    for col in COLUMNS.values():
        rules.append([col, "missing", bronze[col].isna()])
        rules.append([col, "invalid_format", bronze[col].notna() & typed[col].isna()])

    temperature = typed["temperature"]
    rules.append(["status", "unknown_value", bronze["status"].notna() & ~bronze["status"].isin(STATUS)])
    rules.append(["cycle_time", "negative", typed["cycle_time"] < 0])
    rules.append(["defect_count", "negative", typed["defect_count"] < 0])
    rules.append(["defect_count", "not_an_integer", typed["defect_count"] % 1 > 0])
    rules.append(["temperature", "out_of_range", (temperature < MIN_TEMPERATURE) | (temperature > MAX_TEMPERATURE)])
    rules.append(["record", "duplicate", bronze.duplicated(subset=list(COLUMNS.values()))])

    issues = []
    for col, issue, failed in rules:
        for _, row in bronze[failed].iterrows():
            issues.append([row["row_number"], col, issue, row.get(col)])

    df = pd.DataFrame(issues, columns=["row_number", "column", "issue", "value"])
    return df.sort_values("row_number", ignore_index=True)


def clean_data(typed, issues):
    df = typed.copy()
    for _, issue in issues.iterrows():
        row = df["row_number"] == issue["row_number"]
        if issue["issue"] == "duplicate":
            df = df[~row].copy()
        else:
            df.loc[row, issue["column"]] = None

    df["defect_count"] = df["defect_count"].astype("Int64")
    return df
