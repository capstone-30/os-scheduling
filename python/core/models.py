from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping


class PassengerClass(Enum):
    FIRST = 1
    BUSINESS = 2
    ECONOMY = 3

    @classmethod
    def parse(cls, value: str) -> "PassengerClass":
        text = value.strip().upper()
        if text in ("1", "2", "3"):
            return cls(int(text))
        if text not in cls.__members__:
            raise ValueError(f"Invalid passenger class: {value}")
        return cls[text]


class CounterKind(Enum):
    FIRST_ONLY = "FIRST_ONLY"
    BUSINESS_ONLY = "BUSINESS_ONLY"
    ECONOMY_ONLY = "ECONOMY_ONLY"
    FLEX = "FLEX"


@dataclass
class Passenger:
    passenger_id: str
    arrival_time: int
    cls: PassengerClass
    service_time: int
    service_start_time: int | None = None
    completion_time: int | None = None
    counter_id: str | None = None

    @property
    def turnaround_time(self) -> int | None:
        if self.completion_time is None:
            return None
        return self.completion_time - self.arrival_time


@dataclass
class Counter:
    counter_id: str
    kind: CounterKind
    current: Passenger | None = None
    remaining: int = 0


@dataclass(frozen=True)
class Metrics:
    total_count: int
    completed_count: int
    overall_att: float
    class_att: Mapping[PassengerClass, float]


@dataclass(frozen=True)
class SimSnapshot:
    """Frozen copy of engine state at one tick. The GUI reads only this."""

    time: int
    counters: tuple[Counter, ...]
    queues: Mapping[PassengerClass, tuple[Passenger, ...]]
    completed: tuple[Passenger, ...]
    metrics: Metrics
    events_this_tick: tuple[str, ...]


# FIRST -> BUSINESS -> ECONOMY, also the fixed-priority order.
CLASS_ORDER = tuple(PassengerClass)


def default_counters() -> list[Counter]:
    # Any counter may serve any class; kind is only a preference (see select_hybrid).
    return [
        Counter("C1", CounterKind.FIRST_ONLY),
        Counter("C2", CounterKind.BUSINESS_ONLY),
        Counter("C3", CounterKind.ECONOMY_ONLY),
        Counter("C4", CounterKind.FLEX),
        Counter("C5", CounterKind.FLEX),
    ]
