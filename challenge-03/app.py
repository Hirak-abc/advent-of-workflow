"""Run the workflow twice: once decided by an operator, once by the timer."""

import argparse
import json
import sys
import time
from pathlib import Path

import dapr.ext.workflow as wf

from verdict_workflow import VERDICT_EVENT, runtime, verdict_workflow

INPUT_FILE = Path(__file__).with_name("input.json")


def report(client: wf.DaprWorkflowClient, label: str, instance_id: str) -> bool:
    state = client.wait_for_workflow_completion(instance_id, timeout_in_seconds=90)
    if state is None or state.runtime_status != wf.WorkflowStatus.COMPLETED:
        print(f"{label} did not complete: {state}", file=sys.stderr)
        return False
    output = json.loads(state.to_json()["serialized_output"])
    print(f"{label} ({instance_id})\n{json.dumps(output, indent=2)}", flush=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--once", action="store_true", help="exit as soon as both runs finish"
    )
    args = parser.parse_args()

    record = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

    runtime.start()
    try:
        client = wf.DaprWorkflowClient()
        run_a = client.schedule_new_workflow(verdict_workflow, input=record)
        run_b = client.schedule_new_workflow(verdict_workflow, input=record)

        # Play the operator for run A. Give it a moment to reach the wait first;
        # an early event would be buffered, so this only makes the demo clearer.
        client.wait_for_workflow_start(run_a, timeout_in_seconds=30)
        time.sleep(5)
        client.raise_workflow_event(run_a, VERDICT_EVENT, data={"verdict": "naughty"})

        ok = report(client, "Run A", run_a)
        ok = report(client, "Run B", run_b) and ok
        if not ok:
            return 1

        if not args.once:
            print("Still running so the dashboard can show it. Ctrl+C to stop.", flush=True)
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        runtime.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
