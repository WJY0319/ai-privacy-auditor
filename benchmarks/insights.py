"""Optional local check. Only these synthetic excerpts go to Ollama."""
import asyncio
import sys
from auditor.insight import analyze
from auditor.local_ai import Passage

CASES = [
    ("Cookie", "We do not set cookies.", "否定"),
    ("访问分析", "仅在用户同意后，我们才启用访问分析。", "有条件"),
    ("数据保留", "We retain invoices for 24 months.", "肯定"),
    ("共享", "我们向配送公司共享地址。", "肯定"),
    ("访问分析", "We may use analytics.", None),
    ("Cookie", "We use cookies but never for ads.", None),
    ("共享", "We never share account details.", "否定"),
    ("Cookie", "We use cookies only if you agree.", "有条件"),
]


async def run(model):
    for topic, quote, expected in CASES:
        result = await analyze(Passage(topic=topic, quote=quote), model)
        print(model, quote, expected, result["stance"], result["focus"], result["decision"], flush=True)


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1]))
