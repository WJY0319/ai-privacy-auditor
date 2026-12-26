"""Bounded site diagnostics. Never retain a challenge page as policy evidence."""
import re
from playwright.async_api import TimeoutError as BrowserTimeout


class AccessError(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def reason(exc):
    if isinstance(exc, AccessError):
        return exc.code
    if isinstance(exc, (TimeoutError, BrowserTimeout)):
        return "timeout"
    if any(code in str(exc) for code in ("ERR_CONNECTION_TIMED_OUT", "ERR_TIMED_OUT")):
        return "timeout"
    if any(code in str(exc) for code in ("ERR_CONNECTION_RESET", "ERR_CONNECTION_REFUSED",
                                        "ERR_INTERNET_DISCONNECTED", "ERR_EMPTY_RESPONSE", "ERR_CONNECTION_CLOSED")):
        return "network"
    if "ERR_TOO_MANY_REDIRECTS" in str(exc):
        return "redirect_loop"
    if "ERR_CERT_" in str(exc) or "ERR_SSL_" in str(exc):
        return "tls"
    if "ERR_NAME_NOT_RESOLVED" in str(exc):
        return "dns"
    return "address" if isinstance(exc, ValueError) else "browser"


async def challenge(page):
    title, lead = await page.evaluate("""() => [document.title.slice(0,160),
        (document.body?.innerText || '').trim().slice(0,240)]""")
    return any(re.search(
        r"^(?:just a moment(?:[.…! ]|$)|checking your browser|verify (?:that )?you(?: are|['’]re) (?:a )?human|"
        r"access denied|human verification|request blocked|pardon our interruption|are you a robot|"
        r"security check required|confirm (?:that )?you are (?:a )?human|checking if (?:the site connection is secure|you are human)|"
        r"请完成安全验证|请验证您是人类|正在验证您是否是真人)", s.strip(), re.I) for s in (title, lead))


# Match an error heading, never a mere mention in the body of a notice.
ERROR_HEADING = re.compile(
    r"^(?:(?:404\s*[-:|–—]?\s*)?(?:page not found|not found|this page (?:does not|doesn['’]t) exist)|"
    r"404(?: error)?|页面不存在|找不到该页面|找不到此頁面|頁面不存在)"
    r"(?:[.!。！]?\s*(?:[-:|–—·].*)?)$", re.I)
UNAVAILABLE = re.compile(
    r"^(?:(?:50[023]\s*[-:|–—]?\s*)?(?:service (?:temporarily )?unavailable|bad gateway|"
    r"site under maintenance|temporarily unavailable|internal server error)|网站维护中|服务暂不可用)"
    r"(?:[.!。！]?\s*(?:[-:|–—·].*)?)$", re.I)


async def check_document(page):
    if await challenge(page):
        raise AccessError("challenge")
    headings = await page.evaluate("""() => [document.title, document.querySelector('main h1, [role=main] h1, h1')?.innerText]
        .filter(Boolean).map(x=>x.trim().slice(0,180))""")
    for heading in headings:
        if ERROR_HEADING.fullmatch(heading):
            raise AccessError("not_found")
        if UNAVAILABLE.fullmatch(heading):
            raise AccessError("unavailable")


def response_issue(response):
    if response.status >= 400:
        return f"http_{response.status}"
    mime = response.headers.get("content-type", "").partition(";")[0].strip().lower()
    if mime == "application/pdf":
        return "pdf_link"
    if mime and mime not in {"text/html", "text/plain", "application/xhtml+xml"}:
        return "not_document"
    return None
