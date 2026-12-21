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
    return wording_check(topic, quote, stance)[0]


def gate(passage, reading):
    reason, cue = wording_check(passage.topic, passage.quote, reading["stance"])
    if reason == "suggest":
        return dict(model=reading["model"], stance=reading["stance"], evidence=passage.quote, decision=reason, cue=cue)
    return dict(model=reading["model"], decision=reason, cue=cue, stance=None, evidence=passage.quote)


# Scope checks apply to AI readings only. Keep historical report extraction stable.
HEDGE = re.compile(r"有时|有時|或将|或將|可能|或许|视情况|偶尔|\b(?:may|might|could|possibly|sometimes|occasionally|potentially)\b", re.I)
SPLIT_SCOPE = re.compile(
    r"但|而是|不过|例外|除外|(?:，|、|也|并且|且)(?:我们)?(?:也)?(?:不会|不再|从不|不向|不共享|不使用)"
    r"|\b(?:yet|whereas|although|except|but|however)\b"
    r"|\b(?:and|or)\s+(?:(?:we|do|will|are|is)\s+)*(?:never|not|no|don't|won't)\b", re.I)
EXTRA_CONDITION = re.compile(
    r"仅当|经.{0,6}许可|同意时|授权时|\b(?:only when|provided that|subject to|with (?:prior |explicit )?consent)\b", re.I)
PERIOD = re.compile(r"\b\d+\s+(?:hours?|days?|months?|years?)\s+after\b", re.I)
HEADING = re.compile(r"(?:cookies?(?: and similar technologies)?|cookie 政策|数据保留|信息共享|data retention|analytics)[：:]?", re.I)


# These patterns are intentionally separate from extraction and historical replay.
MULTIPLE = re.compile(
    r"[。！？!?;；]\s*\S|\.\s+[A-Z]|\bwithout\s+\w+ing\b"
    r"|\b(?:and|or)\s+(?:we\s+)?(?:cannot|can't|do not|will not)\b"
    r"|(?:，|、|并且|且)(?:我们)?(?:从未|不对外|不出售|不披露)"
    r"|\b(?:not uncommon|not impossible|not always|not necessarily|no longer required)\b"
    r"|不一定|并非总是|不代表|未必", re.I)
AI_NEGATIVE = re.compile(
    r"从未|不对外|不披露|未曾|不采集|不留存|不保存|不提供给|\bneither\b|\bdo not\b", re.I)
AI_CONDITION = re.compile(
    r"授权后|获得.{0,6}授权时|征得.{0,6}同意|\b(?:upon|before|with|without)\s+"
    r"(?:you\s+|your\s+)?(?:(?:prior|explicit|express|informed)\s+)*(?:consent|permission|opt[ -]in)\b", re.I)
AI_HEADING = re.compile(
    r"(?:our use of cookies|analytics and measurement|cookie preferences|how we use cookies|"
    r"sharing of personal (?:data|information)|我们如何使用\s*Cookie|信息收集与共享)[：:]?", re.I)


def wording_check(topic, text, stance):
    """Return a decision and a verbatim cue, never a generated rationale."""
    if INSTRUCTION.search(text):
        return "instruction", None
    if topic not in SIGNALS or not re.search(SIGNALS[topic], text, re.I):
        return "topic", None
    for pattern, code in ((MIXED, "mixed"), (SPLIT_SCOPE, "mixed"), (HEDGE, "uncertain")):
        if hit := pattern.search(text):
            return code, hit[0]
    if hit := MULTIPLE.search(text):
        return "mixed", hit[0]
    if AI_HEADING.fullmatch(text.strip()):
        return "fragment", None
    negative = NEGATION.search(text) or AI_NEGATIVE.search(text)
    if negative and (join := re.search(
            r"\band (?:we )?(?:use|set|share|collect|retain)\b|(?:，|也|并且)(?:我们)?(?:使用|设置|共享|收集|保留)", text, re.I)):
        return "mixed", join[0]
    if HEADING.fullmatch(text.strip()) or text.rstrip().endswith(("?", "？")):
        return "fragment", None
    if stance == "不明确":
        return "unclear", None
    # A duration measured after an event does not by itself imply permission.
    scoped = PERIOD.sub(" ", text) if topic == "数据保留" else text
    condition = CONDITION.search(scoped) or EXTRA_CONDITION.search(scoped)
    condition = condition or AI_CONDITION.search(scoped)
    expected = "有条件" if condition else "否定" if negative else "肯定"
    cue = condition or negative or re.search(SIGNALS[topic], text, re.I)
    return ("suggest" if stance == expected else "conflict"), cue[0] if cue else None
