"""One input per process. A trailing ! requests assignments for the untimed check."""
import json
from pathlib import Path
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from core.engine import SimulationEngine
from core.models import CLASS_ORDER
from data_io.parser import load_passengers
from schedulers import SCHEDULERS


def measure(passengers, policy, verify):
    start = perf_counter_ns()
    engine = SimulationEngine(passengers, policy())
    metrics = engine.run_final()
    ns = perf_counter_ns() - start
    result = [ns, max(0, engine.time - 1), metrics.overall_att,
              [metrics.class_att[c] for c in CLASS_ORDER]]
    if verify:
        result.append([[p.passenger_id, int(p.counter_id[1:]), p.service_start_time,
                        p.completion_time] for p in engine.completed])
    return result


if __name__ == "__main__":
    passengers = load_passengers(sys.argv[1])
    for line in sys.stdin:
        command = line.strip()
        result = measure(passengers, SCHEDULERS[command.removesuffix("!")], command.endswith("!"))
        print(json.dumps(result), flush=True)
