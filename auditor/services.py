"""Offline, exact-host hints. Never infer a data transfer from a service label."""

VERSION = "1.3.0"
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

LIMIT = "按完整主机名匹配。分类只说明服务的常见用途，不能确认请求成功、追踪行为、传输内容或接收方所在地。"


def classify(attempts, version=VERSION):
    catalog = {"0.4.0": LEGACY, "1.0.0": V1, "1.1.0": V11, "1.2.0": V12, VERSION: RULES}[version]
    hosts = {}
    for i, req in enumerate(attempts):
        host = req["host"].lower().removesuffix(".")
        if host not in hosts:
            service, category, source = catalog.get(host, (None, "未识别", None))
            hosts[host] = dict(host=host, service=service, category=category,
                               source=source, matched_host=host if source else None,
                               count=0, request_indices=[])
            if version == VERSION and host in EXTRA:
                hosts[host]["endpoint_role"] = EXTRA[host][1]
            if version in ("1.2.0", VERSION) and host in ENDPOINTS:
                hosts[host]["endpoint_role"] = ENDPOINTS[host][1]
        hosts[host]["count"] += req["count"]
        hosts[host]["request_indices"].append(i)
    return dict(version=version, limits=LIMIT, hosts=list(hosts.values()))
