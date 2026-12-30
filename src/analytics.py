import pandas as pd

from processing import PRODUCED


def summarize_machines(silver):
    df = silver.copy()
    df["machine_id"] = df["machine_id"].fillna("UNASSIGNED")
    df["produced"] = df["status"].isin(PRODUCED)
    df["completed"] = df["status"] == "Completed"
    df["rejected"] = df["status"] == "Rejected"
    df["downtime"] = df["status"] == "Downtime"
    df.loc[~df["produced"], "cycle_time"] = None

    df_machines = df.groupby("machine_id", as_index=False).agg(
        produced=("produced", "sum"),
        completed=("completed", "sum"),
        rejected=("rejected", "sum"),
        downtime=("downtime", "sum"),
        defects=("defect_count", "sum"),
        average_cycle_time=("cycle_time", "mean"),
        average_temperature=("temperature", "mean"),
    )
    return df_machines.round(2)


def calculate_metrics(bronze, silver, issues, machines):
    produced = silver[silver["status"].isin(PRODUCED)]
    average = produced["cycle_time"].mean()
    records_with_errors = issues["row_number"].nunique()

    return {
        "total_input_records": len(bronze),
        "average_cycle_time": None if pd.isna(average) else round(float(average), 2),
        "total_defects": int(silver["defect_count"].sum()),
        "production_count_by_machine": machines.set_index("machine_id")["produced"].to_dict(),
        "error_percentage": round(records_with_errors / len(bronze) * 100, 2),
    }
