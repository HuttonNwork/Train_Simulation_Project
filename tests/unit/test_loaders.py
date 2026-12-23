"""
Checks every hand-written layout and route in data/, so a typo in the JSON
fails a test instead of breaking a running simulation.
"""
from pathlib import Path

import pytest

from controller.route_loader import load_route
from controller.track_loader import load_track_layout
from core.grid import Grid

ROOT = Path(__file__).resolve().parents[2]
LAYOUTS = sorted((ROOT / "data/Tracks").rglob("*.JSON"))
ROUTES = sorted((ROOT / "data/Routes").rglob("*.JSON"))
JUNCTION_TYPES = ("junction", "double_curve_junction")

# Known data bugs. strict=True makes pytest fail once one is fixed, so these
# markers can't be left behind by accident.
KNOWN_BAD_ROUTES = {
    "Rectangle_with_Two_Junctions/seg1_to_seg3_and_back":
        "unsupported route format ('steps'/'track_id') that load_route can't read",
    "Rectangle_with_Two_Junctions/seg3_to_seg1_and_back":
        "unsupported route format ('steps'/'track_id') that load_route can't read",
    "Rectangle_with_Two_Junctions_and_Two_Stations/outer_loop_and_shortcut":
        "skips track pieces between stations and junctions (80px jumps)",
}


def route_params():
    for path in ROUTES:
        name = f"{path.parent.name}/{path.stem}"
        reason = KNOWN_BAD_ROUTES.get(name)
        marks = [pytest.mark.xfail(reason=reason, strict=True)] if reason else []
        yield pytest.param(path, id=name, marks=marks)


def load_layout(path):
    return load_track_layout(path, Grid(50, 50, cell_size=40))


def test_data_files_were_found():
    assert LAYOUTS and ROUTES


@pytest.mark.parametrize("path", LAYOUTS, ids=lambda p: p.stem)
def test_layout_loads_with_valid_segments(path):
    tracks, segments, _ = load_layout(path)
    assert tracks
    for piece in tracks.values():
        if piece.track_type in JUNCTION_TYPES:
            # Junctions have their own lock, so must not belong to a segment
            assert piece.segment is None, f"{piece} should not have a segment"
        else:
            assert piece.segment in segments.values(), f"{piece} has no segment"
            assert piece in piece.segment.track_pieces


@pytest.mark.parametrize("path", route_params())
def test_route_is_continuous(path):
    """Each step uses valid endpoints and starts where the previous one ended."""
    layout_path = next(p for p in LAYOUTS if p.stem == path.parent.name)
    tracks, _, _ = load_layout(layout_path)
    steps = load_route(path, tracks)
    assert steps

    previous_end = None
    for step in steps:
        piece = step["track_obj"]
        start = piece.get_endpoint_coords(step["entry"])
        if previous_end is not None:
            assert start == previous_end, f"route jumps before {step['track_id']}"
        previous_end = piece.get_endpoint_coords(step["exit"])
