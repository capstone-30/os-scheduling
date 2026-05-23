from __future__ import annotations

from collections import deque
from dataclasses import replace
from typing import Iterable

from core.models import CLASS_ORDER, Counter, Passenger, default_counters
from core.snapshot import Metrics, SimSnapshot
from schedulers.base import QueueMap, Scheduler

SAFETY_LIMIT = 1000


class SimulationEngine:
    def __init__(
        self,
        passengers: list[Passenger],
        scheduler: Scheduler,
        counters: list[Counter] | None = None,
    ) -> None:
        self._templates = [
            (p.passenger_id, p.arrival_time, p.cls, p.service_time) for p in passengers
        ]
        self._counter_templates = sorted(counters or default_counters(), key=lambda c: c.counter_id)
        self.scheduler = scheduler
        self.reset()

    def reset(self) -> None:
        self.time = 0
        self.passengers = sorted(
            (Passenger(*fields) for fields in self._templates),
            key=lambda p: (p.arrival_time, p.passenger_id),
        )
        self.pending = deque(self.passengers)
        self.counters = [Counter(c.counter_id, c.kind) for c in self._counter_templates]
        self.queues: QueueMap = {cls: deque() for cls in CLASS_ORDER}
        self.completed: list[Passenger] = []
        self.events: list[str] = []
        self._last_events: tuple[str, ...] = ()

    @property
    def is_done(self) -> bool:
        return len(self.completed) == len(self.passengers)

    def tick(self) -> SimSnapshot:
        if self.is_done:
            self._last_events = ()
            return self.snapshot()
        self._step([])
        snapshot = self.snapshot()
        self.time += 1
        return snapshot

    def run_final(self) -> Metrics:
        """Advance without replay data and compute statistics only once."""
        while not self.is_done:
            self._step(None)
            self.time += 1
        return self._metrics()

    def _step(self, events: list[str] | None) -> None:
        if self.time > SAFETY_LIMIT:
            raise RuntimeError(f"Simulation exceeded safety limit {SAFETY_LIMIT}")

        # Order matters: a counter that frees up at t can take a new passenger at t.
        self._handle_arrivals(events)
        self._handle_completions(events)
        self._dispatch_idle_counters(events)
        self._advance_busy_counters()
        self._last_events = tuple(events) if events else ()
        if events:
            self.events.extend(events)

    def run(self) -> SimSnapshot:
        snapshot = self.snapshot()
        while not self.is_done:
            snapshot = self.tick()
        return snapshot

    def snapshot(self) -> SimSnapshot:
        return SimSnapshot(
            time=self.time,
            counters=tuple(
                replace(c, current=replace(c.current) if c.current else None) for c in self.counters
            ),
            queues={cls: tuple(replace(p) for p in self.queues[cls]) for cls in CLASS_ORDER},
            completed=tuple(replace(p) for p in self.completed),
            metrics=self._metrics(),
            events_this_tick=self._last_events,
        )

    def _handle_arrivals(self, events: list[str] | None) -> None:
        while self.pending and self.pending[0].arrival_time == self.time:
            p = self.pending.popleft()
            self.queues[p.cls].append(p)
            if events is not None:
                events.append(
                    f"t={self.time:02d} ARRIVAL  {p.passenger_id} ({p.cls.name}, st={p.service_time})"
                )

    def _handle_completions(self, events: list[str] | None) -> None:
        for counter in self.counters:
            if counter.current and counter.remaining == 0:
                p = counter.current
                p.completion_time = self.time
                assert p.completion_time - p.service_start_time == p.service_time, "preemption"
                self.completed.append(p)
                counter.current = None
                if events is not None:
                    events.append(
                        f"t={self.time:02d} COMPLETE {p.passenger_id} @ {counter.counter_id} "
                        f"(TAT={p.turnaround_time})"
                    )

    def _dispatch_idle_counters(self, events: list[str] | None) -> None:
        for counter in self.counters:
            if counter.current:
                continue
            p = self.scheduler.select(self.time, counter, self.queues)
            if p is None:
                continue
            assert p.arrival_time <= self.time, "scheduler selected a passenger before arrival"
            p.service_start_time = self.time
            p.counter_id = counter.counter_id
            counter.current = p
            counter.remaining = p.service_time
            if events is not None:
                events.append(f"t={self.time:02d} DISPATCH {p.passenger_id} -> {counter.counter_id}")

    def _advance_busy_counters(self) -> None:
        for counter in self.counters:
            if counter.current:
                counter.remaining -= 1
                assert counter.remaining >= 0, "counter remaining time went negative"

    def _metrics(self) -> Metrics:
        return Metrics(
            total_count=len(self.passengers),
            completed_count=len(self.completed),
            overall_att=_average_tat(self.completed),
            class_att={
                cls: _average_tat([p for p in self.completed if p.cls is cls]) for cls in CLASS_ORDER
            },
        )


def _average_tat(passengers: Iterable[Passenger]) -> float:
    values = [p.turnaround_time for p in passengers if p.turnaround_time is not None]
    return sum(values) / len(values) if values else 0.0
