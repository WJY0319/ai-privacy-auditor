"""Exercise the shipped workspace against an in-process server with synthetic evidence."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

from auditor import history, projects
from auditor.app import app
from tests.test_history import sample


class ClientFlow(unittest.TestCase):
    def test_authorize_review_print(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(history, "DB", Path(tmp) / "history.sqlite3"))
        self.enterContext(patch.object(projects, "public", AsyncMock(return_value=True)))
        report = sample("We never use analytics.")
        report["comparison"] = {"rows": [dict(topic="访问分析", status="潜在差异，需核实",
                                             observed="metrics.example.net", requests=[0],
                                             citations=[dict(line=1, quote=report["policy"]["text"])])]}
        report["third_party_attempts"] = [dict(host="metrics.example.net", count=1, type="image")]
        scan = self.enterContext(patch.object(projects, "scan", AsyncMock(return_value=report)))
        self.enterContext(patch("auditor.app.finish", lambda d, regions: d))
        client = self.enterContext(TestClient(app))
        pw = self.enterContext(sync_playwright())
        browser = pw.chromium.launch(channel="chrome", chromium_sandbox=True)
        self.addCleanup(browser.close)
        page = browser.new_page(locale="en-US")
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))

        def route_local(route):
            request = route.request
            url = urlsplit(request.url)
            if url.netloc != "testserver":
                return route.abort()
            if url.path in ("/models", "/ai/device"):
                return route.fulfill(status=503, json={})
            headers = {k: v for k, v in request.headers.items() if k in ("content-type", "x-history")}
            r = client.request(request.method, url.path, headers=headers, content=request.post_data_buffer)
            route.fulfill(status=r.status_code, body=r.content, content_type=r.headers.get("content-type", "text/plain"))

        page.route("**/*", route_local)
        page.goto("http://testserver/")
        page.click("#tryProject")
        page.click("#clientDesk summary")
        page.locator("#clientDesk input").first.fill("Demo practice")
        page.click("#clientDesk form button")
        page.wait_for_selector("#projectName:focus")
        page.fill("#projectName", "Storefront")
        page.fill("#projectUrl", "https://example.org/")
        page.click("#projectAdd")
        page.wait_for_selector(".projectCard .governForm[open] input:focus")
        fields = page.locator(".projectCard .governForm input")
        for index, value in enumerate(("Internal-040", "2001-01-01", "2099-01-01")):
            fields.nth(index).fill(value)
        fields.nth(3).check()
        page.click(".projectCard .governForm button")
        page.wait_for_selector(".projectTools button:focus")
        scan.assert_not_called()
        page.click(".projectTools button:focus")
        page.wait_for_selector(".latestReport:focus")
        scan.assert_awaited_once_with("https://example.org/", restrict_origin=True)
        page.set_viewport_size({"width": 390, "height": 840})
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        for language in ("en", "zh"):
            if language == "zh":
                page.click("#lang button[aria-pressed=false]")
            with page.expect_popup() as opened:
                page.click("#clientPDF")
            preview = opened.value
            preview.wait_for_selector(".entryHeading")
            self.assertIn("R1", preview.inner_text("body"))
            self.assertEqual(preview.locator(".coverBand").count(), 1)
            self.assertEqual(preview.locator(".chartPair > div").count(), 2)
            self.assertGreater(preview.locator(".followUp tbody tr").count(), 0)
            self.assertNotIn("Internal-040", preview.inner_text("body"))
            pdf = PdfReader(io.BytesIO(preview.pdf(prefer_css_page_size=True, print_background=True)))
            self.assertGreaterEqual(len(pdf.pages), 2)
            self.assertIn("GDPR", "".join(p.extract_text() for p in pdf.pages))
            preview.close()
        self.assertFalse(errors)
