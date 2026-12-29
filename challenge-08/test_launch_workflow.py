"""Rule checks. No Dapr needed: python -m unittest"""

import json
import unittest
from pathlib import Path

from launch_workflow import launch_workflow

MISSION = json.loads(Path(__file__).with_name("input.json").read_text())


class FakeContext:
    def __init__(self, decision):
        self.decision = decision
        self.log = []

    def create_timer(self, fire_at):
        self.log.append(f"hold {fire_at.seconds}")

    def call_child_workflow(self, workflow, *, input):
        self.log.append(input)
        return workflow(None, input)

    def wait_for_external_event(self, name):
        self.log.append(name)
        return {"decision": self.decision}


def run(decision):
    ctx = FakeContext(decision)
    workflow = launch_workflow(ctx, MISSION)
    result = None
    try:
        while True:
            result = workflow.send(result)
    except StopIteration as stop:
        return ctx.log, stop.value


class LaunchRules(unittest.TestCase):
    def test_go_ignites(self):
        log, output = run("go")
        self.assertEqual((output["status"], output["stagesCompleted"]), ("launched", 4))
        self.assertEqual(
            log,
            ["fuel", "hold 30", "align-gyros", "hold 30", "warm-engines", "go-no-go", "ignite"],
        )

    def test_no_go_scrubs_without_igniting(self):
        log, output = run("no-go")
        self.assertEqual((output["status"], output["stagesCompleted"]), ("scrubbed", 3))
        self.assertNotIn("ignite", log)


if __name__ == "__main__":
    unittest.main()
