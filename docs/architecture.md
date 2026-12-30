# Architecture

## Modules

| Module | Responsibility |
|---|---|
| `src/main.py` | Reads the command-line options and runs the steps in order |
| `src/processing.py` | Reads the CSV, converts types, finds errors and cleans the records |
| `src/analytics.py` | Calculates the five metrics and the summary per machine |
| `src/anomalies.py` | Detects unusual readings and evaluates the detector |
| `src/storage.py` | Creates the SQLite tables and loads the data |
| `src/report.py` | Writes `results.json` and the project page |

Each step receives data and returns data. Only `storage.py` and `report.py` write files, so the rest can be tested without them.

## Data flow

1. **Read.** Every column is loaded as text. This keeps the original value of anything that turns out to be invalid. The index is the line number in the CSV.
2. **Parse.** Text becomes dates and numbers. What cannot be converted becomes null.
3. **Validate.** Each rule produces rows in an issues table with the line, column, problem and original value.
4. **Clean.** Invalid values become null and duplicated rows are dropped.
5. **Analyze.** Metrics are calculated from the clean records.
6. **Detect.** The detector scores the parsed records, before cleaning.
7. **Store and report.** Results go to SQLite, JSON and HTML.

## Validation rules

| Column | Rule |
|---|---|
| All columns | Value is present |
| Timestamp | Matches `YYYY-MM-DD HH:MM:SS` |
| Cycle time | Numeric and not negative |
| Defect count | Whole number and not negative |
| Temperature | Numeric and between 0 and 100 |
| Production status | Completed, Rejected or Downtime |
| Whole record | Not identical to an earlier one |

## Database

| Table | One row per |
|---|---|
| `production_records` | Clean record. `row_number` is the primary key |
| `data_quality_issues` | Error found, with its original value |
| `anomalies` | Unusual reading, with its score and the machine's median |

`CHECK` constraints repeat the main rules, so the database rejects an invalid value even if the code lets it through. `row_number` links the three tables to each other and to the CSV.

## Design decisions

### Blank the invalid value, keep the record

A record with an invalid timestamp still has a valid cycle time and defect count. Dropping the 18 records with errors would lose that information. Blanking only the invalid value lets each metric use every value it can trust.

### Detect anomalies per machine

Machines work at different levels: the average cycle time goes from 51.88 on MC-001 to 69.32 on MC-008. A reading of 69 is normal for one and high for the other. The detector therefore compares each reading with its own machine:

```
score = (value − machine median) / (1.4826 × median absolute deviation)
```

The median and the median absolute deviation barely move when there are extreme values, unlike the mean and the standard deviation. The factor 1.4826 makes the result comparable to standard deviations. A score beyond ±3.5 is an anomaly.

### Choose the simplest detector that works

Each of 10 runs shifts 60 valid readings by 5 standard deviations and measures how many are found.

| Detector | Precision | Recall |
|---|---|---|
| Robust z-score per machine | 100% | 92% |
| Robust z-score, whole plant | 100% | 39% |
| Isolation Forest | 89% | 89% |

The z-score per machine gives the best result, needs no training and explains each alert with a single number. Isolation Forest receives the per-machine scores and the real share of anomalies, which would not be known in production. It always flags that share, even when the data has no anomalies.

### Score the data before cleaning

The detector does not know the validation rules. It finds the four impossible readings by itself and nothing else, which confirms the rules from a second angle. It also shows that the remaining readings are all within the normal range of their machine.
