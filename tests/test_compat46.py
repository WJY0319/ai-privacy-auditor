import unittest
from types import SimpleNamespace
from unittest.mock import patch

from playwright.async_api import async_playwright

from auditor.access import AccessError, check_document, reason, response_issue
from auditor.discovery import choose, discover
from auditor.scan import DEMO, PAGES, browser_options, policy_body, scan
from benchmarks.quality46 import evaluate


class Compatibility(unittest.IsolatedAsyncioTestCase):
    def test_candidates(self):
        self.assertEqual(evaluate()["errors"], [])
        vendor = dict(label="Privacy Policy", url="https://policies.google.com/privacy")
        local = dict(label="Privacy", url="https://example.org/privacy")
        self.assertEqual(choose([vendor], "example.org"), (None, False))
        self.assertEqual(choose([vendor], "www.google.com")[0], vendor["url"])
        other = dict(label="Privacy Policy", url="https://other.org/privacy")
        self.assertEqual(choose([other, local], "example.org")[0], local["url"])

    def test_diagnostics(self):
        for status, mime, expected in [(200, "application/pdf", "pdf_link"),
                                       (429, "text/html", "http_429"),
                                       (200, "image/png", "not_document"),
                                       (200, "text/html;charset=utf-8", None)]:
            self.assertEqual(response_issue(SimpleNamespace(status=status, headers={"content-type": mime})), expected)
        self.assertEqual(reason(Exception("ERR_TOO_MANY_REDIRECTS")), "redirect_loop")

    async def test_delayed_and_error_pages(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(**browser_options(), chromium_sandbox=True)
            page = await browser.new_page()
            await page.set_content("""<main>Privacy Policy<br>Loading…</main>
                <footer><a href="https://example.org/legal"><img alt="Privacy Policy"></a></footer>
                <script>setTimeout(()=>document.querySelector("main").textContent=
                "We record page not found errors for maintenance.",650)</script>""")
            self.assertEqual((await discover(page, "example.org"))[0], "https://example.org/legal")
            self.assertIn("We record", (await policy_body(page))[0])
            for heading, code in [("Page not found", "not_found"), ("网站维护中", "unavailable"),
                                  ("Are you a robot?", "challenge")]:
                await page.set_content(f"<h1>{heading}</h1>")
                with self.assertRaisesRegex(AccessError, code):
                    await check_document(page)
            await browser.close()

    async def test_policy_failure_keeps_observations(self):
        with patch.dict(PAGES, {DEMO+"privacy": "<title>404 - Page not found</title><main>We never use cookies.</main>"}):
            report = await scan(DEMO, demo=True)
        self.assertTrue(report["cookies"] and report["third_party_attempts"])
        self.assertEqual(report["policy"]["error"], "not_found")
        self.assertNotIn("text", report["policy"])

    async def test_dns_failure_does_not_allow_a_request(self):
        import asyncio
        import socket
        from auditor.scan import public
        with patch.object(asyncio.get_running_loop(), "getaddrinfo", side_effect=socket.gaierror()):
            self.assertFalse(await public("https://example.org"))
            with self.assertRaisesRegex(AccessError, "dns"):
                await scan("https://example.org")

    async def test_hash_notice_must_change_the_document(self):
        home = '<main>Store description</main><a href="#/privacy-policy">More</a>'
        for script, expected in [("", False), ("""<script>
          if(location.hash) setTimeout(()=>document.querySelector("main").textContent="We retain data for 15 days.", 1900)
        </script>""", True)]:
            with patch.dict(PAGES, {DEMO: home + script}):
                policy = (await scan("", demo=True))["policy"]
            if expected:
                self.assertEqual(policy["text"], "We retain data for 15 days.")
            else:
                self.assertEqual(policy["error"], "inline_notice")

    async def test_labelled_link_beats_inline_trigger(self):
        home = """<a href="#privacy">Privacy policy</a>
          <footer><span id="a">Privacy</span><span id="b">notice</span>
          <a href="/legal" aria-labelledby="a b">More</a></footer>"""
        with patch.dict(PAGES, {DEMO: home, DEMO+"legal": "<main>We process visitor data.</main>"}):
            policy = (await scan("", demo=True))["policy"]
        self.assertEqual(policy["source"], DEMO+"legal")
