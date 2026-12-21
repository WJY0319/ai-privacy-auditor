"""Third probe set. First-run misses documented before conversion to regression cases."""
import json
from auditor import __version__
from auditor.discovery import choose
from .quality31 import flag, score

LINKS = [
    ("Online Privacy Notice", "/legal/information", True),
    ("個人情報保護方針", "/jp/legal", True),
    ("Privatlivspolitik", "/dk/legal", True),
    ("Datenschutzerklärung der Stiftung", "/de/recht", True),
    ("隱私政策", "/tw", True),
    ("Confidentialité", "/fr/mentions", True),
    ("Cookie settings", "/settings", False),
    ("Download our privacy policy checklist", "/checklist", False),
    ("Privacy notice for job applicants", "/jobs", False),
    ("Read our blog", "/stories", False),
    ("Security overview", "/security", False),
    ("Privacy policy for contractors", "/partners", False),
]
CLAUSES = [
    ("Our website does not use analytics.", True),
    ("We do not load analytics tools.", True),
    ("We never enable Google Analytics.", True),
    ("我们不会启用第三方分析。", True),
    ("本站未使用访问分析服务。", True),
    ("No analytics tools are used.", True),
    ("We never use analytics unless you agree.", False),
    ("Google Analytics is not used on payment pages.", False),
    ("我们不使用访问分析。除非您明确同意。", False),
    ("We never use analytics. This restriction does not cover mobile visits.", False),
    ("We use analytics only for troubleshooting.", False),
    ("We do not use analytics for children.", False),
]

if __name__ == "__main__":
    print(json.dumps(dict(
        links=score(LINKS, lambda label, path: bool(choose([
            dict(label=label, url="https://example.org"+path, footer=True)], "example.org")[0])),
        denials=score(CLAUSES, lambda text: flag(text, __version__))), indent=2))
