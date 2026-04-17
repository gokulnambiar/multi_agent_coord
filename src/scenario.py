from __future__ import annotations

import random
from dataclasses import dataclass

from .map_parser import GridMap, GridPosition


@dataclass(frozen=True)
class AgentTask:
    start: GridPosition
    goal: GridPosition


def generate_random_tasks(grid_map: GridMap, num_agents: int, rng: random.Random) -> list[AgentTask]:
    component = grid_map.largest_connected_component()
    if len(component) < num_agents * 2:
        raise ValueError(f"Map {grid_map.name} does not have enough connected free cells for {num_agents} agents.")

    selected_cells = rng.sample(component, num_agents * 2)
    starts = selected_cells[:num_agents]
    goals = selected_cells[num_agents:]
    return [AgentTask(start=start, goal=goal) for start, goal in zip(starts, goals)]
