"""Fetch log lines from Grafana Loki, masked at the source."""
import httpx


from ..core import mask_text


def log_entries(client: httpx.Client, query: str, start: int, end: int,
                limit: int = 100) -> list[tuple[int, str]]:
    """Return (nanosecond timestamp, masked line) pairs, oldest first."""
    response = client.get("/loki/api/v1/query_range",
                          params={"query": query, "start": start, "end": end, "limit": min(limit, 500)})
    response.raise_for_status()
    return sorted((int(at), mask_text(line))
                  for stream in response.json()["data"]["result"] for at, line in stream["values"])


def log_lines(client: httpx.Client, query: str, start: int, end: int, limit: int = 100) -> list[str]:
    return [line for _, line in log_entries(client, query, start, end, limit)]
