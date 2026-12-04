import unittest
from io import StringIO
from threading import Event
from urllib.parse import parse_qs, urlparse

from app import (
    CHUNKBASE_SEED_MAP_URL,
    UINT64_MASK,
    build_chunkbase_url,
    build_village_export_rows,
    filter_villages_by_radius,
    iter_native_seed_scans,
    parse_map_inputs,
    write_villages_csv,
)


class ChunkbaseLinkTests(unittest.TestCase):
    def test_seed_link_targets_bedrock_overworld_and_candidate_coordinates(self):
        url = build_chunkbase_url(-123456789, 240, -80)
        parsed = urlparse(url)
        self.assertEqual(f"{parsed.scheme}://{parsed.netloc}{parsed.path}", CHUNKBASE_SEED_MAP_URL)
        self.assertEqual(
            parse_qs(parsed.fragment),
            {
                "seed": ["-123456789"],
                "platform": ["bedrock"],
                "dimension": ["Overworld"],
                "x": ["240"],
                "z": ["-80"],
            },
        )

    def test_map_link_uses_bedrock_defaults_when_coordinates_are_omitted(self):
        parsed = urlparse(build_chunkbase_url(12345))
        self.assertEqual(
            parse_qs(parsed.fragment),
            {
                "seed": ["12345"],
                "platform": ["bedrock"],
                "dimension": ["Overworld"],
                "x": ["0"],
                "z": ["0"],
            },
        )

    def test_input_validation_rejects_non_integer_and_out_of_range_seed(self):
        with self.assertRaisesRegex(ValueError, "números enteros"):
            parse_map_inputs("abc", "0", "0")
        with self.assertRaisesRegex(ValueError, "2\\^63"):
            parse_map_inputs(str(1 << 63), "0", "0")
        with self.assertRaisesRegex(ValueError, "coordenadas"):
            parse_map_inputs("12", str(1 << 31), "0")

    def test_valid_inputs_preserve_signed_coordinates(self):
        self.assertEqual(parse_map_inputs("-12", "-80", "240"), (-12, -80, 240))


class NativeSearchTests(unittest.TestCase):
    def test_radius_filter_excludes_outside_locations_and_sorts_nearest_first(self):
        villages = [
            {"name": "village", "x": 180, "z": 0, "distance": 11.2},
            {"name": "village", "x": 400, "z": 0, "distance": 25.0},
            {"name": "village", "x": 60, "z": 0, "distance": 3.8},
            {"name": "village", "x": 30, "z": 40, "distance": 3.1},
        ]
        self.assertEqual(
            [village["x"] for village in filter_villages_by_radius(villages, 0, 0, 100)],
            [30, 60],
        )

    def test_auto_search_scans_batches_without_seed_input(self):
        stop_event = Event()
        calls = []

        def fake_scan(first_seed, count):
            calls.append((first_seed, count))
            stop_event.set()
            return [{
                "seed": first_seed,
                "village_x": 30,
                "village_z": 40,
                "reference_x": 0,
                "reference_z": 0,
            }]

        search = iter_native_seed_scans(
            stop_event, scan_batch=fake_scan, first_seed=1234, batch_size=8,
        )
        attempts, matches = next(search)
        self.assertEqual(attempts, 8)
        self.assertEqual(matches[0]["seed"], 1234)
        self.assertEqual(calls, [(1234, 8)])
        with self.assertRaises(StopIteration):
            next(search)

    def test_auto_search_cursor_wraps_as_unsigned_64_bit_seed(self):
        stop_event = Event()
        calls = []

        def fake_scan(first_seed, count):
            calls.append((first_seed, count))
            if len(calls) == 2:
                stop_event.set()
            return []

        search = iter_native_seed_scans(
            stop_event, scan_batch=fake_scan, first_seed=UINT64_MASK - 1, batch_size=2,
        )
        self.assertEqual(next(search), (2, []))
        self.assertEqual(next(search), (4, []))
        self.assertEqual(calls, [(UINT64_MASK - 1, 2), (0, 2)])

    def test_csv_export_includes_seed_coordinates_and_distance_for_auto_matches(self):
        output = StringIO()
        rows = build_village_export_rows(
            seed=1234,
            center_x=0,
            center_z=0,
            radius_blocks=300,
            villages=[{"name": "village", "x": 30, "z": 40, "distance": 3.1}],
        )
        write_villages_csv(output, rows)
        self.assertEqual(
            output.getvalue().splitlines(),
            [
                "seed,reference_x,reference_z,radius_blocks,structure,x,z,distance_blocks",
                "1234,0,0,300,village,30,40,50.0",
            ],
        )


if __name__ == "__main__":
    unittest.main()
