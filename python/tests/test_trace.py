from pathlib import Path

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


def test_web_keeps_ids_in_data(tmp_path):
    source = tmp_path / "rows.txt"
    source.write_text("</script>,0,1,1\n", encoding="utf-8")
    page = write_web_gui(load_passengers(source), "sjf", tmp_path / "page.html").read_text(encoding="utf-8")
    assert "default-src 'none'" in page
    assert page.lower().count("</script>") == 1
    assert r"\u003c/SCRIPT>" in page
