from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Callable

from core.models import CLASS_ORDER, Counter, Passenger, PassengerClass
from schedulers.multilevel import select_hybrid

QueueMap = dict[PassengerClass, deque[Passenger]]
SelectFn = Callable[[int, Counter, QueueMap], Passenger | None]


@dataclass(frozen=True)
class Policy:
    name: str
    select: SelectFn


def _pop_best(queues: QueueMap, key: Callable[[Passenger], tuple]) -> Passenger | None:
    best = min((p for cls in CLASS_ORDER for p in queues[cls]), key=key, default=None)
    if best is not None:
        queues[best.cls].remove(best)
    return best


def select_fcfs(now: int, counter: Counter, queues: QueueMap) -> Passenger | None:
    return _pop_best(queues, lambda p: (p.arrival_time, p.passenger_id))


def select_priority(now: int, counter: Counter, queues: QueueMap) -> Passenger | None:
    for cls in CLASS_ORDER:
        if queues[cls]:
            return queues[cls].popleft()
    return None


def select_sjf(now: int, counter: Counter, queues: QueueMap) -> Passenger | None:
    return _pop_best(queues, lambda p: (p.service_time, p.arrival_time, p.passenger_id))


SCHEDULERS: dict[str, Policy] = {
    "fcfs": Policy("FCFS", select_fcfs),
    "priority": Policy("Fixed-Priority", select_priority),
    "sjf": Policy("Non-preemptive SJF", select_sjf),
    "hybrid": Policy("HybridMLQ", select_hybrid),
}
