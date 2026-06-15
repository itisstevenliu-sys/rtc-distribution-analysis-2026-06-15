# RTC Public Active-Miner Distribution Snapshot

Snapshot: `2026-06-15T17:44:52+00:00`

This report analyzes every wallet exposed by RustChain's public
`/api/miners?limit=1000` response, then queries `/wallet/balance` for each
returned miner ID. It is a reproducible **active-miner snapshot**, not a
chain-wide rich list.

## Coverage

- Current epoch: `194`
- Enrolled miners reported by `/epoch`: `22`
- Active-visible miners returned by `/api/miners`: `21`
- Active-visible non-zero balances: `19`
- Public active-visible balance total: `1,469.881950 RTC`
- Total supply reported by `/epoch`: `8,388,608 RTC`

The following likely all-wallet/rich-list endpoints returned HTTP 404:
`/api/stats`, `/api/balances`, `/api/wallets`, `/api/holders`,
`/wallet/rich-list`, and `/wallet/top`. The analysis therefore does not claim
to enumerate dormant wallets, treasury-only addresses, or every historical
holder.

## Concentration

| Metric | All active-visible wallets | Founder/project-name excluded |
|---|---:|---:|
| Wallet count | 21 | 17 |
| Non-zero wallet count | 19 | 15 |
| Visible RTC total | 1,469.881950 | 587.438658 |
| Gini coefficient | 0.771873 | 0.784750 |
| Top 1 share | 35.5574% | 39.2836% |
| Top 5 share | 87.6425% | 94.5330% |
| Top 10 share | 99.1167% | 99.4412% |

The exclusion rule is intentionally simple and auditable: miner IDs matching
`sophia|scott|elyan|founder` case-insensitively are marked founder/project-like.
It is not proof of ownership and may have false positives or false negatives.

## Top 10 Excluding Founder-Like IDs

| Rank | Miner ID | RTC | Hardware |
|---:|---|---:|---|
| 1 | `RTC5800896ed658aa511D029361b6d7388ddb29248B` | 230.767103 | Apple Silicon / M2 |
| 2 | `RTC1c5093d221006a8c83132b808b86739cb26e809e` | 176.208678 | Windows / Intel64 Family 6 Model 158 |
| 3 | `RTC74b80ab40602e5ae31819912b2fca974484e5dab` | 73.000682 | ARM / aarch64 |
| 4 | `RTC1410e82d545ce0b3ffd21ca83e2465a8f2c3a64e` | 56.375658 | Apple Silicon / M2 |
| 5 | `RTC219810c1e939b0f1a8887a5528949da0e5c97b78` | 18.971504 | Apple Silicon / default |
| 6 | `RTC14f06ee294f327f5685d3de5e1ed501cffab33e7` | 10.310088 | Apple Silicon / M4 |
| 7 | `trawolta` | 10.000000 | Windows / Intel64 Family 6 Model 165 |
| 8 | `RTC7db0e3db28b4be4bab8c8cffc198f11c2c12665b` | 4.439860 | Apple Silicon / M4 |
| 9 | `claw-qinlingrongdeMacBook-Pro-48097` | 2.595925 | Apple Silicon / default |
| 10 | `claw-wenkangdemini-29887` | 1.486423 | Apple Silicon / default |

## Interpretation

The visible subset is highly concentrated: five wallets hold 87.64% of the
active-visible balance, and concentration rises after the name-based exclusion.
That pattern is qualitatively consistent with an early, thinly distributed
small-cap network where a few miners have accumulated most visible rewards.
Unlike an exchange-listed token rich list, however, this dataset omits inactive
and non-miner wallets, so it cannot support a direct market-wide inequality
comparison.

The most useful next transparency improvement would be a documented,
paginated public holder export. That would let analysts separate:

1. active-miner reward concentration;
2. all-holder ownership concentration;
3. founder/treasury allocations; and
4. dormant or bridge-controlled balances.

## Reproduce

```bash
python3 analyze.py
```

The script uses only Python's standard library and writes:

- `output/rtc_active_miner_balances.csv`
- `output/rtc_distribution_summary.json`
- `output/api_probe_results.json`
- `output/rtc_lorenz_curve.svg`
- `output/rtc_balance_histogram.svg`

![Lorenz curve](output/rtc_lorenz_curve.svg)

![Balance histogram](output/rtc_balance_histogram.svg)
