"""Players walking over every part of a made-up map, as they would in hundreds of games.

Eight made-up matches are too few to measure a floor. These positions fill the gap, and they
follow the same limits as real ones: nobody stands inside a wall or a box, or right against it.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely import Polygon

from .arena import STEP_UP, Arena, Patch
from .grid_file import OFFSET

BODY = 0.4
"""Meters between a player's middle and a wall."""
HEAD = 1.8
GAMES = 40
SPACE = 0.25


def walkabout(arena: Arena, first_game: int) -> np.ndarray:
    """Positions in the layout of `Positions.casts`: x, y, z, three speeds and a game number."""
    floors = [p for p in arena.patches if not p.box]
    boxes = [p for p in arena.patches if p.box]
    ground = shapely.union_all([_area(p) for p in floors])
    right, up = _grid(ground)
    free = shapely.contains_xy(ground.buffer(-BODY), right, up)
    right, up = right[free], up[free]

    levels = np.full((len(floors), len(right)), np.nan)
    for n, patch in enumerate(floors):
        here = shapely.contains_xy(_area(patch), right, up)
        z = np.where(here, height(patch, right, up), np.nan)
        # Two patches at almost the same height are one floor. The first one counts.
        same = (np.abs(levels[:n] - z) <= STEP_UP).any(axis=0)
        levels[n] = np.where(same, np.nan, z)
    for box in boxes:
        top = height(box, right, up)
        levels[:, shapely.contains_xy(_area(box).buffer(BODY), right, up) & (levels < top).any(axis=0)] = np.nan
    tops = [np.where(shapely.contains_xy(_area(b), right, up), height(b, right, up), np.nan) for b in boxes]
    levels = np.vstack([levels, *tops])
    for one in levels:  # nobody fits under a floor that is too low
        one[((levels > one) & (levels < one + HEAD)).any(axis=0)] = np.nan
    level, point = np.nonzero(~np.isnan(levels))
    at = {"right": right[point], "up": up[point], "z": levels[level, point]}
    found = np.column_stack([at["up"] * 100 + OFFSET, at["right"] * 100 + OFFSET, at["z"] * 100])
    game = first_game + np.random.default_rng(0).integers(0, GAMES, len(found))
    return np.column_stack([found, np.zeros_like(found), game]).astype(np.float32)


def height(patch: Patch, right: np.ndarray, up: np.ndarray) -> np.ndarray:
    start, per_right, per_up = patch.height
    return start + per_right * right + per_up * up


def _area(patch: Patch) -> Polygon:
    return Polygon(patch.corners)


def _grid(ground: Polygon) -> tuple[np.ndarray, np.ndarray]:
    x0, y0, x1, y1 = ground.bounds
    a, b = np.meshgrid(np.arange(x0 + SPACE / 2, x1, SPACE), np.arange(y0 + SPACE / 2, y1, SPACE))
    return a.ravel(), b.ravel()
