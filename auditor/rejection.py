"""Correlate a manual rejection with a recent local main-page notice."""
import asyncio
import hashlib
import time

from . import __version__
from .compare import compare
from .services import classify

# The browser keeps the random audit token only while that report is current.
_notices = {}
TTL = 1800


def remember(token, url, report):
    if not token or len(token) != 32:
        return
    _notices.pop(token, None)
    if report.get("demo") or report.get("mode") in ("notice", "pdf"):
        return
    if not report.get("policy", {}).get("text"):
        return
    if len(_notices) >= 8:
        _notices.pop(next(iter(_notices)))
    deadline = time.monotonic() + TTL
    asyncio.get_running_loop().call_later(TTL, expire, token, deadline)
    policy = {k: report["policy"][k] for k in ("text", "truncated", "status", "selection") if k in report["policy"]}
    _notices[token] = (deadline, hashlib.sha256(url.encode()).digest(),
                       report["final_host"], report["started_utc"], policy)


def expire(token, deadline):
    if _notices.get(token, (None,))[0] == deadline:
        _notices.pop(token, None)


def correlate(report, url, token):
    """Only use evidence from the same input URL and final host. No new navigation."""
    notice = _notices.get(token)
    if not notice or notice[0] <= time.monotonic() or notice[1] != hashlib.sha256(url.encode()).digest():
        return
    _, _, host, started, policy = notice
    if report["after"]["host"] != host:
        return
    attempts, ids, cookies, cookie_ids = [], [], [], []
    seen = set()
    for key, prefix in (("confirmed", "R"), ("after", "L"), ("delayed", "D"), ("other", "P"), ("revisit", "V")):
        sample = report.get(key, {})
        if sample.get("error"):
            continue
        for i, row in enumerate(sample.get("attempts", []), 1):
            if key != "other" and row.get("role") == "events":
                attempts.append(row)
                ids.append(f"{prefix}{i}")
        for i, row in enumerate(sample.get("cookies", []), 1):
            identity = (row["name"], row["domain"])
            if identity in seen:
                continue
            seen.add(identity)
            if key != "other" and row.get("purpose_hint") in ("analytics", "marketing"):
                cookies.append(row)
                cookie_ids.append(f"{prefix}K{i}")
    result = compare(dict(version=__version__, policy=policy, services=classify(attempts), cookies=cookies))
    links = []
    for row in result["rows"]:
        if row["topic"] not in ("访问分析", "广告与衡量", "Cookie"):
            continue
        refs = [ids[i] for i in row.get("requests", [])] or cookie_ids
        lines = []
        for c in row["citations"]:
            lines.append(dict(line=c["line"], scope=c.get("scope", "category"),
                              wording=c["wording"], partial=c.get("partial", False),
                              exception_line=c.get("exception", {}).get("line")))
        links.append(dict(provider=row.get("provider") or row["topic"], evidence=refs, lines=lines))
    report["notice_review"] = dict(started_utc=started, coverage=result["coverage"], links=links,
                                   manual_source=policy.get("selection") == "manual",
                                   sha256=hashlib.sha256(policy["text"].encode()).hexdigest())
