# 4.0 · Offline detection checks

The labels test narrow questions. Is a footer link a plausible general notice? Does a clause directly deny analytics without qualification when a matching request is present? Neither question establishes a legal finding.

| Cases | 3.9.1 correct | 4.0 correct | 4.0 false positives / false negatives |
| --- | ---: | ---: | ---: |
| Policy link development set | 38 / 54 | 54 / 54 | 0 / 0 |
| Additional link probes | 6 / 16 | 16 / 16 | 0 / 0 |
| Analytics wording development set | 62 / 62 | 62 / 62 | 0 / 0 |
| Additional wording probes | 16 / 16 | 16 / 16 | 0 / 0 |

The first pass on the additional links was 9/16, with four false positives and three missed candidates. The second revision filtered historical notices, vendor-only policies, FAQs and access forms and recognized additional Chinese and English titles. Both sets have now informed development. These are regression results, not estimates of real site performance. Individual link labels cannot confirm final page contents. Wording tests cover a simulated Google Analytics observation. They do not test service discovery in live traffic or a language model.

The baseline uses commit `1ab1a81`. Run from the project root with its Python environment active.

```sh
python -m benchmarks.quality40
python -m benchmarks.probes40
python -m unittest tests.test_review40
```

The current-version tests also compare 3.9.1 and 4.0 behavior for qualified excerpts, incomplete source text, event hosts and SDK assets. Keep browser tests separate. Run `python -m unittest tests.test_client_flow40` with Chrome installed to exercise the client path and the English and Chinese print tabs using synthetic evidence.
