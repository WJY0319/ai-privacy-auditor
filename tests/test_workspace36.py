import asyncio
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import uvicorn
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from auditor.app import app


class Workspace(unittest.TestCase):
    def test_progress_is_private_and_cleared(self):
        entered, release = threading.Event(), threading.Event()

        async def scan(*args, **kwargs):
            if kwargs.get("demo_path"):
                entered.set()
                await asyncio.to_thread(release.wait, 5)
                raise ValueError
            return {}

        headers = {"X-Audit-Token": "a"*32}
        with TestClient(app) as client, patch("auditor.app.scan", scan), patch("auditor.app.finish", lambda r, j: r):
            result = []
            thread = threading.Thread(target=lambda: result.append(client.post(
                "/audit", headers=headers, json={"demo": True, "paths": ["/about"]})))
            thread.start()
            try:
                self.assertTrue(entered.wait(3))
                self.assertEqual(client.get("/audit/progress").status_code, 404)
                self.assertEqual(client.get("/audit/progress", headers=headers).json(), {"index": 1, "stage": "start"})
            finally:
                release.set()
                thread.join(5)
            self.assertEqual(result[0].status_code, 200)
            self.assertEqual(client.get("/audit/progress", headers=headers).status_code, 404)

    def test_batch_and_preference(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch("auditor.history.DB", Path(temp)/"local.db"))
        self.enterContext(patch("auditor.projects.public", AsyncMock(return_value=True)))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            thread = threading.Thread(target=server.run, kwargs={"sockets":[sock]}, daemon=True)
            thread.start()
            try:
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(.05)
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel="chrome", chromium_sandbox=True)
                    p = browser.new_page(locale="en-US", viewport={"width":375,"height":812})
                    p.set_default_timeout(6000)
                    errors, calls = [], []
                    p.on("pageerror", lambda e: errors.append(str(e)))
                    p.on("dialog", lambda d: d.accept())
                    p.route("**/models", lambda r:r.fulfill(json={"models":["fixture"],"default":""}))
                    p.goto(f"http://127.0.0.1:{sock.getsockname()[1]}")
                    self.assertLess(p.locator("#start").bounding_box()["y"], 760)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    p.click("#advancedTitle")
                    p.click("#batchTitle")
                    p.check("#capture")
                    p.click("#advancedTitle")
                    self.assertIn("Screenshots", p.inner_text("#scopePreview"))
                    sent = []
                    def capture(route):
                        sent.append(route.request.post_data_json)
                        route.fulfill(status=502, json={})
                    p.route("**/audit", capture)
                    p.fill("#url", "https://shop.example.com/")
                    p.click("#advancedTitle")
                    p.click("#manual")
                    p.fill("#policyUrl", "invalid")
                    p.click("#advancedTitle")
                    p.click("#start")
                    self.assertTrue(p.is_visible("#policyUrl"))
                    self.assertFalse(sent)
                    p.fill("#policyUrl", "https://shop.example.com/privacy")
                    p.fill("#paths", "/about")
                    p.uncheck("#form input[value=CN]")
                    p.click("#advancedTitle")
                    p.click("#doc")
                    self.assertNotIn("Screenshots", p.inner_text("#scopePreview"))
                    p.click("#web")
                    p.click("#lang button[aria-pressed=false]")
                    self.assertIn("多页面", p.inner_text("#scopePreview"))
                    p.click("#start")
                    p.wait_for_selector("#status.error")
                    self.assertFalse(p.locator("#advanced").evaluate("e=>e.open"))
                    p.locator("#recovery").get_by_role("button", name="改用政策网址").click()
                    self.assertTrue(p.is_visible("#walkInput"))
                    self.assertEqual(p.input_value("#walkInput"), "https://shop.example.com/privacy")
                    p.keyboard.press("Escape")
                    self.assertEqual(len(sent), 1)
                    self.assertTrue(sent[0]["capture"])
                    self.assertEqual(sent[0]["paths"], ["/about"])
                    self.assertEqual(sent[0]["jurisdictions"], ["AU", "EU"])
                    p.click("#lang button[aria-pressed=false]")
                    p.click("#helpStart")
                    p.click("#tryWeb")
                    self.assertTrue(p.locator("#walkInput").evaluate("n=>n===document.activeElement"))
                    self.assertEqual(p.input_value("#walkInput"), p.input_value("#url"))
                    p.keyboard.press("Escape")
                    self.assertTrue(p.is_hidden("#welcome"))
                    p.click("#settingsTitle")
                    p.click("#aiTitle")
                    p.select_option("#modelChoice","fixture")
                    p.check("#rememberModel")
                    p.reload()
                    p.wait_for_function("document.querySelector('#modelChoice').value==='fixture'")
                    p.click("#tryProject")
                    for i in (1,2):
                        p.fill("#projectName",f"site {i}")
                        p.fill("#projectUrl",f"https://example.org/{i}")
                        p.click("#projectAdd")
                        p.wait_for_function(f"document.querySelectorAll('.pickSite').length=={i}")
                    def visit(route):
                        calls.append(route.request.url)
                        route.fulfill(status=502 if len(calls)==1 else 200,json={})
                    p.route("**/projects/*/run", visit)
                    p.get_by_text("Select visible",exact=True).click()
                    p.click("#runBatch")
                    p.click("#retryBatch")
                    p.wait_for_function("document.querySelector('#batchBar').innerText.includes('Saved 2 / 2')")
                    self.assertEqual(len(calls),3)
                    self.assertEqual(calls[0],calls[2])
                    self.assertNotEqual(calls[0],calls[1])
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    self.assertFalse(errors,errors)
                    browser.close()
            finally:
                server.should_exit=True
                thread.join(5)
