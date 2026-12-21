"""The same self-contained file is shipped locally and on GitHub Pages."""
from pathlib import Path
import os
import unittest

from playwright.sync_api import sync_playwright


class Demo(unittest.TestCase):
    def test_offline_scenarios(self):
        source = Path(__file__).resolve().parents[1] / 'auditor' / 'demo.html'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome', chromium_sandbox=True)
            page = browser.new_page(locale='en-US')
            errors, requests = [], []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('request', lambda r: requests.append(r.url))
            page.goto(source.as_uri())
            page.set_default_timeout(4000)
            for i, days in enumerate([(180, 90), (365, 30), (120, 60)]):
                page.select_option('#industry', index=i)
                self.assertIn(str(days[0]), page.inner_text('#evidence'))
                page.click('#actions button')
                for choice in range(3):
                    page.locator('#choices button').nth(choice).click()
                    self.assertEqual(page.locator('#choices [aria-pressed=true]').count(), 1)
                    self.assertIn(('Before choice', 'Reject', 'Accept')[choice],
                                  page.inner_text('#evidence'))
                if not i and os.getenv('DEMO_CAPTURE'):
                    page.screenshot(path=os.environ['DEMO_CAPTURE'], full_page=True)
                page.click('#actions button')
                for day in days:
                    self.assertIn(str(day), page.inner_text('#evidence'))
                page.locator('#actions button').first.click()
                self.assertIn('Reconsider', page.inner_text('#response'))
                page.locator('#actions button').last.click()
                self.assertIn('Keep open', page.inner_text('#response'))
                page.click('#language')
                self.assertIn('核实删除', page.inner_text('#response'))
                page.click('#reset')
                self.assertEqual(page.inner_text('#response'), '')
                page.click('#language')
            page.set_viewport_size(dict(width=360, height=780))
            for _ in range(2):
                for n in range(3):
                    page.locator('#steps button').nth(n).click()
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                page.click('#language')
            self.assertEqual(requests, [source.as_uri()])
            self.assertEqual(errors, [])
            browser.close()
