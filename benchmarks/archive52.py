"""Evaluate an additional frozen set of public regional profiles, offline."""
import argparse
import json
from pathlib import Path
from .archive51 import radar, FRESH, SNAPSHOT

RESERVED = """pubmatic.com rubiconproject.com openx.net adform.net casalemedia.com smartadserver.com
adroll.com linkedin.com pinterest.com twitter.com facebook.net tiktok.com snap.com qualtrics.com
sentry.io nr-data.net wordpress.com ytimg.com cloudinary.com vimeocdn.com wixstatic.com
squarespace.com shopify.com azureedge.net fastly.com akamaihd.net cdn77.org trustarc.com quantcast.com""".split()
MANIFEST = json.loads(Path(__file__).with_suffix(".sha256.json").read_bytes())

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("group", choices=("reserved", "previous"))
    args = parser.parse_args()
    domains, files = (RESERVED, MANIFEST) if args.group == "reserved" else (FRESH, SNAPSHOT)
    for regions in (["AU"], ["US"], ["AU", "US"]):
        print("+".join(regions), json.dumps(radar(args.root, domains, regions, files, "1.5.0")))
