# v3.1 validation · 2026-12-21

## Public pages

A manual macOS Chrome run used isolated browser contexts, GET/HEAD requests, no login, no consent clicks and no model calls. Each row describes one development observation. The original eight entries were visited twice, with the same candidate paths or failure categories. Two additional entries were checked once. No attempts were made to bypass access restrictions. The last language refinements were tested offline.

| Entry | Candidate or outcome | Extracted characters |
| --- | --- | ---: |
| www.python.org | [PSF notice](https://policies.python.org/python.org/Privacy-Notice/) | 3,017 |
| www.mozilla.org | [Website notice](https://www.mozilla.org/zh-CN/privacy/websites/) | 4,095 |
| www.w3.org | [Privacy policy](https://www.w3.org/policies/privacy/) | 5,187 |
| www.wikipedia.org | [Wikimedia policy](https://foundation.wikimedia.org/wiki/Policy:Privacy_policy/zh) | 14,863 |
| www.cnil.fr | [Personal data](https://www.cnil.fr/fr/donnees-personnelles) | 5,329 |
| www.bund.de | Entry returned HTTP 503 | — |
| www.rust-lang.org | [Rust Foundation policy](https://rustfoundation.org/policy/privacy-policy/) | 11,720 |
| www.djangoproject.com | No candidate link detected on the entry page | — |
| www.government.nl | [Privacy](https://www.government.nl/service/privacy) | 2,223 |
| www.garanteprivacy.it | Entry returned HTTP 403 | — |

Seven candidates yielded text. This measures access and extraction only. A linked foundation notice may have a different scope from the entry site. An unavailable page or an undetected link cannot establish an omission. Site content, geography, timing and language can change results. Reproduce on selected trusted sites with permission using `python -m benchmarks.sites https://www.python.org/`. Live runs are excluded from CI.

## Labelled rule evaluation

A link positive means a plausible general notice candidate. A wording positive means a direct, unqualified denial of analytics alongside a simulated analytics request attempt. The latter is a review prompt. The labels make no claim about actual tracking, consent validity or legal status.

Each task has 24 positives and 24 negatives across three author-labelled synthetic sets. FP rate = false positives / actual negatives. FN rate = false negatives / actual positives. Run the three modules with each checkout. For v3.0.1, copy the three benchmark modules only into that checkout.

| Task | v3.0.1 FP | v3.0.1 FN | v3.1.0 regression FP | v3.1.0 regression FN |
| --- | ---: | ---: | ---: | ---: |
| General link | 10/24 | 9/24 | 0/24 | 0/24 |
| Direct denial | 7/24 | 15/24 | 0/24 | 0/24 |

| Set | First-run link FP / FN | First-run denial FP / FN | Stage |
| --- | --- | --- | --- |
| quality31 · 48 | 6 / 3 | 2 / 6 | Original v3.0.1 |
| holdout31 · 24 | 2 / 3 | 2 / 2 | After first fixes |
| probes31 · 24 | 2 / 3 | 1 / 2 | After second fixes |

All three sets informed the final changes. The clean regression result cannot estimate real-world accuracy. The samples intentionally emphasize difficult wording. No independent external annotation or live-site ground truth was available. These checks do not evaluate the local LLM. Link discovery covers more languages than clause analysis. An exception far from the original sentence can still be missed. Source selection and scope require human review.

```sh
python -m benchmarks.quality31
python -m benchmarks.holdout31
python -m benchmarks.probes31
python -m unittest tests.test_quality31
```

## Report checks

The full report links numbered actions to their evidence and records the source host, rule versions and extracted text digest when available. The digest lets the reviewer compare the supplied text with the JSON record. It cannot establish who published the text. Task numbers are report-local. The executive-only option omits the evidence appendix. English and Chinese simulated reviews were rendered and inspected, along with a two-page source PDF and an executive-only export.

## 中文说明

10 个公开站点中有 7 个提取到候选正文，2 个访问失败，1 个入口未发现链接。该结果不能用来计算合规率或真实误报率。96 条人工构造样本分别评价政策链接选择和直接否定识别。第二、第三批首次运行分别发现 9 和 8 个错误，后续均参与调试。最终回归全部通过，仍需对新网站和长距离例外进行人工复核。
