"""
Runs whole simulations without a window and checks the safety rules on every frame.

The two-train scenarios automate the manual test matrix in Appendix D of the
dissertation. A move such as "AC" means a train going from A to C, and trains
are listed in the order they are created.
"""
import math

import pygame
import pytest

from controller.route_loader import load_route
from controller.track_loader import load_track_layout
from core.route import Route
from core.trains.carriage import Carriage
from core.trains.train import Train

FRAME_MS = 100    # main.py runs at 10 frames per second
TRAIN_WIDTH = 16  # pixels; anything closer than this is touching

JUNCTION = "Test_Layouts/Test_JunctionTrack"
JUNCTION_WITH_TAIL = "Test_Layouts/Test_JunctionTrack_with_tail"
MAIN_DEMO = "Two_Rectangles_with_Two_Junctions_and_Three_Stations"


class Simulation:
    """The main loop from main.py, without drawing the track, plus safety checks."""

    def __init__(self, grid, clock, layout, routes, carriages=(0, 0)):
        self.clock = clock
        self.surface = pygame.Surface((10, 10))  # trains need something to draw on
        self.tracks, _, _ = load_track_layout(f"data/Tracks/{layout}.JSON", grid)
        self.junctions = [t for t in self.tracks.values() if hasattr(t, "is_switching")]
        self.admitted = []  # trains in the order they entered a junction
        self.closest_carriage_gap = math.inf

        self.trains = []
        for path, carriage_count in zip(routes, carriages):
            route = Route(load_route(f"data/Routes/{path}.JSON", self.tracks))
            first = route.get_current_step()
            row, col = first["track_obj"].get_endpoint_grid(first["entry"])
            cars = [Carriage(grid, passengers=[]) for _ in range(carriage_count)]
            train = Train(row, col, grid, cars, self.tracks)
            train.set_route(route)
            self.trains.append(train)

    def run(self, frames):
        for _ in range(frames):
            self.clock.advance(FRAME_MS)
            for junction in self.junctions:
                junction.update()
            for train in self.trains:
                self.update_train(train)
            self.check_trains_are_apart()

    def update_train(self, train):
        track_before, position_before = train.current_track, (train.x, train.y)
        train.update(self.surface)
        track = train.current_track

        if track in self.junctions:
            if track is not track_before:
                self.admitted.append(train)
            elif (train.x, train.y) != position_before:
                assert not track.is_switching, "moved while the points were moving"
                assert track.is_branch_set_for(train.entry_ep, train.exit_ep), "points set wrong"

        # A train must hold the lock for the place it is in
        assert (track.segment or track).occupied_by is train, f"no reservation for {track}"

    def check_trains_are_apart(self):
        """Uses where the trains really are, so it doesn't rely on the locks being right."""
        first, second = self.trains
        places = [t.current_track.segment or t.current_track for t in self.trains]
        assert places[0] is not places[1], f"two trains in {first.current_track}"

        for train, other in ((first, second), (second, first)):
            for carriage in train.carriages:
                gap = math.dist(carriage.position, (other.x, other.y))
                self.closest_carriage_gap = min(self.closest_carriage_gap, gap)


def junction_simulation(grid, clock, layout, moves, carriages=(0, 0)):
    routes = []
    for start, end in moves:
        with_tail = layout == JUNCTION_WITH_TAIL and end == "A"
        folder = "Test_JunctionTrack_with_tail" if with_tail else "Test_JunctionTrack"
        routes.append(f"Test_Routes/{folder}/{start}_to_{end}{'_tail' if with_tail else ''}")
    return Simulation(grid, clock, layout, routes, carriages)


# Layout, first train, second train, moves that should get through (in order)
SCENARIOS = [
    # E1 conflict: each train is standing in the other's exit, so both wait
    (JUNCTION, "AS", "SA", []),
    (JUNCTION, "SA", "AS", []),
    (JUNCTION, "AC", "CA", []),
    (JUNCTION, "CA", "AC", []),
    # E2 interlocking: the train leaving A goes first, whichever was created first
    (JUNCTION, "AC", "SA", ["AC", "SA"]),
    (JUNCTION, "SA", "AC", ["AC", "SA"]),
    (JUNCTION, "AS", "CA", ["AS", "CA"]),
    (JUNCTION, "CA", "AS", ["AS", "CA"]),
    # E3 merge into A: the first train blocks A, as it has nowhere further to go
    (JUNCTION, "CA", "SA", ["CA"]),
    (JUNCTION, "SA", "CA", ["SA"]),
    # E3 with extra track beyond A: the first train clears, so the second follows
    (JUNCTION_WITH_TAIL, "CA", "SA", ["CA", "SA"]),
    (JUNCTION_WITH_TAIL, "SA", "CA", ["SA", "CA"]),
]


def scenario_id(layout, first, second, _):
    """The ID used in the dissertation, e.g. JT2-AS-SA."""
    return f"JT2-{first}-{second}" + ("-tail" if layout == JUNCTION_WITH_TAIL else "")


@pytest.mark.parametrize(
    "layout, first, second, expected",
    SCENARIOS,
    ids=[scenario_id(*scenario) for scenario in SCENARIOS],
)
def test_two_trains_at_a_junction(grid, clock, layout, first, second, expected):
    sim = junction_simulation(grid, clock, layout, (first, second))
    sim.run(frames=500)

    moves = dict(zip(sim.trains, (first, second)))
    assert [moves[train] for train in sim.admitted] == expected
    for train, move in moves.items():
        if move in expected:
            assert train.route.current_index >= 2, f"{move} did not clear the junction"
        else:
            assert train.route.current_index == 0, f"{move} should still be waiting"


def test_main_demo_is_safe_and_both_trains_finish(grid, clock):
    routes = [f"{MAIN_DEMO}/top_loop", f"{MAIN_DEMO}/bottom_loop"]
    sim = Simulation(grid, clock, MAIN_DEMO, routes, carriages=(5, 0))
    sim.run(frames=1300)

    for train in sim.trains:
        assert train.route.current_index == len(train.route.steps) - 1
        assert train.at_track_piece_end()
    assert sim.closest_carriage_gap > TRAIN_WIDTH


@pytest.mark.xfail(
    strict=True,
    reason="a train gives up its segment and junction when its engine leaves, "
           "even if its carriages are still there",
)
def test_long_train_protects_its_carriages(grid, clock):
    sim = junction_simulation(grid, clock, JUNCTION, ("AC", "SA"), carriages=(5, 0))
    sim.run(frames=300)
    assert sim.closest_carriage_gap > TRAIN_WIDTH
