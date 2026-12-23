import asyncio
import threading
import unittest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from auditor.access import AccessError, challenge
from auditor.app import app
from auditor.scan import scan, DEMO


class Access(unittest.TestCase):
    def test_rate_stop(self):
        with TestClient(app) as c, patch("auditor.app.scan", side_effect=AccessError("http_429")) as mocked:
            response = c.post("/audit", json={"url": "https://example.org", "paths":["/a"]})
            self.assertEqual(response.json()["detail"], "http_429")
            self.assertEqual(mocked.await_count, 1)

    def test_partial(self):
        async def limited(*args, **kwargs):
            if kwargs.get("demo_path") == "/pricing":
                raise AccessError("http_429")
            return await scan(*args, **kwargs)

        with TestClient(app) as c, patch("auditor.app.scan", limited):
            data = c.post("/audit", json={"demo":True, "paths":["/pricing","/support"]}).json()
            self.assertTrue(data["partial"])
            self.assertTrue(data["cookies"])
            self.assertEqual([i["error"] for i in data["pages"]], ["http_429","rate_skipped"])

    def test_confirmation_is_scoped(self):
        ready = threading.Event()
        async def waiting(*args, **kwargs):
            class Page:
                def is_closed(self):
                    return False
            ready.set()
            await kwargs["assist"](Page())
            raise AccessError("challenge")
        with TestClient(app) as c, patch("auditor.app.scan", waiting):
            headers = {"X-Audit-Token":"a"*32}
            result = []
            th = threading.Thread(target=lambda:result.append(c.post("/audit",headers=headers,
                json={"url":DEMO,"assisted":True})))
            th.start()
            self.assertTrue(ready.wait(3))
            self.assertEqual(c.get("/audit/progress",headers=headers).json()["stage"],"manual")
            self.assertEqual(c.post("/audit/confirm").status_code,409)
            self.assertEqual(c.post("/audit/confirm",headers={**headers,"Sec-Fetch-Site":"cross-site"}).status_code,403)
            self.assertEqual(c.post("/audit/confirm",headers=headers).status_code,200)
            th.join(4)
            self.assertEqual(result[0].json()["detail"],"challenge")
            self.assertEqual(c.post("/audit/confirm",headers=headers).status_code,409)

    def test_policy_only(self):
        async def notice(*args, **kwargs):
            return await scan(DEMO, demo=True, demo_path="/about", policy_only=True)
        with TestClient(app) as c, patch("auditor.app.scan", notice):
            data=c.post("/audit", json={"url":DEMO, "policy_only":True}).json()
            self.assertEqual(data["mode"],"notice")
            self.assertFalse(data["observations_available"])
            self.assertTrue(data["partial"])
            self.assertNotIn("page_scope", data)
            self.assertFalse(data["cookies"] or data["third_party_attempts"])

    def test_challenge_titles(self):
        for title, expected in [("Just a moment...",True),("Access denied",True),("Privacy notice",False)]:
            page = AsyncMock()
            page.evaluate.return_value=[title,""]
            self.assertEqual(asyncio.run(challenge(page)),expected)
