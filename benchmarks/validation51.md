# Offline accuracy review · 29 December 2026

No customer sites were authorized. These measurements use separate public archives. They cannot establish which policy applies to a live page, whether a request was delivered, or whether a discrepancy or legal breach occurred. No live website success rate or finding-level false-positive rate is available.

## Policy extraction

We compared the production policy reader against the cleaned text in [OPP-115](https://usableprivacy.org/static/data/OPP-115_v1_0.zip), using local Chrome with scripts, network and service workers disabled. All 114 original HTML documents produced text. One PDF was excluded. The archive uses IDs 955 and 995 for the same Mohegan Sun document.

| Cumulative criterion | Documents | Rate |
| --- | ---: | ---: |
| Nonempty text | 114/114 | 100% |
| At least 90% of reference word sequences recovered | 109/114 | 95.6% |
| Also at least 80% of extracted sequences present in reference | 75/114 | 65.8% |

Compare overlapping five-word sequences with multiplicity, normalized to lowercase ASCII letters and digits, using the first 50,000 extracted characters. Thresholds are working definitions. The 34 documents in the middle group contain substantial extra or different text. The five below the recovery threshold need separate inspection. A trial navigation filter did not improve these counts and was discarded. These historical English documents omit link discovery, current JavaScript, external styles and access failures. They are not an Australian policy sample.

Research reference: Wilson et al., [The Creation and Analysis of a Website Privacy Policy Corpus](https://aclanthology.org/P16-1126/), ACL 2016. The archive is separate from the project license. Respect its research terms. No policy text, annotation files or third-party datasets are bundled.

## Service coverage

The [Tracker Radar](https://github.com/duckduckgo/tracker-radar) regions are crawl datasets, not publisher nationalities. We selected domain lists manually. They are disjoint by root domain, not necessarily by corporate owner. A positive reference has Analytics, Advertising, Audience Measurement or Session Replay. Controls have CDN, Non-Tracking or Consent Management Platform. Exclude conflicts, neither label, missing files and empty subdomain lists. These are proxy labels inherited from the parent domain. They cannot establish individual host purpose. We count analytics or advertising classifications, regardless of provider name. Unknown counts as a miss on positives. On controls it means no alert, not verified safety.

Primary unit is a root domain with at least one recognized listed host. AU and US results are deduplicated. Recall = TP/(TP+FN), miss rate = FN/(TP+FN), false-positive rate = FP/(FP+TN). Empty denominators remain undefined.

| Group | Catalog | Positive roots identified | Missed | Controls flagged | Positive hosts identified |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | 1.4 | 4/7 | 3 | 0/8 | 7/42 |
| Development | 1.5 | 7/7 | 0 | 0/8 | 15/42 |
| First holdout before fixes | 1.4 | 5/9 | 4 | 0/3 | 6/2,806 |
| Same set after tuning | 1.5 | 9/9 | 0 | 0/3 | 2,773/2,806 |
| Separate fresh roots, AU | both | 1/10 | 9 | 0/3 | 2/1,010 |
| Separate fresh roots, US | both | 1/10 | 9 | 0/3 | 2/9,092 |
| Separate fresh roots, combined | both | 1/10 | 9 | 0/3 | 2/9,940 |

The fresh sample has **10% root recall and 90% misses**. Its 0/3 control result is too small to support a low false-positive claim. Only 13 of the 23 candidate roots had usable labels and observed hosts. Across 46 region files, 9 were unavailable and 11 excluded. Host controls had 0/46 flags. The raw host recall of 0.02% is dominated by many subdomains of a small number of services. Neither unit measures the fraction of website visits covered. The first holdout is now a regression set. Keep the fresh set out of tuning until another independent set has been reserved.

The first holdout exposed numeric [Floodlight hosts](https://support.google.com/campaignmanager/answer/2837696). Of the 2,767 additional positive hosts recognized there, 2,762 came from this single pattern. A separate UK/Canada check found 154 previously unseen numeric hosts, all recognized. This checks the format only. Lookalikes are tested separately. Scripts and unverified endpoints cannot by themselves trigger a denial discrepancy. The catalog links to each provider reference. Older saved reports retain their original classification rules.

## Reproduction

Use a local directory outside source control. Put the original archive there as `opp.zip`. For domain checks, the [manifest](archive51.sha256.json) lists expected files and hashes. Each `AU-name.json` corresponds to `domains/AU/name.json` in Tracker Radar, likewise US, GB and CA. Upstream files change. A mismatch requires a new dated evaluation. The benchmark never downloads files.

```sh
python -m benchmarks.archive51 /path/to/data policy
python -m benchmarks.archive51 /path/to/data dev
python -m benchmarks.archive51 /path/to/data holdout
python -m benchmarks.archive51 /path/to/data fresh
python -m benchmarks.archive51 /path/to/data regional
python -m unittest tests.test_archive51
```

For future authorized visits, freeze permitted pages, dates, region and consent state before running. Independently record the applicable notice, expected passages, device-visible service hosts and confidence before viewing auditor output. Count blocked visits separately and include them in the end-to-end denominator. Resolve uncertain labels separately. Keep raw evidence local and publish only reviewed aggregates.
