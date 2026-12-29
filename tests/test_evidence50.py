import json
import unittest
from unittest.mock import patch

from auditor.app import finish
from auditor.compare import compare
from auditor.policy import analyze
from auditor.portfolio import evidence
from auditor.scan import DEMO, PAGES, scan
from auditor.services import classify, request_role
from benchmarks import evidence50


def result(text, attempts, version="1.4.0"):
    return finish(dict(third_party_attempts=attempts, cookies=[], services=classify(attempts, version),
                       policy=dict(text=text, **analyze(text))), [])


class Evidence(unittest.TestCase):
    def test_targeted_cases(self):
        self.assertFalse(evidence50.evaluate("1.4.0")["errors"])
        self.assertGreater(evidence50.evaluate("1.3.0")["fp"], 0)

    def test_scope_references_and_historical_rules(self):
        attempts = [dict(host="www.google-analytics.com", count=1, type="fetch", role="events")]
        for body in ["For visitors in Australia:\n\nWe never use analytics.",
                     "针对儿童：\n我们不使用访问分析。"]:
            report = result(body, attempts)
            ref = report["comparison"]["rows"][0]["citations"][0]
            self.assertEqual((ref["wording"], ref["exception"]["line"]), ("mixed", 1))
            self.assertEqual(report["overview"][0]["exception_line"], 1)
            self.assertEqual(body.splitlines()[0], ref["exception"]["quote"])
            self.assertEqual(result(body, attempts, "1.3.0")["comparison"]["rows"][0]["status"], "潜在差异，需核实")
        for body in ["We never use analytics. If you have questions, contact us.",
                     "我们不使用访问分析。如果您需要帮助，请联系我们。"]:
            self.assertEqual(result(body, attempts)["comparison"]["rows"][0]["status"], "潜在差异，需核实")

    def test_vendor_scope_and_cookie_boundaries(self):
        items = [dict(host="gateway.umami.is", count=1, type="fetch", role="events")]
        report = result("We use Adobe Analytics. We never use Umami.", items)
        refs = report["comparison"]["rows"][0]["citations"]
        self.assertEqual([r["quote"] for r in refs], ["We never use Umami."])
        self.assertEqual(refs[0]["scope"], "named")
        self.assertIsNone(classify(items, "1.3.0")["hosts"][0]["service"])
        for text, expected in [("我们不使用Cookie。", "潜在差异，需核实"), ("We use Cookiebot.", "所分析文本未匹配")]:
            report = result(text, [])
            report["cookies"] = [{"name":"theme"}]
            self.assertEqual(compare(report)["rows"][0]["status"], expected)

    def test_mixed_host_distinguishes_event_and_blocked_attempt(self):
        attempts = [dict(host="plausible.io", type="script", count=1, role="asset"),
                    dict(host="plausible.io", type="fetch", count=1, role="events", blocked_by_guard=True)]
        report = result("We never use analytics.", attempts)
        row = report["comparison"]["rows"][0]
        self.assertEqual(row["requests"], [0, 1])
        self.assertEqual(row["event_requests"], [1])
        self.assertEqual(evidence(report)["row:0"]["blocked"], ["R2"])
        self.assertEqual(result("We never use analytics.", attempts[:1])["comparison"]["rows"][0]["status"], "用途待核实")
        self.assertEqual(request_role("plausible.io", "/api/eventual", "POST", "fetch"), "sdk_api")
        self.assertEqual(request_role("gateway.umami.is.example.org", "/api/send", "POST", "fetch"), "")

    def test_ad_script_alone_does_not_indicate_ad_delivery(self):
        record = dict(host="googleads.g.doubleclick.net", type="script", count=1)
        self.assertEqual(result("We do not use advertising.", [record])["comparison"]["rows"][0]["status"], "用途待核实")


class BrowserEvidence(unittest.IsolatedAsyncioTestCase):
    async def test_local_demo_preserves_roles_without_private_urls(self):
        page = PAGES[DEMO] + """<script src="https://plausible.io/js/script.js?token=private123"></script>
            <script>fetch('https://plausible.io/api/event?token=private456',
              {method:'POST',mode:'no-cors',body:'private789'})</script>"""
        with patch.dict(PAGES, {DEMO:page}):
            report = finish(await scan("", demo=True), [])
        rows = report["third_party_attempts"]
        self.assertNotIn("private", json.dumps(rows))
        item = next(h for h in report["services"]["hosts"] if h["host"]=="plausible.io")
        self.assertEqual({rows[i]["role"] for i in item["request_indices"]}, {"asset","events"})
        self.assertEqual([rows[i]["type"] for i in item["event_indices"]], ["fetch"])

    async def test_guard_confirms_block_and_excludes_policy_requests(self):
        from playwright.async_api import Route
        from unittest.mock import AsyncMock

        async def local_page(route):
            self.assertEqual(route.request.method, "GET")
            self.assertIn(route.request.url, (DEMO, DEMO+"privacy"))
            body = PAGES[DEMO+"privacy"].split("<img")[0] if route.request.url.endswith("privacy") else (
                '<main>Local browser test <a href="/privacy">Privacy Policy</a></main>')
            host = "gateway.umami.is" if route.request.url.endswith("privacy") else "plausible.io"
            path = "/api/send" if host == "gateway.umami.is" else "/api/event"
            body += f"""<script>fetch('https://{host}{path}?private=abc',
                {{method:'POST',mode:'no-cors',body:'sensitive'}}).catch(()=>{{}})</script>"""
            await route.fulfill(content_type="text/html", body=body)
        with patch("auditor.scan.public", AsyncMock(return_value=True)), patch.object(Route, "continue_", local_page):
            report = await scan(DEMO, policy_url=DEMO+"privacy")
        self.assertEqual(report["third_party_attempts"], [dict(host="plausible.io", type="fetch",
                          role="events", blocked_by_guard=True, count=1)])
