"""Fresh desktop session per choice. Never automate a consent click."""
import asyncio
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlsplit

from playwright.async_api import async_playwright
from .signals import purpose, preference, consistency
from .scan import browser_options, public, RequestWindow
from .services import VERSION


async def measure(page, url, expected=None, *, window=None, confirmed=False):
    window = window or RequestWindow()
    page.on("request", window.observe)
    try:
        if confirmed:
            await page.wait_for_timeout(1000)
        else:
            response = await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            if not response or not response.ok:
                raise ValueError
            await page.wait_for_timeout(2000)
        host = urlsplit(page.url).hostname
        if not host or expected and host != expected:
            raise ValueError
    finally:
        page.remove_listener("request", window.observe)
    requests = window.rows(host)
    if confirmed:
        return dict(host=host, utc=datetime.now(timezone.utc).isoformat(), attempts=requests,
                    total=sum(r["count"] for r in requests), window_ms=1000)
    cookies = await page.context.cookies()
    return dict(host=host, utc=datetime.now(timezone.utc).isoformat(),
                attempts=requests, total=sum(r["count"] for r in requests),
                cookiebot=await preference(page),
                cookies=[dict(name=c["name"], domain=c["domain"], purpose_hint=purpose(c["name"]))
                         for c in cookies])


async def run(url, job):
    if not await public(url):
        raise ValueError
    blocked = Counter()
    window = RequestWindow()

    async def guard(route):
        request = route.request
        recording = window
        if request.method in ("GET", "HEAD") and await public(request.url):
            recording.resolved(request)
            return await route.continue_()
        await route.abort()
        recording.resolved(request, blocked=True)
        blocked[request.method] += 1

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(**browser_options(), headless=False,
                                           chromium_sandbox=True)
        try:
            ctx = await browser.new_context(service_workers="block", accept_downloads=False)
            await ctx.route("**/*", guard)
            await ctx.route_web_socket("**/*", lambda ws: ws.close())
            page = await ctx.new_page()
            page.on("close", lambda: job["event"].set())
            before = await measure(page, url, window=window)
            job["state"] = "ready"
            await asyncio.wait_for(job["event"].wait(), 180)
            if page.is_closed() or not job.get("choice") or urlsplit(page.url).hostname != before["host"]:
                raise ValueError
            window = RequestWindow()
            confirmed = await measure(page, url, before["host"], window=window, confirmed=True)
            window = RequestWindow()
            after = await measure(page, url, before["host"], window=window)
            return dict(before=before, confirmed=confirmed, after=after, catalog=VERSION, manual_choice=job["choice"],
                        choice_signal=consistency(job["choice"], after["cookiebot"]),
                        blocked_methods=dict(blocked), window_ms_after_dom=2000,
                        limits="Manual label, not verified. Click interval excluded. Confirmation and reload are separate. Attempts do not establish delivery. No legal conclusion.")
        finally:
            await browser.close()
