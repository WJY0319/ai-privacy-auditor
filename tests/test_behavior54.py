import asyncio
import json
import unittest
from unittest.mock import AsyncMock, patch

from playwright.async_api import BrowserType, Route
from auditor.consent import run
from auditor.scan import DEMO
from auditor.services import VERSION, classify, request_role
from tests.test_evidence50 import result
from benchmarks.behavior54 import evaluate


class Behavior(unittest.TestCase):
    def test_event_regression(self):
        self.assertEqual(evaluate(), dict(tp=7, tn=12, fp=0, fn=0))

    def test_routes(self):
        for host, path, method, kind, expected in [
            ("us.i.posthog.com", "/flags/", "POST", "fetch", "init"),
            ("eu.i.posthog.com", "/i/v0/e/", "POST", "xhr", "events"),
            ("us.i.posthog.com", "/i/v0/e/", "OPTIONS", "fetch", "sdk_api"),
            ("us.i.posthog.com", "/i/v0/e/", "POST", "document", "sdk_api"),
            ("us.i.posthog.com", "/flags/extra", "POST", "xhr", "sdk_api"),
            ("cdn.segment.com", "/v1/projects/abc_12/settings", "GET", "xhr", "init"),
            ("cdn.segment.com", "/v1/projects/abc/settings", "GET", "script", "asset"),
            ("cdn.segment.com.evil.org", "/v1/projects/abc/settings", "GET", "xhr", ""),
            ("www.google-analytics.com", "/g/collect", "GET", "document", "sdk_api"),
            ("www.google-analytics.com", "/g/collect", "GET", "image", "events"),
            ("connect.facebook.net", "/en_US/fbevents.js", "GET", "script", "asset"),
        ]:
            with self.subTest(host=host, path=path, kind=kind):
                self.assertEqual(request_role(host, path, method, kind), expected)

    def test_meta_needs_pixel_evidence(self):
        host = "www.facebook.com"
        for query in ("", "id=12", "ev=PageView", "id=12&ev=", "notid=1&ev=page"):
            self.assertFalse(request_role(host, "/tr", "GET", "image", query=query))
        query = "ev=PageView&id=123"
        for path, kind in [("/tr", "document"), ("/tr/x", "image"), ("/share", "image")]:
            self.assertFalse(request_role(host, path, "GET", kind, query=query))
        req = dict(host=host, count=1, type="image")
        event = dict(req, role=request_role(host, "/tr/", "GET", "image", query=query))
        self.assertIsNone(classify([req])["hosts"][0]["service"])
        self.assertIsNone(classify([event], "1.7.0")["hosts"][0]["service"])
        row = result("We never use Meta Pixel.", [req, event], VERSION)["comparison"]["rows"][0]
        self.assertEqual(row["provider"], "Meta")
        self.assertEqual(row["event_requests"], [1])

    def test_setup_does_not_signal_delivery(self):
        req = dict(host="us.i.posthog.com", count=1, type="fetch", role="init", blocked_by_guard=True)
        body = "We never use PostHog."
        row = result(body, [req], VERSION)["comparison"]["rows"][0]
        self.assertEqual((row["endpoint_role"], row["status"]), ("init", "用途待核实"))
        row = result(body, [req, dict(req, role="events")], VERSION)["comparison"]["rows"][0]
        self.assertEqual((row["init_requests"], row["event_requests"]), ([0], [1]))


class OfflineChoice(unittest.IsolatedAsyncioTestCase):
    async def test_distinct_windows_and_abort_evidence(self):
        job = dict(event=asyncio.Event())
        launch = BrowserType.launch
        seen = []
        async def local_launch(engine, **kwargs):
            kwargs["headless"] = True
            browser = await launch(engine, **kwargs)
            seen.append(browser)
            return browser

        async def fixture(route):
            self.assertEqual(route.request.method, "GET")
            if route.request.url != DEMO:
                return await route.fulfill(status=204)
            await route.fulfill(content_type="text/html", body="""
              <script src="https://connect.facebook.net/en_US/fbevents.js"></script>
              <script>
              if(localStorage.rejected){
                window.Cookiebot={hasResponse:true,consent:{preferences:false,statistics:false,marketing:false}}
                fetch('https://cdn.segment.com/v1/projects/PRIVATEKEY/settings',{mode:'no-cors'})
                new Image().src='https://www.facebook.com/tr?id=12345&ev=PageView&secret=PRIVATEVALUE'
                fetch('https://us.i.posthog.com/i/v0/e/',{method:'POST',mode:'no-cors',body:'PRIVATEBODY'}).catch(()=>{})
              }
              </script>""")

        async def user():
            while job.get("state") != "ready":
                await asyncio.sleep(.02)
            page = seen[0].contexts[0].pages[0]
            await page.evaluate("""async () => {
              localStorage.rejected='yes'
              await fetch('https://excluded.example.org/click',{method:'POST',mode:'no-cors'}).catch(()=>{})
              setTimeout(()=>fetch('https://us.i.posthog.com/flags/',{method:'POST',mode:'no-cors'}).catch(()=>{}),250)
            }""")
            job["choice"] = "reject"
            job["event"].set()

        with patch.object(BrowserType, "launch", local_launch), patch.object(Route, "continue_", fixture), \
                patch("auditor.consent.public", AsyncMock(return_value=True)):
            report, _ = await asyncio.wait_for(asyncio.gather(run(DEMO, job), user()), 30)
        self.assertEqual(report["choice_signal"], "consistent")
        self.assertEqual(report["blocked_methods"], {"POST": 3})
        self.assertEqual([r["role"] for r in report["before"]["attempts"]], ["asset"])
        self.assertEqual(report["confirmed"]["attempts"], [
            dict(host="us.i.posthog.com", count=1, type="fetch", role="init", blocked_by_guard=True)])
        after = report["after"]["attempts"]
        self.assertEqual(sorted((r["role"], bool(r.get("blocked_by_guard"))) for r in after),
                         [("asset", False), ("events", False), ("events", True), ("init", False)])
        for marker in ("PRIVATE", "12345", "PageView", "excluded.example.org", "/flags/", "/i/v0/e/"):
            self.assertNotIn(marker, json.dumps(report))
