from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from .astar import Constraint, Path, a_star_search
from .map_parser import GridMap, GridPosition
from .scenario import AgentTask


@dataclass(frozen=True)
class Conflict:
    kind: str
    time: int
    first_agent: int
    second_agent: int
    position: GridPosition | None = None
    edge: tuple[GridPosition, GridPosition] | None = None


@dataclass(order=True)
class PriorityNode:
    priority: tuple[int, int, int]
    node_id: int = field(compare=False)
    constraints: list[Constraint] = field(compare=False)
    paths: list[Path] = field(compare=False)


@dataclass
class CbsResult:
    success: bool
    paths: list[Path]
    num_expanded: int
    failure_reason: str | None = None


def path_position(path: Path, time_step: int) -> GridPosition:
    if time_step < len(path):
        return path[time_step]
    return path[-1]


def detect_first_conflict(paths: list[Path]) -> Conflict | None:
    longest_path = max(len(path) for path in paths)

    for time_step in range(longest_path):
        positions = [path_position(path, time_step) for path in paths]
        for first_agent in range(len(paths)):
            for second_agent in range(first_agent + 1, len(paths)):
                if positions[first_agent] == positions[second_agent]:
                    return Conflict(
                        kind="vertex",
                        time=time_step,
                        first_agent=first_agent,
                        second_agent=second_agent,
                        position=positions[first_agent],
                    )

                if time_step == 0:
                    continue

                previous_first = path_position(paths[first_agent], time_step - 1)
                previous_second = path_position(paths[second_agent], time_step - 1)
                if previous_first == positions[second_agent] and previous_second == positions[first_agent]:
                    return Conflict(
                        kind="edge",
                        time=time_step,
                        first_agent=first_agent,
                        second_agent=second_agent,
                        edge=(previous_first, positions[first_agent]),
                    )

    return None


def compute_solution_cost(paths: list[Path]) -> int:
    return sum(len(path) - 1 for path in paths)


def node_priority(paths: list[Path], node_id: int) -> tuple[int, int, int]:
    total_cost = compute_solution_cost(paths)
    makespan = max(len(path) - 1 for path in paths)
    return (total_cost, makespan, node_id)


def initial_paths(grid_map: GridMap, tasks: list[AgentTask]) -> list[Path] | None:
    paths: list[Path] = []
    for agent_index, task in enumerate(tasks):
        path = a_star_search(grid_map, task.start, task.goal, constraints=[], agent=agent_index)
        if path is None:
            return None
        paths.append(path)
    return paths


def branch_constraints(conflict: Conflict) -> list[Constraint]:
    if conflict.kind == "vertex" and conflict.position is not None:
        return [
            Constraint(agent=conflict.first_agent, kind="vertex", time=conflict.time, position=conflict.position),
            Constraint(agent=conflict.second_agent, kind="vertex", time=conflict.time, position=conflict.position),
        ]

    if conflict.kind == "edge" and conflict.edge is not None:
        first_from, first_to = conflict.edge
        return [
            Constraint(agent=conflict.first_agent, kind="edge", time=conflict.time, edge=(first_from, first_to)),
            Constraint(agent=conflict.second_agent, kind="edge", time=conflict.time, edge=(first_to, first_from)),
        ]

    raise ValueError("Incomplete conflict definition")


def solve_with_cbs(
    grid_map: GridMap,
    tasks: list[AgentTask],
    max_expansions: int = 2_000,
) -> CbsResult:
    root_paths = initial_paths(grid_map, tasks)
    if root_paths is None:
        return CbsResult(success=False, paths=[], num_expanded=0, failure_reason="low_level_failure")

    node_counter = 0
    open_heap: list[PriorityNode] = [
        PriorityNode(priority=node_priority(root_paths, node_counter), node_id=node_counter, constraints=[], paths=root_paths)
    ]
    heapq.heapify(open_heap)
    expansions = 0

    while open_heap and expansions < max_expansions:
        current_node = heapq.heappop(open_heap)
        expansions += 1

        conflict = detect_first_conflict(current_node.paths)
        if conflict is None:
            return CbsResult(success=True, paths=current_node.paths, num_expanded=expansions)

        for new_constraint in branch_constraints(conflict):
            updated_constraints = list(current_node.constraints)
            updated_constraints.append(new_constraint)
            updated_paths = list(current_node.paths)
            agent = new_constraint.agent
            replanned_path = a_star_search(
                grid_map=grid_map,
                start=tasks[agent].start,
                goal=tasks[agent].goal,
                constraints=updated_constraints,
                agent=agent,
            )
            if replanned_path is None:
                continue

            updated_paths[agent] = replanned_path
            node_counter += 1
            heapq.heappush(
                open_heap,
                PriorityNode(
                    priority=node_priority(updated_paths, node_counter),
                    node_id=node_counter,
                    constraints=updated_constraints,
                    paths=updated_paths,
                ),
            )

    return CbsResult(success=False, paths=[], num_expanded=expansions, failure_reason="cbs_expansion_limit")
