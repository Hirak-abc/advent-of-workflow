"""Challenge 11: The Second Workshop, app B (`southern-workshop`).

The only place `paint` and `quality-check` are registered.
"""

import os

import dapr.ext.workflow as wf
from dapr.clients import DaprClient

STATE_STORE = "statestore"
FAILS_FIRST_ATTEMPT = {"KITE"}


def this_app_id() -> str:
    """The ID of the app this code runs in. `dapr run` sets APP_ID."""
    return os.environ["APP_ID"]


def record_attempt(workflow_id: str, toy: str) -> int:
    """Add one to the toy's paint attempt count in the Dapr state store."""
    key = f"{workflow_id}:{toy}:paint-attempts"
    with DaprClient() as client:
        attempts = int(client.get_state(STATE_STORE, key).data or 0) + 1
        client.save_state(STATE_STORE, key, str(attempts))
    return attempts


def paint(ctx: wf.WorkflowActivityContext, job: dict) -> dict:
    """Paint one toy. The kite needs a second attempt."""
    attempts = record_attempt(ctx.workflow_id, job["toy"])
    if job["toy"] in FAILS_FIRST_ATTEMPT and attempts == 1:
        raise RuntimeError(f"paint ran on {job['toy']}, attempt {attempts}")
    return {
        "toy": job["toy"],
        "colour": job["colour"],
        "paintedBy": this_app_id(),
        "attempts": attempts,
    }


def quality_check(ctx: wf.WorkflowActivityContext, batch: dict) -> dict:
    """Pass when every toy has the requested colour."""
    return {
        "passed": all(toy["colour"] == batch["colour"] for toy in batch["toys"]),
        "checkedBy": this_app_id(),
    }


runtime = wf.WorkflowRuntime()
runtime.register_activity(paint, name="paint")
runtime.register_activity(quality_check, name="quality-check")
