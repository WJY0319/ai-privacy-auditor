"""Offline research only. Supply local archives, never fetch pages or execute their scripts."""
import argparse
import asyncio
from collections import Counter
import hashlib
import html
import json
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.async_api import async_playwright, Error
from auditor.scan import browser_options, policy_body
from auditor.services import classify, VERSION

SNAPSHOT = json.loads(Path(__file__).with_suffix(".sha256.json").read_bytes())
OPP = "305ccb1dddaaab5e12f49decf8b132844eb7fd31fce284650d77213e5d3e37e2"
DEV = """google-analytics.com hotjar.com mixpanel.com clarity.ms amplitude.com segment.io
plausible.io matomo.cloud fullstory.com mouseflow.com jsdelivr.net gstatic.com bootstrapcdn.com
fontawesome.com unpkg.com typekit.net gravatar.com cookielaw.org""".split()
HOLDOUT = """heapanalytics.com posthog.com segment.com crazyegg.com quantserve.com chartbeat.com
scorecardresearch.com doubleclick.net googleadservices.com mxpnl.com cdnjs.com cloudfront.net
cloudflare.com jquery.com cookiebot.com bootstrap.com fonts.net fastly.net""".split()


FRESH = """adnxs.com demdex.net criteo.com adsrvr.org taboola.com outbrain.com bing.com smartlook.com newrelic.com optimizely.com googlesyndication.com doubleclick.com googleapis.com cloudflareinsights.com cloudflare.net cdninstagram.com fontawesome.io wp.com twimg.com akamaized.net cookiebot.eu onetrust.com discordapp.com""".split()


def ratio(a, b):
    return round(a / b, 4) if b else None


def label(categories):
    tags = set(categories)
    positive = bool(tags & {"Analytics", "Advertising", "Audience Measurement", "Session Replay"})
    negative = bool(tags & {"CDN", "Non-Tracking", "Consent Management Platform"})
    return positive if positive != negative else None


def score(samples, version, families=None):
    counts = Counter()
    predictions = {}
    for host, expected in samples.items():
        row = classify([dict(host=host, count=1)], version)["hosts"][0]
        detected = row["category"] in ("访问分析", "广告与衡量")
        key = families[host] if families else host
        previous, truth = predictions.get(key, (False, expected))
        if truth != expected:
            raise ValueError("Conflicting labels")
        predictions[key] = previous or detected, expected
    for detected, expected in predictions.values():
        counts[("t" if detected == expected else "f") + ("p" if detected else "n")] += 1
    tp, tn, fp, fn = (counts[k] for k in ("tp", "tn", "fp", "fn"))
    return dict(tp=tp, tn=tn, fp=fp, fn=fn, recall=ratio(tp, tp+fn),
                fpr=ratio(fp, fp+tn), fnr=ratio(fn, fn+tp), precision=ratio(tp, tp+fp))


def verified(path, manifest=SNAPSHOT):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest.get(path.name):
        raise ValueError(f"Snapshot changed: {path.name}")
    return json.loads(raw)


def radar(root, domains, regions, manifest=SNAPSHOT, baseline="1.4.0"):
    samples, missing, skipped, families = {}, [], [], {}
    for region in regions:
        for domain in domains:
            path = root / f"{region}-{domain}.json"
            if not path.exists() and path.name not in manifest:
                missing.append(path.name)
                continue
            data = verified(path, manifest)
            if data["domain"] != domain or "DuckDuckGo-"+region not in data["source"]:
                raise ValueError(path.name)
            expected = label(data["categories"])
            if expected is None or not data["subdomains"]:
                skipped.append(path.name)
                continue
            for prefix in data["subdomains"]:
                host = prefix + "." + domain if prefix else domain
                families[host] = domain
                if samples.setdefault(host, expected) != expected:
                    raise ValueError("Conflicting regional labels")
    return dict(missing=missing, excluded=skipped, hosts=len(samples),
                families={v: score(samples, v, families) for v in (baseline, VERSION)},
                scores={v: score(samples, v) for v in (baseline, VERSION)})


def shingles(text):
    words = re.findall("[a-z0-9]+", text.lower())
    return Counter(zip(words, words[1:], words[2:], words[3:], words[4:]))


def coverage(reference, result):
    truth, observed = shingles(reference), shingles(result[:50000])
    common = sum((truth & observed).values())
    return (common / truth.total() if truth else None,
            common / observed.total() if observed else None)


async def policies(path, *, baseline_script=None):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != OPP:
            raise ValueError("Unexpected OPP archive")
    counts = Counter()
    with ZipFile(path) as archive:
        def index(kind):
            return {m[1]: name for name in archive.namelist() if
                    (m := re.fullmatch(r"OPP-115/"+kind+r"_policies/(\d+)_[^/]+\.html", name))}
        originals, refs = index("original"), index("sanitized")
        # Same publisher, mismatched numeric prefix in this pinned archive.
        refs["955"] = refs.pop("995")
        if len(originals) != 114 or not originals.keys() <= refs.keys():
            raise ValueError("Unpaired HTML")
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(**browser_options(), chromium_sandbox=True)
            ctx = await browser.new_context(java_script_enabled=False, offline=True, service_workers="block")
            await ctx.route("**/*", lambda route: route.abort())
            for key, name in originals.items():
                raw = archive.read(name).decode("utf-8", "replace")
                cleaned = archive.read(refs[key]).decode("utf-8", "replace")
                reference = html.unescape(re.sub("<[^>]*>", " ", cleaned))
                page = await ctx.new_page()
                try:
                    await page.set_content("""<meta http-equiv="Content-Security-Policy"
                        content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">""" + raw,
                                           wait_until="domcontentloaded", timeout=5000)
                    body, _, _ = await policy_body(page)
                    recall, precision = coverage(reference, body)
                    if baseline_script:
                        parts = await page.evaluate(baseline_script)
                        old = "\n".join(filter(None, [parts["visible"], *parts["sections"]]))
                        before, purity = coverage(reference, old)
                        counts["changed"] += old != body
                        counts["lost_coverage"] += (before or 0) >= .90 > (recall or 0)
                        counts["lost_clean"] += ((before or 0) >= .90 and (purity or 0) >= .80 and
                                                 ((recall or 0) < .90 or (precision or 0) < .80))
                        counts["recall_declined"] += (recall or 0) < (before or 0)
                    counts["extracted"] += bool(body.strip())
                    counts["retained"] += (recall or 0) >= .90
                    counts["clean"] += (recall or 0) >= .90 and (precision or 0) >= .80
                except (ValueError, Error) as exc:
                    counts[type(exc).__name__] += 1
                finally:
                    await page.close()
            await browser.close()
    return dict(html=len(originals), excluded_pdf=1, **counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("set", choices=["policy", "dev", "holdout", "fresh", "regional"])
    args = parser.parse_args()
    if args.set == "policy":
        print(json.dumps(asyncio.run(policies(args.root / "opp.zip"))))
    else:
        families = {"dev": DEV, "holdout": HOLDOUT, "fresh": FRESH}.get(args.set)
        if args.set == "regional":
            def prefixes(region):
                path = args.root / f"{region}-doubleclick.net.json"
                return set(verified(path)["subdomains"])
            unseen = (prefixes("GB") | prefixes("CA")) - prefixes("AU") - prefixes("US")
            sample = {prefix+".doubleclick.net": True for prefix in unseen
                      if re.fullmatch(r"[0-9]+[.]fls", prefix)}
            print(json.dumps(score(sample, VERSION)))
            raise SystemExit
        for regions in (["AU"], ["US"], ["AU", "US"]):
            print("+".join(regions), json.dumps(radar(args.root, families, regions)))
