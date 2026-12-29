"""Development cases for event attempts, independent of delivery or legal status."""
from auditor.services import request_role

# Explicitly selected positive, neighboring and ambiguous routes. All inputs synthetic.
CASES = [
    ("www.facebook.com", "/tr", "GET", "image", "id=123&ev=PageView", True),
    ("www.facebook.com", "/tr/", "GET", "image", "ev=Purchase&id=456", True),
    ("us.i.posthog.com", "/i/v0/e/", "POST", "fetch", "", True),
    ("eu.i.posthog.com", "/i/v0/e/", "POST", "xhr", "", True),
    ("www.google-analytics.com", "/g/collect", "GET", "image", "", True),
    ("api.segment.io", "/v1/track", "POST", "fetch", "", True),
    ("plausible.io", "/api/event", "POST", "ping", "", True),
    ("www.google-analytics.com", "/g/collect", "GET", "document", "", False),
    ("api.segment.io", "/v1/track", "POST", "document", "", False),
    ("www.facebook.com", "/tr", "GET", "document", "id=123&ev=PageView", False),
    ("www.facebook.com", "/tr", "GET", "image", "id=123", False),
    ("www.facebook.com", "/share", "GET", "image", "id=123&ev=PageView", False),
    ("www.facebook.com.example.org", "/tr", "GET", "image", "id=123&ev=PageView", False),
    ("connect.facebook.net", "/en_US/fbevents.js", "GET", "script", "", False),
    ("cdn.segment.com", "/v1/projects/demo/settings", "GET", "fetch", "", False),
    ("us.i.posthog.com", "/flags/", "POST", "fetch", "", False),
    ("eu.i.posthog.com", "/i/v0/e/", "OPTIONS", "fetch", "", False),
    ("us.i.posthog.com", "/i/v0/e/extra", "POST", "fetch", "", False),
    ("plausible.io", "/api/event", "GET", "script", "", False),
]


def evaluate(predict=request_role):
    counts = dict(tp=0, tn=0, fp=0, fn=0)
    for host, path, method, resource, query, expected in CASES:
        detected = predict(host, path, method, resource, query=query) == "events"
        counts[("t" if detected == expected else "f") + ("p" if detected else "n")] += 1
    return counts


if __name__ == "__main__":
    print(evaluate())
