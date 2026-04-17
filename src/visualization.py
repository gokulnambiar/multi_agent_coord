from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import imageio.v2 as imageio
import matplotlib.pyplot as plt
import numpy as np

from .astar import Path as AgentPath
from .map_parser import GridMap


def _path_position(path: AgentPath, time_step: int) -> tuple[int, int]:
    if time_step < len(path):
        return path[time_step]
    return path[-1]


def render_trajectory_plot(grid_map: GridMap, paths: list[AgentPath], output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.imshow(grid_map.traversable, cmap="gray_r", interpolation="none")

    colors = plt.cm.get_cmap("tab10", len(paths))
    for index, path in enumerate(paths):
        rows = [position[0] for position in path]
        cols = [position[1] for position in path]
        ax.plot(cols, rows, color=colors(index), linewidth=2, label=f"Agent {index}")
        ax.scatter(cols[0], rows[0], color=colors(index), marker="o", s=40)
        ax.scatter(cols[-1], rows[-1], color=colors(index), marker="X", s=60)

    ax.set_title(f"Collision-free trajectories on {grid_map.name}")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def render_animation(grid_map: GridMap, paths: list[AgentPath], output_path: Path, fps: int = 3) -> None:
    frames: list[np.ndarray] = []
    horizon = max(len(path) for path in paths)
    colors = plt.cm.get_cmap("tab10", len(paths))

    for time_step in range(horizon):
        fig, ax = plt.subplots(figsize=(8, 8))
        ax.imshow(grid_map.traversable, cmap="gray_r", interpolation="none")

        for index, path in enumerate(paths):
            rows = [position[0] for position in path[: time_step + 1]]
            cols = [position[1] for position in path[: time_step + 1]]
            current_row, current_col = _path_position(path, time_step)
            ax.plot(cols, rows, color=colors(index), linewidth=2, alpha=0.7)
            ax.scatter(current_col, current_row, color=colors(index), s=60)

        ax.set_title(f"{grid_map.name} at step {time_step}")
        ax.set_xticks([])
        ax.set_yticks([])
        fig.tight_layout()
        fig.canvas.draw()
        frame = np.asarray(fig.canvas.buffer_rgba())[:, :, :3]
        frames.append(frame)
        plt.close(fig)

    imageio.mimsave(output_path, frames, fps=fps)


def plot_metric_by_agents(summary_rows: list[dict], metric: str, ylabel: str, title: str, output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    grouped_rows: dict[str, list[dict]] = defaultdict(list)
    for row in summary_rows:
        grouped_rows[row["map_name"]].append(row)

    for map_name, rows in grouped_rows.items():
        rows = sorted(rows, key=lambda row: row["num_agents"])
        ax.plot(
            [row["num_agents"] for row in rows],
            [row[metric] for row in rows],
            marker="o",
            linewidth=2,
            label=map_name,
        )

    ax.set_xlabel("Number of agents")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=180)
    plt.close(fig)
