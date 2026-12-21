"""Fake smart meters posting hourly readings to the API (the 'Client' tier)."""
import argparse
import json
import random
import time
import urllib.request


def post(url, payload):
    req = urllib.request.Request(
        url + "/readings",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--meters", type=int, default=20)
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--delay", type=float, default=1.0)
    p.add_argument("--leak-chance", type=float, default=0.05)
    a = p.parse_args()

    for rnd in range(a.rounds):
        for i in range(a.meters):
            leak = random.random() < a.leak_chance
            payload = {
                "meter_id": f"M{i:04d}",
                "kwh": round(random.uniform(0.2, 3.0), 2),
                "water_m3": round(random.uniform(8, 12) if leak else random.uniform(0.01, 0.4), 2),
            }
            res = post(a.url, payload)
            if res["alerts"]:
                print(f"round {rnd} {payload['meter_id']} -> {res['alerts']}")
        time.sleep(a.delay)
    print("done")


if __name__ == "__main__":
    main()
