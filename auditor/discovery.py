"""Prefer a general privacy notice to topical pages and specialist notices."""
import re
from urllib.parse import unquote, urlsplit


def choose(links, base, allow_index=True):
    ranked = []
    for link in links:
        url = link["url"]
        try:
            parsed = urlsplit(url)
            if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None:
                continue
        except ValueError:
            continue
        path = unquote(parsed.path).lower()
        label = " ".join(link["label"].lower().split())
        text = re.sub(r"[_-]+", " ", label + " " + path)
        if re.search(r"donor|employee|applicant|investor|捐赠|招聘|/mission/|privacy (settings|choices|center|preferences)", text):
            continue
        if re.search(r"privacy (policy|notice|statement)|隐私政策|隐私声明|隱私權政策|隱私政策", text):
            score = 30
        elif re.search(r"privacy|隐私|隱私", text):
            score = 10
        elif (allow_index and parsed.hostname == base and
              re.search(r"legal .{0,6}policies|policies .{0,6}legal|法律与政策", label)):
            ranked.append((1, url, True))
            continue
        else:
            continue
        ranked.append((score + 3 * link.get("footer", False) + int(parsed.hostname == base), url, False))
    return max(ranked, key=lambda x: x[0])[1:] if ranked else (None, False)


async def discover(page, base, allow_index=True):
    links = await page.locator("a[href]").evaluate_all("""links => links.map(a => ({
        url:a.href, label:a.innerText || a.getAttribute('aria-label') || '',
        footer:!!a.closest('footer,[role=contentinfo]')
    }))""")
    return choose(links, base, allow_index)
