"""Bezier curve maths, and the arc-length correction that keeps speed constant."""
import math
from types import SimpleNamespace

import pytest

from core.track.curve import CurvedTrack
from core.track.double_curve_junction import DoubleCurveJunctionTrack
from core.track.junction import JunctionTrack
from utils.geometry import bezier_derivative, closest_point_on_track_piece, quadratic_bezier
from utils.numerics import simpson_integral

P0, P1, P2 = (0, 0), (100, 0), (100, 50)


def curve(grid):
    return CurvedTrack(grid, 5, 15, 5, 18, 8, 18, "curve", "curve")


def junction(grid):
    return JunctionTrack(grid, 5, 15, 5, 19, 5, 18, 8, 18, "junction", "junction")


def double_junction(grid):
    return DoubleCurveJunctionTrack(
        grid, 5, 15, 5, 18, 5, 18, 8, 18, 2, 18, "double", "double_curve_junction"
    )


def test_bezier_starts_and_ends_at_endpoints():
    assert quadratic_bezier(0, P0, P1, P2) == P0
    assert quadratic_bezier(1, P0, P1, P2) == P2


def test_bezier_leaves_and_arrives_along_control_point():
    assert bezier_derivative(0, P0, P1, P2) == (200, 0)  # towards P1
    assert bezier_derivative(1, P0, P1, P2) == (0, 100)  # away from P1


def test_simpson_is_exact_for_cubics():
    assert simpson_integral(lambda x: x ** 3, 0, 2) == pytest.approx(4)


def test_simpson_accepts_odd_interval_count():
    assert simpson_integral(lambda x: x ** 2, 0, 3, n=5) == pytest.approx(9)


def test_arc_length_of_straight_bezier_is_its_length(grid):
    straight = CurvedTrack(grid, 5, 5, 5, 7, 5, 9, "straight", "curve")
    assert straight.curve_length == pytest.approx(4 * grid.cell_size)


@pytest.mark.parametrize("fraction", [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1])
def test_distance_to_t_and_back_is_unchanged(grid, fraction):
    track = curve(grid)
    distance = fraction * track.curve_length
    t = track.arc_length_to_t(distance)
    assert track.arc_length_up_to_t(t) == pytest.approx(distance, abs=0.01)


@pytest.mark.parametrize(
    "build, entry, exit_ep",
    [
        pytest.param(curve, "A", "C", id="curve A-C"),
        pytest.param(
            curve, "C", "A", id="curve C-A",
            marks=pytest.mark.xfail(
                strict=True,
                reason="CurvedTrack reverses direction twice, so a train entering "
                       "at C jumps to A and drives back to C",
            ),
        ),
        pytest.param(junction, "A", "C", id="junction A-C"),
        pytest.param(junction, "C", "A", id="junction C-A"),
        pytest.param(double_junction, "A", "L", id="double junction A-L"),
        pytest.param(double_junction, "R", "A", id="double junction R-A"),
    ],
)
def test_train_moves_at_constant_speed_between_endpoints(grid, build, entry, exit_ep):
    track, speed = build(grid), 3
    x, y = track.get_endpoint_coords(entry)
    length = track.get_length(entry, exit_ep)
    train = SimpleNamespace(
        x=x, y=y, angle=0, row=0, col=0, entry_ep=entry,
        s_on_curve=0 if entry == "A" else length,
    )

    steps = []
    while not track.has_reached_endpoint(train, exit_ep):
        before = (train.x, train.y)
        track.move_along_track_piece(train, speed, entry, exit_ep)
        steps.append(math.dist(before, (train.x, train.y)))
        assert len(steps) < 1000, "train never reached the end"

    # The last step is shorter, as the train stops exactly at the endpoint
    assert steps[:-1] == pytest.approx([speed] * (len(steps) - 1), abs=0.02)
    assert (train.x, train.y) == pytest.approx(track.get_endpoint_coords(exit_ep))
    assert (train.row, train.col) == track.get_endpoint_grid(exit_ep)


@pytest.mark.parametrize(
    "point, expected",
    [((5, 3), (5, 0)), ((-4, 2), (0, 0)), ((15, 2), (10, 0))],
    ids=["alongside", "before start", "past end"],
)
def test_closest_point_stays_on_track_piece(point, expected):
    assert closest_point_on_track_piece(*point, 0, 0, 10, 0) == expected
