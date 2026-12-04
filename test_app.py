import unittest
from urllib.parse import parse_qs, urlparse

from app import CHUNKBASE_SEED_MAP_URL, build_chunkbase_url, parse_map_inputs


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


if __name__ == "__main__":
    unittest.main()
