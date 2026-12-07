# LP rules — schema, formula, weights

No network, no API key. The checker scores only facts in the input snapshot; it never fetches APR, TVL, volume, or prices.

## Snapshot schema (required)
| Field | Meaning |
| --- | --- |
| `pair` | e.g. `BNB/USDT` |
| `chain` | e.g. `BSC` |
| `pool_type` | `stable`, `volatile` (50/50 constant-product), or `concentrated` |
| `deposit_usd` | total deposit value in USD |
| `fee_apr_pct` | trading-fee APR in percent |
| `reward_apr_pct` | incentive/emission APR in percent |
| `expected_price_ratio_change_pct` | expected move of one side vs the other over the horizon; `100` = doubles, `-50` = halves |
| `horizon_days` | planned holding days |
| `entry_fee_usd`, `exit_fee_usd` | gas + venue fees in USD |
| `pool_tvl_usd` | pool total value locked |
| `lockup_days` | LP lockup, `0` = none |
| `audited` | pool/venue audited |

Optional: `volume_24h_usd`, `reward_token_same_as_pair`. Missing optional facts are listed as `unknown_facts`, never scored as met.

## Math
- Price ratio `r = 1 + expected_price_ratio_change_pct/100`
- Volatile 50/50 IL: `2*sqrt(r)/(1+r) - 1` (≤ 0). Stable: `0`. Concentrated: volatile IL × 2 — a deliberate approximation for narrow ranges; real concentrated IL depends on range width and path, so treat it as a stress estimate, not an exact figure.
- Gross = `deposit × (fee_apr+reward_apr)/100 × horizon/365`
- IL cost = `deposit × |IL|/100`; Net = gross − IL cost − entry/exit fees
- Benchmark is holding the pair; IL is the loss versus holding, before fees.

## Hard blockers (any one → DO NOT ADD)
Lockup > horizon; expected net ≤ $0; deposit > 25% of TVL.

## Deductions
Score starts at 100. IL ≥10/5/2/0.5%: −30/−20/−10/−5. Reward APR > 2× fee APR and >10%: −15. Total APR <2% or >200%: −15. Deposit >10%/>5% of TVL: −15/−8. TVL <$50k: −15. Entry+exit fees >50%/>20% of gross: −15/−8. Unaudited: −15. Concentrated: −10. Volume <5% of TVL: −10. Any lockup: −8.

## Verdict bands
90–100 ADD LIQUIDITY; 60–89 ADD WITH CARE; 0–59 or any hard blocker DO NOT ADD.

## Caveats
APR (especially reward APR) moves as liquidity and volume change. The expected price move is a scenario, not a forecast — run several (e.g. −50%, +50%, +100%, +300%) before deciding. Stable-pool depeg risk is not modelled; a depeg turns a "stable" pool volatile.
