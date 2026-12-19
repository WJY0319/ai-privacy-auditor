"""Run only against a disposable local test instance."""
import json
import sys
import time
from urllib.request import Request, ProxyHandler, build_opener

client = build_opener(ProxyHandler({}))
base = "http://127.0.0.1:" + str(int(sys.argv[1]))


def call(path, data=None, **headers):
    req = Request(base+path, data=data, headers={"X-History":"1","Content-Type":"application/json",**headers})
    return client.open(req, timeout=80)


for attempt in range(45):
    try:
        with call("/health") as response:
            assert json.load(response)["status"] == "ok"
        break
    except OSError:
        if attempt == 44:
            raise
        time.sleep(1)

with call("/") as response:
    assert "AI Privacy Auditor" in response.read().decode("utf-8")
with call("/ai/device", **{"X-Auditor-Setup": "1"}) as response:
    device = json.load(response)
    assert device["container"] is True and device["reason"] == "container"
    assert device["ram_bytes"] is None and device["free_bytes"] is None
    assert device["recommendation"] is None
if sys.argv[2] == "save":
    with call("/audit", b'{"demo":true}') as response:
        raw = response.read()
        report = json.loads(raw)
        assert report["demo"] and "180天" in report["policy"]["text"]
        assert len(report["third_party_attempts"]) == 3
        token = response.headers["X-Review"]
    with call("/history", raw, **{"X-Review":token}) as response:
        print(json.load(response)["id"])
else:
    key = sys.argv[2]
    assert len(key) == 64 and key.isalnum()
    with call("/history/"+key) as response:
        assert "180天" in json.load(response)["policy"]["text"]
    print("Reopened the saved demo after recreation")
