"""Deterministic analysis of extracted text. No network or model calls."""
import hashlib
import re

VERSION = "0.2.0"
RULES = {
    "Cookie": r"\bcookies?\b",
    "第三方": r"第三方|third[ -]part(?:y|ies)",
    "共享": r"共享|共用資料|分享|\bshar(?:e[ds]?|ing)\b",
    "数据保留": r"保留期|保存期限?|存储期限|(?:保留|保存|留存)[^。！？\n]{0,32}(?:天|个月|個月|年|至删除)|\b(?:retention|retain(?:s|ed|ing)?)\b",
    "删除请求": r"(?:申请|请求|要求|申請|請求|有权|有權).{0,12}(?:删除|刪除)|\b(?:request deletion|right to erasure|request erasure)\b",
    "跨境传输": r"跨境|境外|出境|跨國傳輸|\b(?:cross-border|international transfers?)\b",
    "撤回同意": r"撤[回销銷].{0,8}同意|\b(?:withdraw|revoke)(?: your)? consent\b",
}


def analyze(body):
    hits = {topic: 0 for topic in RULES}
    excerpts = []
    for number, line in enumerate(body.splitlines(), 1):
        for topic, pattern in RULES.items():
            match = re.search(pattern, line, re.I)
            if not match:
                continue
            hits[topic] += 1
            if hits[topic] <= 5:
                start = max(0, match.start() - 80)
                excerpts.append(dict(topic=topic, line=number, start=start,
                                     quote=line[start:match.end()+100]))
    return dict(rules_version=VERSION, sha256=hashlib.sha256(body.encode()).hexdigest(),
                matched_lines=hits, excerpts=excerpts)
