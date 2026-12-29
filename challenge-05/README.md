# Challenge 05: The District Relay

A Python Dapr parent workflow, `station-plan-workflow`, that starts one child
`district-workflow` per district and waits for them all. Each child chains
`load-roster` → `allocate-capacity` → `seal-manifest`. The parent adds up what the
children return. The code is in [`district_workflow.py`](district_workflow.py).

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id district-relay -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The app prints each instance ID and result, then keeps running so the
[Dev Dashboard](https://github.com/diagridio/dev-dashboard) can show the run.
Press Ctrl+C to stop, or pass `--once` to exit straight away.

## Result

405 households across three districts, `totalSleighLoads` 10.

## Test the rules

```sh
python -m unittest
```
