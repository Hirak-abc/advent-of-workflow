"""Challenge 04: Reindeer Telemetry Array.

A monitor that runs one cycle per generation, then either stops or waits on a
durable timer and continues as new, carrying the cycle number and the alerts.
"""

from datetime import timedelta

import dapr.ext.workflow as wf

CHECK_INTERVAL = timedelta(seconds=5)

# A reading above its threshold raises an alert.
THRESHOLDS = {"heartRate": 85, "harnessTension": 400}

TELEMETRY = {
    "Comet": {
        1: {"heartRate": 62, "harnessTension": 310, "flightReady": False},
        2: {"heartRate": 91, "harnessTension": 320, "flightReady": False},
        3: {"heartRate": 70, "harnessTension": 455, "flightReady": False},
        4: {"heartRate": 66, "harnessTension": 300, "flightReady": True},
    }
}


def read_telemetry(ctx: wf.WorkflowActivityContext, request: dict) -> dict:
    """Return the reindeer's reading for one cycle."""
    return TELEMETRY[request["reindeer"]][request["cycle"]]


def find_alerts(cycle: int, reading: dict) -> list[dict]:
    return [
        {"cycle": cycle, "metric": metric, "value": reading[metric]}
        for metric, limit in THRESHOLDS.items()
        if reading[metric] > limit
    ]


def monitor_workflow(ctx: wf.DaprWorkflowContext, monitor: dict):
    cycle = monitor["cycle"]
    reading = yield ctx.call_activity(
        read_telemetry, input={"reindeer": monitor["reindeer"], "cycle": cycle}
    )
    alerts = monitor["alerts"] + find_alerts(cycle, reading)

    if reading["flightReady"]:
        status = "flight-ready"
    elif cycle == monitor["cycleBudget"]:
        status = "budget-exhausted"
    else:
        yield ctx.create_timer(CHECK_INTERVAL)
        ctx.continue_as_new({**monitor, "cycle": cycle + 1, "alerts": alerts})
        return None

    return {
        "reindeer": monitor["reindeer"],
        "status": status,
        "cyclesRun": cycle,
        "alertCount": len(alerts),
        "alerts": alerts,
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(monitor_workflow, name="monitor-workflow")
runtime.register_activity(read_telemetry, name="read-telemetry")
