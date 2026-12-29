"""Challenge 08: Mission Control, the workflow.

Run each launch stage as a child workflow with a durable hold between stages,
then wait for the operator's go-no-go decision before igniting.
"""

from datetime import timedelta

import dapr.ext.workflow as wf

GO_NO_GO_EVENT = "go-no-go"


def stage_workflow(ctx: wf.DaprWorkflowContext, stage: str) -> dict:
    """Child: one launch stage."""
    return {"stage": stage, "status": "complete"}


def launch_workflow(ctx: wf.DaprWorkflowContext, mission: dict):
    """Parent: the whole launch sequence."""
    completed = []
    for index, stage in enumerate(mission["stages"]):
        if index > 0:
            yield ctx.create_timer(timedelta(seconds=mission["holdSeconds"]))
        completed.append((yield ctx.call_child_workflow(stage_workflow, input=stage)))

    message = yield ctx.wait_for_external_event(GO_NO_GO_EVENT)
    if message["decision"] == "go":
        completed.append(
            (yield ctx.call_child_workflow(stage_workflow, input="ignite"))
        )
        status = "launched"
    else:
        status = "scrubbed"

    return {
        "missionId": mission["missionId"],
        "status": status,
        "stages": completed,
        "stagesCompleted": len(completed),
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(launch_workflow, name="launch-workflow")
runtime.register_workflow(stage_workflow, name="stage-workflow")
