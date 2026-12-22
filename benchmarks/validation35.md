# Local model comparison · 2026-12-22

On one Apple M1 Pro with local Ollama, we ran the same 36 synthetic Chinese and English excerpts from [insights](insights.py) and [holdout26](holdout26.py). The 23 direct statements have an expected stance. The other 13 require abstention. Each run used temperature zero, Qwen2.5 first, then Qwen3. Times include availability checks and loading. These are single runs and may vary with hardware and caching.

| Version | Model | Correct stance / 23 | Deferred clear cases | Ambiguous cases withheld / 13 | Wrong stance | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3.4 | Qwen2.5 1.5B | 19 | 4 | 13 | 0 | 13.50 |
| 3.5 | Qwen2.5 1.5B | 22 | 1 | 13 | 0 | 9.29 |
| 3.4 | Qwen3 4B | 23 | 0 | 13 | 0 | 33.26 |
| 3.5 | Qwen3 4B | 23 | 0 | 13 | 0 | 22.54 |

The 3.5 rules skip inference for ambiguous text while retaining the local model availability check. The remaining calls still require matching evidence, topic, wording and focus. Qwen2.5 deferred a legal exception about sharing location information. The first trial of a longer prompt for all excerpts reduced Qwen3 to 22 correct answers. The shipped prompt adds examples only for conditional phrasing on the smaller model. The same fixtures informed tuning, so these counts cannot establish general accuracy, compliance, or an expected speedup on another device.

With both models already installed, run `python -m benchmarks.models35` from the repository. The command makes no model purchases or downloads. To reproduce the baseline, use the same runner with the v3.4.0 auditor package. No real website content enters this comparison.
