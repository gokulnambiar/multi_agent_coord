from __future__ import annotations

import csv
import math
import random
import time
from dataclasses import dataclass
from pathlib import Path

from .cbs import CbsResult, solve_with_cbs
from .map_parser import GridMap
from .scenario import AgentTask, generate_random_tasks
from .visualization import plot_metric_by_agents, render_animation, render_trajectory_plot


@dataclass
class TrialResult:
    map_name: str
    num_agents: int
    trial: int
    success: bool
    runtime_seconds: float
    makespan: float
    total_cost: float
    expanded_nodes: int
    failure_reason: str | None


@dataclass
class EvaluationArtifacts:
    metrics_rows: list[dict]
    summary_rows: list[dict]
    representative_map: str | None
    representative_tasks: list[AgentTask] | None
    representative_paths: list[list[tuple[int, int]]] | None


def summarize_paths(result: CbsResult) -> tuple[float, float]:
    makespan = max((len(path) - 1 for path in result.paths), default=float("nan"))
    total_cost = sum((len(path) - 1 for path in result.paths), start=0)
    return float(makespan), float(total_cost)


def evaluate_solver(
    maps: list[GridMap],
    agent_counts: list[int],
    num_trials: int,
    base_seed: int,
    max_expansions: int,
) -> EvaluationArtifacts:
    trial_results: list[TrialResult] = []
    representative_map: str | None = None
    representative_tasks: list[AgentTask] | None = None
    representative_paths: list[list[tuple[int, int]]] | None = None

    for map_index, grid_map in enumerate(maps):
        for num_agents in agent_counts:
            for trial in range(num_trials):
                rng = random.Random(base_seed + map_index * 1_000 + num_agents * 100 + trial)
                tasks = generate_random_tasks(grid_map, num_agents, rng)

                start_time = time.perf_counter()
                result = solve_with_cbs(grid_map, tasks, max_expansions=max_expansions)
                runtime_seconds = time.perf_counter() - start_time

                makespan, total_cost = summarize_paths(result) if result.success else (float("nan"), float("nan"))
                trial_results.append(
                    TrialResult(
                        map_name=grid_map.name,
                        num_agents=num_agents,
                        trial=trial,
                        success=result.success,
                        runtime_seconds=runtime_seconds,
                        makespan=makespan,
                        total_cost=total_cost,
                        expanded_nodes=result.num_expanded,
                        failure_reason=result.failure_reason,
                    )
                )

                if result.success and representative_paths is None and num_agents >= min(6, max(agent_counts)):
                    representative_map = grid_map.name
                    representative_tasks = tasks
                    representative_paths = result.paths

    metrics_rows = [result.__dict__ for result in trial_results]
    summary_rows = build_summary_rows(metrics_rows)

    return EvaluationArtifacts(
        metrics_rows=metrics_rows,
        summary_rows=summary_rows,
        representative_map=representative_map,
        representative_tasks=representative_tasks,
        representative_paths=representative_paths,
    )


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def numeric_mean(values: list[float]) -> float:
    valid_values = [value for value in values if not math.isnan(value)]
    return mean(valid_values)


def build_summary_rows(metrics_rows: list[dict]) -> list[dict]:
    grouped_rows: dict[tuple[str, int], list[dict]] = {}
    for row in metrics_rows:
        key = (row["map_name"], row["num_agents"])
        grouped_rows.setdefault(key, []).append(row)

    summary_rows: list[dict] = []
    for (map_name, num_agents), rows in sorted(grouped_rows.items()):
        summary_rows.append(
            {
                "map_name": map_name,
                "num_agents": num_agents,
                "success_rate": mean([1.0 if row["success"] else 0.0 for row in rows]),
                "runtime_seconds": mean([row["runtime_seconds"] for row in rows]),
                "makespan": numeric_mean([row["makespan"] for row in rows]),
                "total_cost": numeric_mean([row["total_cost"] for row in rows]),
                "expanded_nodes": mean([row["expanded_nodes"] for row in rows]),
            }
        )
    return summary_rows


def write_csv(rows: list[dict], output_path: Path) -> None:
    if not rows:
        return

    with output_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def save_outputs(
    maps: list[GridMap],
    artifacts: EvaluationArtifacts,
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(artifacts.metrics_rows, output_dir / "trial_metrics.csv")
    write_csv(artifacts.summary_rows, output_dir / "summary_metrics.csv")

    plot_metric_by_agents(
        artifacts.summary_rows,
        metric="runtime_seconds",
        ylabel="Runtime (seconds)",
        title="CBS runtime vs number of agents",
        output_path=output_dir / "runtime_vs_agents.png",
    )
    plot_metric_by_agents(
        artifacts.summary_rows,
        metric="makespan",
        ylabel="Average makespan",
        title="Solution makespan vs number of agents",
        output_path=output_dir / "makespan_vs_agents.png",
    )

    if artifacts.representative_map is None or artifacts.representative_paths is None:
        return

    map_lookup = {grid_map.name: grid_map for grid_map in maps}
    representative_grid = map_lookup[artifacts.representative_map]
    render_trajectory_plot(
        representative_grid,
        artifacts.representative_paths,
        output_dir / "representative_paths.png",
    )
    render_animation(
        representative_grid,
        artifacts.representative_paths,
        output_dir / "representative_animation.gif",
    )
