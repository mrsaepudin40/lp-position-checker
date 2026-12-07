# LP Position Checker

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3](https://img.shields.io/badge/python-3-blue)](scripts/check.py)
[![API key: not required](https://img.shields.io/badge/API%20key-not%20required-brightgreen)](reference/lp-rules.md)

Check whether adding liquidity to a DEX pool is worth it — impermanent loss at the expected price move against fee + reward APR over your horizon, entry/exit fees, pool depth and your share of TVL, lockup, and audit risk — scored 0 to 100, with an **ADD LIQUIDITY**, **ADD WITH CARE**, or **DO NOT ADD** verdict.

No network calls. No API key. Python 3 standard library only.

## Quick start

```bash
python3 scripts/check.py --input snapshot.json --output report.json
```

Example output:

```
MOON/USDT on BSC (concentrated): 0/100 — DO NOT ADD
APR 52.00% (fees 2% + rewards 50%), IL -50.93% ($254.64), gross $64.11, net $-200.53 over 90d
HARD BLOCKER: Lockup is 180 days but your horizon is only 90 days — funds stay locked past when you need them.
HARD BLOCKER: Expected net is $-200.53: fees+rewards $64.11 do not cover impermanent loss $254.64 plus entry/exit fees $10.00 over 90 days.
-30 [il_severe] Impermanent loss -50.93% at the expected price move — very large versus simply holding.
```

## How it works

1. Gather pool facts (fee/reward APR, expected price-ratio change, horizon, deposit, TVL, fees, lockup, audit) into one JSON snapshot — see `reference/lp-rules.md`.
2. Run `scripts/check.py`; it computes IL, gross yield, and expected net in USD, scores the position, and writes a JSON report.
3. Read the verdict before depositing: **ADD LIQUIDITY** (90–100), **ADD WITH CARE** (60–89), or **DO NOT ADD** (0–59, or any hard blocker).

Hard blockers — any one ends the check at DO NOT ADD:
- Lockup longer than your horizon
- Expected net ≤ $0 (IL + fees exceed fees/rewards earned)
- Deposit over 25% of pool TVL

Deductions — score starts at 100:

| Deduction | Flag |
| --- | --- |
| −30 / −20 / −10 / −5 | IL ≥10% / 5–10% / 2–5% / 0.5–2% |
| −15 | Reward APR dwarfs fee APR (emission-dependent) |
| −15 | Total APR under 2% or over 200% |
| −15 / −8 | Deposit over 10% / 5–10% of TVL |
| −15 | Pool TVL under $50,000 |
| −15 / −8 | Entry+exit fees over 50% / 20–50% of gross |
| −15 | Pool/venue not audited |
| −10 | Concentrated range (rebalancing, out-of-range risk) |
| −10 | 24h volume under 5% of TVL |
| −8 | LP locked |

## Examples

- `examples/sample-add-liquidity.json` — USDC/USDT stable, 10% APR, deep TVL → **100/100, ADD LIQUIDITY**, net +$48.32/180d.
- `examples/sample-add-with-care.json` — BNB/USDT volatile, price doubles, IL −5.72% → **80/100, ADD WITH CARE**, net +$113.41/180d.
- `examples/sample-do-not-add.json` — MOON/USDT concentrated, unaudited, locked 180d → **0/100, DO NOT ADD**, net −$200.53/90d.

Each example's verified report is `examples/sample-report-*.json`. Sample data is invented, not a real pool.

## License

MIT — see [LICENSE](LICENSE).
