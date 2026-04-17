from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np


GridPosition = tuple[int, int]
TRAVERSABLE_TILES = {".", "G", "S", "T"}


@dataclass(frozen=True)
class GridMap:
    name: str
    width: int
    height: int
    traversable: np.ndarray

    def in_bounds(self, position: GridPosition) -> bool:
        row, col = position
        return 0 <= row < self.height and 0 <= col < self.width

    def is_free(self, position: GridPosition) -> bool:
        row, col = position
        return bool(self.traversable[row, col])

    def neighbors(self, position: GridPosition, include_wait: bool = True) -> list[GridPosition]:
        row, col = position
        moves = [(row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)]
        valid_moves = [candidate for candidate in moves if self.in_bounds(candidate) and self.is_free(candidate)]
        if include_wait:
            valid_moves.append(position)
        return valid_moves

    @property
    def free_cells(self) -> list[GridPosition]:
        rows, cols = np.where(self.traversable)
        return list(zip(rows.tolist(), cols.tolist()))

    def largest_connected_component(self) -> list[GridPosition]:
        seen: set[GridPosition] = set()
        largest_component: list[GridPosition] = []

        for start in self.free_cells:
            if start in seen:
                continue

            component: list[GridPosition] = []
            queue: deque[GridPosition] = deque([start])
            seen.add(start)

            while queue:
                current = queue.popleft()
                component.append(current)
                for neighbor in self.neighbors(current, include_wait=False):
                    if neighbor in seen:
                        continue
                    seen.add(neighbor)
                    queue.append(neighbor)

            if len(component) > len(largest_component):
                largest_component = component

        return largest_component


def load_map(map_path: Path) -> GridMap:
    lines = [line.rstrip("\n") for line in map_path.read_text().splitlines() if line.strip()]
    if len(lines) < 4 or lines[0] != "type octile":
        raise ValueError(f"Unsupported map format in {map_path}")

    height = int(lines[1].split()[1])
    width = int(lines[2].split()[1])
    grid_lines = lines[4 : 4 + height]
    traversable = np.array([[cell in TRAVERSABLE_TILES for cell in row] for row in grid_lines], dtype=bool)

    return GridMap(name=map_path.stem, width=width, height=height, traversable=traversable)
