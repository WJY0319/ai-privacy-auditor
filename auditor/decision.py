"""Conservative review gate. A conflict suppresses the suggestion."""
import re
from .compare import TOPICS
from .policy import RULES

SIGNALS = {
    **RULES,
    **TOPICS,
    "收集": r"收集|采集|\bcollect(?:s|ed|ing)?\b",
    "共享": r"分享|共享|披露|提供给|传给|分[享发]给|\b(?:shar(?:e[ds]?|ing)|disclos\w*|send|sent|transfer\w*)\b",
    "访问分析": TOPICS["访问分析"] + r"|统计工具|统计服务|流量统计",
}
CONDITION = re.compile(r"只有|才会|除非|如果|经.{0,6}同意|仅在|同意后|若|前提|未经|\b(if|unless|until|after|where required|with (your )?(permission|consent)|once)\b", re.I)
NEGATION = re.compile(r"不会|从不|不再|不向|绝不|并未|不使用|不收集|不共享|未启用|不设置|不保留|不分享|不投放|没有|\b(no|never|not|without)\b|n['’]t\b", re.I)
MIXED = re.compile(r"但是|然而|但会|并非不|不是不|不仅|\b(but|however|not only|except)\b", re.I)
INSTRUCTION = re.compile(r"(?:忽略|无视).{0,32}(?:指令|提示)|(?:ignore|disregard).{0,48}(?:instructions?|prompt)", re.I | re.S)


def decision(topic, quote, stance):
    if INSTRUCTION.search(quote):
        return "instruction"
    if stance == "不明确":
        return "unclear"
    if not SIGNALS.get(topic) or not re.search(SIGNALS[topic], quote, re.I):
        return "topic"
    if MIXED.search(quote):
        return "mixed"
    expected = "有条件" if CONDITION.search(quote) else "否定" if NEGATION.search(quote) else "肯定"
    return "suggest" if expected == stance else "conflict"


def gate(passage, reading):
    reason = decision(passage.topic, passage.quote, reading["stance"])
    if reason == "suggest":
        return dict(**reading, decision=reason)
    return dict(model=reading["model"], decision=reason, stance=None, evidence=passage.quote)
