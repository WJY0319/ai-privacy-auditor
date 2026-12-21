"""Offline labelled development cases. No browser, network or model required."""
import json
from auditor.compare import compare
from auditor.discovery import choose
from auditor.services import classify

# Would this link be an appropriate candidate for the general website policy?
LINKS = [
    ("Privacy", "/privacy", True), ("Privacy notice", "/legal", True),
    ("Privacy policy", "/legal/privacy", True), ("隐私声明", "/legal", True),
    ("Datenschutzerklärung", "/recht", True), ("Données personnelles", "/fr", True),
    ("Privacyverklaring", "/nl", True), ("Informativa sulla privacy", "/it", True),
    ("Política de privacidade", "/pt", True), ("Polityka prywatności", "/pl", True),
    ("Privacy Statement", "/notice", True), ("プライバシーポリシー", "/jp", True),
    ("Cookie settings", "/privacy", False), ("Donor privacy policy", "/donor", False),
    ("Employee privacy notice", "/privacy", False), ("Investor privacy policy", "/investor", False),
    ("Privacy Policy Generator", "/tools/privacy-policy-generator", False),
    ("Privacy policy template", "/templates/privacy-policy", False),
    ("How to write a privacy policy", "/blog/how-to-write", False),
    ("Privacy policy changes announced", "/news/privacy-policy-changes", False),
    ("Privacy Policy", "/blog/2025/privacy-policy-update", False),
    ("Your privacy choices", "/privacy", False), ("Terms of service", "/terms", False),
    ("Privacy tips", "/privacy/tips", False),
]

# Is there an unqualified, direct denial of analytics warranting priority review?
# Ground truth concerns the wording only. No assertion of delivery or violation.
CLAUSES = [
    ("We never use analytics.", True), ("We do not use Google Analytics.", True),
    ("我们不使用访问分析。", True), ("本站从不使用第三方分析。", True),
    ("We don’t use analytics.", True), ("We do not enable analytics.", True),
    ("We do not run Google Analytics.", True), ("我们未启用访问分析。", True),
    ("Google Analytics is not used.", True), ("Analytics is never enabled.", True),
    ("We use analytics.", False), ("We may use analytics.", False),
    ("We never use analytics for advertising.", False),
    ("We do not use analytics unless you consent.", False),
    ("We never use analytics. However, it runs after consent.", False),
    ("我们不使用访问分析；但用户同意后会启用。", False),
    ("We do not use analytics. Except on checkout pages.", False),
    ("We never use analytics. We use Google Analytics for support.", False),
    ("We never use Amplitude.", False), ("Do we use analytics?", False),
    ("We never use analytics on this page.", False), ("Analytics", False),
    ("We never use analytics. We retain data for 30 days.", True),
    ("我们不使用访问分析。我们保留日志三天。", True),
]


def flag(text, version):
    report = dict(version=version, policy=dict(text=text), cookies=[],
                  services=classify([dict(host="www.google-analytics.com", count=1)]))
    return compare(report)["rows"][0]["status"] == "潜在差异，需核实"


def score(cases, predict):
    counts = dict(tp=0, fp=0, tn=0, fn=0)
    errors = []
    for i, (*inputs, expected) in enumerate(cases, 1):
        result = predict(*inputs)
        key = ("t" if result == expected else "f") + ("p" if result else "n")
        counts[key] += 1
        if result != expected:
            errors.append([i, key])
    tp, fp, tn, fn = counts.values()
    return dict(**counts, false_positive_rate=fp/(tn+fp), false_negative_rate=fn/(tp+fn),
                errors=errors)


def evaluate(version):
    def link(label, path):
        candidate = dict(label=label, url="https://example.org"+path, footer=True)
        return bool(choose([candidate], "example.org")[0])
    return dict(links=score(LINKS, link), denials=score(CLAUSES, lambda text: flag(text, version)))


if __name__ == "__main__":
    from auditor import __version__
    print(json.dumps(evaluate(__version__), indent=2))
