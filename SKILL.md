---
name: lp-position-checker
description: Check whether adding liquidity to a DEX pool is worth it — impermanent loss at the expected price move against fee and reward APR over the holding horizon, entry and exit fees, pool depth and deposit share of TVL, lockup, and audit risk — with an ADD LIQUIDITY, ADD WITH CARE, or DO NOT ADD verdict. No network, no API key.
summary: Read an LP snapshot against impermanent loss, fees, horizon, and pool depth, score it 0 to 100, and say plainly whether to add liquidity, add with care, or not add at all.
version: 1.0.0
tags: [liquidity, LP, impermanent-loss, DEX, AMM, yield, farming, crypto, onchain, BSC, EVM]
keywords: [is providing liquidity worth it, impermanent loss vs fees, check LP APR before depositing, concentrated liquidity risk, pool TVL check]
use_cases:
  - Decide whether to provide liquidity or simply hold the pair
  - Tell real fee yield from emission-only reward APR
  - Stop an LP deposit whose expected IL exceeds all fees over the horizon
  - Weigh lockup and thin TVL against the advertised APR
docs_url: https://github.com/mrsaepudin40/lp-position-checker
---

# LP Position Checker

Check whether adding liquidity is worth it: impermanent
loss (IL) at the expected price-ratio move against fee +
reward APR over the holding horizon, entry/exit fees,
pool depth and your share of TVL, lockup, and audit
risk — scored 0 to 100, verdict **ADD LIQUIDITY**,
**ADD WITH CARE**, or **DO NOT ADD**.

Use when the user asks whether to provide liquidity,
whether a farm APR beats impermanent loss, or whether
a concentrated position is safe. Do NOT use it to check
a swap quote (swap-quote-checker), a liquidity *lock*
(liquidity-lock-checker), or staking (stake-yield-checker).
This answers one question: is LPing *this pair, in this
pool, for this long* worth it versus holding.

## What this skill does NOT do

It never adds/removes liquidity, approves, stakes LP
tokens, or pays anything. Every state-changing action
needs the user's explicit instruction for that exact
pair, pool, amount, and time. It never fetches APR,
TVL, or prices itself; the agent gathers facts from the
pool page/docs and the checker only scores the snapshot.
A verdict is not a promise APR or price will hold.

## Requirements

Python 3, terminal, read/write access. No network, no
API key, nothing to install. `scripts/check.py` is
standard library only.

## Workflow

### 1. Gather the LP snapshot
Build one JSON object per `reference/lp-rules.md`:
`pair`, `chain`, `pool_type` (`stable`/`volatile`/
`concentrated`), `deposit_usd`, `fee_apr_pct`,
`reward_apr_pct`, `expected_price_ratio_change_pct`
(e.g. `100` = one side doubles versus the other),
`horizon_days`, `entry_fee_usd`, `exit_fee_usd`,
`pool_tvl_usd`, `lockup_days`, `audited`, and optionally
`volume_24h_usd`, `reward_token_same_as_pair`.

Missing optional facts score no deduction and are listed
under `unknown_facts`. Refuse non-JSON or snapshots
missing required fields. Never invent APR, TVL, or a
price move — ask the user for their expected move or
test scenarios (e.g. ±50%, +100%) and label them as such.
Offer `examples/sample-add-liquidity.json` as an invented
test first when there is no real snapshot.

### 2. Run the checker
```bash
python3 scripts/check.py --input snapshot.json --output report.json
```
It reads only the input file, makes no network calls.
On error, report it exactly; do not hand-write a report.

### 3. Present and get the go-ahead
Report verdict + score, every hard blocker, every flag
with deduction, green flags, unknown facts, and the
money math: gross fees/rewards, IL cost in USD, entry/
exit fees, expected net. DO NOT ADD means do not LP
that pool for that horizon — a higher APR headline does
not fix negative expected net. Re-check fresh APR/TVL
right before depositing. Get explicit go-ahead first.

### 4. Execute and verify
Only after explicit instruction, deposit only the named
pair/pool/amount, then read the chain back and confirm
the LP position landed. On revert, stop and report; do
not retry by changing inputs.

## Files
- `SKILL.md` — this workflow.
- `scripts/check.py` — checker, `--input` / `--output`.
- `reference/lp-rules.md` — schema, IL formula, weights,
  hard blockers, verdict bands.
- `examples/sample-add-liquidity.json` — invented
  USDC/USDT stable pool → **100/100 ADD LIQUIDITY**.
- `examples/sample-add-with-care.json` — invented
  BNB/USDT volatile, price doubles → **80/100 ADD WITH CARE**.
- `examples/sample-do-not-add.json` — invented MOON/USDT
  concentrated, unaudited, locked → **0/100 DO NOT ADD**.
Each has its verified `sample-report-*.json`.

## Provenance
From real LP practice: a farm APR means nothing until
IL at a plausible price move is subtracted in dollars;
emission-heavy APR collapses; thin pools trap exits;
concentrated ranges earn nothing out of range while IL
stays. Holding is always the benchmark.
