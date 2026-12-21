"""Run against explicitly selected trusted public URLs, never as part of CI."""
import asyncio
import json
import sys
from auditor.scan import scan
from urllib.parse import urlsplit
from auditor.app import finish


async def main(urls):
    for url in urls:
        try:
            report = await asyncio.wait_for(scan(url), 50)
            report = finish(report, [])
            policy = report["policy"]
            body = policy.get("text", "")
            row = dict(host=report["final_host"], policy=policy.get("source"),
                       status=policy["status"], chars=len(body),
                       heading=body.splitlines()[0][:90] if body else "",
                       truncated=policy.get("truncated"), hosts=len(report["services"]["hosts"]),
                       cookies=len(report["cookies"]), coverage=report["comparison"]["coverage"], findings=len(report["comparison"]["rows"]))
        except ValueError as exc:
            row = dict(error=str(exc))
        except Exception as exc:
            row = dict(error=type(exc).__name__)
        row["entry"] = urlsplit(url).hostname
        print(json.dumps(row, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
