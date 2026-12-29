# Challenge 11: The Second Workshop

Two Python Dapr apps. A workflow in one runs activities that live only in the other.

- [`station/`](station/) hosts `shipment-workflow`. It fans out `paint` to the workshop with
  a retry policy, waits for a `shipment-confirmed` event raced against a 2-minute durable
  timer, then calls `quality-check` in the workshop.
- [`southern-workshop/`](southern-workshop/) is the only app that registers `paint` and
  `quality-check`. The paint attempt count lives in the Dapr state store `statestore`.

The workflow schedules both activities by name with `app_id="southern-workshop"`, Dapr
Workflow's cross-app activity call.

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

`station` starts one shipment and prints its instance ID. Confirm it within 2 minutes from
a second terminal (Git Bash, macOS or Linux):

```sh
curl -X POST -H 'Content-Type: application/json' -d '{"carrier": "polar-express"}' \
  http://localhost:3500/v1.0/workflows/dapr/INSTANCE_ID/raiseEvent/shipment-confirmed
```

Use the HTTP API here rather than `dapr workflow raise-event`: CLI 1.19.1 delivers
`--input` as a JSON string, not as an object.

## Result

`paintAttempts` 4 (`KITE` takes two), carrier `polar-express`, quality check passed. All
painted and checked by `southern-workshop`.

## Test the rules

```sh
cd southern-workshop
python -m unittest
```
