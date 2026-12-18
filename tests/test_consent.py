import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from playwright.async_api import async_playwright

from auditor.app import app
from auditor.consent import measure
from auditor.scan import browser_channel, DEMO


class Recording(unittest.IsolatedAsyncioTestCase):
    async def test_separate_windows(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(channel=browser_channel(), chromium_sandbox=True)
            try:
                for choice in ("accept", "reject"):
                    ctx = await browser.new_context()
                    page = await ctx.new_page()

                    async def fixture(route):
                        if route.request.url == DEMO:
                            return await route.fulfill(content_type="text/html", body="""
                            <button onclick="document.cookie='accept=secret'">accept</button>
                            <button onclick="document.cookie='reject=secret'">reject</button>
                            <script>if(document.cookie.includes('accept'))
                            new Image().src='https://metrics.example.org/x?private'</script>""")
                        await route.fulfill(status=204)

                    await ctx.route("**/*", fixture)
                    before = await measure(page, DEMO)
                    self.assertEqual((before["cookies"], before["total"]), ([], 0))
                    await page.get_by_text(choice).click()
                    after = await measure(page, DEMO, before["host"])
                    self.assertEqual(after["cookies"][0]["name"], choice)
                    self.assertEqual(after["total"], int(choice == "accept"))
                    self.assertNotIn("secret", str(after))
                    self.assertNotIn("private", str(after))
                    await ctx.close()
            finally:
                await browser.close()


class Commands(unittest.TestCase):
    def test_manual_only(self):
        async def fake(url, job):
            job["state"] = "ready"
            await job["event"].wait()
            return dict(manual_choice=job["choice"])

        with patch("auditor.app.consent_run", fake), TestClient(app) as client:
            def command(action, origin="http://testserver"):
                return client.post("/consent", headers={"origin": origin},
                                   json=dict(token="f"*32, action=action))
            self.assertEqual(command("start", "https://example.com").status_code, 403)
            self.assertEqual(command("start").status_code, 200)
            self.assertEqual(command("poll").json()["state"], "ready")
            self.assertEqual(command("reject").status_code, 200)
            self.assertEqual(command("poll").json()["report"]["manual_choice"], "reject")
