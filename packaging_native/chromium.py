"""Install a verified official Chromium snapshot into a new portable runtime."""
import hashlib
from pathlib import Path
import shutil
import subprocess

SNAPSHOTS = {
    ("Darwin", "arm64"): ("Mac_Arm", "chrome-mac", "1777176",
        "f2a2c90c6f82ed667acd4c8e1caa0ce654a5c5ffb9fedff749b5d7d42ffef972"),
    ("Windows", "x86_64"): ("Win_x64", "chrome-win", "1777110",
        "f94f53a3f49ab99280dc07733e2cb148ed1af53a2bf532ba79d7384eb70efe0f"),
    ("Linux", "x86_64"): ("Linux_x64", "chrome-linux", "1777143",
        "505d246bcbeb2c8d29246555c8bd8370514d57c5bf414c48b27733921fee01f9"),
}


def install(root, runtime, system, arch):
    platform, name, revision, expected = SNAPSHOTS[system, arch]
    url = f"https://storage.googleapis.com/chromium-browser-snapshots/{platform}/{revision}/{name}.zip"
    archive = root / "build" / "downloads" / f"{name}-{revision}.zip"
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        subprocess.run(["curl", "--fail", "--location", "--retry", "3", "--remove-on-error",
                        "--output", str(archive), url], check=True)
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Chromium checksum mismatch: {archive}")
    target = runtime / "browser"
    target.mkdir()
    if system == "Windows":
        shutil.unpack_archive(archive, target)
    else:
        # Preserve bundle links and executable bits.
        subprocess.run(["unzip", "-q", str(archive), "-d", str(target)], check=True)
    notices = runtime.parent / "licenses" / "Chromium"
    notices.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / "packaging_native" / "CHROMIUM-LICENSE.txt", notices)
    (notices / "SOURCE.txt").write_text(
        f"{url}\nSHA256: {expected}\nThird-party notices: chrome://credits/\n", encoding="utf-8")
