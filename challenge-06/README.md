# Challenge 06: Vacuum Tube Failure

A Python Dapr workflow, `tube-bank-workflow`, that fans out one `test-tube` activity per
tube and waits for them all. The code is in [`tube_workflow.py`](tube_workflow.py).

- `test-tube` has a retry policy, so the runtime retries tubes that flicker. Its attempt
  count lives in the Dapr state store `statestore`, keyed by workflow instance and tube.
- `order-replacement` has no retry policy and raises a non-retryable error when the
  supplier is closed. The workflow catches it and records it in the report.

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id vacuum-tubes -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The app prints each instance ID and result, then keeps running so the
[Dev Dashboard](https://github.com/diagridio/dev-dashboard) can show the run.
Press Ctrl+C to stop, or pass `--once` to exit straight away.

## Result

`totalAttempts` 11, `wornCount` 3 (`T1`, `T3`, `T5`), replacement order failed with
`supplier closed`.

## Test the rules

```sh
python -m unittest
```
