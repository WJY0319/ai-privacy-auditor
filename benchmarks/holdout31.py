"""Second probe set, now used for regression after the initial evaluation."""
import json
from .quality31 import score, flag
from auditor.discovery import choose
from auditor import __version__

LINKS = [
    ("Website Privacy Statement", "/en/policy", True),
    ("隱私權政策", "/notice", True),
    ("Privacybeleid", "/nl/beleid", True),
    ("Personvern", "/no/personvern", True),
    ("Datenschutz", "/de", True),
    ("Data protection notice", "/en/data-protection", True),
    ("Privacy settings", "/privacy", False),
    ("Applicant privacy statement", "/hr", False),
    ("Learn about privacy", "/privacy/guides", False),
    ("Create your privacy policy", "/tools/build", False),
    ("条款与条件", "/terms", False),
    ("Cookie policy", "/cookies", False),
]
CLAUSES = [
    ("We don't run analytics.", True),
    ("Google Analytics is never loaded.", True),
    ("我们从未启用访问分析。", True),
    ("This site does not use analytics.", True),
    ("We make no use of analytics.", True),
    ("We do not load Google Analytics.", True),
    ("We do not use analytics. Unless you opt in.", False),
    ("We never use analytics. This excludes mobile apps.", False),
    ("We do not use analytics. Exceptions apply.", False),
    ("We use analytics to measure visits.", False),
    ("我们可能会使用访问分析。", False),
    ("We don't use analytics before consent.", False),
]

if __name__ == "__main__":
    print(json.dumps(dict(
        links=score(LINKS, lambda label, path: bool(choose([
            dict(label=label, url="https://example.org"+path, footer=True)], "example.org")[0])),
        denials=score(CLAUSES, lambda text: flag(text, __version__))), indent=2))
