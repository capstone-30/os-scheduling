from pathlib import Path
from collections import deque
import pytest

from core.engine import SimulationEngine
from core.models import Counter, CounterKind, Passenger, PassengerClass
from data_io.parser import load_passengers
from schedulers import FCFSScheduler, FixedPriorityScheduler, HybridMLQScheduler, NonPreemptiveSJFScheduler


def test_hybrid_completes_reference_input_with_expected_att():
    passengers = load_passengers(Path(__file__).resolve().parents[2] / "inputs/input.txt")
    engine = SimulationEngine(passengers, HybridMLQScheduler())

    snapshot = engine.run()

    assert snapshot.metrics.completed_count == 50
    assert snapshot.metrics.overall_att == 15.88


def test_same_tick_completion_then_dispatch():
    passengers = [
        Passenger("P01", 0, PassengerClass.FIRST, 1),
        Passenger("P02", 1, PassengerClass.FIRST, 1),
    ]
    engine = SimulationEngine(passengers, FCFSScheduler())

    engine.tick()
    snapshot = engine.tick()

    messages = snapshot.events_this_tick
    assert any("COMPLETE P01" in message for message in messages)
    assert any("DISPATCH P02" in message for message in messages)


def test_non_preemptive_completion_invariant():
    passengers = load_passengers(Path(__file__).resolve().parents[2] / "inputs/input.txt")
    engine = SimulationEngine(passengers, HybridMLQScheduler())

    engine.run()

    for passenger in engine.completed:
        assert passenger.completion_time - passenger.service_start_time == passenger.service_time


def test_hybrid_dedicated_counter_uses_sjf_inside_own_queue():
    queues = {
        PassengerClass.FIRST: deque(
            [
                Passenger("P01", 0, PassengerClass.FIRST, 12),
                Passenger("P02", 0, PassengerClass.FIRST, 5),
            ]
        ),
        PassengerClass.BUSINESS: deque(),
        PassengerClass.ECONOMY: deque(),
    }

    selected = HybridMLQScheduler().select(0, Counter("C1", CounterKind.FIRST_ONLY), queues)

    assert selected.passenger_id == "P02"


def test_hybrid_flex_counter_uses_priority_as_sjf_tie_breaker():
    queues = {
        PassengerClass.FIRST: deque([Passenger("P01", 0, PassengerClass.FIRST, 6)]),
        PassengerClass.BUSINESS: deque([Passenger("P02", 0, PassengerClass.BUSINESS, 6)]),
        PassengerClass.ECONOMY: deque([Passenger("P03", 0, PassengerClass.ECONOMY, 6)]),
    }

    selected = HybridMLQScheduler().select(0, Counter("C4", CounterKind.FLEX), queues)

    assert selected.passenger_id == "P01"


def test_hybrid_dedicated_counter_work_steals_when_own_queue_empty():
    queues = {
        PassengerClass.FIRST: deque([Passenger("P01", 0, PassengerClass.FIRST, 7)]),
        PassengerClass.BUSINESS: deque(),
        PassengerClass.ECONOMY: deque([Passenger("P02", 0, PassengerClass.ECONOMY, 3)]),
    }

    selected = HybridMLQScheduler().select(0, Counter("C2", CounterKind.BUSINESS_ONLY), queues)

    assert selected.passenger_id == "P02"


def test_hybrid_economy_queue_promotes_aged_passengers_with_hrrn():
    queues = {
        PassengerClass.FIRST: deque(),
        PassengerClass.BUSINESS: deque(),
        PassengerClass.ECONOMY: deque(
            [
                Passenger("P01", 0, PassengerClass.ECONOMY, 9),
                Passenger("P02", 8, PassengerClass.ECONOMY, 3),
            ]
        ),
    }

    selected = HybridMLQScheduler().select(12, Counter("C3", CounterKind.ECONOMY_ONLY), queues)

    assert selected.passenger_id == "P01"


def test_baseline_schedulers_select_globally():
    cases = [
        (FCFSScheduler(), "P02"),
        (FixedPriorityScheduler(), "P01"),
        (NonPreemptiveSJFScheduler(), "P03"),
    ]

    for scheduler, expected in cases:
        queues = {
            PassengerClass.FIRST: deque([Passenger("P01", 2, PassengerClass.FIRST, 8)]),
            PassengerClass.BUSINESS: deque([Passenger("P02", 0, PassengerClass.BUSINESS, 5)]),
            PassengerClass.ECONOMY: deque([Passenger("P03", 1, PassengerClass.ECONOMY, 2)]),
        }
        selected = scheduler.select(3, Counter("C1", CounterKind.FIRST_ONLY), queues)
        assert selected.passenger_id == expected


def test_final_mode_matches_replay_without_intermediate_snapshots(monkeypatch):
    from schedulers import SCHEDULERS

    passengers = load_passengers(Path(__file__).resolve().parents[2] / "inputs/input_heavy.txt")
    for policy in SCHEDULERS.values():
        engine = SimulationEngine(passengers, policy())
        replay = engine.run()
        engine.reset()
        monkeypatch.setattr(engine, "snapshot", lambda: pytest.fail("unexpected snapshot"))
        assert engine.run_final() == replay.metrics
        assert tuple(engine.completed) == replay.completed
        assert engine.time == replay.time + 1
        assert engine.events == []


def test_final_mode_limit_and_empty_input():
    assert SimulationEngine([], FCFSScheduler()).run_final().overall_att == 0
    p = Passenger("P01", 999, PassengerClass.FIRST, 1)
    assert SimulationEngine([p], FCFSScheduler()).run_final().overall_att == 1
    p.arrival_time += 1
    with pytest.raises(RuntimeError, match="safety limit"):
        SimulationEngine([p], FCFSScheduler()).run_final()
