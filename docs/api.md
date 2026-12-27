# Demo API

Start locally with `uvicorn app:app --app-dir backend --reload`. The OpenAPI UI is at `/docs`.

## Routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Reports fixture mode and zero connected providers |
| `GET` | `/api/incidents` | Lists checked-in demo fixtures |
| `GET` | `/api/incidents/{fixture_name}` | Returns the raw fixture evidence |
| `POST` | `/api/incidents/{fixture_name}/investigate` | Runs deterministic investigation over a fixture |
| `POST` | `/api/investigations` | Runs against a caller supplied evidence bundle |
| `POST` | `/api/detect` | Classifies a metric series as `incident`, `false_alarm`, `normal` or `insufficient_data` |
| `GET` | `/api/incidents/{fixture_name}/report.md` | Human-readable report, not saved to history |
| `GET` | `/api/history/{incident_id}` | Returns one saved investigation |
| `GET` | `/api/integrations` | Lists integrations as not configured |
| `GET` | `/api/history` | Lists saved fixture investigations, optionally filtered by affected component |

Fixture names are `db-connection-exhaustion`, `bad-release` and `insufficient-evidence`. Investigating a fixture writes a summary entry to `.data/history.sqlite3`. Caller-supplied investigations are not saved. Prior probable diagnoses for the same affected service and candidate root cause add 50 history points each, capped at 100. The current incident ID is excluded. This exact-match rule has not been evaluated. A diagnosis response includes status, candidate ranking, citations, causal path, score components, historical matches, worker trace, missing information and audit mode. A `422` response indicates malformed input; unknown fixture names return `404`.

`POST /api/investigations` accepts:

```json
{
  "mode": "supplied-bundle",
  "incident_id": "INC-123",
  "signal": {"component": "payment-api", "observed_at": "2026-12-22T10:10:00Z", "summary": "Latency increased"},
  "evidence": [{
    "id": "ev-1", "type": "metric", "source": "local-fixture", "component": "orders-db",
    "observed_at": "2026-12-22T10:04:00Z", "finding": "Pool reached 98% utilization",
    "stance": "supports", "severity": 90, "direct": true
  }],
  "dependencies": [{"from": "orders-db", "to": "payment-api"}]
}
```

Evidence `type` can be `metric`, `log`, `trace`, `change`, `dependency` or `history`. Stance is `supports`, `contradicts`, `neutral` or `insufficient`. These fields are validated; they do not establish that the source is genuine. In this release, all observations are demo or caller-supplied data and no provider is queried.

## Read-only boundary

The investigation endpoint only validates and ranks supplied observations. It does not expose a provider write API, remediation action or arbitrary command execution. The standalone `ReadOnlyGateway` has a fixed list of read operations and rejects every other operation before provider access.

## Telemetry connectors

`causalmind.connectors` has GET-only readers for Prometheus, Loki and Jaeger. They are tested against mocked responses, are exposed under `/api/live/` when `PROMETHEUS_URL`, `LOKI_URL` or `JAEGER_URL` is set. They have not been run against live servers.

| Method | Route |
| --- | --- |
| `GET` | `/api/live/dependencies` |
| `GET` | `/api/live/detect/{error_rate or latency_p95}` |
| `GET` | `/api/live/logs/errors` |
| `POST` | `/api/live/investigate/{service}` |

The live diagnosis also reads Jaeger traces and credits a failure to the deepest failed span.

The live diagnosis expects a `service` label on Prometheus metrics and Loki streams. Severity values are heuristics and have not been calibrated.

## Report for supplied evidence

`POST /api/investigations/report.md` takes the same JSON as `POST /api/investigations`
and returns a Markdown report. Nothing is saved to history.
