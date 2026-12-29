# Evidence quality review · 29 December 2026

All tests used local data. No customer website was visited. See the [previous protocol](validation51.md) for data sources, research terms, labels and thresholds. Neither service recognition nor a strong wording match establishes actual delivery, consent status or a legal breach.

## Policy extraction

The [OPP-115](https://aclanthology.org/P16-1126/) historical HTML set is now a regression set. With scripts and networking disabled, 114/114 produced text and 109/114 retained at least 90% of reference sequences in both runs. The count also reaching 80% text precision rose from 75 to 79 (65.8% to 69.3%). Across 50 changed documents, none crossed either pass threshold downward. One lost 0.94 percentage points of sequence recall. These are English archive results, excluding discovery and current site behavior.

The fallback reader trims short standalone links only at the edges of long documents lacking a main content landmark. It preserves named fragment links, common privacy and rights terms, in-body links and collapsed content. Other languages or unusual menus can still lose useful links. Verify the source before accepting extracted text.

## Recognition

The previous fresh set became development data after reserving 29 separate parent domains. Catalog 1.6 adds 27 specific hostnames across 13 providers. A shared SDK such as connect.facebook.net is labeled as a tag loader. No arbitrary customer subdomains are attributed by suffix.

| AU + US, deduplicated | 1.5 | 1.6 |
| --- | ---: | ---: |
| Previous set, positive parents recognized | 1/10 | 10/10 |
| Previous set, positive hosts recognized | 2/9,940 | 23/9,940 |
| Previous set, control parents flagged | 0/3 | 0/3 |
| Reserved set, positive parents recognized | 0/12 | 1/12 |
| Reserved set, control parents flagged | 0/6 | 1/6 |
| Reserved set, positive hosts recognized | 0/1,015 | 2/1,015 |
| Reserved set, control hosts flagged | 0/131 | 1/131 |

13 regional files were unavailable and 10 excluded by the original method. Australia alone had 1/12 positive roots recognized and 1/5 controls flagged. US results were 1/12 and 1/6. The combined parent-level proxy recall is 8.3%, miss rate 91.7%, and false-positive rate 16.7%. These hand-selected roots have few controls and many tenant hosts. A parent counts once if any child matches. The numbers do not estimate performance on website visits.

The control hit is ct.pinterest.com. [Pinterest documents tag requests on that hostname](https://help.pinterest.com/en/business/article/pinterest-tag-parameters-and-cookies) while the regional parent profile lists social sharing, CDN and embedded content. Retain the disagreement in the score. The report treats the purpose as unverified. Independent host-level review is needed before attributing error to either source.

## Reproduce

Use local files named as in the [snapshot manifest](archive52.sha256.json), following the previous protocol. The regional inputs are from [Tracker Radar](https://github.com/duckduckgo/tracker-radar). Keep datasets separate from the software. The comparison reader uses a trusted local copy of the earlier body.js only for the paired research run.

```sh
python -m benchmarks.archive52 /path/to/radar52 reserved
python -m benchmarks.archive52 /path/to/radar51 previous
python -m benchmarks.archive51 /path/to/radar51 policy
python -m unittest tests.test_evidence52
```

Confidence describes the connection between a policy passage and an observation. It is a deterministic evidence grade, without statistical calibration. Generic language, conditions, missing text, unverified roles and asset-only loads limit what can be concluded. Prior catalogs replay with their original comparison rules.
