"""Wait for the demo stack, then confirm the injected fault is diagnosed."""
import argparse
import json
import time
import urllib.request

URL = "http://127.0.0.1:8000/api/live/investigate/web"
CHAIN = ["database", "payments", "web"]


def fetch(url):
    request = urllib.request.Request(url, method="POST")
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)


def wait_for_report(url, attempts, delay, get=fetch, sleep=time.sleep):
    for attempt in range(attempts):
        try:
            return get(url)
        except OSError:
            if attempt < attempts - 1:
                sleep(delay)
    raise SystemExit("demo API did not become ready")


def check(report):
    chain = report.get("causal_chain")
    print(report.get("status"), chain, report.get("confidence_score"))
    if chain != CHAIN:
        raise SystemExit("unexpected diagnosis")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=URL)
    parser.add_argument("--attempts", type=int, default=30)
    parser.add_argument("--delay", type=float, default=2)
    options = parser.parse_args(argv)
    check(wait_for_report(options.url, options.attempts, options.delay))


if __name__ == "__main__":
    main()
