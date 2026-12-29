# Challenge 03: The Nice List Terminal

A Python Dapr workflow, `verdict-workflow`, that scores a child's conduct with the
`score-conduct` activity. A grey-band score waits for a `verdict` external event,
raced against a 20-second durable timer. The code is in
[`verdict_workflow.py`](verdict_workflow.py).

[`app.py`](app.py) starts two runs. It raises a `naughty` verdict on run A through the
workflow client, and leaves run B alone so its timer fires.

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id nice-list-terminal -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The app prints each instance ID and result, then keeps running so the
[Dev Dashboard](https://github.com/diagridio/dev-dashboard) can show the run.
Press Ctrl+C to stop, or pass `--once` to exit straight away.

## Result

| Run | Score | Band | Verdict | Decided by | `giftBudget` |
| -- | -- | -- | -- | -- | -- |
| A | 50 | grey | naughty | operator | 0 |
| B | 50 | grey | nice | timeout | 100 |

## Test the rules

```sh
python -m unittest
```
