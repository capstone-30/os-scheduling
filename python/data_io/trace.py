from __future__ import annotations

import json
from pathlib import Path

from core.engine import SimulationEngine
from core.models import CLASS_ORDER, Passenger
from core.snapshot import SimSnapshot
from schedulers import SCHEDULERS


def write_web_gui(passengers: list[Passenger], scheduler_key: str, output_path: str | Path) -> Path:
    trace = build_trace(passengers, scheduler_key)
    template = Path(__file__).resolve().parents[2] / "gui/template.html"
    data = json.dumps(trace, ensure_ascii=False).replace("<", r"\u003c")
    html = template.read_text(encoding="utf-8").replace("__TRACE_JSON__", data)
    path = Path(output_path)
    path.write_text(html, encoding="utf-8")
    return path


def build_trace(passengers: list[Passenger], scheduler_key: str) -> dict:
    """Pre-compute every scheduler's whole run; the page is a pure replay of this."""
    runs = {}
    for key, scheduler_cls in SCHEDULERS.items():
        engine = SimulationEngine(passengers, scheduler_cls())
        snapshots = [_snapshot_to_dict(engine.snapshot())]
        while not engine.is_done:
            snapshots.append(_snapshot_to_dict(engine.tick()))
        runs[key] = {
            "key": key,
            "name": scheduler_cls.name,
            "snapshots": snapshots,
            "bars": [_bar(p) for p in engine.completed],
            "att": snapshots[-1]["metrics"]["overallAtt"],
        }
    return {"schedulerKey": scheduler_key, "runs": runs}


def _bar(passenger: Passenger) -> dict:
    return {
        "passengerId": passenger.passenger_id,
        "className": passenger.cls.name,
        "counterId": passenger.counter_id,
        "startTime": passenger.service_start_time,
        "completionTime": passenger.completion_time,
    }


def _snapshot_to_dict(snapshot: SimSnapshot) -> dict:
    return {
        "time": snapshot.time,
        "counters": [
            {
                "counterId": c.counter_id,
                "kind": c.kind.value,
                "passengerId": c.current.passenger_id if c.current else None,
                "className": c.current.cls.name if c.current else None,
                "startTime": c.current.service_start_time if c.current else None,
                "remaining": c.remaining,
            }
            for c in snapshot.counters
        ],
        "queues": {
            cls.name: [p.passenger_id for p in snapshot.queues[cls]] for cls in CLASS_ORDER
        },
        "metrics": {
            "totalCount": snapshot.metrics.total_count,
            "completedCount": snapshot.metrics.completed_count,
            "overallAtt": round(snapshot.metrics.overall_att, 2),
            "classAtt": {cls.name: round(snapshot.metrics.class_att[cls], 2) for cls in CLASS_ORDER},
        },
        "events": list(snapshot.events_this_tick),
    }
