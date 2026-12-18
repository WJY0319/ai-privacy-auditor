"""Fresh desktop session per choice. Never automate a consent click."""
import asyncio
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlsplit

from playwright.async_api import async_playwright
from .signals import purpose, preference, consistency
from .scan import browser_options, public, site


async def measure(page, url, expected=None):
    counts = Counter()

    def record(request):
        host = urlsplit(request.url).hostname
        if host and request.url.startswith(("http:", "https:")):
            counts[host, request.resource_type] += 1

    page.on("request", record)
    try:
        response = await page.goto(url, wait_until="domcontentloaded", timeout=20000)
        if not response or not response.ok:
            raise ValueError
        await page.wait_for_timeout(2000)
        host = urlsplit(page.url).hostname
        if not host or expected and host != expected:
            raise ValueError
        cookies = await page.context.cookies()
    finally:
        page.remove_listener("request", record)
    requests = [dict(host=h, type=k, count=n) for (h,k),n in sorted(counts.items())
                if site(h) != site(host)]
    return dict(host=host, utc=datetime.now(timezone.utc).isoformat(),
                attempts=requests, total=sum(r["count"] for r in requests),
                cookiebot=await preference(page),
                cookies=[dict(name=c["name"], domain=c["domain"], purpose_hint=purpose(c["name"]))
                         for c in cookies])


async def run(url, job):
    if not await public(url):
        raise ValueError
    blocked = Counter()

    async def guard(route):
        request = route.request
        if request.method in ("GET", "HEAD") and await public(request.url):
            return await route.continue_()
        blocked[request.method] += 1
        await route.abort()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(**browser_options(), headless=False,
                                           chromium_sandbox=True)
        try:
            ctx = await browser.new_context(service_workers="block", accept_downloads=False)
            await ctx.route("**/*", guard)
            await ctx.route_web_socket("**/*", lambda ws: ws.close())
            page = await ctx.new_page()
            page.on("close", lambda: job["event"].set())
            before = await measure(page, url)
            job["state"] = "ready"
            await asyncio.wait_for(job["event"].wait(), 180)
            if page.is_closed() or not job.get("choice") or urlsplit(page.url).hostname != before["host"]:
                raise ValueError
            await page.wait_for_timeout(1000)
            after = await measure(page, url, before["host"])
            return dict(before=before, after=after, manual_choice=job["choice"],
                        choice_signal=consistency(job["choice"], after["cookiebot"]),
                        blocked_methods=dict(blocked), window_ms_after_dom=2000,
                        limits="Manual label, not verified. Reload attempts, not successful transfers. No legal conclusion.")
        finally:
            await browser.close()
