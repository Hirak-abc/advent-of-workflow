"""Challenge 02: Assembly Bay Seven.

Fan out one `manufacture` activity per toy, wait for all of them together,
then build the crate manifest from their results.
"""

import dapr.ext.workflow as wf

# toy code -> (weight in grams, defective)
CATALOGUE = {
    "TRAIN": (1200, False),
    "DOLL": (450, False),
    "KITE": (300, False),
    "ROBOT": (2100, False),
    "DRUM": (950, False),
    "BLOCKS": (600, False),
    "PUZZLE": (350, False),
    "YOYO": (80, True),
}


def manufacture(ctx: wf.WorkflowActivityContext, toy: str) -> dict:
    """Build one toy. A defective toy is a result, not an error."""
    weight, defective = CATALOGUE[toy]
    return {"toy": toy, "weightGrams": weight, "defective": defective}


def build_manifest(crate_id: str, results: list[dict]) -> dict:
    """Combine the activity results, which arrive in input order."""
    built = [r for r in results if not r["defective"]]
    return {
        "crateId": crate_id,
        "toyCount": len(results),
        "builtCount": len(built),
        "defectiveToys": [r["toy"] for r in results if r["defective"]],
        "totalWeightGrams": sum(r["weightGrams"] for r in built),
    }


def crate_workflow(ctx: wf.DaprWorkflowContext, crate: dict):
    # Schedule everything first, then wait once for the whole group.
    tasks = [ctx.call_activity(manufacture, input=toy) for toy in crate["toys"]]
    results = yield wf.when_all(tasks)
    return build_manifest(crate["crateId"], results)


runtime = wf.WorkflowRuntime()
runtime.register_workflow(crate_workflow, name="crate-workflow")
runtime.register_activity(manufacture, name="manufacture")
