from __future__ import annotations

from collections import deque

from core.models import CLASS_ORDER, Counter, CounterKind, Passenger, PassengerClass

ECONOMY_AGING_THRESHOLD = 10

OWN_CLASS = {
    CounterKind.FIRST_ONLY: PassengerClass.FIRST,
    CounterKind.BUSINESS_ONLY: PassengerClass.BUSINESS,
    CounterKind.ECONOMY_ONLY: PassengerClass.ECONOMY,
}


def select_hybrid(
    now: int,
    counter: Counter,
    queues: dict[PassengerClass, deque[Passenger]],
) -> Passenger | None:
    """Per-class queues + SJF inside a queue + work stealing + Economy aging."""
    own = OWN_CLASS.get(counter.kind)
    best: Passenger | None = None
    if own is None or not queues[own]:
        # Flex counter, or dedicated counter whose own queue is empty: steal shortest job.
        best = min(
            (p for cls in CLASS_ORDER if cls is not own for p in queues[cls]),
            key=_sjf_key,
            default=None,
        )
    else:
        if own is PassengerClass.ECONOMY:
            best = min(
                (p for p in queues[own] if now - p.arrival_time >= ECONOMY_AGING_THRESHOLD),
                key=lambda p: _hrrn_key(now, p),
                default=None,
            )
        if best is None:
            best = min(queues[own], key=_sjf_key)
    if best is not None:
        queues[best.cls].remove(best)
    return best


def _hrrn_key(now: int, passenger: Passenger) -> tuple[float, int, str]:
    waiting = now - passenger.arrival_time
    ratio = (waiting + passenger.service_time) / passenger.service_time
    return (-ratio, passenger.service_time, passenger.passenger_id)


def _sjf_key(passenger: Passenger) -> tuple[int, int, int, str]:
    return (
        passenger.service_time,
        passenger.cls.value,
        passenger.arrival_time,
        passenger.passenger_id,
    )
