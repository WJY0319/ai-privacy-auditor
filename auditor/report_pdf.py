"""Render a reviewed client copy in an isolated, offline Chromium page."""

import asyncio
import base64
import binascii
from functools import lru_cache
from html import escape
import json
from pathlib import Path
import re

from fastapi import APIRouter, HTTPException, Request, Response
from playwright.async_api import Error, async_playwright

from .scan import browser_options

router = APIRouter()
MAX_EXPORT = 12 * 1024 * 1024
_render_slot = asyncio.Lock()
_TAGS = frozenset("div span p strong small h1 h2 h3 blockquote i figure figcaption img "
                  "table thead tbody tr td th".split())


@lru_cache(maxsize=1)
def _print_styles():
    source = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
    return "\n".join(re.findall(r"<style\b[^>]*>.*?</style>", source, flags=re.S))


def _attributes(tag, attributes):
    """Only known presentation values can reach the print document."""
    if not isinstance(attributes, dict) or len(attributes) > 6:
        raise ValueError
    fields = []
    for key, value in attributes.items():
        if not isinstance(value, str):
            raise ValueError
        if key == "class" and re.fullmatch(r"[a-zA-Z0-9_ -]{1,96}", value):
            fields.append(f'class="{value}"')
        elif key == "rank" and value in ("1", "2", "3"):
            fields.append(f'data-rank="{value}"')
        elif key == "mode" and re.fullmatch("[a-z]{1,20}", value):
            fields.append(f'data-mode="{value}"')
        elif key == "scope" and tag == "th" and value in ("row", "col"):
            fields.append(f'scope="{value}"')
        elif key == "width" and tag == "i" and re.fullmatch(r"\d{1,3}(?:\.\d{1,12})?%", value) and float(value[:-1]) <= 100:
            fields.append(f'style="width:{value}"')
        elif key == "keep" and tag == "div" and value == "avoid":
            fields.append('style="break-inside:avoid"')
        elif key == "jpeg" and tag == "img":
            raw = base64.b64decode(value, validate=True)
            if not raw.startswith(b"\xff\xd8\xff") or not raw.endswith(b"\xff\xd9"):
                raise ValueError
            fields.append(f'src="data:image/jpeg;base64,{value}"')
        else:
            raise ValueError
    return "".join(" " + field for field in fields)


def print_document(payload):
    # Never accept arbitrary markup, CSS, script or network locations from a report.
    if not isinstance(payload, dict) or payload.get("language") not in ("zh-CN", "en"):
        raise ValueError
    language = payload["language"]
    count = images = 0

    def children(items, depth=0):
        nonlocal count, images
        if depth > 16 or not isinstance(items, list):
            raise ValueError
        for node in items:
            count += 1
            if count > 30000:
                raise ValueError
            if isinstance(node, str):
                yield escape(node)
                continue
            if not isinstance(node, list) or len(node) != 3:
                raise ValueError
            tag, attrs, content = node
            if not isinstance(tag, str) or tag not in _TAGS:
                raise ValueError
            attributes = _attributes(tag, attrs)
            yield f"<{tag}{attributes}>"
            if tag == "img":
                images += 1
                if images > 4 or "jpeg" not in attrs or content != []:
                    raise ValueError
            else:
                yield from children(content, depth + 1)
                yield f"</{tag}>"

    body = "".join(children(payload.get("content")))
    if not body.strip():
        raise ValueError
    return (f'<!doctype html><html lang="{language}"><head><meta charset="utf-8">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
            'style-src \'unsafe-inline\'; img-src data:; base-uri \'none\'">'
            f'<title>AI Privacy Auditor</title>{_print_styles()}</head>'
            f'<body><div id="clientPaper" class="delivery">{body}</div></body></html>')


async def render_pdf(document):
    async with async_playwright() as runtime:
        browser = await runtime.chromium.launch(**browser_options(), chromium_sandbox=True, timeout=10000)
        try:
            page = await browser.new_page(offline=True, java_script_enabled=False,
                                          service_workers="block", accept_downloads=False)
            await page.emulate_media(media="print")
            await page.set_content(document, wait_until="load", timeout=10000)
            if not await page.locator("img").evaluate_all("images => images.every(i => i.complete && i.naturalWidth)"):
                raise ValueError("Unreadable image")
            return await page.pdf(prefer_css_page_size=True, print_background=True)
        finally:
            await browser.close()


@router.post("/export/client-pdf", include_in_schema=False)
async def export_client_pdf(request: Request):
    if (request.headers.get("x-client-export") != "1" or
            request.headers.get("sec-fetch-site", "same-origin") != "same-origin"):
        raise HTTPException(403)
    if request.headers.get("content-type", "").partition(";")[0] != "application/json":
        raise HTTPException(415)
    if _render_slot.locked():
        raise HTTPException(429)
    raw = bytearray()
    async for part in request.stream():
        if len(raw) + len(part) > MAX_EXPORT:
            raise HTTPException(413)
        raw.extend(part)
    try:
        document = print_document(json.loads(raw))
        document.encode("utf-8")
    except (ValueError, RecursionError, binascii.Error):
        raise HTTPException(422, "Invalid client report") from None
    if _render_slot.locked():
        raise HTTPException(429)
    async with _render_slot:
        try:
            pdf = await asyncio.wait_for(render_pdf(document), timeout=30)
        except (Error, TimeoutError, OSError, ValueError):
            raise HTTPException(503, "Local PDF unavailable") from None
    return Response(pdf, media_type="application/pdf", headers={
        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
        "Content-Disposition": 'attachment; filename="privacy-review.pdf"',
    })
