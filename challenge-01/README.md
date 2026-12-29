# Challenge 01: The Pneumatic Letter Tube

A Python Dapr workflow, `letter-workflow`, that chains three activities:

`extract-wishes` → `check-nice-list` → `assign-gift`

Each activity works from the output of the one before it. The code is in
[`letter_workflow.py`](letter_workflow.py); [`app.py`](app.py) starts one run
with [`input.json`](input.json).

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dapr run --app-id letter-tube -- python app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The app prints the instance ID and the result, then keeps running so the
[Dev Dashboard](https://github.com/diagridio/dev-dashboard) can show the run.
Press Ctrl+C to stop, or pass `--once` to exit straight away.

## Output

```json
{
  "child": "Ada",
  "wishes": ["BIK", "CHM", "PUP"],
  "niceScore": 92,
  "giftCode": "GIFT-BIK-0042"
}
```

## Test the rules

```sh
python -m unittest
```
