# Challenge 10: Power Rationing on Deck Four

A Python Dapr workflow, `batch-workflow`, that runs one child `crate-workflow` per crate.
Each crate fans out one `assemble` activity per toy and waits for them all. The code is in
[`batch_workflow.py`](batch_workflow.py).

- The limit of three `assemble` activities at once is in [`config.yaml`](config.yaml), a
  Dapr Configuration resource. The workflow code knows nothing about it.
- `assemble` has a retry policy, because `ROBOT` fails on its first attempt in each crate.
  The attempt count lives in the Dapr state store `statestore`.

## Run it

`--config` is what makes the sidecar load the limit.

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id deck-four --config config.yaml -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The app logs a `begin` and `end` line for every assembly, prints the result, then keeps
running so the [Dev Dashboard](https://github.com/diagridio/dev-dashboard) can show the
run. Press Ctrl+C to stop, or pass `--once` to exit straight away.

## Result

12 items, `totalWeightGrams` 10600. In the logged `begin` and `end` times, at most 3
assemblies overlapped with the limit loaded, and 12 without it.

## Test the rules

```sh
python -m unittest
```
