import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from playwright.async_api import BrowserType

from auditor.app import app
from auditor.consent import review_stages, run


class Scope(unittest.TestCase):
    def test_bad_scope_never_starts(self):
        with TestClient(app) as client:
            for path in ("//external.example", "/../admin", "/?secret=1", "/home", "/x#fragment", "/%2e%2e"):
                response = client.post("/consent", headers={"origin": "http://testserver"},
                                       json=dict(url="https://example.org/home", action="start",
                                                 token="a"*32, follow_path=path))
                self.assertEqual(response.status_code, 422)

    def test_missing_data_not_counted_as_rejection(self):
        unknown = dict(cookiebot=None, attempts=[])
        report = dict(after=unknown, delayed=dict(error="unavailable"), revisit=dict(unknown))
        tasks = review_stages(report)
        self.assertEqual([t["code"] for t in tasks], ["unknown", "incomplete", "unknown"])


class Follow(unittest.IsolatedAsyncioTestCase):
    async def test_delay_and_cross_page(self):
        await self.exercise("/other")

    async def test_redirect_keeps_revisit(self):
        await self.exercise("/redirect")

    async def exercise(self, path):
        visits = []
        class Site(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                visits.append(self.path)
                if self.path == "/redirect":
                    self.send_response(302)
                    self.send_header("Location", "/not-approved")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"""<main>Example</main><script>
                    if(localStorage.rejected){
                      const other=location.pathname==='/other'
                      window.Cookiebot={hasResponse:true,consent:{preferences:false,statistics:other,marketing:false}}
                      if(sessionStorage.initial){
                        setTimeout(()=>{
                          document.cookie='_ga=PRIVATE'
                          fetch('https://plausible.io/api/event?token=PRIVATE',{method:'POST',mode:'no-cors',body:'PRIVATE'}).catch(()=>{})
                        },2400)
                      } else if(!other) {
                        fetch('https://us.i.posthog.com/flags/',{method:'POST',mode:'no-cors'}).catch(()=>{})
                      }
                    }
                </script>""")

        server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/"
        launched = []
        original = BrowserType.launch

        async def open_browser(engine, **kwargs):
            kwargs["headless"] = True
            browser = await original(engine, **kwargs)
            launched.append(browser)
            return browser

        async def local_only(target):
            return urlsplit(target).hostname == "127.0.0.1"

        job = dict(event=asyncio.Event(), extended=True, follow_path=path)
        async def user():
            while job.get("state") != "ready":
                await asyncio.sleep(.02)
            await launched[0].contexts[0].pages[0].evaluate("localStorage.rejected='yes';sessionStorage.initial='yes'")
            job["choice"] = "reject"
            job["event"].set()

        with patch.object(BrowserType, "launch", open_browser), patch("auditor.consent.public", local_only), \
                patch("auditor.consent.DELAY_MS", 1300 if path == "/redirect" else 8000):
            report, _ = await asyncio.wait_for(asyncio.gather(run(url, job), user()), 38)
        self.assertNotIn("PRIVATE", json.dumps(report))
        self.assertNotIn("/not-approved", visits)
        self.assertEqual(report["after"]["attempts"], [])
        self.assertEqual(report["delayed"]["attempts"][0]["role"], "events")
        self.assertEqual(report["revisit"]["signal"], "consistent")
        self.assertEqual(report["revisit"]["attempts"][0]["role"], "init")
        tasks = {x["code"]: x["evidence"] for x in report["technical_checks"]}
        self.assertEqual(tasks["guard"], ["D1"])
        self.assertEqual(tasks["cookie"], ["DK1"])
        if path == "/other":
            self.assertEqual(tasks["changed"], ["D", "P"])
        else:
            self.assertEqual(tasks["incomplete"], ["P"])
