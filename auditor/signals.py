"""Local hints only. Do not read or export cookie values."""
import asyncio
import re
from playwright.async_api import Error

NAMES = {
    "security": r"__cf_bm|cf_clearance|__Host-csrf|csrftoken|XSRF-TOKEN",
    "preferences": r"OptanonConsent|OptanonAlertBoxClosed|CookieConsent|euconsent-v2",
    "analytics": r"_ga(?:_[A-Z0-9]{4,20})?|_gid|_clck|_clsk|_pk_(?:id|ses)\.\d+\.[a-f0-9]{4}",
    "marketing": r"_fbp|_fbc|_gcl_au|_gcl_aw|_ttp",
}


def purpose(name, *, legacy=False):
    if not legacy and re.fullmatch(r"ajs_(?:anonymous|user)_id|AMP_(?:MKTG_)?[a-zA-Z0-9]{10}|_sp_(?:id|ses)\.[0-9a-f]{4}", name):
        return "analytics"
    return next((kind for kind, pattern in NAMES.items()
                 if re.fullmatch(pattern, name)), "unknown")


async def preference(page):
    # Read only a bounded set of booleans from the top document.
    try:
        flags = await asyncio.wait_for(page.evaluate("""() => {
          const cmp = window.Cookiebot
          if (cmp?.hasResponse !== true) return null
          const c = cmp.consent
          const flags = [c?.preferences, c?.statistics, c?.marketing]
          return flags.every(x=>typeof x==='boolean') ? flags : null
        }"""), 1)
    except (Error, TimeoutError):
        return None
    if not isinstance(flags, list) or len(flags) != 3 or not all(type(x) is bool for x in flags):
        return None
    return dict(zip(("preferences", "statistics", "marketing"), flags))


def consistency(choice, flags):
    if flags is None:
        return "unknown"
    return "consistent" if all(v == (choice == "accept") for v in flags.values()) else "review"
