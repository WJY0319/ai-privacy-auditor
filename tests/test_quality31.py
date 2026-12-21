import unittest

from auditor.compare import compare
from auditor.discovery import choose
from auditor.services import classify
from benchmarks.quality31 import evaluate, flag
from benchmarks.holdout31 import LINKS, CLAUSES
from benchmarks import probes31


class Quality(unittest.TestCase):
    def test_regression(self):
        for counts in evaluate("3.1.0").values():
            self.assertEqual((counts["tp"], counts["tn"]), (12, 12))
            self.assertFalse(counts["errors"])
        for label, path, expected in LINKS + probes31.LINKS:
            link = dict(label=label, url="https://example.org"+path, footer=True)
            self.assertEqual(bool(choose([link], "example.org")[0]), expected, label)
        for text, expected in CLAUSES + probes31.CLAUSES:
            self.assertEqual(flag(text, "3.1.0"), expected, text)

    def test_context_and_legacy(self):
        for separator in (" ", "\n"):
            body = "We never use analytics."+separator+"However, regional exceptions apply."
            report = dict(policy=dict(text=body), cookies=[], services=classify([
                dict(host="www.google-analytics.com", count=1)]))
            old = compare(dict(report, version="3.0.1"))
            self.assertEqual(old["version"], "0.7.0")
            self.assertTrue(old["rows"][0]["citations"][0]["denial"])
            current = compare(dict(report, version="3.1.0"))
            self.assertEqual(current["version"], "0.8.0")
            ref = current["rows"][0]["citations"][0]
            self.assertEqual(ref["wording"], "mixed")
            self.assertFalse(ref["denial"])
            self.assertEqual(ref["exception"]["line"], len(body.splitlines()))
            self.assertIn(ref["exception"]["quote"], body)

    def test_real_notice_beats_decoys(self):
        links = [dict(label="Privacy policy generator", url="https://example.org/tools"),
                 dict(label="Privacy", url="https://example.org/legal", footer=True)]
        self.assertEqual(choose(links, "example.org"), (links[1]["url"], False))
