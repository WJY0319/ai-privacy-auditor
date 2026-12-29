"""Offline replay of previously inspected parent-label benchmarks."""
import argparse
import json
from pathlib import Path
from .archive51 import radar, FRESH, SNAPSHOT
from .archive52 import RESERVED, MANIFEST


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("group", choices=("51", "52"))
    args = parser.parse_args()
    domains, files = (RESERVED, MANIFEST) if args.group == "52" else (FRESH, SNAPSHOT)
    for regions in (["AU"], ["US"], ["AU", "US"]):
        print("+".join(regions), json.dumps(radar(args.root, domains, regions, files, "1.6.0")))
