"""Exercise the extracted distribution outside the checkout."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from urllib.request import build_opener, ProxyHandler, Request

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from auditor import __version__

checksum, = (root / "dist").glob(f"AI-Privacy-Auditor-{__version__}-*.sha256")
archive = checksum.with_suffix("")
with archive.open("rb") as f:
    assert hashlib.file_digest(f, "sha256").hexdigest() == checksum.read_text().split()[0]
with tempfile.TemporaryDirectory(prefix="Portable test ") as folder:
    shutil.unpack_archive(archive, folder)
    package, = Path(folder).iterdir()
    from auditor.scan import bundled_browser
    binary = bundled_browser(package / "runtime", sys.platform)
    assert binary.is_file()
    if sys.platform == "linux" and os.environ.get("CI_CHROMIUM_PROFILE") == "1":
        # Ephemeral hosted runner only. No global sysctl changes or sandbox bypass.
        import atexit
        profile = Path(folder) / "auditor-test.apparmor"
        assert re.fullmatch(r"/tmp/Portable test [a-z0-9_]+/AI-Privacy-Auditor-[0-9.]+-Linux-x86_64/runtime/browser/chrome-linux/chrome", str(binary))
        profile.write_text(
            f'abi <abi/4.0>,\ninclude <tunables/global>\n'
            f'profile auditor-ci "{binary}" flags=(unconfined) {{\n  userns,\n}}\n')
        subprocess.run(["sudo", "apparmor_parser", "-a", str(profile)], check=True)
        atexit.register(subprocess.run, ["sudo", "apparmor_parser", "-R"],
                        input=profile.read_bytes(), check=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=str(binary), chromium_sandbox=True)
        page = browser.new_page()
        page.set_content("<p>We use cookies for analytics.</p>")
        pdf = page.pdf()
        browser.close()
    launcher, = package.glob("Open.*")
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        env.pop(key, None)
    win = os.name == "nt"
    if win:
        # Chrome uses the real Windows profile and system utilities.
        env["PATH"] = os.pathsep.join(part for part in env["PATH"].split(os.pathsep)
                                      if "python" not in part.lower())
    else:
        env.update(HOME=folder, PATH="/usr/bin:/bin")
    env["AUDITOR_DIAGNOSTICS"] = "1"
    cmd = ["cmd.exe", "/d", "/c", launcher.name, "--no-browser"] if win else [str(launcher), "--no-browser"]
    log = Path(folder) / "launch.log"
    with log.open("wb") as out:
        proc = subprocess.Popen(cmd, cwd=package if win else folder, env=env, stdout=out, stderr=out, start_new_session=not win)
    try:
        for _ in range(600):
            output = log.read_text(errors="replace")
            match = re.search(r"Open (http://127[.]0[.]0[.]1:[0-9]+/)", output)
            if match or proc.poll() is not None:
                break
            time.sleep(.1)
        assert match, output
        client = build_opener(ProxyHandler({}))

        def call(path, body=None, mime="application/json", **headers):
            req = Request(match[1]+path, body, {"Content-Type": mime, **headers})
            with client.open(req, timeout=60) as response:
                return response.read()

        assert json.loads(call("health"))["version"] == __version__
        assert json.loads(call("setup"))["browser"], output
        device = json.loads(call("ai/device", **{"X-Auditor-Setup": "1"}))
        assert device["system"] and device["arch"]
        assert device["ram_bytes"] is None or device["ram_bytes"] > 0
        assert device["free_bytes"] is None or device["free_bytes"] >= 0
        assert device["recommendation"] in (None, "qwen3:4b", "qwen2.5:1.5b")
        home = call("")
        assert b"AI Privacy Auditor" in home
        scripts = re.findall(r'<script src="/([a-z0-9_]+[.]js)"', home.decode())
        assert {"guided.js", "followup.js", "delivery.js", "remediation.js"} <= set(scripts)
        for script in scripts:
            assert call(script) == (root / "auditor" / script).read_bytes(), script
        assert b"mountAISetup" in call("ai_setup.js")
        assert b"Interactive sample" in call("demo")
        assert b"onboarding" in call("ui.js") and b"#welcome" in call("workspace.css")
        assert "cookies" in json.loads(call("pdf", pdf, "application/pdf"))["policy"]["text"]
        assert len(json.loads(call("audit", b'{"demo":true}'))["third_party_attempts"]) == 3
        print("Verified portable startup, device profile, browser, PDF worker and demo")
    finally:
        if proc.poll() is None:
            if win:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], check=True)
            else:
                os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(timeout=15)
