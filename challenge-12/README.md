# Challenge 12: Christmas Eve Launch

Two Python Dapr apps, `station` and `hangar`, and one launch driven through Dapr's workflow
management API.

[`station/launch_workflow.py`](station/launch_workflow.py) composes five patterns:

| Pattern | Where |
| -- | -- |
| Fan-out / fan-in | `launch-workflow` starts every district at once and waits for them all |
| Child workflows | One `district-workflow` per district |
| Task chaining | `allocate-capacity` → `seal-manifest` inside each child |
| Retry policy | On the cross-app `fuel-sleigh` call |
| External event with a durable timer | `go-no-go`, raced against a 30-minute launch window |

`fuel-sleigh` is registered only in [`hangar/`](hangar/). The workflow schedules it by name
with `app_id="hangar"`, Dapr Workflow's cross-app activity call.

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run -f .
```

On macOS or Linux, activate with `source .venv/bin/activate`. [`dapr.yaml`](dapr.yaml)
starts both apps, with `station` on Dapr HTTP port 3500.

The apps only host the workflow. Drive a launch from a second terminal in this folder (Git
Bash, macOS or Linux). Use a new ID for every run.

```sh
API=http://localhost:3500/v1.0/workflows/dapr
ID=xmas-eve-26-1

curl -X POST -H 'Content-Type: application/json' -d @input.json \
  "$API/launch-workflow/start?instanceID=$ID"          # start
curl $API/$ID                                          # status
curl -X POST $API/$ID/pause                            # pause during the hold
curl -X POST $API/$ID/resume                           # resume
curl -X POST -H 'Content-Type: application/json' -d '{"decision": "go"}' \
  $API/$ID/raiseEvent/go-no-go                         # decide
curl $API/$ID                                          # COMPLETED, launched
```

## Result

Status `launched`, `totalSleighLoads` 10, `fuelKg` 900, fuelled by `hangar`.

## Test the rules

```sh
cd station
python -m unittest
```
