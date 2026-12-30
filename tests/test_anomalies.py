import pandas as pd

from anomalies import detect_anomalies


def create_df(machine, temperatures):
    df = pd.DataFrame({"temperature": temperatures})
    df["row_number"] = df.index + 2
    df["machine_id"] = machine
    df["status"] = "Completed"
    df["cycle_time"] = 50.0 + df.index % 5
    return df


def test_value_unusual_for_only_one_machine():
    cold = create_df("COLD", [30.0, 31.0, 32.0, 33.0, 34.0] * 4 + [60.0])
    hot = create_df("HOT", [58.0, 59.0, 60.0, 61.0, 62.0] * 4)
    anomalies = detect_anomalies(pd.concat([cold, hot], ignore_index=True))
    assert anomalies[["machine_id", "feature", "value"]].values.tolist() == [["COLD", "temperature", 60.0]]


def test_normal_values():
    assert detect_anomalies(create_df("MC-001", [40.0, 41.0, 42.0] * 5)).empty


def test_constant_values():
    assert detect_anomalies(create_df("MC-001", [40.0] * 10)).empty


def test_downtime_is_ignored():
    df = create_df("MC-001", [40.0, 41.0, 42.0] * 5 + [90.0])
    df.loc[15, "status"] = "Downtime"
    assert detect_anomalies(df).empty
