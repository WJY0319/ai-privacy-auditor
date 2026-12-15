"""Manual review prompts. Jurisdiction selection never establishes applicability."""
SOURCES = {
    "AU": ("澳大利亚 · APPs", "https://www.oaic.gov.au/privacy/australian-privacy-principles/read-the-australian-privacy-principles"),
    "EU": ("欧盟 · GDPR", "https://eur-lex.europa.eu/eli/reg/2016/679/oj/"),
    "CN": ("中国 · 个人信息保护法", "https://www.miit.gov.cn/jgsj/zfs/fl/art/2022/art_515a4b20c12f430eab54bb4f56d89f56.html"),
}
QUESTIONS = {
    "AU": [
        ("数据保留", "APP 11.2", "不再需要信息时，是否采取合理措施销毁或去标识化？有无法定留存要求或其他例外？"),
        ("共享", "APP 6.1–6.2", "披露是否符合原收集目的？若为其他目的，有何同意或例外依据？"),
        ("跨境传输", "APP 8.1–8.2", "是否向海外接收方披露个人信息？披露前采取了哪些合理措施，是否适用例外？"),
    ],
    "EU": [
        ("数据保留", "第 5(1)(e)、13(2)(a)、14(2)(a) 条", "保存多久才有必要？是否按适用场景告知期限或确定期限的标准？"),
        ("共享", "第 13(1)(e)、14(1)(e) 条", "有哪些个人数据接收方？适用的告知内容是否涵盖接收方或其类别？"),
        ("跨境传输", "第 44–49 条", "是否向第三国或国际组织传输？适用充分性决定、适当保障还是特定例外？"),
    ],
    "CN": [
        ("数据保留", "第 17、19 条", "是否按要求告知保存期限？期限是否为实现处理目的所必要的最短时间，或另有法律、行政法规规定？"),
        ("共享", "第 21、23 条", "属于委托处理还是向其他个人信息处理者提供？请分别核对合同监督、告知与单独同意的适用条件。"),
        ("跨境传输", "第 38–40 条", "是否向境外提供个人信息？请结合现行配套规定核对出境路径、告知、单独同意和豁免条件。"),
    ],
}


def review(policy, selected):
    groups = []
    for code in dict.fromkeys(selected):
        name, source = SOURCES[code]
        checks = []
        for topic, article, question in QUESTIONS[code]:
            refs = [i for i, x in enumerate(policy.get("excerpts", []))
                    if x["topic"] == topic or (topic == "共享" and x["topic"] == "第三方")]
            status = "有相关摘录" if refs else ("所分析文本未匹配" if policy.get("text") else "无可用正文")
            checks.append(dict(topic=topic, article=article, question=question,
                               status=status, excerpt_indices=refs))
        groups.append(dict(code=code, name=name, source=source, checks=checks))
    return dict(version="0.3.0", groups=groups,
                scope="所选法域仅用于人工复核。请先确认适用范围，跨站请求不能证明数据出境，关键词不能证明合规或违法。")
