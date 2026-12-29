"""Challenge 06: Vacuum Tube Failure.

Test every tube in parallel. The runtime retries tubes that flicker; the order
to a closed supplier is not retried, and its failure goes in the report.
"""

from datetime import timedelta

import dapr.ext.workflow as wf
from dapr.clients import DaprClient

STATE_STORE = "statestore"

TEST_TUBE_RETRY = wf.RetryPolicy(
    max_number_of_attempts=4,
    first_retry_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    max_retry_interval=timedelta(seconds=5),
)


class NonRetryableError(Exception):
    """A failure not worth retrying. The SDK recognises this type by its name."""


def record_attempt(workflow_id: str, tube_id: str) -> int:
    """Add one to the tube's attempt count in the Dapr state store."""
    key = f"{workflow_id}:{tube_id}:attempts"
    with DaprClient() as client:
        attempts = int(client.get_state(STATE_STORE, key).data or 0) + 1
        client.save_state(STATE_STORE, key, str(attempts))
    return attempts


def test_tube(ctx: wf.WorkflowActivityContext, tube: dict) -> dict:
    """Fail on the tube's first `failFirst` attempts, then pass."""
    attempts = record_attempt(ctx.workflow_id, tube["tubeId"])
    if attempts <= tube["failFirst"]:
        raise RuntimeError(f"tube {tube['tubeId']} flickered on attempt {attempts}")
    return {"tubeId": tube["tubeId"], "attempts": attempts}


def order_replacement(ctx: wf.WorkflowActivityContext, order: dict) -> dict:
    """Order replacements for the worn tubes."""
    if order["supplier"] == "closed":
        raise NonRetryableError("supplier closed")
    return {"status": "ordered", "tubes": order["tubes"]}


def tube_bank_workflow(ctx: wf.DaprWorkflowContext, bank: dict):
    # Schedule every test first, then wait once for the whole bank.
    tests = [
        ctx.call_activity(test_tube, input=tube, retry_policy=TEST_TUBE_RETRY)
        for tube in bank["tubes"]
    ]
    results = yield wf.when_all(tests)
    worn = [r["tubeId"] for r in results if r["attempts"] > 1]

    try:
        # No retry policy: a closed supplier stays closed.
        replacement = yield ctx.call_activity(
            order_replacement, input={"tubes": worn, "supplier": bank["supplier"]}
        )
    except wf.TaskFailedError as error:
        replacement = {
            "status": "failed",
            "tubes": worn,
            "reason": error.details.message,
        }

    return {
        "bankId": bank["bankId"],
        "tubes": results,
        "totalAttempts": sum(r["attempts"] for r in results),
        "wornCount": len(worn),
        "wornTubes": worn,
        "replacementOrder": replacement,
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(tube_bank_workflow, name="tube-bank-workflow")
runtime.register_activity(test_tube, name="test-tube")
runtime.register_activity(order_replacement, name="order-replacement")
