"""Targeted synthetic cases, not an estimate of production accuracy."""
import json

from auditor.compare import compare
from auditor.services import classify, request_role
from benchmarks.quality31 import score

GA = "www.google-analytics.com"
EVENT = (GA, "/mp/collect", "POST", "fetch")
CASES = [
    (EVENT, "We never use analytics.", True),
    (EVENT, "我们不使用访问分析。", True),
    (EVENT, "We never use Google Analytics 4.", True),
    (EVENT, "We do not use GA4.", True),
    (EVENT, "For children:\nWe never use analytics.", False),
    (EVENT, "Before consent:\n\nWe never use Google Analytics.", False),
    (EVENT, "对于未成年人：\n我们不使用访问分析。", False),
    (EVENT, "我们不使用访问分析。该规定仅适用于未登录用户。", False),
    (EVENT, "We never use analytics. This only applies to guests.", False),
    (EVENT, "We never use analytics. Once you opt in, we enable it.", False),
    (EVENT, "We never use analytics unless you agree.", False),
    (EVENT, "We never use Adobe Analytics.", False),
    (EVENT, "We never use analytics.\nWe may use GA4 after consent.", False),
    (EVENT, "We do not use analytics for advertising.", False),
    ((GA, "/analytics.js", "GET", "script"), "We never use analytics.", False),
    ((GA, "/mp/collect", "OPTIONS", "other"), "We never use analytics.", False),
    ((GA, "/collect/help", "GET", "document"), "We never use analytics.", False),
    (("plausible.io", "/api/event", "POST", "fetch"), "We never use Plausible Analytics.", True),
    (("plausible.io", "/js/script.js", "GET", "script"), "We never use analytics.", False),
    (("api2.amplitude.com", "/2/httpapi", "POST", "fetch"), "We never use Amplitude.", True),
    (("api2.amplitude.com", "/health", "GET", "fetch"), "We never use Amplitude.", False),
    (("gateway.umami.is", "/api/send", "POST", "fetch"), "We do not use Umami.", True),
    (("gateway.umami.is.example.org", "/api/send", "POST", "fetch"), "We do not use Umami.", False),
    (("cloud.umami.is", "/script.js", "GET", "script"), "We never use analytics.", False),
    (("api.segment.io", "/v1/track", "POST", "fetch"), "We never use analytics.", True),
    (("api.segment.io", "/v1/track", "GET", "script"), "We never use analytics.", False),
]


def evaluate(version):
    def predict(request, text):
        host, path, method, resource = request
        item = dict(host=host, type=resource, count=1)
        if version in ("1.4.0", "1.5.0", "1.6.0", "1.7.0", "1.8.0"):
            item["role"] = request_role(*request)
        result = compare(dict(version="5.0.0", services=classify([item], version),
                              policy=dict(text=text), cookies=[]))
        return result["rows"][0]["status"] == "潜在差异，需核实"
    return score(CASES, predict)


if __name__ == "__main__":
    print(json.dumps({v: evaluate(v) for v in ("1.3.0", "1.4.0")}, indent=2))
