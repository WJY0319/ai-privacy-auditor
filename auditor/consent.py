"""Fresh desktop session per choice. Never automate a consent click."""
import asyncio
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, Error
from .multipage import targets
from .access import check_document
from .signals import purpose
from .cmp import read_preferences, scope, stage_signal
from .scan import browser_options, public, RequestWindow
from .services import VERSION


DELAY_MS = 8000


async def measure(page, url, expected=None, *, window=None, confirmed=False, start_tail=None):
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
    if start_tail:
        start_tail()
    requests = window.rows(host)
    if confirmed:
        return dict(host=host, utc=datetime.now(timezone.utc).isoformat(), attempts=requests,
                    total=sum(r["count"] for r in requests), window_ms=1000)
    cookies = await page.context.cookies()
    return dict(host=host, utc=datetime.now(timezone.utc).isoformat(),
                attempts=requests, total=sum(r["count"] for r in requests),
                **(await read_preferences(page)),
                cookies=[dict(name=c["name"], domain=c["domain"], purpose_hint=purpose(c["name"]))
                         for c in cookies])


def origin(url):
    u = urlsplit(url)
    return u.scheme, u.hostname, u.port or (443 if u.scheme == "https" else 80)


def review_stages(report):
    """Attach stable evidence IDs to technical tasks without storing raw URLs."""
    checks = []
    previous = None
    seen = {(c["name"], c["domain"]) for c in report["after"].get("cookies", [])}
    for phase, prefix in (("confirmed", "R"), ("after", "L"), ("delayed", "D"),
                          ("other", "P"), ("revisit", "V")):
        sample = report.get(phase)
        if not sample:
            continue
        def add(code, refs):
            checks.append(dict(phase=phase, code=code, evidence=refs))
        if sample.get("error"):
            add("incomplete", [prefix])
            previous = None
            continue
        if phase != "confirmed":
            signal = stage_signal("reject", sample)
            if previous and scope(sample) != scope(report[previous[0]]):
                add("scope", [previous[1], prefix])
                previous = None
            sample["signal"] = signal
            if signal == "unknown":
                add("unknown", [prefix])
            elif signal == "review":
                if previous and report[previous[0]]["signal"] == "consistent":
                    add("changed", [previous[1], prefix])
                else:
                    add("conflict", [prefix])
            previous = (phase, prefix)
        for i, cookie in enumerate(sample.get("cookies", []), 1):
            key = (cookie["name"], cookie["domain"])
            if key not in seen and cookie["purpose_hint"] in ("analytics", "marketing"):
                add("cookie", [f"{prefix}K{i}"])
            seen.add(key)
        for blocked, code in ((False, "receipt"), (True, "guard")):
            refs = [f"{prefix}{i}" for i, item in enumerate(sample["attempts"], 1)
                    if item.get("role") == "events" and bool(item.get("blocked_by_guard")) == blocked]
            if refs:
                add(code, refs)
    return checks


async def fresh_page(ctx, target, expected, window):
    """New tab shares cookies and local storage but does not inherit sessionStorage."""
    page = await ctx.new_page()
    visited = False

    async def restrict(route):
        nonlocal visited
        req = route.request
        if not req.is_navigation_request() or req.frame != page.main_frame:
            return await route.fallback()
        if visited or req.method != "GET" or origin(req.url) != origin(target) or not await public(req.url):
            return await route.abort()
        visited = True
        # Playwright's continue_ follows redirects without routing each hop.
        try:
            response = await route.fetch(max_redirects=0, timeout=15000)
            if 300 <= response.status < 400:
                return await route.abort()
            await route.fulfill(response=response)
        except Error:
            await route.abort()

    try:
        await page.route("**/*", restrict)
        sample = await measure(page, target, expected, window=window)
        if origin(page.url) != origin(target):
            raise ValueError
        await check_document(page)
        return sample
    finally:
        await page.close()


async def run(url, job):
    if not await public(url):
        raise ValueError
    path = job.get("follow_path")
    extra = targets(url, [path])[0] if path else None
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
            extended = job["choice"] == "reject" and job.get("extended")
            tail = RequestWindow()

            deadline = None
            entry = None

            def start_tail():
                nonlocal window, deadline, entry
                deadline = asyncio.get_running_loop().time() + DELAY_MS / 1000
                entry = page.url
                window = tail
                job["phase"] = "delayed"
                page.on("request", tail.observe)

            after = await measure(page, url, before["host"], window=window,
                                  start_tail=start_tail if extended else None)
            report = dict(before=before, confirmed=confirmed, after=after, catalog=VERSION,
                          manual_choice=job["choice"], window_ms_after_dom=2000,
                          choice_signal=stage_signal(job["choice"], after),
                          limits="Manual label, not verified. Click interval excluded. Attempts do not establish delivery. No legal conclusion.")
            if extended:
                try:
                    await asyncio.sleep(max(0, deadline - asyncio.get_running_loop().time()))
                    if page.url != entry:
                        raise ValueError
                    requests = tail.rows(before["host"])
                    await check_document(page)
                    cookies = [dict(name=c["name"], domain=c["domain"], purpose_hint=purpose(c["name"]))
                               for c in await ctx.cookies()]
                    report["delayed"] = dict(utc=datetime.now(timezone.utc).isoformat(),
                                             window_ms=DELAY_MS, attempts=requests, cookies=cookies,
                                             **(await read_preferences(page)))
                except (ValueError, Error, TimeoutError):
                    report["delayed"] = dict(error="unavailable")
                finally:
                    page.remove_listener("request", tail.observe)
                # Stop background timers before testing persistence in another tab.
                closed = page.is_closed()
                if not closed:
                    await page.close()
                for phase, target in (("other", extra), ("revisit", url)):
                    if not target:
                        continue
                    job["phase"] = phase
                    window = RequestWindow()
                    try:
                        if origin(target) != origin(entry) or closed:
                            raise ValueError
                        report[phase] = await fresh_page(ctx, target, before["host"], window)
                    except (ValueError, Error, TimeoutError):
                        report[phase] = dict(error="unavailable")
                if extra:
                    report["other"]["path"] = path
                report["technical_checks"] = review_stages(report)
            report["blocked_methods"] = dict(blocked)
            return report
        finally:
            await browser.close()
