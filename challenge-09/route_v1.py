"""Route planning, version 1.

Frozen once shipped: instances in flight replay these exact steps, so never edit
this workflow in place. Ship a change as a new version under its own name.
"""

import dapr.ext.workflow as wf

DISPATCH_EVENT = "dispatch"

LEGS = {"north": 4, "east": 3, "south": 5, "west": 2}


def plan_region(ctx: wf.WorkflowActivityContext, region: str) -> dict:
    """Return the number of legs for one region."""
    return {"region": region, "legs": LEGS[region]}


def route_workflow_v1(ctx: wf.DaprWorkflowContext, route: dict):
    yield ctx.wait_for_external_event(DISPATCH_EVENT)

    regions = []
    for region in route["regions"]:
        regions.append((yield ctx.call_activity(plan_region, input=region)))

    return {
        "routeId": route["routeId"],
        "version": "v1",
        "regions": regions,
        "totalLegs": sum(r["legs"] for r in regions),
    }
