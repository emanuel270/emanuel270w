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
        structures = result["structures"]
        rows = structures or [
            {"structure_id": -1, "structure_x": "", "structure_z": ""}
        ]
        for structure in rows:
            structure_id = structure["structure_id"]
            writer.writerow(
                [
                    result["seed"],
                    BIOME_NAMES.get(result["biome_id"], f"Biome {result['biome_id']}"),
                    STRUCTURE_NAMES.get(
                        structure_id,
                        "—" if structure_id < 0 else f"Structure {structure_id}",
                    ),
                    structure["structure_x"],
                    structure["structure_z"],
                ]
            )
