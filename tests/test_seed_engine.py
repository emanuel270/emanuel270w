import unittest
import os
import sys
from concurrent.futures import Future
from io import StringIO
from threading import Event
from unittest.mock import patch

from src.seed_engine import (
    BIOMES,
    EngineError,
    MAX_BATCH_SIZE,
    MAX_SEED_COUNT,
    PROJECT_ROOT,
    UINT64_MASK,
    iter_seed_chunks,
    parse_search_inputs,
    search_seeds,
    structure_available_in_version,
)
from src.export import write_results_csv

if os.name == "nt":
    NATIVE_LIBRARY = PROJECT_ROOT / "lib" / "libcubiomes.dll"
elif sys.platform == "darwin":
    NATIVE_LIBRARY = PROJECT_ROOT / "lib" / "libcubiomes.dylib"
else:
    NATIVE_LIBRARY = PROJECT_ROOT / "lib" / "libcubiomes.so"


class SearchInputTests(unittest.TestCase):
    def test_seed_input_accepts_signed_and_unsigned_64_bit_values(self):
        self.assertEqual(parse_search_inputs("-1", 1, 300), (UINT64_MASK, 1, 300))
        self.assertEqual(parse_search_inputs(str(UINT64_MASK), 1, 300)[0], UINT64_MASK)

    def test_seed_count_and_radius_are_bounded(self):
        with self.assertRaisesRegex(ValueError, "cantidad"):
            parse_search_inputs("1", MAX_SEED_COUNT + 1, 300)
        with self.assertRaisesRegex(ValueError, "radio"):
            parse_search_inputs("1", 1, 0)

    def test_seed_chunks_wrap_at_unsigned_64_bit_boundary(self):
        self.assertEqual(
            list(iter_seed_chunks(UINT64_MASK - 1, 5, 2)),
            [(UINT64_MASK - 1, 2), (0, 2), (2, 1)],
        )

    def test_structure_options_respect_selected_bedrock_version(self):
        self.assertFalse(structure_available_in_version(12, "1.14.0"))
        self.assertTrue(structure_available_in_version(12, "1.16.0"))
        self.assertFalse(structure_available_in_version(20, "1.16.0"))
        self.assertTrue(structure_available_in_version(20, "1.17.0"))
        self.assertFalse(structure_available_in_version(28, "1.20.0"))
        self.assertTrue(structure_available_in_version(28, "1.21.0"))

    def test_csv_export_keeps_all_results_and_structure_coordinates(self):
        output = StringIO()
        write_results_csv(
            [
                {
                    "seed": 6666,
                    "biome_id": 1,
                    "structures": [
                        {"structure_id": 5, "structure_x": -168, "structure_z": 56},
                        {"structure_id": 11, "structure_x": 40, "structure_z": 8},
                    ],
                }
            ],
            output,
        )
        self.assertEqual(
            output.getvalue().splitlines(),
            [
                "seed,biome,structure,structure_x,structure_z",
                "6666,Plains,Village,-168,56",
                "6666,Plains,Ruined Portal,40,8",
            ],
        )

    def test_pre_cancelled_search_returns_without_starting_native_workers(self):
        stopped = Event()
        stopped.set()
        self.assertEqual(
            search_seeds(
                42,
                20,
                0,
                0,
                200,
                (),
                (),
                64,
                workers=1,
                cancel_event=stopped,
            ),
            [],
        )

    def test_cancelled_search_keeps_results_from_active_batches(self):
        stopped = Event()
        completed_batch = Future()
        completed_batch.set_result([{"seed": 1}])
        active_batch = Future()
        active_batch.set_running_or_notify_cancel()

        class ControlledExecutor:
            def __init__(self, max_workers, mp_context):
                self.submitted = 0

            def submit(self, _function, _payload):
                self.submitted += 1
                return (completed_batch, active_batch)[self.submitted - 1]

            def shutdown(self, wait, cancel_futures):
                active_batch.set_result([{"seed": 2}])

        def stop_after_first_batch(_done, _total):
            stopped.set()

        with (
            patch("src.seed_engine.ProcessPoolExecutor", ControlledExecutor),
            patch(
                "src.seed_engine.wait",
                return_value=({completed_batch}, {active_batch}),
            ),
        ):
            results = search_seeds(
                1,
                20_000,
                0,
                0,
                300,
                (),
                (),
                64,
                workers=1,
                progress=stop_after_first_batch,
                cancel_event=stopped,
            )
        self.assertEqual([result["seed"] for result in results], [1, 2])

    @unittest.skipUnless(NATIVE_LIBRARY.is_file(), "native library has not been built")
    def test_process_pool_filters_real_native_batches(self):
        results = search_seeds(
            6666,
            MAX_BATCH_SIZE + 1,
            0,
            0,
            300,
            tuple(BIOMES.values()),
            (5,),
            64,
            workers=2,
        )
        self.assertTrue(any(result["seed"] == 6666 for result in results))

    @unittest.skipUnless(NATIVE_LIBRARY.is_file(), "native library has not been built")
    def test_native_biome_map_has_world_coordinates_for_2d_viewer(self):
        from src.seed_engine import SeedEngine

        result = SeedEngine().biome_map(6666, -32, 48, 300, resolution=32)
        self.assertEqual(len(result["biomes"]), 32)
        self.assertEqual(len(result["biomes"][0]), 32)
        self.assertGreater(result["step_blocks"], 0)
        self.assertLessEqual(result["origin_x"], -32)
        self.assertGreater(result["origin_z"], 48 - 600)

    @unittest.skipUnless(NATIVE_LIBRARY.is_file(), "native library has not been built")
    def test_native_engine_accepts_legacy_and_modern_versions(self):
        from src.seed_engine import SeedEngine

        engine = SeedEngine()
        legacy = engine.biome_map(
            6666, 0, 0, 300, resolution=16, minecraft_version="1.17.30"
        )
        modern = engine.biome_map(
            6666, 0, 0, 300, resolution=16, minecraft_version="1.21.60"
        )
        self.assertEqual(len(legacy["biomes"]), 16)
        self.assertEqual(len(modern["biomes"]), 16)
        with self.assertRaisesRegex(EngineError, "rechazó"):
            engine.scan(1, 1, 0, 0, 100, (), (), 64, minecraft_version="26.0")

    @unittest.skipUnless(NATIVE_LIBRARY.is_file(), "native library has not been built")
    def test_native_scan_returns_every_selected_structure_for_seed(self):
        from src.seed_engine import SeedEngine

        matches = SeedEngine().scan(
            6666, 1, 0, 0, 4096, (), (5, 11), 64
        )
        self.assertEqual(len(matches), 1)
        self.assertEqual(
            [item["structure_id"] for item in matches[0]["structures"]],
            [5, 11],
        )

    @unittest.skipUnless(NATIVE_LIBRARY.is_file(), "native library has not been built")
    def test_native_engine_accepts_additional_supported_structure_types(self):
        from src.seed_engine import MC_VERSION, SeedEngine

        engine = SeedEngine()
        for structure_id in (12, 14, 15, 16, 17, 19, 20, 30, 31, 32):
            with self.subTest(structure_id=structure_id):
                engine.scan(
                    1, 1, 0, 0, 1, (), (structure_id,), 64,
                    minecraft_version=MC_VERSION,
                )
        with self.assertRaisesRegex(EngineError, "rechazó"):
            engine.scan(1, 1, 0, 0, 1, (), (12,), 64, minecraft_version="1.14.0")


if __name__ == "__main__":
    unittest.main()
