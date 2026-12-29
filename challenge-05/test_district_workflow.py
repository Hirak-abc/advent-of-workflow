"""Rule checks. No Dapr needed: python -m unittest"""

import unittest

from district_workflow import allocate_capacity, load_roster, seal_manifest


class DistrictRules(unittest.TestCase):
    def test_sleigh_loads_round_up(self):
        self.assertEqual(
            [allocate_capacity(None, h) for h in (120, 75, 210, 50, 51, 0)],
            [3, 2, 5, 1, 2, 0],
        )

    def test_roster_and_manifest(self):
        self.assertEqual(load_roster(None, {"district": "x", "households": 7}), 7)
        self.assertEqual(seal_manifest(None, "north-ridge"), "MAN-north-ridge")


if __name__ == "__main__":
    unittest.main()
