import unittest
from urllib.parse import parse_qs, urlparse

from app import CHUNKBASE_SEED_MAP_URL, build_chunkbase_url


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


if __name__ == "__main__":
    unittest.main()
