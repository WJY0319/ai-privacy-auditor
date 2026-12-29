# Tracking behavior and manual rejection

The comparison now separates script requests, configuration requests, event attempts and other requests. A block is a separate attribute on a request. Only an acknowledged browser abort is attributed to the audit. An absent block marker leaves delivery unresolved. Consent persistence can fail because the passive guard disallows POST. The aggregate method count spans the session, including manual activity, so it must never be used as the number of blocked events after rejection.

## Scope

A fresh browser context is used for each choice. Observe the initial load, wait for the user to choose on the website and confirm in the app, observe one second on the open page, then load the same URL again. Each load ends two seconds after DOM readiness. No automated banner click. Only the reload feeds the after-choice column. The separate confirmation window has its own evidence IDs. Cookiebot booleans, when present, describe site-reported settings on reload. They cannot verify actual processing or the exact click time.

Only cross-site attempts visible to the page are compared. Delayed events, first-party proxies, server-to-server processing, custom paths, other tabs and activity between click and confirmation can be missed. Recorded roles describe request patterns. A script request does not prove execution. Setup requests can also carry data. The report cannot determine payload, receipt, tracking or legality. No request path, query, body or Cookie value is included in the exported request rows.

## Examples and sources

- [Segment CDN settings](https://support.twilio.com/hc/en-us/articles/50652707470363-Internal-IP-Addresses-Appearing-in-Segment-Event-Data) and [PostHog feature flags and ingestion](https://posthog.com/docs/self-host/configure/running-behind-proxy) illustrate why fetching configuration is different from calling an event endpoint. Flags can be refreshed after startup.
- [Meta Pixel](https://developers.facebook.com/docs/meta-pixel/get-started/) includes an image example. Check only the expected host and path, image GET, numeric id and nonempty ev in memory. Other Facebook resources are insufficient. See [prior endpoint references](validation50.md) for other services.

## Local development checks

Run `python -m benchmarks.behavior54` and `python -m unittest tests.test_behavior54 tests.test_consent tests.test_client_flow40.ClientFlow.test_rejection_evidence_windows`. Browser checks use synthetic pages. The prior classifier was read from commit 21689ac and run on the same cases, without query input.

| Catalog | Positive hits | Negative hits | False positives | Misses |
| --- | ---: | ---: | ---: | ---: |
| 1.7 | 3 | 10 | 2 | 4 |
| 1.8 | 7 | 12 | 0 | 0 |

These 19 selected cases test event pattern recognition. They are neither a random sample nor independent website accuracy measurements. The browser fixture separately verifies that a click-period POST, a blocked setup attempt after confirmation and a blocked event on reload contribute three session blocks but only one blocked reload event. It also verifies a separate image attempt, cookie preference signal, omission of private markers, and separation of request phases. The bilingual interface test checks JSON structure, distinct evidence IDs and printable output.
