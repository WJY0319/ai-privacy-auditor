"""Local hints only. Do not read or export cookie values."""
import re

from .cmp import consistency, read_preferences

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
    return (await read_preferences(page))["cookiebot"]
