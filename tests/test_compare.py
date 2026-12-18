import json
import unittest
import httpx
from auditor.compare import compare
from auditor.local_ai import interpret, Passage
from auditor.services import classify


def fixture(text):
    services = classify([dict(host="www.google-analytics.com", count=1)])
    return compare(dict(services=services, cookies=[], policy={"text":text}))["rows"][0]


class Comparison(unittest.TestCase):
    def test_negative(self):
        for body in ["我们不使用第三方分析工具。", "We never use Google Analytics."]:
            row = fixture(body)
            self.assertIn("潜在差异", row["status"])
            self.assertEqual(row["requests"], [0])
            self.assertEqual(row["citations"][0]["quote"], body)

    def test_qualified(self):
        for body in ["未经同意，我们不会使用访问分析。", "We do not use analytics unless you consent.",
                     "我们不使用访问分析。我们使用 Google Analytics。"]:
            self.assertEqual(fixture(body)["status"], "有相关表述")

    def test_absence(self):
        self.assertEqual(fixture("")["status"], "无可用正文")
        self.assertEqual(fixture("欢迎")["status"], "所分析文本未匹配")

    def test_offsets(self):
        text = "前言\n第一句。  我们使用访问分析。"
        item = fixture(text)["citations"][0]
        self.assertTrue(text.splitlines()[item["line"]-1].startswith(item["quote"], item["start"]))


class Model(unittest.IsolatedAsyncioTestCase):
    async def test_grounding(self):
        passage = Passage(topic="Cookie", quote="我们使用 Cookie。")
        for quote in ("使用 Cookie", "从未使用"):
            def mock(request):
                self.assertEqual(request.url.host, "127.0.0.1")
                content = json.dumps(dict(stance="肯定", evidence=quote))
                return httpx.Response(200, json={"message":{"content":content}})
            task = interpret(passage, "local", httpx.MockTransport(mock))
            if quote in passage.quote:
                self.assertEqual((await task)["evidence"], quote)
            else:
                with self.assertRaises(ValueError):
                    await task


class Wording(unittest.TestCase):
    def test_scope(self):
        for text, kind in [('We do not use ads or analytics.', 'scoped'),
                           ('我们不使用广告，但使用访问分析。', 'mixed'),
                           ('We do not use analytics without consent.', 'conditional'),
                           ('我们不使用访问分析工具。', 'denial'),
                           ('We do not use analytics cookies.', 'scoped'),
                           ('We may use analytics.', 'possible'),
                           ('We use analytics.', 'mention')]:
            with self.subTest(text=text):
                row = fixture(text)
                self.assertEqual(row['citations'][0]['wording'], kind)
                self.assertEqual(row['status'] == '潜在差异，需核实', kind == 'denial')

    def test_later_evidence_and_replay(self):
        text = 'We never use analytics.\n' * 5 + '  We use analytics after consent.'
        row = fixture(text)
        self.assertEqual(row['status'], '有相关表述')
        self.assertEqual([c['line'] for c in row['citations']], [1, 2, 6])
        self.assertEqual(row['citations'][-1]['start'], 2)
        old = compare(dict(version='1.7.0', policy={'text': text}, cookies=[],
                           services=classify([dict(host='www.google-analytics.com', count=1)])))
        self.assertEqual(old['version'], '0.5.0')
        self.assertEqual(old['rows'][0]['status'], '潜在差异，需核实')
        self.assertNotIn('wording', old['rows'][0]['citations'][0])
