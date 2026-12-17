import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from auditor import __version__
from auditor.app import app
from auditor.local_ai import ollama_api


class Deployment(unittest.TestCase):
    def test_health(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/health").json(), {"status":"ok", "version":__version__})
            self.assertEqual(client.get("/health", headers={"Host":"unknown.example"}).status_code, 400)

    def test_model_destination(self):
        for setting, host in [("host","host.docker.internal"), ("","127.0.0.1"),
                              ("https://example.org","127.0.0.1")]:
            with patch.dict(os.environ, AUDITOR_OLLAMA=setting):
                self.assertEqual(ollama_api(), f"http://{host}:11434/api/")
