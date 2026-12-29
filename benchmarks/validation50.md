# Evidence checks for the 5.0 workspace

Run `python -m benchmarks.evidence50` from the project root. No network, model or API key is required. The question is whether the report should flag a **potential discrepancy for human review**. The expected result says nothing about legal compliance or successful transmission.

| Service catalog | Flagged as expected | Correctly left unflagged | False positives | Missed flags |
| --- | ---: | ---: | ---: | ---: |
| 1.3.0 | 5 | 5 | 13 | 3 |
| 1.4.0 | 8 | 18 | 0 | 0 |

The 26 English and Chinese examples deliberately exercise known failure modes. These are development cases, not a random sample, independent validation or a production accuracy estimate. Older reports only recorded the host and resource type, so the comparison includes the effect of gathering better evidence. The new browser classifies selected paths and methods in memory. It retains a role, request type, host and count. For event POSTs blocked by the passive audit it also records the block. It does not retain the matched request path, query string or body in this list.

## What can be checked

- Compare resource loads and event attempts on the same host. A script alone does not establish event delivery. An unknown route remains unverified. Event IDs refer to rows in the request list, not visitor identifiers.
- Check whether an adjacent heading, a condition or a named service limits a denial. Look at the cited line and surrounding section. A distant exception, a proxy or a custom collection route can still be missed.
- Replaying an archived report checks consistency against saved observations. It cannot independently recover the discarded paths, establish receipt or verify the real-world facts. Client discrepancy trends skip pairs with different detection rules.
- Run `python -m unittest tests.test_evidence50` for additional checks including a simulated browser visit. Browser tests need the configured local browser.

## Provider references

The event rules cover a subset of documented routes. See [Google Analytics Measurement Protocol](https://developers.google.com/analytics/devguides/collection/protocol/ga4/reference), [Plausible Events API](https://plausible.io/docs/events-api), [Amplitude HTTP API](https://www.amplitude.com/docs/apis/analytics/http-api-quickstart), [Segment HTTP API](https://www.twilio.com/docs/segment/connections/sources/catalog/libraries/server/http-api) and [Umami Cloud](https://docs.umami.is/docs/api/sending-stats). The browser collection paths on Google Analytics hosts are additional heuristics. Exact host matching intentionally leaves custom domains unidentified.
