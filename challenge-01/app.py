"""Run one letter through the workflow and print the gift assignment."""

import argparse
import json
import sys
import time
from pathlib import Path

import dapr.ext.workflow as wf

from letter_workflow import letter_workflow, runtime

INPUT_FILE = Path(__file__).with_name("input.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--once", action="store_true", help="exit as soon as the workflow finishes"
    )
    args = parser.parse_args()

    letter = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

    runtime.start()
    try:
        client = wf.DaprWorkflowClient()
        instance_id = client.schedule_new_workflow(letter_workflow, input=letter)
        print(f"Instance ID: {instance_id}", flush=True)

        state = client.wait_for_workflow_completion(instance_id, timeout_in_seconds=60)
        if state is None or state.runtime_status != wf.WorkflowStatus.COMPLETED:
            print(f"Workflow did not complete: {state}", file=sys.stderr)
            return 1
        output = json.loads(state.to_json()["serialized_output"])
        print(json.dumps(output, indent=2), flush=True)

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
