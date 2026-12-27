"""Measure visibility and click-through on a fresh local review, not human reading speed."""
import argparse
import json
import re
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from auditor.scan import DEMO, scan
from tests.test_client_flow40 import ClientFlow


def rehearse(language, width, height, output=None):
    case = ClientFlow()
    try:
        case.setUp()
        page = case.page
        page.set_viewport_size(dict(width=width, height=height))
        if language == "zh":
            page.click("#lang button[aria-pressed=false]")

        async def visit(url, demo, *args, **kwargs):
            assert not demo and url.rstrip("/") == DEMO.rstrip("/")
            return await scan("", demo=True, demo_language=language)

        audit = case.enterContext(patch("auditor.app.scan", side_effect=visit))
        page.fill("#url", "shop.example.com")
        page.click("#start")
        page.wait_for_selector("#decision .nextPrimary", timeout=35000)
        # Measure before Playwright can scroll a control into view on click.
        start = perf_counter()
        boxes = page.evaluate("""() => {
          const selectors=['#title','#decision h2','.reviewCount','.investigationAdvice',
                           '.decisionMeaning','#decision .nextPrimary']
          return selectors.map(s=>{
            const rect=document.querySelector(s).getBoundingClientRect()
            return [s,Math.round(rect.top),Math.round(rect.bottom)]
          })
        }""")
        if output:
            page.screenshot(path=output / f"summary-{language}-{width}.png")
        assert all(0 <= y < bottom <= height for _, y, bottom in boxes), boxes
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#decision .nextPrimary:visible").count() == 1
        assert ("网站负责人" if language == "zh" else "site owner") in page.inner_text(".decisionMeaning")
        assert ("深入调查" if language == "zh" else "Investigate") in page.inner_text(".investigationAdvice")
        # Count the actual decision text, including scope and the primary action.
        text = " ".join(page.inner_text(selector) for selector in [
            "#decision h2", ".decisionExtent", ".investigationAdvice",
            ".decisionMeaning", ".nextHint", "#decision .nextPrimary"])
        units = len(re.findall(r"[一-鿿]|[a-zA-Z0-9]+", text))
        click = perf_counter()
        page.click("#decision .nextPrimary")
        page.wait_for_selector(".linkedQuestion input:focus")
        elapsed = perf_counter() - click
        if output:
            page.screenshot(path=output / f"question-{language}-{width}.png")
        assert page.input_value(".linkedQuestion input") == "provider"
        assert "A02" in page.inner_text(".linkedQuestion")
        assert page.locator(".linkedQuestion").evaluate("""node=>{
          const body=node.closest('.followupBody').getBoundingClientRect()
          const box=node.getBoundingClientRect()
          return box.top>=body.top-1 && box.bottom<=body.bottom+1 && box.bottom<=innerHeight
        }"""), (language, width, "question clipped")
        assert page.locator(".requestItem input:checked").count() == 5
        page.keyboard.press("Escape")
        assert page.is_visible("#decision .nextPrimary:focus")
        audit.assert_awaited_once()
        assert not case.errors, case.errors
        return dict(language=language, width=width, height=height, button_bottom=boxes[-1][-1],
                    reading_units=units, user_scrolls=0, clicks=1, click_to_question_ms=round(elapsed * 1000),
                    automation_seconds=round(perf_counter() - start, 2))
    finally:
        case.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    for size in [(375, 667), (1280, 720)]:
        for lang in ("en", "zh"):
            print(json.dumps(rehearse(lang, *size, args.output)), flush=True)
