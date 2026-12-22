# v3.4 validation · 2026-12-22

## Public sites

One local Chrome environment visited public homepages and followed the selected notice link. No login, screenshots, form submission or model inference. Counts describe extracted characters, not completeness or legal validity.

| Starting site | Result | Characters | Collapsed sections appended |
| --- | --- | ---: | ---: |
| www.rust-lang.org | Confirmed the suggested https://rust-lang.org/ and ran again | 11,720 | 0 |
| www.djangoproject.com | No clear notice link found on the homepage | — | — |
| www.python.org | Candidate text | 3,017 | 0 |
| www.w3.org | Candidate text | 5,187 | 0 |
| www.mozilla.org/en-US/ | Candidate text | 9,922 | 4 |

The Django result is unresolved. It does not imply a missing notice. Use an authorized manual source when available. Dynamic notices, closed shadow roots and documents requiring clicks can still be missed. Reproduce with the local URL form and **Suggest pages from this URL**, checking the final host first. Pages and network conditions change over time.

## Wording regression

These deliberately difficult bilingual fixtures ask whether wording directly denies analytics in a simulated Google Analytics observation. False positives are unnecessary discrepancy flags. False negatives are missed direct denials. This tests deterministic rules independently of model output.

| Set | Version | False positives | False negatives |
| --- | --- | ---: | ---: |
| 28 development cases | 3.3 | 5/16 | 6/12 |
| 28 development cases | 3.4 | 0/16 | 0/12 |
| 16 additional probes | 3.3 | 4/8 | 7/8 |
| 16 additional probes | 3.4 first pass | 1/8 | 2/8 |
| 16 additional probes | 3.4 after fixes | 0/8 | 0/8 |

The first pass missed past-tense denials and “No analytics software is used.” It overflagged a denial followed by “This applies to our blog only.” The final rules were adjusted using these examples. Both sets are now regression fixtures, not independent estimates of real-world accuracy. Run `python -m benchmarks.quality34` and `python -m benchmarks.probes34` for the shipped versions.

## Local model

On the English four-page simulated visit, Qwen2.5 1.5B received eight distinct topic/excerpt pairs for 21 page references. Nine page references passed the local evidence checks, including repeated passages. The fourth page had no usable notice. This is evidence acceptance, not a correctness score. The model can abstain or fail verification. No generated result changes a rule priority or marks a task resolved.
