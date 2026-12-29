"""Rule checks. No Dapr needed: python -m unittest"""

import unittest

from monitor_workflow import find_alerts, monitor_workflow, read_telemetry


class FakeContext:
    """Runs activities inline and records the continue-as-new input."""

    next_input = None
    timers = 0

    def call_activity(self, activity, *, input):
        return activity(None, input)

    def create_timer(self, fire_at):
        self.timers += 1

    def continue_as_new(self, new_input):
        self.next_input = new_input


def run_generation(state):
    ctx = FakeContext()
    generation = monitor_workflow(ctx, state)
    result = None
    try:
        while True:
            result = generation.send(result)
    except StopIteration as stop:
        return ctx, stop.value


class MonitorRules(unittest.TestCase):
    def monitor(self, budget):
        state = {"reindeer": "Comet", "cycle": 1, "cycleBudget": budget, "alerts": []}
        while True:
            ctx, output = run_generation(state)
            if ctx.next_input is None:
                return output
            self.assertEqual(ctx.timers, 1)
            state = ctx.next_input

    def test_stops_when_flight_ready(self):
        output = self.monitor(budget=6)
        self.assertEqual(output["status"], "flight-ready")
        self.assertEqual((output["cyclesRun"], output["alertCount"]), (4, 2))

    def test_stops_when_budget_runs_out(self):
        output = self.monitor(budget=2)
        self.assertEqual(output["status"], "budget-exhausted")
        self.assertEqual((output["cyclesRun"], output["alertCount"]), (2, 1))

    def test_flight_ready_wins_over_budget(self):
        self.assertEqual(self.monitor(budget=4)["status"], "flight-ready")

    def test_threshold_value_itself_is_not_an_alert(self):
        self.assertEqual(find_alerts(1, {"heartRate": 85, "harnessTension": 400}), [])


if __name__ == "__main__":
    unittest.main()
