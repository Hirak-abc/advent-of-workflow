# Challenge 07: Sleigh Bay Rollback

A Python Dapr saga, `booking-workflow`, that chains `reserve-stock` →
`reserve-wrapping-line` → `reserve-sleigh-bay` → `assign-pilot`, each with a retry policy.
The code is in [`booking_workflow.py`](booking_workflow.py).

If a step still fails once its retries run out, the workflow releases the completed
reservations in reverse order and finishes with status `compensated`.

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id sleigh-bay -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The app prints each instance ID and result, then keeps running so the
[Dev Dashboard](https://github.com/diagridio/dev-dashboard) can show the run.
Press Ctrl+C to stop, or pass `--once` to exit straight away.

## Result

Status `compensated`, failed step `assign-pilot`, `compensationsRun` 3:
`release-sleigh-bay`, `release-wrapping-line`, `release-stock`.

## Test the rules

```sh
python -m unittest
```
