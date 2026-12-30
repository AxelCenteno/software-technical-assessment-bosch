# Architecture

## Modules

| File | What it does |
|---|---|
| `src/main.py` | Runs the pipeline |
| `src/processing.py` | Reads the CSV, finds errors and cleans the data |
| `src/analytics.py` | Calculates the five metrics and the summary by machine |
| `src/anomalies.py` | Detects anomalies and evaluates the model |
| `src/storage.py` | Saves the SQLite database, the JSON and the project page |

## Medallion layers

```mermaid
flowchart LR
    CSV --> B[bronze_records]
    B --> S[silver_records]
    B --> I[silver_issues]
    S --> M[gold_metrics]
    I --> M
    S --> C[gold_machines]
    B --> A[gold_anomalies]
```

| Layer | Table | Content |
|---|---|---|
| Bronze | `bronze_records` | Every record as text, with no corrections |
| Silver | `silver_records` | Clean records with their final data types |
| Silver | `silver_issues` | Errors found, with the original value |
| Gold | `gold_metrics` | Metrics for the whole line |
| Gold | `gold_machines` | Production count, downtime, defects and averages by machine |
| Gold | `gold_anomalies` | Unusual readings and their score |

`row_number` is the line number in the CSV. It links the layers, so any value can be traced back to the file. Each run replaces the tables, so running twice does not duplicate rows.

## Validation rules

| Column | Rule |
|---|---|
| All columns | Not empty |
| Timestamp | Format `YYYY-MM-DD HH:MM:SS` |
| Cycle time | Numeric and not negative |
| Defect count | Whole number and not negative |
| Temperature | Numeric and between 0 and 100 |
| Production status | Completed, Rejected or Downtime |
| Record | Not a duplicate |

## Decisions

**Remove the invalid value, keep the record.** A record with an invalid timestamp still has a valid cycle time and defect count. Dropping the 18 records with errors would lose that data.

**Detect anomalies by machine.** The average cycle time goes from 51.88 on MC-001 to 69.32 on MC-008, so a normal value for one machine is high for another. Each reading is compared with its own machine:

```
score = (value - median) / (1.4826 * median absolute deviation)
```

A score above 3.5 or below -3.5 is an anomaly. The median is used because extreme values barely change it.

**Use the z-score instead of Isolation Forest.** Both were tested with 60 valid readings shifted by 5 standard deviations, 10 times:

| Model | Precision | Recall |
|---|---|---|
| Z-score per machine | 100% | 92% |
| Isolation Forest | 89% | 89% |

The z-score is also easier to explain, and it does not need to know the share of anomalies in advance.

**Detect anomalies before cleaning.** The model uses the data before the invalid values are removed. It finds the same four impossible readings as the validation rules without knowing them.
