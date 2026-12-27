"""Discover service dependencies from Jaeger."""
import httpx


def dependencies(client: httpx.Client, end_ms: int, lookback_ms: int = 3_600_000) -> list[dict[str, str]]:
    """Edges point from cause to affected service: a slow callee affects its caller."""
    response = client.get("/api/dependencies", params={"endTs": end_ms, "lookback": lookback_ms})
    response.raise_for_status()
    return [{"from": row["child"], "to": row["parent"]} for row in response.json()["data"]
            if row["child"] != row["parent"]]


def failure_origins(client: httpx.Client, service: str, start_us: int, end_us: int) -> list[tuple[int, str]]:
    """Return (start time, service) for failed spans that have no failed child."""
    response = client.get("/api/traces", params={"service": service, "start": start_us,
                                                 "end": end_us, "limit": 100})
    response.raise_for_status()
    origins = []
    for trace in response.json()["data"]:
        failed = [s for s in trace["spans"]
                  if any(t["key"] == "error" and t["value"] in (True, "true") for t in s.get("tags", []))]
        parents = {r["spanID"] for s in failed for r in s.get("references", [])}
        origins += [(s["startTime"], trace["processes"][s["processID"]]["serviceName"])
                    for s in failed if s["spanID"] not in parents]
    return sorted(origins)
