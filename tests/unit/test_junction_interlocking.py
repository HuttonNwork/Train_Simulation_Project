"""
Safety rules for junctions, run against both junction types:

1. No train is admitted while the points are moving.
2. Reserving a junction also reserves the exit segment: both or neither.
3. Only the train holding a reservation can release it.
"""
import pytest

from core.segment import Segment
from core.track.double_curve_junction import DoubleCurveJunctionTrack
from core.track.junction import JunctionTrack

TRAIN_1 = "train 1"
TRAIN_2 = "train 2"


def single_junction(grid):
    return JunctionTrack(grid, 5, 15, 5, 19, 5, 18, 7, 18, "junction", "junction")


def double_junction(grid):
    return DoubleCurveJunctionTrack(
        grid, 12, 29, 12, 32, 12, 32, 15, 32, 9, 32, "junction", "double_curve_junction"
    )


# (build junction, exit the points are initially set for, exit that needs a switch)
@pytest.fixture(
    params=[(single_junction, "S", "C"), (double_junction, "L", "R")],
    ids=["JunctionTrack", "DoubleCurveJunctionTrack"],
)
def setup(request, grid, clock):
    build, set_exit, other_exit = request.param
    return build(grid), set_exit, other_exit


# --- Points switching -------------------------------------------------------

def test_train_proceeds_when_points_already_set(setup):
    junction, set_exit, _ = setup
    assert junction.can_proceed("A", set_exit)
    assert junction.can_proceed(set_exit, "A")
    assert not junction.is_switching


def test_wrong_branch_starts_switch_and_holds_train(setup):
    junction, _, other_exit = setup
    assert not junction.can_proceed("A", other_exit)
    assert junction.is_switching


def test_no_movement_admitted_while_points_are_moving(setup):
    junction, set_exit, other_exit = setup
    junction.can_proceed("A", other_exit)
    for exit_ep in (set_exit, other_exit):
        assert not junction.can_proceed("A", exit_ep)
        assert not junction.can_proceed(exit_ep, "A")


def test_switch_completes_only_after_full_delay(setup, clock):
    junction, set_exit, other_exit = setup
    junction.can_proceed("A", other_exit)

    clock.advance(junction.switch_delay - 1)
    junction.update()
    assert not junction.can_proceed("A", other_exit)

    clock.advance(1)
    junction.update()
    assert junction.can_proceed("A", other_exit)
    assert not junction.is_branch_set_for("A", set_exit)


def test_second_request_does_not_restart_or_redirect_switch(setup, clock):
    junction, set_exit, other_exit = setup
    junction.can_proceed("A", other_exit)
    clock.advance(junction.switch_delay - 1)
    junction.can_proceed("A", set_exit)  # competing request mid-switch

    clock.advance(1)
    junction.update()
    assert junction.is_branch_set_for("A", other_exit)


# --- Reservation ------------------------------------------------------------

def test_reservation_takes_junction_and_exit_segment(setup):
    junction, _, _ = setup
    exit_segment = Segment("exit")
    assert junction.can_reserve_junction(TRAIN_1, exit_segment)
    assert junction.occupied_by == TRAIN_1
    assert exit_segment.occupied_by == TRAIN_1


def test_occupied_exit_leaves_junction_unreserved(setup):
    junction, _, _ = setup
    exit_segment = Segment("exit")
    exit_segment.request_entry(TRAIN_2)
    assert not junction.can_reserve_junction(TRAIN_1, exit_segment)
    assert junction.occupied_by is None
    assert exit_segment.occupied_by == TRAIN_2


def test_occupied_junction_leaves_exit_unreserved(setup):
    junction, _, _ = setup
    junction.can_reserve_junction(TRAIN_1, Segment("exit 1"))
    second_exit = Segment("exit 2")
    assert not junction.can_reserve_junction(TRAIN_2, second_exit)
    assert junction.occupied_by == TRAIN_1
    assert second_exit.occupied_by is None


def test_only_holder_can_release_junction(setup):
    junction, _, _ = setup
    junction.can_reserve_junction(TRAIN_1, Segment("exit"))
    junction.release_junction(TRAIN_2)
    assert junction.occupied_by == TRAIN_1
    junction.release_junction(TRAIN_1)
    assert junction.occupied_by is None
