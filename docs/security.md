# Read-only security boundary

## Current behavior

- Investigation logic consumes checked-in fixtures or caller-supplied JSON. It makes no outbound provider calls.
- There are no infrastructure credentials, shell tools, remediation methods or mutation endpoints in this release.
- `ReadOnlyGateway` allows only the fixed operation names `metrics`, `logs`, `traces`, `pipeline_runs`, `changes` and `metadata`. It rejects an unlisted operation before invoking a provider.
- The investigation response masks bearer values, common secret assignments and email addresses in signal summaries and evidence findings, then hashes each returned finding. This is basic masking, not a complete PII or secret scanner.
- API responses expose fixture or supplied evidence content. Do not send sensitive data to the demo API.
- Fixture investigation endpoints write a summary to `.data/history.sqlite3`. The database is unencrypted and is stored on the API host.
- Caller-supplied investigations are not persisted by the API. They are still reflected in the response.

## Tests

`tests/test_core.py` checks that an unallowlisted write operation is rejected without provider invocation, that masking and hashes work for the covered patterns, that invalid evidence is rejected, and that both demonstration scenarios behave as expected.

## Production requirements not yet met

The demo API has no authentication, tenant isolation or rate limiting. Its local SQLite history has transactions but is not a protected audit record. No live-provider least-privilege setup has been verified. Before connecting a source, provision read-only provider credentials independently, restrict network reach, validate permissions against that provider, redact sensitive fields at ingestion, escape or isolate prompt-like content, and retain a protected audit trail. Never give an investigation worker arbitrary SQL, shell or write access. Fault injection must run separately from the investigator.
