# Website compatibility · v2.1

Run `python -m unittest tests.test_signals tests.test_services tests.test_discovery tests.test_interface` for offline fixtures. They check delayed and multilingual links, editorial decoys, open shadow roots, hidden content, 19 cookie names (including seven unknowns), exact hosts, legacy catalogs, incomplete consent responses and exported review evidence.

## Passive observations · 2026-12-18

Use `python -m benchmarks.sites https://www.python.org/` with trusted public sites you have permission to review. Network runs are manual and environment-dependent. No consent clicks, logins or model calls were used. Counts refer to the last observed extraction for each site during development on macOS with Chrome.

| Entry | Candidate path | Characters |
|---|---|---:|
| www.python.org | policies.python.org/python.org/Privacy-Notice/ | 3017 |
| www.mozilla.org | /zh-CN/privacy/websites/ | 4095 |
| www.w3.org | /policies/privacy/ | 5187 |
| www.wikipedia.org | foundation.wikimedia.org/wiki/Policy:Privacy_policy/zh | 14863 |
| www.cnil.fr | /fr/donnees-personnelles | 5329 |
| www.bund.de | verwaltung.bund.de/portal/DE/datenschutz | 27225 |

The first four returned the same candidate URLs and character counts before and after the discovery changes. Early v2.1 runs selected a CNIL news story and returned an empty German notice. The French footer label and open shadow-root fallback resolved those cases on retest. Text length does not establish completeness, language understanding or policy accuracy. Analysis rules remain primarily English and Chinese.

## Boundaries

Only a complete top-document Cookiebot response with hasResponse set to true is compared with the manual choice. These page-reported flags can be inaccurate. Tests use simulated responses. Other platforms, missing signals and incomplete responses remain unverified. No population accuracy or compliance rate is inferred. Browser restrictions on POST may affect preference storage.

中文说明：以上为六个公开页面的被动观测记录。页面内容和地区设置可能变化。Cookie 用途及选择一致性由离线样例验证，未在真实网站上代替用户点击弹窗。

## 2026-12-28 · Policy links and application routes

Run `python -m benchmarks.notice_routes`. Among 14 hand-selected cases, the earlier rules missed 3 of 7 desired links and selected 6 of 7 unsuitable links. The revised rules matched all 14. These are development examples, not an estimate for other sites. The 24 cases in `benchmarks.quality46` and the 54 link and 62 denial cases in `benchmarks.quality40` also passed. The sets overlap.

Chrome fixtures check an accessible name split across elements, a page with a delayed hash route, an unchanged route and a page with only a modal trigger. The auditor does not click these controls. Identical text is a reason to withhold a match. Changed text alone cannot verify that a policy is applicable. Dynamic text and third-party widgets can still confuse the comparison.

One passive check of the project's public demo at https://wjy0319.github.io/ai-privacy-auditor/ returned a partial report with no policy text, external hosts or cookies observed. This confirms the incomplete-result path on that visit only. It says nothing about the privacy practices of the host.
