import pytest

HEADER = "Timestamp,Machine ID,Product ID,Cycle Time,Production Status,Defect Count,Temperature"


@pytest.fixture
def create_csv(tmp_path):
    def create(rows, header=HEADER):
        path = tmp_path / "test.csv"
        path.write_text("\n".join([header] + rows))
        return path

    return create
