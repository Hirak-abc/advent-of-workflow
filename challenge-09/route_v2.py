"""Route planning, version 2: a child workflow per region, then an airspace check."""

from datetime import timedelta

import dapr.ext.workflow as wf
from dapr.clients import DaprClient

from route_v1 import DISPATCH_EVENT, plan_region

STATE_STORE = "statestore"

AIRSPACE_RETRY = wf.RetryPolicy(
    max_number_of_attempts=3,
    first_retry_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    max_retry_interval=timedelta(seconds=5),
)


def record_attempt(workflow_id: str) -> int:
    """Add one to the run's airspace attempt count in the Dapr state store."""
    key = f"{workflow_id}:check-airspace:attempts"
    with DaprClient() as client:
        attempts = int(client.get_state(STATE_STORE, key).data or 0) + 1
        client.save_state(STATE_STORE, key, str(attempts))
    return attempts


def check_airspace(ctx: wf.WorkflowActivityContext, route_id: str) -> str:
    """Fail on the first attempt, then report the airspace clear."""
    if record_attempt(ctx.workflow_id) == 1:
        raise RuntimeError(f"no airspace response for {route_id}")
    return "clear"


def region_workflow(ctx: wf.DaprWorkflowContext, region: str):
    """Child: plan one region."""
    return (yield ctx.call_activity(plan_region, input=region))


def route_workflow_v2(ctx: wf.DaprWorkflowContext, route: dict):
    yield ctx.wait_for_external_event(DISPATCH_EVENT)

    regions = []
    for region in route["regions"]:
        regions.append((yield ctx.call_child_workflow(region_workflow, input=region)))

    airspace = yield ctx.call_activity(
        check_airspace, input=route["routeId"], retry_policy=AIRSPACE_RETRY
    )
    return {
        "routeId": route["routeId"],
        "version": "v2",
        "regions": regions,
        "airspace": airspace,
        "totalLegs": sum(r["legs"] for r in regions),
    }
