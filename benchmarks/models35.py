"""Opt-in local comparison. Only fixed synthetic passages are submitted."""
import asyncio
import json
import time
from collections import Counter
from auditor.insight import analyze
from auditor.local_ai import Passage
from benchmarks.insights import CASES
from benchmarks.holdout26 import CASES as EXTRA


async def run(model):
    stats = Counter()
    start = time.perf_counter()
    for i, (topic, quote, expected) in enumerate(CASES + EXTRA):
        result = await analyze(Passage(topic=topic, quote=quote), model)
        actual = result["stance"]
        key = ("protected" if expected is None else "correct") if actual == expected else (
            "deferred" if actual is None else "wrong")
        stats[key] += 1
        print(model, i, key, result["decision"], result.get("focus"), flush=True)
    print(json.dumps(dict(model=model, seconds=round(time.perf_counter()-start, 2), **stats)), flush=True)


async def main():
    for model in ("qwen2.5:1.5b", "qwen3:4b"):
        await run(model)


if __name__ == "__main__":
    asyncio.run(main())
