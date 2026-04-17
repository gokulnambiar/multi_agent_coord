# multi_agent_coord

This project replicates a compact multi-agent path finding workflow on MovingAI benchmark grids. It uses A* to plan individual shortest paths on a grid and Conflict-Based Search (CBS) to resolve agent-agent collisions until a collision-free joint plan is found or the search budget is exhausted.

## Problem

Given a benchmark grid map, the goal is to assign start and goal cells to multiple agents and find paths that avoid both static obstacles and dynamic collisions with other agents. The project focuses on standard vertex and edge conflicts and keeps the solver close to the textbook CBS formulation.

## Approach

- Parse MovingAI octile maps into traversable grid cells.
- Sample random start and goal pairs from the largest connected free-space component.
- Solve each agent path with a constrained 4-connected A* search that also allows wait actions.
- Run CBS at the high level to detect the first conflict, branch on the corresponding constraint, and replan only the affected agent.
- Aggregate runtime, success rate, makespan, and total path cost across modest local experiments.

## Dataset Used

The pipeline downloads a small public subset of the [MovingAI MAPF benchmark set](https://movingai.com/benchmarks/mapf.html) from a public GitHub mirror that preserves the original benchmark files:

- `random-32-32-10.map`
- `random-64-64-10.map`
- `warehouse-10-20-10-2-1.map`

These maps cover small random obstacles, a larger random grid, and a warehouse-style layout without making the demo too slow for a local laptop run.

## Algorithms Used

- Low level: A* with Manhattan heuristic, wait actions, and time-indexed vertex and edge constraints
- High level: Conflict-Based Search with first-conflict detection and binary branching

## Evaluation Setup

The default run evaluates agent counts `2 4 6 8 10` on each benchmark map for two random trials per setting. For each run the pipeline records:

- runtime
- success or failure
- makespan
- total path cost
- expanded CBS nodes

## Results

Running the pipeline saves:

- per-trial metrics in `outputs/trial_metrics.csv`
- aggregated metrics in `outputs/summary_metrics.csv`
- a runtime scaling plot
- a makespan scaling plot
- a static trajectory figure
- a short GIF showing one successful multi-agent plan over time

The implementation is intentionally compact. It is meant to be easy to inspect, explain, and adapt during an interview or research replication discussion.
