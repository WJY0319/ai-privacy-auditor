"""Offline, exact-host hints. Never infer a data transfer from a service label."""

VERSION = "1.0.0"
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
LIMIT = "按完整主机名匹配。分类只说明服务的常见用途，不能确认请求成功、追踪行为、传输内容或接收方所在地。"


def classify(attempts, version=VERSION):
    catalog = LEGACY if version == "0.4.0" else RULES
    hosts = {}
    for i, req in enumerate(attempts):
        host = req["host"].lower().removesuffix(".")
        if host not in hosts:
            service, category, source = catalog.get(host, (None, "未识别", None))
            hosts[host] = dict(host=host, service=service, category=category,
                               source=source, matched_host=host if source else None,
                               count=0, request_indices=[])
        hosts[host]["count"] += req["count"]
        hosts[host]["request_indices"].append(i)
    return dict(version="0.4.0" if catalog is LEGACY else VERSION, limits=LIMIT, hosts=list(hosts.values()))
