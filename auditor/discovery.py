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
        # A generic /privacy path also hosts request forms and policies for specific audiences.
        if re.search(r"\b(?:job candidates?|recruitment|staff|suppliers?|vendors?|"
                     r"(?:previous|archived|superseded) privacy|privacy (?:policy|notice) (?:archive|faqs?)|"
                     r"(?:privacy|data subject(?: access)?) request(?: form)?|cookie (?:preferences|settings))\b"
                     r"|隐私政策历史版本|隱私權政策歷史版本", text):
            continue
        # Exclude resources about writing a notice and editorial announcements.
        if re.search(r"\b(?:generator|templates?|checklists?|contractors?|tutorial|how to write|privacy tips|learn about privacy|create (?:a|your) privacy policy|"
                     r"privacy policy (?:changes|updates?|examples?)|changes to (?:our )?privacy policy)\b"
                     r"|隐私政策(?:模板|生成器|更新公告)|隐私小贴士", text):
            continue
        if re.search(r"do not sell|opt out|your privacy choices|cookie settings|隐私设置|隐私偏好|paramètres de confidentialité|donor|employee|applicant|investor|捐赠|招聘|/mission/|privacy (settings|choices|center|preferences)", text):
            continue
        if re.search(r"個人情報保護方針|privatlivspolitik|privacybeleid|personvern(?:erklæring)?|data protection (?:notice|statement)|privacyverklaring|informativa sulla privacy|polityka prywatności|política de privacidade|datenschutzerklärung|politique de confidentialité|política de privacidad|プライバシーポリシー|개인정보 처리방침|privacy (policy|notice|statement)|隐私政策|隐私声明|隱私權政策|隱私政策", text):
            score = 30
        elif link.get("footer") and re.fullmatch(
                r"(?:website |our )?privacy (?:(?:and|&) (?:data protection|cookies?(?: policy)?)|"
                r"practices|collection statement)|个人信息保护政策|隐私保护政策|(?:網站)?隱私權聲明", label):
            score = 24
        elif link.get("privacy_rel"):
            score = 25
        elif link.get("footer") and label in ("données personnelles", "protection des données", "confidentialité"):
            score = 26
        elif (re.fullmatch(r"datenschutz|privacy|隐私|隱私|隱私權", label)
              or link.get("accessible", "").strip().lower() in {"datenschutz", "privacy", "隐私"}
              or re.search(r"/(?:privacy|datenschutz|隐私|隱私)(?:[./]|$)", path)):
            score = 10
        elif (allow_index and parsed.hostname == base and
              re.search(r"legal .{0,6}policies|policies .{0,6}legal|法律与政策", label)):
            ranked.append((1, url, True))
            continue
        else:
            continue
        ranked.append((score + 3 * link.get("footer", False) + int(parsed.hostname == base), url, False))
    return max(ranked, key=lambda x: x[0])[1:] if ranked else (None, False)


async def policy_links(page):
    return await page.locator('a[href], link[href][rel~="privacy-policy" i]').evaluate_all("""links => links.filter(a => a.href && a.getAttribute('href').trim() && a.getAttribute('href').trim() !== '#').map(a => ({
        url:a.href, privacy_rel:(a.rel || '').toLowerCase().split(/\\s+/).includes('privacy-policy'), accessible:a.getAttribute('aria-label') || a.title || '', label:[a.innerText, a.getAttribute('aria-label'), a.title].filter(Boolean).join(' '),
        footer:!!a.closest('footer,[role=contentinfo]')
    }))""")


async def discover(page, base, allow_index=True):
    result = choose(await policy_links(page), base, allow_index)
    if result[0] or not allow_index:
        return result
    # Client-rendered footers may arrive after the initial observation.
    for delay in (400, 800):
        await page.wait_for_timeout(delay)
        result = choose(await policy_links(page), base, allow_index)
        if result[0]:
            break
    return result
