# Regional regression · local catalog 1.7

Replayed two previously inspected [regional profile sets](validation52.md) offline with unchanged reference categories. Both informed development. Neither is a blind evaluation. Country codes identify the source datasets. No live site was visited and no claim about actual tracking was scored.

| AU and US combined | Catalog 1.6 | Catalog 1.7 |
| --- | ---: | ---: |
| Set 52 positive roots identified | 1/12 | 8/12 |
| Set 52 missed roots | 11/12 | 4/12 |
| Set 52 control roots flagged | 1/6 | 1/6 |
| Set 52 positive hosts identified | 2/1,015 | 352/1,015 |
| Set 52 control hosts flagged | 1/131 | 1/131 |
| Set 51 previous positive roots identified | 10/10 | 10/10 |
| Set 51 previous positive hosts identified | 23/9,940 | 9,037/9,940 |
| Set 51 previous control hosts flagged | 0/46 | 0/46 |

In set 52, Australia alone went from 2 to 128 of 230 positive hosts. The US went from 2 to 342 of 969. Deduplicate before combining. The root score counts any matching child. Hosts inherit parent labels and large groups of tenant subdomains dominate host scores. The existing Pinterest disagreement remains in the count. No decrease in the control error rate was observed. A domain hint never qualifies as an event or a legal finding.

Use the original, separately obtained archives under their research terms and the pinned [51](archive51.sha256.json) and [52](archive52.sha256.json) checksums. The product contains no regional profile files. Synthetic tests exercise each accepted domain and exclusions, including lookalikes, ordinary product hosts, untrusted event roles and history compatibility.

```sh
python -m benchmarks.catalog53 /path/to/radar51 51
python -m benchmarks.catalog53 /path/to/radar52 52
python -m unittest tests.test_catalog53
```

For independent validation, reserve unseen organizations and label individual request purposes before viewing predictions. Report provider identification separately from the accuracy of discrepancy alerts.
