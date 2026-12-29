import unittest
from auditor.services import classify, request_role, VERSION
from benchmarks import archive51 as bench, evidence50
from tests.test_evidence50 import result


class Archive(unittest.TestCase):
    def test_metrics(self):
        self.assertFalse(set(bench.DEV) & set(bench.HOLDOUT))
        self.assertFalse(set(bench.FRESH) & set(bench.DEV + bench.HOLDOUT))
        self.assertIsNone(bench.label(["Analytics", "CDN"]))
        self.assertIsNone(bench.label([]))
        self.assertIsNone(bench.score({}, VERSION)["recall"])
        a, b, c = "script.hotjar.com", "unknown.hotjar.com", "cdn.jsdelivr.net"
        samples = {a: True, b: True, c: False}
        self.assertEqual(bench.score(samples, VERSION)["fnr"], .5)
        grouped = bench.score(samples, VERSION, {a: "a", b: "a", c: "b"})
        self.assertEqual((grouped["recall"], grouped["fpr"]), (1, 0))
        self.assertEqual(bench.score({a: False}, VERSION)["fpr"], 1)
        words = "one two three four five six"
        self.assertEqual(bench.coverage(words, words), (1, 1))
        self.assertEqual(bench.coverage(words, ""), (0, None))

    def test_floodlight_is_only_a_service_hint(self):
        for prefix in ["", "a", "12a", "x.12", "１２"]:
            self.assertIsNone(classify([dict(host=prefix+".fls.doubleclick.net", count=1)])["hosts"][0]["service"])
        for host in ["123.fls.doubleclick.net.evil.org", "123.flsxdoubleclick.net"]:
            self.assertEqual(request_role(host, "/", "GET", "document"), "")
        host = "123.FLS.doubleclick.net."
        self.assertEqual(request_role(host, "/", "GET", "document"), "sdk_api")
        item = dict(host=host, count=1, type="document")
        self.assertIsNone(classify([item], "1.4.0")["hosts"][0]["service"])
        report = result("We never use advertising.", [item], VERSION)
        row = report["comparison"]["rows"][0]
        self.assertEqual(row["provider"], "Google Floodlight")
        self.assertEqual(row["endpoint_role"], "sdk_api")
        self.assertNotEqual(row["status"], "潜在差异，需核实")

    def test_named_assets(self):
        self.assertFalse(evidence50.evaluate(VERSION)["errors"])
        for host, vendor in [("script.crazyegg.com", "Crazy Egg"), ("sb.scorecardresearch.com", "Comscore"),
                             ("static.chartbeat.com", "Chartbeat"), ("pixel.quantserve.com", "Quantcast"),
                             ("static.hotjar.com", "Hotjar"), ("edge.eu1.fullstory.com", "Fullstory"),
                             ("cdn.mouseflow.com", "Mouseflow"), ("cdn.eu.amplitude.com", "Amplitude")]:
            req = dict(host=host, type="script", count=1)
            self.assertIsNone(classify([req], "1.4.0")["hosts"][0]["service"])
            report = result(f"We use Google Analytics. We never use {vendor}.", [req], VERSION)
            row = report["comparison"]["rows"][0]
            self.assertEqual((row["provider"], row["endpoint_role"]), (vendor, "asset"))
            self.assertEqual([ref["quote"] for ref in row["citations"]], [f"We never use {vendor}."])
            self.assertEqual(row["status"], "用途待核实")
