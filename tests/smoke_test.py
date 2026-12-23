"""Smoke test: health, ingest, leak alert, bill. Usage: python smoke_test.py http://host:8000"""
import json
import sys
import time
import urllib.request
import urllib.error

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
if "://" not in BASE:
    BASE = "http://" + BASE
BASE = BASE.rstrip("/")

RETRIES = 30
RETRY_DELAY_SECONDS = 2


def call(path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})

    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.load(r)
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == RETRIES:
                raise
        except urllib.error.URLError:
            if attempt == RETRIES:
                raise
        except TimeoutError:
            if attempt == RETRIES:
                raise

        print(
            f"{path} unavailable (attempt {attempt}/{RETRIES}); retrying in {RETRY_DELAY_SECONDS}s",
            file=sys.stderr,
        )
        time.sleep(RETRY_DELAY_SECONDS)


def main():
    assert call("/health")["status"] == "ok", "health failed"
    ok = call("/readings", {"meter_id": "SMOKE1", "kwh": 1.0, "water_m3": 0.1})
    assert ok["stored"] and ok["alerts"] == [], "normal reading should not alert"
    leak = call("/readings", {"meter_id": "SMOKE1", "kwh": 1.0, "water_m3": 9.0})
    assert "WATER_LEAK" in leak["alerts"], "leak not detected"
    bill = call("/bill/SMOKE1")
    assert bill["kwh"] >= 2.0 and bill["electricity_bill"] > 0, "bill wrong"
    assert call("/stats")["readings"] >= 2, "stats wrong"
    print("SMOKE TEST PASSED")


if __name__ == "__main__":
    main()
