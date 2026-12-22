import unittest
from unittest.mock import AsyncMock, patch
from auditor.insight import analyze
from auditor.local_ai import Passage


class LocalReview(unittest.IsolatedAsyncioTestCase):
    async def test_no_inference_on_ambiguous_text(self):
        with patch("auditor.insight.inventory", new_callable=AsyncMock) as inventory, \
                patch("auditor.insight.httpx.AsyncClient") as client:
            for text, reason in [("We might use cookies.", "uncertain"),
                                 ("Do we use cookies?", "fragment"),
                                 ("We set cookies but not for analytics.", "mixed")]:
                result = await analyze(Passage(topic="Cookie", quote=text), "local")
                self.assertTrue(result["skipped"])
                self.assertEqual(result["decision"], reason)
                self.assertIsNone(result["stance"])
                self.assertIsNone(result["focus"])
                self.assertEqual(result["evidence"], text)
            self.assertEqual(inventory.await_count, 3)
            client.assert_not_called()
