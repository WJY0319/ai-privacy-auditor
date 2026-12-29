"""One passive observation and an optional local, unapproved PDF draft."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.async_api import Error, async_playwright

from .access import reason
from .app import finish
from .report_pdf import print_document, render_pdf
from .scan import browser_options, scan


async def draft(report, lang, short):
    # Resolve only packaged UI assets. No local server, history, model or remote scripts.
    origin = "https://auditor.invalid/"
    assets = {origin + name: name for name in (
        "ui.js", "remediation.js", "guided.js", "delivery.js", "ai_setup.js", "followup.js", "workspace.css")}
    assets[origin] = "index.html"

    async def serve(route):
        name = assets.get(route.request.url)
        if name:
            await route.fulfill(path=Path(__file__).with_name(name))
        else:
            await route.abort()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(**browser_options(), chromium_sandbox=True, timeout=15000)
        try:
            page = await browser.new_page(locale=lang, service_workers="block", offline=True)
            await page.route("**/*", serve)
            await page.goto(origin, timeout=12000)
            payload = await page.evaluate("([data,short]) => agentDraft(data,short)", [report, short])
        finally:
            await browser.close()
    return await render_pdf(print_document(payload))


def save(path, data):
    if not data.startswith(b"%PDF-"):
        raise ValueError("invalid PDF")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(path, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
        stream.write(data)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="Use simulated pages offline")
    source.add_argument("--url", help="One authorized public website URL")
    parser.add_argument("--authorized", action="store_true", help="Permission for this site is established")
    parser.add_argument("--lang", choices=["en", "zh"], default="en")
    parser.add_argument("--pdf", type=Path, help="New local PDF draft path")
    parser.add_argument("--summary", action="store_true", help="Shorten the PDF to an executive brief")
    args = parser.parse_args(argv)
    if args.summary and not args.pdf:
        parser.error("--summary requires --pdf")
    if not args.demo:
        if not args.authorized:
            parser.error("Confirm authorization for this site before using --authorized")
        try:
            url = urlsplit(args.url)
            valid = (url.scheme in ("http", "https") and url.hostname and url.username is None
                     and not url.query and not url.fragment and url.port in (None, 80, 443))
        except ValueError:
            valid = False
        if not valid:
            parser.error("Use a public HTTP(S) URL without credentials, query or fragment")
    if args.pdf and (args.pdf.suffix.lower() != ".pdf" or os.path.lexists(args.pdf)):
        parser.error("Choose a new .pdf filename")
    stage = "visit"
    try:
        job = scan(args.url or "", args.demo, args.lang)
        report = finish(asyncio.run(asyncio.wait_for(job, 65)), ["AU", "EU", "CN"])
        # Keep visited addresses, policy text and evidence out of the agent transcript.
        result = dict(simulated=report["demo"], partial=bool(report.get("partial")),
                      policy=report["comparison"]["coverage"],
                      external_hosts=len({r["host"] for r in report["third_party_attempts"]}),
                      cookies=len(report["cookies"]), human_review_required=True)
        if report.get("policy", {}).get("error") == "inline_notice":
            result["next_step"] = "request_direct_notice_or_pdf"
        elif report.get("policy", {}).get("status") == "未发现候选链接":
            result["next_step"] = "locate_current_notice"
        if args.pdf:
            stage = "pdf"
            data = asyncio.run(asyncio.wait_for(draft(report, args.lang, args.summary), 55))
            stage = "save"
            save(args.pdf, data)
            result["draft_saved"] = True
        print(json.dumps(result))
        return 0
    except (Error, ValueError, OSError, TimeoutError) as exc:
        print(json.dumps(dict(stage=stage, error=reason(exc) if stage == "visit" else "draft_failed")),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
