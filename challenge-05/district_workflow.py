"""Challenge 05: The District Relay.

A parent workflow runs one child workflow per district and combines the plans
they return. Each child chains load-roster -> allocate-capacity -> seal-manifest.
"""

import dapr.ext.workflow as wf

HOUSEHOLDS_PER_SLEIGH_LOAD = 50


def load_roster(ctx: wf.WorkflowActivityContext, district: dict) -> int:
    """Return the district's household count."""
    return district["households"]


def allocate_capacity(ctx: wf.WorkflowActivityContext, households: int) -> int:
    """Return the sleigh loads needed, rounded up."""
    return -(-households // HOUSEHOLDS_PER_SLEIGH_LOAD)


def seal_manifest(ctx: wf.WorkflowActivityContext, district_name: str) -> str:
    """Return the district's manifest ID."""
    return f"MAN-{district_name}"


def district_workflow(ctx: wf.DaprWorkflowContext, district: dict):
    """Child: plan one district."""
    households = yield ctx.call_activity(load_roster, input=district)
    sleigh_loads = yield ctx.call_activity(allocate_capacity, input=households)
    manifest_id = yield ctx.call_activity(seal_manifest, input=district["district"])
    return {
        "district": district["district"],
        "households": households,
        "sleighLoads": sleigh_loads,
        "manifestId": manifest_id,
    }


def station_plan_workflow(ctx: wf.DaprWorkflowContext, plan: dict):
    """Parent: start every district's child, wait for all, add up what they return."""
    children = [
        ctx.call_child_workflow(district_workflow, input=district)
        for district in plan["districts"]
    ]
    districts = yield wf.when_all(children)
    return {
        "planId": plan["planId"],
        "districts": districts,
        "totalHouseholds": sum(d["households"] for d in districts),
        "totalSleighLoads": sum(d["sleighLoads"] for d in districts),
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(station_plan_workflow, name="station-plan-workflow")
runtime.register_workflow(district_workflow, name="district-workflow")
runtime.register_activity(load_roster, name="load-roster")
runtime.register_activity(allocate_capacity, name="allocate-capacity")
runtime.register_activity(seal_manifest, name="seal-manifest")
