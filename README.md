# Manufacturing Data Intelligence

A Python pipeline that turns raw production records into clean data, five production metrics and a list of anomalies. It covers two of the optional extensions: an ETL pipeline that stores bronze, silver and gold layers in SQLite (Data Engineering) and an anomaly detection model (AI Engineering).

**Project page:** https://axelcenteno.github.io/software-technical-assessment-bosch/

## Problem description

A production line logs one record per machine cycle: timestamp, machine, product, cycle time, status, defect count and temperature. The file contains missing values, invalid formats, impossible readings and a duplicate, so adding up the columns as they come gives wrong results. The program finds those errors, cleans the data and reports metrics that can be traced back to the original file.

## Solution architecture

```mermaid
flowchart LR
    CSV --> Bronze[Bronze<br>original records]
    Bronze --> Silver[Silver<br>clean records and errors]
    Silver --> Gold[Gold<br>metrics and anomalies]
    Gold --> Output[SQLite, JSON and project page]
```

[docs/architecture.md](docs/architecture.md) explains the files, the tables and the decisions.

## Technologies used

- Python 3.11 or later
- pandas for reading, cleaning and calculating
- scikit-learn for the Isolation Forest and the precision and recall scores
- SQLite, included with Python, for storage
- pytest for the tests
- HTML, CSS and JavaScript for the project page, with no framework

## Installation instructions

```bash
git clone https://github.com/AxelCenteno/software-technical-assessment-bosch.git
cd software-technical-assessment-bosch
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run instructions

```bash
python src/main.py
```

This writes:

| File | Content |
|---|---|
| `output/results.json` | Metrics, machine summary, data errors, anomalies and detector evaluation |
| `output/production.db` | SQLite database with bronze, silver and gold tables (not stored in Git, created on each run) |
| `docs/index.html` | Project page with the results embedded |

To process another file with the same columns:

```bash
python src/main.py --input path/to/file.csv
```

## Sample results

| Metric | Result |
|---|---|
| Total number of input records | 2,500 |
| Average cycle time | 60.65 |
| Total defects | 383 |
| Percentage of records with errors | 0.72% (18 records) |

| Machine | MC-001 | MC-002 | MC-003 | MC-004 | MC-005 | MC-006 | MC-007 | MC-008 | No ID |
|---|---|---|---|---|---|---|---|---|---|
| Production count | 291 | 301 | 294 | 293 | 299 | 298 | 305 | 301 | 2 |

How each metric is defined:

- **Average cycle time** uses completed and rejected units. Downtime records have a cycle time of 0 and are left out; including them would give 57.87.
- **Total defects** ignores two records with −1 defects. The plain sum of the column is 381.
- **Production count** includes completed and rejected units.
- **Records with errors** have at least one missing, invalid or duplicated value. Rejected units are a production result, not a data error.

The anomaly detector finds four readings, two cycle times of −5 and two temperatures of 145. Validation had already caught all four.

## Tests performed

```bash
python -m pytest
```

35 tests:

- **Validation and cleaning:** every rule, temperature limits, duplicates, blank text, missing columns and empty files
- **Metrics:** a small file with known answers, a record with two errors counted once, and a file with no production
- **Anomalies:** a value that is unusual for only one machine, normal readings, constant readings and downtime
- **Full run:** metrics on the sample data, original values kept in bronze, gold metrics that match silver, and a second run that does not duplicate rows

## Known limitations

- The input does not state the units of cycle time or temperature, so results are reported without units.
- The valid temperature range (0 to 100) is an assumption, set in `processing.py`. Cycle time has no upper limit.
- Two records have no machine ID. The order of the file suggests MC-005, but the program reports them as `UNASSIGNED` instead of guessing.
- The duplicate on line 2402 is where the 2026-11-07 06:00 record of MC-001 should be. That record cannot be recovered.
- 67 completed units report one defect. They count as completed, and their defects are included in the total.
- The detector checks each variable on its own, so it can miss a record where both are only slightly unusual.
- There are no labeled anomalies, so the evaluation uses injected ones. They shift one variable at a time, which favors the z-score.
- Each run replaces the tables. Adding new files to the existing data would need an incremental load.
- The "Choices behind the numbers" text on the project page is written for the sample data.

## AI tools used

- **Claude (Anthropic):** analyzed the sample data and wrote the pipeline, the tests, the documentation and the project page.

I set the scope (the Data Engineering and AI Engineering extensions), chose the medallion layers, had the code rewritten in my own coding style and reviewed the result.
