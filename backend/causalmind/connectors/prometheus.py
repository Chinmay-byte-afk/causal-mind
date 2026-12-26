"""Fetch a metric series from Prometheus."""
import httpx


def series(client: httpx.Client, query: str, start: float, end: float, step: int = 30) -> list[float]:
    response = client.get("/api/v1/query_range", params={"query": query, "start": start, "end": end, "step": step})
    response.raise_for_status()
    result = response.json()["data"]["result"]
    if len(result) > 1:
        raise ValueError("query must return a single series")
    return [float(value) for _, value in result[0]["values"]] if result else []
