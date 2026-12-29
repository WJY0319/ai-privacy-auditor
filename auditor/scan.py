import os
from .access import AccessError, challenge, check_document, reason, response_issue
import re
import sys
from pathlib import Path
import asyncio
import ipaddress
from .multipage import screenshot, suggestions
from .signals import purpose
from .policy import analyze
from .discovery import discover, same_document, vendor_notice
from .services import classify, request_role
import socket
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlsplit

import tldextract
from playwright.async_api import async_playwright, Error

extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None,
                               include_psl_private_domains=True)
DEMO = "https://shop.example.com/"
PAGES = {
    DEMO: """<script>document.cookie='theme=blue; Secure; SameSite=Lax'</script>
    <script src="https://cdn.jsdelivr.net/demo.js"></script>
    <img src="https://www.google-analytics.com/demo">
    <img src="https://metrics.example.org/pixel?id=hidden">
    <a href="/privacy">隐私政策</a>""",
    DEMO + "privacy": """<main>隐私政策<br>我们使用 Cookie 保存主题偏好。
    <br>我们可能与第三方分析服务共享访问统计。<br>我们将保留您的个人信息180天。
    <br>您可撤回同意，也可申请删除个人信息。</main>
    <img src="https://policy.example.net/logo">"""
}


def browser_channel():
    return None if os.getenv("AUDITOR_BROWSER") == "chromium" else "chrome"


def bundled_browser(runtime, platform):
    binary = {"darwin": "chrome-mac/Chromium.app/Contents/MacOS/Chromium",
              "linux": "chrome-linux/chrome", "win32": "chrome-win/chrome.exe"}
    return runtime / "browser" / binary[platform]


def browser_options():
    if getattr(sys, "frozen", False):
        runtime = Path(sys.executable).resolve().parent
        return {"executable_path": str(bundled_browser(runtime, sys.platform))}
    return {"channel": browser_channel()}


def site(host):
    host = host.lower().strip(".")
    return extract(host).top_domain_under_public_suffix or host


class RequestWindow:
    """Group attempts without retaining paths, bodies or cookie values in reports."""

    def __init__(self):
        self.counts = Counter()
        self.pending = {}

    def observe(self, request):
        parsed = urlsplit(request.url)
        host = parsed.hostname
        if host and parsed.scheme in ("http", "https"):
            role = request_role(host, parsed.path, request.method, request.resource_type, query=parsed.query)
            key = (host, request.resource_type, role)
            self.counts[(*key, False)] += 1
            self.pending[request] = key

    def resolved(self, request, blocked=False):
        key = self.pending.pop(request, None)
        if key and blocked:
            self.counts[(*key, False)] -= 1
            self.counts[(*key, True)] += 1

    def rows(self, host):
        self.pending.clear()
        base = site(host)
        return [dict(host=h, type=t, count=n, **({"role": role} if role else {}),
                     **({"blocked_by_guard": True} if blocked else {}))
                for (h, t, role, blocked), n in sorted(self.counts.items())
                if n and site(h) != base]


async def public(url, *, diagnose=False):
    try:
        u = urlsplit(url)
        if (u.scheme not in ("http", "https") or not u.hostname or
                u.username is not None or u.port not in (None, 80, 443)
                or "\\" in url or any(c.isspace() for c in url)):
            return False
        addresses = await asyncio.get_running_loop().getaddrinfo(
            u.hostname, None, type=socket.SOCK_STREAM)
        ips = [ipaddress.ip_address(a[4][0]) for a in addresses]
        return bool(ips) and all(ip.is_global and not ip.is_multicast for ip in ips)
    except socket.gaierror:
        if diagnose:
            raise AccessError("dns") from None
        return False
    except (ValueError, OSError, UnicodeError):
        return False


EN_POLICY = """<main>Privacy notice<br>We use cookies to remember your theme.
<br>We may share traffic statistics with third-party analytics providers.
<br>We retain personal information for 180 days.
<br>You can withdraw consent or request deletion of personal information.</main>
<img src="https://policy.example.net/logo">"""


BODY_SCRIPT = Path(__file__).with_name("body.js").read_text(encoding="utf-8")


SHELL = re.compile(r"(?:(?:privacy (?:notice|policy|statement)|隐私政策|隐私声明|隱私權政策)[\s|:：-]*)?"
                   r"(?:loading(?: (?:content|privacy policy))?|please wait|正在加载|加载中|載入中|"
                   r"please enable javascript(?: to (?:continue|view (?:this page|the site)))?)?[. …。]*", re.I)


async def policy_body(page, entry_body=None):
    # Wait for delayed components in this document only. No extra page visit or clicks.
    for delay in (0, 450, 900, 1650, 2000):
        if delay:
            await page.wait_for_timeout(delay)
        await check_document(page)
        body, first, count = await extract_body(page)
        # A hash router may keep showing the previous view while fetching the notice.
        if entry_body is not None and body.strip() == entry_body.strip():
            continue
        if not SHELL.fullmatch(body.strip()):
            if delay == 0 and len(body.strip()) < 180:
                continue
            return body, first, count
    if entry_body is not None and body.strip() == entry_body.strip():
        raise AccessError("inline_notice")
    raise AccessError("empty_policy")


async def extract_body(page):
    parts = await page.evaluate(BODY_SCRIPT)
    text = parts["visible"]
    first = None
    if parts["sections"]:
        first = len(text.splitlines()) + 1
        text = "\n".join(filter(None, [text, *parts["sections"]]))
    return text, first, len(parts["sections"])


async def scan(url, demo=False, demo_language="zh", policy_url="", revised=False, *, demo_path="", images=None, restrict_origin=False, discovery_only=False, stage=None, assist=None, policy_only=False):
    if demo:
        url = DEMO
        pages = PAGES if demo_language == "zh" else {**PAGES, DEMO + "privacy": EN_POLICY}
        if revised:
            pages = {**pages, DEMO: pages[DEMO].replace("metrics.example.org", "insights.example.net")
                     .replace("theme=blue", "preference=blue"),
                     DEMO+"privacy": pages[DEMO+"privacy"].replace("180", "90")}
        if demo_path:
            url = DEMO + demo_path.lstrip("/")
            policy = pages[DEMO+"privacy"]
            pages = {**pages, DEMO+"privacy-about": policy,
                     DEMO+"privacy-pricing": policy.replace("180", "30").replace("90", "30"),
                     DEMO+"about": '<h1>About</h1><a href="/privacy-about">Privacy Policy</a>',
                     DEMO+"pricing": """<h1>Pricing</h1><script>document.cookie='ajs_anonymous_id=demo; Secure'</script>
                     <script src="https://cdn.mxpnl.com/demo.js"></script><a href="/privacy-pricing">Privacy Policy</a>""",
                     DEMO+"support": "<h1>Support</h1>"}
        if images is not None:
            title, subtitle = {
                "": ("Field Notes", "A small collection of journals and stationery."),
                "/about": ("About the shop", "Our notebooks are made with recycled paper."),
                "/pricing": ("Pricing", "Pocket journal  /  $12     ·     Studio journal  /  $24"),
                "/support": ("Support", "Find help with shipping, returns and exchanges."),
            }[demo_path]
            banner = """<style>body{margin:0;background:#f5f2e8;color:#173e36;font:26px system-ui}
            header{background:#163f37;color:#faf5e9;padding:38px 8%;letter-spacing:4px;font-size:20px}
            article{margin:48px 8%;padding:56px;background:#e0e9db;border-left:10px solid #c87846}
            h1{font:86px Georgia;margin:28px 0}small{letter-spacing:3px}a{margin-left:8%;color:#174d40}
            img{display:none}</style><header>FIELD NOTES　 /　 SIMULATED STORE</header>"""
            body = re.sub(r"<h1>.*?</h1>", "", pages[url]).replace("隐私政策", "Privacy Policy" if demo_language == "en" else "隐私政策")
            pages = {**pages, url: banner + f"<article><small>DEMO　 /　 {demo_path or '/'}</small><h1>{title}</h1><p>{subtitle}</p></article>" + body}
    elif not await public(url, diagnose=True):
        raise ValueError("请使用可解析的公开 HTTP(S) 网址，仅支持端口 80 和 443。")
    if demo:
        policy_url = ""
    if policy_url and not await public(policy_url):
        raise ValueError("请使用公开的 HTTP(S) 政策网址。")
    window = RequestWindow()
    notes = []
    started = datetime.now(timezone.utc).isoformat()

    async def guard(route):
        req = route.request
        if demo:
            window.resolved(req)
            if req.url in pages:
                return await route.fulfill(content_type="text/html; charset=utf-8",
                                           body=pages[req.url])
            return await route.fulfill(status=204)
        if req.method in ("GET", "HEAD") and await public(req.url):
            window.resolved(req)
            return await route.continue_()
        await route.abort()
        # Only attribute a block to the guard once the browser accepted the abort.
        window.resolved(req, blocked=True)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(**browser_options(), chromium_sandbox=True, headless=assist is None)
        try:
            async def visit(target, record=False):
                ctx = await browser.new_context(service_workers="block")
                await ctx.route("**/*", guard)
                await ctx.route_web_socket("**/*", lambda ws: ws.close())
                page = await ctx.new_page()
                page.set_default_timeout(3500)
                if record:
                    page.on("request", window.observe)
                statuses = []
                issues = []

                def navigation(response):
                    if response.request.is_navigation_request() and response.frame == page.main_frame:
                        statuses.append(response.status)
                        issues.append(response_issue(response))
                page.on("response", navigation)
                try:
                    response = await page.goto(target, wait_until="domcontentloaded", timeout=15000)
                except Error:
                    if issues and issues[-1]:
                        raise AccessError(issues[-1]) from None
                    raise
                if not response:
                    raise AccessError("network")
                manual = assist is not None and record
                if not response.ok and not (manual and response.status == 403 and await challenge(page)):
                    raise AccessError(f"http_{response.status}")
                await page.wait_for_timeout(1200)
                if manual:
                    initial = urlsplit(page.url)
                    if not initial.hostname or site(initial.hostname) != site(urlsplit(target).hostname):
                        raise AccessError("redirect")
                    await assist(page)
                    if page.is_closed():
                        raise AccessError("cancelled")
                    if 429 in statuses:
                        raise AccessError("http_429")
                    if not statuses or not 200 <= statuses[-1] < 300:
                        raise AccessError(f"http_{statuses[-1]}" if statuses else "network")
                    if urlsplit(page.url)[:2] != initial[:2] or not await public(page.url):
                        raise AccessError("redirect")
                def check_navigation():
                    if 429 in statuses:
                        raise AccessError("http_429")
                    if issues and issues[-1]:
                        raise AccessError(issues[-1])

                check_navigation()
                await check_document(page)
                return ctx, page, check_navigation

            entry_body = None
            if policy_only:
                link, index = url, False
                host = urlsplit(url).hostname
                evidence, requests, cookies = None, [], []
            else:
                if stage:
                    stage("visit")
                ctx, page, check_home = await visit(url, True)
                if stage:
                    stage("links")
                host = urlsplit(page.url).hostname
                if not host:
                    raise ValueError("无法确定最终站点。")
                if discovery_only:
                    if urlsplit(page.url)[:2] != urlsplit(url)[:2]:
                        final = urlsplit(page.url)
                        if (final.scheme == "https" and final.username is None and final.hostname
                                and final.path == "/" and await public(page.url)):
                            return {"redirect": final._replace(query="", fragment="").geturl()}
                        raise ValueError("Use the final public URL")
                    links = await page.eval_on_selector_all("a[href]", "a => a.slice(0,500).map(x=>x.href).filter(x=>typeof x==='string' && x.length<=2048)")
                    return suggestions(page.url, links)
                link, index = (policy_url, False) if policy_url else await discover(page, host)
                check_home()
                await check_document(page)
                host = urlsplit(page.url).hostname
                if not host:
                    raise ValueError("无法确定最终站点。")
                entry_url = page.url
                if (link and not policy_url and urlsplit(link)[:4] == urlsplit(entry_url)[:4]
                        and not same_document(entry_url, link)):
                    entry_body = (await extract_body(page))[0]
                cookies = [{k: c[k] for k in ("name", "domain", "secure", "httpOnly", "sameSite")}
                           for c in await ctx.cookies()]
                if restrict_origin and urlsplit(page.url)[:2] != urlsplit(url)[:2]:
                    raise AccessError("redirect")
                evidence = await screenshot(page, images) if images is not None else None
                await ctx.close()
                base = site(host)
                requests = window.rows(host)
                for c in cookies:
                    c["purpose_hint"] = purpose(c["name"])
                    c["cross_site"] = site(c["domain"]) != base
            policy = {"status": "未发现候选链接"}
            if link:
                if stage:
                    stage("policy")
                try:
                    if not policy_only and not policy_url and same_document(entry_url, link):
                        raise AccessError("inline_notice")
                    if index:
                        directory, listing, check_listing = await visit(link)
                        link, _ = await discover(listing, host, allow_index=False)
                        check_listing()
                        if link and same_document(listing.url, link):
                            raise AccessError("inline_notice")
                        await directory.close()
                        if not link:
                            raise AccessError("no_notice")
                    _, p, check_notice = await visit(link)
                    if stage:
                        stage("extract")
                    try:
                        body, first, count = await policy_body(p, entry_body)
                    finally:
                        check_notice()
                    if not policy_only and not policy_url and vendor_notice(urlsplit(p.url).hostname, host):
                        raise AccessError("no_notice")
                    if not policy_only and not policy_url and same_document(entry_url, p.url):
                        raise AccessError("inline_notice")
                    src = urlsplit(p.url)
                    status = "未提取到正文"
                    if body:
                        status = "正文较短，可能仅为简介" if len(body) < 650 and not demo else "候选正文待核对"
                    policy = dict(status=status, collapsed_sections=count, collapsed_start_line=first,
                                  source=src._replace(query="", fragment="").geturl(),
                                  text=body[:50000], truncated=len(body)>50000,
                                  **analyze(body[:50000]))
                except (ValueError, Error) as exc:
                    if policy_only:
                        raise
                    policy = {"status": "候选页读取失败或被拦截", "error": reason(exc)}
            policy["selection"] = "manual" if policy_url else ("directory" if index else "automatic")
            if policy_only:
                if not policy.get("text"):
                    raise AccessError("empty_policy")
                policy["selection"] = "manual"
                host = urlsplit(policy["source"]).hostname
            if requests or cookies:
                notes.append("请对照摘录核实服务提供方和用途。关键词命中也可能出现在否定句中。")
            return dict(**({"mode": "notice", "observations_available": False} if policy_only else {}),
                        **({"assisted": True} if assist else {}), **({"screenshot": evidence} if evidence else {}), demo=demo, started_utc=started, final_host=host,
                        services=classify(requests), third_party_attempts=requests, cookies=cookies, policy=policy,
                        review=notes, limits="仅复核指定政策，未观测网站行为。" if policy_only else "人工辅助会话，可能含验证期间的请求和 Cookie，不能代表首次访问。" if assist else "一次未交互访问。请求可能被拦截或失败，跨站不代表追踪，未观测到也不能证明不存在。不作法律判断。")
        finally:
            await browser.close()
