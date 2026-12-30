import argparse
import json
import sys
from pathlib import Path

from analytics import calculate_metrics, summarize_machines
from anomalies import detect_anomalies, evaluate_detectors
from processing import clean_records, find_issues, parse_records, read_records
from report import to_records, write_page, write_results
from storage import load_database

ROOT = Path(__file__).resolve().parent.parent


def run_pipeline(input_path, output_dir, page_path):
    raw = read_records(input_path)
    parsed = parse_records(raw)
    issues = find_issues(raw, parsed)
    cleaned = clean_records(parsed, issues)

    machines = summarize_machines(cleaned)
    anomalies = detect_anomalies(parsed)

    results = {
        "source": input_path.name,
        "metrics": calculate_metrics(raw, cleaned, issues, machines),
        "machines": to_records(machines),
        "data_quality": {
            "records_with_errors": issues["row_number"].nunique(),
            "issues": to_records(issues),
        },
        "anomaly_detection": {
            "anomalies": to_records(
                anomalies.assign(found_by_validation=anomalies["row_number"].isin(issues["row_number"]))
            ),
            "evaluation": to_records(evaluate_detectors(cleaned)),
        },
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    load_database(output_dir / "production.db", cleaned, issues, anomalies)
    write_results(output_dir / "results.json", results)
    write_page(ROOT / "templates" / "page.html", page_path, results)
    return results


def main():
    parser = argparse.ArgumentParser(description="Process production records and report metrics.")
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "sample_data.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    parser.add_argument("--page", type=Path, default=ROOT / "docs" / "index.html")
    args = parser.parse_args()

    try:
        results = run_pipeline(args.input, args.output, args.page)
    except (OSError, ValueError) as error:
        sys.exit(f"Error: {error}")
    print(json.dumps(results["metrics"], indent=2))


if __name__ == "__main__":
    main()
