"""Offline regression fixtures; these are not population accuracy estimates."""
import unittest
from playwright.async_api import async_playwright

from auditor.discovery import choose, discover
from auditor.scan import browser_channel, extract_body
from auditor.services import classify
from auditor.signals import consistency, preference, purpose


class Cases(unittest.TestCase):
    def test_names(self):
        for kind, names in {
            "analytics": ["_ga", "_ga_12345ABC", "_clck", "_clsk", "_pk_id.1.abcd"],
            "marketing": ["_fbp", "_gcl_au", "_ttp"],
            "preferences": ["CookieConsent", "OptanonConsent"],
            "security": ["__cf_bm", "XSRF-TOKEN"],
            "unknown": ["_ga_other", "_ga_test_cookie", "GA", "sid", "theme", "_fbp2", "_clck "],
        }.items():
            for name in names:
                with self.subTest(name=name):
                    self.assertEqual(purpose(name), kind)

    def test_service_versions(self):
        for host in ["www.clarity.ms", "cdn.cookielaw.org", "consent.cookiebot.com"]:
            requests = [dict(host=host, count=1), dict(host=host+".example.net", count=1)]
            self.assertIsNone(classify(requests, "1.0.0")["hosts"][0]["service"])
            exact, other = classify(requests)["hosts"]
            self.assertTrue(exact["service"])
            self.assertIsNone(other["service"])

    def test_editorial_privacy_title(self):
        news = dict(label="Une enquête de l’Agence Privacy", url="https://example.org/news")
        notice = dict(label="DONNÉES PERSONNELLES", url="https://example.org/data", footer=True)
        self.assertEqual(choose([news], "example.org"), (None, False))
        self.assertEqual(choose([news, notice], "example.org"), (notice["url"], False))

    def test_language_and_decoys(self):
        for label in ["Datenschutzerklärung", "Politique de confidentialité",
                      "Política de privacidad", "プライバシーポリシー", "개인정보 처리방침"]:
            target = "https://example.org/legal"
            links = [dict(label="Your Privacy Choices", url="https://example.org/privacy"),
                     dict(label=label, url=target)]
            self.assertEqual(choose(links, "example.org"), (target, False))
        self.assertEqual(choose([dict(label="Privacy Settings", url="https://example.org/privacy")],
                                "example.org"), (None, False))


class BrowserSignals(unittest.IsolatedAsyncioTestCase):
    async def test_delayed_footer_and_preferences(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(channel=browser_channel(), chromium_sandbox=True)
            try:
                page = await browser.new_page()
                await page.set_content("""<a href="#">Privacy Policy</a><footer></footer>
                  <script>setTimeout(()=>document.querySelector('footer').innerHTML=
                  '<a href="https://example.org/legal" title="Datenschutz">Info</a>',150)</script>""")
                self.assertEqual(await discover(page, "example.org"), ("https://example.org/legal", False))
                await page.set_content("""<main><x-policy></x-policy></main><script>
                    document.querySelector('x-policy').attachShadow({mode:'open'}).innerHTML=
                    '<p>Visible policy</p><p hidden>Hidden</p><p style="visibility:hidden">Private</p>'
                    </script>""")
                self.assertEqual((await extract_body(page))[0], "Visible policy")
                self.assertEqual(consistency("reject", await preference(page)), "unknown")
                await page.evaluate("""window.Cookiebot={hasResponse:false, consent:{
                  preferences:false, statistics:false, marketing:false, stamp:'never export'}}""")
                self.assertIsNone(await preference(page))
                await page.evaluate("Cookiebot.hasResponse=true")
                flags = await preference(page)
                self.assertEqual(set(flags), {"preferences", "statistics", "marketing"})
                self.assertEqual(consistency("reject", flags), "consistent")
                await page.evaluate("Cookiebot.consent.statistics=true")
                for choice in ["accept", "reject"]:
                    self.assertEqual(consistency(choice, await preference(page)), "review")
                await page.evaluate("Cookiebot.consent.marketing='false'")
                self.assertIsNone(await preference(page))
            finally:
                await browser.close()
