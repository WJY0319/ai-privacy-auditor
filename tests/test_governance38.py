import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from auditor import history, projects
from auditor.app import app
from auditor.discovery import choose
from tests.test_history import sample


class Governance(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch("auditor.history.DB", Path(temp) / "test.db"))
        self.enterContext(patch("auditor.projects.public", AsyncMock(return_value=True)))
        self.scan = self.enterContext(patch("auditor.projects.scan", AsyncMock()))
        self.enterContext(patch("auditor.app.finish", lambda data, regions: data))
        self.c = self.enterContext(TestClient(app, headers={"X-History": "1"}))
        self.client = self.c.post("/projects/clients", json={"name": "Harbour"}).json()["id"]
        self.site = self.add(self.client, "a")
        today = date.today().isoformat()
        self.grant = dict(client=self.client, reference="R-1", start=today, end=today)

    def add(self, client, path):
        response = self.c.post("/projects", json=dict(client=client, name=path, url="https://example.org/"+path))
        return "/projects/" + response.json()["id"]

    def visit(self, site, when):
        self.scan.return_value = dict(sample("", when), comparison={"rows": [{"status": "潜在差异，需核实"}]})
        return self.c.post(site+"/run").json()["id"]

    def test_inactive_blocks_manual_and_due(self):
        self.assertEqual(self.c.post(self.site+"/run").status_code, 403)
        self.assertEqual(self.c.put(self.site+"/grant", json=dict(self.grant, end="2000-01-01")).status_code, 422)
        for day, state in [("2000-01-01", "expired"), ("2099-01-01", "future")]:
            response = self.c.put(self.site+"/grant", json=dict(self.grant, start=day, end=day))
            self.assertEqual(response.json()["state"], state)
            self.assertEqual(self.c.post(self.site+"/run").status_code, 403)
            with history.database() as db:
                db.execute("UPDATE projects SET days=1,due=1")
            self.c.portal.call(projects.tick)
        self.scan.assert_not_called()

    def test_guided_check_requires_matching_client_and_active_grant(self):
        options = dict(client=self.client, jurisdictions=["AU"])
        endpoint = self.site+"/run"
        self.assertEqual(self.c.post(endpoint, json=options).status_code, 403)
        self.c.put(self.site+"/grant", json=self.grant)
        self.assertEqual(self.c.post(endpoint, json=dict(options, client="0"*32)).status_code, 409)
        self.assertEqual(self.c.post(endpoint, json=dict(options, jurisdictions=["XX"])).status_code, 422)
        self.assertEqual(self.c.post(endpoint, json=dict(options, url="https://other.example/")).status_code, 422)
        self.scan.assert_not_called()

    def test_change_during_visit_rolls_back(self):
        self.c.put(self.site+"/grant", json=self.grant)

        async def pause(*args, **kwargs):
            with history.database() as db:
                db.execute("UPDATE grants SET enabled=0")
            return sample("Policy")
        self.scan.side_effect = pause
        self.assertEqual(self.c.post(self.site+"/run").status_code, 409)
        self.assertEqual(self.c.get("/history").json(), [])

    def test_archive_retest_and_removal(self):
        self.c.put(self.site+"/grant", json=self.grant)
        first = self.visit(self.site, "2026-01-01")
        self.scan.assert_awaited_once_with("https://example.org/a", restrict_origin=True)
        other = self.c.post("/projects/clients", json={"name": "Other"}).json()["id"]
        second = self.add(other, "b")
        grant = dict(self.grant, client=other)
        self.assertEqual(self.c.put(self.site+"/grant", json=grant).status_code, 409)
        self.c.put(second+"/grant", json=grant)
        foreign = self.visit(second, "2026-01-02")
        later = self.visit(self.site, "2026-01-03")
        path = "/history/"+first
        self.assertEqual(self.c.get(path+"/compare/"+foreign).status_code, 422)
        self.assertEqual(self.c.get(path).json()["engagement"]["reference"], "R-1")
        task = dict(state="active", note="", revision=0, owner="Alex", due_date="2000-01-01")
        save = path+"/tasks/coverage"
        self.assertEqual(self.c.put(save, json=dict(task, retest=foreign)).status_code, 422)
        self.assertEqual(self.c.put(save, json=dict(task, retest=later)).status_code, 200)
        result = self.c.get("/projects").json()
        self.assertEqual(result["sites"][0]["alerts"], 1)
        self.assertTrue(result["sites"][0]["gap"])
        self.c.delete(self.site)
        archive = self.c.get("/projects").json()["clients"][0]["archive"]
        self.assertEqual([x["id"] for x in archive], [later, first])
        self.assertEqual(archive[-1]["overdue"], 1)
        self.assertEqual(archive[-1]["linked"], 1)
        self.assertEqual(archive[-1]["tasks"][0]["owner"], "Alex")
        self.assertEqual(archive[-1]["tasks"][0]["topic"], "coverage")
        self.assertEqual([x["id"] for x in self.c.get(path+"/tasks").json()["candidates"]], [later])
        self.c.delete("/history/"+later)
        self.assertIsNone(self.c.get(path+"/tasks").json()["records"]["coverage"]["retest"])
        self.c.put(save, json=dict(task, state="resolved", revision=1))
        self.assertEqual(self.c.get("/projects").json()["clients"][0]["archive"][0]["overdue"], 0)

    def test_task_due_today_is_not_overdue(self):
        self.c.put(self.site+"/grant", json=self.grant)
        first = self.visit(self.site, "2026-01-01")
        task = dict(state="active", note="", revision=0, owner="Team", due_date=date.today().isoformat())
        self.assertEqual(self.c.put("/history/"+first+"/tasks/coverage", json=task).status_code, 200)
        entry = self.c.get("/projects").json()["clients"][0]["archive"][0]["tasks"][0]
        self.assertTrue(entry["today"])
        self.assertFalse(entry["overdue"])

    def test_profile_lifecycle(self):
        route = "/projects/clients/" + self.client
        self.assertEqual(self.c.put(route, json=dict(name="Updated", contact="Office")).status_code, 200)
        self.assertEqual(self.c.delete(route).status_code, 409)
        self.c.delete(self.site)
        self.assertEqual(self.c.delete(route).status_code, 200)
        self.assertEqual(self.c.get("/projects").json()["clients"], [])

    def test_old_task_table(self):
        with history.database() as db:
            db.execute("DROP TABLE remediation")
            db.execute("CREATE TABLE remediation (baseline,task,state,note,retest,revision,updated)")
            db.execute("INSERT INTO remediation VALUES ('a','coverage','pending','original',NULL,1,'then')")
            history.task_table(db)
            history.task_table(db)
            self.assertEqual(db.execute("SELECT note,owner,due_date FROM remediation").fetchone(),
                             ("original", "", None))

    def test_policy_relation_and_decoys(self):
        links = [dict(label="", url="https://example.org/legal", privacy_rel=True),
                 dict(label="Employee privacy policy", url="https://example.org/jobs", privacy_rel=True)]
        self.assertEqual(choose(links, "example.org"), ("https://example.org/legal", False))

    def test_first_review_atomic_setup(self):
        data = dict(name="New client", url="https://example.org/first", reference="May approval",
                    start=date.today().isoformat(), end=date.today().isoformat(), confirmed=True)
        path = "/projects/first-review"
        before = self.c.get("/projects").json()
        for changes in (dict(confirmed=False), dict(confirmed="true"), dict(reference=" "),
                        dict(start="2099-01-01", end="2099-12-31"), dict(url="https://example.org/?id=1")):
            self.assertEqual(self.c.post(path, json=dict(data, **changes)).status_code, 422)
        self.assertEqual(self.c.get("/projects").json(), before)
        key = self.c.post(path, json=data).json()["id"]
        created = self.c.get("/projects").json()
        entry = next(s for s in created["sites"] if s["id"] == key)
        self.assertEqual(entry["grant"]["state"], "active")
        self.assertFalse(entry["visits"] or entry["days"])
        for changes in (dict(name="Should roll back"), dict(url="https://example.org/second")):
            self.assertEqual(self.c.post(path, json=dict(data, **changes)).status_code, 409)
            self.assertEqual(self.c.get("/projects").json(), created)
        self.scan.assert_not_called()
