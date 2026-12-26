# Website compatibility checks · 4.6 development build

## Offline examples

Run `python -m benchmarks.quality46` for 24 hand-selected link cases. On these development examples, 4.5 selected 4 of 11 desired links and accepted 10 of 13 unsuitable links. The revised rules selected 11 of 11 and rejected all 13. The examples informed the rules, so these counts cannot estimate accuracy on unseen websites.

The existing `benchmarks.quality40` set passed 54 link and 62 denial examples. `benchmarks.probes40` passed 16 examples per category. Browser tests separately exercise delayed content, normal pages that mention errors, error headings, an embedded provider link, missing evidence, and switching to PDF after a rate limit.

## Public-page spot checks

Two rounds of passive visits during development. The table describes the second round. A candidate still needs a person to confirm its publisher, scope and currency.

| Entry | Website observations | Policy outcome |
| --- | --- | --- |
| www.abc.net.au | Available | Candidate unavailable. The first round selected Google's notice. The revised rules discarded that attribution. |
| www.australia.gov.au | Available after redirect to my.gov.au | No suitable candidate found |
| www.python.org | Available | 3,017 characters from policies.python.org |
| www.w3.org | Available | 5,187 characters from www.w3.org |

The browser environment, location, consent state and page content can change results. These four visits do not measure general accuracy. A missing notice in a report says nothing about whether the publisher provides one. Other embedded services can still supply misleading third-party links. Check the source or supply an authorized URL manually. No access controls were bypassed.
