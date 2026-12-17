import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from auditor.app import app
from auditor.history import changes, signed


def sample(text, when="2026-01-01", host="example.org"):
    return dict(started_utc=when, final_host=host, policy={"text": text},
                third_party_attempts=[], cookies=[], demo=False)


class History(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "reports" / "history.sqlite3"
        self.enterContext(patch("auditor.history.DB", self.db))
        self.client = self.enterContext(TestClient(app, headers={"X-History": "1"}))

    def store(self, data):
        r = signed(data)
        return self.client.post("/history", content=r.body, headers={"X-Review": r.headers["X-Review"]}).json()["id"]

    def test_explicit_save(self):
        c = self.client
        self.assertEqual(c.get("/history").json(), [])
        self.assertFalse(self.db.exists())
        self.assertEqual(c.post("/history", json={}).status_code, 409)
        self.assertEqual(c.get("/history", headers={"X-History":"0"}).status_code, 403)
        self.assertEqual(c.get("/history", headers={"Sec-Fetch-Site":"cross-site"}).status_code, 403)
        data = sample("A")
        key = self.store(data)
        self.assertEqual(key, self.store(data))
        self.assertEqual(len(c.get("/history").json()), 1)
        self.assertEqual(c.get("/history/"+key).json(), data)
        self.assertEqual(c.delete("/history/"+key).status_code, 200)
        self.assertEqual(c.get("/history/"+key).status_code, 404)
        self.assertFalse(c.get("/history").json())

    def test_order(self):
        a = sample("Intro\n30 days")
        b = sample("Intro\n60 days", "2026-02-02")
        a["third_party_attempts"] = [{"host":"old.example"}]
        b["cookies"] = [dict(name="theme",domain="example.org",secure=True,httpOnly=False,sameSite="Lax")]
        old, new = self.store(a), self.store(b)
        diff = self.client.get(f"/history/{new}/compare/{old}").json()
        self.assertEqual(diff["lines"], [["-",2,"30 days"],["+",2,"60 days"]])
        self.assertEqual(diff["hosts"]["absent"], ["old.example"])
        self.assertEqual(diff["cookies"]["added"][0][0], "theme")
        self.assertFalse(changes(a,sample(""))["available"])
        self.assertEqual(changes(a,a)["count"], 0)

    def test_scope(self):
        a = sample("x")
        for b in [sample("y",host="other.org"), dict(a,demo=True), dict(a,mode="pdf")]:
            with self.assertRaises(HTTPException):
                changes(a,b)
        pdf = dict(a,mode="pdf")
        result = changes(pdf,dict(pdf,policy={"text":"a\n"*300,"truncated":True}))
        self.assertTrue(result["partial"])
        self.assertNotIn("cookies",result)
        self.assertEqual(len(result["lines"]),200)
