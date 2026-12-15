# v0.9 validation · 2026-12-15

## Policy extraction

The [previous field check](validation-2026-12-15.md) identified several overview pages. This follow-up used manually specified Apple policy sources with the same public homepages. It tests content extraction separately from link discovery.

| Homepage | Manual source | Visible characters | Including loaded disclosures |
| --- | --- | ---: | ---: |
| Apple Australia | [Worldwide English policy](https://www.apple.com/legal/privacy/en-ww/) | 1,638 | 27,966 |
| Apple China | [Simplified Chinese policy](https://www.apple.com.cn/legal/privacy/szh/) | 682 | 10,167 |

The worldwide English page is not an Australia-specific legal assessment. Both results fit under the 50,000-character cap. Counts measure extracted text, not legal coverage or completeness. Automatic selection can still land on the overview. This test made no attempt to bypass access restrictions.

The browser reads visible main content first, then appends distinct lines from already loaded closed details and panels linked by collapsed buttons. It never clicks to expand. Headings can be separated from their body, so verify scope on the source page. Content loaded only after a click, PDFs and unrecognised controls can be missed. JSON records selection, collapsed_sections and collapsed_start_line before truncation. The source omits query and fragment.

## Model evaluation

We used [32 new synthetic items](../benchmarks/fresh.py) on a 16 GB Apple Silicon Mac with Ollama 0.40.22, temperature zero and thinking disabled. The four labels each have four English and four Chinese examples. These labels were written for the test and have not been independently reviewed. The previous 24 samples are separate. No live website text was sent to the models.

| Model and raw results | Correct before filtering | Suggestions shown | Correct among shown | Manual review | Median per item |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Qwen3 4B](../benchmarks/results/qwen3-fresh.jsonl) | 28/32 | 20/32 | 20/20 | 12/32 | 0.725 s |
| [Qwen2.5 1.5B](../benchmarks/results/qwen2.5-fresh.jsonl) | 12/32 | 12/32 | 12/12 | 20/32 | 0.260 s |

The gate checks wording independently of the model. It withholds unclear answers, unsupported topics, mixed statements and disagreements. The Qwen3 run withheld eight unclear labels and four conflicts. All eight unclear cases are deliberately unrelated. The normal UI starts with topic-matched excerpts, so real-world coverage will differ. Agreement can still be wrong. Results are exploratory and cannot establish general accuracy. The gate does not change the evidence, JSON comparison or legal prompts.

## Reproduce

Use Python 3.13 and the installed project dependencies. With a trusted local Ollama server and the model already downloaded, run from the repository root. Replace qwen3:4b with qwen2.5:1.5b for the smaller model.

```sh
.venv/bin/python -m benchmarks.model qwen3:4b --fresh > run.jsonl
.venv/bin/python -m benchmarks.summary < run.jsonl
.venv/bin/python -m benchmarks.summary < benchmarks/results/qwen3-fresh.jsonl
```

The last command needs no model. The evaluation calls the model adapter directly. The app also screens common instruction-like text before inference. The CI suite uses synthetic pages and mock model responses. To reproduce the site comparison in the UI, supply the authorised homepage and matching official policy address in the optional field, then inspect policy.text and the collapsed-section metadata.

## 中文结论

手动指定政策网址后，Apple 英文和简体中文页面均可读到已加载的折叠内容。自动查找仍可能只得到简介。字符数增长不能证明法律条款完整。模型测试共 32 条中英文合成语句，Qwen3 原始分类答对 28 条，规则复核后展示 20 条，其余 12 条交由人工判断。小样本结果不能外推，模型意见不进入证据报告。
