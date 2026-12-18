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
