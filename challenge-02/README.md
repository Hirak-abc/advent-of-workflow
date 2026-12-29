# Challenge 02: Assembly Bay Seven

A Python Dapr workflow, `crate-workflow`, that fans out one `manufacture` activity
per toy, waits for all of them together, and builds the crate manifest from their
results. The code is in [`crate_workflow.py`](crate_workflow.py).

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id assembly-bay -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The app prints each instance ID and result, then keeps running so the
[Dev Dashboard](https://github.com/diagridio/dev-dashboard) can show the run.
Press Ctrl+C to stop, or pass `--once` to exit straight away.

## Result

Six toys, five built, `YOYO` defective, `totalWeightGrams` 5000.

## Test the rules

```sh
python -m unittest
```
