import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from analytics import calculate_metrics, summarize_machines
from anomalies import detect_anomalies, evaluate_model
from processing import change_types, clean_data, find_issues, read_data
from storage import save_database, save_json, save_page

ROOT = Path(__file__).resolve().parent.parent


def to_records(df):
    return json.loads(df.to_json(orient="records"))


def run_pipeline(input_path, output_path, page_path):
    bronze = read_data(input_path)
    typed = change_types(bronze)
    issues = find_issues(bronze, typed)
    silver = clean_data(typed, issues)

    machines = summarize_machines(silver)
    metrics = calculate_metrics(bronze, silver, issues, machines)
    anomalies = detect_anomalies(typed)
    anomalies["found_by_validation"] = anomalies["row_number"].isin(issues["row_number"])

    tables = {
        "bronze_records": bronze,
        "silver_records": silver,
        "silver_issues": issues,
        "gold_metrics": pd.DataFrame([metrics]).drop(columns="production_count_by_machine"),
        "gold_machines": machines,
        "gold_anomalies": anomalies,
    }
    results = {
        "source": input_path.name,
        "metrics": metrics,
        "machines": to_records(machines),
        "data_quality": {
            "records_with_errors": issues["row_number"].nunique(),
            "issues": to_records(issues),
        },
        "anomaly_detection": {
            "anomalies": to_records(anomalies),
            "evaluation": to_records(evaluate_model(silver)),
        },
    }

    save_database(output_path / "production.db", tables)
    save_json(output_path / "results.json", results)
    save_page(ROOT / "templates" / "page.html", page_path, results)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "sample_data.csv")
    args = parser.parse_args()

    try:
        results = run_pipeline(args.input, ROOT / "output", ROOT / "docs" / "index.html")
    except (FileNotFoundError, ValueError) as error:
        sys.exit(f"Error: {error}")
    print(json.dumps(results["metrics"], indent=2))
