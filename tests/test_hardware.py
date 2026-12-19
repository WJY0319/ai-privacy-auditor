import ctypes
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from auditor.hardware import GIB, _ram, _recommend, _storage, profile


class Hardware(unittest.TestCase):
    def test_recommendations(self):
        for ram, free, model, reason in [
            (12, 4, "qwen3:4b", "recommended"),
            (16, 3, "qwen2.5:1.5b", "lighter"),
            (8, 2, "qwen2.5:1.5b", "lighter"),
            (7, 80, None, "low_memory"),
            (16, 0, None, "low_storage"),
            (16, None, None, "unknown"),
            (None, 80, None, "unknown"),
        ]:
            with self.subTest(ram=ram, free=free):
                self.assertEqual(_recommend(ram and ram * GIB, free and free * GIB),
                                 (model, reason))

    def test_posix_pages(self):
        for system, page_size in (("Darwin", 16384), ("Linux", 4096)):
            with patch("os.sysconf", create=True, side_effect=[1048576, page_size]):
                self.assertEqual(_ram(system), 1048576 * page_size)
        with patch("os.sysconf", create=True, side_effect=[-1, 4096]):
            self.assertIsNone(_ram("Linux"))

    def test_windows_kib(self):
        def installed(pointer):
            ctypes.cast(pointer, ctypes.POINTER(ctypes.c_ulonglong))[0] = 16 * GIB // 1024
            return 1

        with patch("ctypes.windll", create=True) as win:
            probe = win.kernel32.GetPhysicallyInstalledSystemMemory
            probe.side_effect = installed
            self.assertEqual(_ram("Windows"), 16 * GIB)
            probe.side_effect = OSError
            self.assertIsNone(_ram("Windows"))

    def test_storage_scope(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"OLLAMA_MODELS": ""}), \
                patch("pathlib.Path.home", return_value=Path(tmp)), \
                patch("shutil.disk_usage", return_value=SimpleNamespace(free=123)) as usage:
            self.assertEqual(_storage("Darwin"), (123, "home"))
            usage.assert_called_with(Path(tmp))
            models = Path(tmp) / ".ollama" / "models"
            models.mkdir(parents=True)
            self.assertEqual(_storage("Windows"), (123, "models"))
            usage.assert_called_with(models)
            os.environ["OLLAMA_MODELS"] = tmp
            self.assertEqual(_storage("Linux"), (123, "models"))
            usage.assert_called_with(Path(tmp))
            usage.side_effect = PermissionError
            self.assertEqual(_storage("Linux"), (None, "unknown"))

    def test_container_never_infers_host_capacity(self):
        with patch.dict(os.environ, {"AUDITOR_OLLAMA": "host"}), \
                patch("auditor.hardware._ram") as ram, patch("auditor.hardware._storage") as storage:
            result = profile()
            ram.assert_not_called()
            storage.assert_not_called()
            self.assertTrue(result["container"])
            self.assertEqual(result["reason"], "container")
            for key in ("ram_bytes", "free_bytes", "recommendation"):
                self.assertIsNone(result[key])

    def test_profile_serializes_without_directories(self):
        result = profile()
        self.assertEqual(set(result), {"system", "arch", "ram_bytes", "free_bytes",
                                       "storage_scope", "recommendation", "reason", "container"})
        self.assertNotIn(str(Path.home()), json.dumps(result))
