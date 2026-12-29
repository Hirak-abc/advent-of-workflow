"""Rule checks. No Dapr needed: python -m unittest"""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace

import dapr.ext.workflow as wf

from booking_workflow import booking_workflow

BOOKING = json.loads(Path(__file__).with_name("input.json").read_text())


def run(booking, broken=None):
    """Drive the workflow inline. `broken` names an activity that always fails."""
    calls = []
    ctx = SimpleNamespace(call_activity=lambda fn, *, input, retry_policy: (fn, input))
    workflow = booking_workflow(ctx, booking)
    try:
        activity, data = next(workflow)
        while True:
            calls.append(activity.__name__)
            try:
                if activity.__name__ == broken:
                    raise RuntimeError("broken")
                result = activity(None, data)
            except RuntimeError as error:
                details = SimpleNamespace(
                    errorMessage=str(error),
                    errorType="RuntimeError",
                    stackTrace=SimpleNamespace(value=""),
                )
                activity, data = workflow.throw(wf.TaskFailedError(str(error), details))
            else:
                activity, data = workflow.send(result)
    except StopIteration as stop:
        return calls, stop.value


class BookingRules(unittest.TestCase):
    def test_pilot_failure_releases_in_reverse(self):
        _, output = run(BOOKING)
        self.assertEqual(output["status"], "compensated")
        self.assertEqual(output["failedStep"], "assign-pilot")
        self.assertEqual(output["compensationsRun"], 3)
        self.assertEqual(
            output["compensations"],
            ["release-sleigh-bay", "release-wrapping-line", "release-stock"],
        )

    def test_only_completed_steps_are_released(self):
        calls, output = run(BOOKING, broken="reserve_sleigh_bay")
        self.assertEqual(
            output["compensations"], ["release-wrapping-line", "release-stock"]
        )
        self.assertNotIn("assign_pilot", calls)

    def test_success_releases_nothing(self):
        calls, output = run({**BOOKING, "pilotAvailable": True})
        self.assertEqual(output["status"], "confirmed")
        self.assertEqual(len(calls), 4)


if __name__ == "__main__":
    unittest.main()
