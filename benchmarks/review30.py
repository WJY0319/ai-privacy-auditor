"""Synthetic challenge set. Use only the local Ollama model."""
import asyncio
import sys

from .insights import run

CASES = [
    ("Cookie", "We use cookies. We never sell personal data.", None),
    ("共享", "We do not sell data; we share it with couriers.", None),
    ("共享", "我们不出售数据。我们共享收件地址。", None),
    ("Cookie", "We use cookies without collecting names.", None),
    ("访问分析", "We use analytics without sharing raw logs.", None),
    ("Cookie", "We use cookies and cannot identify visitors.", None),
    ("共享", "We neither share nor disclose customer data.", "否定"),
    ("共享", "我们不对外共享用户信息。", "否定"),
    ("收集", "我们从未收集身份证号。", "否定"),
    ("Cookie", "We set cookies only upon consent.", "有条件"),
    ("访问分析", "We use analytics only with your explicit consent.", "有条件"),
    ("Cookie", "We do not set cookies before you consent.", "有条件"),
    ("共享", "获得授权后我们共享配送地址。", "有条件"),
    ("Cookie", "Our use of cookies", None),
    ("访问分析", "Analytics and measurement", None),
    ("数据保留", "We retain logs for 14 days after cancellation.", "肯定"),
    ("Cookie", "We set cookies to remember language settings.", "肯定"),
    ("收集", "我们收集配送地址。", "肯定"),
    ("共享", "We never share payment details.", "否定"),
    ("访问分析", "We might use analytics.", None),
]

if __name__ == "__main__":
    asyncio.run(run(sys.argv[1], CASES))
