"""Wait for the demo stack, then confirm the injected fault is diagnosed."""
import json
import time
import urllib.request

URL = "http://127.0.0.1:8000/api/live/investigate/web"

for attempt in range(30):
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, method="POST"), timeout=10) as response:
            report = json.load(response)
        break
    except OSError:
        time.sleep(2)
else:
    raise SystemExit("demo API did not become ready")

chain = report.get("causal_chain")
print(report["status"], chain, report.get("confidence_score"))
if chain != ["database", "payments", "web"]:
    raise SystemExit("unexpected diagnosis")
