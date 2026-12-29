"""Rule checks. No Dapr needed: python -m unittest"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import tube_workflow


class FakeStateClient:
    """Stands in for DaprClient, with a dict as the state store."""

    store = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_state(self, store_name, key):
        return SimpleNamespace(data=self.store.get(key, b""))

    def save_state(self, store_name, key, value):
        self.store[key] = value.encode()


class TubeRules(unittest.TestCase):
    def setUp(self):
        FakeStateClient.store = {}
        patcher = patch.object(tube_workflow, "DaprClient", FakeStateClient)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_fails_first_then_passes(self):
        ctx = SimpleNamespace(workflow_id="run-1")
        tube = {"tubeId": "T1", "failFirst": 2}
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                tube_workflow.test_tube(ctx, tube)
        self.assertEqual(
            tube_workflow.test_tube(ctx, tube), {"tubeId": "T1", "attempts": 3}
        )

    def test_each_run_counts_from_zero(self):
        tube = {"tubeId": "T2", "failFirst": 0}
        for run in ("run-1", "run-2"):
            result = tube_workflow.test_tube(SimpleNamespace(workflow_id=run), tube)
            self.assertEqual(result["attempts"], 1)

    def test_closed_supplier_is_not_retryable(self):
        with self.assertRaisesRegex(tube_workflow.NonRetryableError, "^supplier closed$"):
            tube_workflow.order_replacement(None, {"tubes": ["T1"], "supplier": "closed"})


if __name__ == "__main__":
    unittest.main()
