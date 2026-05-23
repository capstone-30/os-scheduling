import csv
import io

from benchmarks.generate_inputs import controlled
from benchmarks.summarize import describe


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
