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


class Remediation(unittest.TestCase):
    setUp = History.setUp
    store = History.store

    def baseline(self, when="2026-01-01", quote="30 days", host="example.org"):
        report = sample(quote, when, host)
        report.update(comparison=dict(rows=[dict(topic="数据保留", status="无法验证",
                                                citations=[dict(quote=quote)])]))
        return report

    def test_finding_save_is_atomic(self):
        path = "/history/" + self.store(self.baseline())
        url = path + "/findings/row:0"
        review = dict(revision=0, outcome="confirmed", rationale="private basis")
        task = dict(revision=0, state="active", note="private plan", owner="Team")
        self.assertEqual(self.client.put(url, json={}).status_code, 422)
        self.assertEqual(self.client.put(url, json=dict(review=review, remediation=task)).status_code, 200)
        review.update(revision=1, outcome="explained")
        self.assertEqual(self.client.put(url, json=dict(review=review, remediation=task)).status_code, 409)
        task.update(revision=1, retest="a"*64)
        self.assertEqual(self.client.put(url, json=dict(review=review, remediation=task)).status_code, 422)
        self.assertEqual(len(self.client.get(path+"/reviews/row:0").json()), 1)
        task.pop("retest")
        self.assertEqual(self.client.put(url, json=dict(remediation=task)).status_code, 200)
        self.assertEqual(self.client.put(url, json=dict(review=review)).status_code, 200)
        saved = self.client.get(path+"/delivery").json()
        self.assertEqual(saved["reviews"]["row:0"]["outcome"], "explained")
        self.assertEqual(saved["tasks"]["row:0"]["revision"], 2)
        self.assertNotIn("private", str(saved))

    def test_review_scoped_to_page_snapshot_and_deletion(self):
        from auditor.portfolio import evidence
        from auditor.history import database
        report = self.baseline()
        child = self.baseline(quote="60 days")
        child["policy"]["source"] = "https://example.org/second-policy"
        report["pages"] = [dict(path="/about", report=child, consistency=dict(wording="different"))]
        key = self.store(report)
        path = "/history/"+key
        reviews = path+"/reviews/"
        for task in ("page:0:row:0", "page:0:wording"):
            self.assertEqual(self.client.put(reviews+task, json=dict(revision=0, outcome="explained")).status_code, 200)
        self.assertEqual(evidence(report)["page:0:row:0"]["source"],child["policy"]["source"])
        self.assertFalse(self.client.get(reviews+"row:0").json())
        other = self.store(self.baseline("2026-04-01"))
        self.assertFalse(self.client.get("/history/"+other+"/delivery").json()["reviews"])
        self.assertEqual(self.client.delete(path).status_code, 200)
        with database() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM finding_reviews").fetchone(),(0,))

    def test_independent_work_exposes_only_resumption_metadata(self):
        c = self.client
        first = self.store(self.baseline(quote="Private quotation"))
        pdf = self.baseline("2026-02-01", host="")
        pdf.update(mode="pdf", overview=[dict(topic="数据保留")])
        second = self.store(pdf)
        for key, task in [(first, "row:0"), (second, "excerpt:0")]:
            r = c.put(f"/history/{key}/tasks/{task}", json=dict(
                state="active", note="Private note", owner="Private owner", revision=0, due_date="2000-01-01"))
            self.assertEqual(r.status_code, 200)
        data = c.get("/projects").json()
        self.assertEqual(data["recent"]["id"], second)
        self.assertEqual(data["recent"]["kind"], "pdf")
        self.assertEqual({s["id"] for s in data["independent"]}, {first, second})
        for saved in data["independent"]:
            self.assertTrue(saved["tasks"][0]["overdue"])
            self.assertEqual(saved["tasks"][0]["topic"], "数据保留")
        self.assertNotIn("Private", str(data))
        c.delete("/history/" + second)
        self.assertEqual(c.get("/projects").json()["recent"]["id"], first)

    def test_edit_compare_and_delete(self):
        c = self.client
        first = self.store(self.baseline())
        later = self.store(self.baseline("2026-02-01", "90 days"))
        path = f"/history/{first}/tasks"
        self.assertEqual(c.get(path, headers={"X-History":"0"}).status_code, 403)
        self.assertEqual(c.get(path).json()["candidates"][0]["id"], later)
        payload = dict(state="active", revision=0, note="review retention", retest=later)
        url = path + "/row:0"
        original = c.get("/history/"+first).content
        self.assertEqual(c.put(url, json=payload).status_code, 200)
        self.assertEqual(c.put(url, json=payload).status_code, 409)
        self.assertEqual(c.get("/history/"+first).content, original)
        result = c.get(url+"/compare/"+later).json()
        self.assertEqual(result["outcome"], "changed")
        self.assertEqual(result["after"][0]["quotes"], ["90 days"])
        self.assertEqual(c.get(path).json()["records"]["row:0"]["state"], "active")
        for revision, state in enumerate(["resolved", "pending"], 1):
            self.assertEqual(c.put(url, json=dict(payload, revision=revision, state=state)).json()["state"], state)
        c.delete("/history/"+later)
        record = c.get(path).json()["records"]["row:0"]
        self.assertIsNone(record["retest"])
        self.assertEqual(record["note"], payload["note"])
        c.delete("/history/"+first)
        self.assertEqual(c.get(path).status_code, 404)
        self.store(self.baseline())
        self.assertEqual(c.get(path).json()["records"], {})

    def test_scope_and_validation(self):
        c = self.client
        first = self.store(self.baseline())
        path = f"/history/{first}/tasks/row:0"
        payload = dict(state="active", revision=0, note="")
        for item in (self.baseline("2025-12-31"), self.baseline("2026-02-01",host="other.org"),
                     dict(self.baseline("2026-02-01"), demo=True),dict(self.baseline("2026-02-01"),mode="pdf")):
            key = self.store(item)
            self.assertEqual(c.put(path,json=dict(payload,retest=key)).status_code,422)
            self.assertEqual(c.get(path+"/compare/"+key).status_code,422)
        for extra in (dict(state="approved"),dict(note="x"*1001),dict(revision=-1)):
            self.assertEqual(c.put(path,json={**payload,**extra}).status_code,422)
        self.assertEqual(c.put(path+"1",json=payload).status_code,422)
        self.assertEqual(c.put(path,json=payload,headers={"Sec-Fetch-Site":"cross-site"}).status_code,403)

    def test_retest_requires_comparable_evidence(self):
        original = self.baseline()
        original["comparison"]["version"] = "0.7.0"
        path = "/history/"+self.store(original)+"/tasks/row:0/compare/"
        for case in ("catalog", "rules", "excerpt", "short"):
            later = self.baseline("2026-02-01", "90 days")
            later["comparison"]["version"] = "0.7.0"
            if case == "rules":
                later["comparison"]["version"] = "0.6.0"
            elif case == "catalog":
                later["services"] = {"version": "1.1.0"}
            elif case == "excerpt":
                later["comparison"]["rows"][0]["citations"][0]["partial"] = True
            else:
                later["policy"]["status"] = "正文较短，可能仅为简介"
            result = self.client.get(path+self.store(later)).json()
            self.assertEqual(result["outcome"], "inconclusive")
            self.assertEqual(result["rules_changed"], case in ("catalog", "rules"))
            self.assertEqual(result["after"][0]["quotes"], ["90 days"])

    def test_missing_partial_and_reordered(self):
        c = self.client
        first = self.store(self.baseline())
        path = f"/history/{first}/tasks/row:0/compare/"
        for expected in ("same", "absent", "inconclusive"):
            item = self.baseline("2026-02-01")
            rows = item["comparison"]["rows"]
            if expected == "same":
                rows.insert(0, dict(topic="Cookie",status="无可用正文",citations=[]))
            else:
                rows.clear()
                if expected == "inconclusive":
                    item["policy"]["truncated"] = True
            self.assertEqual(c.get(path+self.store(item)).json()["outcome"], expected)

    def test_projects_on_same_host(self):
        from auditor.history import database
        from auditor.projects import setup
        keys = [self.store(self.baseline(f"2026-01-0{i}")) for i in (1, 2, 3)]
        with database() as db:
            setup(db)
            for project in ("a", "b"):
                db.execute("INSERT INTO projects(id,url) VALUES (?,?)", (project, "https://example.org/"+project))
            db.executemany("INSERT INTO visits VALUES (?,?)", zip(("a", "b", "a"), keys))
        path = f"/history/{keys[0]}/tasks"
        self.assertEqual([v["id"] for v in self.client.get(path).json()["candidates"]], [keys[2]])
        self.assertEqual(self.client.get(path+"/row:0/compare/"+keys[1]).status_code, 422)

    def test_pdf_excerpt_and_coverage(self):
        def document(date, text):
            data = self.baseline(date)
            data.update(mode="pdf", overview=[dict(topic="数据保留", quote=text)])
            data["policy"].update(text=text, empty_pages=[2] if date.endswith("01") else [])
            return self.store(data)
        old = document("2026-03-01","30 days")
        new = document("2026-03-02","60 days")
        path = f"/history/{old}/tasks/"
        self.assertEqual(self.client.get(path+"coverage/compare/"+new).json()["outcome"],"changed")
        self.assertEqual(self.client.get(path+"excerpt:0/compare/"+new).json()["outcome"],"inconclusive")
        result = self.client.put(path+"excerpt:0",json=dict(state="resolved",note="checked",revision=0,retest=new))
        self.assertEqual(result.status_code,200)
        row = next(x for x in self.client.get("/history").json() if x["id"] == old)
        self.assertEqual((row["tracked"],row["resolved"]),(1,1))
        self.assertNotIn("checked",str(row))
