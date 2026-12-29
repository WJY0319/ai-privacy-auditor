"""Compile a reviewed third-party-web archive offline. Never install or run npm code."""
import argparse
import base64
import difflib
import hashlib
import json
from pathlib import Path
import re
import tarfile

PIN = "0.30.0"
INTEGRITY = "sha512-p+PfyL5U0ediGzvwPzMSdD9MnC8rHW6nWJJVLIQvqN7RsSqfaZ+7n4c9GILqH36EYR0eXB9CzAeCRnKFr/9uJg=="
LICENSE_HASH = "e1f2a92813d0a7160c8bb0e27da66ec2f6599f2832ae5b4d9f95c108e60af5e6"
OUTPUT = Path(__file__).resolve().parents[1] / "auditor" / "catalog17.py"
# Only explicitly reviewed service domains. Never auto-approve new wildcards.
ALLOW = frozenset("""
google-analytics.com doubleclick.net googleadservices.com googlesyndication.com googletagservices.com
2mdn.net amazon-adsystem.com omtrdc.net 2o7.net openx.net openxcdn.net openxadexchange.com
servedbyopenx.com rubiconproject.com adsrvr.org bidswitch.net adsafeprotected.com pubmatic.com
adroll.com taboolasyndication.com criteo.net adnxs.com doubleverify.com dvtps.com quantserve.com
quantcount.com adform.net adformdsp.net adlooxtracking.com admixer.net adzerk.net appier.net
chartbeat.net 360yield.com casalemedia.com indexww.com creativecdn.com sascdn.com sasqos.com
smartadserver.com stackadapt.com teads.tv 3lift.com yieldmo.com adkernel.com lijit.com
adition.com carbonads.net heapanalytics.com mxpnl.com segment.io hotjar.io
""".split())


def compile_archive(path, version, integrity):
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or path.stat().st_size > 16_000_000:
        raise ValueError("Invalid version or oversized package")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha512").digest()
    if "sha512-" + base64.b64encode(digest).decode() != integrity:
        raise ValueError("Archive integrity mismatch")
    with tarfile.open(path, "r:gz") as package:
        def read(name):
            files = [f for f in package if f.name == "package/" + name]
            if len(files) != 1 or not files[0].isfile() or files[0].size > 4_000_000:
                raise ValueError("Unexpected member: " + name)
            return package.extractfile(files[0]).read()
        license_text = read("LICENSE")
        meta = json.loads(read("package.json"))
        if (meta.get("name"), meta.get("version"), meta.get("license")) != ("third-party-web", version, "MIT"):
            raise ValueError("Unexpected package or license")
        if hashlib.sha256(license_text).hexdigest() != LICENSE_HASH:
            raise ValueError("License changed. Review rights and notices before updating.")
        entities = json.loads(read("dist/entities-nostats.json"))
    rules = {}
    for entry in entities:
        for pattern in entry["domains"]:
            domain = pattern.removeprefix("*.")
            if domain not in ALLOW:
                continue
            if (not pattern.startswith("*.") or domain in rules or entry["category"] not in ("analytics", "ad")
                    or not re.fullmatch(r"[A-Za-z0-9 .&/!-]{1,64}", entry["name"])):
                raise ValueError("Review changed or conflicting rule: " + domain)
            rules[domain] = [entry["name"], entry["category"]]
    if rules.keys() != ALLOW:
        raise ValueError("Missing reviewed domains: " + str(sorted(ALLOW - rules.keys())))
    return ("# Generated offline by tools/catalog.py. Keep old snapshots for replay.\n"
            + "LICENSE = " + repr(license_text.decode()) + "\n"
            + f'RELEASE = "{version}"\n'
            + "DOMAINS = " + json.dumps(rules, sort_keys=True, indent=2) + "\n")


def check_metadata(path):
    """Review registry metadata separately. Never trust it to replace the pin."""
    data = json.loads(path.read_bytes())
    if data.get("name") != "third-party-web" or data.get("license") != "MIT":
        raise ValueError("Package or license changed")
    version = data["version"]
    digest = data["dist"]["integrity"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or not re.fullmatch(r"sha512-[A-Za-z0-9+/]{86}==", digest):
        raise ValueError("Invalid registry metadata")
    if version == PIN and digest != INTEGRITY:
        raise ValueError("Published archive changed for the pinned version")
    return version, digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("archive", type=Path, nargs="?")
    source.add_argument("--metadata", type=Path)
    parser.add_argument("--version", default=PIN)
    parser.add_argument("--integrity", default=INTEGRITY)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    if args.metadata:
        version, integrity = check_metadata(args.metadata)
        print("Pinned release verified" if version == PIN else "Different release. Review before updating.")
        print(version, integrity)
        raise SystemExit(0 if version == PIN else 1)
    data = compile_archive(args.archive, args.version, args.integrity)
    if args.candidate:
        with args.candidate.open("x", encoding="utf-8") as out:
            out.write(data)
    if OUTPUT.exists() and OUTPUT.read_text(encoding="utf-8") != data:
        print("".join(difflib.unified_diff(OUTPUT.read_text(encoding="utf-8").splitlines(True),
                                           data.splitlines(True), "current", "candidate")))
        raise SystemExit(1)
    if not OUTPUT.exists():
        raise SystemExit("Missing installed snapshot")
    print(f"Verified {len(ALLOW)} reviewed domains from third-party-web {args.version}")
