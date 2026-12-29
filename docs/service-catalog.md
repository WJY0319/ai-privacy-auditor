# Local service catalog

The app ships a fixed snapshot. It makes no lookup or update requests during an audit. Users receive reviewed changes with the application. A link in the service details opens the source only when clicked. No npm runtime, subscription or API key is required.

## Source decision

Reviewed 29 December 2026. These are engineering choices for distribution. Check the exact release terms again before commercial distribution.

| Source | Published license and decision |
| --- | --- |
| [third-party-web 0.30.0](https://www.npmjs.com/package/third-party-web/v/0.30.0) | [MIT](https://github.com/patrickhulce/third-party-web/blob/a631d7a773c9338a20446ba0d106fabc0f87b732/LICENSE). Keep the upstream copyright and permission notice with copies. Selected domain, provider and category fields only. |
| [DuckDuckGo Tracker Radar](https://github.com/duckduckgo/tracker-radar#license) | CC BY-NC-SA 4.0. No data feed in this update. Earlier research references and benchmark inputs need separate review before commercial reuse. |
| [Disconnect](https://github.com/disconnectme/disconnect-tracking-protection#license) | CC BY-NC-SA 4.0. Obtain appropriate commercial rights before considering integration. |
| [Ghostery TrackerDB](https://github.com/ghostery/trackerdb#license) | CC BY-NC-SA 4.0. Excluded for the same reason. |

The core remains Apache-2.0. The [notice](../NOTICE) and embedded snapshot retain the MIT text. The imported module contains no third-party executable code. The upstream project classifies third-party script providers and performance. Its categories are clues to a typical use. They cannot verify tracking, delivery, consent or legal status. Earlier exact-host rules still include references to Tracker Radar. This review does not clear all historical sources for commercialization.

## Match policy

1. Prefer a documented exact host or the numeric Floodlight format.
2. Try a complete DNS-label boundary against 52 reviewed two-label service domains from 38 named entities. Only subdomains qualify. Reject common documentation, support and account labels, malformed names and ambiguous parent services. In particular, the upstream Microsoft, Yahoo and Bing wildcards are not imported.
3. Record the matched wildcard and dataset version. A domain clue can indicate a resource or an unverified purpose. It cannot establish an event or a discrepancy by itself. Review the original request and contract before assigning work. Custom proxies, unlisted domains and other tenants may be missed.

## Release maintenance

Use the standard library with a locally downloaded npm tarball. The following commands fetch public package metadata and the pinned archive only when a maintainer runs curl. No installation scripts execute.

```sh
mkdir -p reports/catalog
curl -fsSL https://registry.npmjs.org/third-party-web/latest -o reports/catalog/latest.json
python tools/catalog.py --metadata reports/catalog/latest.json
curl -fsSL https://registry.npmjs.org/third-party-web/-/third-party-web-0.30.0.tgz -o reports/catalog/pinned.tgz
python tools/catalog.py reports/catalog/pinned.tgz
python -m unittest tests.test_catalog53
```

A different release returns a nonzero status. Verify registry provenance, licensing and integrity independently before using its version and SHA-512 value. For a reviewed candidate, download that version separately and run the following command with the values from the review.

```sh
python tools/catalog.py reports/catalog/new.tgz --version "$VERSION" --integrity "$INTEGRITY" --candidate reports/catalog/candidate.py
```

The compiler reads three named regular files in memory. It refuses an unexpected license, integrity mismatch, missing or conflicting reviewed rule. It ignores new domains outside the allowlist. A changed candidate prints a diff and exits 1. The candidate must be a new file. No active rules change. Check removals, provider renames and shared infrastructure. Add negative cases before expanding the allowlist.

Ship approved changes as a new immutable snapshot, with a new service catalog version, citation rules and replay mapping. Leave old versions and their tests in place. Update the compiler pin, manifest, source notices and results together. Test the packaged wheel and representative historical reports. Roll back by restoring the prior default while retaining replay support.

See the [regional regression results](../benchmarks/validation53.md).
