"""Run and fingerprint the same CloudVision import on a PC or in Pyodide."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import time
from pathlib import Path

from cloudvision.catalog import read
from cloudvision.importer.build import import_map
from cloudvision.store import Store, read_json

GRID_ROOT = "https://raw.githubusercontent.com/cloud9esports/stl-hackathon-2026-grid-starter/af2355877299e99b27e247951415e6fb5a40fc82"


def files_for(map_id: str) -> tuple[str, ...]:
    if not re.fullmatch(r"[1-9][0-9]*-[1-9][0-9]*", map_id):
        raise ValueError("Enter a series ID and map number, separated by a hyphen.")
    series, _ = map_id.split("-")
    return (
        "meta/games.csv",
        "val/series.csv",
        f"val/events_{series}_grid.jsonl.zst",
        f"val-ability-supplements/{series}.jsonl.zst",
    )


def measure(map_id: str, source: Path, output: Path) -> dict:
    game = read((source, False)).games.get(map_id)
    if game is None or game.why_not:
        raise ValueError(game.why_not if game else "This map is missing from the GRID catalog.")
    store = Store(output)
    start = time.perf_counter()
    report = import_map(game, source, store)
    seconds = time.perf_counter() - start
    match = read_json(store.game(map_id))
    del report["seconds"]
    # Compare all data, irrespective of JSON key order or the serializer version.
    payload = json.dumps((match, report), sort_keys=True, separators=(",", ":")).encode("ascii")
    return {"sha256": hashlib.sha256(payload).hexdigest(), "importMs": round(1000 * seconds)}


def main() -> None:
    from urllib.request import urlopen

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("maps", nargs="+", help="Map IDs, each a series ID followed by a map number")
    args = parser.parse_args()
    for map_id in args.maps:
        with tempfile.TemporaryDirectory(prefix="cloudvision-benchmark-") as folder:
            root = Path(folder)
            source = root / "grid"
            for name in files_for(map_id):
                path = source / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with urlopen(f"{GRID_ROOT}/{name}", timeout=60) as response, path.open("wb") as file:
                    shutil.copyfileobj(response, file)
            print(json.dumps({"map": map_id, **measure(map_id, source, root / "result")}), flush=True)


if __name__ == "__main__":
    main()
