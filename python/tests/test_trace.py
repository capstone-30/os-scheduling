from pathlib import Path

import pytest

from data_io.parser import load_passengers
from data_io.trace import build_trace, write_web_gui


def test_deterministic_replay(tmp_path):
    rows = load_passengers(Path(__file__).resolve().parents[2] / "inputs/input.txt")
    trace = build_trace(rows, "sjf")
    assert trace == build_trace(rows, "sjf")
    for run in trace["runs"].values():
        assert run["snapshots"][0]["metrics"]["completedCount"] == 0
        assert run["snapshots"][-1]["metrics"]["completedCount"] == len(rows)
        assert len(run["bars"]) == len(rows)
    page = write_web_gui(rows, "sjf", tmp_path / "out.html").read_text(encoding="utf-8")
    assert "__TRACE_JSON__" not in page
    assert '"schedulerKey": "sjf"' in page


@pytest.mark.parametrize("row", ["1 -1 1 1", "1 0 1 0"])
def test_invalid_times(tmp_path, row):
    path = tmp_path / "bad.txt"
    path.write_text(row, encoding="utf-8")
    with pytest.raises(ValueError):
        load_passengers(path)
