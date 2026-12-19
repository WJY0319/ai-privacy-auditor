import asyncio
import json
import unittest
from unittest.mock import patch

import httpx

from auditor.pull import MODELS, MAX_LINE, pull


class Stream(httpx.AsyncByteStream):
    def __init__(self, *parts):
        self.parts = parts
        self.closed = False

    async def __aiter__(self):
        for item in self.parts:
            if isinstance(item, BaseException):
                raise item
            if isinstance(item, asyncio.Event):
                await item.wait()
            else:
                yield item

    async def aclose(self):
        self.closed = True


class Pull(unittest.IsolatedAsyncioTestCase):
    async def collect(self, *parts, status=200):
        stream = Stream(*parts)
        transport = httpx.MockTransport(lambda req: httpx.Response(status, stream=stream))
        events = [event async for event in pull(MODELS[0], transport)]
        self.assertTrue(stream.closed)
        return events

    async def test_progress_and_terminal_cleanup(self):
        stream = Stream(b'{"status":"pulling mani', b'fest"}\r\n\n',
                        b'{"status":"pulling abc","digest":"private","total":100}\n',
                        b'{"status":"pulling abc","digest":"private","total":100,"completed":40}\n'
                        b'{"status":"pulling def","digest":"another","total":10,"completed":2}\n',
                        b'{"status":"verifying sha256 digest"}\n{"status":"writing manifest"}\n',
                        b'{"status":"success","extra":"secret"}\n', asyncio.Event())

        def request(req):
            self.assertEqual(req.method, "POST")
            self.assertEqual(str(req.url), "http://127.0.0.1:11434/api/pull")
            self.assertEqual(json.loads(req.content), {"model": MODELS[0], "stream": True})
            return httpx.Response(200, stream=stream)

        with patch.dict("os.environ", AUDITOR_OLLAMA="local"):
            events = []
            async with asyncio.timeout(2):
                async for event in pull(MODELS[0], httpx.MockTransport(request)):
                    events.append(event)
                    if event["phase"] == "done":
                        self.assertTrue(stream.closed)
        self.assertEqual([e["phase"] for e in events],
                         ["starting", "downloading", "downloading", "downloading",
                          "verifying", "finishing", "done"])
        self.assertEqual([(e["layer"], e["completed"], e["total"]) for e in events[1:4]],
                         [(1, 0, 100), (1, 40, 100), (2, 2, 10)])
        for forbidden in ("secret", "private", "another"):
            self.assertNotIn(forbidden, str(events))
        self.assertEqual((await self.collect(b'{"status":"success"}'))[-1]["phase"], "done")

    async def test_fail_closed(self):
        for body, error in [
            (b"", "interrupted"), (b'{"status":"pulling manifest"}\n', "interrupted"),
            (b'{"error":"secret"}\n{"status":"success"}', "failed"),
            (b'{"status":"success","error":"secret"}', "failed"),
            (b'{"status":', "invalid"), (b'[]', "invalid"),
            (b'{"status":"pulling abc","total":true}', "invalid"),
            (b'{"status":"pulling abc","total":5,"completed":6}', "invalid"),
            (b"x" * (MAX_LINE + 1), "invalid"),
            (httpx.ReadTimeout("secret"), "timeout"),
            (httpx.ReadError("secret"), "interrupted"),
        ]:
            with self.subTest(error=error):
                events = await self.collect(body)
                self.assertEqual(events[-1], dict(phase="error", error=error, total=0, completed=0))
                self.assertNotIn("secret", str(events))
        self.assertEqual((await self.collect(b"secret", status=500))[0]["error"], "failed")

    async def test_model_allowlist_and_redirect(self):
        def forbidden(req):
            self.fail("unapproved tag requested")

        for tag in ("", "qwen3:4b-cloud", "other.host/model", "qwen3:4b "):
            events = [e async for e in pull(tag, httpx.MockTransport(forbidden))]
            self.assertEqual(events[0]["error"], "model")

        def redirect(req):
            self.assertEqual(req.url.host, "host.docker.internal")
            return httpx.Response(307, headers={"Location": "https://example.org/secret"})

        with patch.dict("os.environ", AUDITOR_OLLAMA="host"):
            events = [e async for e in pull(MODELS[1], httpx.MockTransport(redirect))]
            self.assertEqual(events[0]["error"], "failed")

    async def test_offline_and_nonfatal_cleanup(self):
        def offline(req):
            raise httpx.ConnectError("private network detail")

        events = [e async for e in pull(MODELS[1], httpx.MockTransport(offline))]
        self.assertEqual(events, [dict(phase="error", completed=0, total=0, error="offline")])
        events = await self.collect(b"""{"status":"couldn't remove unused layers: secret"}
{"status":"success"}""")
        self.assertEqual([e["phase"] for e in events], ["finishing", "done"])
        self.assertNotIn("secret", str(events))

    async def test_cancellation_closes_stream(self):
        for cancel in (False, True):
            stream = Stream(b'{"status":"pulling manifest"}\n', asyncio.Event())
            transport = httpx.MockTransport(lambda req: httpx.Response(200, stream=stream))
            source = pull(MODELS[0], transport)
            self.assertEqual((await anext(source))["phase"], "starting")
            if cancel:
                task = asyncio.create_task(anext(source))
                await asyncio.sleep(0)
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            else:
                await source.aclose()
            self.assertTrue(stream.closed)
