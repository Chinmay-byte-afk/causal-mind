"""Simulated Prometheus, Loki and Jaeger for demos. The data is synthetic.

It runs apart from the investigator, which can only read from it.
Set FAULT=database to inject a connection pool failure.
"""
import os
import re
import time

from fastapi import FastAPI

app = FastAPI(title="CausalMind telemetry simulator")
CALLS = [("web", "payments"), ("payments", "database"), ("web", "catalog")]
# seconds before now at which each service starts failing
ONSET = {"database": 180, "payments": 120, "web": 90}


def faulty(service: str) -> bool:
    return os.environ.get("FAULT") == "database" and service in ONSET


@app.get("/api/dependencies")
def dependencies():
    return {"data": [{"parent": a, "child": b} for a, b in CALLS]}


@app.get("/api/v1/query_range")
def metrics(query: str, start: float, end: float, step: int = 30):
    match = re.search(r'service="([^"]+)"', query)
    service = match.group(1) if match else "web"
    values = []
    for index in range(int((end - start) // step) + 1):
        at = start + index * step
        high = faulty(service) and at >= end - ONSET[service]
        values.append([at, str((40 if high else 1) + index % 2)])
    return {"data": {"result": [{"values": values}]}}


@app.get("/loki/api/v1/query_range")
def logs(query: str):
    lines = []
    if 'service="database"' in query and faulty("database"):
        first = int((time.time() - ONSET["database"]) * 1e9)
        lines = [[str(first + i * 10**9), "error: connection pool exhausted"] for i in range(4)]
    return {"data": {"result": [{"values": lines}]}}


@app.get("/api/traces")
def traces(service: str, start: int, end: int, limit: int = 100):
    if not faulty("database"):
        return {"data": []}
    chain = ["web", "payments", "database"]
    first = int((time.time() - ONSET["database"]) * 1e6)
    spans = [{"spanID": name, "processID": name, "startTime": first,
              "references": [{"refType": "CHILD_OF", "spanID": chain[i - 1]}] if i else [],
              "tags": [{"key": "error", "value": True}]} for i, name in enumerate(chain)]
    return {"data": [{"spans": spans, "processes": {n: {"serviceName": n} for n in chain}}]}
