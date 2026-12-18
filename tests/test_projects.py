import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient

from auditor.app import app
from auditor import projects
from auditor.history import database
from tests.test_history import sample


class Projects(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch('auditor.history.DB', Path(temp)/'reviews.db'))
        self.enterContext(patch('auditor.projects.public', AsyncMock(return_value=True)))
        self.scan = self.enterContext(patch('auditor.projects.scan', AsyncMock()))
        self.enterContext(patch('auditor.app.finish', lambda data, regions: data))
        self.client = self.enterContext(TestClient(app, headers={'X-History':'1'}))
        self.site = dict(name='Public page', url='https://example.org/')
        self.key = self.client.post('/projects', json=self.site).json()['id']
        self.path = '/projects/'+self.key

    def current(self):
        return self.client.get('/projects').json()['sites'][0]

    def test_scope(self):
        self.assertEqual(self.current()['days'], 0)
        self.assertEqual(self.client.post('/projects', json=self.site).status_code, 409)
        self.assertEqual(self.client.put(self.path,json={'days':2}).status_code, 422)
        self.assertEqual(self.client.get('/projects',headers={'X-History':'0'}).status_code, 403)
        self.assertEqual(self.client.post('/projects',json=dict(self.site,url='https://example.org/?token=x')).status_code, 422)
        self.scan.assert_not_called()

    def test_due_once_pause_and_retention(self):
        self.scan.return_value = sample('A')
        self.client.put(self.path,json={'days':7})
        self.client.portal.call(projects.tick)
        self.scan.assert_not_called()
        with database() as db:
            db.execute('UPDATE projects SET due=1')
        self.client.portal.call(projects.tick)
        self.client.portal.call(projects.tick)
        self.scan.assert_awaited_once_with(self.site['url'])
        first = self.current()['visits'][0]['id']
        self.client.put(self.path,json={'days':0})
        self.assertIsNone(self.current()['due'])
        self.scan.side_effect = ValueError()
        self.assertEqual(self.client.post(self.path+'/run').status_code, 502)
        self.assertEqual(self.current()['status'], 'failed')
        self.assertEqual(self.current()['visits'][0]['id'],first)
        self.scan.side_effect = None
        self.scan.return_value = sample('B','2026-02-01')
        second = self.client.post(self.path+'/run').json()['id']
        self.assertEqual(self.client.get(f'/history/{first}/compare/{second}').json()['count'],2)
        self.client.delete('/history/'+first)
        self.assertEqual(len(self.current()['visits']),1)
        self.client.delete(self.path)
        self.assertEqual(self.client.get('/projects').json()['sites'],[])
        self.assertEqual(self.client.get('/history/'+second).status_code,200)

    def test_dashboard_summary(self):
        for i in range(10):
            visit = sample('private text '+str(i), f'2026-01-{i+1:02d}')
            visit['third_party_attempts'] = [{'host':'cdn.example.org'}]*2
            visit['comparison'] = {'rows':[{'status':s} for s in
                ('潜在差异，需核实','服务未识别','无法验证','有相关表述')]}
            self.scan.return_value = visit
            self.assertEqual(self.client.post(self.path+'/run').status_code,200)
        site = self.current()
        self.assertTrue(site['changed'])
        self.assertEqual(site['pending'],2)
        self.assertEqual(len(site['visits']),10)
        self.assertEqual([v.get('hosts') for v in site['visits']],[1]*8+[None]*2)
        self.assertNotIn('private text', str(site))

    def test_choice_integrity(self):
        runs = {k:dict(manual_choice=k,after=dict(utc='2026-01-01',host='example.org'))
                for k in ('accept','reject')}
        url = self.site['url']
        data = dict(url=url,runs=runs,stamps={k:projects.stamp(url,r) for k,r in runs.items()})
        key = self.client.post('/projects/choices',json=data).json()['id']
        self.assertEqual(self.client.post('/projects/choices',json=data).json()['id'],key)
        self.assertEqual(len(self.client.get('/projects').json()['choices']),1)
        path = '/projects/choices/'+key
        self.assertEqual(self.client.get(path).json(),runs)
        runs['reject']['after']['host']='changed'
        self.assertEqual(self.client.post('/projects/choices',json=data).status_code,409)
        self.client.delete(path)
        self.assertEqual(self.client.get(path).status_code,404)
