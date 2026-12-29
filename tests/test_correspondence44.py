from contextlib import closing
import base64
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from auditor import history, projects, vault
from auditor.app import app
from tests.test_history import sample


class FollowUp(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(history, "DB", Path(tmp) / "history.db"))
        self.enterContext(patch.object(vault, "_session", None))
        self.c = self.enterContext(TestClient(app, headers={"X-History": "1"}))
        self.key = self.store("policy")
        self.path = "/history/" + self.key + "/followups"
        self.url = self.path + "/cookies"

    def store(self, text):
        r = history.signed(sample(text))
        return self.c.post("/history", content=r.body, headers={"X-Review": r.headers["X-Review"]}).json()["id"]

    def test_status_privacy_and_revisions(self):
        self.assertEqual(self.c.get(self.path, headers={"sec-fetch-site": "cross-site"}).status_code, 403)
        self.assertEqual(self.c.put(self.url, json=dict(revision=0, reply="no date")).status_code, 422)
        self.assertEqual(self.c.put(self.url, json=dict(revision=0, sent="2999-01-01")).status_code, 422)
        data = dict(revision=0, due="2000-01-01", materials=[dict(name="secret table")])
        self.assertEqual(self.c.put(self.url, json=data).status_code, 200)
        self.assertEqual(self.c.put(self.url, json=data).status_code, 409)
        self.assertEqual(self.c.get("/projects").json()["reminders"][0]["stage"], "draft")
        self.c.put(self.path+"/source", json=dict(revision=0, closed=True))
        batch = dict(topics=["cookies", "source"])
        self.assertEqual(self.c.post(self.path+"/sent", json=batch).json()["count"], 1)
        self.assertEqual(self.c.post(self.path+"/sent", json=batch).json()["count"], 0)
        self.assertEqual(self.c.get("/projects").json()["reminders"][0]["stage"], "waiting")
        data.update(revision=2, sent="2000-01-01", reply="secret reply")
        self.assertEqual(self.c.put(self.url, json=data).status_code, 200)
        overview = self.c.get("/projects")
        self.assertNotIn("secret", overview.text)
        reminder, = overview.json()["reminders"]
        self.assertTrue(reminder["overdue"])
        self.assertEqual((reminder["missing"], reminder["stage"]), (1, "missing"))
        data["materials"][0]["received"] = True
        data.update(revision=3, reply="second")
        self.assertEqual(len(self.c.put(self.url, json=data).json()["replies"]), 2)
        self.assertEqual(self.c.get("/projects").json()["reminders"][0]["stage"], "review")
        self.assertNotIn("secret", self.c.get("/history/"+self.key).text)
        data.update(revision=4, closed=True, reply="")
        self.c.put(self.url, json=data)
        self.assertFalse(self.c.get("/projects").json()["reminders"])
        self.assertEqual(self.c.get("/history/"+self.key+"/tasks").json()["records"], {})

    def test_attachment_scope_removal_and_backup(self):
        blob = b"%PDF-1.4\nprivate example"
        m = dict(name="reference", upload=base64.b64encode(blob).decode())
        data = dict(revision=0, materials=[m])
        self.assertEqual(self.c.put(self.url, json=dict(revision=0, materials=[dict(name="bad", upload="AAAA")])).status_code, 422)
        record = self.c.put(self.url, json=data).json()
        token = record["materials"][0]["attachment"]
        link = self.url+"/file/"+token
        self.assertEqual(self.c.get(link).content, blob)
        self.assertNotIn("private example", self.c.get(self.path).text)
        foreign = "/history/"+self.store("another")+"/followups/cookies"
        self.assertEqual(self.c.get(foreign+"/file/"+token).status_code, 404)
        self.assertEqual(self.c.put(foreign, json=dict(revision=0, materials=[
            dict(name="ref", received=True, attachment=token)])).status_code, 422)
        pw = b"local test password"
        backup = self.c.post("/vault/backup", content=pw).content
        self.assertNotIn(blob, backup)
        with patch.object(history, "DB", history.DB.with_name("restored.db")):
            self.assertEqual(self.c.post("/vault/restore", content=pw+b"\n"+backup).status_code, 200)
            self.assertEqual(self.c.get(link).content, blob)
            self.assertEqual(self.c.put(self.url, json=dict(revision=1)).status_code, 200)
            self.assertEqual(self.c.get(link).status_code, 404)
        self.c.delete("/history/"+self.key)
        self.assertEqual(self.c.get(link).status_code, 404)
        self.assertFalse(self.c.get("/projects").json()["reminders"])

    def test_previous_backup_migration(self):
        with closing(sqlite3.connect(":memory:")) as db:
            vault.configure(db)
            projects.setup(db)
            db.execute("DROP TABLE finding_reviews")
            with closing(sqlite3.connect(":memory:")) as previous:
                previous.deserialize(vault.validate(db.serialize(), restore=True))
                self.assertEqual(previous.execute("SELECT count(*) FROM finding_reviews").fetchone(), (0,))
            db.execute("DROP TABLE client_delivery")
            migrated = vault.validate(db.serialize(), restore=True)
            with closing(sqlite3.connect(":memory:")) as restored_db:
                restored_db.deserialize(migrated)
                self.assertEqual(restored_db.execute("SELECT count(*) FROM client_delivery").fetchone(), (0,))
            db.execute("DROP TABLE supporting_files")
            db.execute("DROP TABLE correspondence")
            restored = vault.validate(db.serialize(), restore=True)
            db.deserialize(restored)
            self.assertEqual(db.execute("SELECT count(*) FROM correspondence").fetchone(), (0,))
            db.execute("DROP TABLE grants")
            with self.assertRaises(history.HTTPException):
                vault.validate(db.serialize(), restore=True)
