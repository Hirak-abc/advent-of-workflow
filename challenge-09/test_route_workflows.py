"""Rule checks. No Dapr needed: python -m unittest"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import route_v2
from route_v1 import route_workflow_v1

ROUTE = {"routeId": "R-9", "regions": ["north", "east"]}


class FakeContext:
    """Runs activities and child workflows inline, and logs what was scheduled."""

    workflow_id = "run-1"

    def __init__(self):
        self.log = []

    def wait_for_external_event(self, name):
        self.log.append(name)

    def call_activity(self, activity, *, input, retry_policy=None):
        self.log.append(activity.__name__)
        return activity(self, input)

    def call_child_workflow(self, workflow, *, input):
        self.log.append(workflow.__name__)
        return drive(workflow, self, input)


def drive(workflow, ctx, data):
    steps, result = workflow(ctx, data), None
    try:
        while True:
            result = steps.send(result)
    except StopIteration as stop:
        return stop.value


class RouteRules(unittest.TestCase):
    def test_v1_steps_are_frozen(self):
        ctx = FakeContext()
        output = drive(route_workflow_v1, ctx, ROUTE)
        self.assertEqual((output["version"], output["totalLegs"]), ("v1", 7))
        self.assertEqual(ctx.log, ["dispatch", "plan_region", "plan_region"])

    def test_v2_uses_children_and_checks_airspace(self):
        ctx = FakeContext()
        with patch.object(route_v2, "record_attempt", return_value=2):
            output = drive(route_v2.route_workflow_v2, ctx, ROUTE)
        self.assertEqual((output["version"], output["totalLegs"]), ("v2", 7))
        self.assertEqual(output["airspace"], "clear")
        self.assertEqual(ctx.log.count("region_workflow"), 2)

    def test_airspace_fails_first_then_clears(self):
        with patch.object(route_v2, "record_attempt", side_effect=[1, 2]):
            with self.assertRaises(RuntimeError):
                route_v2.check_airspace(FakeContext(), "R-9")
            self.assertEqual(route_v2.check_airspace(FakeContext(), "R-9"), "clear")


if __name__ == "__main__":
    unittest.main()
