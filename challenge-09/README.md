# Challenge 09: Firmware Upgrade, Engines Running

A Python Dapr route planner that ships version 2 while a version 1 run is in flight.

- [`route_v1.py`](route_v1.py): `route-workflow-v1` waits for `dispatch`, then runs
  `plan-region` for each region. Frozen since it shipped.
- [`route_v2.py`](route_v2.py): `route-workflow-v2` waits for `dispatch`, plans each region
  in a child `region-workflow`, then calls `check-airspace` with a retry policy. The
  attempt count lives in the Dapr state store `statestore`.
- [`app.py`](app.py): registers both, each under its own name, and starts new routes on v2.

The two versions shipped in separate commits: `git log --oneline -- .` shows them.

## Run it

Needs Dapr 1.19 or newer (`dapr init` done, Docker running) and Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
git checkout 589eb57 -- app.py             # app.py as shipped with v1
dapr run --app-id route-planner -- python app.py --start
```

On macOS or Linux, activate with `source .venv/bin/activate`.

Note the v1 instance ID, stop the app with Ctrl+C, then ship v2 and dispatch both:

```powershell
git checkout main -- app.py
dapr run --app-id route-planner -- python app.py --start

# in a second terminal
dapr workflow raise-event V1_ID/dispatch --app-id route-planner --input '{}'
dapr workflow raise-event V2_ID/dispatch --app-id route-planner --input '{}'
```

## Result

`totalLegs` is 7 for both. The in-flight v1 run finishes on v1's steps.

## Test the rules

```sh
python -m unittest
```
