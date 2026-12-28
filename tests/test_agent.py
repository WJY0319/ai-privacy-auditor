import io
import json
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import unicodedata
from unittest.mock import patch

from pypdf import PdfReader

from auditor import agent


class AgentTests(unittest.TestCase):
    def test_guard_before_visit(self):
        with TemporaryDirectory() as tmp, patch.object(agent, "scan") as visit:
            saved = Path(tmp) / "saved.pdf"
            saved.write_bytes(b"keep")
            for args in (["--url", "https://example.org/"],
                         ["--authorized", "--url", "https://example.org/?token=secret"],
                         ["--url", "https://user@example.org", "--authorized"],
                         ["--demo", "--pdf", str(saved)], ["--demo", "--summary"],
                         ["--demo", "--url", "https://example.org/"]):
                with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                    agent.main(args)
            visit.assert_not_called()
            with self.assertRaises(FileExistsError):
                agent.save(saved, b"%PDF-1.7")
            self.assertEqual(saved.read_bytes(), b"keep")

    def test_partial_without_raw_content(self):
        report = dict(demo=False, partial=True, comparison=dict(coverage="missing"),
                      third_party_attempts=[dict(host="private.example")]*2,
                      cookies=[dict(name="secret")])
        output = io.StringIO()
        with patch.object(agent, "scan", return_value={}) as visit, \
                patch.object(agent, "finish", return_value=report), redirect_stdout(output):
            self.assertEqual(agent.main(["--url", "https://example.org/", "--authorized"]), 0)
        visit.assert_awaited_once_with("https://example.org/", False, "en")
        self.assertEqual(json.loads(output.getvalue()), dict(simulated=False, partial=True,
            policy="missing", external_hosts=1, cookies=1, human_review_required=True))

    def test_no_link_does_not_mean_no_policy(self):
        report = dict(demo=False, partial=True, comparison=dict(coverage="missing"),
                      policy={"status": "未发现候选链接"}, third_party_attempts=[], cookies=[])
        output = io.StringIO()
        with patch.object(agent, "scan", return_value={}), patch.object(agent, "finish", return_value=report), redirect_stdout(output):
            self.assertEqual(agent.main(["--url", "https://example.org/", "--authorized"]), 0)
        self.assertEqual(json.loads(output.getvalue())["next_step"], "locate_current_notice")

    def test_offline_draft(self):
        with TemporaryDirectory() as tmp:
            for lang, short, mark, fixture in (
                    ("en", True, "Human review required", "SIMULATED EXAMPLE"),
                    ("zh", False, "待人工复核", "模拟示例")):
                path = Path(tmp) / (lang + ".pdf")
                output = io.StringIO()
                args = ["--demo", "--lang", lang, "--pdf", str(path)]
                with redirect_stdout(output):
                    self.assertEqual(agent.main(args + (["--summary"] if short else [])), 0)
                result = json.loads(output.getvalue())
                self.assertTrue(result["simulated"] and result["draft_saved"])
                self.assertNotIn("example.", output.getvalue())
                pages = PdfReader(io.BytesIO(path.read_bytes())).pages
                text = unicodedata.normalize("NFKC", "".join(page.extract_text() for page in pages))
                self.assertIn(mark, text)
                self.assertIn(fixture, text)
                self.assertEqual("metrics.example.org" in text, not short)
                self.assertEqual(len(pages) == 1, short)
