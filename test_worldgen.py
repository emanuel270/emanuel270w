import unittest

from worldgen import evaluate_seed, search_batch, terrain_biome, terrain_height


class WorldgenHeuristicTests(unittest.TestCase):
    def test_seed_evaluation_is_deterministic_and_within_radius(self):
        for seed in range(10_000):
            result = evaluate_seed(seed, 300)
            if result is not None:
                self.assertEqual(result, evaluate_seed(seed, 300))
                self.assertLessEqual(result["village_x"] ** 2 + result["village_z"] ** 2, 300 ** 2)
                self.assertIn("estimad", result["biome"])
                break
        else:
            self.fail("Expected at least one synthetic match in test range")

    def test_batch_count_and_terrain_output(self):
        checked, matches = search_batch(100, 25, 300)
        self.assertEqual(checked, 25)
        self.assertTrue(all(100 <= match["seed"] < 125 for match in matches))
        height = terrain_height(1234, 20, -40)
        self.assertTrue(-20 < height < 40)
        self.assertIn(terrain_biome(1234, 20, -40, height), {"water", "desert", "forest", "plains"})


if __name__ == "__main__":
    unittest.main()
