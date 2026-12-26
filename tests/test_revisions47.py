import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from auditor import history
from auditor.app import app, finish
from auditor.policy import analyze
from auditor.services import classify
from tests.test_history import sample


class Revisions(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(history, "DB", Path(tmp) / "test.db"))
        self.c = self.enterContext(TestClient(app, headers={"X-History": "1"}))
        self.original = sample("")
        self.original.update(services=classify([]), cookies=[dict(name="theme", domain="example.org")],
                             engagement={"project": "test"}, screenshot={"sha256": "demo"})
        self.original["policy"] = dict(error="not_found")
        finish(self.original, ["AU"])
        self.original["pages"] = [dict(path="/info", report=finish(dict(sample("Other"), services=classify([])), []))]
        with history.database() as db:
            raw = history.signed(self.original).body
            self.key = history.sha256(raw).hexdigest()
            db.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)", (self.key, self.original["started_utc"], "web", "example.org", raw))
        self.path = "/history/"+self.key
        text = "We use cookies for preferences. We retain information for 30 days."
        doc = dict(mode="notice", demo=False, started_utc="2026-05-01", policy=dict(text=text, source="https://example.org/legal", **analyze(text)))
        self.source = self.payload(doc)

    @staticmethod
    def payload(doc):
        token = history.signed(doc)
        return dict(raw=token.body.decode(), signature=token.headers["x-review"])

    def test_legacy_visit_can_be_supplemented_in_v5(self):
        self.original["version"] = "4.9.0"
        self.original["pages"][0]["report"]["version"] = "4.9.0"
        raw = history.signed(self.original).body
        key = history.sha256(raw).hexdigest()
        with history.database() as db:
            db.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)",
                       (key, self.original["started_utc"], "web", "example.org", raw))
        saved = self.c.post("/history/"+key+"/supplement", json=self.source)
        self.assertEqual(saved.status_code, 200)
        updated = self.c.get("/history/"+saved.json()["id"]).json()
        self.assertEqual(updated["supplement"]["original_version"], "4.9.0")
        self.assertEqual(updated["version"], app.version)
        self.assertEqual(self.c.get("/history/"+key).json()["version"], "4.9.0")

    def test_pending_then_verify(self):
        before = self.c.get(self.path).content
        new = self.c.post(self.path+"/supplement", json=self.source).json()["id"]
        path = "/history/"+new
        report = self.c.get(path).json()
        self.assertTrue(report["partial"])
        self.assertFalse(report["supplement"]["verified"])
        self.assertEqual(report["supplement"]["original"], self.key)
        self.assertEqual(report["comparison"]["coverage"], "extracted")
        self.assertEqual([x["code"] for x in report["legal_review"]["groups"]], ["AU"])
        for field in ("engagement", "screenshot", "started_utc", "cookies", "third_party_attempts"):
            self.assertEqual(report[field], self.original[field])
        self.assertEqual(report["pages"][0]["report"], self.original["pages"][0]["report"])
        self.assertIn("consistency", report["pages"][0])
        self.assertEqual(self.c.delete(self.path).status_code, 409)
        confirmed = self.c.post(path+"/verify-policy").json()["id"]
        latest = self.c.get("/history/"+confirmed).json()
        self.assertTrue(latest["supplement"]["verified"])
        self.assertEqual(latest["policy"], report["policy"])
        self.assertFalse(self.c.get(path).json()["supplement"]["verified"])
        self.assertEqual(self.c.get(self.path).content, before)
        self.assertEqual(len(self.c.get(self.path+"/versions").json()), 2)
        self.assertEqual(self.c.get(path+"/tasks").json()["candidates"], [])
        self.assertEqual(self.c.get(self.path+"/compare/"+confirmed).status_code, 422)
        self.assertEqual(self.c.post(path+"/supplement", json=self.source).status_code, 422)
        for key in (new, confirmed, self.key):
            self.assertEqual(self.c.delete("/history/"+key).status_code, 200)

    def test_reject_changed_source_and_non_policy(self):
        for data, code in [(dict(self.source, raw=self.source["raw"]+" "), 409),
                           (self.payload(self.original), 422), (dict(self.source, verified="true"), 422)]:
            self.assertEqual(self.c.post(self.path+"/supplement", json=data).status_code, code)
        self.assertEqual(self.c.get(self.path+"/versions").json(), [])
        self.assertEqual(self.c.post(self.path+"/verify-policy").status_code, 422)

    def test_encrypted_restore_preserves_link(self):
        from auditor import vault
        self.enterContext(patch.object(vault, "_session", None))
        new = self.c.post(self.path+"/supplement", json=dict(self.source, verified=True)).json()["id"]
        pw = b"temporary test password"
        blob = self.c.post("/vault/backup", content=pw).content
        self.assertTrue(blob.startswith(vault.BACKUP))
        self.assertNotIn(b"example.org", blob)
        with patch.object(history, "DB", history.DB.with_name("restored.db")):
            self.assertEqual(self.c.post("/vault/restore", content=pw+b"\n"+blob).status_code, 200)
            self.assertEqual(self.c.get(self.path+"/versions").json()[0]["id"], new)
            self.assertEqual(self.c.get("/history/"+new).json()["supplement"]["original"], self.key)
            self.assertEqual(self.c.get(self.path).json(), self.original)
