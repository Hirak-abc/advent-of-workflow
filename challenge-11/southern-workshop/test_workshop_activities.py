"""Rule checks. No Dapr needed: python -m unittest"""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import workshop_activities as workshop

CTX = SimpleNamespace(workflow_id="run-1")


@patch.dict(os.environ, {"APP_ID": "southern-workshop"})
class WorkshopRules(unittest.TestCase):
    def test_kite_fails_once_then_passes(self):
        job = {"toy": "KITE", "colour": "red"}
        with patch.object(workshop, "record_attempt", side_effect=[1, 2]):
            with self.assertRaises(RuntimeError):
                workshop.paint(CTX, job)
            painted = workshop.paint(CTX, job)
        self.assertEqual(painted["attempts"], 2)
        self.assertEqual(painted["paintedBy"], "southern-workshop")

    def test_quality_check_needs_the_right_colour(self):
        toys = [{"toy": "DOLL", "colour": "red"}]
        for colour, passed in (("red", True), ("blue", False)):
            result = workshop.quality_check(CTX, {"toys": toys, "colour": colour})
            self.assertEqual(
                result, {"passed": passed, "checkedBy": "southern-workshop"}
            )


if __name__ == "__main__":
    unittest.main()
