"""Summarise one JSONL run without counting abstentions as correct answers."""
from collections import Counter
import json
from statistics import median
import sys


def summary(rows):
    accepted = [r for r in rows if r["decision"] == "suggest"]
    def correct(items):
        return sum(row["stance"] == row["expected"] for row in items)
    return dict(total=len(rows), raw_correct=correct(rows), shown=len(accepted),
                shown_correct=correct(accepted), outcomes=Counter(r["decision"] for r in rows),
                median_seconds=median(r["seconds"] for r in rows))


if __name__ == "__main__":
    print(json.dumps(summary([json.loads(line) for line in sys.stdin]), ensure_ascii=False))
