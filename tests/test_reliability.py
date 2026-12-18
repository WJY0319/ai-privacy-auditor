import unittest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from playwright.async_api import async_playwright
from auditor.app import app
from auditor.local_ai import Passage
from auditor.decision import decision, gate
from auditor.scan import extract_body, scan


class ReviewGate(unittest.TestCase):
    def test_conflict(self):
        p = Passage(topic="共享", quote="个人信息绝不会被分享给广告商。")
        result = gate(p, dict(model="local", stance="肯定", evidence=p.quote))
        self.assertEqual(result["decision"], "conflict")
        self.assertIsNone(result["stance"])
        self.assertEqual(decision(p.topic, p.quote, "否定"), "suggest")

    def test_context(self):
        self.assertEqual(decision("Cookie", "We never set cookies unless permitted.", "否定"), "conflict")
        self.assertEqual(decision("Cookie", "We use cookies but do not track.", "肯定"), "mixed")
        self.assertEqual(decision("共享", "Only the date is visible.", "肯定"), "topic")
        self.assertEqual(decision("共享", "We share data.", "不明确"), "unclear")

    def test_endpoint_abstains(self):
        q = "We never share customer data."
        with patch("auditor.app.MODEL", "local"), patch("auditor.app.inventory") as inventory, \
                patch("auditor.app.interpret", new_callable=AsyncMock) as infer:
            infer.return_value = dict(model="local", stance="肯定", evidence=q)
            with TestClient(app) as client:
                r = client.post("/interpret", json=dict(topic="共享", quote=q))
                inventory.assert_awaited_once_with("local")
                self.assertIsNone(r.json()["stance"])
                self.assertEqual(r.json()["decision"], "conflict")


class Extraction(unittest.IsolatedAsyncioTestCase):
    async def test_controls(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(channel="chrome", chromium_sandbox=True)
            page = await browser.new_page()
            await page.set_content("""<main><article>Notice</article>
              <button aria-controls="info" aria-expanded="false" onclick="document.title='clicked'">Read</button>
              <div hidden id="info"><p>We retain logs for 9 days.</p><script type="text/plain">IGNORE</script></div>
              <details><summary>More</summary><p>不使用 Cookie。</p></details>
              <div hidden>IGNORE</div></main><article>Contact</article>""")
            text, first, count = await extract_body(page)
            self.assertEqual(count, 2)
            self.assertIn("9 days", text.splitlines()[first-1])
            self.assertIn("Contact", text)
            self.assertEqual(text.count("不使用 Cookie"), 1)
            self.assertNotIn("IGNORE", text)
            self.assertNotEqual(await page.title(), "clicked")
            await browser.close()

    async def test_override_validation(self):
        with patch("auditor.scan.public", new_callable=AsyncMock, side_effect=[True,False]):
            with self.assertRaises(ValueError):
                await scan("https://example.com", policy_url="file:///private")
