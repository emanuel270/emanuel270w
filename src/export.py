from __future__ import annotations

import csv
from typing import TextIO

from src.seed_engine import BIOME_NAMES, STRUCTURE_NAMES


def write_results_csv(results: list[dict], output: TextIO) -> None:
    writer = csv.writer(output)
    writer.writerow(
        ["seed", "biome", "structure", "structure_x", "structure_z"]
    )
    for result in results:
        writer.writerow(
            [
                result["seed"],
                BIOME_NAMES.get(result["biome_id"], f"Biome {result['biome_id']}"),
                STRUCTURE_NAMES.get(
                    result["structure_id"],
                    "—" if result["structure_id"] < 0 else f"Structure {result['structure_id']}",
                ),
                result["structure_x"],
                result["structure_z"],
            ]
        )
