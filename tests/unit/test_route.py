from core.route import Route

STEPS = [
    {"track_id": "straight"},
    {"track_id": "central", "stop?": True},
    {"track_id": "parkway", "stop?": False},
]


def test_route_advances_through_steps_then_finishes():
    route = Route(STEPS)
    for step in STEPS:
        assert not route.is_finished()
        assert route.get_current_step() == step
        route.advance()
    assert route.is_finished()
    assert route.get_current_step() is None


def test_reset_returns_to_first_step():
    route = Route(STEPS)
    route.advance()
    route.reset()
    assert route.get_current_step() == STEPS[0]


def test_stops_only_at_stations_marked_as_stops():
    route = Route(STEPS)
    assert route.stops_at_station("central")
    assert not route.stops_at_station("parkway")
    assert not route.stops_at_station("not on route")
