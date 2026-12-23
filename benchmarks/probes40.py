"""Second-pass cases kept apart from the v4.0 rule edits. No network required."""
import json

from auditor import __version__
from auditor.discovery import choose
from benchmarks import probes34
from benchmarks.quality31 import score

LINKS = [
    ("Our privacy policy", "/important", True),
    ("Privacy and cookie policy", "/legal", True),
    ("Data protection statement", "/about", True),
    ("Read our privacy notice", "/help", True),
    ("Privacy & data protection", "/documents", True),
    ("个人信息保护政策", "/about", True),
    ("客户隐私声明", "/data", True),
    ("Politique de confidentialité", "/fr/avis", True),
    ("Recruitment privacy policy", "/work", False),
    ("Privacy policy for vendors", "/terms", False),
    ("Privacy policy FAQs", "/questions", False),
    ("Staff privacy notice", "/team", False),
    ("Privacy preferences", "/privacy", False),
    ("Archived privacy notice", "/policies", False),
    ("Data subject access request", "/privacy/request", False),
    ("Terms of use", "/legal", False),
]


def evaluate():
    def link(label, path):
        return bool(choose([dict(label=label, url="https://example.org"+path, footer=True)], "example.org")[0])
    return dict(links=score(LINKS, link), denials=probes34.evaluate(__version__))


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
