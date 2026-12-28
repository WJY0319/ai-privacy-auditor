"""Rehearse a first client review in a disposable workspace, with no public visit."""
import argparse
import json
from time import perf_counter
from unittest.mock import AsyncMock, patch

from auditor import projects
from auditor.scan import scan
from tests.test_client_flow40 import ClientFlow


def rehearse(legacy=False, chinese=False, mobile=False):
    case = ClientFlow()
    try:
        case.setUp()
        page = case.page
        if mobile:
            page.set_viewport_size({"width": 375, "height": 812})
        if chinese:
            page.click("#lang button[aria-pressed=false]")

        async def fixture(url, *, restrict_origin):
            assert url == "https://shop.example.com/" and restrict_origin
            return await scan("", demo=True, demo_language="zh" if chinese else "en")

        visit = case.enterContext(patch.object(projects, "scan", AsyncMock(side_effect=fixture)))
        events = []
        start = perf_counter()

        def mark(name):
            events.append(dict(stage=name, seconds=round(perf_counter()-start, 2), actions=len(actions)))

        actions = []

        def act(selector, value=None):
            node = page.locator(selector) if isinstance(selector, str) else selector
            if value is True:
                node.check()
            elif value is None:
                node.click()
            else:
                node.fill(value)
            actions.append(value is not None and value is not True)

        if legacy:
            act("#helpStart")
            act("#tryClient")
            act("#walkCreate")
            act(page.locator("#clientDesk input").first, "Harbour Studio")
            act("#clientDesk form button")
            page.wait_for_selector("#projectUrl:focus")
            act("#projectUrl", "https://shop.example.com/")
            act("#projectAdd")
            page.wait_for_selector(".governForm[open] input:focus")
            fields = page.locator(".projectCard .governForm input")
            for index, value in enumerate(("Approval-01", "2020-01-01", "2099-12-31", True)):
                act(fields.nth(index), value)
            act(".projectCard .governForm button")
        else:
            act("#startClient")
            act("#firstName", "Harbour Studio")
            act("#firstUrl", "shop.example.com")
            act("#firstRef", "Approval-01")
            act("#firstStart", "2020-01-01")
            act("#firstEnd", "2099-12-31")
            act("#firstAllowed", True)
            act("#firstSave")
        page.wait_for_selector("#walkRun")
        visit.assert_not_called()
        mark("scope")
        act("#walkRun")
        page.wait_for_selector("#decision", timeout=35000)
        visit.assert_awaited_once()
        assert page.is_disabled("#saveLocal")
        mark("report")
        act(page.locator("#decision .askFinding").first)
        page.wait_for_selector(".linkedQuestion")
        act(".closeFollowup")
        act("#clientPrint")
        act("#reviewerName", "Review team")
        assert page.is_hidden("#previewDelivery")
        page.wait_for_selector(".draftPaper")
        mark("preview")
        assert page.is_disabled("#downloadDelivery")
        assert "Approval-01" not in page.inner_text(".draftPaper")
        assert "Harbour Studio" not in page.inner_text(".draftPaper")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.locator("#deliveryReview").evaluate("e=>e.scrollWidth<=e.clientWidth")
        assert not case.errors, case.errors
        return dict(route="workspace" if legacy else "guided", chinese=chinese, mobile=mobile,
                    stages=events, fields=sum(actions), visits=visit.await_count)
    finally:
        case.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("legacy", "chinese", "mobile"):
        parser.add_argument("--"+option, action="store_true")
    print(json.dumps(rehearse(**vars(parser.parse_args()))))
