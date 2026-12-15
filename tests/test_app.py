import unittest
from fastapi.testclient import TestClient
from auditor.app import app
from auditor.scan import site
from auditor.policy import analyze


class Audit(unittest.TestCase):
    def test_domains(self):
        self.assertEqual(site("a.shop.co.uk"), "shop.co.uk")
        self.assertNotEqual(site("a.github.io"), site("b.github.io"))

    def test_quote(self):
        self.assertEqual(analyze("说明\n不使用 Cookie")["excerpts"][0],
                         dict(topic="Cookie", line=2, start=0, quote="不使用 Cookie"))

    def test_invalid(self):
        with TestClient(app) as c:
            for url in ["file:///etc", "http://127.0.0.1", "http://[::1]", "https://user@host"]:
                self.assertEqual(c.post("/audit", json={"url":url}).status_code, 400)

    def test_demo(self):
        with TestClient(app) as c:
            r = c.post("/audit", json={"demo":True})
            self.assertEqual(r.status_code, 200, r.text)
            data = r.json()
            self.assertEqual([x["host"] for x in data["third_party_attempts"]],
                             ["cdn.jsdelivr.net", "metrics.example.org", "www.google-analytics.com"])
            self.assertEqual([h["service"] for h in data["services"]["hosts"]],
                             ["jsDelivr", None, "Google Analytics"])
            self.assertEqual(data["cookies"][0]["name"], "theme")
            self.assertEqual(data["policy"], {**data["policy"], **analyze(data["policy"]["text"])})
            self.assertEqual(data["policy"]["matched_lines"]["数据保留"], 1)
            self.assertNotIn("hidden", r.text)
            self.assertNotIn("blue", r.text)

    def test_replay(self):
        body = "Cookies\n" * 40 + "x" * 120 + " retention: 90 days"
        result = analyze(body)
        self.assertEqual(result["matched_lines"]["Cookie"], 40)
        self.assertEqual(len(result["excerpts"]), 6)
        for item in result["excerpts"]:
            line = body.splitlines()[item["line"] - 1]
            self.assertTrue(line.startswith(item["quote"], item["start"]))
        self.assertEqual(result, analyze(body))

    def test_language(self):
        result = analyze("我們不會與第三方共用資料。\nWithdraw your consent. International transfers. Right to erasure.")
        for topic in ("第三方", "共享", "撤回同意", "跨境传输", "删除请求"):
            self.assertEqual(result["matched_lines"][topic], 1)
        self.assertEqual(result["matched_lines"]["数据保留"], 0)

    def test_frameworks(self):
        from auditor.frameworks import review
        body = "不与第三方共享信息。"
        group, = review(dict(text=body, **analyze(body)), ["AU"])["groups"]
        self.assertEqual(group["checks"][1]["excerpt_indices"], [0, 1])
        self.assertEqual(group["checks"][2]["status"], "所分析文本未匹配")
        self.assertEqual(review({}, ["CN"])["groups"][0]["checks"][0]["status"], "无可用正文")
        self.assertEqual(review({}, [])["groups"], [])

    def test_unknown_code(self):
        with TestClient(app) as c:
            self.assertEqual(c.post("/audit", json={"jurisdictions":["ZZ"]}).status_code, 422)
