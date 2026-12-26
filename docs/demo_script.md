# CAUSALMIND browser demo walkthrough

The hosted demo uses simulated fixture data and makes no calls to telemetry providers. Select a scenario from the control beside **Run investigation**.

## Database connection exhaustion

1. Run **Database connection exhaustion**.
2. In Investigation Center, inspect the signal, evidence, dependency records and the workflow summary.
3. Open Causal Graph and follow the configured `orders-db → payment-api → checkout-api` path. The path records declared dependencies and does not establish causation by itself.
4. Open Evidence & Alternatives. Inspect metric, log, trace and change records with their supporting or contradicting classifications.
5. Open Diagnosis Report. The deterministic model reports `orders-db` as a probable contributor, with a support score that is not a probability. The result is not verified against live telemetry.
6. Use either download control to export the report.

## Bad release

1. Select **Bad release** and run the investigation.
2. Inspect the pricing-service release, errors, 5xx increase and failed trace observations.
3. Review the `pricing-service → checkout-api` dependency and the alternative inventory-service evidence.
4. Check that `pricing-service` is reported as the probable contributor with evidence citations.

## Insufficient evidence

1. Select **Insufficient evidence** and run the investigation.
2. Confirm the result does not name a root cause because the fixture contains only one signal observation and no dependency path.

## Local API history

The FastAPI route that investigates a named fixture stores a summary in `.data/history.sqlite3`. The `/api/history` endpoint lists these entries and can filter by affected component. API investigations compare prior probable diagnoses for the same affected service and candidate root cause. The static hosted page uses a browser-local score and does not read this API history.
