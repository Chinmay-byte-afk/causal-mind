"""Fetch a metric series from Prometheus."""
import math

import httpx


def points(client: httpx.Client, query: str, start: float, end: float,
           step: int = 30) -> list[tuple[float, float]]:
    response = client.get("/api/v1/query_range", params={"query": query, "start": start, "end": end, "step": step})
    response.raise_for_status()
    result = response.json()["data"]["result"]
    if len(result) > 1:
        raise ValueError("query must return a single series")
    rows = [(float(at), float(value)) for at, value in result[0]["values"]] if result else []
    return [(at, value) for at, value in rows if math.isfinite(value)]


def series(client: httpx.Client, query: str, start: float, end: float, step: int = 30) -> list[float]:
    return [value for _, value in points(client, query, start, end, step)]
