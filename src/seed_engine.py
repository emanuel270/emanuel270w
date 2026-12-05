from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
import ctypes
import multiprocessing
import os
from pathlib import Path
import sys
from threading import Event
from typing import Callable, TypedDict

from src.paths import PROJECT_ROOT

UINT64_MASK = (1 << 64) - 1
MAX_SEED_COUNT = 100_000_000
MAX_RADIUS_BLOCKS = 4096
MAX_BATCH_SIZE = 10_000
MC_VERSION = "1.21.60"
LEGACY_VERSIONS = (
    "1.0.0", "1.1.0", "1.2.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0",
    "1.8.0", "1.9.0", "1.10.0", "1.11.0", "1.12.0", "1.13.0",
    "1.14.0", "1.16.0", "1.17.0", "1.17.30",
)
MODERN_VERSIONS = ("1.18.0", "1.19.0", "1.20.0", "1.21.0", "1.21.50", "1.21.60")
SUPPORTED_VERSIONS = LEGACY_VERSIONS + MODERN_VERSIONS

BIOMES: dict[str, int] = {
    "Ocean": 0,
    "Plains": 1,
    "Desert": 2,
    "Windswept Hills": 3,
    "Forest": 4,
    "Taiga": 5,
    "Swamp": 6,
    "River": 7,
    "Nether Wastes": 8,
    "The End": 9,
    "Snowy Plains": 12,
    "Mushroom Fields": 14,
    "Beach": 16,
    "Jungle": 21,
    "Sparse Jungle": 23,
    "Deep Ocean": 24,
    "Birch Forest": 27,
    "Dark Forest": 29,
    "Savanna": 35,
    "Badlands": 37,
    "Warm Ocean": 44,
    "Lukewarm Ocean": 45,
    "Cold Ocean": 46,
    "Deep Frozen Ocean": 50,
    "Soul Sand Valley": 170,
    "Crimson Forest": 171,
    "Warped Forest": 172,
    "Basalt Deltas": 173,
    "Dripstone Caves": 174,
    "Lush Caves": 175,
    "Meadow": 177,
    "Grove": 178,
    "Snowy Slopes": 179,
    "Jagged Peaks": 180,
    "Frozen Peaks": 181,
    "Stony Peaks": 182,
    "Deep Dark": 183,
    "Mangrove Swamp": 184,
    "Cherry Grove": 185,
    "Pale Garden": 186,
}

STRUCTURES: dict[str, int] = {
    "Desert Pyramid": 1,
    "Jungle Temple": 2,
    "Swamp Hut": 3,
    "Igloo": 4,
    "Village": 5,
    "Ocean Ruin": 6,
    "Shipwreck": 7,
    "Ocean Monument": 8,
    "Woodland Mansion": 9,
    "Pillager Outpost": 10,
    "Ruined Portal": 11,
    "Nether Ruined Portal": 12,
    "Ancient City": 13,
    "Buried Treasure": 14,
    "Mineshaft": 15,
    "Ravine": 16,
    "Lava Lake": 17,
    "Stronghold": 18,
    "Desert Well": 19,
    "Amethyst Geode": 20,
    "Nether Fortress": 22,
    "Bastion": 23,
    "End City": 24,
    "Trail Ruins": 27,
    "Trial Chambers": 28,
    "Overworld Fossil (Coal)": 30,
    "Overworld Fossil (Diamond)": 31,
    "Nether Fossil": 32,
}

BIOME_NAMES = {biome_id: name for name, biome_id in BIOMES.items()}
STRUCTURE_NAMES = {structure_id: name for name, structure_id in STRUCTURES.items()}
STRUCTURE_MIN_VERSIONS = {
    6: "1.4.0",
    7: "1.4.0",
    9: "1.1.0",
    10: "1.11.0",
    11: "1.16.0",
    12: "1.16.0",
    13: "1.19.0",
    16: "1.2.0",
    17: "1.18.0",
    19: "1.13.0",
    20: "1.17.0",
    23: "1.16.0",
    27: "1.20.0",
    28: "1.21.0",
    30: "1.18.0",
    31: "1.18.0",
    32: "1.16.0",
}
_VERSION_ORDER = {version: index for index, version in enumerate(SUPPORTED_VERSIONS)}


def structure_available_in_version(structure_id: int, version: str) -> bool:
    minimum = STRUCTURE_MIN_VERSIONS.get(structure_id, "1.0.0")
    return (
        version in _VERSION_ORDER
        and _VERSION_ORDER[version] >= _VERSION_ORDER[minimum]
    )


class StructureMatch(TypedDict):
    structure_id: int
    structure_x: int
    structure_z: int


class SeedMatch(TypedDict):
    seed: int
    biome_id: int
    structures: list[StructureMatch]


class _NativeMatch(ctypes.Structure):
    _fields_ = [
        ("seed", ctypes.c_int64),
        ("biome_id", ctypes.c_int32),
        ("structure_id", ctypes.c_int32),
        ("structure_x", ctypes.c_int32),
        ("structure_z", ctypes.c_int32),
    ]


class EngineError(RuntimeError):
    """Raised when cubiomes reports an invalid request or generation error."""


def parse_search_inputs(seed_text: str, count: int, radius: int) -> tuple[int, int, int]:
    try:
        seed = int(seed_text.strip(), 10)
    except ValueError as exc:
        raise ValueError("La seed inicial debe ser un entero decimal.") from exc
    if not -(1 << 63) <= seed <= UINT64_MASK:
        raise ValueError("La seed debe estar entre -2^63 y 2^64-1.")
    if not 1 <= count <= MAX_SEED_COUNT:
        raise ValueError(f"La cantidad debe estar entre 1 y {MAX_SEED_COUNT:,}.")
    if not 1 <= radius <= MAX_RADIUS_BLOCKS:
        raise ValueError(f"El radio debe estar entre 1 y {MAX_RADIUS_BLOCKS} bloques.")
    return seed & UINT64_MASK, count, radius


def iter_seed_chunks(first_seed: int, count: int, chunk_size: int = MAX_BATCH_SIZE):
    if count < 0 or chunk_size < 1:
        raise ValueError("El conteo y el tamaño de lote deben ser válidos.")
    offset = 0
    while offset < count:
        batch_count = min(chunk_size, count - offset)
        yield (first_seed + offset) & UINT64_MASK, batch_count
        offset += batch_count


def _native_library_path() -> Path:
    if getattr(sys, "frozen", False):
        root = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))
    else:
        root = PROJECT_ROOT
    if os.name == "nt":
        name = "libcubiomes.dll"
    elif sys.platform == "darwin":
        name = "libcubiomes.dylib"
    else:
        name = "libcubiomes.so"
    candidates = (
        root / name,
        PROJECT_ROOT / "lib" / name,
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise EngineError(
        f"No se encontró {name}. Compila el motor nativo con CMake antes de iniciar."
    )


class SeedEngine:
    def __init__(self) -> None:
        try:
            self._library = ctypes.CDLL(str(_native_library_path()))
        except OSError as exc:
            raise EngineError(f"No se pudo cargar el motor cubiomes: {exc}") from exc

        self._scan = self._library.seedfinder_scan
        self._scan.argtypes = [
            ctypes.c_uint64,
            ctypes.c_uint32,
            ctypes.c_char_p,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.POINTER(ctypes.c_int32),
            ctypes.c_int32,
            ctypes.POINTER(ctypes.c_int32),
            ctypes.c_int32,
            ctypes.POINTER(_NativeMatch),
            ctypes.c_uint32,
            ctypes.POINTER(ctypes.c_uint32),
        ]
        self._scan.restype = ctypes.c_int32

        self._map = self._library.seedfinder_generate_biome_map
        self._map.argtypes = [
            ctypes.c_uint64,
            ctypes.c_char_p,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.c_int32,
            ctypes.POINTER(ctypes.c_int32),
        ]
        self._map.restype = ctypes.c_int32

    def scan(
        self,
        first_seed: int,
        count: int,
        center_x: int,
        center_z: int,
        radius: int,
        biome_ids: tuple[int, ...],
        structure_ids: tuple[int, ...],
        biome_scale: int,
        minecraft_version: str = MC_VERSION,
    ) -> list[SeedMatch]:
        if count < 1 or count > MAX_BATCH_SIZE:
            raise ValueError(f"El lote debe contener de 1 a {MAX_BATCH_SIZE:,} seeds.")
        biome_array = (ctypes.c_int32 * len(biome_ids))(*biome_ids) if biome_ids else None
        structure_array = (
            (ctypes.c_int32 * len(structure_ids))(*structure_ids)
            if structure_ids
            else None
        )
        output_capacity = count * max(1, len(structure_ids))
        output = (_NativeMatch * output_capacity)()
        checked = ctypes.c_uint32()
        result_count = self._scan(
            ctypes.c_uint64(first_seed & UINT64_MASK),
            ctypes.c_uint32(count),
            minecraft_version.encode("ascii"),
            ctypes.c_int32(center_x),
            ctypes.c_int32(center_z),
            ctypes.c_int32(radius),
            ctypes.c_int32(biome_scale),
            biome_array,
            ctypes.c_int32(len(biome_ids)),
            structure_array,
            ctypes.c_int32(len(structure_ids)),
            output,
            ctypes.c_uint32(output_capacity),
            ctypes.byref(checked),
        )
        if result_count < 0:
            raise EngineError(f"El motor nativo rechazó el lote (código {result_count}).")
        if checked.value != count:
            raise EngineError(
                f"El motor comprobó {checked.value} de {count} seeds; el lote quedó incompleto."
            )
        matches: dict[int, SeedMatch] = {}
        for index in range(result_count):
            native_match = output[index]
            seed = int(native_match.seed)
            match = matches.setdefault(
                seed,
                {"seed": seed, "biome_id": int(native_match.biome_id), "structures": []},
            )
            if native_match.structure_id >= 0:
                match["structures"].append(
                    {
                        "structure_id": int(native_match.structure_id),
                        "structure_x": int(native_match.structure_x),
                        "structure_z": int(native_match.structure_z),
                    }
                )
        return list(matches.values())

    def biome_map(
        self,
        seed: int,
        center_x: int,
        center_z: int,
        radius: int,
        resolution: int = 96,
        minecraft_version: str = MC_VERSION,
    ) -> dict[str, object]:
        if not 16 <= resolution <= 256:
            raise ValueError("La resolución del mapa debe estar entre 16 y 256.")
        cell_count = resolution * resolution
        ids = (ctypes.c_int32 * cell_count)()
        result = self._map(
            ctypes.c_uint64(seed & UINT64_MASK),
            minecraft_version.encode("ascii"),
            ctypes.c_int32(center_x),
            ctypes.c_int32(center_z),
            ctypes.c_int32(radius),
            ctypes.c_int32(resolution),
            ids,
        )
        if result != 0:
            raise EngineError(f"No se pudo generar el mapa de biomas (código {result}).")
        biome_grid = [
            [int(ids[row * resolution + col]) for col in range(resolution)]
            for row in range(resolution)
        ]
        radius_cells = (radius + 3) // 4
        stride = max(1, (radius_cells * 2 + resolution - 2) // (resolution - 1))
        origin_x = (center_x // 4) - stride * (resolution - 1) // 2
        origin_z = (center_z // 4) - stride * (resolution - 1) // 2
        return {
            "biomes": biome_grid,
            "origin_x": origin_x * 4,
            "origin_z": origin_z * 4,
            "step_blocks": stride * 4,
        }


_worker_engine: SeedEngine | None = None


def _scan_chunk(payload: tuple) -> list[SeedMatch]:
    global _worker_engine
    if _worker_engine is None:
        _worker_engine = SeedEngine()
    return _worker_engine.scan(*payload)


def search_seeds(
    first_seed: int,
    count: int,
    center_x: int,
    center_z: int,
    radius: int,
    biome_ids: tuple[int, ...],
    structure_ids: tuple[int, ...],
    biome_scale: int,
    minecraft_version: str = MC_VERSION,
    workers: int | None = None,
    progress: Callable[[int, int], None] | None = None,
    cancel_event: Event | None = None,
) -> list[SeedMatch]:
    if not 1 <= count <= MAX_SEED_COUNT:
        raise ValueError(f"La cantidad debe estar entre 1 y {MAX_SEED_COUNT:,}.")
    max_workers = max(1, min(workers or (os.cpu_count() or 1), 32))
    chunks = iter_seed_chunks(first_seed, count)
    matches: list[SeedMatch] = []
    completed = 0
    executor = ProcessPoolExecutor(
        max_workers=max_workers,
        mp_context=multiprocessing.get_context("spawn"),
    )
    pending = {}
    next_chunk = iter(chunks)
    chunk_payload = lambda seed, chunk_count: (
        seed,
        chunk_count,
        center_x,
        center_z,
        radius,
        biome_ids,
        structure_ids,
        biome_scale,
        minecraft_version,
    )
    try:
        while True:
            while len(pending) < max_workers * 2 and not (
                cancel_event is not None and cancel_event.is_set()
            ):
                try:
                    seed, chunk_count = next(next_chunk)
                except StopIteration:
                    break
                future = executor.submit(
                    _scan_chunk, chunk_payload(seed, chunk_count)
                )
                pending[future] = chunk_count
            if cancel_event is not None and cancel_event.is_set():
                for future in tuple(pending):
                    if future.done() and not future.cancelled():
                        chunk_count = pending.pop(future)
                        matches.extend(future.result())
                        completed += chunk_count
                        if progress is not None:
                            progress(completed, count)
                break
            if not pending:
                break
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                chunk_count = pending.pop(future)
                matches.extend(future.result())
                completed += chunk_count
                if progress is not None:
                    progress(completed, count)
    finally:
        for future in pending:
            future.cancel()
        executor.shutdown(wait=True, cancel_futures=True)
    for future, chunk_count in pending.items():
        if future.cancelled():
            continue
        matches.extend(future.result())
        completed += chunk_count
        if progress is not None:
            progress(completed, count)
    return matches
