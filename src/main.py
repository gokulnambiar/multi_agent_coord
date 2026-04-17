from __future__ import annotations

import argparse
from pathlib import Path

from .evaluation import evaluate_solver, save_outputs
from .map_parser import GridMap, load_map


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def ensure_benchmark_data(data_dir: Path) -> list[Path]:
    from data.download_data import download_required_maps

    return download_required_maps(data_dir)


def load_maps(map_paths: list[Path]) -> list[GridMap]:
    return [load_map(path) for path in map_paths]


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a compact CBS replication on MovingAI maps.")
    parser.add_argument("--agent-counts", nargs="+", type=int, default=[2, 4, 6, 8, 10])
    parser.add_argument("--trials", type=int, default=2)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--max-expansions", type=int, default=2_000)
    parser.add_argument("--data-dir", type=Path, default=project_root() / "data")
    parser.add_argument("--output-dir", type=Path, default=project_root() / "outputs")
    return parser


def main() -> None:
    args = build_argument_parser().parse_args()

    map_paths = ensure_benchmark_data(args.data_dir)
    maps = load_maps(map_paths)
    artifacts = evaluate_solver(
        maps=maps,
        agent_counts=args.agent_counts,
        num_trials=args.trials,
        base_seed=args.seed,
        max_expansions=args.max_expansions,
    )
    save_outputs(maps, artifacts, args.output_dir)

    print(f"Saved metrics to {args.output_dir / 'trial_metrics.csv'}")
    print(f"Saved summary to {args.output_dir / 'summary_metrics.csv'}")


if __name__ == "__main__":
    main()
