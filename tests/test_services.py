import unittest
from auditor.services import classify, RULES


class Services(unittest.TestCase):
    def test_exact_only(self):
        for host in ("js.stripe.com.example.org", "notjs.stripe.com", "stripe.com",
                     "custom.cdn.jsdelivr.net", "metrics.example.org"):
            row, = classify([dict(host=host, count=1)])["hosts"]
            self.assertIsNone(row["source"])
            self.assertIsNone(row["service"])

    def test_aggregate(self):
        rows = [dict(host="JS.STRIPE.COM.", count=2), dict(host="js.stripe.com", count=1)]
        item, = classify(rows)["hosts"]
        self.assertEqual(item["request_indices"], [0, 1])
        self.assertEqual(item["count"], 3)
        self.assertEqual(item["service"], "Stripe.js")

    def test_catalog(self):
        self.assertEqual(classify([])["hosts"], [])
        for host in RULES:
            item, = classify([dict(host=host, count=1)])["hosts"]
            self.assertEqual(item["matched_host"], host)
            self.assertTrue(item["source"].startswith("https://"))
