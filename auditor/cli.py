"""Local scans, offline comparisons and review signals for automation."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

import yaml
from fastapi import HTTPException
from playwright.async_api import Error

from . import __version__
from .app import finish
from .history import changes
from .scan import scan

CHECKS = ("new_third_party", "new_cookie", "policy_changed")
DOMAIN = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9-]{2,63}")


class RulesLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        if len(result) != len(node.value):
            raise ValueError("Duplicate rule key")
        return result


def rules(path):
    config = yaml.load(path.read_text(encoding="utf-8"), Loader=RulesLoader) if path else {}
    if not isinstance(config, dict) or config.keys() - {"allowed_domains", "checks"}:
        raise ValueError("Invalid configuration keys")
    domains, checks = config.get("allowed_domains", []), config.get("checks", {})
    if not isinstance(domains, list) or any(not isinstance(x, str) or not DOMAIN.fullmatch(x.lower()) for x in domains):
        raise ValueError("Use exact hostnames without URLs or wildcards")
    if not isinstance(checks, dict) or checks.keys() - set(CHECKS) or any(type(x) is not bool for x in checks.values()):
        raise ValueError("Invalid checks. Use true or false")
    return {x.lower() for x in domains}, {key: checks.get(key, True) for key in CHECKS}


def read_report(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or not isinstance(data.get("version"), str)
            or not isinstance(data.get("policy"), dict) or type(data.get("demo")) is not bool
            or not isinstance(data.get("third_party_attempts"), list) or not isinstance(data.get("cookies"), list)
            or (data.get("mode") != "pdf" and not data.get("final_host"))):
        raise ValueError("Expected an exported review JSON")
    return data


def evaluate(report, baseline, config):
    allowed, checks = config
    delta = changes(baseline, report) if baseline else None
    hosts = {r["host"] for r in report["third_party_attempts"]}
    new = set(delta["hosts"]["added"]) if delta and not delta["pdf"] else set()
    cookies = delta["cookies"]["added"] if delta and not delta["pdf"] else []
    state = "missing" if not report["policy"].get("text") else "initial"
    if delta:
        if not delta["available"]:
            state = "missing"
        elif delta["partial"] or delta["sources"][0] != delta["sources"][1]:
            state = "incomplete"
        else:
            state = "changed" if delta["count"] else "unchanged"
    alerts = []
    if checks["new_third_party"] and new - allowed:
        alerts.append("new_third_party")
    if checks["new_cookie"] and cookies:
        alerts.append("new_cookie")
    if checks["policy_changed"] and state == "changed":
        alerts.append("policy_changed")
    return dict(schema=1, baseline=bool(baseline), policy=state, host_count=len(hosts),
                cookie_count=len(report["cookies"]), review_hosts=sorted(new-allowed),
                review=alerts, checks=checks, allowed_domains=sorted(allowed), changes=delta)


def markdown(result):
    lines = ["## AI Privacy Auditor " + __version__, "",
             "Baseline comparison" if result["baseline"] else "Initial review (no baseline)",
             "", f"- Cross-site hosts · {result['host_count']}",
             f"- Cookies · {result['cookie_count']}", "- Policy text · " + result["policy"]]
    delta = result["changes"]
    if delta:
        if delta["available"]:
            lines.append(f"- Changed text lines · {delta['count']}")
        if not delta["pdf"]:
            for key in ("hosts", "cookies"):
                group = delta[key]
                lines.append(f"- {key.title()} · {len(group['added'])} newly observed, {len(group['absent'])} absent this time")
            lines.append(f"- New hosts outside allowlist · {len(result['review_hosts'])}")
    lines.extend(["", "Review signals · " + (", ".join(result["review"]) or "none"),
                  "", "Observations require human review. Missing or incomplete text cannot establish stability.",
                  "Cookie comparisons include metadata. No legal conclusion is drawn.", ""])
    return "\n".join(lines)


def write(path, body):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        try:
            tmp.write(body)
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="privacy-auditor", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    visit = commands.add_parser("scan", help="Visit an authorized public URL or run an offline demo")
    visit.add_argument("url", nargs="?")
    visit.add_argument("--demo", choices=["original", "revised"])
    visit.add_argument("--policy-url", default="")
    visit.add_argument("--baseline", type=Path)
    compare = commands.add_parser("compare", help="Compare two exported reports offline")
    compare.add_argument("baseline", type=Path)
    compare.add_argument("current", type=Path)
    for cmd in (visit, compare):
        cmd.add_argument("--config", type=Path)
        cmd.add_argument("--out", type=Path, default=Path("reports/latest"))
        cmd.add_argument("--fail-on-change", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.fail_on_change and not args.baseline:
            raise ValueError("--fail-on-change requires a baseline")
        config = rules(args.config)
        target = args.out / "report.json"
        summary = args.out / "summary.md"
        for source in (args.config, args.baseline, getattr(args,"current",None)):
            if source and source.resolve() in (target.resolve(), summary.resolve()):
                raise ValueError("Use a separate output folder to protect the input")
        baseline = read_report(args.baseline) if args.baseline else None
        if args.command == "scan":
            if bool(args.url) == bool(args.demo) or (args.demo and args.policy_url):
                raise ValueError("Specify one public URL or --demo original/revised")
            task = scan(args.url or "", bool(args.demo), "en", args.policy_url, args.demo == "revised")
            report = finish(asyncio.run(asyncio.wait_for(task, 65)), ["AU","EU","CN"])
        else:
            report = read_report(args.current)
        result = evaluate(report, baseline, config)
        report["automation"] = result
        body = markdown(result)
        write(target, json.dumps(report, ensure_ascii=False, indent=2)+"\n")
        write(summary, body)
        print(body)
        if args.fail_on_change:
            if result["checks"]["policy_changed"] and result["policy"] in ("missing","incomplete"):
                return 2
            if result["review"]:
                return 1
        return 0
    except ValueError as exc:
        if type(exc) is ValueError and str(exc).startswith(("Use ", "Invalid ", "Expected ", "Duplicate ", "Specify ", "--fail-on-change")):
            print(str(exc), file=sys.stderr)
        else:
            print("Invalid report or inaccessible public page. Check the input.", file=sys.stderr)
    except HTTPException:
        print("Incompatible reports. Check host and source type.", file=sys.stderr)
    except (OSError, Error, TypeError, KeyError, AttributeError, yaml.YAMLError, RecursionError):
        print("Review failed. Check inputs, baseline, rules, Chrome and output paths.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
