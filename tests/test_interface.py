"""Exercise the shipped UI against a temporary loopback server."""
import asyncio
import json
import os
from pathlib import Path
import re
import socket
import threading
import time
import unittest
from urllib.parse import parse_qs, urlsplit
import tempfile
from unittest.mock import patch

import uvicorn
from playwright.sync_api import sync_playwright


class Interface(unittest.TestCase):
    def test_language_and_evidence(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch('auditor.history.DB', Path(tmp)/'test.db'))
        server = uvicorn.Server(uvicorn.Config('auditor.app:app', log_level='error'))
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
            thread.start()
            try:
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(.05)
                self.assertTrue(server.started)
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel='chrome', chromium_sandbox=True)
                    page = browser.new_page(locale='en-US', viewport={'width': 1360, 'height': 1030})
                    audits, errors = [], []
                    page.on('pageerror', lambda exc: errors.append(str(exc)))
                    page.on('request', lambda req: audits.append(req.url) if req.url.endswith('/audit') else None)
                    page.route('**/models', lambda route: route.fulfill(status=503, json={}))
                    page.goto(f'http://127.0.0.1:{sock.getsockname()[1]}')
                    self.assertTrue(page.locator('#welcome').is_hidden())
                    self.assertTrue(page.locator('#start').is_visible())
                    self.assertFalse(page.locator('#assisted').is_visible())
                    self.assertFalse(page.locator('#modelChoice').is_visible())
                    page.click('#helpStart')
                    page.locator('#welcome').wait_for()
                    with page.expect_popup() as opened:
                        page.click('#tryTour')
                    tour = opened.value
                    tour.locator('#steps button').first.wait_for(timeout=5000)
                    self.assertTrue(tour.url.endswith('/demo'))
                    tour.close()
                    page.locator('#tryPdf').click()
                    page.click('#source-pdf')
                    self.assertTrue(page.is_visible('#walkInput[type=file]'))
                    page.click('#dismiss')
                    page.click('#doc')
                    self.assertTrue(page.locator('#upload').is_visible())
                    page.reload()
                    self.assertTrue(page.locator('#welcome').is_hidden())
                    page.locator('#helpStart').click()
                    page.locator('#tryAi').click()
                    self.assertTrue(page.locator('#modelChoice').is_visible())
                    self.assertEqual(audits, [])

                    async def fake_choice(url, job):
                        job["state"] = "ready"
                        await job["event"].wait()
                        sample = dict(host="shop.example.com", total=0, cookies=[], attempts=[],
                                      utc="2026-12-18T01:00:00Z")
                        accept = job["choice"] == "accept"
                        before = {**sample, "cookies": [dict(name="theme", domain="example.com")] if accept else []}
                        after = {**sample, "total": 1, "utc": "2026-12-18T01:00:30Z",
                                 "attempts": [dict(host="stats.example.org", type="image", count=1)],
                                 "cookies": [dict(name="extra" if accept else "_ga", domain="example.com",
                                                  purpose_hint="unknown" if accept else "analytics")]}
                        after["cookiebot"] = dict(preferences=accept, statistics=True, marketing=accept)
                        return dict(choice_signal="consistent" if accept else "review", manual_choice=job["choice"], before=before, after=after,
                                    window_ms_after_dom=2000, blocked_methods={"POST": 1})

                    with patch("auditor.app.consent_run", fake_choice):
                        page.locator('#url').fill('https://shop.example.com/')
                        page.click('#advancedTitle')
                        page.locator('#consentTitle').click()
                        page.locator('#sampleChoice').click()
                        self.assertIn('SIMULATED EXAMPLE', page.locator('.consentPaper').inner_text())
                        self.assertEqual(page.evaluate('consentSummary(consentExample()).differences'), 2)
                        page.locator('#sampleChoice').click()
                        page.locator('#beginChoice').click()
                        page.locator('#rejectChoice').click(timeout=6000)
                        page.locator('#choiceReport h3').wait_for(timeout=6000)
                        self.assertIn('Rejected', page.locator('#choiceReport').inner_text())
                        with page.expect_download() as download_choice:
                            page.locator('#choiceReport button').click()
                        self.assertEqual(json.loads(Path(download_choice.value.path()).read_text())['manual_choice'], 'reject')

                        self.assertEqual(page.locator('.consentPaper').count(), 0)
                        page.locator('#beginChoice').click()
                        page.locator('#acceptChoice').click(timeout=6000)
                        paper = page.locator('.consentPaper')
                        paper.wait_for(timeout=6000)
                        self.assertIn("0 / 1", paper.inner_text())
                        self.assertIn("Cookiebot · check manual label", paper.inner_text())
                        self.assertIn("_ga @ example.com · Analytics", paper.inner_text())
                        with page.expect_download() as combined:
                            page.get_by_text("Combined JSON", exact=True).click()
                        result = json.loads(Path(combined.value.path()).read_text())
                        self.assertFalse(result["demo"])
                        self.assertEqual(result["differences"], 2)
                        self.assertEqual(result["totals"]["cookies"], [0, 1, 1, 1])
                        self.assertEqual({c["code"] for c in result["checks"]},
                                         {"baseline", "blocked", "reject_requests", "reject_cookies", "accept_only",
                                          "preference_conflict", "cookie_purpose"})
                        self.assertTrue(page.evaluate("""runs=>{
                            runs.accept.before.host='other.example.org'
                            return consentSummary(runs)===null
                        }""", result["runs"]))
                        self.assertTrue(page.evaluate("""runs=>{
                            const same=consentSummary({accept:runs.reject,reject:runs.reject})
                            return same.checks.some(x=>x.code==='same')
                        }""", result["runs"]))
                        page.evaluate("window.print=()=>{}")
                        page.get_by_text("Print / Save PDF", exact=True).click()
                        from io import BytesIO
                        from pypdf import PdfReader
                        pdf = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True)))
                        text = " ".join(sheet.extract_text() for sheet in pdf.pages)
                        self.assertIn("stats.example.org", text)
                        self.assertNotIn("Open fresh window", text)
                        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
                        page.locator('#lang button[aria-pressed=false]').click()
                        self.assertIn("核查建议", paper.inner_text())
                        page.locator('#lang button[aria-pressed=false]').click()
                        page.get_by_text('Save Cookie history', exact=True).click()
                        page.get_by_text('Saved in Website projects', exact=True).wait_for(timeout=5000)
                        page.locator('#url').fill("https://other.example.org/")
                        self.assertEqual(paper.count(), 0)
                    page.reload()
                    page.click('#tryProject')
                    page.locator('#savedChoices button').first.click(timeout=5000)
                    page.locator('#choiceHistory .consentPaper').wait_for(timeout=5000)
                    self.assertIn('shop.example.com', page.locator('#choiceHistory').inner_text())
                    from unittest.mock import AsyncMock
                    with patch('auditor.projects.public', AsyncMock(return_value=True)):
                        page.locator('#projectName').fill('Test site')
                        page.locator('#projectUrl').fill('https://shop.example.com/')
                        page.locator('#projectAdd').click()
                        page.locator('.projectCard').wait_for(timeout=5000)
                        page.locator('.projectCard select').select_option('7')
                        page.get_by_text('Next check · ', exact=False).first.wait_for(timeout=5000)
                        page.locator('.projectCard select').select_option('0')
                        page.get_by_text('Next check · ', exact=False).first.wait_for(state='hidden',timeout=5000)
                        from tests.test_history import sample
                        visits = [sample('Old policy'),sample('Updated policy','2026-02-01')]
                        with patch('auditor.projects.scan', AsyncMock(side_effect=visits)), \
                                patch('auditor.app.finish', lambda report, regions: report):
                            button = page.get_by_text('Check now & save', exact=True)
                            button.click()
                            page.get_by_text('Baseline saved.', exact=False).wait_for(timeout=5000)
                            button.click()
                            page.get_by_text('Changed lines 2', exact=False).wait_for(timeout=5000)
                            self.assertEqual(page.locator('.visitBar').count(), 2)
                            self.assertEqual(page.locator('[data-filter=changed] strong').inner_text(), '1')
                            page.locator('#projectSearch').fill('does-not-match')
                            self.assertTrue(page.locator('#noSites').is_visible())
                            page.locator('#projectSearch').fill('')
                            page.locator('#projectFilter').select_option('scheduled')
                            self.assertTrue(page.locator('#noSites').is_visible())
                            page.locator('#projectFilter').select_option('all')
                            page.set_viewport_size({'width':375,'height':812})
                            self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                            page.locator('#lang button[aria-pressed=false]').click()
                            self.assertIn('近期观测',page.locator('.siteTrend').inner_text())
                            page.locator('#lang button[aria-pressed=false]').click()
                            page.set_viewport_size({'width':1360,'height':1030})
                            page.get_by_text('View changes', exact=True).click()
                            page.locator('#difference').get_by_text('Updated policy', exact=False).wait_for(timeout=5000)
                        for entry in page.evaluate("fetch('/history',{headers:{'X-History':'1'}}).then(r=>r.json())"):
                            page.request.delete(page.url+'history/'+entry['id'],headers={'X-History':'1'})

                    page.reload()
                    self.assertEqual(page.locator('#entryPoints button svg[aria-hidden=true], #demo svg[aria-hidden=true]').count(), 4)
                    page.wait_for_function("document.getElementById('connection').textContent.includes('Start Ollama and retry.')")
                    if os.environ.get('AUDITOR_CAPTURE') == '1':
                        page.screenshot(path='docs/start.png')
                    page.click('#helpStart')
                    self.assertIn('No account or AI setup needed', page.locator('#welcomeText').inner_text())
                    page.locator('#tryDemo').click()
                    page.locator('.finding').first.wait_for(timeout=55000)
                    self.assertEqual(page.locator('#jump .levelLink').all_text_contents(),
                                     ['Decision brief', 'Key findings', 'Action plan', 'Technical evidence'])
                    self.assertEqual(page.evaluate('''Array.from(document.querySelectorAll(
                      '#decision,#findings,#evidence,#actionPlan,.executive,#technical,#services,#original'
                    ),x=>x.id||x.className)'''),
                        ['decision','findings','evidence','actionPlan','executive','technical','services','original'])
                    page.click('#jump a[href="#findings"]')
                    page.locator('#jump a[href="#findings"][aria-current=location]').wait_for()
                    finding=page.locator('.finding').first
                    self.assertEqual(page.locator('#decision li:first-child .findingSummary dt').all_text_contents(),
                                     ['What we found','Why check'])
                    self.assertEqual(finding.locator('.findingSummary dd').count(),3)
                    self.assertFalse(finding.locator('.extra').is_visible())
                    self.assertFalse(page.locator('#technicalBody').is_visible())
                    self.assertEqual(page.get_attribute('#toggleTechnical','aria-expanded'),'false')
                    printed = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True)))
                    printed_text = ' '.join(sheet.extract_text() for sheet in printed.pages)
                    self.assertIn('Cross-site request attempts', printed_text)
                    self.assertIn('Next step', printed_text)
                    task_code=finding.locator('.taskJump').inner_text().split()[2]
                    finding.locator('.taskJump').click()
                    self.assertTrue(page.inner_text('.caseItem:focus').startswith(task_code))
                    page.click('#taskList summary')
                    page.click('#jump a[href="#technical"]')
                    page.click('#technical a[href="#requests"]')
                    self.assertEqual(page.evaluate('document.activeElement.id'),'requests')
                    for panel,code in [('requests','R1'),('cookieSnapshot','C1')]:
                        box=page.locator('.finding').filter(has_text=code+' · ').first
                        box.locator('.toggle').click()
                        page.click('#toggleTechnical')
                        self.assertFalse(page.is_visible('#technicalBody'))
                        box.locator('.recordJump').click()
                        self.assertTrue(page.is_visible('#technicalBody'))
                        self.assertTrue(page.inner_text('#'+panel+' .recordMatch:focus').startswith(code))
                        box.locator('.toggle').click()
                    self.assertIn('need review', page.inner_text('#evidence .sectionSummary'))
                    self.assertEqual(page.locator('.termGuide').count(), 5)
                    page.click('[data-guide=overview] summary')
                    self.assertIn('Do not add', page.inner_text('[data-guide=overview]'))
                    page.click('[data-guide=overview] summary')
                    page.click('[data-guide=cookies] summary')
                    self.assertIn('encrypted connection', page.inner_text('[data-guide=cookies]'))
                    self.assertIn('Evidence to request', page.inner_text('.executive .firstTask'))
                    self.assertIn('Data owner', page.evaluate("reviewPrompt({topic:'数据保留'})")[0])
                    self.assertIn('Policy owner', page.evaluate("reviewPrompt({coverage:'missing',cookies:[0]})")[0])
                    self.assertEqual(page.evaluate('''taskRow({pages:[{report:{comparison:{
                        rows:[{observed:'other.example'}]}}}]},'page:0:row:0').observed'''), 'other.example')
                    self.assertIn('Provider clues', page.inner_text('#services .sectionSummary'))
                    self.assertIn('at capture time', page.inner_text('#cookieSnapshot .sectionSummary'))
                    self.assertIn('No policy text', page.evaluate(
                        "comparisonSummary({policy:{text:''}, comparison:{rows:[]}})"))
                    self.assertIn('too little evidence', page.evaluate(
                        "comparisonSummary({policy:{text:'text'}, comparison:{rows:[], coverage:'extracted'}})"))
                    self.assertIn('Category only', page.locator('.basis').all_text_contents()[-1])
                    self.assertIn('Web team', ' '.join(page.locator('.finding .why').all_text_contents()))
                    self.assertEqual(page.locator('#brief article').count(), 4)
                    self.assertEqual(page.locator('#reviewAll').count(), 0)
                    self.assertEqual(page.locator('.rankCounts strong').all_text_contents(), ['0', '4', '1'])
                    page.click('#decision .chartPanel summary')
                    self.assertEqual(page.inner_text('.priorityRing b'), '5')
                    page.click('#decision .chartPanel summary')
                    self.assertEqual(page.locator('.priorityRing').evaluate(
                        "e=>['--first','--second'].map(k=>e.style.getPropertyValue(k))"), ['0%', '80%'])
                    self.assertEqual(page.evaluate('''() => {
                      const panel=document.createElement('div')
                      portfolioCharts(panel,{tracked:4,resolved:1,comparable:2,prior:4,current:2},'')
                      return [panel.querySelector('progress').position,
                              ...Array.from(panel.querySelectorAll('.compareBar i'),x=>x.style.width)]
                    }'''), [0.25,'100%','50%'])
                    self.assertEqual(page.evaluate('''() => {
                      const panel=document.createElement('div')
                      portfolioCharts(panel,{tracked:0,comparable:0},'No trend')
                      return [panel.querySelectorAll('progress,.compareBar').length, panel.innerText.includes('No trend')]
                    }'''), [0,True])
                    self.assertEqual(page.get_attribute('#decision','data-mode'), 'clarify')
                    self.assertIn('unknown provider', page.inner_text('#decision h2'))
                    self.assertEqual(page.locator('#decision li').count(), 3)
                    self.assertEqual(page.inner_text('#decision .decisionID'), 'A02 · P2')
                    page.locator('#decision li > button').first.click()
                    self.assertTrue(page.locator('.caseItem').nth(1).evaluate('e=>e===document.activeElement'))
                    page.locator('.executive details summary').click()
                    self.assertEqual(page.evaluate('''() => {
                      const d={mode:'notice',policy:{text:'policy'},comparison:{coverage:'extracted'}}
                      const plan=(tasks,pages)=>decisionPlan(d,{tasks,pages,highlights:decisionHighlights(d,tasks)}).mode
                      const pages=[{report:d}], partial=[...pages,{report:null}]
                      return [plan([],pages),plan([],partial),plan([{key:'coverage',rank:1}],partial),
                              plan([{key:'excerpt:0',rank:3}],pages)]
                    }'''), ['empty','limited','conflict','routine'])
                    self.assertEqual(page.evaluate('''() => {
                      const row={status:'服务未识别',topic:'未识别',requests:[0],observed:'same.test'}
                      const d={comparison:{rows:[row]}}
                      d.pages=[{report:{comparison:d.comparison}}]
                      const tasks=['row:0','page:0:row:0','page:0:wording'].map(key=>({key,rank:2}))
                      return decisionHighlights(d,tasks).map(([i])=>i)
                    }'''), [2,0])
                    self.assertEqual(page.evaluate('''() => reportPlan({
                        policy:{text:'test'}, comparison:{rows:[
                          {topic:'Cookie',status:'有相关表述',citations:[]},
                          {topic:'Cookie',status:'潜在差异，需核实',citations:[]}
                        ]}},String).map(x=>x.rank)'''), [1, 3])
                    page.evaluate("window.print=()=>{}")
                    page.click('.clientPanel summary')
                    page.fill('#client-client', 'Acme <test>')
                    page.fill('#client-reference', 'TEST-927')
                    page.click('#clientPrint')
                    page.fill('#reviewerName', 'Review team')
                    page.wait_for_selector('.draftPaper')
                    page.check('#approveDelivery')
                    page.click('#printDelivery')
                    page.wait_for_selector('#clientPaper', state='attached')
                    self.assertEqual(page.locator('#clientPaper .followUp tbody tr').count(), 5)
                    self.assertEqual(page.locator('#clientPaper .barTrack i').evaluate_all(
                        'parts=>parts.map(p=>p.style.width)'),['0%', '80%', '20%'])
                    self.assertIn('Unknown', page.text_content('#clientPaper .followUp'))
                    full = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True)))
                    self.assertGreaterEqual(len(full.pages), 2)
                    self.assertIn('TEST-927', full.pages[0].extract_text())
                    self.assertIn('Follow-up checklist', ' '.join(sheet.extract_text() for sheet in full.pages))
                    self.assertIn('A01', full.pages[0].extract_text())
                    self.assertIn('Evidence record', full.pages[1].extract_text())
                    self.assertIn('A01', full.pages[1].extract_text())
                    self.assertIn('Source coverage', full.pages[0].extract_text())
                    self.assertIn('180 days', ' '.join(sheet.extract_text() for sheet in full.pages))
                    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
                    page.check('#summaryOnly')
                    page.click('#clientPrint')
                    page.fill('#reviewerName', 'Review team')
                    page.wait_for_selector('.draftPaper')
                    page.check('#approveDelivery')
                    page.click('#printDelivery')
                    page.wait_for_selector('#clientPaper', state='attached')
                    self.assertEqual(page.locator('#clientPaper .coverBand').count(),1)
                    self.assertEqual(page.locator('#clientPaper .followUp').count(),0)
                    short = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True)))
                    self.assertEqual(len(short.pages), 1)
                    self.assertNotIn('180 days', short.pages[0].extract_text())
                    self.assertNotIn('metrics.example.org', short.pages[0].extract_text())
                    self.assertNotIn('SHA-256', short.pages[0].extract_text())
                    self.assertNotIn('Follow-up checklist', short.pages[0].extract_text())
                    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
                    self.assertEqual(page.locator('#clientPaper').count(), 0)
                    with page.expect_download() as tasks:
                        page.click('.checklist > button')
                    checklist = Path(tasks.value.path()).read_text(encoding='utf-8-sig')
                    self.assertIn('backup expiry', checklist)
                    self.assertIn('Line 4', checklist)
                    self.assertNotIn('180 days', checklist)
                    self.assertNotIn('example.org', checklist)
                    page.click('#toggleTechnical')
                    self.assertFalse(page.is_visible('#technicalBody'))
                    page.locator('#brief article .trace').first.click()
                    self.assertTrue(page.is_visible('#original'))
                    self.assertIn('theme', page.locator('.raw .focus').inner_text())
                    page.evaluate('window.scrollTo(0,0)')
                    self.assertEqual(page.locator('.finding').count(), 5)
                    self.assertEqual(page.get_by_text('Official text ↗').count(), 3)
                    self.assertIsNone(re.search(r'[\u4e00-\u9fff]', page.locator('#report').inner_text()))
                    if os.environ.get('AUDITOR_CAPTURE') == '1':
                        page.screenshot(path='docs/demo.png')
                    page.locator('.metricJump[data-target="review"]').click()
                    self.assertEqual(page.locator('[data-key="review"]').get_attribute('aria-pressed'), 'true')
                    self.assertEqual(page.locator('.finding:visible').count(), 2)
                    page.locator('[data-key="related"]').click()
                    box = page.locator('.finding.related').first
                    box.locator('.toggle').click()
                    self.assertIn('Possible use', box.inner_text())
                    box.locator('.trace').first.click()
                    self.assertIn('analytics', page.locator('.raw .focus').inner_text())
                    page.locator('.raw input').fill('180 days')
                    self.assertEqual(page.locator('.raw .focus').count(), 1)
                    if os.getenv('AUDITOR_PRINT'):
                        page.pdf(path=os.environ['AUDITOR_PRINT']+'.web.pdf', prefer_css_page_size=True)
                    with page.expect_download() as event:
                        page.get_by_text('Download JSON').click()
                    data = json.loads(Path(event.value.path()).read_text(encoding="utf-8"))
                    self.assertNotIn('TEST-927', str(data))
                    self.assertEqual(data['version'], '5.0.1')
                    panel = page.locator('#reportFeedback')
                    self.assertTrue(panel.is_visible())
                    repo = 'https://github.com/WJY0319/ai-privacy-auditor'
                    self.assertEqual(panel.locator('a:visible').get_attribute('href'), repo)
                    panel.get_by_text('Partly', exact=True).click()
                    panel.locator('select').select_option(index=4)
                    link = panel.locator('.feedbackDraft a')
                    url = urlsplit(link.get_attribute('href'))
                    self.assertEqual(url._replace(query='').geturl(), repo+'/issues/new')
                    self.assertEqual(parse_qs(url.query), {
                        'template': ['feedback.yml'], 'title': ['[Feedback] Remediation and retests'],
                        'problem': ['Report usefulness — Partly']})
                    self.assertIn('noreferrer', link.get_attribute('rel'))
                    page.emulate_media(media='print')
                    self.assertTrue(panel.is_hidden())
                    page.emulate_media(media='screen')
                    panel.get_by_text('Discard', exact=True).click()
                    self.assertTrue(link.is_hidden())
                    self.assertEqual(link.get_attribute('href'), repo)
                    self.assertIn('180 days', data['policy']['text'])
                    page.locator('#lang button[aria-pressed=false]').click()
                    panel.get_by_text('没有帮助', exact=True).click()
                    self.assertEqual(parse_qs(urlsplit(link.get_attribute('href')).query)['problem'],
                                     ['报告帮助程度 · 没有帮助'])
                    self.assertEqual(page.input_value('#client-reference'), 'TEST-927')
                    self.assertIn('可能使用', box.inner_text())
                    self.assertTrue(page.locator('[data-guide=cookies] dd').first.is_visible())
                    self.assertIn('加密连接', page.inner_text('[data-guide=cookies]'))
                    self.assertIn('建议索取', box.inner_text())
                    self.assertIn('个跨站主机', page.inner_text('#services .sectionSummary'))
                    self.assertIn('暂时无法验证', page.inner_text('#evidence .sectionSummary'))
                    self.assertIn('证据对照', page.locator('#report').inner_text())
                    self.assertIn('180 days', page.locator('.raw').inner_text())
                    self.assertEqual(page.locator('.finding:visible').count(), 2)
                    self.assertTrue(page.locator('.finding.related .extra').first.is_visible())
                    page.locator('#edit').click()
                    self.assertTrue(page.locator('#form').is_visible())
                    page.locator('#doc').click()
                    page.locator('#file').set_input_files(dict(name='bad.pdf', mimeType='application/pdf', buffer=b'bad'))
                    page.locator('#start').click()
                    page.locator('#status.error').wait_for(timeout=15000)
                    page.locator('#edit').click()
                    self.assertEqual(page.locator('.finding').count(), 5)
                    self.assertEqual(len(audits), 1)
                    page.on('dialog', lambda dialog: dialog.accept())
                    page.locator('#saveLocal').click()
                    page.locator('.savedRow').wait_for()
                    page.reload()
                    page.get_by_text('运行内置示例', exact=True).wait_for()
                    page.set_viewport_size({'width': 375, 'height': 812})
                    page.click('#advancedTitle')
                    page.locator('#revision').click()
                    page.locator('.finding').first.wait_for(timeout=55000)
                    self.assertEqual(page.input_value('#client-reference'), '')
                    self.assertIn('90天', page.locator('.raw').inner_text())
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                    page.locator('#saveLocal').click()
                    page.locator('.savedRow').nth(1).wait_for()
                    page.locator('.savedRow input:not(:checked)').first.click()
                    page.locator('#compareSaved').click()
                    page.locator('#difference .added').first.wait_for()
                    self.assertIn('180 days', page.inner_text('#difference'))
                    self.assertIn('90天', page.inner_text('#difference'))
                    self.assertIn('insights.example.net', page.inner_text('#difference'))
                    self.assertIn('preference', page.inner_text('#difference'))
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                    page.locator('.reopen').last.click()
                    page.locator('#archive:not([open])').wait_for()
                    self.assertIn('180 days', page.inner_text('.raw'))
                    page.click('.executive details summary')
                    task = page.locator('.executive .caseItem').filter(has_text='180 days').first
                    task.locator('.taskControls textarea').fill('Internal note 927')
                    task.locator('.taskControls select').first.select_option('active')
                    task.locator('.taskControls select').last.select_option(index=1)
                    task.locator('.retestProof').filter(has_text='90天').wait_for(timeout=5000)
                    self.assertIn('180 days', task.inner_text())
                    task.locator('.taskControls button').first.click()
                    task.locator('.taskControls small').filter(has_text='已保存').wait_for(timeout=5000)
                    page.click('#lang button[aria-pressed=false]')
                    task.locator('.taskControls textarea').wait_for(timeout=5000)
                    self.assertEqual(task.locator('.taskControls textarea').input_value(), 'Internal note 927')
                    self.assertEqual(task.locator('.taskControls select').first.input_value(), 'active')
                    self.assertTrue(task.locator('.taskControls select').last.input_value())
                    page.evaluate("window.print=()=>{}")
                    page.click('#clientPrint')
                    page.fill('#reviewerName', 'Review team')
                    page.wait_for_selector('.draftPaper')
                    page.check('#approveDelivery')
                    page.click('#printDelivery')
                    page.wait_for_selector('#clientPaper', state='attached')
                    self.assertNotIn('Internal note 927', page.locator('#clientPaper').text_content())
                    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
                    page.click('#lang button[aria-pressed=false]')
                    # Hold the automatic refresh on open, then release it after
                    # verifying that stale rows cannot accept a destructive click.
                    pending = []
                    page.route('**/history', lambda route: pending.append(route), times=1)
                    with page.expect_request('**/history'):
                        page.click('#archiveTitle')
                    page.locator('#savedList[aria-busy=true]').wait_for()
                    self.assertTrue(page.locator('.remove').first.is_disabled())
                    self.assertTrue(page.locator('.reopen').first.is_disabled())
                    self.assertTrue(page.locator('.savedRow input').first.is_disabled())
                    pending[0].continue_()
                    page.locator('.remove').first.click()
                    page.locator('.savedRow').nth(1).wait_for(state='detached')
                    page.click('#archiveTitle')
                    fixture = browser.new_page()
                    fixture.set_content('<p>We use cookies.</p><div style="break-before:page">We retain data for 30 days.</div>')
                    pdf = fixture.pdf()
                    if os.getenv('AUDITOR_PRINT'):
                        page.screenshot(path=os.environ['AUDITOR_PRINT']+'.mobile.png')
                    page.locator('#edit').click()
                    page.locator('#doc').click()
                    page.locator('#file').set_input_files(dict(name='private.pdf', mimeType='application/pdf', buffer=pdf))
                    page.locator('#start').click()
                    page.wait_for_selector('#toggleTechnical')
                    self.assertFalse(page.is_visible('#quotes'))
                    page.click('#technical a[href="#quotes"]')
                    page.locator('#quotes').wait_for()
                    self.assertEqual(page.locator('#jump .levelLink').all_text_contents(),
                                     ['决策摘要','重点发现','整改计划','技术证据'])
                    self.assertEqual(page.locator('#technical a[href="#requests"]').count(),0)
                    self.assertIn('未访问网站', page.inner_text('#decision'))
                    self.assertNotIn('跨站主机', page.inner_text('#decision'))
                    self.assertIn('第 2 页', page.locator('#quotes').inner_text())
                    self.assertEqual(page.locator('#services').count(), 0)
                    self.assertEqual(page.locator('.termGuide').count(), 1)
                    self.assertNotIn('跨站主机', page.text_content('[data-guide=overview]'))
                    self.assertEqual(len(audits), 2)
                    page.locator('#lang button[aria-pressed=false]').click()
                    self.assertIn('Page 2', page.locator('#quotes').inner_text())
                    with page.expect_download() as download:
                        page.get_by_text('Download JSON').click()
                    doc = json.loads(Path(download.value.path()).read_text(encoding="utf-8"))
                    self.assertEqual(doc['policy']['pages'], 2)
                    self.assertNotIn('private.pdf', str(doc))
                    if os.getenv('AUDITOR_PRINT'):
                        page.set_viewport_size({'width':1120,'height':1010})
                        page.pdf(path=os.environ['AUDITOR_PRINT'], prefer_css_page_size=True)
                    page.click('#saveLocal')
                    page.locator('.savedRow').nth(1).wait_for()
                    page.reload()
                    page.click('#tryHistory')
                    page.locator('.reopen').first.click()
                    page.wait_for_selector('#toggleTechnical')
                    self.assertFalse(page.is_visible('#quotes'))
                    page.click('#technical a[href="#quotes"]')
                    page.locator('#quotes').wait_for()
                    self.assertIn('Page 2', page.inner_text('#quotes'))
                    self.assertEqual(len(audits), 2)
                    page.route('**/models',lambda route:route.fulfill(json={'models':['fixture'],'default':''}))
                    sent=[]
                    def infer(route):
                        data=route.request.post_data_json
                        sent.append(data)
                        route.fulfill(json=dict(model='fixture',decision='suggest',stance='肯定',
                            focus='tracking' if data['topic']=='Cookie' else 'retention',cue=data['quote'].split()[1],evidence=data['quote']))
                    page.route('**/insight?*',infer)
                    page.click('#settingsTitle')
                    page.click('#aiTitle')
                    page.click('#detect')
                    page.select_option('#modelChoice','fixture')
                    self.assertFalse(sent)
                    page.click('#reviewAll')
                    page.locator('.aiCard').nth(1).wait_for(timeout=5000)
                    self.assertTrue(all(set(item)=={'topic','quote'} for item in sent))
                    self.assertIn('Wording cue',page.inner_text('#brief'))
                    self.assertIn('backup expiry',page.inner_text('#brief'))
                    page.select_option('#modelChoice','')
                    self.assertEqual(page.locator('.aiCard').count(),0)
                    self.assertFalse(errors, errors)
                    sent.clear()
                    page.click('#edit')
                    page.click('#web')
                    page.click('#advancedTitle')
                    page.click('#batchTitle')
                    page.check('#multi')
                    page.click('#demo')
                    page.wait_for_selector('#siteBrief', timeout=60000)
                    self.assertFalse(sent)
                    page.locator('#aiSettings').evaluate('(x)=>x.open=true')
                    page.select_option('#modelChoice','fixture')
                    failures = []
                    def interrupt(route):
                        if len(sent)==1 and not failures:
                            failures.append(True)
                            route.fulfill(status=503, json={})
                        else:
                            infer(route)
                    page.route('**/insight?*',interrupt)
                    page.click('#reviewSite')
                    page.wait_for_function('!pending')
                    self.assertEqual(len(sent), 1)
                    self.assertIn('Resume', page.inner_text('#reviewSite'))
                    page.click('#reviewSite')
                    page.wait_for_function('!pending')
                    self.assertGreater(len(sent), 1)
                    self.assertEqual(len(sent), len({(x['topic'],x['quote']) for x in sent}))
                    self.assertTrue(all(set(x)=={'topic','quote'} for x in sent))
                    self.assertEqual(page.locator('#siteBrief details').count(), 4)
                    self.assertGreater(page.locator('.siteStance').count(), len(sent))
                    page.select_option('#modelChoice','')
                    self.assertFalse(page.locator('.siteStance').count())
                    page.select_option('#siteFilter','waiting')
                    self.assertEqual(page.locator('#siteBrief details').count(),3)
                    # Even with a slow history list, opening the task panel after
                    # the POST succeeds must survive the subsequent GET.
                    held = []
                    def delay_list(route):
                        if route.request.method == 'GET':
                            held.append(route)
                        else:
                            route.continue_()
                    page.route('**/history', delay_list, times=2)
                    with page.expect_request(lambda r: r.url.endswith('/history') and r.method == 'GET'):
                        page.click('#saveLocal')
                    page.wait_for_function("!!storedId")
                    page.click('.executive details summary')
                    page.locator('#taskPage').wait_for(timeout=5000)
                    held[0].continue_()
                    page.wait_for_function('!loadingHistory')
                    page.select_option('#taskPage','1')
                    page.select_option('#taskRank','2')
                    shown=page.locator('.executive .caseItem:visible')
                    self.assertGreater(shown.count(),0)
                    for item in shown.all():
                        self.assertIn('/pricing',item.inner_text())
                        self.assertIn('P2',item.inner_text())
                    self.assertFalse(errors, errors)
                    self.check_local_setup(browser, page.url)
                    browser.close()
            finally:
                server.should_exit = True
                thread.join(timeout=5)

    def check_local_setup(self, browser, url):
        """Use real loopback HTTP and simulated Ollama streams, never the user's models."""
        page = browser.new_page(locale='en-US', viewport={'width': 375, 'height': 812})
        page.set_default_timeout(8000)
        errors, downloads, requests = [], [], []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.on('request', lambda req: requests.append(req.url))
        model = 'qwen3:4b'
        installed = {}
        closed = threading.Event()

        async def stream(name):
            downloads.append(name)
            yield dict(phase='downloading', layer=2, completed=500, total=1000)
            if len(downloads) == 1:
                try:
                    await asyncio.sleep(30)
                finally:
                    closed.set()
            else:
                installed[name] = 2497293931
                yield dict(phase='done')

        device = dict(system='Darwin', arch='arm64', ram_bytes=16*1024**3, free_bytes=10*1024**3,
                      storage_scope='home', reason='recommended', recommendation=model, container=False)
        with (patch('auditor.app.MODEL', ''), patch('auditor.app.inventory', return_value=installed),
              patch('auditor.ai_setup.profile', return_value=device) as profile,
              patch('auditor.ai_setup.installed_tags', return_value=set()),
              patch('auditor.ai_setup.inventory', return_value=[model]),
              patch('auditor.ai_setup.pull', stream),
              patch('auditor.ai_setup.analyze') as infer):
            page.goto(url)
            page.wait_for_function("document.querySelector('#connection').textContent.includes('Connected')")
            profile.assert_not_called()
            page.click('#helpStart')
            page.click('#tryAi')
            card = page.locator('.modelCard.recommended button')
            card.wait_for()
            self.assertIn('16 GiB', page.inner_text('#deviceInfo'))
            self.assertTrue(page.is_disabled('#selfTest'))
            self.assertEqual(page.input_value('#modelChoice'), '')
            self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            page.once('dialog', lambda d: d.dismiss())
            card.click()
            self.assertFalse(any(s.endswith('/ai/pull') for s in requests))
            page.on('dialog', lambda d: d.accept())
            card.click()
            page.locator('#pullStatus').filter(has_text='50%').wait_for()
            page.click('#lang button[aria-pressed=false]')
            self.assertIn('第 2 层', page.inner_text('#pullStatus'))
            page.click('#stopPull')
            page.locator('#pullStatus').filter(has_text='已停止').wait_for()
            self.assertTrue(closed.wait(5))
            card.click()
            page.locator('#pullStatus').filter(has_text='验证通过').wait_for()
            page.locator('.modelCard.recommended').filter(has_text='2.50 GB').wait_for()
            self.assertEqual(downloads, [model, model])
            self.assertEqual(page.input_value('#modelChoice'), '')
            card.click()
            self.assertEqual(page.input_value('#modelChoice'), model)
            infer.assert_not_called()
            infer.return_value = dict(decision='unsupported')
            page.click('#selfTest')
            page.locator('#testMessage.alert').wait_for()
            infer.return_value = dict(decision='suggest', stance='肯定', focus='retention',
                                      evidence='We retain logs for 30 days.')
            page.click('#selfTest')
            page.locator('#testMessage.passed').wait_for()
            page.click('#lang button[aria-pressed=false]')
            self.assertIn('Passed', page.inner_text('#testMessage'))
            page.select_option('#modelChoice', '')
            self.assertFalse(page.locator('#testMessage.passed').count())
            self.assertTrue(page.is_disabled('#selfTest'))
            self.assertEqual(infer.await_count, 2)
            self.assertFalse(errors, errors)
            page.close()
