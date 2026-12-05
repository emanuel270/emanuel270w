import unittest
import os
import sys

from src.seed_engine import (
    BIOMES,
    MAX_BATCH_SIZE,
    MAX_SEED_COUNT,
    PROJECT_ROOT,
    UINT64_MASK,
    iter_seed_chunks,
    parse_search_inputs,
    search_seeds,
)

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


if __name__ == "__main__":
    unittest.main()
