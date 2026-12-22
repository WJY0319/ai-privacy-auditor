"""Additional wording probes kept separate from the rule development set."""
from benchmarks.quality31 import score, flag

PROBES = [
    ("We don't use any Google Analytics services.", True),
    ("Analytics tools are not enabled.", True),
    ("本站没有使用访问分析服务。", True),
    ("We use no Google Analytics.", True),
    ("Our website does not enable analytics services.", True),
    ("We have never used analytics.", True),
    ("No analytics software is used.", True),
    ("本网站从不加载第三方分析工具。", True),
    ("We don't use any Google Analytics services until consent.", False),
    ("We never use analytics.\n\n* This is limited to anonymous browsing.", False),
    ("Our website does not enable analytics services for minors.", False),
    ("本网站从不加载第三方分析工具。\n\n不过付费账户除外。", False),
    ("We never use analytics. This applies to our blog only.", False),
    ("We never use analytics.\n1. Exceptions include embedded audio.", False),
    ("We use no Google Analytics advertising features.", False),
    ("Analytics tools are not enabled by default.", False),
]


def evaluate(version):
    return score(PROBES, lambda text: flag(text, version))


if __name__ == "__main__":
    for version in ("3.3.0", "3.4.0"):
        print(version, evaluate(version))
