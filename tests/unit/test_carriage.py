from types import SimpleNamespace

import pytest

from core.passenger import Passenger
from core.trains.carriage import Carriage

CENTRAL = SimpleNamespace(track_id="central")
PARKWAY = SimpleNamespace(track_id="parkway")


def passengers(count, destination=PARKWAY):
    return [Passenger(CENTRAL, destination) for _ in range(count)]


@pytest.fixture
def carriage(grid):
    return Carriage(grid, passengers=[], max_capacity=3)


def test_load_fills_carriage_and_returns_overflow(carriage):
    group = passengers(5)
    assert carriage.load(group) == group[3:]
    assert carriage.passengers == group[:3]
    assert not carriage.has_space()


def test_freed_seat_is_reused(carriage):
    first, second, third = passengers(3)
    assert [carriage.assign_seat(p) for p in (first, second)] == [0, 1]
    carriage.remove_passenger(first)
    assert carriage.assign_seat(third) == 0


def test_no_seat_when_full(carriage):
    for p in passengers(3):
        carriage.assign_seat(p)
    late = passengers(1)[0]
    assert carriage.assign_seat(late) is None
    assert late not in carriage.passengers


def test_only_passengers_for_this_station_alight(carriage):
    leaving, staying = passengers(1, PARKWAY), passengers(1, CENTRAL)
    carriage.load(leaving + staying)
    assert carriage.unload_passengers_to_station("parkway") == leaving
    assert carriage.passengers == staying
