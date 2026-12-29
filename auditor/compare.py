"""Join observable evidence to policy sentences, without legal conclusions."""
import re

from .services import ALIASES, DOMAINS

TOPICS = {
    "同意管理": r"同意管理|Cookiebot|OneTrust|consent management|cookie preferences",
    "访问分析": r"Google Analytics|访问统计|访问分析|第三方分析|网站分析|\banalytics\b",
    "广告与衡量": r"Google Ads|DoubleClick|广告|廣告|\badvertis(?:ing|ements?)\b",
    "支付组件": r"Stripe|支付|付款|\bpayments?\b",
    "内容分发": r"jsDelivr|内容分发|\bCDN\b|content delivery",
    "字体资源": r"Google Fonts|字体|\bfonts?\b",
    "访问验证": r"Turnstile|验证码|人机验证|captcha",
    "标签加载": r"Google Tag Manager|标签管理|tag manager",
    "Cookie": r"\bcookies?\b",
    "数据保留": r"保留|保存期|留存|retention|\bretain(?:ed|s)?\b",
}
DENIAL = re.compile(r"^(?:我们|本站|本网站|本公司)?(?:不会|从不|不|未)(?:使用|设置|投放|加载)|^we (?:do not|don't|never) (?:use|set|load) ", re.I)
QUALIFIER = re.compile(r"除非|如果|除外|之前|同意|未经|但|仅|除了|必要|而是|之后|待到|时|广告用途|[，,]|for |after |when |until |prior to |(?:unless|except|before|consent|without|only|but|if)\b", re.I)


CONDITIONAL = re.compile(r"同意|除非|如果|仅在|未经|之前|之后|只有|必要时|\b(?:unless|if|until|before|after|when|consent|permission|except)\b", re.I)
CONTRAST = re.compile(r"但|然而|而是|不仅|\b(?:but|however|not only|instead)\b", re.I)


def wording(quote, hit):
    if CONTRAST.search(quote):
        return "mixed"
    if CONDITIONAL.search(quote):
        return "conditional"
    prefix = DENIAL.match(quote)
    if prefix:
        # Only accept a direct object. Other purposes or products can change scope.
        if (prefix.end() == hit.start() and
                re.fullmatch(r"(?:工具|服务|服務| tools?)?[。.!！]?", quote[hit.end():], re.I)):
            return "denial"
        return "scoped"
    if re.search(r"可能|或许|\b(?:may|might|could)\b", quote, re.I):
        return "possible"
    return "mention"


DIRECT = re.compile(
    r"(?:we (?:do not|don['’]t|never) (?:use|enable|run|set|load) |"
    r"(?:我们|本站|本网站|本公司)?(?:从未|未|不|不会|从不)(?:启用|使用|加载|设置))", re.I)
PASSIVE = re.compile(r"\s+(?:is|are) (?:not|never) (?:used|enabled|loaded|set)[.!]?", re.I)
EXCEPTION = re.compile(
    r"^(?:(?:however|except|exceptions?|unless|but|excluding|with the exception|this (?:excludes|does not apply|(?:restriction|rule|statement) does not (?:cover|apply)))\b"
    r"|但是|但|除非|例外|然而|以下情况除外)", re.I)


def direct_wording(quote, hit):
    kind = wording(quote, hit)
    if kind in ("mixed", "conditional", "possible"):
        return kind
    before, after = quote[:hit.start()], quote[hit.end():]
    if re.fullmatch(r"(?:(?:this|our) (?:site|website) does not (?:use|enable|load)|we make no use of) ", before, re.I) and re.fullmatch(r"[.!]?", after):
        return "denial"
    if before.lower() == "no " and re.fullmatch(r" (?:tools|services) are (?:used|enabled|loaded)[.!]?", after, re.I):
        return "denial"
    if ((DIRECT.fullmatch(before) and re.fullmatch(r"(?:工具|服务|服務| tools?)?[。.!！]?", after, re.I))
            or (not before and PASSIVE.fullmatch(after))):
        return "denial"
    return kind


def adjacent(lines, number, tail):
    if tail.strip():
        return number, tail.strip()
    for i in range(number, min(len(lines), number+4)):
        if lines[i].strip():
            return i+1, lines[i].strip()
    return number, ""


def limited(text):
    text = re.sub(r"^(?:[-•*]|\d+[.)])\s*", "", text)
    return bool(EXCEPTION.match(text) or re.match(
        r"(?:the (?:only )?exception\b|this (?:applies only|is limited to|applies to [^.!?]{1,100} only)\b|仅适用于|此处不包括|不过)", text, re.I))


# Retain the limiting text itself, not a model-generated interpretation.
SCOPE_HEADING = re.compile(
    r"^(?:for (?:our |the )?(?:children|minors|visitors|users|residents|employees|applicants|customers|guests|members|logged[ -]out users)\b|"
    r"(?:before|after|without|with) (?:your )?consent\b|(?:if|when|unless) you\b|"
    r"(?:仅限|仅适用|针对|对于|在您|如果您|未成年人|儿童|未经同意|同意之前))[^。.!?！？]{0,120}[:：,，]$", re.I)
SCOPE_TAIL = re.compile(
    r"^(?:(?:this|that|the above)(?: rule| statement| restriction| policy)? "
    r"(?:only applies|is only (?:true|applicable)|(?:does not|doesn['’]t) apply|is subject to)\b|"
    r"(?:once|after|if|when|unless|provided that) (?:(?:you|a user|the user) (?:opt[ -]in|agree|consent|accept|allow|enable|give|grant)|consent|permission)\b|"
    r"(?:we (?:may |can )?(?:use|enable|load) (?:it|them) (?:if|when|after|once))\b|"
    r"(?:此|该|上述|以上).{0,16}(?:仅适用|只适用|不适用|除外)|仅限|除外|(?:如果您|若您)(?:同意|允许|授权|接受|启用)|经您同意|获得同意后)", re.I)


def scope_heading(lines, number):
    for index in range(number-2, max(-1, number-5), -1):
        text = lines[index].strip()
        if text:
            if SCOPE_HEADING.match(text):
                return index+1, text
            break
    return None


def extended_wording(quote, hit, topic):
    kind = direct_wording(quote, hit)
    if topic != "访问分析" or kind in ("mixed", "conditional", "possible", "denial"):
        return kind
    before, after = quote[:hit.start()], quote[hit.end():]
    if before.lower() == "no " and re.fullmatch(r" software is (?:used|enabled|loaded)[.!]?", after, re.I):
        return "denial"
    if not before and re.fullmatch(r" (?:tools|services) are (?:not|never) (?:used|enabled|loaded)[.!]?", after, re.I):
        return "denial"
    if (DIRECT.fullmatch(before) or re.fullmatch(
            r"we use no |we have never used |we (?:do not|don['’]t|never) use any |(?:our|this) (?:site|website) does not (?:use|load|enable) |(?:我们|本站|本网站)没有使用", before, re.I)):
        if re.fullmatch(r"(?: tools?| services?|工具|服务)?[。.!！]?", after, re.I):
            return "denial"
    return kind


def citations(text, topic, *, legacy=False, analytics=False, mark_partial=False, context=False):
    matches = []
    lines = text.splitlines()
    matcher = ANALYTICS51 if context == "5.1" else ANALYTICS50 if context == "5" else ANALYTICS32 if analytics == "3.2" else ANALYTICS
    if analytics and context in ("5.2", "5.3"):
        matcher = (MATCH53 if context == "5.3" else MATCH52)[topic]
    if not analytics:
        pattern = TOPICS[topic]
        if context in ("5", "5.1", "5.2", "5.3") and topic == "Cookie":
            pattern = r"(?<![a-z0-9_])cookies?(?![a-z0-9_])"
        matcher = re.compile(pattern, re.I)
    for number, line in enumerate(lines, 1):
        for part in re.finditer(r"[^。！？!?；;]+?(?:[。！？!?；;]|\.(?=\s|$)|$)", line):
            quote = part.group().strip()
            hit = matcher.search(quote)
            if not hit:
                continue
            offset = max(0, hit.start() - 90)
            denial = bool(DENIAL.search(quote) and not QUALIFIER.search(quote)
                          and hit.start() < 40 and len(quote) <= 100)
            matches.append(dict(line=number, start=part.start()+part.group().index(quote)+offset,
                                quote=quote[offset:hit.end()+100], denial=denial))
            if legacy:
                if len(matches) == 3:
                    return matches
                continue
            current = matches[-1]
            current["wording"] = direct_wording(quote, hit) if context else wording(quote, hit)
            if context in ("3.4", "5", "5.1", "5.2", "5.3"):
                current["wording"] = extended_wording(quote, hit, topic)
            if context and current["wording"] == "denial":
                tail = line[part.end():part.end()+512].strip()
                following = tail or (lines[number].strip() if number < len(lines) else "")
                ref_line = number if tail else number+1
                if context in ("3.4", "5", "5.1", "5.2", "5.3"):
                    ref_line, following = adjacent(lines, number, tail)
                exception = limited(following) if context in ("3.4", "5", "5.1", "5.2", "5.3") else EXCEPTION.match(following)
                if context in ("5", "5.1", "5.2", "5.3"):
                    exception = exception or SCOPE_TAIL.match(following)
                    if not exception and not line[:part.start()].strip():
                        heading = scope_heading(lines, number)
                        if heading:
                            ref_line, following = heading
                            exception = True
                if exception:
                    current["wording"] = "mixed"
                    current["exception"] = dict(line=ref_line,
                                                quote=following[:140], partial=len(following)>140)
            current["denial"] = current["wording"] == "denial"
            if mark_partial:
                current["partial"] = current["quote"] != quote
            if analytics:
                current.update(sentence=quote, partial=current["quote"] != quote)
                continue
            if len(matches) > 3:
                # Preserve the first counterexample even beyond the display limit.
                candidate = matches.pop()
                if not candidate["denial"] and all(ref["denial"] for ref in matches):
                    matches[-1] = candidate
            if len(matches) == 3 and not all(ref["denial"] for ref in matches):
                return matches
    return matches


# Keep category matches separate from first-party wording about a named vendor.
PROVIDERS = {
    "Google Analytics": r"Google Analytics|谷歌分析",
    "Microsoft Clarity": r"Microsoft Clarity",
    "Cloudflare Web Analytics": r"Cloudflare Web Analytics",
    "Plausible": r"Plausible Analytics|plausible\.io",
    "Amplitude": r"Amplitude",
    "PostHog": r"PostHog",
    "Segment": r"Twilio Segment|Segment\.com|Segment\.io|Segment Analytics",
}
VENDORS = {name: re.compile(r"(?<![a-z0-9])(?:" + pattern + r")(?![a-z0-9])", re.I)
           for name, pattern in PROVIDERS.items()}
ANALYTICS = re.compile(TOPICS["访问分析"] + "|" + "|".join(p.pattern for p in VENDORS.values()), re.I)


VENDORS32 = {**VENDORS, "Mixpanel": re.compile(r"\bMixpanel\b", re.I),
             "Heap": re.compile(r"\bHeap Analytics\b|\bheapanalytics\.com\b", re.I)}
ANALYTICS32 = re.compile(TOPICS["访问分析"] + "|" + "|".join(p.pattern for p in VENDORS32.values()), re.I)


# A named service outside our request catalog still limits a policy sentence.
VENDORS50 = {**VENDORS32, **{
    name: re.compile(r"(?<![a-z0-9])(?:" + pattern + r")(?![a-z0-9])", re.I)
    for name, pattern in {
        "Google Analytics": r"Google Analytics(?: 4)?|谷歌分析|GA4",
        "Umami": r"Umami(?: Analytics)?",
        "Adobe Analytics": r"Adobe Analytics",
        "Matomo": r"Matomo(?: Analytics)?",
        "Fathom": r"Fathom Analytics",
    }.items()
}}
ANALYTICS50 = re.compile("|".join(p.pattern for p in VENDORS50.values()) +
                         "|" + TOPICS["访问分析"] + r"|流量统计|網站分析|訪問統計", re.I)


VENDORS51 = {**VENDORS50, **{
    name: re.compile(r"(?<![a-z0-9])" + name + r"(?![a-z0-9])", re.I)
    for name in ("Hotjar", "Fullstory", "Mouseflow", "Crazy Egg", "Chartbeat", "Quantcast", "Comscore")
}}
ANALYTICS51 = re.compile(ANALYTICS50.pattern + "|" + "|".join(
    pattern.pattern for name, pattern in VENDORS51.items() if name not in VENDORS50), re.I)


AD_NAMES = {
    "Microsoft Xandr": r"Xandr|AppNexus", "Adobe Audience Manager": r"Adobe Audience Manager|Demdex",
    "Criteo": "Criteo", "The Trade Desk": "The Trade Desk", "Taboola": "Taboola",
    "Outbrain": "Outbrain", "Microsoft Advertising": r"Microsoft Advertising|Bing Ads|Microsoft UET",
    "Google Floodlight": r"(?:Google )?Floodlight", "Google Ads": r"Google Ads|DoubleClick",
    "Meta": r"Meta Pixel|Facebook Pixel", "Pinterest": r"Pinterest Tag|Pinterest Pixel",
    "TikTok": "TikTok Pixel", "LinkedIn": "LinkedIn Insight Tag",
}
VENDORS52 = {**VENDORS51, **{
    name: re.compile(r"(?<![a-z0-9])(?:" + pattern + r")(?![a-z0-9])", re.I)
    for name, pattern in {**AD_NAMES, "New Relic": "New Relic", "Optimizely": "Optimizely"}.items()
}}
NAMES52 = "|".join(pattern.pattern for pattern in VENDORS52.values())
MATCH52 = {topic: re.compile(NAMES52 + "|" + TOPICS[topic] +
           (r"|流量统计|網站分析|訪問統計" if topic == "访问分析" else ""), re.I)
           for topic in ("访问分析", "广告与衡量")}


VENDORS53 = VENDORS52.copy()
for name, _ in DOMAINS.values():
    name = ALIASES.get(name, name)
    VENDORS53.setdefault(name, re.compile(r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])", re.I))
EXTRA_NAMES = "|".join(p.pattern for n, p in VENDORS53.items() if n not in VENDORS52)
MATCH53 = {topic: re.compile(pattern.pattern + "|" + EXTRA_NAMES, re.I) for topic, pattern in MATCH52.items()}


def scoped_refs(text, service, context=False, expanded=False, topic="访问分析"):
    """Include generic analytics clauses, never another vendor's clause alone."""
    refs = []
    vendors = VENDORS51 if context == "5.1" else VENDORS50 if context == "5" else VENDORS32 if expanded else VENDORS
    matcher = ANALYTICS51 if context == "5.1" else ANALYTICS50 if context == "5" else ANALYTICS32 if expanded else ANALYTICS
    if context in ("5.2", "5.3"):
        vendors, matcher = (VENDORS53, MATCH53[topic]) if context == "5.3" else (VENDORS52, MATCH52[topic])
    for ref in citations(text, topic, analytics="3.2" if expanded else True, context=context):
        names = {name for name, pattern in vendors.items() if pattern.search(ref["sentence"])}
        if names and service not in names:
            continue
        sentence = ref.pop("sentence")
        if service in names and not vendors[service].search(ref["quote"]):
            hit = vendors[service].search(sentence)
            start = max(0, hit.start() - 90)
            ref["start"] += start - max(0, matcher.search(sentence).start() - 90)
            ref["quote"] = sentence[start:hit.end()+100]
        ref["scope"] = "named" if service in names else "category"
        if len(names) > 1 or ref["partial"]:
            ref.update(wording="scoped", denial=False)
        refs.append(ref)
    # A later exception must survive the three-quote display limit.
    refs.sort(key=lambda r: r["scope"] != "named")
    shown = refs[:3]
    if shown and all(r["denial"] for r in shown):
        other = next((r for r in refs[3:] if not r["denial"]), None)
        if other:
            shown[-1] = other
    return shown


def coverage(policy):
    if not policy.get("text", "").strip():
        return "missing"
    if policy.get("truncated") or policy.get("empty_pages"):
        return "partial"
    if policy.get("status") == "正文较短，可能仅为简介":
        return "short"
    return "extracted"


def match_confidence(row, refs, quality):
    """Strength of a policy-to-attempt match, never a probability of tracking."""
    if quality != "extracted" or not refs or not row.get("provider"):
        return "insufficient"
    if not row.get("event_requests") or any(
            ref.get("partial") or ref.get("exception") or
            ref.get("wording") in ("mixed", "conditional", "possible", "scoped") for ref in refs):
        return "limited"
    if len({ref["denial"] for ref in refs}) > 1:
        return "limited"
    return "strong" if any(ref.get("scope") == "named" for ref in refs) else "moderate"


def compare(report):
    policy = report["policy"]
    text = policy.get("text", "")
    modern = report.get("version", "").startswith(("3.", "4.", "5."))
    context = "3.4" if report.get("version", "").startswith(("3.4.", "3.5.", "3.6.", "3.7.", "3.8.", "3.9.", "4.", "5.")) else report.get("version", "").startswith(("3.1.", "3.2.", "3.3."))
    if context == "3.4":
        context = {"1.4.0": "5", "1.5.0": "5.1", "1.6.0": "5.2", "1.7.0": "5.3", "1.8.0": "5.3"}.get(
            report["services"].get("version"), context)
    source_quality = coverage(policy) if modern else None
    rows = []
    for host in report["services"]["hosts"]:
        topic = host["category"]
        if topic == "支付页面":
            topic = "支付组件"
        rows.append(dict(topic=topic, observed=host["host"], requests=host["request_indices"]))
        if modern and (topic == "访问分析" or host.get("endpoint_role") or (context in ("5.2", "5.3") and topic == "广告与衡量")):
            rows[-1].update(provider=host["service"], endpoint_role=host.get("endpoint_role"))
            if host.get("match_type") == "domain":
                rows[-1].update(match_type="domain", matched_host=host["matched_host"])
            if host.get("init_indices"):
                rows[-1]["init_requests"] = host["init_indices"]
            if host.get("event_indices"):
                rows[-1]["event_requests"] = host["event_indices"]
    if report["cookies"]:
        rows.append(dict(topic="Cookie", observed=f'{len(report["cookies"])} 项 Cookie',
                         cookies=list(range(len(report["cookies"])))))
    legacy = bool(re.fullmatch(r"(?:0\.\d+|1\.[0-7])\.\d+", report.get("version", "")))
    cache = {}

    def evidence(topic):
        if topic not in cache:
            cache[topic] = citations(text, topic, legacy=legacy, mark_partial=modern, context=context) if topic in TOPICS else []
        return cache[topic]

    if evidence("数据保留"):
        rows.append(dict(topic="数据保留", observed="浏览器无法观测服务器保存期限"))
    for row in rows:
        topic = row["topic"]
        if context in ("5.2", "5.3") and topic in MATCH52:
            key = (topic, row["provider"])
            if key not in cache:
                cache[key] = scoped_refs(text, row["provider"], context, True, topic)
            refs = cache[key]
        elif modern and topic == "访问分析":
            key = (topic, row["provider"])
            if key not in cache:
                cache[key] = scoped_refs(text, row["provider"], context, report["version"].startswith(("3.2.", "3.3.", "3.4.", "3.5.", "3.6.", "3.7.", "3.8.", "3.9.", "4.", "5.")))
            refs = cache[key]
        else:
            refs = evidence(topic)
        if topic == "数据保留":
            state = "无法验证"
        elif topic not in TOPICS:
            state = "服务未识别"
        elif not text:
            state = "无可用正文"
        elif not refs:
            state = "所分析文本未匹配"
        elif all(x["denial"] for x in refs):
            state = "潜在差异，需核实"
        else:
            state = "有相关表述"
        if modern:
            row["coverage"] = source_quality
            if state == "潜在差异，需核实" and row.get("endpoint_role") in ("asset", "sdk_api", "init"):
                state = "用途待核实"
            if state == "潜在差异，需核实" and row["coverage"] != "extracted":
                state = "原文覆盖不足"
        if context in ("5.2", "5.3") and (topic in MATCH52 or topic == "未识别"):
            row["match_confidence"] = match_confidence(row, refs, source_quality)
        row.update(status=state, citations=refs)
    if modern:
        version = {"5.3": "0.13.0", "5.2": "0.12.0", "5.1": "0.11.0", "5": "0.10.0", "3.4": "0.9.0"}.get(
            context, "0.8.0" if context else "0.7.0")
        return dict(version=version, coverage=source_quality, rows=rows,
                    limits="最多三处摘录。区分服务名称与通用分析描述，正文提取不保证完整。")
    if not legacy:
        return dict(version="0.6.0", rows=rows,
                    limits="每项最多引用三处。前三处均为直接否定时，优先保留后续不同表述。标签仅描述句式，请核对服务、用途和例外条件。")
    return dict(version="0.5.0", rows=rows,
                limits="同一主题不代表同一服务。请核查声明范围、同意条件与实际请求。每项最多引用前三处，否定识别仅覆盖简单句。")
