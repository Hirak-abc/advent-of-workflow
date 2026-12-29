"""Challenge 12: Christmas Eve Launch, app A (`station`).

launch-workflow composes five patterns:
- fan-out / fan-in over the districts
- a child workflow per district
- task chaining inside each child
- a retry policy on the cross-app call to `fuel-sleigh` in `hangar`
- an external event, `go-no-go`, raced against a durable timer
"""

from datetime import timedelta

import dapr.ext.workflow as wf

HANGAR = "hangar"
GO_NO_GO_EVENT = "go-no-go"
LAUNCH_WINDOW = timedelta(minutes=30)
HOUSEHOLDS_PER_SLEIGH_LOAD = 50

FUEL_RETRY = wf.RetryPolicy(
    max_number_of_attempts=3,
    first_retry_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    max_retry_interval=timedelta(seconds=5),
)


def allocate_capacity(ctx: wf.WorkflowActivityContext, district: dict) -> dict:
    """Work out the district's sleigh loads, rounded up."""
    loads = -(-district["households"] // HOUSEHOLDS_PER_SLEIGH_LOAD)
    return {"district": district["district"], "sleighLoads": loads}


def seal_manifest(ctx: wf.WorkflowActivityContext, allocation: dict) -> dict:
    """Add the manifest ID to the district's allocation."""
    return {**allocation, "manifestId": f"MAN-{allocation['district']}"}


def district_workflow(ctx: wf.DaprWorkflowContext, district: dict):
    """Child: plan one district."""
    allocation = yield ctx.call_activity(allocate_capacity, input=district)
    return (yield ctx.call_activity(seal_manifest, input=allocation))


def launch_workflow(ctx: wf.DaprWorkflowContext, launch: dict):
    """Parent: plan, fuel, hold for the decision, launch."""
    plans = [
        ctx.call_child_workflow(district_workflow, input=district)
        for district in launch["districts"]
    ]
    districts = yield wf.when_all(plans)
    total_loads = sum(d["sleighLoads"] for d in districts)

    # Cross-app call: fuel-sleigh is registered only in the hangar app.
    fuel = yield ctx.call_activity(
        "fuel-sleigh", input=total_loads, retry_policy=FUEL_RETRY, app_id=HANGAR
    )

    decision = ctx.wait_for_external_event(GO_NO_GO_EVENT)
    window_closes = ctx.create_timer(LAUNCH_WINDOW)
    winner = yield wf.when_any([decision, window_closes])
    go = winner == decision and decision.get_result()["decision"] == "go"

    return {
        "launchId": launch["launchId"],
        "status": "launched" if go else "scrubbed",
        "districts": districts,
        "totalSleighLoads": total_loads,
        **fuel,
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(launch_workflow, name="launch-workflow")
runtime.register_workflow(district_workflow, name="district-workflow")
runtime.register_activity(allocate_capacity, name="allocate-capacity")
runtime.register_activity(seal_manifest, name="seal-manifest")
