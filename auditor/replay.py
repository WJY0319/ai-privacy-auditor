"""Compare a saved report against the local rules without visiting the site."""
import argparse
import asyncio
import json
from pathlib import Path

from .signals import purpose
from .policy import analyze
from .brief import overview
from .compare import compare
from .services import classify
from .frameworks import review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--pdf", type=Path, help="Verify original file, page map and extracted text")
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        from .multipage import consistency
        for item in report.get("pages", []):
            if item.get("error") and "report" not in item:
                continue
            child = item["report"]
            policy = child["policy"]
            if (child["version"] != report.get("supplement", {}).get("original_version", report["version"]) or item["consistency"] != consistency(report, child)
                    or child["services"]["version"] != report["services"]["version"]
                    or child["services"] != classify(child["third_party_attempts"], child["services"]["version"])
                    or any(c["purpose_hint"] != purpose(c["name"]) for c in child["cookies"])
                    or child["comparison"] != compare(child) or child["overview"] != overview(child)
                    or child["legal_review"] != review(policy, [g["code"] for g in child["legal_review"]["groups"]])
                    or ("text" in policy and any(policy.get(k) != v for k, v in analyze(policy["text"]).items()))):
                parser.error("附加页面证据无法复现")
        if report.get("version") in ("2.1.0", "2.2.0", "2.3.0", "2.4.0", "2.5.0", "2.6.0", "2.7.0", "2.8.0", "2.8.1", "2.9.0", "3.0.0", "3.0.1", "3.1.0", "3.2.0", "3.3.0", "3.4.0", "3.5.0", "3.6.0", "3.7.0", "3.8.0", "3.9.0", "3.9.1", "4.0.0", "4.1.0", "4.2.0", "4.3.0", "4.4.0", "4.5.0", "4.6.0", "4.7.0", "4.8.0", "4.9.0", "5.0.0", "5.0.1"):
            for cookie in report["cookies"]:
                if cookie.get("purpose_hint") != purpose(cookie["name"], legacy=report["version"] not in ("3.2.0", "3.3.0", "3.4.0", "3.5.0", "3.6.0", "3.7.0", "3.8.0", "3.9.0", "3.9.1", "4.0.0", "4.1.0", "4.2.0", "4.3.0", "4.4.0", "4.5.0", "4.6.0", "4.7.0", "4.8.0", "4.9.0", "5.0.0", "5.0.1")):
                    parser.error("Cookie 用途提示无法复现")
        if report.get("version") in ("3.0.0", "3.0.1", "3.1.0", "3.2.0", "3.3.0", "3.4.0", "3.5.0", "3.6.0", "3.7.0", "3.8.0", "3.9.0", "3.9.1", "4.0.0", "4.1.0", "4.2.0", "4.3.0", "4.4.0", "4.5.0", "4.6.0", "4.7.0", "4.8.0", "4.9.0", "5.0.0", "5.0.1"):
            versions = ("1.2.0",) if report["version"] in ("3.0.0", "3.0.1", "3.1.0") else ("1.3.0",)
            if report["version"] in ("5.0.0", "5.0.1"):
                versions = ("1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0", "1.8.0")
            if report["services"]["version"] not in versions or "comparison" not in report or "legal_review" not in report:
                parser.error("报告缺少版本对应的证据或复核记录")
        if "services" in report:
            if classify(report["third_party_attempts"], report["services"]["version"]) != report["services"]:
                parser.error("第三方服务分类无法复现")
            print("第三方服务分类与请求记录一致。")
        if "comparison" in report or report.get("version") in ("0.7.0", "0.8.0", "0.9.0", "1.0.0", "1.1.0"):
            if report["comparison"] != compare(report):
                parser.error("交叉分析无法复现")
            print("交叉分析与证据一致。")
            if report.get("version") in ("3.0.0", "3.0.1", "3.1.0", "3.2.0", "3.3.0", "3.4.0", "3.5.0", "3.6.0", "3.7.0", "3.8.0", "3.9.0", "3.9.1", "4.0.0", "4.1.0", "4.2.0", "4.3.0", "4.4.0", "4.5.0", "4.6.0", "4.7.0", "4.8.0", "4.9.0", "5.0.0", "5.0.1"):
                print("仅核实本地数据一致性，未独立验证来源真实性或请求是否送达。")
        if report.get("version") in ("1.2.0", "1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0", "1.8.0", "1.9.0", "1.10.2", "2.0.0", "2.1.0", "2.2.0", "2.3.0", "2.4.0", "2.5.0", "2.6.0", "2.7.0", "2.8.0", "2.8.1", "2.9.0", "3.0.0", "3.0.1", "3.1.0", "3.2.0", "3.3.0", "3.4.0", "3.5.0", "3.6.0", "3.7.0", "3.8.0", "3.9.0", "3.9.1", "4.0.0", "4.1.0", "4.2.0", "4.3.0", "4.4.0", "4.5.0", "4.6.0", "4.7.0", "4.8.0", "4.9.0", "5.0.0", "5.0.1") and report.get("overview") != overview(report):
            parser.error("摘要与原文不一致")
        policy = report["policy"]
        if args.pdf:
            from .pdf import read_pdf, MAX_BYTES
            with args.pdf.open("rb") as source:
                original = asyncio.run(read_pdf(source.read(MAX_BYTES + 1)))
            if original != policy:
                parser.error("PDF 原件或页码与报告不一致")
            print("PDF 原件摘要、页码和正文一致。")
        if "legal_review" in report:
            saved = report["legal_review"]
            if saved != review(policy, [g["code"] for g in saved["groups"]]):
                parser.error("法域清单无法复现")
        if "services" in report and "text" not in policy and policy.get("status") in (
                "未发现候选链接", "候选页读取失败或被拦截"):
            print("没有政策正文，跳过文本分析。")
            return
        body = policy["text"]
        if not isinstance(body, str):
            raise ValueError
    except (OSError, ValueError, AttributeError, TypeError, KeyError):
        parser.error("无法读取报告或报告缺少政策正文")
    changed = [k for k, v in analyze(body).items() if policy.get(k) != v]
    if changed:
        parser.error("以下字段无法复现：" + ", ".join(changed))
    print("正文摘要、规则版本、命中行数和摘录一致。")


if __name__ == "__main__":
    main()
