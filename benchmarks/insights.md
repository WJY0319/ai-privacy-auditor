# Local review checks · v3.0.0

We ran Qwen3 4B via local Ollama with temperature zero, once per version and excerpt. The 20 synthetic development cases exercise bilingual negation, consent conditions, mixed statements, headings and control cases. The v2.9.0 and v3.0.0 runs use the same cases. Results include the prompt and the deterministic review gate.

| Set | Application | Correct stance | Incorrect suggestion | Clear case deferred | Required manual review retained |
|---|---|---:|---:|---:|---:|
| Development (20) | 2.9.0 | 4 | 0 | 7 | 9/9 |
| Development (20) | 3.0.0 | 11 | 0 | 0 | 9/9 |
| Existing regression set (12) | 3.0.0 | 8 | 0 | 0 | 4/4 |

The measured gain was fewer unnecessary deferrals. Neither run made an incorrect suggestion on the 20-item development set. These are author-labelled regression cases. They do not estimate performance on real notices, focus selection accuracy, vendor detection accuracy or legal compliance. The existing 12 cases were available during development. Different model builds can give different results.

Run from the repository root with an existing local Ollama model. For the baseline, use the v2.9.0 checkout with only the new benchmarks/review30.py copied into its benchmarks directory.

```sh
python -m benchmarks.review30 qwen3:4b
python -m benchmarks.holdout26 qwen3:4b
python -m unittest tests.test_review30
```

中文说明：20 条开发样本中有 11 条明确表述及 9 条需人工判断的内容。明确表述中正确给出建议的数量从 4 增至 11，两次错误建议均为 0。额外 12 条为已有回归样本。样本量小，结果不可外推为真实网站准确率。

## Endpoint references and scope

The 1.2.0 catalog uses exact host names from [Amplitude event API](https://www.amplitude.com/docs/apis/analytics/http-v2), [Amplitude script delivery](https://amplitude.com/docs/zoning-insights/instrumentation), [PostHog SDK domains](https://posthog.com/docs/advanced/content-security-policy) and [Segment CDN and API](https://www.twilio.com/docs/segment/connections/sources/catalog/libraries/website/javascript/custom-proxy). Unknown hosts, custom proxies and lookalike suffixes receive no inferred provider. Matching a provider name in text does not establish that it applies to the observed request. Generic terms can still be ambiguous.

Replay locally with `python -m auditor.replay report.json`. Replay checks consistency of derived fields against the saved evidence. It cannot authenticate the original publisher, demonstrate network delivery or confirm server deletion.

# Local review checks · v2.6.0

These runs measure the stance **after** the application's evidence checks. They do not measure legal accuracy, model focus accuracy or real-site performance. All examples are author-labelled synthetic text, with no independent adjudication.

Run locally with an installed Ollama model. Repeat with `qwen2.5:1.5b` for the lighter model.

```sh
python -m benchmarks.insights qwen3:4b
python -m benchmarks.holdout26 qwen3:4b
```

The development set includes the original eight items and sixteen additional cases. The same 24 items were run against both versions on an Apple M1 Pro with local Ollama, temperature zero. Rules were tuned on this set. For the baseline, run the current benchmark files with the v2.5.0 auditor package.

| Set | Version | Model | Correct suggestions | Incorrect suggestions | Clear cases deferred | Expected deferrals honored |
|---|---|---|---:|---:|---:|---:|
| Development (24) | 2.5 | Qwen3 4B | 11 | 1 | 4 | 8/9 |
| Development (24) | 2.6 | Qwen3 4B | 14 | 0 | 1 | 9/9 |
| Development (24) | 2.5 | Qwen2.5 1.5B | 9 | 3 | 6 | 6/9 |
| Development (24) | 2.6 | Qwen2.5 1.5B | 11 | 0 | 4 | 9/9 |
| Additional (12) | 2.6 | Qwen3 4B | 8 | 0 | 0 | 4/4 |
| Additional (12) | 2.6 | Qwen2.5 1.5B | 6 | 0 | 2 | 4/4 |

The additional twelve cases were written after the checks were fixed. The smaller model deferred both consent conditions. An incorrect suggestion includes any stance on an item labelled for manual review. A deferral preserves the source for a person to read. The new checks do not resolve all negation scopes or distinguish every heading from a full sentence.

中文说明 · 24 条开发样本包含 15 条明确表述和 9 条应转人工的内容。两款模型都减少了错误建议。另用 12 条未参与调试的新样本验证，轻量模型把两条明确的同意条件转交人工。样本由项目作者编写和标注，不能推算真实网站准确率或合规性。

## Historical check · v2.4.0

The following eight-item results use the benchmark at tag v2.4.0.

# Local model check · 2026-12-18

Run with an existing local Ollama service using installed models only.

```sh
python -m benchmarks.insights qwen3:4b
python -m benchmarks.insights qwen2.5:1.5b
```

The eight synthetic English and Chinese excerpts include six clear statements, one possibility and one mixed statement. Output columns contain the model, original text, expected stance, returned stance, focus and decision. None means manual review.

| Model | Clear statements accepted with expected stance | Clear statements deferred | Ambiguous statements deferred |
|---|---:|---:|---:|
| qwen3:4b | 6 | 0 | 2 |
| qwen2.5:1.5b | 4 | 2 | 2 |

The smaller model disagreed with the rules on both conditional statements. An earlier run revealed a missing English consent synonym in the guard. The final table includes that fix and is a regression check, not an independent accuracy estimate.

A separate browser exercise with Qwen3 and the offline demo accepted two of seven selected topics. Five went to manual review. Comparing two English demos exposed the original 180-day and 90-day phrases and linked them to a retention checklist. No real visitor data was used.

中文说明：八条合成样本仅用于回归测试。两种模型都将两条含糊或转折的表述交给人工复核。小模型还保留了两条条件句。结果不能代表真实政策的整体准确率。
