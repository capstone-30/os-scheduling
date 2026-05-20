from __future__ import annotations

from collections import deque
from dataclasses import replace
from typing import Callable

from core.models import CLASS_ORDER, Counter, Metrics, Passenger, SimSnapshot, default_counters
from schedulers import Policy, QueueMap

SAFETY_LIMIT = 1000


class SimulationEngine:
    def __init__(
        self,
        passengers: list[Passenger],
        scheduler: Policy,
        counters: list[Counter] | None = None,
    ) -> None:
        self.time = 0
        self.passengers = sorted(
            (Passenger(p.passenger_id, p.arrival_time, p.cls, p.service_time) for p in passengers),
            key=lambda p: (p.arrival_time, p.passenger_id),
        )
        self.pending = deque(self.passengers)
        self.counters = [
            Counter(c.counter_id, c.kind)
            for c in sorted(counters or default_counters(), key=lambda c: c.counter_id)
        ]
        self.queues: QueueMap = {cls: deque() for cls in CLASS_ORDER}
        self.completed: list[Passenger] = []
        self.events: list[str] = []
        self.last_events: tuple[str, ...] = ()
        self.scheduler = scheduler

    @property
    def is_done(self) -> bool:
        return len(self.completed) == len(self.passengers)

    def tick(self) -> SimSnapshot:
        if self.is_done:
            self.last_events = ()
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
        return self.metrics()

    def run(
        self,
        *,
        record_events: bool = True,
        observe: Callable[[SimulationEngine], None] | None = None,
    ) -> SimSnapshot:
        if observe is not None:
            observe(self)
        while not self.is_done:
            self._step([] if (record_events or observe is not None) else None)
            if observe is not None:
                observe(self)
            if self.is_done:
                snapshot = self.snapshot()
                self.time += 1
                return snapshot
            self.time += 1
        return self.snapshot()

    def _step(self, events: list[str] | None) -> None:
        if self.time > SAFETY_LIMIT:
            raise RuntimeError(f"Simulation exceeded safety limit {SAFETY_LIMIT}")

        # Order matters: a counter that frees up at t can take a new passenger at t.
        while self.pending and self.pending[0].arrival_time == self.time:
            p = self.pending.popleft()
            self.queues[p.cls].append(p)
            if events is not None:
                events.append(
                    f"t={self.time:02d} ARRIVAL  {p.passenger_id} ({p.cls.name}, st={p.service_time})"
                )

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

        for counter in self.counters:
            if counter.current:
                counter.remaining -= 1
                assert counter.remaining >= 0, "counter remaining time went negative"

        self.last_events = tuple(events) if events else ()
        if events:
            self.events.extend(events)

    def snapshot(self) -> SimSnapshot:
        return SimSnapshot(
            time=self.time,
            counters=tuple(
                replace(c, current=replace(c.current) if c.current else None) for c in self.counters
            ),
            queues={cls: tuple(replace(p) for p in self.queues[cls]) for cls in CLASS_ORDER},
            completed=tuple(replace(p) for p in self.completed),
            metrics=self.metrics(),
            events_this_tick=self.last_events,
        )

    def metrics(self) -> Metrics:
        sums = {cls: 0 for cls in CLASS_ORDER}
        counts = {cls: 0 for cls in CLASS_ORDER}
        total_sum = 0
        for p in self.completed:
            tat = p.turnaround_time
            if tat is not None:
                sums[p.cls] += tat
                counts[p.cls] += 1
                total_sum += tat
        done = len(self.completed)
        return Metrics(
            total_count=len(self.passengers),
            completed_count=done,
            overall_att=total_sum / done if done else 0.0,
            class_att={cls: sums[cls] / counts[cls] if counts[cls] else 0.0 for cls in CLASS_ORDER},
        )
