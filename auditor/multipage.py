"""Bounded, explicitly selected site samples."""
import base64
import hashlib
import json
import re
from urllib.parse import urlsplit

from playwright.async_api import Error

DEMO_PATHS = ["/about", "/pricing", "/support"]


def targets(url, paths):
    base = urlsplit(url)
    seen = {base.path or "/"}
    result = []
    if paths and (base.scheme not in ("http", "https") or not base.hostname or
                  base.username is not None or base.query or base.fragment or "\\" in url):
        raise ValueError("Use a public main URL without parameters.")
    for path in paths:
        if (not re.fullmatch(r"/[\w./~-]{0,255}", path) or "//" in path or
                set(path.split("/")) & {".", ".."} or path in seen):
            raise ValueError("Use distinct public paths such as /about without parameters.")
        seen.add(path)
        result.append(base._replace(path=path).geturl())
    return result


def scope(url, paths, policy, language):
    raw = json.dumps([url, sorted(paths), policy, language])
    return hashlib.sha256(raw.encode()).hexdigest()


def wording(policy):
    if policy.get("status") == "候选正文待核对" and not policy.get("truncated"):
        return " ".join(policy.get("text", "").split())


def consistency(main, other):
    a, b = main["policy"], other["policy"]
    x, y = wording(a), wording(b)
    source = None
    if a.get("source") and b.get("source"):
        source = a["source"] == b["source"]
    result = dict(same_source=source, wording="unknown")
    if x and y:
        result["wording"] = "same" if x == y else "different"
        if x != y:
            i = next((i for i, pair in enumerate(zip(x, y)) if pair[0] != pair[1]), min(len(x), len(y)))
            result["samples"] = [s[max(0, i-55):i+105] for s in (x, y)]
    return result


async def screenshot(page, images):
    try:
        data = await page.screenshot(type="jpeg", quality=68, timeout=3500,
                                     mask=[page.locator("input,textarea,select,[contenteditable],iframe")])
    except Error:
        return {"status": "unavailable"}
    digest = hashlib.sha256(data).hexdigest()
    images[digest] = base64.b64encode(data).decode("ascii")
    return {"status": "captured", "sha256": digest}


def point(report):
    pages = [report] + [item.get("report") for item in report.get("pages", [])]
    ok = [p for p in pages if p]
    row = dict(start=report["started_utc"], completed=len(ok), total=len(pages))
    if len(ok) == len(pages):
        row.update(hosts=len({r["host"] for p in ok for r in p["third_party_attempts"]}),
                   cookies=len({(c["domain"], c["name"]) for p in ok for c in p["cookies"]}),
                   services=len({h["service"] for p in ok for h in p["services"]["hosts"] if h["service"]}))
    return row


# Only suggest recognizable read-only landing paths, never arbitrary action URLs.
CATEGORIES = {
    "privacy": r"privacy(?:-policy|-notice)?|隐私政策",
    "register": r"sign-?up|register|join|注册",
    "login": r"log-?in|sign-?in|登录",
    "contact": r"contact(?:-us)?|联系我们",
    "pricing": r"pricing|plans|价格",
    "support": r"support|help|帮助",
    "about": r"about(?:-us)?|关于我们",
}


def suggestions(url, links):
    base = urlsplit(url)
    found = {}
    for href in links[:500]:
        try:
            link = urlsplit(href)
            if (link[:2] != base[:2] or link.query or link.fragment or
                    re.search(r"(?:delete|logout|unsubscribe|remove|reset|checkout|confirm|activate)", link.path, re.I)):
                continue
            targets(url, [link.path])
        except ValueError:
            continue
        leaf = link.path.rstrip("/").split("/")[-1].lower()
        for category, pattern in CATEGORIES.items():
            if re.fullmatch(pattern, re.sub(r"\.html?$", "", leaf)):
                found.setdefault(category, link.path)
    return [{"kind": k, "path": found[k]} for k in CATEGORIES if k in found]
