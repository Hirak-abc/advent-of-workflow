# Challenge 04: Reindeer Telemetry Array

A Python Dapr monitor, `monitor-workflow`. Each generation runs one cycle: call
`read-telemetry`, check the thresholds, then stop, or wait on a 5-second durable timer
and continue as new with the next cycle number and the alerts so far. The code is in
[`monitor_workflow.py`](monitor_workflow.py).

It stops with `flight-ready`, or with `budget-exhausted` when the cycle budget runs out.

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id reindeer-telemetry -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The app prints each instance ID and result, then keeps running so the
[Dev Dashboard](https://github.com/diagridio/dev-dashboard) can show the run.
Press Ctrl+C to stop, or pass `--once` to exit straight away.

## Result

Status `flight-ready`, `cyclesRun` 4, `alertCount` 2.

## Test the rules

```sh
python -m unittest
```
