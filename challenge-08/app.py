"""Challenge 08: Mission Control, the HTTP API in front of the workflow.

POST   /launches                  start a launch, returns 202 straight away
GET    /launches/{id}             status
GET    /launches/{id}/history     events, and which ones a rerun can start from
POST   /launches/{id}/pause       suspend
POST   /launches/{id}/resume      resume
POST   /launches/{id}/terminate   terminate
POST   /launches/{id}/go-no-go    raise the event: {"decision": "go" | "no-go"}
POST   /launches/{id}/rerun       rerun a finished launch: {"eventId": 7}
DELETE /launches/{id}             purge
"""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import dapr.ext.workflow as wf
import grpc

from launch_workflow import GO_NO_GO_EVENT, launch_workflow, runtime

HOST, PORT = "127.0.0.1", 8088
LAUNCH_PATH = re.compile(r"^/launches/([\w-]+)(?:/([a-z-]+))?$")
HTTP_STATUS = {
    grpc.StatusCode.NOT_FOUND: 404,
    grpc.StatusCode.INVALID_ARGUMENT: 400,
    grpc.StatusCode.ALREADY_EXISTS: 409,
}

client = wf.DaprWorkflowClient()


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def status_url(instance_id: str) -> str:
    return f"http://{HOST}:{PORT}/launches/{instance_id}"


def accepted(instance_id: str) -> tuple[int, dict]:
    return 202, {"instanceId": instance_id, "statusUrl": status_url(instance_id)}


def get_launch(instance_id: str) -> wf.WorkflowState:
    state = client.get_workflow_state(instance_id)
    if state is None:
        raise ApiError(404, f"no launch {instance_id}")
    return state


def start(mission: dict) -> tuple[int, dict]:
    # Only schedules the workflow. The caller follows progress at statusUrl.
    return accepted(client.schedule_new_workflow(launch_workflow, input=mission))


def status(instance_id: str, body: dict) -> tuple[int, dict]:
    state = get_launch(instance_id)
    output = state.to_json()["serialized_output"]
    return 200, {
        "instanceId": instance_id,
        "runtimeStatus": state.runtime_status.name,
        "output": json.loads(output) if output else None,
    }


def history(instance_id: str, body: dict) -> tuple[int, dict]:
    events = client.get_workflow_history(instance_id)
    return 200, {
        "events": [
            {
                "eventId": event.event_id,
                "type": event.event_type.name,
                "name": event.name,
                "rerunnable": event.is_rerunnable,
            }
            for event in events
        ]
    }


def pause(instance_id: str, body: dict) -> tuple[int, dict]:
    client.pause_workflow(instance_id)
    return accepted(instance_id)


def resume(instance_id: str, body: dict) -> tuple[int, dict]:
    client.resume_workflow(instance_id)
    return accepted(instance_id)


def terminate(instance_id: str, body: dict) -> tuple[int, dict]:
    client.terminate_workflow(instance_id)
    return accepted(instance_id)


def go_no_go(instance_id: str, body: dict) -> tuple[int, dict]:
    if body.get("decision") not in ("go", "no-go"):
        raise ApiError(400, 'decision must be "go" or "no-go"')
    client.raise_workflow_event(
        instance_id, GO_NO_GO_EVENT, data={"decision": body["decision"]}
    )
    return accepted(instance_id)


def rerun(instance_id: str, body: dict) -> tuple[int, dict]:
    if type(body.get("eventId")) is not int:
        raise ApiError(400, "eventId must be an event ID from the history")
    return accepted(client.rerun_workflow_from_event(instance_id, body["eventId"]))


def purge(instance_id: str, body: dict) -> tuple[int, dict]:
    client.purge_workflow(instance_id)
    return 200, {"instanceId": instance_id, "purged": True}


ROUTES = {
    ("GET", None): status,
    ("GET", "history"): history,
    ("POST", "pause"): pause,
    ("POST", "resume"): resume,
    ("POST", "terminate"): terminate,
    ("POST", "go-no-go"): go_no_go,
    ("POST", "rerun"): rerun,
    ("DELETE", None): purge,
}


class Api(BaseHTTPRequestHandler):
    def read_body(self) -> dict:
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            raise ApiError(400, "body is not valid JSON") from None
        if not isinstance(body, dict):
            raise ApiError(400, "body must be a JSON object")
        return body

    def dispatch(self) -> tuple[int, dict]:
        body = self.read_body()
        if (self.command, self.path) == ("POST", "/launches"):
            return start(body)
        match = LAUNCH_PATH.match(self.path)
        handler = ROUTES.get((self.command, match[2])) if match else None
        if handler is None:
            raise ApiError(404, "no such endpoint")
        if handler is not status:
            get_launch(match[1])  # 404 for an unknown launch
        return handler(match[1], body)

    def handle_request(self) -> None:
        try:
            code, payload = self.dispatch()
        except ApiError as error:
            code, payload = error.status, {"error": str(error)}
        except grpc.RpcError as error:
            code = HTTP_STATUS.get(error.code(), 502)
            payload = {"error": error.details()}
        data = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        if code == 202:
            self.send_header("Location", payload["statusUrl"])
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_DELETE = handle_request


def main() -> None:
    runtime.start()
    server = ThreadingHTTPServer((HOST, PORT), Api)
    print(f"Mission Control API on http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        runtime.shutdown()


if __name__ == "__main__":
    main()
