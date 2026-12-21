import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from auditor.app import app
from auditor.history import signed
from auditor.multipage import suggestions


class SiteReview(unittest.TestCase):
    def test_suggestions(self):
        base = "https://example.org/"
        urls = [base + p for p in ["about/", "about", "help", "accounts/login/",
                                    "contact?token=x", "delete/contact", "privacy#form", "account/logout",
                                    "%2f/register", "news/article", "checkout/signup"]]
        urls += ["https://other.example.org/contact", "https://user@example.org/register"]
        self.assertEqual(suggestions(base, urls), [
            {"kind": "login", "path": "/accounts/login/"},
            {"kind": "support", "path": "/help"}, {"kind": "about", "path": "/about/"}])

    def test_discovery_requires_explicit_request(self):
        client = self.enterContext(TestClient(app))
        with patch("auditor.app.scan", return_value=[]) as scan:
            self.assertEqual(client.post("/discover", json={}).status_code, 403)
            headers = {"X-Discover": "1"}
            self.assertEqual(client.post("/discover", headers=headers, json={"url": "https://example.org/?x"}).status_code, 400)
            scan.assert_not_called()
            r = client.post("/discover", headers=headers, json={"url": "https://example.org/"})
            self.assertEqual(r.json(), [])
            scan.assert_awaited_once_with("https://example.org/", discovery_only=True)

    def test_child_task_retest_by_path(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch("auditor.history.DB", Path(tmp) / "history"))
        client = self.enterContext(TestClient(app, headers={"X-History": "1"}))

        def store(day, scope, reverse=False):
            def page(text):
                return dict(started_utc=day, policy=dict(text=text, status="候选正文待核对"))
            items = [dict(path="/a", report=page("different"), consistency={"wording": "different"}),
                     dict(path="/b", report=page("main"), consistency={"wording": "same"})]
            record = signed(dict(page("main"), final_host="example.org", demo=True, page_scope=scope,
                                 pages=items[::-1] if reverse else items))
            return client.post("/history", content=record.body, headers={"X-Review": record.headers["X-Review"]}).json()["id"]

        first = store("2026-01-01", "a")
        later = store("2026-01-02", "a", True)
        wrong = store("2026-01-03", "b")
        path = f"/history/{first}/tasks/page:0:wording"
        self.assertEqual(client.get(path+"/compare/"+later).json()["outcome"], "same")
        self.assertEqual(client.get(path+"/compare/"+wrong).status_code, 422)
        edit = dict(state="active", note="Check terms", revision=0, retest=wrong)
        self.assertEqual(client.put(path, json=edit).status_code, 422)
        edit["retest"] = later
        self.assertEqual(client.put(path, json=edit).json()["state"], "active")
