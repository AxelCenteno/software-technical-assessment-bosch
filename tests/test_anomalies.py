import pandas as pd

from anomalies import detect_anomalies


def machine_records(machine, temperatures):
    return pd.DataFrame(
        {
            "machine_id": machine,
            "status": "Completed",
            "cycle_time": [50.0 + i % 5 for i in range(len(temperatures))],
            "temperature": temperatures,
        }
    )


def with_row_numbers(*frames):
    return pd.concat(frames, ignore_index=True).rename_axis("row_number")


def test_detects_a_value_that_is_only_unusual_for_its_machine():
    cold = machine_records("COLD", [30.0, 31.0, 32.0, 33.0, 34.0] * 4 + [60.0])
    hot = machine_records("HOT", [58.0, 59.0, 60.0, 61.0, 62.0] * 4)
    anomalies = detect_anomalies(with_row_numbers(cold, hot))
    assert anomalies[["row_number", "machine_id", "feature"]].values.tolist() == [[20, "COLD", "temperature"]]


def test_normal_readings_are_not_flagged():
    assert detect_anomalies(with_row_numbers(machine_records("M", [40.0, 41.0, 42.0] * 5))).empty


def test_constant_readings_do_not_fail():
    assert detect_anomalies(with_row_numbers(machine_records("M", [40.0] * 10))).empty


def test_downtime_is_ignored():
    records = with_row_numbers(machine_records("M", [40.0, 41.0, 42.0] * 5 + [90.0]))
    records.loc[15, "status"] = "Downtime"
    assert detect_anomalies(records).empty
