"""Challenge 12: Christmas Eve Launch, app B (`hangar`).

The only place `fuel-sleigh` is registered.
"""

import os

import dapr.ext.workflow as wf

FUEL_KG_PER_SLEIGH_LOAD = 90


def fuel_sleigh(ctx: wf.WorkflowActivityContext, sleigh_loads: int) -> dict:
    """Work out the fuel for the whole launch. `dapr run` sets APP_ID."""
    return {
        "fuelKg": FUEL_KG_PER_SLEIGH_LOAD * sleigh_loads,
        "fueledBy": os.environ["APP_ID"],
    }


runtime = wf.WorkflowRuntime()
runtime.register_activity(fuel_sleigh, name="fuel-sleigh")
