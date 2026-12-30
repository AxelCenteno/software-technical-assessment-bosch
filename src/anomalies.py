import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score

from processing import PRODUCED

FEATURES = ["cycle_time", "temperature"]
LIMIT = 3.5


def calculate_scores(df):
    scores = pd.DataFrame(index=df.index)
    for col in FEATURES:
        median = df.groupby("machine_id")[col].transform("median")
        deviation = df[col] - median
        mad = deviation.abs().groupby(df["machine_id"]).transform("median")
        # 1.4826 converts the median absolute deviation to standard deviations
        scores[col] = deviation / (1.4826 * mad.where(mad > 0))
    return scores


def detect_anomalies(typed):
    df = typed[typed["status"].isin(PRODUCED)]
    scores = calculate_scores(df)
    medians = df.groupby("machine_id")[FEATURES].median()

    anomalies = []
    for col in FEATURES:
        for i, row in df[scores[col].abs() > LIMIT].iterrows():
            anomalies.append(
                {
                    "row_number": row["row_number"],
                    "machine_id": row["machine_id"],
                    "feature": col,
                    "value": row[col],
                    "machine_median": round(medians.loc[row["machine_id"], col], 2),
                    "score": round(scores.loc[i, col], 1),
                }
            )

    columns = ["row_number", "machine_id", "feature", "value", "machine_median", "score"]
    return pd.DataFrame(anomalies, columns=columns).sort_values("row_number", ignore_index=True)


def evaluate_model(silver, runs=10, anomalies=60, shift=5):
    df = silver[silver["status"].isin(PRODUCED)].dropna(subset=["machine_id"] + FEATURES)
    std = df.groupby("machine_id")[FEATURES].transform("std")

    results = []
    for seed in range(runs):
        rng = np.random.default_rng(seed)
        df_test = df.copy()
        rows = rng.choice(df.index, anomalies, replace=False)
        for i in rows:
            col = rng.choice(FEATURES)
            df_test.loc[i, col] += rng.choice([-1, 1]) * shift * std.loc[i, col]

        expected = df_test.index.isin(rows)
        scores = calculate_scores(df_test)
        forest = IsolationForest(contamination=anomalies / len(df), random_state=seed)
        predictions = {
            "Z-score per machine": (scores.abs() > LIMIT).any(axis=1),
            "Isolation Forest": forest.fit_predict(scores) == -1,
        }
        for model, predicted in predictions.items():
            precision = precision_score(expected, predicted)
            recall = recall_score(expected, predicted)
            results.append({"detector": model, "precision": precision, "recall": recall})

    df_results = pd.DataFrame(results)
    return df_results.groupby("detector", as_index=False, sort=False).mean().round(3)
