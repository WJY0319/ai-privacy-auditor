"""Offline footer cases. Hash routes are paths, ordinary fragments are not."""
from auditor.discovery import choose
from .quality31 import score

CASES = [
    ("Read more", "/#/privacy-policy", True),
    ("Legal", "/#!/privacy/notice", True),
    ("Learn more", "/#/隐私政策", True),
    ("Privacy Policy", "/#/privacy/settings", False),
    ("Privacy", "/privacy/manage-preferences", False),
    ("Privacy policy", "/privacy/delete-my-data", False),
    ("Privacy Policy", "/privacy/withdraw-consent", False),
    ("隐私政策", "/privacy/注销账号", False),
    ("Privacy policy", "/privacy?view=policy", True),
    ("Privacy notice", "/legal#your-rights", True),
    ("Learn more", "/help#privacy-policy", False),
    ("Your privacy rights", "/privacy/request-access", False),
    ("Privacy", "/legal?ref=manage-preferences", True),
    ("Privacy policy", "/privacy-policy#collection", True),
]


def evaluate():
    def match(label, path):
        return bool(choose([dict(label=label, url="https://store.example"+path, footer=True)],
                           "store.example")[0])
    return score(CASES, match)


if __name__ == "__main__":
    print(evaluate())
