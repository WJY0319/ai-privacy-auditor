"""Additional synthetic cases written after freezing the v2.6 checks."""
import asyncio
import sys
from .insights import run

CASES = [
    ("共享", "We share order numbers with our warehouse.", "肯定"),
    ("数据保留", "我们将发票保留三年。", "肯定"),
    ("访问分析", "We never use analytics on this page.", "否定"),
    ("收集", "我们不收集身份证号码。", "否定"),
    ("Cookie", "If you opt in, we set a preference cookie.", "有条件"),
    ("共享", "经您同意，我们将共享配送地址。", "有条件"),
    ("数据保留", "We retain backups for 60 days.", "肯定"),
    ("访问分析", "我们启用访问分析以改进搜索。", "肯定"),
    ("共享", "We might share aggregate statistics.", None),
    ("Cookie", "我们使用 Cookie，不过不用于广告。", None),
    ("访问分析", "Do we use analytics?", None),
    ("共享", "我们有时会共享订阅名册。", None),
]

if __name__ == "__main__":
    asyncio.run(run(sys.argv[1], CASES))
