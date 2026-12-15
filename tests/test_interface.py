"""Exercise the shipped UI against a temporary loopback server."""
import json
import os
from pathlib import Path
import re
import socket
import threading
import time
import unittest

import uvicorn
from playwright.sync_api import sync_playwright


class Interface(unittest.TestCase):
    def test_language_and_evidence(self):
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
                    page = browser.new_page(locale='en-US', viewport={'width': 1120, 'height': 1010})
                    audits, errors = [], []
                    page.on('pageerror', lambda exc: errors.append(str(exc)))
                    page.on('request', lambda req: audits.append(req.url) if req.url.endswith('/audit') else None)
                    page.goto(f'http://127.0.0.1:{sock.getsockname()[1]}')
                    page.get_by_text('Run demo', exact=True).click()
                    page.locator('.finding').first.wait_for(timeout=55000)
                    self.assertEqual(page.locator('.finding').count(), 5)
                    self.assertEqual(page.get_by_text('Official text ↗').count(), 3)
                    self.assertIsNone(re.search(r'[\u4e00-\u9fff]', page.locator('#report').inner_text()))
                    if os.environ.get('AUDITOR_CAPTURE') == '1':
                        page.screenshot(path='docs/demo.png')
                    with page.expect_download() as event:
                        page.get_by_text('Download JSON').click()
                    data = json.loads(Path(event.value.path()).read_text())
                    self.assertEqual(data['version'], '1.0.0')
                    self.assertIn('180 days', data['policy']['text'])
                    page.locator('#lang').click()
                    self.assertIn('证据对照', page.locator('#report').inner_text())
                    self.assertIn('180 days', page.locator('.raw').inner_text())
                    self.assertEqual(len(audits), 1)
                    page.reload()
                    page.get_by_text('运行内置示例', exact=True).wait_for()
                    page.set_viewport_size({'width': 375, 'height': 812})
                    page.locator('#demo').click()
                    page.locator('.finding').first.wait_for(timeout=55000)
                    self.assertIn('180天', page.locator('.raw').inner_text())
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                    fixture = browser.new_page()
                    fixture.set_content('<p>We use cookies.</p><div style="break-before:page">We retain data for 30 days.</div>')
                    pdf = fixture.pdf()
                    page.locator('#doc').click()
                    page.locator('#file').set_input_files(dict(name='private.pdf', mimeType='application/pdf', buffer=pdf))
                    page.locator('#start').click()
                    page.locator('#quotes').wait_for()
                    self.assertIn('第 2 页', page.locator('#quotes').inner_text())
                    self.assertEqual(page.locator('#services').count(), 0)
                    self.assertEqual(len(audits), 2)
                    page.locator('#lang').click()
                    self.assertIn('Page 2', page.locator('#quotes').inner_text())
                    with page.expect_download() as download:
                        page.get_by_text('Download JSON').click()
                    doc = json.loads(Path(download.value.path()).read_text())
                    self.assertEqual(doc['policy']['pages'], 2)
                    self.assertNotIn('private.pdf', str(doc))
                    if os.getenv('AUDITOR_PRINT'):
                        page.set_viewport_size({'width':1120,'height':1010})
                        page.pdf(path=os.environ['AUDITOR_PRINT'], prefer_css_page_size=True)
                    self.assertFalse(errors, errors)
                    browser.close()
            finally:
                server.should_exit = True
                thread.join(timeout=5)
