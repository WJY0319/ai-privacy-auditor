"""Time an offline URL-to-PDF rehearsal with real browser capture and PDF output."""
import argparse
import io
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from pypdf import PdfReader

from auditor.scan import DEMO, scan
from tests.test_client_flow40 import ClientFlow


def rehearse(chinese=False, mobile=False, output=None, summary=False):
    case = ClientFlow()
    try:
        case.setUp()
        page = case.page
        page.set_viewport_size(dict(width=375, height=812) if mobile else dict(width=1280, height=900))
        if chinese:
            page.click("#lang button[aria-pressed=false]")

        async def fixture(url, demo, *args, **kwargs):
            assert url.rstrip("/") == DEMO.rstrip("/") and not demo
            return await scan("", demo=True, demo_language="zh" if chinese else "en")

        visit = case.enterContext(patch("auditor.app.scan", side_effect=fixture))
        # Replace the OS printer dialog only. Render the approved node with Chromium.
        page.evaluate("window.print=()=>{window.printRequested=true}")
        actions = 0
        stages = []
        start = perf_counter()

        def act(target, value=None):
            nonlocal actions
            node = page.locator(target) if isinstance(target, str) else target
            if value is None:
                node.click()
            elif value is True:
                node.check()
            else:
                node.fill(value)
            actions += 1

        def mark(stage):
            stages.append(dict(stage=stage, actions=actions, seconds=round(perf_counter()-start, 2)))

        act("#url", "shop.example.com")
        act("#start")
        page.wait_for_selector("#decision", timeout=35000)
        visit.assert_awaited_once()
        mark("report")
        finding = page.locator("#decision li").first
        assert "metrics.example.org" in finding.inner_text()
        assert ("供应商" if chinese else "supplier") in finding.locator(".proofHint").inner_text()
        act(finding.locator(".askFinding"))
        assert page.is_visible('.linkedQuestion input[value="provider"]')
        act(".closeFollowup")
        mark("question")
        act("#clientPrint")
        if summary:
            act("#briefFormat")
        act("#exportClient", "Harbour Studio")
        act("#reviewerName", "Review team")
        act("#previewDelivery")
        preview = page.locator(".draftPaper")
        assert "Harbour Studio" in preview.inner_text()
        assert page.is_disabled("#printDelivery")
        assert page.locator("#deliveryReview").evaluate("e=>e.scrollWidth<=e.clientWidth")
        assert page.locator(".deliveryScroll").evaluate("e=>e.scrollWidth<=e.clientWidth")
        mark("preview")
        if summary:
            assert not page.is_visible(".previewJumps")
            assert not preview.locator(".appendix").count()
        else:
            act(".previewJumps button:last-child")
            assert page.locator(".draftPaper .followUp").evaluate("e=>e===document.activeElement")
        act("#approveDelivery", True)
        act("#printDelivery")
        page.wait_for_function("window.printRequested===true")
        data = page.pdf(prefer_css_page_size=True, print_background=True)
        if output:
            with output.open("xb") as file:
                file.write(data)
        mark("pdf")
        pages = PdfReader(io.BytesIO(data)).pages
        text = " ".join(p.extract_text() for p in pages)
        for term in ("Harbour Studio", "Review team", "shop.example.com", "A02",
                     "模拟示例" if chinese else "SIMULATED EXAMPLE"):
            assert term in text, term
        assert ("metrics.example.org" in text) == (not summary)
        assert not case.errors, case.errors
        return dict(chinese=chinese, mobile=mobile, summary=summary, pages=len(pages), stages=stages)
    finally:
        case.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chinese", action="store_true")
    parser.add_argument("--mobile", action="store_true")
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--output", type=Path)
    print(json.dumps(rehearse(**vars(parser.parse_args()))))
