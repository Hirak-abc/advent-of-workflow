"""Challenge 09: host the route workflows, and optionally start one route.

python app.py            host only
python app.py --start    also start a route on the current version
"""

import argparse
import json
import time
from pathlib import Path

import dapr.ext.workflow as wf

from route_v1 import plan_region, route_workflow_v1
from route_v2 import check_airspace, region_workflow, route_workflow_v2

INPUT_FILE = Path(__file__).with_name("input.json")

runtime = wf.WorkflowRuntime()
# v1 stays registered so routes already in flight can finish on its steps.
runtime.register_workflow(route_workflow_v1, name="route-workflow-v1")
runtime.register_workflow(route_workflow_v2, name="route-workflow-v2")
runtime.register_workflow(region_workflow, name="region-workflow")
runtime.register_activity(plan_region, name="plan-region")
runtime.register_activity(check_airspace, name="check-airspace")

# New routes start on this version, by its exact name.
CURRENT_WORKFLOW = route_workflow_v2


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", action="store_true", help="start one route")
    args = parser.parse_args()

    runtime.start()
    try:
        if args.start:
            route = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
            instance_id = wf.DaprWorkflowClient().schedule_new_workflow(
                CURRENT_WORKFLOW, input=route
            )
            print(f"Started {instance_id}, waiting for dispatch", flush=True)
        print("Hosting route workflows. Ctrl+C to stop.", flush=True)
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
