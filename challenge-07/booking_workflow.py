"""Challenge 07: Sleigh Bay Rollback.

Chain four reservations, each with a retry policy. If one still fails once its
retries run out, release the completed ones in reverse order.
"""

from datetime import timedelta

import dapr.ext.workflow as wf

BOOKING_RETRY = wf.RetryPolicy(
    max_number_of_attempts=3,
    first_retry_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    max_retry_interval=timedelta(seconds=5),
)


def reserve_stock(ctx: wf.WorkflowActivityContext, booking: dict) -> dict:
    return {"toy": booking["toy"], "quantity": booking["quantity"]}


def reserve_wrapping_line(ctx: wf.WorkflowActivityContext, booking: dict) -> dict:
    return {"wrappingLine": booking["wrappingLine"]}


def reserve_sleigh_bay(ctx: wf.WorkflowActivityContext, booking: dict) -> dict:
    return {"sleighBay": booking["sleighBay"]}


def assign_pilot(ctx: wf.WorkflowActivityContext, booking: dict) -> dict:
    if not booking["pilotAvailable"]:
        raise RuntimeError(f"pilot {booking['pilot']} is not available")
    return {"pilot": booking["pilot"]}


def release_stock(ctx: wf.WorkflowActivityContext, reservation: dict) -> str:
    return f"released {reservation['quantity']} x {reservation['toy']}"


def release_wrapping_line(ctx: wf.WorkflowActivityContext, reservation: dict) -> str:
    return f"released {reservation['wrappingLine']}"


def release_sleigh_bay(ctx: wf.WorkflowActivityContext, reservation: dict) -> str:
    return f"released {reservation['sleighBay']}"


# (step name, reservation, compensation name, compensation), in booking order.
# The pilot is the last step, so nothing after it can fail and need it released.
STEPS = [
    ("reserve-stock", reserve_stock, "release-stock", release_stock),
    (
        "reserve-wrapping-line",
        reserve_wrapping_line,
        "release-wrapping-line",
        release_wrapping_line,
    ),
    ("reserve-sleigh-bay", reserve_sleigh_bay, "release-sleigh-bay", release_sleigh_bay),
    ("assign-pilot", assign_pilot, None, None),
]


def booking_workflow(ctx: wf.DaprWorkflowContext, booking: dict):
    completed = []  # step names, in order of completion
    undo = []  # (name, activity, reservation) for each completed step
    result = {"bookingId": booking["bookingId"]}

    for step, reserve, release_name, release in STEPS:
        try:
            reservation = yield ctx.call_activity(
                reserve, input=booking, retry_policy=BOOKING_RETRY
            )
        except wf.TaskFailedError as error:
            # Raised only once the runtime has used up the retries.
            result.update(failedStep=step, reason=error.details.message)
            break
        completed.append(step)
        undo.append((release_name, release, reservation))
    else:
        return {**result, "status": "confirmed", "completedSteps": completed}

    compensations = []
    for release_name, release, reservation in reversed(undo):
        yield ctx.call_activity(release, input=reservation, retry_policy=BOOKING_RETRY)
        compensations.append(release_name)

    return {
        **result,
        "status": "compensated",
        "completedSteps": completed,
        "compensations": compensations,
        "compensationsRun": len(compensations),
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(booking_workflow, name="booking-workflow")
runtime.register_activity(reserve_stock, name="reserve-stock")
runtime.register_activity(reserve_wrapping_line, name="reserve-wrapping-line")
runtime.register_activity(reserve_sleigh_bay, name="reserve-sleigh-bay")
runtime.register_activity(assign_pilot, name="assign-pilot")
runtime.register_activity(release_stock, name="release-stock")
runtime.register_activity(release_wrapping_line, name="release-wrapping-line")
runtime.register_activity(release_sleigh_bay, name="release-sleigh-bay")
