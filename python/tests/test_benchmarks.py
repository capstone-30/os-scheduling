import csv
import io
from collections import defaultdict
from pathlib import Path
from statistics import median

from benchmarks.generate_inputs import controlled, matrix
from benchmarks.summarize import describe, summarize
from core.engine import SimulationEngine
from core.models import PassengerClass
from data_io.parser import load_passengers
from schedulers import SCHEDULERS


def test_matrix_changes_arrivals_without_changing_work():
    for n in (10, 50, 100, 250, 500):
        for seed in (30, 31, 32):
            previous = None
            for load in (0.8, 1.2, 2.4):
                rows = list(csv.DictReader(io.StringIO(controlled(n, seed, load))))
                work = [(r["passenger_id"], r["class"], int(r["service_time"])) for r in rows]
                arrivals = [int(r["arrival_time"]) for r in rows]
                assert len(rows) == n and min(arrivals) == 0
                assert sum(s for _, _, s in work) / (5 * max(arrivals)) == load
                assert previous is None or work == previous
                previous = work


def test_median_interval_uses_order_statistics():
    assert describe(range(1, 31)) == [15.5, 8.25, 22.75, 14.5, 10, 21]
    assert describe([1, 2])[-2:] == ["", ""]


def test_synthetic_policy_results(tmp_path):
    totals = defaultdict(list)
    overall = []
    first = []
    for path, load, _ in matrix(tmp_path):
        passengers = load_passengers(path)
        metrics = {
            key: SimulationEngine(passengers, policy).run_final()
            for key, policy in SCHEDULERS.items()
        }
        totals[load].append([metrics[k].overall_att for k in ("fcfs", "priority", "sjf", "hybrid")])
        hybrid, sjf = metrics["hybrid"], metrics["sjf"]
        overall.append(hybrid.overall_att - sjf.overall_att)
        first.append(hybrid.class_att[PassengerClass.FIRST] - sjf.class_att[PassengerClass.FIRST])

    assert {load: [median(col) for col in zip(*rows)] for load, rows in totals.items()} == {
        0.8: [7.232, 7.252, 6.948, 7.06],
        1.2: [17.72, 17.57, 12.87, 13.64],
        2.4: [40.72, 41.47, 26.59, 27.61],
    }
    assert len(overall) == 45
    assert sum(d > 0 for d in overall) == 35 and overall.count(0) == 10
    assert sum(d > 0 for d in first) == 24 and first.count(0) == 9


def test_published_summary_and_cli_order(tmp_path, capsys):
    docs = Path(__file__).resolve().parents[2] / "docs/development"
    target = tmp_path / "summary.csv"
    summarize(docs / "benchmark_samples.csv", target)
    assert target.read_text() == (docs / "benchmark_samples_summary.csv").read_text()
    output = capsys.readouterr().out
    assert "Rust CLI slower second: 48/48, median change +11.6%" in output
    assert "Python CLI slower second: 4/48, median change -1.0%" in output
