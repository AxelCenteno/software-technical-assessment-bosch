import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score

from processing import PRODUCTION_STATUSES

FEATURES = ["cycle_time", "temperature"]
THRESHOLD = 3.5
MAD_TO_STD = 1.4826

EVALUATION_RUNS = 10
INJECTED_ANOMALIES = 60
INJECTED_SHIFT = 5


def score_records(records, groups):
    """Robust z-score: distance to the group median, in units of its typical spread."""
    values = records[FEATURES]
    deviation = values - values.groupby(groups).transform("median")
    spread = MAD_TO_STD * deviation.abs().groupby(groups).transform("median")
    return deviation / spread.where(spread > 0)


def detect_anomalies(parsed):
    """Readings that are unusual for the machine that produced them."""
    produced = parsed[parsed["status"].isin(PRODUCTION_STATUSES)]
    scores = score_records(produced, produced["machine_id"])
    medians = produced.groupby("machine_id")[FEATURES].transform("median")

    anomalies = []
    for feature in FEATURES:
        unusual = scores[feature].abs() > THRESHOLD
        anomalies.append(
            pd.DataFrame(
                {
                    "machine_id": produced.loc[unusual, "machine_id"],
                    "feature": feature,
                    "value": produced.loc[unusual, feature],
                    "machine_median": medians.loc[unusual, feature].round(2),
                    "score": scores.loc[unusual, feature].round(1),
                }
            )
        )
    return pd.concat(anomalies).sort_index().reset_index()


def inject_anomalies(records, rng):
    """Shift random readings by a fixed number of standard deviations of their machine."""
    altered = records.copy()
    rows = rng.choice(records.index, INJECTED_ANOMALIES, replace=False)
    spread = records.groupby("machine_id")[FEATURES].transform("std")
    for row in rows:
        feature = rng.choice(FEATURES)
        direction = rng.choice([-1, 1])
        altered.loc[row, feature] += direction * INJECTED_SHIFT * spread.loc[row, feature]
    return altered, records.index.isin(rows)


def evaluate_detectors(cleaned):
    """Average precision and recall of three detectors on injected anomalies."""
    valid = cleaned[cleaned["status"].isin(PRODUCTION_STATUSES)]
    valid = valid.dropna(subset=["machine_id"] + FEATURES)
    results = []

    for seed in range(EVALUATION_RUNS):
        records, expected = inject_anomalies(valid, np.random.default_rng(seed))
        by_machine = score_records(records, records["machine_id"])
        plant_wide = score_records(records, pd.Series("plant", index=records.index))
        forest = IsolationForest(contamination=expected.mean(), random_state=seed)

        predictions = {
            "Robust z-score per machine": (by_machine.abs() > THRESHOLD).any(axis=1),
            "Robust z-score, whole plant": (plant_wide.abs() > THRESHOLD).any(axis=1),
            "Isolation Forest": forest.fit_predict(by_machine) == -1,
        }
        for detector, predicted in predictions.items():
            results.append(
                {
                    "detector": detector,
                    "precision": precision_score(expected, predicted, zero_division=0),
                    "recall": recall_score(expected, predicted),
                }
            )

    return pd.DataFrame(results).groupby("detector", sort=False).mean().round(3).reset_index()
