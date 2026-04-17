from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path


MAP_URLS = {
    "random-32-32-10.map": "https://raw.githubusercontent.com/Qiushi-Lin/MAPF/main/benchmarks/maps/random-32-32-10.map",
    "random-64-64-10.map": "https://raw.githubusercontent.com/Qiushi-Lin/MAPF/main/benchmarks/maps/random-64-64-10.map",
    "warehouse-10-20-10-2-1.map": "https://raw.githubusercontent.com/Qiushi-Lin/MAPF/main/benchmarks/maps/warehouse-10-20-10-2-1.map",
}


def is_valid_map_file(path: Path) -> bool:
    if not path.exists():
        return False
    try:
        first_line = path.read_text().splitlines()[0].strip()
    except (IndexError, OSError, UnicodeDecodeError):
        return False
    return first_line == "type octile"


def download_map(map_name: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if is_valid_map_file(destination):
        return destination

    source_url = MAP_URLS[map_name]
    urllib.request.urlretrieve(source_url, destination)
    if not is_valid_map_file(destination):
        raise ValueError(f"Downloaded file is not a valid MovingAI map: {destination}")
    return destination


def download_required_maps(data_dir: Path) -> list[Path]:
    maps_dir = data_dir / "maps"
    return [download_map(map_name, maps_dir / map_name) for map_name in MAP_URLS]


def main() -> None:
    parser = argparse.ArgumentParser(description="Download a small MovingAI MAPF benchmark subset.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Directory that will contain the downloaded map files.",
    )
    args = parser.parse_args()

    downloaded = download_required_maps(args.data_dir)
    for path in downloaded:
        print(path)


if __name__ == "__main__":
    main()
