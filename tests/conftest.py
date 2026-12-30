import pytest

HEADER = "Timestamp,Machine ID,Product ID,Cycle Time,Production Status,Defect Count,Temperature"


@pytest.fixture
def write_csv(tmp_path):
    def write(*rows, header=HEADER):
        path = tmp_path / "records.csv"
        path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
        return path

    return write
