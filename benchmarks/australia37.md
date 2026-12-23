# Australia · v3.7 field checks

On 23 December 2026, one Mac running local Chrome made one standard audit per public starting URL. No sign-in, consent actions, CAPTCHA interaction, external model or screenshots. The scanner followed candidate notice links where available. Results depend on location, network, browser and time.

| Starting URL | Observed result | What a reviewer can use |
| --- | --- | --- |
| https://www.realestate.com.au/ | HTTP 429 | Stop. No website evidence recorded. |
| https://www.abc.net.au/ | Candidate policy, 12,006 characters | Verify source, scope and extracted text against the observations. |
| https://www.officeworks.com.au/ | HTTP 403 | Access denied. Ask the client to confirm access. |
| https://www.oaic.gov.au/ | HTTP 403 | Access denied. No conclusion about the operator or notice. |
| https://www.australia.gov.au/ | Page available, no notice candidate found | Partial report. Verify the correct policy separately. |

These are observations from a single environment, not a regional success rate. A 403 or 429 does not identify the cause. The manual confirmation flow was exercised on a simulated site, not against these restrictions. The opt-in runner is in [australia37.py](australia37.py). Only run it if authorized and when limits permit.
