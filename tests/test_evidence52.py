import unittest
from playwright.async_api import async_playwright

from auditor.compare import compare
from auditor.portfolio import evidence
from auditor.scan import browser_options, extract_body
from auditor.services import VERSION, classify, request_role
from benchmarks.archive51 import DEV, HOLDOUT, FRESH
from benchmarks.archive52 import RESERVED
from tests.test_evidence50 import result


class Confidence(unittest.TestCase):
    def test_split(self):
        self.assertFalse(set(RESERVED) & set(DEV + HOLDOUT + FRESH))

    def test_evidence_quality(self):
        req = dict(host="www.google-analytics.com", type="fetch", role="events", count=1)
        for text, level in [
            ("We use Google Analytics.", "strong"),
            ("We never use analytics.", "moderate"),
            ("We may use GA4.", "limited"),
            ("For children:\nWe never use GA4.", "limited"),
            ("We use GA4. We never use GA4.", "limited"),
            ("We use Optimizely.", "insufficient"),
            ("", "insufficient"),
        ]:
            with self.subTest(text=text):
                report = result(text, [req], VERSION)
                row = report["comparison"]["rows"][0]
                self.assertEqual(row["match_confidence"], level)
                self.assertEqual(evidence(report)["row:0"]["match_confidence"], level)
                report["policy"]["truncated"] = True
                self.assertEqual(compare(report)["rows"][0]["match_confidence"], "insufficient")
                old = result(text, [req], "1.5.0")
                self.assertNotIn("match_confidence", old["comparison"]["rows"][0])

    def test_unknown_ad_route_is_not_event_evidence(self):
        req = dict(host="googleads.g.doubleclick.net", type="image", count=1)
        body = "We never use advertising."
        self.assertEqual(result(body, [req], "1.5.0")["comparison"]["rows"][0]["status"], "潜在差异，需核实")
        self.assertEqual(result(body, [req], VERSION)["comparison"]["rows"][0]["status"], "用途待核实")

    def test_same_category_different_providers(self):
        for host, name in [("trc.taboola.com", "Taboola"), ("ib.adnxs.com", "Xandr"),
                           ("bat.bing.com", "Bing Ads"), ("cdn.optimizely.com", "Optimizely"),
                           ("bam.nr-data.net", "New Relic"), ("ct.pinterest.com", "Pinterest Tag")]:
            attempt = dict(host=host, type="fetch", count=1)
            self.assertEqual(request_role(host, "/unknown", "GET", "fetch"), "sdk_api")
            self.assertIsNone(classify([attempt], "1.5.0")["hosts"][0]["service"])
            self.assertIsNone(classify([dict(attempt, host=host+".example.org")])["hosts"][0]["service"])
            text = f"We never use Criteo. We never use {name}."
            row = result(text, [attempt], VERSION)["comparison"]["rows"][0]
            self.assertEqual([ref["quote"] for ref in row["citations"]], [f"We never use {name}."])
            self.assertEqual(row["match_confidence"], "limited")
            self.assertEqual(row["status"], "用途待核实")
        self.assertIsNone(classify([dict(host="customer.demdex.net", count=1)])["hosts"][0]["service"])


class CleanPolicy(unittest.IsolatedAsyncioTestCase):
    async def test_edge_links_only(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(**browser_options(), chromium_sandbox=True)
            page = await browser.new_page()
            menu = ''.join(f'<div><a href="#">{i} Products</a></div>' for i in range(10))
            content = '<p>' + "We collect only what is necessary. " * 35 + '</p>'
            markup = (menu + '<a href="#">Your privacy choices</a><h1>Privacy</h1>' +
                      content + '<a href="#">5 Products</a>' + content +
                      '<a href="#">撤回同意</a>' + menu)
            await page.set_content(markup)
            body, _, _ = await extract_body(page)
            self.assertNotIn("1 Products", body)
            self.assertEqual(body.count("5 Products"), 1)
            self.assertIn("Your privacy choices", body)
            self.assertIn("撤回同意", body)
            self.assertEqual(await page.locator("a").count(), 23)
            await page.set_content("<main>"+markup+"</main>")
            self.assertIn("1 Products", (await extract_body(page))[0])
            await browser.close()
