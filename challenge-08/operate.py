"""Play the operator: drive launches through the Mission Control API.

python operate.py launch          start, status, pause, resume, go, rerun
python operate.py terminate       start a second launch and terminate it
python operate.py purge ID [ID]   purge launches once the screenshots are taken
"""

import json
import sys
import time
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8088"
MISSION = json.loads(Path(__file__).with_name("input.json").read_text(encoding="utf-8"))


def call(method: str, path: str, body: dict | None = None, quiet: bool = False) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(API + path, data=data, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        code, payload = response.status, json.load(response)
    if not quiet:
        shown = f" {json.dumps(body)}" if body is not None else ""
        print(f"{method} {path}{shown}\n  -> {code} {json.dumps(payload)}", flush=True)
    return payload


def history(launch: str) -> list[dict]:
    return call("GET", f"/launches/{launch}/history", quiet=True)["events"]


def wait_until(condition, what: str, timeout: float = 150) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > deadline:
            raise TimeoutError(f"gave up waiting for {what}")
        time.sleep(1)


def wait_for_status(launch: str, wanted: str) -> None:
    path = f"/launches/{launch}"
    wait_until(
        lambda: call("GET", path, quiet=True)["runtimeStatus"] == wanted, wanted
    )
    call("GET", path)


def stages_done(launch: str) -> int:
    return sum(
        event["type"] == "CHILD_WORKFLOW_INSTANCE_COMPLETED" for event in history(launch)
    )


def launch() -> None:
    first = call("POST", "/launches", MISSION)["instanceId"]
    wait_until(lambda: stages_done(first) >= 1, "the first hold")
    call("GET", f"/launches/{first}")
    call("POST", f"/launches/{first}/pause")
    wait_for_status(first, "SUSPENDED")
    call("POST", f"/launches/{first}/resume")
    wait_for_status(first, "RUNNING")

    wait_until(lambda: stages_done(first) == len(MISSION["stages"]), "go-no-go")
    call("POST", f"/launches/{first}/go-no-go", {"decision": "go"})
    wait_for_status(first, "COMPLETED")

    # Rerun from the last child workflow created, which is the ignite stage.
    ignite = [
        event["eventId"]
        for event in history(first)
        if event["type"] == "CHILD_WORKFLOW_INSTANCE_CREATED"
    ][-1]
    second = call("POST", f"/launches/{first}/rerun", {"eventId": ignite})["instanceId"]
    wait_for_status(second, "COMPLETED")
    print(f"original {first}\nrerun    {second}")


def terminate() -> None:
    extra = call("POST", "/launches", MISSION)["instanceId"]
    wait_for_status(extra, "RUNNING")
    call("POST", f"/launches/{extra}/terminate")
    wait_for_status(extra, "TERMINATED")


def purge(launches: list[str]) -> None:
    for instance_id in launches:
        call("DELETE", f"/launches/{instance_id}")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["launch"]:
            launch()
        case ["terminate"]:
            terminate()
        case ["purge", *launches] if launches:
            purge(launches)
        case _:
            sys.exit(__doc__)
