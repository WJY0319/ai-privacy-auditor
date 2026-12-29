"""Extractive overview. All references point into the unmodified policy."""
import re

from .decision import SIGNALS, INSTRUCTION, MIXED, NEGATION, CONDITION
from .policy import RULES

PATTERNS = {
    **RULES,
    "收集": r"收集|采集|\bcollect(?:s|ed|ing)?\b",
    "共享": SIGNALS["共享"],
    "访问分析": SIGNALS["访问分析"],
    "广告与衡量": SIGNALS["广告与衡量"],
}
VAGUE = {
    "recipient": r"合作伙伴|相关方|\b(?:partners|affiliates)\b",
    "duration": r"必要期间|必要的?期限|按需保留|所需时间|as long as (?:is )?(?:reasonably )?(?:necessary|needed)",
    "purpose": r"改善.{0,5}服务|其他目的|优化体验|improve (?:our |the )?services|other purposes",
}
SPECIFIC = re.compile(r"\d+\s*(?:天|小时|年|个月|days?|months?|years?|hours?)|until (?:you |account)|注销后", re.I)


def overview(report):
    best = {}
    text = report["policy"].get("text") or ""
    for number, line in enumerate(text.splitlines(), 1):
        for part in re.finditer(r"[^。！？!?；;]+?(?:[。！？!?；;]|\.(?=\s|$)|$)", line):
            quote = part.group().strip()
            if len(quote) < 4 or INSTRUCTION.search(quote):
                continue
            for topic, pattern in PATTERNS.items():
                hit = re.search(pattern, quote, re.I)
                if not hit:
                    continue
                flags = [key for key, regex in VAGUE.items() if re.search(regex, quote, re.I)
                         and (key != "duration" or topic == "数据保留" and not SPECIFIC.search(quote))
                         and (key != "recipient" or topic in ("共享", "第三方"))]
                if NEGATION.search(quote) and not CONDITION.search(quote):
                    flags = []
                score = (len(quote) <= 250, bool(flags), len(quote) >= 12, min(len(quote), 60))
                if topic in best and best[topic][0] >= score:
                    continue
                start = max(0, hit.start()-100) if len(quote) > 250 else 0
                excerpt = quote[start:start+250]
                best[topic] = score, dict(topic=topic, line=number,
                    start=part.start()+part.group().index(quote)+start, quote=excerpt,
                    truncated=len(quote)>250, flags=flags if len(quote)<=250 else [])
    if report.get("version", "").startswith(("3.4.", "3.5.", "3.6.", "3.7.", "3.8.", "3.9.", "4.", "5.")):
        from .compare import adjacent, limited, scope_heading, SCOPE_TAIL
        lines = text.splitlines()
        for _, c in best.values():
            n = c["line"]
            tail = lines[n-1][c["start"]+len(c["quote"]):]
            line, following = adjacent(lines, n, tail)
            enhanced = report.get("services", {}).get("version") in ("1.4.0", "1.5.0", "1.6.0", "1.7.0", "1.8.0")
            if limited(following) or enhanced and SCOPE_TAIL.match(following):
                c["exception_line"] = line
            elif enhanced and not lines[n-1][:c["start"]].strip():
                if heading := scope_heading(lines, n):
                    c["exception_line"] = heading[0]
    return sorted((item for _, item in best.values()), key=lambda c: (c["line"], c["start"]))


def caution(quote):
    return bool(MIXED.search(quote) or re.search(
        r"可能|或许|视情况|\b(?:may|might|could|possibly)\b", quote, re.I))
