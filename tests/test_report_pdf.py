"""Only the approved, static client copy goes to the local PDF renderer."""
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from auditor.app import app
from auditor import report_pdf


class ClientPdf(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(TestClient(app))
        self.render = self.enterContext(patch.object(report_pdf, "render_pdf", AsyncMock(return_value=b"%PDF-1.7")))
        self.url = "/export/client-pdf"
        self.headers = {"X-Client-Export": "1"}
        self.data = dict(language="en", content=[["p", {}, ["Customer <A> & B"]]])

    def test_local_copy_is_escaped_and_not_cached(self):
        r = self.client.post(self.url, json=self.data, headers=self.headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(r.headers["content-type"], "application/pdf")
        html = self.render.await_args.args[0]
        self.assertIn("Customer &lt;A&gt; &amp; B", html)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("<script", html)
        self.assertIn("@page clientReportPage", html)

    def test_limits_and_local_request(self):
        c = self.client
        self.assertEqual(c.post(self.url, json=self.data).status_code, 403)
        self.assertEqual(c.post(self.url, json=self.data, headers={**self.headers, "Sec-Fetch-Site":"cross-site"}).status_code, 403)
        self.assertEqual(c.post(self.url, content="text", headers=self.headers).status_code, 415)
        with patch.object(report_pdf, "MAX_EXPORT", 16):
            self.assertEqual(c.post(self.url, json=self.data, headers=self.headers).status_code, 413)
        self.render.assert_not_awaited()

    def test_only_static_report_elements(self):
        for invalid in (["script", {}, []], ["div", {"style": "display:none"}, []],
                        ["img", {"src": "https://example.org/example.jpg"}, []],
                        ["img", {"jpeg": "invalid"}, []], ["i", {"width": "101%"}, []],
                        ["p", {"class": 'x" hidden'}, []], ["a", {}, []], ["td", {}, 3]):
            with self.subTest(element=invalid):
                r = self.client.post(self.url, json=dict(language="en", content=[invalid]), headers=self.headers)
                self.assertEqual(r.status_code, 422)
        self.render.assert_not_awaited()

    def test_browser_unavailable(self):
        self.render.side_effect = OSError("failed to start browser")
        r = self.client.post(self.url, json=self.data, headers=self.headers)
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("failed to start browser", r.text)
