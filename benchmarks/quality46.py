"""Offline development cases, independent of live websites and model availability."""
import json
from auditor.discovery import choose
from .quality31 import score

LINKS = [
    ("Privacy and personal information", "/legal", True),
    ("Privacy & security policy", "/legal", True),
    ("Privacy and data protection notice", "/legal", True),
    ("Privacy collection notice", "/legal", True),
    ("Personal information collection statement", "/legal", True),
    ("Privacy policy (Australia)", "/legal", True),
    ("个人信息保护声明", "/legal", True),
    ("个人信息处理规则", "/legal", True),
    ("私隱政策聲明", "/legal", True),
    ("Privacy", "/privacy", True),
    ("Privacy policy for job seekers", "/privacy", False),
    ("Privacy and cookie preferences", "/privacy", False),
    ("Privacy policy for employees", "/legal", False),
    ("Student privacy notice", "/privacy", False),
    ("Privacy policy for children", "/privacy", False),
    ("Privacy policy", "/privacy/previous-versions", False),
    ("Privacy rights request", "/privacy", False),
    ("Privacy policy FAQs", "/privacy", False),
    ("Cookie policy", "/privacy/cookies", False),
    ("隐私政策摘要", "/privacy", False),
    ("儿童隐私政策", "/legal", False),
    ("隐私政策（历史版本）", "/privacy", False),
    ("隐私政策更新说明", "/privacy", False),
    ("Privacy policy", "/privacy/current", True),
]


def evaluate():
    def pick(label, path):
        return bool(choose([dict(label=label, url="https://example.org"+path, footer=True)], "example.org")[0])
    return score(LINKS, pick)


if __name__ == "__main__":
    print(json.dumps(evaluate()))
