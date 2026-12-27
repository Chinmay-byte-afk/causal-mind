# Causal Mind

### Beyond Detection. Into Diagnosis.

Causal Mind is an evidence-first incident investigation prototype. It takes an abnormal service signal, examines supplied metric, log, trace, dependency and change observations, compares candidate upstream causes, and produces a cited report. If the evidence does not support a causal path, it returns **insufficient evidence**.

The current release is a deterministic local demo. Its example telemetry is simulated fixture data. It is not connected to production monitoring, does not use an LLM, and cannot change infrastructure.

## Working demo

Open the [hosted GitHub Pages demo](https://chinmay-byte-afk.github.io/causal-mind/). Select **Database connection exhaustion**, **Bad release** or **Insufficient evidence**, run the investigation, then inspect the timeline, dependency path, alternatives, evidence score and report. The UI loads the same JSON fixtures used by the backend. You can edit the input JSON and export JSON or Markdown reports.

![CAUSALMIND evidence-first incident investigation flow](docs/assets/causalmind-evidence-flow.svg)

The initial scenario contains a database pool saturation metric, connection-timeout logs, slow database trace spans, a service dependency, a recent release, and an alternative service signal. Its output is a probable candidate, not a verified diagnosis. The sparse second scenario correctly refuses to name a cause.

## Run the API locally

Python 3.10 or newer is recommended.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app:app --app-dir backend --reload
```

Open the interactive API reference at `http://127.0.0.1:8000/docs`.

```bash
curl http://127.0.0.1:8000/api/health
curl -X POST http://127.0.0.1:8000/api/incidents/db-connection-exhaustion/investigate
curl -X POST http://127.0.0.1:8000/api/incidents/bad-release/investigate
curl -X POST http://127.0.0.1:8000/api/incidents/insufficient-evidence/investigate
```

The browser demo is also independently hosted as static files and runs its deterministic demonstration in the browser. Its history score stays at zero because the static page does not call the API. The local API can include matching saved history in its score.

## Demo scenarios

| Scenario | What it shows | Expected result |
|---|---|---|
| Database connection exhaustion | A saturated database pool slows checkout | `orders-db` is the probable contributor |
| Bad release | Errors follow a pricing service release | `pricing-service` is the probable contributor |
| Insufficient evidence | Too little data to support a cause | No root cause is named |

## Incident history

The API saves each fixture investigation to a local SQLite file, `.data/history.sqlite3`. Running the same incident again updates its existing entry.

```bash
curl -X POST http://127.0.0.1:8000/api/incidents/bad-release/investigate
curl http://127.0.0.1:8000/api/history
curl "http://127.0.0.1:8000/api/history?component=checkout-api"
```

Matching prior probable diagnoses for the same affected service contribute up to 100 points to the history component of the support score. The current match is exact on affected service and candidate root-cause component. It is a simple prototype rule and has not been evaluated against labelled incidents.

## Windows setup (Git Bash)

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
uvicorn app:app --app-dir backend --reload
```

## What is implemented

- Three clearly labelled, versioned JSON demo fixtures shared by the website and API.
- Input validation for timestamps, evidence fields, stances, dependency edges and unique evidence IDs.
- Deterministic metric, log, trace, change and dependency evidence workers with per-worker execution records. A missing evidence type is reported as unavailable.
- Candidate ranking from temporal consistency, dependency path, direct supporting evidence, independent sources and exact matching against prior probable diagnoses.
- A critic gate that rejects a candidate without supporting citations, a dependency path, or adequate score.
- Explicit uncertainty, alternatives, score breakdown, missing information and a `not_verified` result.
- A fixed-operation read-only gateway in the Python core. The demo API does not call live providers or expose infrastructure mutation operations.
- A local SQLite investigation-history file, with listing and component filtering. It is not used in candidate scoring.
- Browser interaction, evidence ledger, causal path display, report export, API endpoints and GitHub Pages deployment.

## What is not implemented

Prometheus, Loki, Jaeger and OpenTelemetry connections are not configured or verified. The Integrations API reports them as not configured. There is no live monitoring, LLM, LangGraph orchestration, multi-user incident service, calibrated confidence, or independent production evidence verification. Worker steps are deterministic functions over submitted fixture data; they are not autonomous AI agents.

Confidence is an engineering support score, not a probability. The initial weights are assumptions and have not been calibrated. A `probable` result is not `verified`; human review remains necessary.

## Project layout

```text
backend/app.py                         FastAPI demo API
backend/causalmind/core.py             validation, evidence workers and ranking
backend/causalmind/history.py          local JSON investigation history
docs/data/*.json                       shared demo scenario fixtures
docs/index.html                        hosted interactive browser demo
docs/security.md                       read-only boundary and limitations
docs/design.md                         product and architecture notes
tests/test_core.py                     scenario and security tests
tests/test_history.py                  local history tests
```

## Test

```bash
python -m pip install -r requirements.txt
PYTHONPATH=backend python -m pytest -q
```

## Design and project notes

- [API contract and examples](docs/api.md)
- [Product and architecture design](docs/design.md)
- [Read-only security boundary](docs/security.md)
- [Demo walkthrough](docs/demo_script.md)
- [Usage declaration](docs/usage_declaration.md)
- [Sample insufficient-evidence report](reports/sample_undetermined.md)
- [Reasoning trace example](reasoning_traces/sample_undetermined.json)
- [Approval package template](approval_packages/template.json)

![Planned extension path for adding real read-only sources and a critic](docs/assets/causalmind-agent-workflow.svg)

The diagram above describes a planned architecture. It is not a claim that those live integrations or autonomous agents are present in this release.

---

## Authors

Made by **Soham Siddhartha Mishra** and **Chinmay Nair**.


© 2026 Soham Siddhartha Mishra and Chinmay Nair. All rights reserved. Please do not copy or reuse this project without our permission.

## Run with Docker

```sh
docker compose up --build
```

The API is then available at http://127.0.0.1:8000/docs.

## Optional live telemetry

Set `PROMETHEUS_URL`, `LOKI_URL` or `JAEGER_URL` to enable the read-only `/api/live/` routes. See `.env.example` and `docs/api.md`. These routes are tested with mocked responses only.

## Try the live diagnosis demo

```sh
docker compose -f docker-compose.yml -f docker-compose.demo.yml up --build
curl -X POST http://127.0.0.1:8000/api/live/investigate/web
```

The telemetry comes from a simulator, so the data is synthetic. It injects a database
connection fault; the diagnosis should trace `database -> payments -> web`.
Start with `FAULT=none` to see a healthy platform.

## Incident history

Every fixture or live investigation is saved locally in `.data/history.sqlite3`.
Start the API, then open <http://localhost:8000/history>.

| Address | What it gives you |
| --- | --- |
| `GET /history` | Web page with services, usual causes and recent results |
| `GET /api/history` | Stored investigations as JSON |
| `GET /api/history/{incident_id}` | One stored investigation |
| `GET /api/summary` | Counts, average score and root causes per service |
| `GET /api/summary.md` | The same summary as a Markdown digest |
| `GET /api/history.csv` | All records as a spreadsheet file |

`/api/history` accepts these filters, which can be combined:

- `component=web` for one service.
- `status=probable` or `status=insufficient_evidence` for one kind of result.
- `since=2026-12-27T00:00:00` for records saved from that time, read as UTC.
- `limit=20` for only the newest records.

For example, to see one service's probable results, then save every record:

```bash
curl "http://localhost:8000/api/history?component=web&status=probable"
curl -o incidents.csv http://localhost:8000/api/history.csv
```

There is no sign-in, so keep this API on a machine or network you trust.
