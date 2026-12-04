"""Fast, deterministic *heuristic* seed scoring for the desktop explorer.

This module intentionally does not claim to reproduce Minecraft Bedrock worldgen.
Its synthetic candidates are useful for exploring the UI and prioritizing seeds,
but must be verified in-game.
"""

from __future__ import annotations

import math
from typing import Any

MASK64 = (1 << 64) - 1
MIN_SEED = -(1 << 63)
MAX_SEED = (1 << 63) - 1


def mix64(value: int) -> int:
    """SplitMix64 finalizer, used to create repeatable synthetic samples."""
    value &= MASK64
    value = ((value ^ (value >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    value = ((value ^ (value >> 27)) * 0x94D049BB133111EB) & MASK64
    return value ^ (value >> 31)


def evaluate_seed(seed: int, radius: int) -> dict[str, Any] | None:
    """Return one synthetic village candidate, or None for a non-candidate seed."""
    sample = mix64(seed ^ 0x6A09E667F3BCC909)
    if sample % 97 != 0:
        return None

    x_span = radius * 2 + 1
    x = int((sample >> 8) % x_span) - radius
    z = int((sample >> 25) % x_span) - radius
    if x * x + z * z > radius * radius:
        return None

    smithy_sample = mix64(seed ^ 0xBB67AE8584CAA73B)
    if smithy_sample % 4:
        return None

    biome_sample = mix64(seed ^ 0x3C6EF372FE94F82B)
    plains = biome_sample % 100 < 52
    distance = math.isqrt(x * x + z * z)
    nearby_sample = mix64(seed ^ 0xA54FF53A5F1D36F1)
    nearby = []
    if nearby_sample % 3 == 0:
        nearby.append("estructura estimada")
    if (nearby_sample >> 8) % 5 == 0:
        nearby.append("agua estimada")

    score = 50 + (25 if plains else 0) + max(0, 20 - distance * 20 // max(1, radius))
    score += 5 if nearby else 0
    return {
        "seed": seed,
        "village_x": x,
        "village_z": z,
        "distance": distance,
        "biome": "llanura (estimada)" if plains else "otro bioma (estimado)",
        "nearby": ", ".join(nearby) if nearby else "ninguna detectada",
        "score": min(score, 100),
    }


def search_batch(start: int, count: int, radius: int) -> tuple[int, list[dict[str, Any]]]:
    """Scan a batch and return its number checked plus heuristic matches."""
    matches = []
    for seed in range(start, start + count):
        result = evaluate_seed(seed, radius)
        if result is not None:
            matches.append(result)
    return count, matches


def terrain_height(seed: int, x: int, z: int) -> float:
    """Create smooth synthetic terrain for visualization, not Minecraft terrain."""
    # Interpolated value noise at two scales.
    def lattice(ix: int, iz: int, salt: int) -> float:
        value = mix64(seed ^ (ix * 0x9E3779B185EBCA87) ^ (iz * 0xC2B2AE3D27D4EB4F) ^ salt)
        return (value / MASK64) * 2.0 - 1.0

    def smooth_noise(scale: int, salt: int) -> float:
        fx, fz = x / scale, z / scale
        ix, iz = math.floor(fx), math.floor(fz)
        tx, tz = fx - ix, fz - iz
        tx = tx * tx * (3 - 2 * tx)
        tz = tz * tz * (3 - 2 * tz)
        a = lattice(ix, iz, salt) * (1 - tx) + lattice(ix + 1, iz, salt) * tx
        b = lattice(ix, iz + 1, salt) * (1 - tx) + lattice(ix + 1, iz + 1, salt) * tx
        return a * (1 - tz) + b * tz

    return 8 + smooth_noise(90, 0x510E527FADE682D1) * 12 + smooth_noise(28, 0x9B05688C2B3E6C1F) * 4


def terrain_biome(seed: int, x: int, z: int, height: float) -> str:
    """Return a display-only synthetic biome class."""
    sample = mix64(seed ^ (x * 0x165667B19E3779F9) ^ (z * 0x85EBCA77C2B2AE63))
    if height < 5.0:
        return "water"
    choice = sample % 100
    if choice < 12:
        return "desert"
    if choice < 35:
        return "forest"
    return "plains"
