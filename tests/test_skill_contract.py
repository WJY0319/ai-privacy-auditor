"""Keep the installed skill instructions, CLI and web API on the same contract."""
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
from contextlib import redirect_stdout
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pypdf import PdfReader
import yaml

from auditor import agent
from auditor.app import app
from auditor.scan import DEMO, PAGES
from benchmarks.notice_routes import evaluate


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents/skills/ai-privacy-auditor"


class SkillContract(unittest.TestCase):
    def test_published_examples(self):
        _, header, body = (SKILL / "SKILL.md").read_text(encoding="utf8").split("---", 2)
        meta = yaml.safe_load(header)
        self.assertEqual(meta["name"], SKILL.name)
        self.assertTrue(meta["description"])
        ui = yaml.safe_load((SKILL / "agents/openai.yaml").read_text(encoding="utf8"))
        self.assertIn("$" + meta["name"], ui["interface"]["default_prompt"])
        commands = body.split("```sh\n")[1].split("```")[0].strip().splitlines()
        self.assertEqual(len(commands), 2)
        with TemporaryDirectory() as tmp:
            for line in commands:
                args = shlex.split(line)
                self.assertEqual(args[:4], [".venv/bin/python", "-m", "auditor.agent", "--demo"])
                self.assertNotIn("--url", args)
                dest = args.index("--pdf") + 1
                target = Path(tmp) / Path(args[dest]).name
                args[dest] = str(target)
                run = subprocess.run([sys.executable, *args[1:]], cwd=ROOT, capture_output=True,
                                     check=True, timeout=135)
                data = json.loads(run.stdout)
                self.assertTrue(data["simulated"] and data["draft_saved"])
                language = args[args.index("--lang")+1]
                response = TestClient(app).post("/audit", json={"demo": True, "demo_language": language})
                self.assertEqual(response.status_code, 200)
                report = response.json()
                self.assertEqual(data["policy"], report["comparison"]["coverage"])
                self.assertEqual(data["partial"], report.get("partial", False))
                self.assertEqual(data["cookies"], len(report["cookies"]))
                self.assertEqual(data["external_hosts"], len({r["host"] for r in report["third_party_attempts"]}))
                self.assertEqual(len(PdfReader(str(target)).pages) == 1, "--summary" in args)

    def test_web_and_agent_preserve_same_partial_evidence(self):
        home = """<main>Storefront. We never collect information.</main>
          <script>document.cookie='keep=secret; Secure'</script>
          <img src="https://other.example.org/pixel">
          <footer><a href="#privacy">Privacy Policy</a></footer>"""
        with patch.dict(PAGES, {DEMO: home}), TemporaryDirectory() as tmp:
            response = TestClient(app).post("/audit", json={"demo": True, "demo_language": "en"})
            self.assertEqual(response.status_code, 200)
            report = response.json()
            self.assertEqual(report["policy"]["error"], "inline_notice")
            self.assertNotIn("text", report["policy"])
            self.assertTrue(report["partial"])
            self.assertEqual(report["comparison"]["coverage"], "missing")
            self.assertEqual(len(report["cookies"]), 1)
            self.assertEqual(len(report["third_party_attempts"]), 1)
            output = io.StringIO()
            target = Path(tmp) / "incomplete.pdf"
            with redirect_stdout(output):
                self.assertEqual(agent.main(["--demo", "--lang", "en", "--pdf", str(target)]), 0)
            text = " ".join(PdfReader(str(target)).pages[0].extract_text().split())
            self.assertIn("direct policy link or PDF", text)
            self.assertNotIn("Storefront", text)
            self.assertNotIn("secret", text)
            self.assertEqual(json.loads(output.getvalue()), dict(
                simulated=True, partial=report["partial"], policy=report["comparison"]["coverage"],
                cookies=len(report["cookies"]), external_hosts=len(report["third_party_attempts"]),
                human_review_required=True, draft_saved=True, next_step="request_direct_notice_or_pdf"))

    def test_routes(self):
        self.assertEqual(evaluate()["errors"], [])
