"""Development regression set for direct analytics denials, not site accuracy."""
import json
from benchmarks.quality31 import flag, score

CASES = [(s, True) for s in (
    "We do not use analytics.", "We never use analytics services.",
    "This website does not use analytics tools.", "We don't use any analytics.",
    "Our site does not load Google Analytics.", "We use no analytics.",
    "本网站不使用访问分析工具。", "我们没有使用第三方分析。", "本站未启用访问分析。",
    "Analytics services are never used.", "We do not use Google Analytics.",
    "No analytics tools are used.",
)] + [(s, False) for s in (
    "We never use analytics.\n\nHowever, exceptions apply.",
    "We never use analytics. This excludes our mobile application.",
    "We never use analytics. The exception is our help centre.",
    "We never use analytics.\n• Except on checkout pages.",
    "我们不使用访问分析。\n\n但以下情况除外。",
    "We never use analytics. This applies only to guests.",
    "We do not use analytics for advertising.", "We use no analytics before consent.",
    "Our vendors do not use analytics.", "We never use analytics unless you agree.",
    "We do not use any analytics cookies.", "We do not use Mixpanel analytics.",
    "Analytics may be disabled.", "No analytics tools are used without permission.",
    "We use analytics.", "我们没有使用第三方分析来投放广告。",
)]


def evaluate(version):
    return score(CASES, lambda text: flag(text, version))


if __name__ == "__main__":
    print(json.dumps({v: evaluate(v) for v in ("3.3.0", "3.4.0")}, indent=2))
