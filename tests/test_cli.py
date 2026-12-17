import io
import json
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from auditor.cli import main


class Automation(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.before = self.root / "old.json"
        self.after = self.root / "current.json"
        self.rules = self.root / "config.yml"
        self.output = self.root / "output"
        self.data = dict(version="1.3.0", demo=True, final_host="shop.example.com",
                         third_party_attempts=[], cookies=[], policy={"text":"180 days"})
        self.before.write_text(json.dumps(self.data))
        self.data.update(policy={"text":"90 days"}, third_party_attempts=[{"host":"new.example.org"}],
                         cookies=[dict(name="theme",domain="example.com",secure=True,httpOnly=False,sameSite="Lax")])
        self.after.write_text(json.dumps(self.data))
        self.enterContext(redirect_stderr(io.StringIO()))
        self.console = self.enterContext(redirect_stdout(io.StringIO()))

    def run_diff(self, *extra):
        with patch("auditor.cli.scan", side_effect=AssertionError("offline only")):
            return main(["compare",str(self.before),str(self.after),"--out",str(self.output),*extra])

    def result(self):
        return json.loads((self.output/"report.json").read_text())["automation"]

    def test_missing_baseline(self):
        with patch("auditor.cli.scan", side_effect=AssertionError("no visit")):
            self.assertEqual(main(["scan","--demo","original","--fail-on-change"]),2)

    def test_source_change(self):
        self.data["policy"]["source"] = "https://example.org/other"
        self.after.write_text(json.dumps(self.data))
        self.assertEqual(self.run_diff("--fail-on-change"),2)
        self.assertEqual(self.result()["policy"],"incomplete")

    def test_changes(self):
        self.assertEqual(self.run_diff(), 0)
        self.assertEqual(self.run_diff("--fail-on-change"), 1)
        self.assertEqual(self.result()["review"], ["new_third_party","new_cookie","policy_changed"])
        for private in ("theme","new.example.org","90 days"):
            self.assertNotIn(private, self.console.getvalue())
            self.assertNotIn(private, (self.output/"summary.md").read_text())

    def test_exact_allowlist(self):
        for name, status in [("NEW.example.org",0),("example.org",1)]:
            self.rules.write_text(f"allowed_domains: [{name}]\nchecks: {{new_cookie: false, policy_changed: false}}")
            self.assertEqual(self.run_diff("--config",str(self.rules),"--fail-on-change"),status)
            self.assertEqual(self.result()["changes"]["hosts"]["added"], ["new.example.org"])

    def test_config_errors(self):
        for value in ("checks: {typo: true}", "checks: {new_cookie: 'false'}", "allowed_domains: ['*.org']",
                      "checks: {}\nchecks: {}", "!!python/object:builtins.object {}"):
            self.rules.write_text(value)
            self.assertEqual(self.run_diff("--config",str(self.rules)),2)

    def test_incomplete(self):
        self.data.update(policy={"text":""})
        self.after.write_text(json.dumps(self.data))
        self.assertEqual(self.run_diff("--fail-on-change"),2)
        self.assertEqual(self.result()["policy"],"missing")
        self.assertNotIn("policy_changed",self.result()["review"])

    def test_protect_baseline(self):
        self.before = self.root / "report.json"
        self.before.write_text(json.dumps(self.data))
        self.assertEqual(self.run_diff("--fail-on-change"),0)
        self.assertEqual(self.run_diff("--out",str(self.root)),2)
        self.after.write_text("invalid")
        self.assertEqual(self.run_diff(),2)
