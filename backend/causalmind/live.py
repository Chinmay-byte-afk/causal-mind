"""Live read-only access to configured telemetry backends.

URLs come from the environment and queries are fixed here, so callers cannot
supply an address or a query expression.
"""
import os
import time

import httpx
from fastapi import APIRouter, HTTPException

from .connectors.jaeger import dependencies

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
