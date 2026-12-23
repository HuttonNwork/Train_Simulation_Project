import pytest


def test_grid_to_screen_returns_cell_centre(grid):
    assert grid.grid_to_screen(row=2, col=3) == (140, 100)  # x from col, y from row


@pytest.mark.parametrize("cell", [(0, 0), (2, 3), (49, 49)])
def test_screen_to_grid_reverses_grid_to_screen(grid, cell):
    assert grid.screen_to_grid(*grid.grid_to_screen(*cell)) == cell


def test_objects_can_be_added_and_removed(grid):
    grid.add_object(1, 1, "train")
    assert grid.objects_at(1, 1) == {"train"}
    grid.remove_object(1, 1, "train")
    assert grid.objects_at(1, 1) == set()


@pytest.mark.parametrize("cell", [(-1, 0), (0, -1), (50, 0), (0, 50)])
def test_out_of_bounds_cells_are_ignored(grid, cell):
    grid.add_object(*cell, "train")
    assert grid.objects_at(*cell) == set()
    assert list(grid.all_objects()) == []
