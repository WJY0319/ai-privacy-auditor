"""Build from the repository root using an isolated Python 3.13 environment."""
import hashlib
import chromium
import importlib.metadata
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from auditor import __version__

system = platform.system()
arch = platform.machine().lower().replace("amd64", "x86_64")
name = f"AI-Privacy-Auditor-{__version__}-{system}-{arch}"
output = root / "dist" / name
args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--noupx",
        "--name", "Auditor", "--specpath", "build", "--paths", str(root),
        "--collect-all", "uvicorn", "--collect-data", "tldextract",
        "--copy-metadata", "tldextract"]
for asset in ["index.html", "demo.html", "ui.js", "ai_setup.js", "body.js", "workspace.css"]:
    args.extend(["--add-data", f"{root}/auditor/{asset}:auditor"])
subprocess.run([*args, "packaging_native/entry.py"], cwd=root, check=True)
output.mkdir(exist_ok=True)
runtime = output / "runtime"
if runtime.exists():
    shutil.rmtree(runtime)
(root / "dist" / "Auditor").rename(runtime)
chromium.install(root, runtime, system, arch)
launcher = {"Windows": "Open.bat", "Darwin": "Open.command", "Linux": "Open.sh"}[system]
shutil.copy2(root / "packaging_native" / launcher, output)
for item in ["LICENSE", "NOTICE", "docs/portable.md"]:
    shutil.copy2(root / item, output)
for dist in importlib.metadata.distributions():
    for item in dist.files or []:
        if item.name.lower().startswith(("license", "copying", "notice")):
            folder = output / "licenses" / dist.name
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dist.locate_file(item), folder / item.name)
if system == "Windows":
    archive = Path(shutil.make_archive(str(output), "zip", output.parent, name))
else:
    archive = Path(str(output)+".tar.gz")
    with tarfile.open(archive, "w:gz", compresslevel=3) as tar:
        tar.add(output, arcname=name)
with archive.open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
Path(str(archive)+".sha256").write_text(f"{digest}  {archive.name}\n")
print(archive)
