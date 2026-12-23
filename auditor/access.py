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
        r"请完成安全验证|请验证您是人类|正在验证您是否是真人)", s.strip(), re.I) for s in (title, lead))
