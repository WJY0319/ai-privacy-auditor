"""Exercise the shipped workspace against an in-process server with synthetic evidence."""
import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

from auditor import history, projects
from auditor.app import app
from auditor.access import AccessError
from auditor.services import classify
from auditor.policy import analyze
from auditor.scan import scan as scan_demo
from tests.test_history import sample


class ClientFlow(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(history, "DB", Path(tmp) / "history.sqlite3"))
        self.enterContext(patch.object(projects, "public", AsyncMock(return_value=True)))
        client = self.enterContext(TestClient(app))
        self.api = client
        pw = self.enterContext(sync_playwright())
        browser = pw.chromium.launch(channel="chrome", chromium_sandbox=True)
        self.addCleanup(browser.close)
        page = browser.new_page(locale="en-US")
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))

        def route_local(route):
            request = route.request
            url = urlsplit(request.url)
            if url.netloc != "testserver":
                return route.abort()
            if url.path in ("/models", "/ai/device"):
                return route.fulfill(status=503, json={})
            headers = {k: v for k, v in request.headers.items() if k in ("content-type", "x-history", "x-review", "x-evidence", "x-client-export")}
            r = client.request(request.method, url.path + ("?" + url.query if url.query else ""), headers=headers, content=request.post_data_buffer)
            route.fulfill(status=r.status_code, body=r.content, content_type=r.headers.get("content-type", "text/plain"),
                          headers={"x-review": r.headers.get("x-review", "")})

        page.route("**/*", route_local)
        page.goto("http://testserver/")
        self.page = page
        self.errors = errors

    def authorize(self, url, name=""):
        page = self.page
        page.click("#tryProject")
        page.click("#clientDesk summary")
        page.locator("#clientDesk input").first.fill("Demo practice")
        page.click("#clientDesk form button")
        page.wait_for_selector("#projectUrl:focus")
        self.assertFalse(page.locator(".deskMetrics").is_visible())
        if name:
            page.fill("#projectName", name)
        page.fill("#projectUrl", url)
        page.click("#projectAdd")
        page.wait_for_selector(".projectCard .governForm[open] input:focus")
        fields = page.locator(".projectCard .governForm input")
        for index, value in enumerate(("Internal-040", "2001-01-01", "2099-01-01")):
            fields.nth(index).fill(value)
        fields.nth(3).check()
        page.click(".projectCard .governForm button")
        page.wait_for_selector(".projectTools button:focus")

    def test_authorize_review_print(self):
        page = self.page
        report = sample("We never use analytics.")
        report["comparison"] = {"rows": [dict(topic="访问分析", status="潜在差异，需核实",
                                             observed="metrics.example.net", requests=[0],
                                             citations=[dict(line=1, quote=report["policy"]["text"])])]}
        report["third_party_attempts"] = [dict(host="metrics.example.net", count=1, type="image")]
        scan = self.enterContext(patch.object(projects, "scan", AsyncMock(return_value=report)))
        self.enterContext(patch("auditor.app.finish", lambda d, regions: d))
        self.authorize("https://example.org/", "Storefront")
        scan.assert_not_called()
        page.click(".projectTools button:focus")
        page.wait_for_selector(".latestReport:focus")
        scan.assert_awaited_once_with("https://example.org/", restrict_origin=True)
        page.set_viewport_size({"width": 390, "height": 840})
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        for language in ("en", "zh"):
            if language == "zh":
                page.click("#lang button[aria-pressed=false]")
            page.wait_for_selector(".clientIssues button")
            self.assertEqual(page.inner_text(".deskMetrics strong:nth-child(2) >> nth=0"), "1 / 1")
            self.assertEqual(page.locator(".clientStatus button").count(), 0)
            page.click("#clientPDF")
            page.fill("#reviewerName", "Review team")
            page.click("#previewDelivery")
            page.check("#approveDelivery")
            with page.expect_popup() as opened:
                page.click("#printDelivery")
            preview = opened.value
            preview.wait_for_selector(".entryHeading")
            self.assertIn("R1", preview.inner_text("body"))
            self.assertEqual(preview.locator(".coverBand").count(), 1)
            self.assertEqual(preview.locator(".chartPair > div").count(), 2)
            self.assertGreater(preview.locator(".followUp tbody tr").count(), 0)
            self.assertNotIn("Internal-040", preview.inner_text("body"))
            pdf = PdfReader(io.BytesIO(preview.pdf(prefer_css_page_size=True, print_background=True)))
            self.assertGreaterEqual(len(pdf.pages), 2)
            self.assertIn("GDPR", "".join(p.extract_text() for p in pdf.pages))
            preview.close()
            page.wait_for_selector(".clientStatus button")
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.once("dialog", lambda dialog: dialog.accept())
        page.click(".clientStatus button")
        page.wait_for_selector(".clientStatus:has-text('已人工确认交付')")
        page.click("#lang button[aria-pressed=false]")
        page.wait_for_selector(".clientStatus:has-text('Delivery confirmed manually')")
        page.once("dialog", lambda dialog: dialog.accept())
        page.click(".clientStatus button")
        page.wait_for_selector(".clientStatus:has-text('Delivery unconfirmed')")
        self.assertEqual(scan.await_count, 1)
        self.assertFalse(self.errors)

    def test_retest_from_task(self):
        page = self.page
        calls = []

        async def visit(url, *, restrict_origin):
            calls.append((url, restrict_origin))
            return await scan_demo("", demo=True, demo_language="en", revised=len(calls) > 1)

        self.enterContext(patch.object(projects, "scan", visit))
        url = "https://shop.example.com/"
        self.authorize(url)
        self.assertEqual(calls, [])
        page.click(".projectTools button:focus")
        page.wait_for_selector(".latestReport:focus", timeout=35000)
        page.click(".latestReport")
        page.click(".clientPanel summary")
        page.fill("#client-project", "Custom scope")
        page.click(".fillProfile")
        self.assertEqual(page.input_value("#client-client"), "Demo practice")
        self.assertEqual(page.input_value("#client-project"), "Custom scope")
        page.click(".executive details summary")
        task = page.locator(".executive .caseItem").filter(has_text="180 days").first
        task.locator(".taskControls textarea").fill("Private draft 927")
        task.locator(".taskControls select").first.select_option("active")
        task.locator(".retestNow").click()
        task.locator(".retestProof").filter(has_text="90 days").wait_for(timeout=35000)
        self.assertEqual(calls, [(url, True), (url, True)])
        self.assertEqual(task.locator(".taskControls textarea").input_value(), "Private draft 927")
        linked = task.locator(".taskControls select").last.input_value()
        self.assertTrue(linked)
        self.assertEqual(page.locator(".retestChoice select").evaluate_all(
            "els => els.filter(e => e.value).length"), 1)
        task.locator(".taskControls button").first.click()
        task.locator(".taskControls small").filter(has_text=re.compile("^Saved ·")).wait_for()
        page.evaluate("window.print=()=>{}")
        page.click("#clientPrint")
        page.fill("#reviewerName", "Review team")
        page.wait_for_selector(".draftPaper")
        page.check("#approveDelivery")
        page.click("#printDelivery")
        page.wait_for_selector("#clientPaper", state="attached")
        pdf = PdfReader(io.BytesIO(page.pdf(prefer_css_page_size=True, print_background=True)))
        text = "".join(p.extract_text() for p in pdf.pages)
        self.assertIn("Demo practice", text)
        self.assertIn("Custom scope", text)
        self.assertNotIn("Private draft 927", text)
        self.assertNotIn("Internal-040", text)
        page.set_viewport_size({"width": 390, "height": 840})
        page.click("#lang button[aria-pressed=false]")
        task.locator(".taskControls textarea").wait_for()
        self.assertEqual(task.locator(".taskControls select").first.input_value(), "active")
        self.assertEqual(task.locator(".taskControls select").last.input_value(), linked)
        # Simulate authorization being paused in another tab.
        with projects.database() as db:
            db.execute("UPDATE grants SET enabled=0")
        task.locator(".retestNow").click()
        task.locator(".runResult").filter(has_text="授权日期").wait_for()
        self.assertEqual(len(calls), 2)
        self.assertEqual(task.locator(".taskControls select").last.input_value(), linked)
        task.locator(".taskControls select").first.select_option("resolved")
        task.locator(".taskControls button").first.click()
        page.click("#view-plan")
        page.click(".doneTasks summary")
        self.assertIn("已关联复测记录", page.inner_text(".doneTasks .resolutionNote"))
        self.assertNotIn("Private draft", page.inner_text("#brief-plan"))
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.assertFalse(self.errors)

    def test_guided_scope_and_retry(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 812})
        requests = []

        def intercept(route):
            requests.append(route.request.post_data_json)
            route.fulfill(status=502, json={"detail": "failed"})

        p.route("**/audit", intercept)
        p.click("#advancedTitle")
        p.click("#batchTitle")
        p.check("#capture")
        p.fill("#paths", "/pricing")
        p.click("#helpStart")
        p.click("#tryWeb")
        p.fill("#walkInput", "https://private:password@example.com.au/")
        p.click("#walkNext")
        self.assertTrue(p.is_visible("#walkError"))
        p.fill("#walkInput", "store.example.com.au/path")
        p.press("#walkInput", "Enter")
        self.assertTrue(p.is_checked('#walkBody input[value=AU]'))
        self.assertFalse(p.is_checked('#walkBody input[value=EU]'))
        self.assertTrue(p.locator("#welcome").evaluate("n=>n.scrollWidth<=n.clientWidth"))
        p.click("#walkBack")
        self.assertEqual(p.input_value("#walkInput"), "store.example.com.au/path")
        p.fill("#walkInput", "example.com.au.other.org/")
        p.click("#walkNext")
        self.assertEqual(p.locator("#walkBody input:checked").count(), 0)
        p.click("#walkBack")
        p.fill("#walkInput", "shop.example.fr/")
        p.click("#walkNext")
        self.assertTrue(p.is_checked('#walkBody input[value=EU]'))
        p.check('#walkBody input[value=CN]')
        p.click("#walkBack")
        p.click("#walkNext")
        self.assertTrue(p.is_checked('#walkBody input[value=CN]'))
        self.assertFalse(requests)
        p.click("#walkRun")
        p.wait_for_selector("#walkError:not(:empty)")
        self.assertEqual(len(requests), 1)
        data = requests[0]
        self.assertEqual(data["url"], "https://shop.example.fr/")
        self.assertEqual(data["jurisdictions"], ["EU", "CN"])
        self.assertFalse(data["capture"] or data["paths"] or data["policy_only"] or data["assisted"])
        self.assertTrue(p.is_checked('#walkBody input[value=CN]'))
        p.click("#walkBack")
        self.assertEqual(p.input_value("#walkInput"), "shop.example.fr/")
        p.keyboard.press("Escape")
        self.assertTrue(p.is_checked("#capture"))
        p.click("#lang button[aria-pressed=false]")
        p.click("#helpStart")
        p.click("#tryPdf")
        p.fill("#walkInput", "example.cn/privacy")
        p.click("#walkNext")
        self.assertIn("中国", p.inner_text("#walkBody"))
        self.assertTrue(p.is_checked('#walkBody input[value=CN]'))
        p.click("#walkRun")
        p.wait_for_selector("#walkError:not(:empty)")
        self.assertTrue(requests[-1]["policy_only"])
        self.assertEqual(requests[-1]["jurisdictions"], ["CN"])
        self.assertFalse(self.errors)

    def test_guided_pdf(self):
        p = self.page
        fixture = p.context.browser.new_page()
        fixture.set_content("<p>We retain account information for 30 days.</p>")
        content = fixture.pdf()
        fixture.close()
        p.click("#helpStart")
        p.click("#tryPdf")
        p.click("#source-pdf")
        p.set_input_files("#walkInput", dict(name="policy.pdf", mimeType="application/pdf", buffer=content))
        p.click("#walkNext")
        self.assertEqual(p.locator("#walkBody input:checked").count(), 0)
        p.click("#walkBack")
        p.click("#walkNext")
        p.check('#walkBody input[value=AU]')
        with p.expect_response("**/pdf?regions=AU") as result:
            p.click("#walkRun")
        self.assertEqual(result.value.status, 200)
        p.wait_for_selector("#decision")
        self.assertIn("No website visit", p.inner_text("#decision"))
        self.assertEqual(p.locator("#brief-focus .leadTeam").first.inner_text(), "Data owner")
        self.assertIn("deletion records", p.locator("#brief-focus .verifyFix").first.inner_text())
        p.click("#clientQuestions")
        draft = p.input_value("#clientDraft")
        self.assertIn("Policy text only", draft)
        self.assertIn("Retention and deletion", draft)
        self.assertNotIn("30 days", draft)
        self.assertNotIn("External service provider", draft)
        self.assertEqual([g["code"] for g in result.value.json()["legal_review"]["groups"]], ["AU"])
        p.keyboard.press("Escape")
        p.click("button.reviewCount")
        track = p.locator("#taskList .taskBar button").first
        p.once("dialog", lambda dialog: dialog.accept())
        p.route("**/history", lambda route: route.fulfill(status=503), times=1)
        track.click()
        p.wait_for_selector(".taskBar [role=alert]")
        self.assertTrue(track.is_enabled())
        p.once("dialog", lambda dialog: dialog.accept())
        track.click()
        p.wait_for_selector(".taskControls select:focus")
        self.assertFalse(p.is_visible("#archive[open]"))
        p.locator(".taskBar select").first.select_option("pending")
        task = p.locator(".caseItem").filter(has_text="30 days").first
        task.locator(".taskControls select").first.select_option("active")
        task.locator(".taskControls button").first.click()
        p.click(".taskBar .taskBack:focus")
        p.wait_for_selector(".dailyRow:has-text('Continue task')")
        p.reload()
        p.locator(".dailyRow").filter(has_text="Policy PDF").locator("button").click()
        p.wait_for_selector(".taskControls select:focus")
        self.assertEqual(task.locator(".taskControls select").first.input_value(), "active")
        self.assertIn("No website visit", p.inner_text("#decision"))
        self.assertFalse(self.errors)

    def test_guided_client(self):
        p = self.page
        async def visit(url, *, restrict_origin):
            self.assertTrue(restrict_origin)
            return await scan_demo("", demo=True, demo_language="en")

        scan = self.enterContext(patch.object(projects, "scan", AsyncMock(side_effect=visit)))
        p.click("#helpStart")
        p.click("#tryClient")
        p.click("#walkCreate")
        p.wait_for_selector("#clientDesk input:focus")
        p.click("#projectBack")
        self.authorize("https://shop.example.com/")
        p.click("#projectBack")
        p.click("#helpStart")
        p.click("#tryClient")
        p.click("#walkNext")
        self.assertIn("Demo practice", p.inner_text("#walkBody"))
        p.check('#walkBody input[value=EU]')
        scan.assert_not_called()
        p.click("#walkRun")
        p.wait_for_selector("#decision", timeout=30000)
        scan.assert_awaited_once_with("https://shop.example.com/", restrict_origin=True)
        self.assertEqual(p.evaluate("current.legal_review.groups.map(g=>g.code)"), ["EU"])
        self.assertTrue(p.is_disabled("#saveLocal"))
        self.assertFalse(self.errors)

    def test_new_client_continues_without_visiting(self):
        p = self.page
        scan = self.enterContext(patch.object(projects, "scan", AsyncMock()))
        p.click("#helpStart")
        p.click("#tryClient")
        p.click("#walkCreate")
        p.wait_for_selector("#clientDesk input:focus")
        p.locator("#clientDesk input").first.fill("New practice")
        p.click("#clientDesk form button")
        p.wait_for_selector("#projectUrl:focus")
        p.fill("#projectUrl", "https://shop.example.com.au/")
        p.click("#projectAdd")
        p.wait_for_selector(".projectCard .governForm[open] input:focus")
        fields = p.locator(".projectCard .governForm input")
        for index, value in enumerate(("Internal-041", "2001-01-01", "2099-01-01")):
            fields.nth(index).fill(value)
        fields.nth(3).check()
        p.click(".projectCard .governForm button")
        p.wait_for_selector("#walkRun")
        self.assertTrue(p.is_checked('#walkBody input[value=AU]'))
        self.assertIn("New practice", p.inner_text("#walkBody"))
        scan.assert_not_called()
        with projects.database() as db:
            db.execute("UPDATE grants SET enabled=0")
        p.click("#walkRun")
        p.locator("#walkError").filter(has_text="authorization").wait_for()
        scan.assert_not_called()
        self.assertFalse(self.errors)

    def test_client_request_export_and_internal_links(self):
        p = self.page
        p.click("#demo")
        p.wait_for_selector("#decision", timeout=35000)
        p.click(".clientPanel summary")
        p.fill("#client-project", "Private project 927")
        p.click("#clientQuestions")
        self.assertEqual(p.locator(".requestItem input:checked").count(), 5)
        self.assertEqual(p.input_value(".linkedQuestion input:focus"), "provider")
        self.assertIn("Site owner", p.inner_text(".linkedQuestion .questionLead"))
        self.assertIn("5", p.inner_text("#copyQuestions"))
        p.click(".pickQuestions")
        for selector in ("#previewQuestions", "#copyQuestions", "#downloadQuestions"):
            self.assertTrue(p.is_disabled(selector))
        p.check('.requestItem input[value="provider"]')
        self.assertIn("1", p.inner_text("#copyQuestions"))
        p.click("#previewQuestions")
        draft = p.input_value("#clientDraft")
        for public in ("Simulated example", "A02", "Please provide"):
            self.assertIn(public, draft)
        for private in ("metrics.example.org", "A01", "180 days", "Private project 927"):
            self.assertNotIn(private, draft)
        with p.expect_download() as saved:
            p.click("#downloadQuestions")
        self.assertEqual(Path(saved.value.path()).read_text(encoding="utf-8-sig"), draft)
        p.evaluate("""Object.defineProperty(navigator, 'clipboard', {configurable:true,
            value:{writeText:async text=>{window.copied=text}}})""")
        p.click("#copyQuestions")
        self.assertEqual(p.evaluate("window.copied"), draft)
        p.click("#internalPlan")
        self.assertFalse(p.is_visible("#downloadQuestions"))
        p.locator(".taskRefs button").filter(has_text="A02").click()
        p.wait_for_selector(".caseItem:focus")
        self.assertIn("metrics.example.org", p.inner_text(".caseItem:focus"))
        p.click("#lang button[aria-pressed=false]")
        p.set_viewport_size({"width": 375, "height": 812})
        p.click("#clientQuestions")
        self.assertTrue(p.eval_on_selector("#followup", "n=>n.scrollWidth<=n.clientWidth"))
        self.assertEqual(p.locator(".requestItem input:checked").count(), 1)
        self.assertIn("网站负责人", p.inner_text(".linkedQuestion .questionLead"))
        self.assertIn("1", p.inner_text("#copyQuestions"))
        p.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
        p.click("#copyQuestions")
        p.wait_for_selector("#clientDraft")
        self.assertIn("外部服务商", p.input_value("#clientDraft"))
        self.assertNotIn("A01", p.input_value("#clientDraft"))
        self.assertFalse(self.errors)

    def test_group_related_page_questions_without_exposing_evidence(self):
        groups, draft = self.page.evaluate("""() => {
            const row={topic:'访问分析',status:'潜在差异，需核实',citations:[],observed:'secret-927'}
            const comparison={rows:[row]}
            const d={comparison,pages:[{report:{comparison}},{error:'secret-927'}]}
            const items=followupGroups(d,[{key:'row:0',topic:'访问分析'},
              {key:'page:0:row:0',topic:'访问分析'},{key:'page:1:wording'}])
            return [items.map(g=>[g.key,g.indices]),clientRequestText(d,items)]
        }""")
        self.assertIn(["access", []], groups)
        self.assertIn(["versions", [2]], groups)
        self.assertIn(["tracking", [0, 1]], groups)
        self.assertIn("[A01, A02]", draft)
        self.assertNotIn("secret-927", draft)
        self.assertFalse(self.errors)

    def test_pause_resume_and_finish_independent_task(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 667})
        visits = []
        p.on("request", lambda r: visits.append(r.url) if r.url.endswith("/audit") else None)
        p.click("#advancedTitle")
        p.click("#batchTitle")
        p.check("#capture")
        p.click("#demo")
        p.wait_for_selector("#saveForLater", timeout=35000)
        prompts = []
        def cancel(dialog):
            prompts.append(dialog.message)
            dialog.dismiss()
        p.once("dialog", cancel)
        p.click("#saveForLater")
        self.assertIn("JPEG", prompts[0])
        self.assertTrue(p.is_visible("#decision"))
        self.assertTrue(p.is_enabled("#saveForLater"))
        p.once("dialog", lambda dialog: dialog.accept())
        p.click("#saveForLater")
        p.wait_for_selector(".dailyRow button")
        self.assertIn("Saved locally", p.inner_text("#edit"))
        p.reload()
        p.wait_for_selector(".dailyRow button")
        self.assertIn("Demo", p.inner_text("#dailyWork"))
        self.assertLess(p.locator(".dailyRow button").bounding_box()["y"], 500)
        p.click(".dailyRow button")
        p.click("button.reviewCount")
        task = p.locator(".caseItem").filter(has_text="180 days").first
        task.locator(".taskControls select").first.select_option("active")
        task.locator(".taskControls textarea").fill("Private note 384")
        task.locator("input[type=date]").fill("2000-01-01")
        task.locator(".taskControls button").first.click()
        task.locator(".taskBack").click()
        p.wait_for_selector(".dailyRow.late")
        p.reload()
        p.wait_for_selector(".dailyRow.late")
        self.assertNotIn("384", p.inner_text("#dailyWork"))
        p.click("#lang button[aria-pressed=false]")
        self.assertIn("已逾期", p.inner_text("#dailyWork"))
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        p.click(".dailyRow button")
        p.wait_for_selector(".taskControls select:focus")
        self.assertEqual(task.locator(".taskControls textarea").input_value(), "Private note 384")
        task.locator(".taskControls select").first.select_option("resolved")
        task.locator(".taskControls button").first.click()
        task.locator(".taskBack").click()
        p.locator(".dailyRow").filter(has_text="打开报告").wait_for()
        self.assertFalse(p.is_visible(".dailyRow.late"))
        self.assertEqual(len(visits), 1)
        self.assertFalse(self.errors)

    def test_home_follows_authorization_task_and_resolution(self):
        p = self.page
        self.assertTrue(p.is_hidden("#dailyWork"))
        async def fixture(url, **kwargs):
            return await scan_demo("", demo=True, demo_language="en")

        visit = self.enterContext(patch.object(projects, "scan", AsyncMock(side_effect=fixture)))
        self.authorize("https://shop.example.com/", "Storefront")
        p.click("#projectBack")
        p.click(".dailyRow button")
        p.wait_for_selector(".projectTools button:focus")
        visit.assert_not_called()
        p.click(".projectTools button:focus")
        p.wait_for_selector(".latestReport:focus", timeout=35000)
        p.click(".latestReport")
        self.assertEqual(p.get_attribute("#decision .nextPrimary", "id"), "clientQuestions")
        p.click("#decision .nextPrimary")
        p.click("#internalPlan")
        p.locator(".taskRefs button").filter(has_text="A04").click()
        task = p.locator(".executive .caseItem").filter(has_text="180 days").first
        task.locator(".taskControls").wait_for()
        task.locator("input[type=date]").fill("2000-01-01")
        task.locator(".taskControls textarea").fill("Secret-777")
        task.locator(".taskControls button").first.click()
        task.locator(".taskControls small").filter(has_text=re.compile("^Saved ·")).wait_for()
        p.click("#edit")
        p.wait_for_selector(".dailyRow.late")
        self.assertIn("Retention", p.inner_text("#dailyWork"))
        self.assertNotIn("Secret-777", p.inner_text("#dailyWork"))
        p.set_viewport_size({"width": 375, "height": 812})
        p.click("#lang button[aria-pressed=false]")
        self.assertIn("已逾期", p.inner_text("#dailyWork"))
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        p.click(".dailyRow button")
        p.wait_for_selector(".taskControls select:focus")
        self.assertEqual(task.locator(".taskControls textarea").input_value(), "Secret-777")
        task.locator(".taskControls select").first.select_option("resolved")
        with p.expect_response("**/projects"):
            task.locator(".taskControls button").first.click()
        p.click("#edit")
        p.locator("#dailyWork").filter(has_text="最近的项目报告").wait_for()
        self.assertFalse(p.is_visible(".dailyRow.late"))
        with projects.database() as db:
            db.execute("UPDATE grants SET enabled=0")
        p.reload()
        p.locator(".dailyRow").filter(has_text="授权已暂停").locator("button").click()
        p.wait_for_selector(".projectCard .governForm[open] input:focus")
        self.assertTrue(p.is_disabled(".projectTools button:first-child"))
        visit.assert_awaited_once()
        self.assertFalse(self.errors)

    def test_home_queue_orders_and_limits_actions(self):
        p = self.page
        p.evaluate("""() => {
          const tasks=[{topic:'收集',due:'2099-01-01'},{linked:true},{overdue:true,due:'2000-01-01'}]
          projectData={clients:[{name:'A',id:'1',archive:[{id:'a',name:'Store',tasks}]}],
            independent:[{id:'demo',kind:'demo',tasks:[{overdue:true,due:'1999-01-01'}]}],
            sites:[{name:'Old site',visits:[],grant:{client:'1',state:'expired'}},
                   {name:'New site',visits:[],grant:{client:'1',state:'active'}}]}
          homeView()
        }""")
        rows = p.locator(".dailyRow")
        self.assertEqual(rows.count(), 1)
        self.assertIn("Overdue", rows.nth(0).inner_text())
        p.click(".dailyHeading button")
        self.assertEqual(rows.count(), 6)
        self.assertIn("Demo", rows.last.inner_text())
        self.assertIn("Authorization expired", rows.nth(1).inner_text())
        self.assertIn("Verify retest", rows.nth(2).inner_text())
        p.click(".dailyHeading button")
        self.assertEqual(rows.count(), 1)
        self.assertFalse(self.errors)

    def test_reply_material_and_home_reminder(self):
        p = self.page
        p.on("dialog", lambda dialog: dialog.accept())
        p.click("#demo")
        p.wait_for_selector("#clientQuestions", timeout=35000)
        p.click("#clientQuestions")
        p.click(".pickQuestions")
        p.check('.requestItem input[value="provider"]')
        p.click("#trackClient")
        p.click("#startTracking")
        p.wait_for_selector("#trackTopic")
        self.assertEqual(p.input_value("#trackTopic"), "provider")
        self.assertIn("(1)", p.inner_text("#markSent"))
        p.click("#markSent")
        p.wait_for_function("document.querySelector('#sentOn').value !== ''")
        p.fill("#clientReply", "Private reply 744")
        p.fill("#followDue", "2000-01-01")
        p.click("#addMaterial")
        row = p.locator(".materialRow").first
        row.locator("input").first.fill("Private file 744")
        blob = b"%PDF-1.4\nprivate attachment 744"
        row.locator("input[type=file]").set_input_files(dict(name="confidential.pdf", mimeType="application/pdf", buffer=blob))
        p.click("#addMaterial")
        p.locator(".materialRow").last.locator("input").first.fill("Outstanding 744")
        p.click("#saveFollowup")
        p.locator(".followupFoot small").filter(has_text="Saved locally").wait_for()
        with p.expect_download() as result:
            p.locator(".materialRow button").filter(has_text="Download").click()
        self.assertEqual(Path(result.value.path()).read_bytes(), blob)
        p.click("#askClient")
        self.assertNotIn("744", p.input_value("#clientDraft"))
        p.keyboard.press("Escape")
        p.wait_for_selector("#workNext")
        self.assertIn("Review materials", p.inner_text("#workNext"))
        p.click("#workNext")
        p.wait_for_selector("#trackTopic")
        self.assertEqual(p.input_value("#trackTopic"), "provider")
        p.keyboard.press("Escape")
        p.reload()
        p.wait_for_selector(".dailyRow.late")
        self.assertEqual(p.locator(".dailyRow").count(), 1)
        self.assertNotIn("744", p.inner_text("#dailyWork"))
        p.click("#lang button[aria-pressed=false]")
        p.set_viewport_size({"width": 375, "height": 812})
        self.assertIn("待补材料", p.inner_text("#dailyWork"))
        p.click(".dailyRow button")
        p.wait_for_selector("#trackTopic")
        self.assertEqual(p.input_value("#trackTopic"), "provider")
        p.click(".trackPanel summary")
        self.assertEqual(p.inner_text(".replyEntry"), "Private reply 744")
        self.assertTrue(p.eval_on_selector("#followup", "n=>n.scrollWidth<=n.clientWidth"))
        p.locator(".materialRow").last.locator("input[type=checkbox]").check()
        p.check("#followClosed")
        p.click("#saveFollowup")
        p.locator(".followupFoot small").filter(has_text="已保存到本机").wait_for()
        p.keyboard.press("Escape")
        p.click("#edit")
        p.locator(".dailyRow").filter(has_text="打开报告").wait_for()
        self.assertNotIn("待补材料", p.inner_text("#dailyWork"))
        self.assertNotIn("744", p.inner_text("#dailyWork"))
        self.assertFalse(self.errors)

    def test_delivery_requires_approval_and_fresh_records(self):
        p = self.page
        p.on("dialog", lambda dialog: dialog.accept())
        p.click("#demo")
        p.wait_for_selector("#clientQuestions", timeout=35000)
        p.click("#clientQuestions")
        p.click("#trackClient")
        p.click("#startTracking")
        p.select_option("#trackTopic", "retention")
        p.fill("#sentOn", "2025-01-01")
        p.fill("#clientReply", "Private-221")
        p.click("#addMaterial")
        p.locator(".materialRow input").first.fill("Private-222")
        p.check(".materialRow input[type=checkbox]")
        self.assertEqual(p.input_value(".materialReview"), "pending")
        p.select_option(".materialReview", "verified")
        p.click("#saveFollowup")
        p.locator(".followupFoot small").filter(has_text="Saved locally").wait_for()
        p.keyboard.press("Escape")
        p.evaluate("window.print=()=>{}")
        p.click("#clientPrint")
        p.wait_for_selector("#previewDelivery")
        self.assertTrue(p.is_disabled("#previewDelivery"))
        p.fill("#reviewerName", "Practice A")
        p.click(".deliveryTopic summary")
        p.locator(".deliveryTopic details").filter(has_text="Private-221").wait_for()
        p.fill(".deliveryTopic textarea", "Approved text 789")
        p.click("#briefFormat")
        self.assertFalse(p.is_visible(".deliveryTopic textarea"))
        p.click("#previewDelivery")
        self.assertNotIn("Approved text", p.text_content(".draftPaper"))
        self.assertNotIn("Private-22", p.text_content(".draftPaper"))
        p.click("#editDelivery")
        p.click("#fullFormat")
        self.assertEqual(p.input_value(".deliveryTopic textarea"), "Approved text 789")
        p.click("#previewDelivery")
        self.assertTrue(p.is_disabled("#printDelivery"))
        self.assertNotIn("Private-22", p.inner_text(".draftPaper"))
        self.assertIn("verified 1", p.inner_text(".draftPaper"))
        p.check("#approveDelivery")
        p.click("#editDelivery")
        p.uncheck(".deliveryTopic input")
        p.click("#previewDelivery")
        self.assertNotIn("Approved text", p.inner_text(".draftPaper"))
        self.assertFalse(p.is_checked("#approveDelivery"))
        p.click("#editDelivery")
        p.check(".deliveryTopic input")
        p.click("#previewDelivery")
        p.check("#approveDelivery")
        p.evaluate("""async () => archiveRequest('/'+storedId+'/tasks/row:0',
          {method:'PUT',headers:{'Content-Type':'application/json'},
           body:JSON.stringify({state:'resolved',note:'Private-223',revision:0})}).then(r=>r.ok)""")
        p.click("#printDelivery")
        p.locator(".deliveryControls small").filter(has_text="Records changed").wait_for()
        self.assertFalse(p.is_checked("#approveDelivery"))
        self.assertEqual(p.locator("#clientPaper").count(), 0)
        p.keyboard.press("Escape")
        p.click("#clientPrint")
        p.fill("#reviewerName", "Practice A")
        p.fill(".deliveryTopic textarea", "Approved text 789")
        p.click("#previewDelivery")
        p.check("#approveDelivery")
        p.click("#printDelivery")
        p.wait_for_selector("#clientPaper", state="attached")
        self.assertEqual(p.locator("#clientPaper .followUp tbody tr").count(), 4)
        pdf = PdfReader(io.BytesIO(p.pdf(prefer_css_page_size=True, print_background=True)))
        text = " ".join(page.extract_text() for page in pdf.pages)
        for word in ("Practice A", "Approved text 789", "Resolved", "verified 1", "A04"):
            self.assertIn(word, text)
        self.assertNotIn("Private-22", text)
        p.click("#workChecklist summary")
        p.locator("#workChecklist").filter(has_text="Last export reviewed here").wait_for()
        self.assertIn("1 of 1 verified", p.inner_text("#workChecklist"))
        self.assertIn("1 of 5 resolved", p.inner_text("#workChecklist"))
        self.assertFalse(self.errors)

    def test_guided_limit_to_pdf(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 667})
        calls = []

        def limit(route):
            calls.append(route.request.url)
            route.fulfill(status=502, json={"detail": "http_429"})

        p.route("**/audit", limit)
        p.click("#helpStart")
        p.click("#tryWeb")
        p.fill("#walkInput", "example.org")
        p.click("#walkNext")
        p.click("#walkRun")
        p.wait_for_selector("#walkPdf")
        self.assertIn("429", p.inner_text("#walkError"))
        self.assertTrue(p.is_disabled("#walkRun"))
        self.assertEqual(p.get_attribute("#walkActions .recoveryPrimary", "id"), "walkPdf")
        self.assertFalse(p.is_visible("#walkNotice"))
        self.assertIn("wording only", p.inner_text("#walkError"))
        self.assertTrue(p.evaluate("""() => {
            const dialog = document.querySelector('#welcome').getBoundingClientRect()
            const message = document.querySelector('#walkError').getBoundingClientRect()
            const action = document.querySelector('#walkPdf').getBoundingClientRect()
            return message.top >= dialog.top && action.top >= message.bottom &&
                   action.bottom <= Math.min(dialog.bottom, innerHeight)
        }"""))
        p.click("#walkPdf")
        self.assertEqual(p.get_attribute("#source-pdf", "aria-pressed"), "true")
        self.assertEqual(len(calls), 1)
        self.assertFalse(self.errors)

    def test_partial_save_then_separate_review(self):
        p = self.page
        result = sample("")
        result["services"] = classify([])
        result["policy"] = dict(error="pdf_link", status="候选页读取失败或被拦截", selection="automatic")
        result["review"] = []
        result["limits"] = ""
        with patch("auditor.app.scan", AsyncMock(return_value=result)) as review:
            p.fill("#url", "https://example.org/")
            p.click("#start")
            p.wait_for_selector(".evidenceRecovery button")
            self.assertIn("PDF", p.inner_text(".evidenceRecovery"))
            p.once("dialog", lambda dialog: dialog.accept())
            p.click(".evidenceRecovery button")
            p.locator(".evidenceRecovery button").filter(has_text="separately").click()
            self.assertEqual(p.get_attribute("#source-pdf", "aria-pressed"), "true")
            self.assertEqual(review.await_count, 1)
            self.assertFalse(self.errors)

    def test_quick_failure_preserves_address(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 812})
        p.click("#lang button[aria-pressed=false]")
        with patch("auditor.app.scan", side_effect=AccessError("http_404")) as visit:
            p.fill("#url", "https://example.org/old")
            p.click("#start")
            p.wait_for_selector("#recovery button")
            self.assertIn("页面不存在", p.inner_text("#status"))
            self.assertEqual(p.get_attribute("#recovery .recoveryPrimary", "id"), "editAddress")
            self.assertFalse(p.locator("#advanced").evaluate("e=>e.open"))
            p.click("#editAddress")
            self.assertTrue(p.is_visible("#url:focus"))
            self.assertIn("只复核政策", p.inner_text("#recovery"))
            p.locator("#recovery button").filter(has_text="改用政策网址").click()
            p.wait_for_selector("#source-notice")
            p.keyboard.press("Escape")
            self.assertEqual(p.input_value("#url"), "https://example.org/old")
            self.assertEqual(visit.await_count, 1)
            self.assertFalse(self.errors)

    def test_recovery_does_not_retry_or_change_scope(self):
        p = self.page
        with patch("auditor.app.scan", side_effect=AccessError("challenge")) as visit:
            p.fill("#url", "https://example.org/")
            p.click("#start")
            p.click("#showAssisted")
            self.assertTrue(p.is_visible("#assisted:focus"))
            self.assertFalse(p.is_checked("#assisted"))
            self.assertFalse(p.is_visible("#noticeUrl"))
            visit.assert_awaited_once()
        with patch("auditor.app.scan", side_effect=AccessError("http_429")) as visit:
            p.click("#start")
            p.wait_for_selector("#status.error")
            self.assertIn("429", p.inner_text("#status"))
            self.assertFalse(p.is_visible("#showAssisted"))
            self.assertFalse(p.is_visible("#editAddress"))
            self.assertEqual(p.get_attribute("#recovery .recoveryPrimary", "id"), "useLocalPolicy")
            p.click("#useLocalPolicy")
            self.assertEqual(p.get_attribute("#source-pdf", "aria-pressed"), "true")
            visit.assert_awaited_once()
        self.assertFalse(self.errors)

    def test_incomplete_policy_keeps_visit_and_recommends_source(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 667})
        for text, code, expected, source in [
            ("", "pdf_link", "opens a PDF", "file"),
            ("", "inline_notice", "direct policy link or PDF", "url"),
            ("", "", "no policy link on this page", "url"),
            ("", "no_notice", "could not read the policy", "url"),
            ("Privacy", "", "only an excerpt", "url"),
        ]:
            with self.subTest(code=code):
                p.reload()
                result = dict(sample(text), services=classify([]), review=[], limits="")
                result["policy"].update(status="正文较短，可能仅为简介" if text else "未发现候选链接", error=code)
                with patch("auditor.app.scan", AsyncMock(return_value=result)) as visit:
                    p.fill("#url", "https://example.org/")
                    p.click("#start")
                    p.wait_for_selector("#decision .nextPrimary")
                    self.assertIn(expected, p.inner_text(".decisionCaution"))
                    self.assertEqual(p.get_attribute("#decision .nextPrimary", "id"), "supplementPolicy")
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p.once("dialog", lambda dialog: dialog.accept())
                    p.click("#supplementPolicy")
                    self.assertEqual(p.get_attribute("#policySource", "type"), source)
                    p.keyboard.press("Escape")
                    self.assertIn("example.org", p.inner_text("#title"))
                    visit.assert_awaited_once()
        self.assertFalse(self.errors)

    def test_supplement_save_failure_is_visible_and_retry_keeps_visit(self):
        p = self.page
        result = dict(sample(""), services=classify([]), review=[], limits="")
        result["policy"]["status"] = "未发现候选链接"
        with patch("auditor.app.scan", AsyncMock(return_value=result)) as visit:
            p.fill("#url", "example.org")
            p.click("#start")
            p.wait_for_selector("#supplementPolicy")
            p.on("dialog", lambda dialog: dialog.accept())
            p.route("**/history", lambda route: route.fulfill(status=503, json={}), times=1)
            p.click("#supplementPolicy")
            p.wait_for_selector("#decision .saveError:focus")
            self.assertIn("Keep this tab open", p.inner_text(".saveError"))
            self.assertFalse(p.is_visible("#policyDialog"))
            p.click("#supplementPolicy")
            p.wait_for_selector("#policySource")
            self.assertFalse(p.is_visible(".saveError"))
            visit.assert_awaited_once()
        self.assertFalse(self.errors)

    def test_missing_page_opens_specific_gap_without_revisit(self):
        p = self.page
        base = dict(sample("Privacy notice"), services=classify([]), review=[], limits="",
                    pages=[dict(path="/pricing", error="http_403")], partial=True)
        base["policy"].update(analyze("Privacy notice"), status="候选正文待核对")
        with patch("auditor.app.scan", AsyncMock(return_value=base)) as visit:
            p.fill("#url", "example.org")
            p.click("#start")
            p.click("#decision .nextPrimary")
            p.wait_for_selector("#firstGap:focus")
            self.assertIn("/pricing", p.inner_text("#firstGap"))
            self.assertIn("403", p.inner_text("#firstGap"))
            visit.assert_awaited_once()
        self.assertFalse(self.errors)

    def test_policy_supplement_and_confirmation(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 812})
        base = dict(sample(""), services=classify([]), review=[], limits="")
        base["policy"] = dict(status="未发现候选链接")
        with patch("auditor.app.scan", AsyncMock(return_value=base)) as visit:
            p.fill("#url", "https://example.org/")
            p.click("#start")
            p.once("dialog", lambda dialog: dialog.accept())
            p.click("#supplementPolicy")
            p.locator("#policyDialog").get_by_role("button", name="Local PDF", exact=True).click()
            fixture = p.context.browser.new_page()
            fixture.set_content("<p>We retain account information for 30 days.</p>")
            content = fixture.pdf()
            fixture.close()
            p.set_input_files("#policySource", dict(name="notice.pdf", mimeType="application/pdf", buffer=content))
            p.click("#readPolicy")
            p.wait_for_selector("#applyPolicy")
            self.assertIn("30 days", p.inner_text("#policyDialog pre"))
            self.assertTrue(p.locator("#policyDialog").evaluate("e=>e.scrollWidth<=e.clientWidth"))
            p.click("#applyPolicy")
            p.wait_for_selector("#verifyPolicy")
            self.assertIn("Applicability pending", p.inner_text(".supplementBox"))
            p.click("#verifyPolicy")
            self.assertTrue(p.is_disabled("#applyPolicy"))
            p.check("#policyChecked")
            p.click("#applyPolicy")
            p.locator(".supplementBox strong").filter(has_text="confirmed manually").wait_for()
            p.click("#openOriginal")
            p.wait_for_selector(".supplementBox details summary")
            p.click(".supplementBox details summary")
            p.locator(".supplementBox details button").nth(1).wait_for()
            self.assertEqual(visit.await_count, 1)
            self.assertFalse(self.errors)

    def test_supplement_url_and_delivery(self):
        p = self.page
        base = dict(sample("Original text"), services=classify([]), review=[], limits="")
        base["policy"]["status"] = "候选正文待核对"
        source = dict(sample("We retain customer details for 30 days."), mode="notice",
                      services=classify([]), review=[], limits="", observations_available=False)
        source["policy"].update(source="https://example.org/policy", selection="manual", status="正文较短，可能仅为简介")
        for record in (base, source):
            record["policy"].update(analyze(record["policy"]["text"]))
        with patch("auditor.app.scan", AsyncMock(side_effect=[base, source])) as visit:
            p.fill("#url", "https://example.org/")
            p.click("#start")
            p.once("dialog", lambda dialog: dialog.accept())
            p.click("#supplementPolicy")
            p.fill("#policySource", "https://example.org/policy?private=1")
            p.click("#readPolicy")
            self.assertEqual(visit.await_count, 1)
            p.fill("#policySource", "example.org/policy")
            p.click("#readPolicy")
            p.wait_for_selector("#applyPolicy")
            self.assertTrue(visit.await_args.kwargs["policy_only"])
            self.assertEqual(visit.await_args.args[0], "https://example.org/policy")
            p.click("#applyPolicy")
            p.wait_for_selector("#verifyPolicy")
            p.click("#clientPrint")
            p.fill("#reviewerName", "Example")
            self.assertTrue(p.is_hidden("#previewDelivery"))
            p.wait_for_selector(".draftPaper")
            self.assertIn("Applicability pending", p.inner_text(".draftPaper"))
            self.assertTrue(p.is_disabled("#printDelivery"))
            self.assertEqual(visit.await_count, 2)
            self.assertFalse(self.errors)

    def test_home_shortcuts_follow_viewport_and_keep_focus(self):
        p = self.page
        p.set_viewport_size({"width": 1280, "height": 900})
        p.focus("aside #tryHistory")
        for width, container in ((375, "main"), (1280, "aside")):
            p.set_viewport_size({"width": width, "height": 812})
            p.wait_for_selector(f"{container} #tryHistory:focus", timeout=3000)
            self.assertTrue(p.is_hidden(".workspaceNav"))
            self.assertTrue(p.is_visible("#practice #demo"))
            self.assertEqual(p.locator("#entryPoints").count(), 1)
            self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_four_steps_and_finding_shortcut(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 812})
        active = "#reviewSteps [aria-current=step]"
        self.assertIn("Enter site", p.inner_text(active))
        p.click("#tryTasks")
        self.assertIn("No outstanding items", p.inner_text("#dailyWork"))
        p.click("#dailyWork button")
        p.fill("#url", "example.org")
        p.press("#url", "Tab")
        self.assertEqual(p.input_value("#url"), "https://example.org")
        # Capture the in-flight step before the offline response can complete.
        checking = []

        def capture_step(route):
            checking.append((p.inner_text(active), p.is_visible("#form"), p.is_visible("#auditProgress")))
            route.fallback()

        p.route("**/audit", capture_step, times=1)
        p.click("#demo")
        p.wait_for_selector("#decision", timeout=35000)
        self.assertIn("Check site", checking[0][0])
        self.assertEqual(checking[0][1:], (False, True))
        self.assertEqual(p.locator("#decision .decisionFoot .nextPrimary:visible").count(), 1)
        self.assertFalse(p.is_visible("#decision .priorityChart"))
        p.click(".chartPanel summary")
        self.assertTrue(p.is_visible("#decision .priorityChart"))
        p.click(".chartPanel summary")
        p.click("button.reviewCount")
        self.assertTrue(p.locator("#taskList").evaluate("e=>e.open"))
        p.click("#taskList summary")
        self.assertIn("Review findings", p.inner_text(active))
        self.assertEqual(p.locator("#decision li .findingSummary").count(), 3)
        p.locator("#decision .askFinding").first.click()
        self.assertTrue(p.is_visible("#followup .linkedQuestion"))
        self.assertTrue(p.is_visible(".linkedQuestion input:focus"))
        p.click(".closeFollowup")
        p.click("#workChecklist summary")
        self.assertIn("Simulated visit", p.inner_text("#workChecklist"))
        p.locator("#workChecklist button").last.click()
        self.assertIn("Review client PDF", p.inner_text("#deliveryReview [aria-current=step]"))
        p.keyboard.press("Escape")
        p.click("#lang button[aria-pressed=false]")
        self.assertIn("核实发现", p.inner_text(active))
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.assertFalse(self.errors)

    def test_check_original_policy_without_another_visit(self):
        p = self.page
        result = dict(sample("We retain data for 30 days."), services=classify([]), review=[], limits="")
        result["policy"].update(analyze(result["policy"]["text"]), source="https://example.org/privacy",
                                status="候选正文待核对", selection="automatic")
        with patch("auditor.app.scan", AsyncMock(return_value=result)) as visit:
            p.fill("#url", "https://example.org/")
            p.click("#start")
            p.click("#workChecklist summary")
            p.once("dialog", lambda dialog: dialog.accept())
            p.locator("#workChecklist button").filter(has_text="Policy applicability").click()
            p.wait_for_selector("#policyChecked")
            self.assertTrue(p.is_disabled("#applyPolicy"))
            p.check("#policyChecked")
            p.click("#applyPolicy")
            p.wait_for_selector("#openOriginal")
            p.click("#workChecklist summary")
            self.assertIn("Confirmed manually", p.inner_text("#workChecklist"))
            self.assertEqual(visit.await_count, 1)
            self.assertFalse(self.errors)

    def test_first_client_from_home_to_delivery(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 812})
        p.click("#lang button[aria-pressed=false]")
        async def fixture(url, *, restrict_origin):
            self.assertTrue(restrict_origin)
            return await scan_demo("", demo=True)
        visit = self.enterContext(patch.object(projects, "scan", AsyncMock(side_effect=fixture)))
        p.click("#startClient")
        p.fill("#firstName", "测试客户")
        p.fill("#firstUrl", "shop.example.com")
        p.fill("#firstRef", "Private-2026")
        p.fill("#firstStart", "2020-01-01")
        p.fill("#firstEnd", "2019-01-01")
        p.check("#firstAllowed")
        p.click("#firstSave")
        self.assertIn("截止日期", p.inner_text("#walkError"))
        self.assertEqual(p.input_value("#firstName"), "测试客户")
        self.assertTrue(p.locator("#welcome").evaluate("e=>e.scrollWidth<=e.clientWidth"))
        p.fill("#firstEnd", "2099-12-31")
        self.assertFalse(p.is_checked("#firstAllowed"))
        p.click("#walkBack")
        p.click("#tryClient")
        self.assertEqual(p.input_value("#firstRef"), "Private-2026")
        self.assertFalse(p.is_checked("#firstAllowed"))
        p.check("#firstAllowed")
        p.click("#firstSave")
        p.wait_for_selector("#walkRun")
        self.assertIn("https://shop.example.com/", p.inner_text("#walkBody"))
        visit.assert_not_called()
        p.click("#walkRun")
        p.wait_for_selector("#clientPrint", timeout=35000)
        p.click("#clientPrint")
        p.fill("#reviewerName", "项目组")
        self.assertFalse(p.is_checked("#includeProfile"))
        p.wait_for_selector(".draftPaper")
        self.assertNotIn("测试客户", p.inner_text(".draftPaper"))
        p.check("#approveDelivery")
        p.check("#includeProfile")
        self.assertFalse(p.is_checked("#approveDelivery"))
        self.assertIn("测试客户", p.inner_text(".draftPaper"))
        self.assertNotIn("Private-2026", p.inner_text(".draftPaper"))
        self.assertTrue(p.is_disabled("#printDelivery"))
        p.check("#approveDelivery")
        p.evaluate("window.print=()=>{}")
        p.click("#printDelivery")
        p.wait_for_selector("#clientPaper", state="attached")
        self.assertIn("测试客户", p.text_content("#clientPaper"))
        self.assertIn("建议核对材料", p.text_content("#clientPaper .firstEvidence"))
        self.assertIn("A02", p.locator("#clientPaper .followUp tbody th").first.text_content())
        p.evaluate("window.dispatchEvent(new Event('afterprint'))")
        p.click("#archiveTitle")
        p.wait_for_selector("#historyQuery")
        p.fill("#historyQuery", "测试客户 shop")
        self.assertIn("测试客户", p.inner_text(".savedRow:visible"))
        p.fill("#historyQuery", "Private-2026")
        self.assertFalse(p.is_visible(".savedRow"))
        self.assertFalse(self.errors)
        visit.assert_awaited_once()

    def test_management_brief_follows_evidence_and_remaining_tasks(self):
        cases = self.page.evaluate('''() => {
          const d={mode:'notice',policy:{text:'policy'},comparison:{coverage:'extracted'}}
          const pages=[{report:d}]
          function brief(ranks, done=[], gaps=false, pending=false){
            const tasks=ranks.map((rank,i)=>({key:'excerpt:'+i,rank}))
            const progress={tasks:Object.fromEntries(done.map(i=>[tasks[i].key,{state:'resolved'}])),
              topics:pending?[{counts:{pending:1}}]:[]}
            const result=managementBrief(d,{tasks,pages:gaps?[...pages,{error:'blocked'}]:pages},progress)
            return [result.mode,result.advice,result.meaning,result.counts]
          }
          return [brief([1,2,3]), brief([1,2,3],[0]), brief([1,2,3],[0,1]),
            brief([1],[0]), brief([1],[0],true), brief([],[]), brief([2],[0],false,true),
            brief([1],[],true)]
        }''')
        self.assertEqual([x[0] for x in cases], [
            "conflict", "clarify", "routine", "closed", "limited", "empty", "limited", "conflict"])
        self.assertIn("Investigate now", cases[0][1])
        self.assertEqual(cases[1][3], [0, 1, 1])
        self.assertIn("routine review", cases[1][1])
        self.assertIn("closure evidence", cases[3][1])
        self.assertIn("Pages unavailable", cases[4][2])
        self.assertIn("outstanding records", cases[6][1])
        self.assertIn("Pages unavailable", cases[7][2])

    def test_decision_materials_and_priorities(self):
        p = self.page
        p.on("dialog", lambda dialog: dialog.accept())
        p.click("#demo")
        p.wait_for_selector("#view-materials", timeout=35000)
        first = p.locator("#brief-focus li").first
        self.assertIn("supplier", first.locator(".proofHint").first.inner_text())
        self.assertEqual(first.locator(".leadTeam").first.inner_text(), "Site owner")
        self.assertIn("supplier list", first.locator(".verifyFix").first.inner_text())
        self.assertIn("metrics.example.org", first.locator(".findingSummary").inner_text())
        self.assertEqual(p.evaluate("""taskChecks([
            {key:'cookies', indices:[0,1]}, {key:'conflict', indices:[1]},
            {key:'source', indices:[1]}, {key:'provider', indices:[2]}
        ],1).map(g=>g.key)"""), ["source", "conflict", "cookies"])
        p.click("#view-materials")
        self.assertFalse(p.is_visible("#brief-focus"))
        self.assertEqual(p.locator(".requestSummary").count(), 5)
        provider = p.locator('.requestSummary[data-topic="provider"]')
        self.assertIn("A02", provider.inner_text())
        provider.locator("button").first.click()
        self.assertTrue(p.is_visible('.linkedQuestion input[value="provider"]'))
        self.assertEqual(p.locator(".requestItem input:checked").count(), 5)
        p.click(".closeFollowup")
        provider.locator("button").last.click()
        p.click("#startTracking")
        p.wait_for_selector("#trackTopic")
        self.assertEqual(p.input_value("#trackTopic"), "provider")
        p.click("#addMaterial")
        p.locator(".materialRow input").first.fill("Private supplier note 733")
        p.click("#saveFollowup")
        p.locator(".followupFoot small").filter(has_text="Saved locally").wait_for()
        p.keyboard.press("Escape")
        p.click("#view-materials")
        provider.filter(has_text="missing or insufficient").wait_for()
        self.assertNotIn("733", p.inner_text("#brief-materials"))
        p.click("#view-plan")
        self.assertIn("A02", p.locator("#brief-plan .priorityTask strong").first.inner_text())
        task = p.locator('#brief-plan .priorityTask').filter(has_text="A02").first
        task.locator("summary").click()
        self.assertIn("supplier list", task.inner_text())
        task.locator("button").click()
        item = p.locator(".caseItem:focus")
        self.assertIn("A02", item.inner_text())
        saved = p.locator(".caseItem").nth(1)
        saved.locator(".taskControls select").first.select_option("resolved")
        saved.locator(".taskControls button").first.click()
        p.wait_for_selector("#brief-plan .doneTasks")
        self.assertIn("4 open tasks", p.inner_text(".reviewCount"))
        advice = p.inner_text("#decision .investigationAdvice")
        self.assertIn("3 need evidence", advice)
        self.assertIn("1 needs routine review", advice)
        self.assertIn("A04", p.locator("#brief-focus .decisionID").first.text_content())
        self.assertEqual(p.text_content("#decision .priorityRing b"), "4")
        self.assertFalse(p.is_visible(".decisionMeaning"))
        p.click("#decision .briefContext summary")
        self.assertTrue(p.is_visible(".decisionMeaning"))
        self.assertIn("backups", p.inner_text(".decisionMeaning"))
        self.assertEqual(first.locator(".leadTeam").first.text_content(), "Data owner")
        self.assertIn("deletion records", first.locator(".verifyFix").first.text_content())
        p.click("#clientPrint")
        p.fill("#reviewerName", "Review team")
        self.assertEqual(p.locator(".draftPaper").count(), 0)
        p.click("#previewDelivery")
        self.assertIn("A04", p.locator(".draftPaper .firstTask").first.inner_text())
        self.assertNotIn("A02", " ".join(p.locator(".draftPaper .firstTask").all_inner_texts()))
        self.assertIn("A02", p.inner_text(".draftPaper .appendix"))
        closed = p.locator(".draftPaper .caseItem").filter(has_text="A02").first
        self.assertIn("No retest is linked",closed.inner_text())
        self.assertIn("metrics.example.org",closed.inner_text())
        self.assertEqual(closed.locator(".taskRole").count(),0)
        self.assertIn("backups", p.inner_text(".draftPaper .leadAction"))
        self.assertEqual(advice, p.inner_text(".draftPaper .investigationAdvice"))
        self.assertNotIn("733", p.inner_text(".draftPaper .leadAction"))
        self.assertEqual(p.locator(".draftPaper .rankCounts strong").all_text_contents(), ["0", "3", "1"])
        p.keyboard.press("Escape")
        self.assertNotIn("A02", p.inner_text("#brief-plan .priorityGroup"))
        p.click("#brief-plan .doneTasks summary")
        self.assertIn("A02", p.inner_text(".doneTasks"))
        self.assertIn("without a linked retest", p.inner_text(".doneTasks .resolutionNote"))
        p.set_viewport_size({"width": 375, "height": 812})
        p.click("#lang button[aria-pressed=false]")
        self.assertEqual(p.get_attribute("#view-plan", "aria-pressed"), "true")
        for tab in ("materials", "focus", "plan"):
            p.click("#view-"+tab)
            self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.assertFalse(self.errors)

    def test_search_local_history_and_restore(self):
        p = self.page
        p.on("dialog", lambda dialog: dialog.accept())
        p.fill("#url", "ftp://example.org")
        p.press("#url", "Tab")
        self.assertIn("https://", p.eval_on_selector("#url", "e=>e.validationMessage"))
        p.fill("#url", "example.org")
        p.press("#url", "Tab")
        self.assertTrue(p.eval_on_selector("#url", "e=>e.validity.valid"))
        p.click("#demo")
        p.wait_for_selector("#saveLocal", timeout=35000)
        p.click("#saveLocal")
        p.wait_for_selector("#historyQuery")
        p.fill("#historyQuery", "SHOP.EXAMPLE")
        self.assertTrue(p.is_visible(".savedRow"))
        p.select_option("#historyFilter", "web")
        self.assertFalse(p.is_visible(".savedRow"))
        self.assertIn("Selected outside filter", p.inner_text("#historyMatches"))
        p.click(".historySearch button")
        self.assertTrue(p.is_checked(".savedRow input"))
        p.set_viewport_size({"width": 375, "height": 812})
        p.select_option("#historyFilter", "demo")
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        p.click(".reopen")
        p.wait_for_selector("#decision")
        p.wait_for_selector("#historyQuery", state="hidden")
        self.assertFalse(self.errors)

    def test_guide_reuses_address_only_after_local_validation(self):
        p = self.page
        calls = []
        p.on("request", lambda r: calls.append(r.url) if r.url.endswith("/audit") else None)
        p.fill("#url", "example.com.au/about")
        p.click("#helpStart")
        p.click("#tryWeb")
        p.wait_for_selector("#walkRun")
        self.assertIn("https://example.com.au/about", p.inner_text(".walkSummary"))
        self.assertTrue(p.is_checked('#walkBody input[value=AU]'))
        p.click("#walkBack")
        self.assertIn("example.com.au/about", p.input_value("#walkInput"))
        p.keyboard.press("Escape")
        p.fill("#url", "https://example.org/?token=private")
        p.click("#helpStart")
        p.click("#tryWeb")
        self.assertTrue(p.is_visible("#cleanAddress"))
        self.assertTrue(p.is_hidden("#walkRun"))
        p.click("#cleanAddress")
        p.click("#walkNext")
        self.assertNotIn("private", p.inner_text(".walkSummary"))
        self.assertFalse(calls)
        self.assertFalse(self.errors)

    def test_address_to_client_pdf_without_extra_preview_or_visit(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 667})
        p.click("#lang button[aria-pressed=false]")

        async def fixture(url, *args, **kwargs):
            return await scan_demo("", demo=True, demo_language="zh")

        visit = self.enterContext(patch("auditor.app.scan", AsyncMock(side_effect=fixture)))
        p.fill("#url", "shop.example.com")
        p.press("#url", "Enter")
        p.wait_for_selector("#reviewSteps #clientPrint", timeout=35000)
        self.assertEqual(visit.await_args.args[0], "https://shop.example.com")
        self.assertEqual(p.locator("#reviewSteps .passed").count(), 2)
        self.assertTrue(p.locator("#clientPrint").evaluate("e=>e.getBoundingClientRect().top>=0"))
        p.click("#clientPrint")
        p.wait_for_selector(".draftPaper")
        self.assertTrue(p.is_hidden("#previewDelivery"))
        self.assertTrue(p.is_disabled("#approveDelivery"))
        p.fill("#reviewerName", "   ")
        self.assertTrue(p.is_disabled("#approveDelivery"))
        p.fill("#reviewerName", "复核小组")
        self.assertIn("复核小组", p.inner_text(".draftPaper .reviewStamp"))
        p.check("#approveDelivery")
        p.fill("#exportClient", "客户 <A>")
        self.assertIn("客户 <A>", p.inner_text(".draftPaper .paperMeta"))
        self.assertTrue(p.is_disabled("#printDelivery"))
        p.check("#approveDelivery")
        p.fill("#reviewerName", "复核人乙")
        self.assertFalse(p.is_checked("#approveDelivery"))
        self.assertTrue(p.is_hidden(".saveInstructions"))
        self.assertTrue(p.locator(".deliveryScroll").evaluate("e=>e.scrollWidth<=e.clientWidth"))
        p.check("#approveDelivery")
        p.evaluate("window.print=()=>{}")
        p.click("#printDelivery")
        p.wait_for_selector("#clientPaper", state="attached")
        self.assertIn("复核人乙", p.text_content("#clientPaper"))
        self.assertNotIn("复核小组", p.text_content("#clientPaper"))
        p.evaluate("window.dispatchEvent(new Event('afterprint'))")
        p.wait_for_selector("#printReturn")
        self.assertIn("是否已保存", p.inner_text("#printReturn"))
        p.click("#clientPrint")
        p.wait_for_selector(".draftPaper")
        self.assertEqual(p.input_value("#exportClient"), "")
        self.assertFalse(p.is_checked("#approveDelivery"))
        p.keyboard.press("Escape")
        self.assertEqual(visit.await_count, 1)
        self.assertFalse(self.errors)

    def test_direct_pdf_download_and_retry(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 667})
        p.click("#demo")
        p.wait_for_selector("#clientPrint", timeout=35000)
        p.click("#clientPrint")
        p.fill("#reviewerName", "Review team")
        p.fill("#exportClient", "Example client")
        self.assertTrue(p.is_disabled("#downloadDelivery"))
        p.check("#approveDelivery")
        p.route("**/export/client-pdf", lambda r: r.fulfill(status=503), times=1)
        p.click("#downloadDelivery")
        p.locator(".deliveryControls small").filter(has_text="Retry").wait_for()
        self.assertTrue(p.is_enabled("#printDelivery"))
        self.assertEqual(p.input_value("#exportClient"), "Example client")
        p.click("#briefFormat")
        self.assertTrue(p.is_disabled("#downloadDelivery"))
        p.check("#approveDelivery")
        self.assertTrue(p.locator("#deliveryReview").evaluate("e=>e.scrollWidth<=e.clientWidth"))
        with p.expect_download(timeout=35000) as event:
            p.click("#downloadDelivery")
        saved = event.value
        self.assertTrue(saved.suggested_filename.startswith("privacy-summary-"))
        pdf = PdfReader(saved.path())
        self.assertEqual(len(pdf.pages), 1)
        text = pdf.pages[0].extract_text()
        self.assertIn("Insufficient evidence", text)
        self.assertIn("Example client", text)
        self.assertIn("Review team", text)
        self.assertNotIn("Follow-up checklist", text)
        self.assertIn(saved.suggested_filename, p.inner_text("#printReturn"))
        self.assertFalse(self.errors)

    def test_download_rechecks_changes_during_render(self):
        p = self.page
        p.click("#demo")
        p.wait_for_selector("#saveForLater", timeout=35000)
        p.once("dialog", lambda d: d.accept())
        p.click("#saveForLater")
        p.click(".dailyRow button")
        p.click("#clientPrint")
        p.fill("#reviewerName", "Reviewer")
        p.check("#approveDelivery")
        downloads = []
        p.on("download", lambda d: downloads.append(d))
        pending = []
        p.route("**/export/client-pdf", lambda r: pending.append(r), times=1)
        with p.expect_request("**/export/client-pdf"):
            p.click("#downloadDelivery")
        self.assertTrue(p.is_disabled("#downloadDelivery"))
        self.assertTrue(p.evaluate("""async () => (await archiveRequest('/'+storedId+'/tasks/row:0',
          {method:'PUT',headers:{'Content-Type':'application/json'},
           body:JSON.stringify({state:'resolved',note:'Sensitive',revision:0})})).ok"""))
        pending[0].fulfill(content_type="application/pdf", body=b"%PDF-1.7")
        p.locator(".deliveryControls small").filter(has_text="Records changed").wait_for()
        self.assertFalse(p.is_checked("#approveDelivery"))
        self.assertTrue(p.is_disabled("#downloadDelivery"))
        self.assertFalse(downloads)
        self.assertFalse(self.errors)

    def test_first_review_and_export_choices(self):
        p = self.page
        p.set_viewport_size({"width": 375, "height": 812})
        visits = []
        p.on("request", lambda r: visits.append(r.url) if r.url.endswith("/audit") else None)
        p.click("#helpStart")
        self.assertIn("1 of 3", p.inner_text("#walkStep"))
        p.click("#tryWeb")
        self.assertIn("2 of 3", p.inner_text("#walkStep"))
        p.fill("#walkInput", "shop.example.com/products?token=private#top")
        p.click("#cleanAddress")
        self.assertEqual(p.input_value("#walkInput"), "shop.example.com/products")
        p.click("#walkNext")
        self.assertIn("3 of 3", p.inner_text("#walkStep"))
        self.assertNotIn("private", p.inner_text("#walkBody"))
        self.assertFalse(visits)
        p.keyboard.press("Escape")
        p.click("#demo")
        p.wait_for_selector("#clientPrint", timeout=35000)
        self.assertIn("5 open tasks", p.inner_text(".reviewCount"))
        self.assertIn("4 need evidence", p.inner_text("#decision .investigationAdvice"))
        p.click("#clientPrint")
        p.click("#briefFormat")
        p.fill("#reviewerName", "Sample team")
        p.fill("#exportClient", "Export only <demo>")
        p.wait_for_selector(".draftPaper")
        self.assertIn("Export only <demo>", p.inner_text(".draftPaper"))
        self.assertFalse(p.is_visible(".previewJumps"))
        self.assertFalse(p.locator(".draftPaper .appendix").count())
        p.check("#approveDelivery")
        self.assertTrue(p.is_visible(".saveInstructions"))
        self.assertTrue(p.is_enabled("#printDelivery"))
        p.click("#fullFormat")
        self.assertFalse(p.is_checked("#approveDelivery"))
        self.assertEqual(p.input_value("#exportClient"), "Export only <demo>")
        p.fill("#exportClient", "")
        p.wait_for_selector(".draftPaper")
        self.assertNotIn("Export only", p.inner_text(".draftPaper"))
        p.click(".previewJumps button:last-child")
        self.assertTrue(p.is_visible(".draftPaper .followUp:focus"))
        self.assertTrue(p.is_visible(".draftPaper .appendix"))
        self.assertTrue(p.is_disabled("#printDelivery"))
        self.assertTrue(p.locator("#deliveryReview").evaluate("e=>e.scrollWidth<=e.clientWidth"))
        self.assertFalse(self.errors)

    def test_address_feedback_is_local_and_reversible(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 568})
        visits = []
        p.on("request", lambda r: visits.append(r.url) if r.url.endswith("/audit") else None)
        self.assertTrue(p.evaluate("""document.querySelector('.brand').getBoundingClientRect().right <
            document.querySelector('#lang').getBoundingClientRect().left"""))
        for value in ["", "bad address", "ftp://example.org", "https://user:secret@example.org", "https://example.org:9000"]:
            p.fill("#url", value)
            p.press("#url", "Enter")
            self.assertTrue(p.is_visible("#url:focus"))
            self.assertTrue(p.is_visible("#addressIssue"))
            self.assertNotIn("secret", p.inner_text("#addressIssue"))
            self.assertTrue(p.locator("#addressIssue").evaluate("n=>n.getBoundingClientRect().bottom<=innerHeight"))
        p.fill("#url", "https://example.org/a?token=example-secret-427#part")
        p.press("#url", "Tab")
        self.assertTrue(p.is_hidden("#addressIssue"))
        self.assertTrue(p.is_visible("#stripExtras"))
        self.assertNotIn("example-secret-427", p.inner_text("#addressExtras"))
        self.assertIn("token", p.input_value("#url"))
        p.click("#stripExtras")
        self.assertEqual(p.input_value("#url"), "https://example.org/a")
        self.assertTrue(p.is_hidden("#addressExtras"))
        p.press("#clearAddress", "Enter")
        self.assertTrue(p.is_visible("#url:focus"))
        self.assertEqual(p.input_value("#url"), "")
        self.assertFalse(visits or self.errors)

    def test_preview_navigation_and_keyboard(self):
        p = self.page
        p.set_viewport_size({"width": 1280, "height": 720})
        p.click("#demo")
        p.wait_for_selector("#clientPrint", timeout=35000)
        p.press("#clientPrint", "Enter")
        p.wait_for_selector("#reviewerName:focus")
        p.fill("#reviewerName", "Review team")
        p.press(".previewJumps button:last-child", "Enter")
        p.wait_for_selector('.previewJumps button:last-child[aria-current="location"]')
        self.assertTrue(p.is_visible(".draftPaper .followUp:focus"))
        self.assertTrue(p.locator("#reviewerName").evaluate("""n=>n.getBoundingClientRect().top >=
             n.closest('.deliveryScroll').getBoundingClientRect().top"""))
        p.set_viewport_size({"width": 960, "height": 650})
        p.check("#approveDelivery")
        self.assertTrue(p.locator(".previewJumps button:last-child").evaluate("""n=>n.getBoundingClientRect().bottom <=
            n.closest('.deliveryScroll').getBoundingClientRect().bottom"""))
        p.press(".previewJumps button:first-child", "Enter")
        p.wait_for_selector('.previewJumps button:first-child[aria-current="location"]')
        p.set_viewport_size({"width": 375, "height": 667})
        p.press(".previewJumps button:last-child", "Enter")
        p.wait_for_selector("#editDelivery")
        p.press("#editDelivery", "Enter")
        self.assertTrue(p.is_visible("#reviewerName:focus"))
        self.assertEqual(p.input_value("#reviewerName"), "Review team")
        p.keyboard.press("Escape")
        self.assertTrue(p.is_visible("#clientPrint:focus"))
        self.assertFalse(self.errors)

    def test_workspace_deadlines_and_filtering(self):
        p = self.page
        p.wait_for_load_state("networkidle")
        p.evaluate("""() => {
          projectData={sites:[],clients:[
            {name:'A',id:'a',archive:[{id:'1',name:'Store',tasks:[{linked:true},{overdue:true}]}]},
            {name:'B',id:'b',archive:[{id:'2',name:'Portal',tasks:[{today:true,topic:'数据保留'}]}]}],
            independent:[{kind:'demo',id:'3',tasks:[{overdue:true}]}]}
          homeView()
        }""")
        self.assertEqual(p.inner_text(".lateCount"), "1 overdue")
        self.assertEqual(p.inner_text(".todayCount"), "1 due today")
        p.click(".dailyHeading button")
        rows = p.locator(".dailyRow")
        self.assertEqual(rows.nth(1).get_attribute("data-group"), "today")
        p.click("#workTab-today")
        self.assertEqual(rows.count(), 1)
        self.assertIn("backups", p.inner_text(".workAdvice"))
        p.select_option("#workClient", "a")
        self.assertEqual(rows.count(), 2)
        p.click("#workTab-other")
        p.click("#lang button[aria-pressed=false]")
        self.assertEqual(p.input_value("#workClient"), "a")
        self.assertIn("复测", p.inner_text(".workAdvice"))
        p.set_viewport_size(dict(width=320, height=660))
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        p.click(".dailyHeading button")
        p.click(".dailyHeading button")
        self.assertEqual(rows.count(), 4)
        self.assertFalse(self.errors)

    def test_workspace_retry_after_load_failure(self):
        p = self.page
        p.route("**/projects", lambda route: route.fulfill(status=503, json={}), times=1)
        p.reload()
        p.wait_for_selector(".workError")
        p.click("#lang button[aria-pressed=false]")
        self.assertIn("读取", p.inner_text(".workError"))
        p.click("#dailyWork button")
        p.wait_for_selector(".workError", state="detached")
        self.assertTrue(p.is_hidden("#dailyWork"))
        self.assertFalse(self.errors)

    def test_workspace_recent_reports_and_site_guidance(self):
        p = self.page
        p.wait_for_load_state("networkidle")
        p.evaluate("""() => {
          const visits=[{started:'2026-01-01',id:'1'}]
          projectData={sites:[{name:'Portal',visits},{name:'Shop',visits:[{started:'2026-02-01',id:'2'}]}]}
          homeView()
        }""")
        self.assertIn("Shop", p.inner_text(".dailyRow"))
        p.click(".dailyHeading button")
        self.assertEqual(p.locator(".dailyRow").count(), 2)
        self.assertEqual(p.locator(".workAdvice,.workFilters").count(), 0)
        self.assertIn("scope", p.evaluate("projectAdvice({grant:{state:'expired'},status:'failed',visits:[]})"))
        self.assertIn("first visit", p.evaluate("projectAdvice({gap:true,visits:[]})"))
        self.assertIn("missing", p.evaluate("projectAdvice({gap:true,alerts:1,visits:[{}]})"))
        self.assertIn("policy wording", p.evaluate("projectAdvice({alerts:1,visits:[{}]})"))
        self.assertFalse(self.errors)

    def test_client_overview_separates_failed_unvisited_and_partial(self):
        p = self.page
        p.wait_for_load_state("networkidle")
        p.evaluate("""() => {
          const sites=[
            {name:'Store',url:'a',points:[{alerts:2,gap:false}]},
            {name:'Partial',url:'b',points:[{alerts:1,gap:true}]},
            {name:'Failed',url:'c',status:'failed',points:[{alerts:10,gap:false}]},
            {name:'New',url:'d',points:[]}
          ].map(s=>({...s,grant:'active'}))
          projectData.sites=sites.map(s=>({...s,grant:{client:'a',state:'active'}}))
          const box=add(document.body,'div')
          box.id='overviewFixture'
          clientOverview(box,{sites,tracked:2,resolved:1,tasks:[
            {name:'Earlier review',topic:'Cookie',due:'2000-01-01',overdue:true}],
            topics:[{name:'Store',topic:'cookies',counts:{pending:1,missing:2,more:1}}]}, {id:'a'})
        }""")
        self.assertEqual(p.locator("#overviewFixture .deskMetrics strong").all_text_contents(),
                         ["3 / 4", "3", "1 / 2", "1 / 2"])
        self.assertIn("4 materials", p.inner_text("#overviewFixture .deskMetrics"))
        rows = p.locator("#overviewFixture .clientIssues button")
        self.assertIn("Overdue", rows.first.inner_text())
        self.assertIn("failed", rows.nth(1).inner_text())
        self.assertFalse(rows.last.is_visible())
        p.click("#overviewFixture summary")
        self.assertIn("First review pending", rows.last.inner_text())
        self.assertFalse(self.errors)

    def test_client_directory_priority_and_return(self):
        p = self.page
        p.wait_for_load_state("networkidle")
        def account(i, name, tasks):
            return dict(id=str(i), name=name, notes="Private notes", contact="Private contact",
                        archive=[dict(id="v"+str(i), name=name, started="2026-01-01", url="https://example.org/",
                                      tracked=len(tasks), linked=0, overdue=len(tasks), tasks=tasks)] if tasks else [])
        clients = [account(0, "North", [{"overdue":True,"due":"2000-01-01"}]*3),
                   account(1, "West", [{"overdue":True,"due":"2001-01-01"}])]
        clients.extend(account(i, "Practice "+str(i), []) for i in range(2,12))
        p.route("**/projects", lambda r: r.fulfill(json=dict(clients=clients, sites=[], choices=[], reminders=[])))
        states = {c["id"]:"empty" for c in clients}
        states.update({"0":"pending","1":"confirmed","2":"changed"})
        p.route("**/projects/clients/delivery-status", lambda r: r.fulfill(json=states))
        p.click("#tryProject")
        p.wait_for_selector(".clientLine")
        rows = p.locator(".clientLine")
        self.assertEqual(rows.count(), 8)
        self.assertIn("North", rows.first.inner_text())
        self.assertIn("3 overdue", rows.first.inner_text())
        self.assertEqual(p.inner_text(".clientFilters [data-filter=late] strong"), "2")
        self.assertNotIn("Private", p.inner_text(".clientBoard"))
        p.click(".clientRows button:last-child")
        self.assertEqual(rows.count(), 12)
        p.click(".clientFilters [data-filter=changed]")
        self.assertEqual(rows.count(), 1)
        p.click(".clientFilters [data-filter=pending]")
        p.fill(".clientSearch input", "noR")
        rows.first.click()
        p.wait_for_selector(".clientListBack")
        self.assertEqual(p.inner_text("#projectTitle"), "North")
        p.click(".clientListBack")
        p.wait_for_selector(".clientLine")
        self.assertEqual(rows.count(), 1)
        self.assertEqual(p.input_value(".clientSearch input"), "noR")
        p.click("#lang button[aria-pressed=false]")
        p.wait_for_selector(".clientLine")
        self.assertIn("交付待确认", rows.first.inner_text())
        p.fill(".clientSearch input", "not found")
        p.click(".clientRows button")
        self.assertEqual(rows.count(), 8)
        p.set_viewport_size(dict(width=320,height=700))
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        self.assertFalse(self.errors)

    def test_client_directory_does_not_assume_delivery_on_error(self):
        p = self.page
        p.wait_for_load_state("networkidle")
        p.route("**/projects", lambda r: r.fulfill(json=dict(
            clients=[dict(id="a", name="Example", archive=[])], sites=[], choices=[], reminders=[])))
        p.route("**/projects/clients/delivery-status", lambda r: r.fulfill(json={"a":"pending"}))
        p.route("**/projects/clients/delivery-status", lambda r: r.fulfill(status=503, json={}), times=1)
        p.click("#tryProject")
        p.wait_for_selector(".clientLine[data-status=unknown]")
        self.assertEqual(p.inner_text(".clientFilters [data-filter=pending] strong"), "—")
        p.click(".clientBoard > button")
        p.wait_for_selector(".clientLine[data-status=pending]")
        self.assertEqual(p.inner_text(".clientFilters [data-filter=pending] strong"), "1")
        self.assertFalse(self.errors)

    def seed_remediation(self):
        c = self.api
        c.headers.update({"X-History":"1"})
        scan = self.enterContext(patch.object(projects, "scan", AsyncMock()))
        self.enterContext(patch("auditor.app.finish", lambda d, regions: d))
        paths = []
        for i, (client, site, owner, due, state) in enumerate([
            ("Harbour Capital", "Client portal", "Alex", "2000-01-01", "active"),
            ("Pine Retail", "Online store", "", None, "pending"),
            ("Cloud Studio", "Careers", "Sam", "2000-01-01", "resolved")]):
            key = c.post("/projects/clients", json=dict(name=client)).json()["id"]
            project = c.post("/projects", json=dict(client=key, name=site, url=f"https://example.org/{i}")).json()["id"]
            root = "/projects/"+project
            c.put(root+"/grant", json=dict(client=key, reference="local", start="2000-01-01", end="2099-01-01"))
            scan.return_value = sample("", "2026-01-01")
            first = c.post(root+"/run").json()["id"]
            path = "/history/"+first+"/tasks/coverage"
            paths.append(path)
            self.assertEqual(c.put(path, json=dict(owner=owner, state=state, due_date=due,
                note="Internal notes only", revision=0)).status_code, 200)
        self.page.click("#tryProject")
        self.page.wait_for_selector(".clientLine")
        self.page.click("#clientDesk .remediationOpen")
        self.page.wait_for_selector(".centerTask")
        return scan, paths

    def test_remediation_center_filters_retest_and_close(self):
        p = self.page
        scan, paths = self.seed_remediation()
        rows = p.locator(".centerTask")
        self.assertEqual(rows.count(), 2)
        self.assertNotIn("Internal notes only", p.inner_text("#remediationCenter"))
        p.select_option("#center-owner", "none")
        self.assertIn("Pine Retail", rows.first.inner_text())
        p.select_option("#center-owner", ":Alex")
        p.select_option("#center-state", "active")
        p.select_option("#center-due", "range")
        p.fill("#center-from", "2000-01-01")
        p.fill("#center-to", "2000-01-01")
        p.select_option("#center-linked", "no")
        self.assertEqual(rows.count(), 1)
        p.select_option("#center-due", "late")
        rows.first.click()
        p.wait_for_selector(".centerRun")
        self.assertIn("official policy", p.inner_text(".centerContext"))
        p.fill("#remediationCenter textarea", "Updated internally")
        p.once("dialog", lambda d: d.dismiss())
        p.keyboard.press("Escape")
        self.assertEqual(p.input_value("#remediationCenter textarea"), "Updated internally")
        self.assertEqual(scan.await_count, 3)
        scan.return_value = sample("Updated policy", "2026-02-01")
        p.once("dialog", lambda d: d.accept())
        p.click(".centerRun")
        p.wait_for_selector("#remediationCenter .retestProof strong")
        self.assertEqual(p.input_value("#center-status"), "active")
        p.select_option("#center-status", "resolved")
        p.click(".centerSave")
        p.wait_for_selector(".centerNotice:has-text('Saved')")
        self.assertEqual(rows.count(), 0)
        p.click(".centerTools button")
        p.select_option("#center-linked", "yes")
        p.select_option("#center-state", "resolved")
        self.assertEqual(rows.count(), 1)
        self.assertIn("Harbour Capital", rows.first.inner_text())
        self.assertNotIn("Overdue", rows.first.inner_text())
        saved = self.api.get(paths[0].rsplit("/", 1)[0]).json()["records"]["coverage"]
        self.assertEqual(saved["note"], "Updated internally")
        self.assertTrue(saved["retest"])
        self.assertEqual(scan.await_count, 4)
        p.click(".centerHead button")
        p.wait_for_selector(".clientFilters [data-filter=late] strong:has-text('0')")
        self.assertFalse(self.errors)

    def test_remediation_center_conflict_and_mobile(self):
        p = self.page
        p.click("#lang button[aria-pressed=false]")
        scan, paths = self.seed_remediation()
        p.set_viewport_size(dict(width=320,height=680))
        p.select_option("#center-client", label="Harbour Capital")
        self.assertEqual(p.locator(".centerTask").count(), 1)
        self.assertTrue(p.evaluate("document.querySelector('.centerBody').scrollWidth<=document.querySelector('.centerBody').clientWidth"))
        p.click(".centerTask")
        p.fill("#remediationCenter textarea", "keep this draft")
        self.api.put(paths[0], json=dict(revision=1, state="active", note="newer edit"))
        p.click(".centerSave")
        p.wait_for_selector(".centerNotice:has-text('其他页面')")
        self.assertEqual(p.input_value("#remediationCenter textarea"), "keep this draft")
        self.assertTrue(p.is_disabled(".centerSave"))
        self.assertTrue(p.evaluate("document.querySelector('.centerBody').scrollWidth<=document.querySelector('.centerBody').clientWidth"))
        self.assertEqual(scan.await_count, 3)
        self.assertFalse(self.errors)

    def test_remediation_reassignment_and_inactive_grant(self):
        p = self.page
        scan, paths = self.seed_remediation()
        p.select_option("#center-owner", "none")
        p.click(".centerTask")
        p.fill(".taskControls input[type=text], .taskControls input:not([type])", "Data team")
        p.fill("#remediationCenter input[type=date]", "2027-04-10")
        p.select_option("#center-status", "active")
        p.click(".centerSave")
        p.wait_for_selector(".centerNotice:has-text('Saved')")
        self.assertEqual(p.locator(".centerTask").count(), 0)
        p.select_option("#center-owner", label="Data team")
        self.assertIn("2027-04-10", p.inner_text(".centerTask"))
        site = next(s for s in self.api.get("/projects").json()["sites"] if s["name"]=="Online store")
        response = self.api.put("/projects/"+site["id"]+"/grant", json=dict(client=site["grant"]["client"],
            reference="local", start="2000-01-01", end="2099-01-01", enabled=False))
        self.assertEqual(response.status_code, 200)
        p.click(".centerTask")
        p.once("dialog", lambda d: d.accept())
        p.click(".centerRun")
        p.wait_for_selector(".centerNotice:has-text('authorization')")
        self.assertEqual(scan.await_count, 3)
        self.assertFalse(self.errors)

    def test_action_evidence_links_use_structured_ids(self):
        p = self.page
        for language in ("en","zh"):
            if language == "zh":
                p.click("#lang button[aria-pressed=false]")
            evidence = p.evaluate("""() => {
              const data={policy:{text:'Notice'},cookies:[{name:'R99'}],
                third_party_attempts:[{role:'asset',count:1,type:'script'},
                  {role:'events',count:1,type:'fetch',blocked_by_guard:true}],
                comparison:{rows:[{topic:'访问分析',observed:'plausible.io',requests:[0,1],
                    endpoint_role:'events',event_requests:[1],match_confidence:'limited',status:'有相关表述',
                    citations:[{line:4,quote:'We never use analytics.',exception:{line:3,quote:'For guests:'}}]},
                  {topic:'Cookie',cookies:[0],status:'所分析文本未匹配',citations:[]}]}}
              const plan=reportPlan(data,n=>'L'+n)
              const root=document.createElement('div')
              followUpSheet(root,plan,data)
              return {refs:[...root.querySelectorAll('tbody td:last-child')].map(n=>n.textContent),
                observation:clientObservation({pages:[{report:data}]},{key:'page:0:row:0'},data.comparison.rows[0]),
                task:plan.find(x=>x.key==='row:0')}
            }""")
            self.assertIn("R2 · R1 · L4 · L3", evidence["refs"])
            self.assertIn("C1", evidence["refs"])
            self.assertIn("R2",evidence["observation"])
            self.assertIn("blocked by the audit tool" if language=="en" else "审计工具已拦截",evidence["observation"])
            self.assertNotIn("Limited match" if language=="en" else "匹配依据有限",evidence["observation"])
            self.assertNotIn("R99", str(evidence["refs"]))
            self.assertIn("Blocked by this audit" if language=="en" else "本次审计已阻止发送", evidence["task"]["ref"])
            self.assertIn("L3  For guests:", evidence["task"]["quotes"])
            self.assertIn("Limited match" if language=="en" else "匹配依据有限", evidence["task"]["ref"])
        self.assertFalse(self.errors)

    def test_assessment_boundaries(self):
        p = self.page
        levels = p.evaluate("""() => {
          const event={host:'stats.example.org',count:1,role:'events'}
          const named={line:2,scope:'named',wording:'mention',denial:false}
          const denial={...named,wording:'denial',denial:true}
          const row={topic:'访问分析',provider:'Example',observed:event.host,requests:[0],
            status:'有相关表述',coverage:'extracted',event_requests:[0],citations:[named]}
          const grade=(change={},evt={},policy={})=>assessment({...row,...change},
            {third_party_attempts:[{...event,...evt}],policy,cookies:[{name:'test'}]}).level
          const conflict={citations:[denial]}
          return [grade(), grade(conflict), grade(conflict,{blocked_by_guard:true}),
            grade(conflict,{role:'init'}),grade(conflict,{role:'asset'}),grade(conflict,{host:'other'}),
            grade({...conflict,match_type:'domain'}),grade({...conflict,coverage:'partial'}),
            grade({citations:[{...denial,scope:'category'}]}),grade({citations:[]}),
            grade({citations:[named,denial]}),grade({citations:[{...denial,exception:{line:3}}]}),
            grade({citations:[{...named,wording:'conditional'}]}),grade({...conflict,topic:'数据保留'}),
            grade(conflict,{}, {selection:'manual'}),grade({...conflict,event_requests:[7]}),
            grade({cookies:[0],topic:'Cookie',citations:[named]})]
        }""")
        self.assertEqual(levels, ['fact', 'investigate'] + ['gap'] * 15)
        from tests.test_evidence50 import result
        from auditor.services import VERSION
        event = dict(host='www.google-analytics.com', type='fetch', count=1, role='events')
        cases = [
            ('We use Google Analytics.', event, 'fact'),
            ('We never use Google Analytics.', event, 'investigate'),
            ('We never use Google Analytics.', dict(event, blocked_by_guard=True), 'gap'),
            ('We never use analytics.', event, 'gap'),
            ('We never use Google Analytics. However, exceptions apply.', event, 'gap'),
            ('We use Google Analytics only with consent.', event, 'gap'),
            ('We never use Google Analytics.', dict(event, role='init'), 'gap'),
            ('We never use Google Analytics.', dict(event, role='asset', type='script'), 'gap'),
        ]
        for text, request, expected in cases:
            with self.subTest(text=text, request=request):
                report = result(text, [request], VERSION)
                grades = p.evaluate("""d=>{
                  const row=d.comparison.rows[0]
                  const task=reportPlan(d,n=>'L'+n).find(t=>t.key==='row:0')
                  return [assessment(row,d).level,task.assessment.level]
                }""", report)
                self.assertEqual(grades, [expected, expected])
        groups = p.evaluate("""() => {
          const r=consentExample().reject
          r.revisit={error:'unavailable'}
          return Object.fromEntries(followEvidence(r).brief.findings.map(f=>[f.stage,f.levels]))
        }""")
        self.assertEqual(groups['R'], ['fact'])
        self.assertEqual(groups['D'], ['fact','investigate','gap'])
        self.assertEqual(groups['P'], ['fact','investigate'])
        self.assertEqual(groups['V'], ['gap'])
        grades = p.evaluate("""() => {
          const r=consentExample().reject
          const link=r.notice_review.links[0]
          function label(wording,id){
            link.evidence=[id]
            link.lines[0].wording=wording
            const box=document.createElement('div')
            showBrief(box,followEvidence(r))
            return [...box.querySelectorAll('p')].find(x=>x.textContent.includes('Example Analytics'))
              .querySelector('.evidenceMark').textContent
          }
          const labels=[label('denial','D1'),label('denial','R1'),label('conditional','D1'),label('mention','D1')]
          r.notice_review.manual_source=true
          labels.push(label('denial','D1'))
          delete r.notice_review.manual_source
          labels.push(label('denial','D1'))
          return labels
        }""")
        self.assertEqual([x.split(' ·')[0] for x in grades],
                         ['Worth investigating','Insufficient evidence','Insufficient evidence','Observed fact',
                          'Insufficient evidence','Insufficient evidence'])
        self.assertFalse(self.errors)

    def test_rejection_evidence_windows(self):
        page = self.page
        def cmp_text():
            return page.evaluate("""() => {
              const r=consentExample().reject
              r.after.cmp_signals=[{provider:'OneTrust',enabled:0,total:2},
                {provider:'Usercentrics',reason:'timeout'},{provider:'Didomi',enabled:1,total:3}]
              r.after.signal=r.choice_signal='review'
              r.technical_checks=[{phase:'after',code:'scope',evidence:['L','D']}]
              const box=document.createElement('div')
              showFollow(box,followEvidence(r))
              return box.textContent+choiceSignal(r)
            }""")
        self.assertIn("OneTrust · 0/2 groups on", cmp_text())
        self.assertIn("Usercentrics · response timed out", cmp_text())
        page.click("#advancedTitle")
        page.click("#consentTitle")
        page.evaluate("""() => {
          const original=consentExample
          consentExample=()=>{
            const runs=original()
            runs.reject.revisit.cmp_signals=[{provider:'OneTrust',enabled:0,total:2}]
            runs.reject.technical_checks.push({phase:'revisit',code:'scope',evidence:['P','V']})
            return runs
          }
        }""")
        page.click("#sampleChoice")
        paper = page.locator(".consentPaper")
        for label in ("Observed fact", "Worth investigating", "Insufficient evidence"):
            self.assertIn(label, paper.inner_text())
        self.assertIn("What to check first", paper.inner_text())
        self.assertIn("line 8 named", paper.inner_text())
        self.assertIn("First observed DK1", paper.inner_text())
        self.assertTrue(page.evaluate("""() => {
          const r=consentExample().reject
          delete r.notice_review
          delete r.other
          const cookie=r.delayed.cookies[0]
          r.before.cookies.push(cookie)
          r.after.cookies.push(cookie)
          const follow=followEvidence(r)
          const root=document.createElement('div')
          showFollow(root,follow)
          return follow.brief.findings[0].code==='unexpected' &&
            follow.brief.findings.some(f=>f.existing.includes('LK2')) &&
            follow.brief.findings.every(f=>!f.fresh.length) &&
            follow.brief.findings.some(f=>f.blocked.includes('R1')&&!f.open.length) &&
            root.textContent.includes('No matching notice linked')
        }"""))
        self.assertIn("1 s after confirmation", paper.inner_text())
        self.assertIn("Technical review checklist", paper.inner_text())
        self.assertIn("D1 · metrics.example.net", paper.inner_text())
        self.assertIn("D / P", paper.inner_text())
        self.assertIn("Statistics on", paper.inner_text())
        self.assertTrue(page.evaluate("""() => {
          const runs=consentExample()
          runs.reject.other={error:'unavailable',path:'/missing'}
          runs.reject.technical_checks=[{phase:'other',code:'incomplete',evidence:['P']}]
          const root=document.createElement('div')
          showFollow(root,followEvidence(runs.reject))
          return root.textContent.includes('Incomplete') && root.textContent.includes('Observation incomplete')
        }"""))
        self.assertIn("/about", paper.inner_text())
        self.assertIn("blocked by audit 1", paper.inner_text())
        self.assertIn("R1 · metrics.example.net", paper.inner_text())
        data = page.evaluate("""() => {
          const runs=consentExample()
          runs.reject.choice_signal='unknown'
          runs.reject.after.cookiebot=null
          const sample=runs.reject.after
          const req={host:'shared.example.net',type:'fetch',role:'events',count:1}
          sample.attempts.push(req,{...req,blocked_by_guard:true},{...req,role:'init'})
          sample.total+=3
          return consentSummary(runs)
        }""")
        self.assertEqual(data["rejection"]["reload"], dict(events=2, blocked=1, init=2, scripts=1))
        self.assertEqual(data["rejection"]["confirmed"]["events"], 1)
        checks = {x["code"]: x["evidence"] for x in data["checks"]}
        self.assertEqual(checks["reject_confirmed_events"], ["R1"])
        self.assertNotEqual(checks["reject_blocked"], checks["reject_events"])
        self.assertEqual(len(checks["reject_setup"]), 2)
        self.assertTrue(page.evaluate("""runs=>{
          runs.reject.catalog='older'
          return consentSummary(runs)===null
        }""", data["runs"]))
        page.evaluate("window.print=()=>{}")
        page.get_by_text("Print / Save PDF", exact=True).click()
        pdf = PdfReader(io.BytesIO(page.pdf(prefer_css_page_size=True)))
        text = " ".join(sheet.extract_text() for sheet in pdf.pages)
        self.assertIn("metrics.example.net", text)
        self.assertIn("After manual rejection", text)
        self.assertIn("Technical review checklist", text)
        self.assertIn("Policy cross-check", text)
        self.assertIn("DK1", text)
        self.assertIn("OneTrust", text)
        self.assertIn("D1", text)
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
        page.click("#lang button[aria-pressed=false]")
        self.assertIn("Didomi · 用途已开启 1/3", cmp_text())
        self.assertIn("平台或可核查范围有变化", cmp_text())
        for label in ("已确认事实", "值得调查", "证据不足"):
            self.assertIn(label, paper.inner_text())
        self.assertIn("优先核查", paper.inner_text())
        self.assertIn("第 8 行 点名服务", paper.inner_text())
        self.assertIn("手动拒绝后", paper.inner_text())
        self.assertIn("审计已阻止 1 次", paper.inner_text())
        self.assertFalse(self.errors)

    def test_review_conclusions_in_client_pdf(self):
        p = self.page
        p.on('dialog', lambda dialog: dialog.accept())
        p.click('#demo')
        p.wait_for_selector('button.reviewCount', timeout=35000)
        p.click('button.reviewCount')
        p.locator('#taskList .taskBar button').first.click()
        p.wait_for_selector('.reviewEditor select')
        editors = p.locator('#taskList .reviewEditor')
        self.assertGreaterEqual(editors.count(), 4)
        for i, value in enumerate(['false_positive', 'explained', 'confirmed', 'needs_evidence']):
            editor = editors.nth(i)
            editor.locator('select').select_option(value)
            if not i:
                editor.locator('summary').click()
                editor.locator('textarea').fill('Confidential-941')
                editor.locator('input').fill('Internal-742')
                p.click('#clientPrint')
                self.assertFalse(p.is_visible('#deliveryReview'))
            editor.locator('.saveReview').click()
            editor.locator('small').filter(has_text='Saved ·').wait_for()
        p.locator('#decision .humanVerdict').first.filter(has_text='More evidence needed').wait_for()
        self.assertIn('3 open tasks', p.inner_text('.reviewCount'))
        self.assertEqual(p.get_attribute('.nextHint strong','data-finding'),'A03')
        p.click('#view-plan')
        self.assertIn('A03',p.locator('.priorityTask strong').first.inner_text())
        p.click('#view-focus')
        self.assertGreater(p.locator('[data-review-key]').filter(has_text='Human review').count(),0)
        self.assertIn('Confidential-941',editors.first.locator('details').inner_text())
        controls = p.locator('#taskList .taskControls').first
        controls.locator('select').first.select_option('active')
        controls.locator('button').first.click()
        controls.locator('small').filter(has_text='Saved ·').wait_for()
        p.click('#clientPrint')
        p.fill('#reviewerName','Review team')
        paper = p.locator('.draftPaper')
        for label in ['False positive','Reasonable explanation','Confirmed issue','More evidence needed']:
            self.assertIn(label, paper.inner_text())
        self.assertNotIn('Confidential-941',paper.inner_text())
        self.assertNotIn('Internal-742',paper.inner_text())
        self.assertEqual(paper.locator('.deliveryTask').count(),0)
        self.assertNotIn('A01',paper.locator('.followUp').inner_text())
        self.assertNotIn('A02',paper.locator('.followUp').inner_text())
        self.assertIn('A03',paper.locator('.followUp').inner_text())
        self.assertIn('A03',paper.locator('.followUp tbody th').first.inner_text())
        self.assertIn('Confirmed issue',paper.locator('.firstTask').first.inner_text())
        self.assertNotIn('issue(s)',paper.inner_text())
        self.assertNotIn('Limited match',paper.inner_text())
        self.assertEqual(paper.locator('.caseItem').filter(has_text='No corrective action recommended').count(),2)
        p.check('#approveDelivery')
        with p.expect_download(timeout=35000) as download:
            p.click('#downloadDelivery')
        text = ' '.join(sheet.extract_text() for sheet in PdfReader(download.value.path()).pages)
        self.assertIn('False positive',text)
        self.assertIn('Confirmed issue',text)
        self.assertNotIn('Confidential-941',text)
        self.assertNotIn('Internal-742',text)
        p.click('#clientPrint')
        p.fill('#reviewerName','Review team')
        p.check('#approveDelivery')
        changed = p.evaluate("""async () => {
          const key=document.querySelector('#taskList .caseItem').dataset.task
          return (await archiveRequest('/'+storedId+'/reviews/'+key,{method:'PUT',
            headers:{'Content-Type':'application/json'},body:JSON.stringify({revision:1,outcome:'confirmed'})})).ok
        }""")
        self.assertTrue(changed)
        p.click('#downloadDelivery')
        p.locator('.deliveryControls small').filter(has_text='Records changed').wait_for()
        p.keyboard.press('Escape')
        p.click('#lang button[aria-pressed=false]')
        p.click('#clientPrint')
        p.wait_for_selector('.draftPaper')
        self.assertIn('已确认问题 2', paper.inner_text())
        self.assertNotIn('误报 1', paper.inner_text())
        self.assertFalse(p.is_checked('#approveDelivery'))
        self.assertFalse(self.errors)

    def test_one_finding_desk(self):
        p = self.page
        p.on("dialog", lambda dialog: dialog.accept())
        p.click("#demo")
        p.wait_for_selector("#brief-focus li > button", timeout=35000)
        p.locator("#brief-focus li > button").first.click()
        p.locator("#taskList .taskBar button").first.click()
        p.wait_for_selector("#taskList.oneFinding .deskCurrent")
        item = p.locator("#taskList .deskCurrent")
        first = item.get_attribute("data-task")
        self.assertIn("metrics.example.org", item.inner_text())
        self.assertEqual(p.locator("#taskList .caseItem:visible").count(), 1)
        self.assertFalse(item.locator(".saveReview").is_visible())
        item.locator(".taskControls textarea").fill("Temporary")
        item.locator(".taskControls textarea").fill("")
        self.assertEqual(p.inner_text(".deskNext"), "Next finding")
        item.locator(".reviewEditor select").select_option("confirmed")
        item.locator(".taskControls select").first.select_option("active")
        item.locator(".taskControls textarea").fill("Private-plan-390")
        self.assertEqual(p.inner_text(".deskNext"), "Save & continue")
        p.route("**/findings/*", lambda r: r.fulfill(status=409), times=1)
        p.click(".deskNext")
        p.locator(".deskFoot small").filter(has_text="Records changed").wait_for()
        self.assertEqual(item.locator(".taskControls textarea").input_value(), "Private-plan-390")
        with p.expect_response(lambda r: "/findings/" in r.url) as saved:
            p.click(".deskNext")
        self.assertEqual(saved.value.json()["review"]["outcome"], "confirmed")
        self.assertEqual(saved.value.json()["remediation"]["state"], "active")
        p.wait_for_function("key=>document.querySelector('.deskCurrent').dataset.task!==key", arg=first)
        self.assertIn("1 of 5 reviewed", p.inner_text(".deskHead"))
        p.set_viewport_size({"width":375,"height":735})
        second = item.get_attribute("data-task")
        item.locator(".reviewEditor select").select_option("false_positive")
        p.select_option(".deskHead select",first)
        self.assertEqual(item.locator(".taskControls select").first.input_value(), "active")
        self.assertEqual(item.locator(".reviewEditor select").input_value(), "confirmed")
        p.click(".deskPDF")
        self.assertFalse(p.is_visible("#deliveryReview"))
        self.assertEqual(item.get_attribute("data-task"), second)
        p.click("#lang button[aria-pressed=false]")
        p.wait_for_selector(".deskCurrent")
        self.assertEqual(item.locator(".reviewEditor select").input_value(), "false_positive")
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        p.click(".deskPDF")
        p.wait_for_selector(".draftPaper")
        self.assertIn("已确认问题 1",p.inner_text(".draftPaper"))
        self.assertIn("误报 1",p.inner_text(".draftPaper"))
        self.assertNotIn("Private-plan-390",p.inner_text(".draftPaper"))
        self.assertFalse(p.is_checked("#approveDelivery"))
        p.keyboard.press("Escape")
        p.click(".deskBack")
        self.assertEqual(p.locator("#taskList .caseItem:visible").count(),5)
        p.click(".startDesk")
        p.wait_for_selector(".deskCurrent")
        p.click("button.reviewCount")
        self.assertFalse(p.is_visible(".deskHead"))
        self.assertEqual(p.locator("#taskList .caseItem:visible").count(),5)
        self.assertFalse(self.errors)

    def test_focus_order_and_deadlines(self):
        p = self.page
        result = p.evaluate("""() => {
          const tasks=[1,2,2,2,2,3,1,1,1].map((rank,i)=>({key:'item'+i,rank}))
          const records={item2:{due:'2025-02-01'},item3:{due:'2025-02-02'},
            item6:{state:'resolved'},item7:{due:'2024-01-01'}}
          const reviews={item5:{outcome:'confirmed'},item4:{outcome:'needs_evidence'},
            item7:{outcome:'explained'},item8:{outcome:'false_positive'}}
          const order=workOrder({},tasks,records,reviews,new Date(2025,1,2,0,10))
          return order.filter(({x})=>stillOpen(x,{tasks:records,reviews})).map(r=>[r.i,r.overdue])
        }""")
        self.assertEqual(result, [[5,False],[0,False],[2,True],[4,False],[1,False],[3,False]])
        p.on("dialog", lambda dialog: dialog.accept())
        p.click("#demo")
        p.wait_for_selector('.nextHint strong[data-finding="A02"]', timeout=35000)
        self.assertIn("supplier", p.inner_text(".nextHint"))
        p.click("button.reviewCount")
        p.locator("#taskList .taskBar button").first.click()
        p.wait_for_selector(".taskControls")
        target = p.locator("#taskList .caseItem").nth(3)
        target.locator("input[type=date]").fill("2000-01-01")
        target.locator(".taskControls textarea").fill("Hidden-note-731")
        target.locator(".taskControls button").first.click()
        p.wait_for_selector('.nextHint strong[data-finding="A04"]')
        self.assertIn("Overdue", p.inner_text(".nextHint"))
        self.assertNotIn("Hidden-note-731", p.inner_text("#decision"))
        self.assertIn("A04",p.locator("#brief-focus .decisionID").first.inner_text())
        p.click("#view-plan")
        self.assertIn("A04",p.locator(".priorityTask strong").first.inner_text())
        p.click("#workNext")
        p.wait_for_selector(".deskCurrent")
        self.assertEqual(p.input_value(".deskCurrent .taskControls textarea"), "Hidden-note-731")
        p.select_option(".deskCurrent .reviewEditor select", "false_positive")
        p.click(".deskNext")
        p.wait_for_selector('.nextHint strong[data-finding="A02"]')
        self.assertNotIn("Overdue",p.inner_text(".nextHint"))
        p.click(".deskBack")
        p.click(".startDesk")
        seen = set()
        for _ in range(4):
            seen.add(p.locator(".deskCurrent").get_attribute("data-task"))
            p.click(".deskNext")
        self.assertEqual(len(seen),4)
        p.set_viewport_size({"width":375,"height":812})
        p.click("#lang button[aria-pressed=false]")
        p.wait_for_selector('.nextHint strong[data-finding="A02"]')
        self.assertIn("优先处理",p.inner_text(".nextHint"))
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        self.assertFalse(self.errors)

    def test_scenario_report(self):
        p = self.page
        p.on("dialog",lambda dialog:dialog.accept())
        p.click("#demo")
        p.wait_for_selector("#brief-focus li",timeout=35000)
        p.click("#clientPrint")
        p.fill("#reviewerName","Test reviewer")
        paper = p.locator(".draftPaper")
        self.assertEqual(p.input_value("#reportScenario"),"")
        self.assertNotIn("order references",paper.inner_text())
        p.check("#approveDelivery")
        p.select_option("#reportScenario","checkout")
        self.assertFalse(p.is_checked("#approveDelivery"))
        self.assertTrue(p.is_disabled("#downloadDelivery"))
        self.assertIn("Reviewer-selected",paper.inner_text())
        self.assertIn("cart or payment",paper.locator(".firstEvidence").inner_text())
        self.assertIn("order references",paper.locator(".appendix").inner_text())
        self.assertIn("R3, L3",paper.locator(".appendix").inner_text())
        p.select_option("#reportScenario","booking")
        self.assertIn("appointment times",paper.inner_text())
        self.assertNotIn("order references",paper.inner_text())
        p.click("#briefFormat")
        self.assertIn("booking references",paper.inner_text())
        self.assertNotIn("metrics.example.org",paper.inner_text())
        self.assertNotIn("180 days",paper.inner_text())
        p.keyboard.press("Escape")
        p.click("#lang button[aria-pressed=false]")
        p.set_viewport_size({"width":375,"height":812})
        p.click("#clientPrint")
        p.fill("#reviewerName","复核团队")
        self.assertEqual(p.input_value("#reportScenario"),"")
        for case,phrase in [("account","账号标识"),("enquiry","留言内容"),("content","浏览记录")]:
            p.select_option("#reportScenario",case)
            self.assertIn(phrase,paper.inner_text())
            self.assertIn("复核人指定",paper.inner_text())
        self.assertTrue(p.locator("#deliveryReview").evaluate("e=>e.scrollWidth<=e.clientWidth"))
        self.assertFalse(self.errors)

    def test_scenario_evidence_limits(self):
        checks = self.page.evaluate("""() => {
          const row={requests:[0],topic:'访问分析'}
          const page={comparison:{coverage:'extracted',rows:[row]},policy:{},third_party_attempts:[]}
          const d={pages:[{report:page}],third_party_attempts:[{role:'events'}]}
          const x={key:'page:0:row:0',evidenceIds:['R1','L5','Secret-777']}
          const group={...followupLibrary().tracking,key:'tracking'}
          function run(role,blocked=false){
            page.third_party_attempts=[{role,blocked_by_guard:blocked}]
            return reportAdvice(d,x,group,reportScenarios().checkout).retest
          }
          const results=[run('asset'),run('init'),run('events',true),run('events')]
          const fix=reportAdvice(d,x,group,reportScenarios().enquiry).fix
          results.push(fix.includes('message text')&&fix.includes('R1'))
          row.coverage='partial'
          results.push(run('events')===group.retest)
          delete row.coverage
          page.comparison.coverage='missing'
          results.push(run('events')===group.retest)
          page.comparison.coverage='extracted'
          page.supplement={verified:false}
          results.push(run('events')===group.retest)
          return results
        }""")
        for line in checks[:2]:
            self.assertIn("Loading files",line)
            self.assertNotIn("order references",line)
        self.assertIn("audit tool blocked",checks[2])
        self.assertIn("R1, L5",checks[3])
        self.assertIn("order references",checks[3])
        self.assertNotIn("Secret-777",str(checks))
        self.assertEqual(checks[4:],[True]*4)

    def test_cookie_and_retention_advice(self):
        p = self.page
        outcomes=p.evaluate("""() => {
          const row={cookies:[0],citations:[],topic:'Cookie'}
          const page={comparison:{coverage:'extracted',rows:[row]},policy:{},cookies:[]}
          const x={key:'row:0',evidenceIds:['C1']}
          const group={...followupLibrary().cookies,key:'cookies'}
          function cookie(hint,external=false,scenario){
            page.cookies=[{purpose_hint:hint,cross_site:external,value:'private-value'}]
            return reportAdvice(page,x,group,scenario)
          }
          const results=['security','preferences','marketing','analytics','unknown'].map(h=>cookie(h).retest)
          results.push(cookie('unknown',true).retest,cookie('security',false,reportScenarios().checkout).fix)
          row.cookies=[0,1]
          page.cookies.push({purpose_hint:'analytics'})
          results.push(reportAdvice(page,x,group).retest===('C1 · '+group.retest))
          page.comparison.rows=[{topic:'数据保留',citations:[{line:4},{line:7}]}]
          results.push(reportAdvice(page,{...x,evidenceIds:['L4','L7']},followupLibrary().retention).retest)
          return results
        }""")
        for text,line in zip(["security team","displayed preference","advertising","analytics",
                              "fresh browser","external domain","preserving the security"],outcomes):
            self.assertIn(text,line)
        self.assertTrue(outcomes[7])
        self.assertIn("L4, L7",outcomes[8])
        self.assertIn("each clause",outcomes[8])
        self.assertNotIn("private-value",str(outcomes))
        self.assertFalse(self.errors)
