"""Challenge 10: Power Rationing on Deck Four.

A parent workflow runs one child workflow per crate, and each crate fans out one
`assemble` activity per toy. The workflows fan out freely: the limit of three
assemblies at once is in config.yaml, and the Dapr runtime enforces it.
"""

import time
from datetime import timedelta

import dapr.ext.workflow as wf
from dapr.clients import DaprClient

STATE_STORE = "statestore"

CATALOGUE = {
    "TRAIN": 1200,
    "DOLL": 450,
    "KITE": 300,
    "ROBOT": 2100,
    "DRUM": 950,
    "BLOCKS": 600,
    "PUZZLE": 350,
}
FAILS_FIRST_ATTEMPT = {"ROBOT"}

# Long enough for overlapping assemblies to show up in the log.
ASSEMBLY_SECONDS = 0.5

ASSEMBLE_RETRY = wf.RetryPolicy(
    max_number_of_attempts=3,
    first_retry_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    max_retry_interval=timedelta(seconds=5),
)


def record_attempt(workflow_id: str, toy: str) -> int:
    """Add one to the toy's attempt count in the Dapr state store."""
    key = f"{workflow_id}:{toy}:attempts"
    with DaprClient() as client:
        attempts = int(client.get_state(STATE_STORE, key).data or 0) + 1
        client.save_state(STATE_STORE, key, str(attempts))
    return attempts


def log(event: str, ctx: wf.WorkflowActivityContext, toy: str) -> None:
    print(f"{time.time():.3f} {event} {ctx.workflow_id} {toy}", flush=True)


def assemble(ctx: wf.WorkflowActivityContext, toy: str) -> dict:
    """Assemble one toy. ctx.workflow_id is the crate's child workflow."""
    log("begin", ctx, toy)
    try:
        attempts = record_attempt(ctx.workflow_id, toy)
        time.sleep(ASSEMBLY_SECONDS)
        if toy in FAILS_FIRST_ATTEMPT and attempts == 1:
            raise RuntimeError(f"{toy} assembly failed on attempt {attempts}")
        return {"toy": toy, "weightGrams": CATALOGUE[toy]}
    finally:
        log("end", ctx, toy)


def crate_workflow(ctx: wf.DaprWorkflowContext, crate: dict):
    """Child: assemble every toy in one crate, all scheduled at once."""
    tasks = [
        ctx.call_activity(assemble, input=toy, retry_policy=ASSEMBLE_RETRY)
        for toy in crate["toys"]
    ]
    toys = yield wf.when_all(tasks)
    return {
        "crateId": crate["crateId"],
        "itemCount": len(toys),
        "weightGrams": sum(t["weightGrams"] for t in toys),
    }


def batch_workflow(ctx: wf.DaprWorkflowContext, batch: dict):
    """Parent: run every crate, then add up what the crates return."""
    children = [
        ctx.call_child_workflow(crate_workflow, input=crate) for crate in batch["crates"]
    ]
    crates = yield wf.when_all(children)
    return {
        "batchId": batch["batchId"],
        "crates": crates,
        "totalItems": sum(c["itemCount"] for c in crates),
        "totalWeightGrams": sum(c["weightGrams"] for c in crates),
    }


runtime = wf.WorkflowRuntime()
runtime.register_workflow(batch_workflow, name="batch-workflow")
runtime.register_workflow(crate_workflow, name="crate-workflow")
runtime.register_activity(assemble, name="assemble")
