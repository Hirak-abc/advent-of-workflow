"""Challenge 03: The Nice List Terminal.

Score a child's conduct. A grey-band score waits for an operator's `verdict`
event, raced against a durable timer.
"""

from datetime import timedelta

import dapr.ext.workflow as wf

VERDICT_EVENT = "verdict"
VERDICT_TIMEOUT = timedelta(seconds=20)
DEFAULT_VERDICT = "nice"
GIFT_BUDGET = {"nice": 100, "naughty": 0}


def score_conduct(ctx: wf.WorkflowActivityContext, record: dict) -> int:
    """Add up the points for the child's deeds."""
    return sum(deed["points"] for deed in record["deeds"])


def band_for(score: int) -> str:
    if score < 40:
        return "naughty"
    if score <= 60:
        return "grey"
    return "nice"


def verdict_workflow(ctx: wf.DaprWorkflowContext, record: dict):
    score = yield ctx.call_activity(score_conduct, input=record)
    band = band_for(score)

    if band == "grey":
        verdict_event = ctx.wait_for_external_event(VERDICT_EVENT)
        timer = ctx.create_timer(VERDICT_TIMEOUT)
        winner = yield wf.when_any([verdict_event, timer])
        if winner == verdict_event:
            verdict = verdict_event.get_result()["verdict"]
            decided_by = "operator"
        else:
            verdict = DEFAULT_VERDICT
            decided_by = "timeout"
    else:
        verdict = band
        decided_by = "score"

    return {
        "childId": record["childId"],
        "child": record["child"],
        "score": score,
        "band": band,
        "verdict": verdict,
        "decidedBy": decided_by,
        "giftBudget": GIFT_BUDGET[verdict],
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(verdict_workflow, name="verdict-workflow")
runtime.register_activity(score_conduct, name="score-conduct")
