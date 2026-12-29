"""Rule checks. No Dapr needed: python -m unittest"""

import json
import unittest
from pathlib import Path

from verdict_workflow import band_for, score_conduct


class VerdictRules(unittest.TestCase):
    def test_challenge_input_is_grey(self):
        record = json.loads(Path(__file__).with_name("input.json").read_text())
        score = score_conduct(None, record)
        self.assertEqual((score, band_for(score)), (50, "grey"))

    def test_band_edges(self):
        self.assertEqual(
            [band_for(s) for s in (39, 40, 60, 61)],
            ["naughty", "grey", "grey", "nice"],
        )


if __name__ == "__main__":
    unittest.main()
