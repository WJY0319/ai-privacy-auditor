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
    ("Cookie", "We use cookies and do not share personal information.", None),
    ("共享", "我们不共享账号信息，但会向合作方提供地址。", None),
    ("访问分析", "We sometimes use analytics.", None),
    ("Cookie", "我们有时使用 Cookie。", None),
    ("Cookie", "We use cookies only when you consent.", "有条件"),
    ("共享", "只有获得许可，我们才会共享数据。", "有条件"),
    ("数据保留", "We retain logs for 30 days after account closure.", "肯定"),
    ("数据保留", "我们保留日志 30 天。", "肯定"),
    ("共享", "We do not share location information unless required by law.", "有条件"),
    ("Cookie", "本站不设置 Cookie。", "否定"),
    ("收集", "We collect email addresses.", "肯定"),
    ("共享", "我们或将共享设备信息。", None),
    ("Cookie", "Cookies and similar technologies", None),
    ("共享", "我们共享订单编号，也不会共享密码。", None),
    ("访问分析", "We use analytics only with consent.", "有条件"),
    ("Cookie", "We use cookies for essential functions.", "肯定"),
]


async def run(model, cases=CASES):
    counts = dict(correct=0, wrong=0, deferred=0, protected=0)
    for topic, quote, expected in cases:
        result = await analyze(Passage(topic=topic, quote=quote), model)
        actual = result["stance"]
        key = ("protected" if expected is None else "correct") if actual == expected else (
            "deferred" if actual is None else "wrong")
        counts[key] += 1
        print(model, quote, expected, result["stance"], result["focus"], result["decision"], flush=True)

    print(model, counts, flush=True)

if __name__ == "__main__":
    asyncio.run(run(sys.argv[1]))
