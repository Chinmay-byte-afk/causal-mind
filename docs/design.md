# CAUSALMIND product and architecture

CAUSALMIND is intended to help an infrastructure engineer investigate abnormal behavior, examine evidence and understand a supported root-cause hypothesis. The product boundary is read-only. It should state uncertainty when retrieved evidence is not enough.

## Implemented vertical slice

```text
checked-in evidence fixture -> schema and timestamp validation -> typed evidence workers
 -> ranked upstream candidates -> critic gate -> cited report and execution trace
```

`docs/data/` contains three shared fixtures: database connection exhaustion, a bad release, and a sparse signal that should remain undetermined. `backend/causalmind/core.py` validates their structure and timestamps, groups evidence by type, checks dependency paths, ranks upstream candidates and returns evidence IDs, alternatives and reasons. `backend/app.py` exposes the workflow through FastAPI. The Pages client loads the same JSON fixture files and runs its browser demonstration locally.

The metric, log, trace, change and dependency workers are deterministic classification and validation steps. They are not independent LLM agents or live telemetry connectors. An absent evidence type is marked unavailable. The critic rejects an unsupported candidate; the report generator emits a `not_verified` result even when the support score is high. The API can use exact matching against saved history. The static browser demo has no history connection and uses zero for `H`.

## Confidence model

The support score uses the initial weights from the project brief:

`C = 0.25T + 0.20D + 0.20E + 0.20I + 0.15H`

- `T`: whether supporting evidence predates or coincides with the symptom.
- `D`: whether a declared dependency path reaches the affected component.
- `E`: severity-weighted direct supporting evidence.
- `I`: count of independent supporting sources, capped at two.
- `H`: historical match. Each prior probable diagnosis for the same affected service and candidate root cause contributes 50 points, capped at 100. The current incident is excluded.

Contradictory observations penalize the candidate. A candidate must have supporting evidence and a dependency path. The historical match is an exact component match over a small local store. The weights and score are uncalibrated engineering assumptions, not probabilities. A candidate with a score is not thereby verified.

## Security design

The core `ReadOnlyGateway` accepts only fixed query operation names. It has no write method and refuses unsupported operation names before calling a provider. No provider or infrastructure credentials are configured in this release. The demo API analyzes only fixture or caller-submitted evidence; its audit output reports zero external calls and zero infrastructure mutations.

This is not a production security certification. The API has no authentication, rate limit, protected audit store or real provider permission checks. Fixture runs write investigation summaries to a local SQLite file. Do not expose it as a multi-tenant production service or submit sensitive telemetry. See [security.md](security.md).

## Next engineering stages

1. Implement authenticated read-only Prometheus, Loki and Jaeger adapters with timeouts, connectivity checks and provider-side least privilege.
2. Replace local JSON history with a transactional store and add source provenance, robust secret/PII handling and protected audit records.
3. Replace exact history matching with a versioned, evaluated similarity method and test ranking against labelled incidents.
4. Add a stateful orchestration layer only where each worker has a tested contract and observable output.
5. Expand the UI to show real provider state, filters and a graph interaction backed by the returned investigation.
