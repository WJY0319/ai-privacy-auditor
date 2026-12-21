# 3.3 · Public website smoke checks

On 2026-12-21 a local Chrome session exercised the candidate finder and policy reader. No sign-in, form submission, consent interaction, AI inference or screenshots. Each site was checked from one environment. Counts reflect this run only.

| Starting URL | Candidate paths | Main policy | Next step |
| --- | ---: | --- | --- |
| https://www.python.org/ | 4 | Text extracted | /about/ and /about/help/ matched the main text |
| https://www.w3.org/ | 4 | Text extracted | /contact/ and /help/ matched the main text |
| https://www.djangoproject.com/ | 0 | No candidate found | Manual selection needed |
| https://www.rust-lang.org/ | — | Check stopped with ValueError | No conclusion on coverage |

For reproduction, run `python -m benchmarks.pages33 https://www.python.org/ https://www.w3.org/` only for public sites you are authorized to check. Confirm the two listed additional paths per site in the local UI and run the audit. The second pass used the same /audit endpoint. The two successful sets covered six page visits in total. Equal text means whitespace-normalized extracted text. The results do not measure detection accuracy or legal compliance. A missing candidate does not indicate a missing notice. See tests/test_site33.py and tests/test_multipage.py for deterministic cases.
