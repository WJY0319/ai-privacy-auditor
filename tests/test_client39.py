import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from auditor import history, vault
from auditor.app import app
from tests.test_history import sample


class ClientReport(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(tmp) / "test.sqlite3"
        self.enterContext(patch.object(history, "DB", self.path))
        self.enterContext(patch.object(vault, "_session", None))
        self.enterContext(patch("auditor.projects.public", AsyncMock(return_value=True)))
        self.scan = self.enterContext(patch("auditor.projects.scan", AsyncMock()))
        self.enterContext(patch("auditor.app.finish", lambda d, regions: d))
        self.c = self.enterContext(TestClient(app, headers={"X-History": "1"}))
        client = self.c.post("/projects/clients", json=dict(name="Private Harbour", contact="private contact")).json()["id"]
        self.report = "/projects/clients/" + client + "/report"
        project = self.c.post("/projects", json=dict(client=client, name="Site", url="https://example.org/"))
        self.url = "/projects/" + project.json()["id"]
        self.c.put(self.url+"/grant", json=dict(client=client, start="2000-01-01", end="2099-01-01", reference="Secret ref"))
        self.pw = b"test only 39 secret"

    def visit(self, when, status, text="notice", version="3.9.0"):
        row = dict(topic="Cookie", status=status, citations=[dict(quote=text, line=1)], cookies=[])
        self.scan.return_value = dict(sample(text, when), comparison=dict(rows=[row]), version=version)
        return self.c.post(self.url+"/run").json()["id"]

    def test_delivery_requires_current_client_records(self):
        path = self.report.replace("/report", "/delivery")
        def state():
            return self.c.get(self.report).json()["delivery"]
        def record(previous, delivered=True):
            return self.c.put(path, json=dict(version=previous["version"],
                              confirmed=previous["confirmed"], delivered=delivered))
        self.assertEqual(record(state()).status_code, 422)
        self.visit("2026-01-01", "有相关表述")
        initial = state()
        self.assertIsNone(initial["confirmed"])
        self.assertTrue(record(initial).json()["current"])
        self.assertEqual(record(initial).status_code, 409)
        saved = state()
        self.assertTrue(saved["current"])
        self.visit("2026-02-01", "潜在差异，需核实")
        self.assertEqual(record(saved).status_code, 409)
        changed = state()
        self.assertFalse(changed["current"])
        self.assertEqual(saved["confirmed"], changed["confirmed"])
        self.assertIsNone(record(changed, False).json()["confirmed"])
        self.assertEqual(self.scan.await_count, 2)

    def test_private_review_log_and_client_projection(self):
        key = self.visit("2026-01-01", "潜在差异，需核实")
        base = "/history/" + key
        path = base + "/reviews/row:0"
        original = self.c.get(base).content
        client = self.c.get(self.report).json()
        version = client["delivery"]["version"]
        for value in ("invalid", None):
            self.assertEqual(self.c.put(path, json=dict(outcome=value, revision=0)).status_code, 422)
        self.assertEqual(self.c.put(base+"/reviews/row:99", json=dict(outcome="confirmed", revision=0)).status_code, 422)
        for rev, outcome in enumerate(("confirmed", "explained", "false_positive", "needs_evidence", "unreviewed")):
            change = dict(outcome=outcome, revision=rev, reviewer="Private reviewer", rationale="Private reason")
            self.assertEqual(self.c.put(path, json=change).status_code, 200)
            self.assertEqual(self.c.put(path, json=change).status_code, 409)
            public = self.c.get(base+"/delivery").json()
            self.assertEqual(public["reviews"]["row:0"]["outcome"], outcome)
            self.assertNotIn("Private", str(public))
            self.assertFalse(public["tasks"])
            report = self.c.get(self.report).json()
            self.assertEqual(report["findings"][0]["review"]["outcome"], outcome)
            self.assertNotIn("Private reviewer", str(report))
            self.assertNotIn("Private reason", str(report))
            self.assertNotEqual(report["delivery"]["version"], version)
            version = report["delivery"]["version"]
        self.assertEqual(self.c.get(base).content, original)
        self.assertEqual([r["revision"] for r in self.c.get(path).json()], [5,4,3,2,1])
        self.assertEqual(self.c.get(path,headers={"X-History":"0"}).status_code,403)
        self.assertEqual(self.c.put(base+"/tasks/row:0",json=dict(revision=0,state="active",note="")).status_code,200)
        self.assertEqual(self.c.get(self.report).json()["tasks"][0]["review"]["revision"],5)
        backup = self.c.post("/vault/backup", content=self.pw).content
        self.assertNotIn(b"Private reason",backup)
        with patch.object(history, "DB", self.path.with_name("restore.db")):
            self.assertEqual(self.c.post("/vault/restore", content=self.pw+b"\n"+backup).status_code,200)
            self.assertEqual(self.c.get(path).json()[0]["rationale"],"Private reason")

    def test_trend_and_saved_work(self):
        first = self.visit("2026-01-01", "潜在差异，需核实")
        second = self.visit("2026-02-01", "有相关表述")
        self.assertEqual(self.c.get(self.report).json()["tracked"], 0)
        self.c.put("/history/"+first+"/tasks/row:0", json=dict(state="resolved", note="internal only",
                   owner="private owner", revision=0, retest=second))
        response = self.c.get(self.report)
        data = response.json()
        self.assertEqual([data[k] for k in ("resolved", "tracked", "comparable", "prior", "current")], [1,1,1,1,0])
        self.assertEqual(data["tasks"][0]["retest"], second)
        self.assertEqual(data["tasks"][0]["citations"][0]["line"], 1)
        for secret in ["internal only", "private owner", "Secret ref", "private contact"]:
            self.assertNotIn(secret, response.text)
        other = self.c.post("/projects/clients", json=dict(name="Second")).json()["id"]
        self.assertFalse(self.c.get("/projects/clients/"+other+"/report").json()["sites"])
        self.visit("2026-03-01", "无可用正文", "")
        self.assertEqual(self.c.get(self.report).json()["comparable"], 0)
        self.c.delete(self.url)
        self.assertEqual(self.c.get(self.report).json()["tracked"], 1)

    def test_lock_and_atomic_failure(self):
        self.assertEqual(self.c.post("/vault/enable", content=b"short").status_code, 422)
        self.assertEqual(self.c.post("/vault/enable", content=self.pw).status_code, 200)
        self.assertNotIn(b"Private Harbour", self.path.read_bytes())
        self.c.post("/vault/lock")
        self.assertTrue(self.c.get("/vault").json()["locked"])
        self.assertEqual(self.c.get("/projects").status_code, 423)
        self.assertEqual(self.c.post("/vault/unlock", content=self.pw+b"x").status_code, 422)
        self.assertEqual(self.c.post("/vault/unlock", content=self.pw).status_code, 200)
        blob = self.path.read_bytes()
        with patch("auditor.vault.os.replace", side_effect=OSError):
            self.assertEqual(self.c.post("/projects/clients", json=dict(name="new")).status_code, 503)
        self.assertEqual(self.path.read_bytes(), blob)
        self.assertEqual(self.c.get(self.report).json()["name"], "Private Harbour")

    def test_backup_restore(self):
        self.c.put(self.url, json={"days": 7})
        key = self.visit("2026-01-01", "有相关表述")
        state = self.c.get(self.report).json()["delivery"]
        record = self.c.put(self.report.replace("/report", "/delivery"),
                            json=dict(version=state["version"], confirmed=None, delivered=True)).json()
        self.assertTrue(record["current"])
        self.c.post("/vault/enable", content=self.pw)
        other = self.pw + b"2"
        blob = self.c.post("/vault/backup", content=other).content
        self.assertTrue(blob.startswith(vault.BACKUP))
        self.assertNotIn(b"Private Harbour", blob)
        self.assertEqual(self.c.post("/vault/restore", content=other+b"\n"+blob).status_code, 409)
        with patch.object(history, "DB", self.path.with_name("empty.db")):
            for body in (other+b"\n"+blob[:-1], self.pw+b"\n"+blob):
                self.assertEqual(self.c.post("/vault/restore", content=body).status_code, 422)
                self.assertFalse(history.DB.exists())
            self.assertEqual(self.c.post("/vault/restore", content=other+b"\n"+blob).status_code, 200)
            site = self.c.get("/projects").json()["sites"][0]
            self.assertEqual(site["days"], 0)
            self.assertEqual(site["grant"]["state"], "paused")
            restored = self.c.get(self.report).json()["delivery"]
            self.assertEqual(restored["confirmed"], record["confirmed"])
            self.assertFalse(restored["current"])  # Restoring pauses grants and changes report contents.
            self.assertEqual(self.c.get("/history/"+key).json()["policy"]["text"], "notice")
            self.assertTrue(history.DB.read_bytes().startswith(vault.STORE))
            self.c.post("/vault/lock")
            self.assertEqual(self.c.post("/vault/unlock", content=other).status_code, 200)

    def test_plain_workspace_never_overwritten(self):
        blob = self.c.post("/vault/backup", content=self.pw).content
        original = self.path.read_bytes()
        self.assertEqual(self.c.post("/vault/restore", content=self.pw+b"\n"+blob).status_code, 409)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.c.post("/vault/enable", content=self.pw,
                                     headers={"Sec-Fetch-Site": "cross-site"}).status_code, 403)

    def test_delivery_is_scoped_and_excludes_private_fields(self):
        key = self.visit("2026-01-01", "有相关表述")
        path = "/history/"+key
        update = dict(revision=0, sent="2025-01-01", reply="Private reply",
                      materials=[dict(name="Private file", received=True, review="verified"),
                                 dict(name="Private record", received=True),
                                 dict(name="Private missing"),
                                 dict(name="Private table", received=True, review="more")])
        self.assertEqual(self.c.put(path+"/followups/cookies", json=update).status_code, 200)
        self.c.put(path+"/tasks/row:0", json=dict(state="active", note="Private note", owner="Private owner", revision=0))
        data = self.c.get(path+"/delivery").json()
        self.assertEqual(data["topics"][0]["counts"], dict(verified=1, pending=1, missing=1, more=1))
        self.assertEqual(data["tasks"]["row:0"]["state"], "active")
        self.assertNotIn("Private", str(data))
        portfolio = self.c.get(self.report).json()
        self.assertEqual(portfolio["topics"][0]["id"], key)
        self.assertNotIn("Private file", str(portfolio))
        self.assertNotIn("Private reply", str(portfolio))
        update["revision"] = 1
        update["materials"][0]["received"] = False
        self.assertEqual(self.c.put(path+"/followups/cookies", json=update).status_code, 422)
        other = self.c.post("/projects/clients", json=dict(name="Another client")).json()["id"]
        self.assertEqual(self.c.get("/projects/clients/"+other+"/report").json()["topics"], [])

    def test_directory_delivery_states_without_report_contents(self):
        path = "/projects/clients/delivery-status"
        client = self.report.split("/")[-2]
        other = self.c.post("/projects/clients", json=dict(name="Another client")).json()["id"]
        self.assertEqual(self.c.get(path).json(), {client:"empty", other:"empty"})
        self.visit("2026-01-01", "有相关表述")
        self.assertEqual(self.c.get(path).json(), {client:"pending", other:"empty"})
        state = self.c.get(self.report).json()["delivery"]
        self.c.put(self.report.replace("/report", "/delivery"),
                   json=dict(version=state["version"], confirmed=None, delivered=True))
        self.assertEqual(self.c.get(path).json(), {client:"confirmed", other:"empty"})
        self.visit("2026-02-01", "潜在差异，需核实")
        self.assertEqual(self.c.get(path).json(), {client:"changed", other:"empty"})
        self.assertEqual(self.scan.await_count, 2)

    def test_remediation_list_includes_archived_and_closed_without_notes(self):
        first = self.visit("2026-01-01", "潜在差异，需核实")
        second = self.visit("2026-02-01", "有相关表述")
        self.c.put("/history/"+first+"/tasks/row:0", json=dict(state="resolved", note="private note",
                   owner="Team", revision=0, retest=second, due_date="2000-01-01"))
        self.c.delete(self.url)
        response = self.c.get("/projects/clients/remediation")
        self.assertEqual(response.status_code, 200)
        tasks = response.json()["tasks"]
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["state"], "resolved")
        self.assertTrue(tasks[0]["linked"])
        self.assertEqual(tasks[0]["topic"], "Cookie")
        self.assertEqual(tasks[0]["owner"], "Team")
        for secret in ["private note", "Secret ref", "private contact", "notice"]:
            self.assertNotIn(secret, response.text)
        self.assertEqual(self.scan.await_count, 2)

    def test_center_editor_reads_only_the_selected_task(self):
        first = self.visit("2026-01-01", "潜在差异，需核实", "")
        path = "/history/"+first+"/tasks"
        for task, note in [("row:0","one private note"),("coverage","another private note")]:
            self.assertEqual(self.c.put(path+"/"+task, json=dict(state="pending", revision=0, note=note)).status_code, 200)
        result = self.c.get(path, params={"only":"coverage"})
        self.assertEqual(list(result.json()["records"]), ["coverage"])
        self.assertNotIn("one private note", result.text)
        self.assertEqual(len(self.c.get(path).json()["records"]), 2)

    def test_trend_does_not_treat_rule_upgrade_as_remediation(self):
        for index, catalog in enumerate(["1.3.0", "1.4.0"], 1):
            self.scan.return_value = dict(sample("notice", f"2026-01-0{index}"), version="5.0.0",
                                          services=dict(version=catalog), comparison=dict(rows=[]))
            self.assertEqual(self.c.post(self.url+"/run").status_code, 200)
        result = self.c.get(self.report).json()
        self.assertEqual(result["comparable"], 0)
        self.assertTrue(result["sites"][0]["points"][1]["different_rules"])
