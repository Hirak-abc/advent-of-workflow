# Challenge 08: Mission Control

A Python Dapr launch sequence with an HTTP API in front of it.

- [`launch_workflow.py`](launch_workflow.py): `launch-workflow` runs each stage as a child
  `stage-workflow` with a durable timer between stages, waits for the `go-no-go` event,
  then ignites or scrubs.
- [`app.py`](app.py): the API, on `http://127.0.0.1:8088`. It uses only the standard
  library and the Dapr workflow client.
- [`operate.py`](operate.py): plays the operator and drives a launch through the API.

## The API

| Call | What it does |
| -- | -- |
| `POST /launches` | Starts a launch. Returns 202 straight away with the instance ID and status URL |
| `GET /launches/{id}` | Status |
| `GET /launches/{id}/history` | Events, and which ones a rerun can start from |
| `POST /launches/{id}/pause` | Suspend |
| `POST /launches/{id}/resume` | Resume |
| `POST /launches/{id}/terminate` | Terminate |
| `POST /launches/{id}/go-no-go` | Raise the event: `{"decision": "go"}` or `{"decision": "no-go"}` |
| `POST /launches/{id}/rerun` | Rerun a finished launch: `{"eventId": 7}` |
| `DELETE /launches/{id}` | Purge |

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id mission-control -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

Then, in a second terminal in this folder:

```sh
python operate.py launch       # start, status, pause, resume, go, rerun
python operate.py terminate    # start a second launch and terminate it
python operate.py purge ID ID  # purge, once the screenshots are taken
```

## Result

Status `launched`, `stagesCompleted` 4: three stages plus `ignite`. The rerun ends the
same way.

## Test the rules

```sh
python -m unittest
```
