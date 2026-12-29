"""Challenge 11: The Second Workshop, app A (`station`).

The workflow lives here. `paint` and `quality-check` do not: they are registered
only in app B, and the workflow schedules them there by app ID and name.
"""

from datetime import timedelta

import dapr.ext.workflow as wf

WORKSHOP = "southern-workshop"
CONFIRMED_EVENT = "shipment-confirmed"
CONFIRMATION_TIMEOUT = timedelta(minutes=2)

PAINT_RETRY = wf.RetryPolicy(
    max_number_of_attempts=3,
    first_retry_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    max_retry_interval=timedelta(seconds=5),
)


def shipment_workflow(ctx: wf.DaprWorkflowContext, shipment: dict):
    # Fan out to the workshop: schedule every toy first, then wait for them all.
    paint_jobs = [
        ctx.call_activity(
            "paint",
            input={"toy": toy, "colour": shipment["colour"]},
            retry_policy=PAINT_RETRY,
            app_id=WORKSHOP,
        )
        for toy in shipment["toys"]
    ]
    painted = yield wf.when_all(paint_jobs)

    confirmed = ctx.wait_for_external_event(CONFIRMED_EVENT)
    timer = ctx.create_timer(CONFIRMATION_TIMEOUT)
    winner = yield wf.when_any([confirmed, timer])
    carrier = confirmed.get_result()["carrier"] if winner == confirmed else "unconfirmed"

    quality = yield ctx.call_activity(
        "quality-check",
        input={"toys": painted, "colour": shipment["colour"]},
        app_id=WORKSHOP,
    )
    return {
        "shipmentId": shipment["shipmentId"],
        "toys": painted,
        "paintAttempts": sum(toy["attempts"] for toy in painted),
        "carrier": carrier,
        "qualityCheck": quality,
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(shipment_workflow, name="shipment-workflow")
