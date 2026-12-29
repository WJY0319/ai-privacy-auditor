"""Local policy joins and provenance, without visiting any website."""
import unittest
from unittest.mock import patch

from auditor import rejection


class PolicyLinks(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.token = 'a' * 32
        self.url = 'https://shop.example.org/one'
        self.host = 'shop.example.org'
        self.audit = dict(final_host=self.host, started_utc='2026-12-23T12:00:00Z',
                          policy=dict(text='Private marker\nWe do not use Google Analytics.\n'
                                      'However, exceptions apply.\nWe use cookies with consent.\n'
                                      'We use Plausible Analytics with consent.', truncated=True))
        self.event = dict(host='www.google-analytics.com', role='events', type='fetch', count=1)
        self.cookie = dict(name='_ga', domain=self.host, purpose_hint='analytics')
        self.report = dict(after=dict(host=self.host, cookies=[self.cookie], attempts=[
            dict(self.event, role='init'), self.event]),
            other=dict(attempts=[self.event], cookies=[self.cookie]),
            delayed=dict(attempts=[dict(self.event, blocked_by_guard=True)]),
            revisit=dict(error='unavailable'))
        rejection.remember(self.token, self.url, self.audit)
        self.addCleanup(rejection._notices.pop, self.token, None)

    async def test_qualified_policy_and_stable_refs(self):
        rejection.correlate(self.report, self.url, self.token)
        result = self.report['notice_review']
        self.assertEqual(result['coverage'], 'partial')
        self.assertNotIn('Private marker', str(result))
        self.assertNotIn(self.url, str(result))
        links = {r['provider']: r for r in result['links']}
        self.assertEqual(links['Cookie']['evidence'], ['LK1'])
        self.assertEqual(links['Cookie']['lines'][0]['line'], 4)
        service = links['Google Analytics']
        self.assertEqual(service['evidence'], ['L2', 'D1'])
        self.assertEqual([c['line'] for c in service['lines']], [2])
        self.assertEqual(service['lines'][0]['exception_line'], 3)
        self.assertEqual(service['lines'][0]['scope'], 'named')

    async def test_no_join_on_wrong_scope_or_expiry(self):
        rejection.correlate(self.report, self.url+'2', self.token)
        rejection.correlate(self.report, self.url, 'b'*32)
        self.report['after']['host'] = 'other.example.org'
        rejection.correlate(self.report, self.url, self.token)
        self.report['after']['host'] = self.host
        with patch('auditor.rejection.time.monotonic', return_value=float('inf')):
            rejection.correlate(self.report, self.url, self.token)
        self.assertNotIn('notice_review', self.report)

    async def test_no_inference_from_scripts_or_other_page(self):
        self.report['after'].update(attempts=[dict(self.event, role='asset')], cookies=[])
        self.report.pop('delayed')
        self.report['revisit'] = dict(cookies=[self.cookie])
        rejection.correlate(self.report, self.url, self.token)
        self.assertEqual(self.report['notice_review']['links'], [])

    async def test_manual_notice_keeps_scope_warning(self):
        self.audit['policy'].update(selection='manual', truncated=False)
        rejection.remember(self.token, self.url, self.audit)
        rejection.correlate(self.report, self.url, self.token)
        self.assertTrue(self.report['notice_review']['manual_source'])

    async def test_no_demo_or_missing_text(self):
        for update in [dict(demo=True), dict(mode='notice'), dict(policy={})]:
            rejection.remember(self.token, self.url, {**self.audit, **update})
            rejection.correlate(self.report, self.url, self.token)
            self.assertNotIn('notice_review', self.report)


class SavedReview(unittest.TestCase):
    def test_audit_to_signed_history(self):
        import tempfile
        from pathlib import Path
        from fastapi.testclient import TestClient
        from auditor.app import app
        from tests.test_history import sample

        async def manual(url, job):
            job['state'] = 'ready'
            await job['event'].wait()
            return dict(manual_choice=job['choice'], technical_checks=[],
                        after=dict(host='example.org', utc='2026-01-01',
                                   attempts=[dict(host='www.google-analytics.com', count=1,
                                                  role='events', type='fetch')]))

        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch('auditor.history.DB', Path(temp)/'reviews.db'))
        self.enterContext(patch('auditor.app.scan', return_value=sample('We use Google Analytics.')))
        self.enterContext(patch('auditor.app.finish', lambda result, regions: result))
        self.enterContext(patch('auditor.app.consent_run', manual))
        client = self.enterContext(TestClient(app, headers={'X-History':'1','Origin':'http://testserver'}))
        token = 'c'*32
        self.addCleanup(rejection._notices.pop, token, None)
        url = 'https://example.org/'
        result = client.post('/audit', json=dict(url=url), headers={'X-Audit-Token':token})
        self.assertEqual(result.status_code, 200)
        pair = dict(url=url, runs={}, stamps={})
        for choice, char in [('reject','d'), ('accept','e')]:
            def command(action):
                return client.post('/consent', json=dict(action=action, url=url,
                                   token=char*32, audit_token=token)).json()
            command('start')
            self.assertEqual(command('poll')['state'], 'ready')
            command(choice)
            result = command('poll')
            pair['runs'][choice] = result['report']
            pair['stamps'][choice] = result['stamp']
        self.assertNotIn('notice_review', pair['runs']['accept'])
        key = client.post('/projects/choices', json=pair).json()['id']
        saved = client.get('/projects/choices/'+key).json()
        self.assertEqual(saved['reject']['notice_review']['links'][0]['evidence'], ['L1'])
        pair['runs']['reject']['notice_review']['links'].clear()
        self.assertEqual(client.post('/projects/choices', json=pair).status_code, 409)
