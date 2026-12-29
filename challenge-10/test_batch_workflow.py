"""Rule checks. No Dapr needed: python -m unittest"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import batch_workflow


class AssembleRules(unittest.TestCase):
    def setUp(self):
        counts = {}

        def record(workflow_id, toy):
            counts[workflow_id, toy] = counts.get((workflow_id, toy), 0) + 1
            return counts[workflow_id, toy]

        for name, value in (
            ("record_attempt", record),
            ("ASSEMBLY_SECONDS", 0),
            ("log", lambda *args: None),
        ):
            patcher = patch.object(batch_workflow, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_robot_fails_once_in_each_crate(self):
        for crate in ("crate-1", "crate-3"):
            ctx = SimpleNamespace(workflow_id=crate)
            with self.assertRaises(RuntimeError):
                batch_workflow.assemble(ctx, "ROBOT")
            self.assertEqual(
                batch_workflow.assemble(ctx, "ROBOT"),
                {"toy": "ROBOT", "weightGrams": 2100},
            )

    def test_other_toys_pass_first_time(self):
        ctx = SimpleNamespace(workflow_id="crate-1")
        self.assertEqual(batch_workflow.assemble(ctx, "KITE")["weightGrams"], 300)


if __name__ == "__main__":
    unittest.main()
