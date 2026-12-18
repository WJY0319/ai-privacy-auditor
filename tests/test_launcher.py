import socket
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from auditor.launch import HOST, ready, reserve


class Launcher(unittest.TestCase):
    def test_occupied(self):
        with socket.socket() as busy, socket.socket() as new:
            busy.bind((HOST, 0))
            busy.listen()
            port = busy.getsockname()[1]
            chosen = reserve(new, port)
            self.assertNotEqual(chosen, port)
            self.assertEqual(new.getsockname(), (HOST, chosen))

    @patch("auditor.launch.webbrowser.open")
    def test_open_only_when_ready(self, launch):
        server = SimpleNamespace(started=True, should_exit=False)
        url = "http://127.0.0.1:8769/"
        ready(server, url, False)
        server.should_exit = True
        ready(server, url, True)
        launch.assert_not_called()
        server.should_exit = False
        ready(server, url, True)
        launch.assert_called_once_with(url)

    @patch("auditor.launch.sync_playwright", side_effect=OSError("Chrome missing"))
    def test_missing_browser_allows_pdf(self, _):
        from auditor.launch import check_browser
        self.assertFalse(check_browser())

    def test_portable_browser_is_local(self):
        from pathlib import Path
        import sys
        from auditor.scan import browser_options, bundled_browser
        with patch.object(sys, "frozen", True, create=True):
            expected = bundled_browser(Path(sys.executable).resolve().parent, sys.platform)
            self.assertEqual(browser_options(), {"executable_path": str(expected)})
            self.assertIn("browser", expected.parts)

    def test_archive_integrity_before_unpack(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from packaging_native.chromium import install, SNAPSHOTS
        with TemporaryDirectory() as folder:
            root = Path(folder)
            downloads = root / "build" / "downloads"
            downloads.mkdir(parents=True)
            for (system, arch), (_, name, revision, digest) in SNAPSHOTS.items():
                self.assertRegex(digest, r"^[a-f0-9]{64}$")
                (downloads / f"{name}-{revision}.zip").write_bytes(b"invalid")
                with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                    install(root, root / "runtime", system, arch)
                self.assertFalse((root / "runtime").exists())
