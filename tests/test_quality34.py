import unittest

from playwright.async_api import async_playwright

from auditor.brief import overview
from auditor.scan import browser_channel, extract_body, SHELL
from benchmarks import quality34, probes34


class Wording(unittest.TestCase):
    def test_development_and_additional_cases(self):
        for suite in (quality34, probes34):
            self.assertFalse(suite.evaluate("3.4.0")["errors"])
            self.assertGreater(suite.evaluate("3.3.0")["fp"], 0)
            self.assertGreater(suite.evaluate("3.3.0")["fn"], 0)

    def test_qualified_excerpt(self):
        p = {"text": "We never use analytics.\n\n• Except for billing."}
        item = overview(dict(version="3.4.0", policy=p))[0]
        self.assertEqual(item["exception_line"], 3)
        self.assertNotIn("exception_line", overview(dict(version="3.3.0", policy=p))[0])
        self.assertTrue(SHELL.fullmatch("Loading…"))
        self.assertFalse(SHELL.fullmatch("Loading your data requires permission."))


class Components(unittest.IsolatedAsyncioTestCase):
    async def test_tabs_and_mixed_shadow_content(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(channel=browser_channel(), chromium_sandbox=True)
            try:
                page = await browser.new_page()
                await page.set_content("""<main><h1>Privacy notice</h1><x-info></x-info>
                    <button role="tab" id="ret" aria-selected="false" aria-controls="panel">Retention</button>
                    <section hidden role="tabpanel" aria-labelledby="ret" id="panel">
                    <p>Records expire in 90 days.</p><form>SECRET</form></section>
                    <button role="tab" aria-selected="false" aria-controls="decoy">Settings</button>
                    <div hidden id="decoy">UNRELATED</div></main>
                    <script>document.querySelector('x-info').attachShadow({mode:'open'}).innerHTML=
                    '<p>We collect email addresses.</p><p hidden>HIDDEN</p>'</script>""")
                text, first, count = await extract_body(page)
                self.assertEqual(count, 1)
                self.assertEqual(text.splitlines()[first-1], "Records expire in 90 days.")
                self.assertEqual(text.count("We collect email addresses."), 1)
                self.assertNotRegex(text, "SECRET|UNRELATED|HIDDEN")
            finally:
                await browser.close()
