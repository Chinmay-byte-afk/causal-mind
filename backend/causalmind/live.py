"""Live read-only access to configured telemetry backends.

URLs come from the environment and queries are fixed here, so callers cannot
supply an address or a query expression.
"""
import os
import time

import httpx
from fastapi import APIRouter, HTTPException

from .connectors.jaeger import dependencies
from .connectors.loki import log_lines
from .connectors.prometheus import series
from .detection import detect

router = APIRouter(prefix="/api/live")


def client_for(variable: str) -> httpx.Client:
    url = os.environ.get(variable)
    if not url:
        raise HTTPException(503, f"{variable} is not configured")
    return httpx.Client(base_url=url, timeout=10)


def guarded(call):
    try:
        return call()
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise HTTPException(502, f"telemetry backend error: {type(exc).__name__}") from exc


@router.get("/dependencies")
def live_dependencies():
    with client_for("JAEGER_URL") as client:
        return {"items": guarded(lambda: dependencies(client, int(time.time() * 1000)))}


METRICS = {
    "error_rate": 'sum(rate(http_requests_total{status=~"5.."}[1m]))',
    "latency_p95": "histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[1m])))",
}


@router.get("/detect/{metric}")
def live_detect(metric: str):
    if metric not in METRICS:
        raise HTTPException(404, "Unknown metric")
    end = time.time()
    with client_for("PROMETHEUS_URL") as client:
        values = guarded(lambda: series(client, METRICS[metric], end - 900, end))
    return {"metric": metric, **detect(values)}


@router.get("/logs/errors")
def live_error_logs():
    end = time.time_ns()
    with client_for("LOKI_URL") as client:
        return {"items": guarded(lambda: log_lines(client, '{job=~".+"} |~ "(?i)error|timeout"',
                                                   end - 900 * 10**9, end))}
