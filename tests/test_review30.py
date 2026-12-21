import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from auditor.app import finish
from auditor.compare import compare
from auditor.decision import wording_check
from auditor.policy import analyze
from auditor.replay import main
from auditor.services import classify, ENDPOINTS
from benchmarks.review30 import CASES
from benchmarks.holdout26 import CASES as ORIGINAL


def sample(text, host="api2.amplitude.com", **options):
    events = [dict(host=host, type="fetch", count=1)]
    return finish(dict(third_party_attempts=events, cookies=[], services=classify(events),
                       policy=dict(text=text, **analyze(text), **options)), [])


def row(*args, **kwargs):
    return sample(*args, **kwargs)["comparison"]["rows"][0]


class Review30(unittest.TestCase):
    def test_gate(self):
        for topic, text, expected in CASES + ORIGINAL:
            for stance in ("肯定", "否定", "有条件", "不明确"):
                code, cue = wording_check(topic, text, stance)
                self.assertEqual(code == "suggest", expected == stance, (text, stance))
                if cue:
                    self.assertIn(cue, text)

    def test_endpoint_versions_and_lookalikes(self):
        for host, (name, role, _) in ENDPOINTS.items():
            events = [dict(host=host.upper()+".", count=1), dict(host=host+".example.org", count=1)]
            match, fake = classify(events)["hosts"]
            self.assertEqual((match["service"], match["endpoint_role"]), (name, role))
            self.assertIsNone(fake["service"])
            self.assertIsNone(classify(events, "1.1.0")["hosts"][0]["service"])

    def test_scope(self):
        self.assertEqual(row("We never use Google Analytics.")["citations"], [])
        self.assertEqual(row("We use analytics.")["citations"][0]["scope"], "category")
        self.assertEqual(row("We never use Amplitude.")["status"], "潜在差异，需核实")
        self.assertEqual(row("We never use Amplitude.", "cdn.amplitude.com")["status"], "用途待核实")
        self.assertEqual(row("We never use PostHog.", "us.i.posthog.com")["status"], "用途待核实")
        self.assertEqual(row("We segment our analytics by region.", "api.segment.io")["citations"][0]["scope"], "category")

    def test_counterexample_and_offsets(self):
        text = "We never use Amplitude.\n"*4 + "   We use analytics after consent."
        result = row(text)
        self.assertEqual(result["status"], "有相关表述")
        self.assertEqual([r["line"] for r in result["citations"]], [1, 2, 5])
        for ref in result["citations"]:
            self.assertTrue(text.splitlines()[ref["line"]-1].startswith(ref["quote"], ref["start"]))
        self.assertTrue(row("We use Amplitude for "+"x"*180)["citations"][0]["partial"])

    def test_clipped_vendor_is_still_visible(self):
        text = "Analytics " + "x" * 150 + " Amplitude."
        ref = row(text)["citations"][0]
        self.assertIn("Amplitude", ref["quote"])
        self.assertTrue(text.startswith(ref["quote"], ref["start"]))
        self.assertTrue(ref["partial"])

    def test_source_gaps(self):
        for option in [dict(truncated=True), dict(empty_pages=[2]), dict(status="正文较短，可能仅为简介")]:
            self.assertEqual(row("We never use analytics.", **option)["status"], "原文覆盖不足")
        self.assertEqual(row("")["coverage"], "missing")

    def test_old_comparison(self):
        report = sample("We never use Google Analytics.", "www.clarity.ms")
        report["version"] = "2.9.0"
        report["services"] = classify(report["third_party_attempts"], "1.1.0")
        old = compare(report)
        self.assertEqual(old["version"], "0.6.0")
        self.assertNotIn("coverage", old)
        self.assertEqual(old["rows"][0]["status"], "潜在差异，需核实")

    def test_replay_checks_derived_fields(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            path = Path(tmp) / "demo.json"
            with patch.object(sys, "argv", ["replay", str(path)]):
                report = sample("We use Amplitude.")
                path.write_text(json.dumps(report))
                main()
                report["comparison"]["rows"][0]["citations"][0]["scope"] = "category"
                path.write_text(json.dumps(report))
                with self.assertRaises(SystemExit):
                    main()
                del report["comparison"]
                path.write_text(json.dumps(report))
                with self.assertRaises(SystemExit):
                    main()
