import pandas as pd

from processing import PRODUCTION_STATUSES

UNASSIGNED = "UNASSIGNED"


def rounded(value):
    return None if pd.isna(value) else round(float(value), 2)


def summarize_machines(cleaned):
    """Production, downtime and averages per machine."""
    status = cleaned["status"]
    records = cleaned.assign(
        machine_id=cleaned["machine_id"].fillna(UNASSIGNED),
        produced=status.isin(PRODUCTION_STATUSES),
        completed=status == "Completed",
        rejected=status == "Rejected",
        downtime=status == "Downtime",
        cycle_time=cleaned["cycle_time"].where(status.isin(PRODUCTION_STATUSES)),
    )
    return (
        records.groupby("machine_id")
        .agg(
            produced=("produced", "sum"),
            completed=("completed", "sum"),
            rejected=("rejected", "sum"),
            downtime=("downtime", "sum"),
            defects=("defect_count", "sum"),
            average_cycle_time=("cycle_time", "mean"),
            average_temperature=("temperature", "mean"),
        )
        .round(2)
        .reset_index()
    )


def calculate_metrics(raw, cleaned, issues, machines):
    """The five required metrics."""
    produced = cleaned["status"].isin(PRODUCTION_STATUSES)
    return {
        "total_input_records": len(raw),
        "average_cycle_time": rounded(cleaned.loc[produced, "cycle_time"].mean()),
        "total_defects": int(cleaned["defect_count"].sum()),
        "production_count_by_machine": {
            machine: int(count) for machine, count in zip(machines["machine_id"], machines["produced"])
        },
        "error_percentage": rounded(issues["row_number"].nunique() / len(raw) * 100),
    }
