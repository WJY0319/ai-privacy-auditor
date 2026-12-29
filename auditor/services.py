"""Offline host hints. Never infer a data transfer from a service label."""

import re

from .catalog17 import DOMAINS, RELEASE

VERSION = "1.8.0"
CATALOG_SOURCE = "https://www.npmjs.com/package/third-party-web/v/" + RELEASE
ALIASES = {"Google/Doubleclick Ads": "Google Ads", "AppNexus": "Microsoft Xandr"}
NON_SERVICE = frozenset("www help support docs documentation blog developer developers careers jobs login accounts status privacy legal community mail webmail admin dashboard app".split())
DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def domain_hint(host):
    """Use a complete label boundary. Root sites and product pages stay unknown."""
    if len(host) > 253:
        return None
    labels = host.split(".")
    root = ".".join(labels[-2:])
    if len(labels) < 3 or root not in DOMAINS or any(
            part in NON_SERVICE or not DNS_LABEL.fullmatch(part) for part in labels[:-2]):
        return None
    if root == "doubleclick.net" and "fls" in labels[:-2]:
        return None  # Reserved for the stricter numeric Floodlight rule.
    name, category = DOMAINS[root]
    return root, ALIASES.get(name, name), "广告与衡量" if category == "ad" else "访问分析"

FLOODLIGHT = re.compile(r"[0-9]+[.]fls[.]doubleclick[.]net")
FLOODLIGHT_SOURCE = "https://support.google.com/campaignmanager/answer/2837696"
GOOGLE = "https://developers.google.com/tag-platform/security/guides/csp"
STRIPE = "https://docs.stripe.com/security/guide"
RULES = {
    "www.google-analytics.com": ("Google Analytics", "访问分析", GOOGLE),
    "region1.google-analytics.com": ("Google Analytics", "访问分析", GOOGLE),
    "www.googletagmanager.com": ("Google 标签服务", "标签加载", GOOGLE),
    "googleads.g.doubleclick.net": ("Google Ads", "广告与衡量", GOOGLE),
    "fonts.googleapis.com": ("Google Fonts", "字体资源", GOOGLE),
    "fonts.gstatic.com": ("Google Fonts", "字体资源", GOOGLE),
    "challenges.cloudflare.com": ("Cloudflare Challenges", "访问验证", "https://developers.cloudflare.com/turnstile/reference/content-security-policy/"),
    "js.stripe.com": ("Stripe.js", "支付组件", STRIPE),
    "checkout.stripe.com": ("Stripe Checkout", "支付页面", STRIPE),
    "cdn.jsdelivr.net": ("jsDelivr", "内容分发", "https://www.jsdelivr.com/"),
}
LEGACY = RULES.copy()
RULES.update({
    "pagead2.googlesyndication.com": ("Google Ads", "广告与衡量", GOOGLE),
    "www.googleadservices.com": ("Google Ads", "广告与衡量", GOOGLE),
    "ad.doubleclick.net": ("Google Ads", "广告与衡量", GOOGLE),
    "ade.googlesyndication.com": ("Google Ads", "广告与衡量", GOOGLE),
    "adservice.google.com": ("Google Ads", "广告与衡量", GOOGLE),
    "connect-js.stripe.com": ("Stripe Connect", "支付组件", STRIPE),
    "api.stripe.com": ("Stripe API", "支付组件", STRIPE),
    "hooks.stripe.com": ("Stripe", "支付组件", STRIPE),
    "www.recaptcha.net": ("reCAPTCHA", "访问验证", "https://developers.google.com/recaptcha/docs/faq"),
    "unpkg.com": ("UNPKG", "内容分发", "https://unpkg.com/"),
})
V1 = RULES.copy()
RULES.update({
    "www.clarity.ms": ("Microsoft Clarity", "访问分析", "https://learn.microsoft.com/clarity/cookie-list"),
    "scripts.clarity.ms": ("Microsoft Clarity", "访问分析", "https://learn.microsoft.com/clarity/cookie-list"),
    "static.cloudflareinsights.com": ("Cloudflare Web Analytics", "访问分析", "https://developers.cloudflare.com/web-analytics/"),
    "plausible.io": ("Plausible", "访问分析", "https://plausible.io/docs/plausible-script"),
    "consent.cookiebot.com": ("Cookiebot", "同意管理", "https://www.cookiebot.com/en/developer/"),
    "consentcdn.cookiebot.com": ("Cookiebot", "同意管理", "https://www.cookiebot.com/en/developer/"),
    "cdn.cookielaw.org": ("OneTrust", "同意管理", "https://developer.onetrust.com/onetrust/docs/javascript-api"),
    "geolocation.onetrust.com": ("OneTrust", "同意管理", "https://developer.onetrust.com/onetrust/docs/javascript-api"),
})
V11 = RULES.copy()
POSTHOG = "https://posthog.com/docs/advanced/content-security-policy"
SEGMENT = "https://www.twilio.com/docs/segment/connections/sources/catalog/libraries/website/javascript/custom-proxy"
AMPLITUDE = "https://www.amplitude.com/docs/apis/analytics/http-v2"
# An asset request is deliberately distinct from an event API request.
ENDPOINTS = {
    "cdn.amplitude.com": ("Amplitude", "asset", "https://amplitude.com/docs/zoning-insights/instrumentation"),
    "api2.amplitude.com": ("Amplitude", "events", AMPLITUDE),
    "api.eu.amplitude.com": ("Amplitude", "events", AMPLITUDE),
    "us.i.posthog.com": ("PostHog", "sdk_api", POSTHOG),
    "eu.i.posthog.com": ("PostHog", "sdk_api", POSTHOG),
    "us-assets.i.posthog.com": ("PostHog", "asset", POSTHOG),
    "eu-assets.i.posthog.com": ("PostHog", "asset", POSTHOG),
    "cdn.segment.com": ("Segment", "asset", SEGMENT),
    "api.segment.io": ("Segment", "events", SEGMENT),
}
for domain, (provider, role, reference) in ENDPOINTS.items():
    RULES[domain] = (provider, "访问分析", reference)

V12 = RULES.copy()
MIXPANEL = "https://github.com/mixpanel/mixpanel-js/blob/master/src/mixpanel-core.js"
EXTRA = {
    "cdn.mxpnl.com": ("Mixpanel", "asset", MIXPANEL),
    "api-js.mixpanel.com": ("Mixpanel", "sdk_api", MIXPANEL),
    "cdn.heapanalytics.com": ("Heap", "asset", "https://developers.heap.io/docs/install-heapjs"),
}
for domain, (provider, role, reference) in EXTRA.items():
    RULES[domain] = (provider, "访问分析", reference)

V13 = RULES.copy()
UMAMI = "https://docs.umami.is/docs/api/sending-stats"
RULES.update({
    "cloud.umami.is": ("Umami", "访问分析", "https://docs.umami.is/docs/bypass-ad-blockers"),
    "gateway.umami.is": ("Umami", "访问分析", UMAMI),
})

V14 = RULES.copy()
FULLSTORY = "https://help.fullstory.com/hc/en-us/articles/360020622854-Can-I-use-Content-Security-Policy-CSP-with-Fullstory"
HOTJAR = "https://github.com/duckduckgo/tracker-radar/blob/main/domains/AU/hotjar.com.json"
MOUSEFLOW = "https://help.mouseflow.com/en/articles/4278248-does-mouseflow-affect-the-browsing-experience"
for domain in ("edge.fullstory.com", "edge.eu1.fullstory.com", "rs.fullstory.com", "rs.eu1.fullstory.com"):
    RULES[domain] = ("Fullstory", "访问分析", FULLSTORY)
for domain in ("static.hotjar.com", "script.hotjar.com"):
    RULES[domain] = ("Hotjar", "访问分析", HOTJAR)
RULES["cdn.mouseflow.com"] = ("Mouseflow", "访问分析", MOUSEFLOW)
RULES["cdn.eu.amplitude.com"] = ("Amplitude", "访问分析", "https://www.amplitude.com/docs/guides-and-surveys/proxy")

RULES.update({
    "script.crazyegg.com": ("Crazy Egg", "访问分析", "https://support.crazyegg.com/knowledge-base/how-to-check-that-crazy-egg-is-installed/"),
    "static.chartbeat.com": ("Chartbeat", "访问分析", "https://help.chartbeat.com/hc/en-us/articles/360017557814-How-to-Integrate-Chartbeat-on-your-website"),
    "pixel.quantserve.com": ("Quantcast", "访问分析", "https://help.quantcast.com/docs/advanced-installation-image-pixels-non-javascript"),
})
for domain in ("b.scorecardresearch.com", "sb.scorecardresearch.com"):
    RULES[domain] = ("Comscore", "访问分析", "https://direct-support.comscore.com/hc/en-us/articles/360007080974-Test-Your-Implementation")

V15 = RULES.copy()

# Only individual documented hosts. A shared parent domain is not a purpose signal.
RADAR = "https://github.com/duckduckgo/tracker-radar/blob/main/domains/AU/"
NEW_RELIC = "https://docs.newrelic.com/docs/browser/new-relic-browser/getting-started/compatibility-requirements-browser-monitoring/"
for provider, category, source, hosts in (
    ("Microsoft Xandr", "广告与衡量", RADAR+"adnxs.com.json", "ib.adnxs.com secure.adnxs.com acdn.adnxs.com"),
    ("Adobe Audience Manager", "广告与衡量", RADAR+"demdex.net.json", "dpm.demdex.net"),
    ("Criteo", "广告与衡量", RADAR+"criteo.com.json", "gum.criteo.com grid-bidder.criteo.com ssp-sync.criteo.com"),
    ("The Trade Desk", "广告与衡量", RADAR+"adsrvr.org.json", "match.adsrvr.org js.adsrvr.org insight.adsrvr.org"),
    ("Taboola", "广告与衡量", RADAR+"taboola.com.json", "trc.taboola.com cdn.taboola.com beacon.taboola.com"),
    ("Outbrain", "广告与衡量", RADAR+"outbrain.com.json", "widgets.outbrain.com tr.outbrain.com sync.outbrain.com"),
    ("Microsoft Advertising", "广告与衡量", RADAR+"bing.com.json", "bat.bing.com"),
    ("Optimizely", "访问分析", RADAR+"optimizely.com.json", "cdn.optimizely.com cdn3.optimizely.com logx.optimizely.com"),
    ("New Relic", "访问分析", NEW_RELIC, "js-agent.newrelic.com bam.nr-data.net bam.eu01.nr-data.net"),
    ("Meta", "标签加载", "https://developers.facebook.com/docs/meta-pixel/get-started/", "connect.facebook.net"),
    ("Pinterest", "广告与衡量", "https://help.pinterest.com/en/business/article/pinterest-tag-parameters-and-cookies", "ct.pinterest.com"),
    ("TikTok", "广告与衡量", "https://ads.tiktok.com/resources/help/article/tiktok-rudderstack-eapi-implementation-guide?lang=en", "analytics.tiktok.com"),
    ("LinkedIn", "广告与衡量", "https://business.linkedin.com/content/dam/lem/business/en/advertise/ads/targeting/linkedIn-matched-audiences-final.pdf", "snap.licdn.com"),
):
    for domain in hosts.split():
        RULES[domain] = (provider, category, source)

# Match only fixed routes in memory. Never persist a path, query, payload or visitor ID.
# A POST is still an attempt: the passive browser guard normally blocks it.
EVENT_PATHS = {
    "www.google-analytics.com": {"/mp/collect", "/g/collect", "/collect"},
    "region1.google-analytics.com": {"/mp/collect", "/g/collect"},
    "api2.amplitude.com": {"/2/httpapi"},
    "api.eu.amplitude.com": {"/2/httpapi"},
    "api.segment.io": {"/v1/track", "/v1/page", "/v1/screen"},
    "plausible.io": {"/api/event"},
    "us.i.posthog.com": {"/i/v0/e/"},
    "eu.i.posthog.com": {"/i/v0/e/"},
    "gateway.umami.is": {"/api/send", "/api/batch"},
}


def request_role(host, path, method, resource, *, query=""):
    host = host.lower().removesuffix(".")
    # Only test key presence in memory. Never retain the URL or parameter values.
    if host == "www.facebook.com" and path in ("/tr", "/tr/") and method == "GET" and resource == "image":
        if re.search(r"(?:^|&)ev=[^&]+", query) and re.search(r"(?:^|&)id=[0-9]+(?:&|$)", query):
            return "events"
    if host == "connect.facebook.net" and resource == "script":
        return "asset"
    if (host == "cdn.segment.com" and method == "GET" and resource in ("fetch", "xhr")
            and re.fullmatch(r"/v1/projects/[a-zA-Z0-9_-]+/settings", path)):
        return "init"
    if (host in ("us.i.posthog.com", "eu.i.posthog.com") and path in ("/flags", "/flags/")
            and method == "POST" and resource in ("fetch", "xhr")):
        return "init"
    if FLOODLIGHT.fullmatch(host) or (host in RULES and RULES[host][1] == "广告与衡量"):
        return "asset" if resource == "script" else "sdk_api"
    if host not in RULES or RULES[host][1] != "访问分析":
        return ""
    if resource in ("script", "stylesheet", "font") or host in (
            "scripts.clarity.ms", "static.cloudflareinsights.com", "cloud.umami.is"):
        return "asset"
    if host in EVENT_PATHS:
        if resource in ("fetch", "xhr", "ping", "image", "other") and path in EVENT_PATHS[host] and (method == "POST" or (
                method == "GET" and path in ("/collect", "/g/collect"))):
            return "events"
        return "sdk_api"
    return (ENDPOINTS.get(host) or EXTRA.get(host) or (None, "sdk_api"))[1]


LIMIT = "按完整主机名匹配。分类只说明服务的常见用途，不能确认请求成功、追踪行为、传输内容或接收方所在地。"


def classify(attempts, version=VERSION):
    catalog = {"0.4.0": LEGACY, "1.0.0": V1, "1.1.0": V11, "1.2.0": V12, "1.3.0": V13, "1.4.0": V14, "1.5.0": V15, "1.6.0": RULES, "1.7.0": RULES, VERSION: RULES}[version]
    hosts = {}
    for i, req in enumerate(attempts):
        host = req["host"].lower().removesuffix(".")
        if host not in hosts:
            service, category, source = catalog.get(host, (None, "未识别", None))
            if version in ("1.5.0", "1.6.0", "1.7.0", VERSION) and FLOODLIGHT.fullmatch(host):
                service, category, source = "Google Floodlight", "广告与衡量", FLOODLIGHT_SOURCE
            hosts[host] = dict(host=host, service=service, category=category,
                               source=source, matched_host=host if source else None,
                               count=0, request_indices=[])
            if version in ("1.7.0", VERSION) and not service and (hint := domain_hint(host)):
                root, provider, kind = hint
                hosts[host].update(service=provider, category=kind, source=CATALOG_SOURCE,
                                   matched_host="*." + root, match_type="domain", dataset=RELEASE)
            if version in ("1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0", VERSION) and host in EXTRA:
                hosts[host]["endpoint_role"] = EXTRA[host][1]
            if version in ("1.2.0", "1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0", VERSION) and host in ENDPOINTS:
                hosts[host]["endpoint_role"] = ENDPOINTS[host][1]
        hosts[host]["count"] += req["count"]
        hosts[host]["request_indices"].append(i)
    if version in ("1.4.0", "1.5.0", "1.6.0", "1.7.0", VERSION):
        for row in hosts.values():
            indices = row["request_indices"]
            roles = [attempts[i].get("role") or ("asset" if attempts[i].get("type") == "script" else None)
                     for i in indices]
            if version == VERSION:
                if row["host"] == "www.facebook.com":
                    events = [i for i in indices if attempts[i].get("role") == "events"
                              and attempts[i].get("type") == "image"]
                    if events:
                        row.update(service="Meta", category="广告与衡量", matched_host=row["host"],
                                   source=RULES["connect.facebook.net"][2], endpoint_role="events",
                                   event_indices=events)
                    continue
                if row["host"] == "connect.facebook.net" and set(roles) == {"asset"}:
                    row["endpoint_role"] = "asset"
                if row["category"] == "访问分析" and row.get("match_type") != "domain":
                    init = [i for i in indices if attempts[i].get("role") == "init"]
                    if init:
                        row["init_indices"] = init
                        if set(roles) <= {"asset", "init"}:
                            row["endpoint_role"] = "init"
                            continue
            if row.get("match_type") == "domain":
                row["endpoint_role"] = "asset" if all(attempts[i].get("type") in
                    ("script", "stylesheet", "font") for i in indices) else "sdk_api"
                continue
            if row["service"] == "Google Floodlight" or (version in ("1.6.0", "1.7.0", VERSION) and row["category"] == "广告与衡量"):
                row["endpoint_role"] = "sdk_api"
            if row["category"] == "广告与衡量" and set(roles) == {"asset"}:
                row["endpoint_role"] = "asset"
            if row["category"] != "访问分析":
                continue
            if any(roles):
                events = [i for i in indices if attempts[i].get("role") == "events"]
                row["endpoint_role"] = "events" if events else "asset" if set(roles) == {"asset"} else "sdk_api"
                if events:
                    row["event_indices"] = events
            elif row["host"] not in V14:
                row["endpoint_role"] = "sdk_api"
            elif row["service"] == "Umami":
                row["endpoint_role"] = "asset" if row["host"] == "cloud.umami.is" else "sdk_api"
    limits = LIMIT if version not in ("1.7.0", VERSION) else LIMIT.replace("按完整主机名匹配", "优先匹配完整主机名。域名线索需另行核实")
    return dict(version=version, limits=limits, hosts=list(hosts.values()))
