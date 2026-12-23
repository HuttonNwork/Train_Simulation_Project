"""
Shared pytest setup.

Runs Pygame headlessly (SDL "dummy" drivers), so the real classes, including
their sprite loading, can be tested without a screen, e.g. on a CI server.
"""
import os

# Must be set before pygame is imported
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

from pathlib import Path

import pygame
import pytest

from core.grid import Grid

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class FakeClock:
    """Stands in for pygame.time.get_ticks so tests control time (in ms)."""

    def __init__(self):
        self.now = 0

    def advance(self, ms):
        self.now += ms


@pytest.fixture(scope="session", autouse=True)
def headless_pygame():
    pygame.init()
    pygame.display.set_mode((100, 100))  # convert_alpha() needs a display
    yield
    pygame.quit()


@pytest.fixture(autouse=True)
def run_from_project_root(monkeypatch):
    """The code loads assets/ and data/ by paths relative to the project root."""
    monkeypatch.chdir(PROJECT_ROOT)


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: fake.now)
    return fake


@pytest.fixture
def grid():
    return Grid(50, 50, cell_size=40)
