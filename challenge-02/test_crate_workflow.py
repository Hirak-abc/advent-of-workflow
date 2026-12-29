"""Rule checks. No Dapr needed: python -m unittest"""

import unittest

from crate_workflow import build_manifest, manufacture


class CrateRules(unittest.TestCase):
    def test_challenge_input(self):
        toys = ["TRAIN", "DOLL", "KITE", "ROBOT", "YOYO", "DRUM"]
        self.assertEqual(
            build_manifest("CR-7", [manufacture(None, toy) for toy in toys]),
            {
                "crateId": "CR-7",
                "toyCount": 6,
                "builtCount": 5,
                "defectiveToys": ["YOYO"],
                "totalWeightGrams": 5000,
            },
        )

    def test_defective_toy_is_a_result(self):
        self.assertTrue(manufacture(None, "YOYO")["defective"])


if __name__ == "__main__":
    unittest.main()
