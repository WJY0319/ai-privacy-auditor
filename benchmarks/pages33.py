"""Opt-in smoke checks. Retain only aggregate observations for public pages."""
import asyncio
import json
import sys
from auditor.scan import scan
from playwright.async_api import Error


async def run(urls):
    for url in urls:
        try:
            choices = await asyncio.wait_for(scan(url, discovery_only=True), 35)
            main = await asyncio.wait_for(scan(url, restrict_origin=True), 60)
            row = dict(url=url, choices=choices, policy=main["policy"]["status"],
                       hosts=len(main["services"]["hosts"]), cookies=len(main["cookies"]))
            print(json.dumps(row, ensure_ascii=False), flush=True)
        except (ValueError, TimeoutError, RuntimeError, Error) as exc:
            print(url, type(exc).__name__, flush=True)


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1:]))
