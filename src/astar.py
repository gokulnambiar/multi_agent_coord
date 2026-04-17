from __future__ import annotations

import heapq
from collections import defaultdict
from dataclasses import dataclass

from .map_parser import GridMap, GridPosition


Path = list[GridPosition]


@dataclass(frozen=True)
class Constraint:
    agent: int
    kind: str
    time: int
    position: GridPosition | None = None
    edge: tuple[GridPosition, GridPosition] | None = None


@dataclass
class ConstraintTable:
    vertex_constraints: dict[int, set[GridPosition]]
    edge_constraints: dict[int, set[tuple[GridPosition, GridPosition]]]
    latest_time: int


def build_constraint_table(constraints: list[Constraint], agent: int) -> ConstraintTable:
    vertex_constraints: dict[int, set[GridPosition]] = defaultdict(set)
    edge_constraints: dict[int, set[tuple[GridPosition, GridPosition]]] = defaultdict(set)
    latest_time = 0

    for constraint in constraints:
        if constraint.agent != agent:
            continue
        latest_time = max(latest_time, constraint.time)
        if constraint.kind == "vertex" and constraint.position is not None:
            vertex_constraints[constraint.time].add(constraint.position)
        if constraint.kind == "edge" and constraint.edge is not None:
            edge_constraints[constraint.time].add(constraint.edge)

    return ConstraintTable(
        vertex_constraints=dict(vertex_constraints),
        edge_constraints=dict(edge_constraints),
        latest_time=latest_time,
    )


def manhattan_distance(start: GridPosition, goal: GridPosition) -> int:
    return abs(start[0] - goal[0]) + abs(start[1] - goal[1])


def violates_vertex_constraint(position: GridPosition, time_step: int, table: ConstraintTable) -> bool:
    return position in table.vertex_constraints.get(time_step, set())


def violates_edge_constraint(
    current: GridPosition,
    neighbor: GridPosition,
    time_step: int,
    table: ConstraintTable,
) -> bool:
    return (current, neighbor) in table.edge_constraints.get(time_step, set())


def reconstruct_path(
    parents: dict[tuple[GridPosition, int], tuple[GridPosition, int] | None],
    goal_state: tuple[GridPosition, int],
) -> Path:
    state: tuple[GridPosition, int] | None = goal_state
    path: Path = []
    while state is not None:
        position, _ = state
        path.append(position)
        state = parents[state]
    path.reverse()
    return path


def a_star_search(
    grid_map: GridMap,
    start: GridPosition,
    goal: GridPosition,
    constraints: list[Constraint],
    agent: int,
) -> Path | None:
    table = build_constraint_table(constraints, agent)
    if violates_vertex_constraint(start, 0, table):
        return None

    expansion_limit = table.latest_time + grid_map.width * grid_map.height
    open_heap: list[tuple[int, int, GridPosition, int]] = []
    parents: dict[tuple[GridPosition, int], tuple[GridPosition, int] | None] = {(start, 0): None}
    best_cost: dict[tuple[GridPosition, int], int] = {(start, 0): 0}
    tie_breaker = 0

    heapq.heappush(open_heap, (manhattan_distance(start, goal), tie_breaker, start, 0))

    while open_heap:
        _, _, current, time_step = heapq.heappop(open_heap)
        current_state = (current, time_step)
        g_cost = best_cost[current_state]

        if current == goal and time_step >= table.latest_time:
            return reconstruct_path(parents, current_state)

        if time_step > expansion_limit:
            continue

        next_time = time_step + 1
        for neighbor in grid_map.neighbors(current, include_wait=True):
            if violates_vertex_constraint(neighbor, next_time, table):
                continue
            if violates_edge_constraint(current, neighbor, next_time, table):
                continue

            next_state = (neighbor, next_time)
            next_cost = g_cost + 1
            if next_cost >= best_cost.get(next_state, float("inf")):
                continue

            best_cost[next_state] = next_cost
            parents[next_state] = current_state
            tie_breaker += 1
            priority = next_cost + manhattan_distance(neighbor, goal)
            heapq.heappush(open_heap, (priority, tie_breaker, neighbor, next_time))

    return None
