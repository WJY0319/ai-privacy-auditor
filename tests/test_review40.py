import unittest
from auditor import __version__
from auditor.brief import overview
from auditor.compare import compare
from auditor.discovery import choose
from auditor.services import classify
from benchmarks import quality40, probes40


class Review40(unittest.TestCase):
    def test_link_and_wording_regressions(self):
        for results in (quality40.evaluate(), probes40.evaluate()):
            for counts in results.values():
                self.assertEqual(counts["errors"], [])

    def test_general_notice_first(self):
        links = [dict(label=label, url="https://shop.example.org/"+path, footer=True)
                 for label, path in [("Staff privacy policy", "jobs"),
                                     ("Previous privacy policies", "privacy/old"),
                                     ("Privacy and cookies", "info"),
                                     ("Privacy request form", "privacy/request"),
                                     ("Website Privacy Policy", "legal")]]
        self.assertEqual(choose(links, "shop.example.org"), ("https://shop.example.org/legal", False))
        self.assertEqual(choose(links[:-1], "shop.example.org"), ("https://shop.example.org/info", False))
        self.assertEqual(choose([dict(links[2], footer=False)], "shop.example.org"), (None, False))

    def test_version_preserves_context_and_evidence(self):
        for host in ("www.google-analytics.com", "cdn.amplitude.com", "api2.amplitude.com"):
            for text in ("We never use analytics.\n\nExcept for billing.",
                         "We do not use Amplitude.", "We never use analytics."):
                data = dict(policy=dict(text=text), cookies=[],
                            services=classify([dict(host=host, count=1)]))
                old, new = [dict(data, version=v) for v in ("3.9.1", __version__)]
                self.assertEqual(compare(new), compare(old))
                self.assertEqual(overview(new), overview(old))
                self.assertEqual(compare(new)["coverage"], "extracted")
        data["policy"]["truncated"] = True
        self.assertEqual(compare(new)["coverage"], "partial")
        self.assertNotEqual(compare(new)["rows"][0]["status"], "潜在差异，需核实")
