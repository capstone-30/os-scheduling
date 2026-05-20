from pathlib import Path

import pytest

from core.models import PassengerClass
from data_io.parser import load_passengers


def test_whitespace_input_normalizes_ids_and_numeric_classes():
    passengers = load_passengers(Path(__file__).resolve().parents[2] / "inputs/input.txt")

    assert passengers[0].passenger_id == "P01"
    assert passengers[0].cls is PassengerClass.ECONOMY


def test_csv_input_with_comments(tmp_path: Path):
    path = tmp_path / "passengers.csv"
    path.write_text(
        "# comment\n"
        "passenger_id,arrival_time,class,service_time\n"
        "7,5,first,15\n",
        encoding="utf-8",
    )

    passengers = load_passengers(path)

    assert passengers[0].passenger_id == "P07"
    assert passengers[0].cls is PassengerClass.FIRST
    assert passengers[0].service_time == 15


def test_numeric_and_text_ids(tmp_path):
    path = tmp_path / "ids.csv"
    path.write_text("１ 0 1 1\np0001 +0 2 1\n000 0 3 1\n", encoding="utf-8")
    assert [p.passenger_id for p in load_passengers(path)] == ["P00", "P01", "１"]


@pytest.mark.parametrize("row", [
    "1 -1 1 1", "1 0 1 0", "1 0 01 1", "1 ０ 1 1", "1 0 1 1_0",
    "1 18446744073709551616 1 1", ",0,1,1", "1 0 1 1\np001 1 2 1",
])
def test_invalid_passenger(tmp_path, row):
    path = tmp_path / "bad.txt"
    path.write_text(row, encoding="utf-8")
    with pytest.raises(ValueError):
        load_passengers(path)
