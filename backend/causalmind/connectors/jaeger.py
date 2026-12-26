"""Discover service dependencies from Jaeger."""
import httpx


def dependencies(client: httpx.Client, end_ms: int, lookback_ms: int = 3_600_000) -> list[dict[str, str]]:
    """Edges point from cause to affected service: a slow callee affects its caller."""
    response = client.get("/api/dependencies", params={"endTs": end_ms, "lookback": lookback_ms})
    response.raise_for_status()
    return [{"from": row["child"], "to": row["parent"]} for row in response.json()["data"]
            if row["child"] != row["parent"]]
