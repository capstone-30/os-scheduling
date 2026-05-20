from __future__ import annotations

from pathlib import Path

from core.models import Passenger, PassengerClass


def load_passengers(path: str | Path) -> list[Passenger]:
    """Read `id, arrival_time, class, service_time` rows, comma- or whitespace-separated."""
    passengers = []
    ids = set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split(",")] if "," in line else line.split()
        if fields[0].lower() == "passenger_id":
            continue
        if len(fields) != 4:
            raise ValueError(f"Expected 4 fields, got {len(fields)} in line: {line}")
        passenger_id, arrival_raw, cls, service_raw = fields
        passenger_id = _normalize_id(passenger_id)
        if not passenger_id or passenger_id in ids:
            raise ValueError(f"Empty or duplicate passenger ID: {line}")
        ids.add(passenger_id)
        arrival = _parse_time(arrival_raw)
        service = _parse_time(service_raw)
        if not service:
            raise ValueError(f"Invalid service time: {line}")
        passengers.append(Passenger(passenger_id, arrival, PassengerClass.parse(cls), service))
    return sorted(passengers, key=lambda p: (p.arrival_time, p.passenger_id))


def _parse_time(raw: str) -> int:
    digits = raw.removeprefix("+")
    if not digits.isascii() or not digits.isdigit():
        raise ValueError(f"Invalid time: {raw}")
    value = int(digits.lstrip("0") or "0")
    if value >= 2**64:
        raise ValueError(f"Time out of range: {raw}")
    return value


def _normalize_id(raw: str) -> str:
    value = raw.upper()
    digits = value.removeprefix("P")
    if digits.isascii() and digits.isdigit():
        return "P" + digits.lstrip("0").zfill(2)
    return value
