import json
import unittest
from io import BytesIO, StringIO
from threading import Event
from urllib.error import URLError
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from app import (
    CHUNKBASE_SEED_MAP_URL,
    SEEDFINDER_API_URL,
    SeedFinderError,
    build_chunkbase_url,
    build_village_export_rows,
    build_seedfinder_url,
    fetch_bedrock_villages,
    filter_villages_by_radius,
    iter_random_seed_scans,
    parse_map_inputs,
    parse_seedfinder_results,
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


class SeedFinderTests(unittest.TestCase):
    def test_request_rounds_up_blocks_to_chunks_and_selects_bedrock_villages(self):
        parsed = urlparse(build_seedfinder_url(6666, -32, 48, 300))
        self.assertEqual(f"{parsed.scheme}://{parsed.netloc}{parsed.path}", SEEDFINDER_API_URL)
        self.assertEqual(
            parse_qs(parsed.query),
            {
                "seed": ["6666"],
                "x": ["-32"],
                "z": ["48"],
                "radius": ["19"],
                "max": ["100"],
                "types": ["5"],
            },
        )

    def test_fetch_decodes_seedfinder_village_results(self):
        response = BytesIO(json.dumps({
            "results": [{"name": "village", "x": -168, "z": 56, "distance": 10.4}],
        }).encode())
        with patch("app.urlopen", return_value=response) as mocked_urlopen:
            results = fetch_bedrock_villages(6666, 0, 0, 300)
        self.assertEqual(results, [
            {"name": "village", "x": -168, "z": 56, "distance": 10.4},
        ])
        self.assertEqual(mocked_urlopen.call_args.kwargs["timeout"], 20)

    def test_invalid_api_response_raises_visible_error(self):
        with self.assertRaisesRegex(SeedFinderError, "formato inesperado"):
            parse_seedfinder_results({"unexpected": []})
        with self.assertRaisesRegex(SeedFinderError, "ubicación.*inválida"):
            parse_seedfinder_results({
                "results": [{"name": "village", "x": "bad", "z": 4, "distance": 1.0}],
            })

    def test_network_failure_is_reported_as_seedfinder_error(self):
        with patch("app.urlopen", side_effect=URLError("offline")):
            with self.assertRaisesRegex(SeedFinderError, "No se pudo conectar"):
                fetch_bedrock_villages(6666, 0, 0, 300)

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

    def test_auto_search_generates_seed_and_returns_village_without_seed_input(self):
        stop_event = Event()
        calls = []

        def fake_scan(seed, x, z, radius):
            calls.append((seed, x, z, radius))
            stop_event.set()
            return [{"name": "village", "x": 30, "z": 40, "distance": 3.1}]

        search = iter_random_seed_scans(stop_event, scan=fake_scan)
        seed, attempts, villages = next(search)
        self.assertTrue(-(1 << 63) <= seed < (1 << 63))
        self.assertEqual(attempts, 1)
        self.assertEqual(villages[0]["name"], "village")
        self.assertEqual(calls, [(seed, 0, 0, 300)])
        with self.assertRaises(StopIteration):
            next(search)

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
