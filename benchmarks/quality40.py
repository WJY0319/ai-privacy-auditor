"""Offline, labelled link and wording checks. Run with python -m benchmarks.quality40."""
import json
from auditor import __version__
from auditor.discovery import choose
from benchmarks import quality31, holdout31, quality34

# One general notice per candidate. Special audiences and requests are not general notices.
EXTRA = [
    ("Privacy & cookies", "/legal", True),
    ("Privacy and cookies policy", "/legal", True),
    ("Website privacy and data protection", "/legal", True),
    ("Our privacy practices", "/legal", True),
    ("Privacy collection statement", "/legal", True),
    ("隐私保护政策", "/about", True),
    ("網站隱私權聲明", "/about", True),
    ("Privacy policy for job candidates", "/careers", False),
    ("Privacy Policy for Staff", "/legal", False),
    ("Supplier privacy statement", "/legal", False),
    ("Privacy notice for recruitment", "/legal", False),
    ("Privacy policy archive", "/privacy/archive", False),
    ("Previous privacy policies", "/privacy/old", False),
    ("Privacy request form", "/privacy/request", False),
    ("Cookie preferences", "/privacy/preferences", False),
    ("Privacy policy", "/legal", True),
    ("Privacy and cookie settings", "/privacy/settings", False),
    ("隐私政策历史版本", "/privacy", False),
]


def evaluate(version=__version__):
    def selected(label, path):
        candidate = dict(label=label, url="https://example.org"+path, footer=True)
        return bool(choose([candidate], "example.org")[0])

    result = {}
    for name, cases, predict in (
        ("links", quality31.LINKS + holdout31.LINKS + EXTRA, selected),
        ("denials", list(dict.fromkeys(quality31.CLAUSES + holdout31.CLAUSES + quality34.CASES)),
         lambda text: quality31.flag(text, version)),
    ):
        rows = list(dict.fromkeys(cases))
        result[name] = dict(total=len(rows), **quality31.score(rows, predict))
    return result


if __name__ == "__main__":
    print(json.dumps(dict(version=__version__, results=evaluate()), indent=2))
