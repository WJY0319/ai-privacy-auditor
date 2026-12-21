import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from auditor.app import app
from auditor.compare import scoped_refs
from auditor.history import signed
from auditor.multipage import DEMO_PATHS, consistency, point, targets
from auditor.services import classify
from auditor.signals import purpose


class PageReview(unittest.TestCase):
    def test_scope(self):
        base = "https://example.org/shop"
        self.assertEqual(targets(base, ["/about"]), ["https://example.org/about"])
        for path in ["//example.net", "/a/../b", "/%2F", "/shop", "/x?q", "/#x", "/a\\b", "https://example.net"]:
            with self.assertRaises(ValueError):
                targets(base, [path])
        with self.assertRaises(ValueError):
            targets(base, ["/a", "/a"])

    def test_evidence_limits(self):
        a = {"policy": {"status": "候选正文待核对", "text": "hello world"}}
        b = {"policy": dict(a["policy"], text="hello\nworld")}
        self.assertEqual(consistency(a, b)["wording"], "same")
        b["policy"]["truncated"] = True
        self.assertEqual(consistency(a, b)["wording"], "unknown")
        self.assertNotIn("hosts", point(dict(a, started_utc="now", pages=[{"error": "unavailable"}])))

    def test_recognition(self):
        for name in ["ajs_anonymous_id", "_sp_id.03af", "AMP_a123456789"]:
            self.assertEqual(purpose(name), "analytics")
            self.assertEqual(purpose(name, legacy=True), "unknown")
        self.assertEqual(purpose("_sp_id.03af_extra"), "unknown")
        hits = [{"host": h, "count": 1} for h in ("cdn.mxpnl.com", "cdn.mxpnl.com.example.org")]
        self.assertEqual([h["service"] for h in classify(hits)["hosts"]], ["Mixpanel", None])
        self.assertIsNone(classify(hits, "1.2.0")["hosts"][0]["service"])
        self.assertFalse(scoped_refs("We use Mixpanel analytics.", "Heap", expanded=True))
        self.assertEqual(scoped_refs("We use Mixpanel.", "Mixpanel", expanded=True)[0]["scope"], "named")

    def test_demo_and_history(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch("auditor.history.DB", Path(tmp) / "db"))
        client = self.enterContext(TestClient(app, headers={"X-History": "1"}))
        args = dict(demo=True, paths=DEMO_PATHS, capture=True)
        self.assertEqual(client.post("/audit", json=args).status_code, 403)
        r = client.post("/audit", json=args, headers={"X-Evidence": "1"})
        data = r.json()
        raw = data["report"]
        report = json.loads(raw)
        self.assertEqual([i["consistency"]["wording"] for i in report["pages"]],
                         ["same", "different", "unknown"])
        for page in [report] + [i["report"] for i in report["pages"]]:
            digest = page["screenshot"]["sha256"]
            encoded = data["images"][digest]
            self.assertEqual(hashlib.sha256(base64.b64decode(encoded)).hexdigest(), digest)
            self.assertNotIn(encoded, raw)

        def save(body, headers):
            return client.post("/history", content=body, headers={"X-Review": headers["X-Review"]}).json()["id"]

        key = save(raw, r.headers)
        self.assertEqual(client.get("/history/" + key).json(), report)
        report["started_utc"] = "2099-01-01"
        report["policy"]["text"] += " Added text"
        second = signed(report)
        latest = save(second.body, second.headers)
        rows = client.get("/history/" + latest + "/trend").json()
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[-1]["changed"], rows[-1]["compared"]), (1, 3))
        client.delete("/history/" + key)
        self.assertEqual(len(client.get("/history/" + latest + "/trend").json()), 1)
