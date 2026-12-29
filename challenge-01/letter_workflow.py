"""Challenge 01: The Pneumatic Letter Tube.

One Dapr workflow that chains three activities:
extract-wishes -> check-nice-list -> assign-gift
"""

import dapr.ext.workflow as wf

# Catalogue order matters: wishes are reported in this order.
CATALOGUE = {
    "bicycle": "BIK",
    "chemistry set": "CHM",
    "kite": "KIT",
    "puppy": "PUP",
}

NICE_LIST = {"Ada": 92, "Bo": 50, "Cy": 31}

GIFT_THRESHOLD = 70


def extract_wishes(ctx: wf.WorkflowActivityContext, letter: dict) -> dict:
    """Find the catalogue codes mentioned in the letter text."""
    text = letter["text"].lower()
    wishes = [code for keyword, code in CATALOGUE.items() if keyword in text]
    return {
        "letterId": letter["letterId"],
        "child": letter["child"],
        "wishes": wishes,
    }


def check_nice_list(ctx: wf.WorkflowActivityContext, extracted: dict) -> dict:
    """Add the child's nice-list score to the extracted wishes."""
    return {**extracted, "niceScore": NICE_LIST[extracted["child"]]}


def assign_gift(ctx: wf.WorkflowActivityContext, checked: dict) -> dict:
    """Choose a gift code from the wishes and score handed over."""
    digits = "".join(c for c in checked["letterId"] if c.isdigit())
    if checked["niceScore"] < GIFT_THRESHOLD:
        gift_code = f"COAL-{digits}"
    elif checked["wishes"]:
        gift_code = f"GIFT-{checked['wishes'][0]}-{digits}"
    else:
        # The challenge defines no gift for a nice child with no known wishes.
        raise ValueError(f"no catalogue wishes in letter {checked['letterId']}")
    return {
        "child": checked["child"],
        "wishes": checked["wishes"],
        "niceScore": checked["niceScore"],
        "giftCode": gift_code,
    }


def letter_workflow(ctx: wf.DaprWorkflowContext, letter: dict):
    extracted = yield ctx.call_activity(extract_wishes, input=letter)
    checked = yield ctx.call_activity(check_nice_list, input=extracted)
    assignment = yield ctx.call_activity(assign_gift, input=checked)
    return assignment


runtime = wf.WorkflowRuntime()
runtime.register_workflow(letter_workflow, name="letter-workflow")
runtime.register_activity(extract_wishes, name="extract-wishes")
runtime.register_activity(check_nice_list, name="check-nice-list")
runtime.register_activity(assign_gift, name="assign-gift")
