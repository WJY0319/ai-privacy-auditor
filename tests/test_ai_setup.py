"""Local setup HTTP contracts. All AI requests and downloads are simulated."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from auditor.app import app
from auditor.local_ai import Passage

HEADERS = {"X-Auditor-Setup": "1", "Origin": "http://testserver"}
MODEL = "qwen3:4b"
INSTALL = {"model": MODEL, "confirmed": True}
SAMPLE = Passage(topic="数据保留", quote="We retain logs for 30 days.")


class SetupAPI(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch("auditor.history.DB", Path(folder) / "history.sqlite3"))
        self.client = self.enterContext(TestClient(app))
        self.analyze = self.enterContext(patch("auditor.ai_setup.analyze"))
        self.installed = self.enterContext(patch("auditor.ai_setup.installed_tags", return_value=set()))
        self.inventory = self.enterContext(patch("auditor.ai_setup.inventory", return_value=[MODEL]))
        self.pull = self.enterContext(patch("auditor.ai_setup.pull"))

    def events(self, model=MODEL):
        response = self.client.post("/ai/pull", headers=HEADERS, json=dict(INSTALL, model=model))
        self.assertEqual(response.status_code, 200)
        self.assertIn("application/x-ndjson", response.headers["content-type"])
        self.assertNotIn("secret", response.text)
        return [json.loads(line) for line in response.iter_lines() if line.strip()]

    def test_device_is_private(self):
        device = dict(system="Darwin", arch="arm64", ram_bytes=16 * 1024**3,
                      free_bytes=None, storage_scope="unknown", recommendation=MODEL,
                      reason="ok", container=False)
        with patch("auditor.ai_setup.profile", return_value=device) as profile:
            for headers in ({}, {"X-Auditor-Setup": "0"}, {**HEADERS, "Sec-Fetch-Site": "cross-site"}):
                self.assertEqual(self.client.get("/ai/device", headers=headers).status_code, 403)
            profile.assert_not_called()
            response = self.client.get("/ai/device", headers={"X-Auditor-Setup": "1"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), device)
            self.assertIn("no-store", response.headers["cache-control"])
        self.analyze.assert_not_called()
        self.installed.assert_not_called()

    def test_mutations_require_origin_and_setup_header(self):
        for route, payload in [("/ai/self-test", {"model": MODEL}), ("/ai/pull", INSTALL)]:
            for headers in ({"Origin": "http://testserver"}, {"X-Auditor-Setup": "1"},
                            {**HEADERS, "Origin": "https://example.org"},
                            {**HEADERS, "Sec-Fetch-Site": "cross-site"}):
                with self.subTest(route=route, headers=headers):
                    r = self.client.post(route, headers=headers, json=payload)
                    self.assertEqual(r.status_code, 403)
            for mime in ("text/plain", "application/octet-stream"):
                r = self.client.post(route, headers={**HEADERS, "Content-Type": mime},
                                     content=json.dumps(payload))
                self.assertIn(r.status_code, (403, 415, 422))
        self.installed.assert_not_called()
        self.pull.assert_not_called()
        self.analyze.assert_not_called()

    def test_only_server_sample_can_be_tested(self):
        r = self.client.post("/ai/self-test", headers=HEADERS,
                             json={"model": MODEL, "quote": "User supplied text"})
        self.assertEqual(r.status_code, 422)
        self.analyze.assert_not_called()
        expected = dict(model=MODEL, decision="suggest", evidence=SAMPLE.quote,
                        stance="肯定", focus="retention")
        for change in ({}, {"decision": "conflict"}, {"focus": "collection"},
                       {"stance": "否定"}, {"evidence": "secret"}):
            with self.subTest(change=change):
                self.analyze.return_value = {**expected, **change}
                r = self.client.post("/ai/self-test", headers=HEADERS, json={"model": MODEL})
                self.assertEqual(r.status_code, 200)
                self.analyze.assert_awaited_with(SAMPLE, MODEL, exact=True)
                data = r.json()
                self.assertEqual(set(data), {"passed", "model", "elapsed_ms"})
                self.assertEqual(data["model"], MODEL)
                self.assertIs(data["passed"], not change)
                self.assertIs(type(data["elapsed_ms"]), int)
                self.assertGreaterEqual(data["elapsed_ms"], 0)

    def test_offline_self_test(self):
        self.analyze.side_effect = httpx.ConnectError("secret")
        r = self.client.post("/ai/self-test", headers=HEADERS, json={"model": MODEL})
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("secret", r.text)

    def test_pull_requires_exact_tag_and_boolean_confirmation(self):
        invalid = [{"model": MODEL}, dict(INSTALL, model="qwen3:4b-cloud"),
                   dict(INSTALL, model="example.org/custom/model")]
        invalid += [dict(INSTALL, confirmed=x) for x in (False, None, 1, "true")]
        for payload in invalid:
            with self.subTest(payload=payload):
                r = self.client.post("/ai/pull", headers=HEADERS, json=payload)
                self.assertEqual(r.status_code, 422)
        self.installed.assert_not_called()
        self.pull.assert_not_called()

    def test_installed_tag_not_replaced(self):
        self.installed.return_value = {MODEL}
        events = self.events()
        self.assertEqual(events[-1]["phase"], "error")
        self.assertEqual(events[-1]["error"], "exists")
        self.pull.assert_not_called()

    def test_stream_verifies_installed_weights(self):
        async def download(model):
            self.installed.assert_awaited()
            yield dict(phase="downloading", layer=1, completed=12, total=18)
            yield dict(phase="done", completed=0, total=0)

        self.pull.side_effect = download
        for model in (MODEL, "qwen2.5:1.5b"):
            self.inventory.return_value = [model]
            events = self.events(model)
            self.pull.assert_called_with(model)
            self.inventory.assert_awaited_with(model)
            self.assertEqual([e["completed"] for e in events if e["phase"] == "downloading"], [12])
            self.assertEqual(events[-1]["phase"], "done")
        self.inventory.side_effect = ValueError("secret")
        events = self.events()
        self.assertEqual(events[-1]["phase"], "error")
        self.assertNotIn("done", [e["phase"] for e in events])

    def test_unavailable_service_never_pulls(self):
        self.installed.side_effect = httpx.ConnectError("secret")
        events = self.events()
        self.assertEqual(events[-1]["phase"], "error")
        self.pull.assert_not_called()
        self.inventory.assert_not_called()

    def test_premature_end_never_succeeds(self):
        async def interrupted(model):
            yield dict(phase="error", error="interrupted", completed=0, total=0)

        self.pull.side_effect = interrupted
        events = self.events()
        self.assertEqual(events[-1]["phase"], "error")
        self.inventory.assert_not_called()


class InventoryAndConcurrency(unittest.IsolatedAsyncioTestCase):
    async def test_aliases_are_protected_and_not_counted_as_local_models(self):
        from auditor.local_ai import installed_tags, inventory

        def tags(request):
            return httpx.Response(200, json={"models": [
                {"name": "registry.ollama.ai/library/QWEN3:4b", "size": 42, "remote_model": "alias"},
                {"name": "empty", "size": 0}, {"name": "bad", "size": True},
                {"name": "fixture", "size": 1234567}
            ]})

        transport = httpx.MockTransport(tags)
        self.assertIn(MODEL, await installed_tags(transport))
        self.assertEqual(await inventory(transport=transport, with_sizes=True), {"fixture": 1234567})

    async def test_second_tab_does_not_queue_another_install(self):
        from auditor.ai_setup import progress, download_slot
        closed = []

        async def download(model):
            try:
                yield dict(phase="starting")
            finally:
                closed.append(model)

        with patch("auditor.ai_setup.installed_tags", return_value=set()), patch("auditor.ai_setup.pull", download):
            first = progress(MODEL)
            self.assertEqual(json.loads(await anext(first))["phase"], "starting")
            try:
                self.assertEqual([json.loads(s)["error"] async for s in progress(MODEL)], ["busy"])
            finally:
                await first.aclose()
        self.assertFalse(download_slot.locked())
        self.assertEqual(closed, [MODEL])
