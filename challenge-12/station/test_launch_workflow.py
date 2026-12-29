"""Rule checks. No Dapr needed: python -m unittest"""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import launch_workflow as station

LAUNCH = json.loads((Path(__file__).parent.parent / "input.json").read_text())


class FakeContext:
    """Runs local steps inline and stands in for the hangar app."""

    def __init__(self, message):
        self.message = message
        self.remote = []

    def call_activity(self, activity, *, input, retry_policy=None, app_id=None):
        if app_id is not None:
            self.remote.append((activity, app_id))
            return {"fuelKg": 90 * input, "fueledBy": app_id}
        return activity(None, input)

    def call_child_workflow(self, workflow, *, input):
        return drive(workflow, self, input)

    def wait_for_external_event(self, name):
        return SimpleNamespace(get_result=lambda: self.message)

    def create_timer(self, fire_at):
        return "timer"


def drive(workflow, ctx, data):
    steps, result = workflow(ctx, data), None
    try:
        while True:
            result = steps.send(result)
    except StopIteration as stop:
        return stop.value


def launch(message):
    """A message of None means the launch window closes first."""
    ctx = FakeContext(message)
    pick = (lambda tasks: tasks[1]) if message is None else (lambda tasks: tasks[0])
    with (
        patch.object(station.wf, "when_all", lambda tasks: tasks),
        patch.object(station.wf, "when_any", pick),
    ):
        return ctx, drive(station.launch_workflow, ctx, LAUNCH)


class LaunchRules(unittest.TestCase):
    def test_go_launches(self):
        ctx, output = launch({"decision": "go"})
        self.assertEqual(output["status"], "launched")
        self.assertEqual((output["totalSleighLoads"], output["fuelKg"]), (10, 900))
        self.assertEqual([d["sleighLoads"] for d in output["districts"]], [3, 2, 5])
        self.assertEqual(output["districts"][0]["manifestId"], "MAN-north-ridge")
        self.assertEqual(ctx.remote, [("fuel-sleigh", "hangar")])

    def test_no_go_and_closed_window_scrub(self):
        for message in ({"decision": "no-go"}, None):
            self.assertEqual(launch(message)[1]["status"], "scrubbed")


if __name__ == "__main__":
    unittest.main()
