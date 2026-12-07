#!/usr/bin/env python3
"""LP Position Checker — impermanent loss vs fees before adding liquidity.
Stdlib only, no network, no API key."""
import argparse, json, math, sys

REQUIRED = ["pair","chain","pool_type","deposit_usd","fee_apr_pct","reward_apr_pct",
 "expected_price_ratio_change_pct","horizon_days","entry_fee_usd","exit_fee_usd",
 "pool_tvl_usd","lockup_days","audited"]

def il_pct(ratio, pool_type):
    if pool_type == "stable":
        return 0.0
    r = max(ratio, 0.0001)
    il = (2*math.sqrt(r)/(1+r)-1)*100  # negative or zero
    if pool_type == "concentrated":
        il *= 2.0  # narrow range amplifies divergence loss; approximation, see rules
    return il

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    try:
        with open(a.input) as f: s = json.load(f)
    except Exception as e:
        print(f"error: cannot read input JSON: {e}", file=sys.stderr); return 2
    missing = [k for k in REQUIRED if k not in s]
    if missing:
        print(f"error: missing required fields: {', '.join(missing)}", file=sys.stderr); return 2
    if s["pool_type"] not in ("stable","volatile","concentrated"):
        print("error: pool_type must be stable, volatile, or concentrated", file=sys.stderr); return 2

    deposit=float(s["deposit_usd"]); horizon=float(s["horizon_days"])
    total_apr=float(s["fee_apr_pct"])+float(s["reward_apr_pct"])
    ratio=1+float(s["expected_price_ratio_change_pct"])/100.0
    il=il_pct(ratio, s["pool_type"])
    il_cost=deposit*abs(il)/100.0
    gross=deposit*total_apr/100.0*horizon/365.0
    fees=float(s["entry_fee_usd"])+float(s["exit_fee_usd"])
    net=gross-il_cost-fees
    share=deposit/float(s["pool_tvl_usd"])*100 if float(s["pool_tvl_usd"])>0 else 100.0

    score=100; flags=[]; blockers=[]; green=[]; unknown=[]
    def deduct(pts, code, msg):
        nonlocal score; score-=pts; flags.append({"deduction":pts,"code":code,"message":msg})

    if int(s["lockup_days"])>horizon:
        blockers.append(f"Lockup is {s['lockup_days']} days but your horizon is only {int(horizon)} days — funds stay locked past when you need them.")
    if net<=0:
        blockers.append(f"Expected net is ${net:.2f}: fees+rewards ${gross:.2f} do not cover impermanent loss ${il_cost:.2f} plus entry/exit fees ${fees:.2f} over {int(horizon)} days.")
    if share>25:
        blockers.append(f"Deposit is {share:.1f}% of pool TVL — you would dominate the pool and exit slippage/IL would be severe.")

    # IL magnitude
    if abs(il)>=10: deduct(30,"il_severe",f"Impermanent loss {il:.2f}% at the expected price move — very large versus simply holding.")
    elif abs(il)>=5: deduct(20,"il_high",f"Impermanent loss {il:.2f}% at the expected price move.")
    elif abs(il)>=2: deduct(10,"il_moderate",f"Impermanent loss {il:.2f}% at the expected price move.")
    elif abs(il)>=0.5: deduct(5,"il_small",f"Impermanent loss {il:.2f}% at the expected price move.")
    else: green.append(f"Impermanent loss only {il:.2f}% at the expected price move.")

    # APR quality: rewards dominating fees = emission-dependent
    if total_apr>0 and float(s["reward_apr_pct"])>float(s["fee_apr_pct"])*2 and float(s["reward_apr_pct"])>10:
        deduct(15,"reward_dependent",f"Reward APR {s['reward_apr_pct']}% dwarfs fee APR {s['fee_apr_pct']}% — yield depends on emissions that can end or dump.")
    elif float(s["fee_apr_pct"])>=5:
        green.append(f"Fee APR {s['fee_apr_pct']}% is real trading-fee yield, not just emissions.")
    if total_apr<2: deduct(15,"apr_low",f"Total APR {total_apr:.2f}% is low for LP risk.")
    elif total_apr>200: deduct(15,"apr_unsustainable",f"Total APR {total_apr:.2f}% is unsustainably high — expect it to collapse as liquidity arrives.")

    # Pool depth / share
    if share>10: deduct(15,"pool_share_high",f"Deposit would be {share:.1f}% of pool TVL.")
    elif share>5: deduct(8,"pool_share_moderate",f"Deposit would be {share:.1f}% of pool TVL.")
    if float(s["pool_tvl_usd"])<50000: deduct(15,"tvl_thin",f"Pool TVL ${float(s['pool_tvl_usd']):,.0f} is thin — exit can move price.")
    elif float(s["pool_tvl_usd"])>=1000000: green.append(f"Pool TVL ${float(s['pool_tvl_usd']):,.0f} is deep.")

    # Fees vs gross
    if gross>0 and fees>gross*0.5: deduct(15,"fees_eat_yield",f"Entry+exit fees ${fees:.2f} eat over half the expected gross ${gross:.2f}.")
    elif gross>0 and fees>gross*0.2: deduct(8,"fees_notable",f"Entry+exit fees ${fees:.2f} are a notable share of expected gross ${gross:.2f}.")

    if not s["audited"]: deduct(15,"unaudited","Pool/venue is not audited — contract risk on top of IL.")
    else: green.append("Pool/venue is audited.")
    if s["pool_type"]=="concentrated": deduct(10,"concentrated_range","Concentrated range needs active rebalancing; out-of-range earns nothing while IL remains.")
    if int(s["lockup_days"])>0: deduct(8,"lockup",f"LP is locked {s['lockup_days']} days — cannot exit if price diverges.")

    if "volume_24h_usd" not in s: unknown.append("volume_24h_usd")
    elif float(s["volume_24h_usd"])<float(s["pool_tvl_usd"])*0.05:
        deduct(10,"volume_low","24h volume under 5% of TVL — fee APR may not persist.")
    if "reward_token_same_as_pair" not in s: unknown.append("reward_token_same_as_pair")

    score=max(0,min(100,score))
    if blockers or score<60: verdict="DO NOT ADD"
    elif score<90: verdict="ADD WITH CARE"
    else: verdict="ADD LIQUIDITY"

    report={"pair":s["pair"],"chain":s["chain"],"pool_type":s["pool_type"],"score":score,"verdict":verdict,
      "total_apr_pct":round(total_apr,4),"impermanent_loss_pct":round(il,4),
      "expected_gross_usd":round(gross,2),"impermanent_loss_cost_usd":round(il_cost,2),
      "entry_exit_fees_usd":round(fees,2),"expected_net_usd":round(net,2),
      "deposit_share_of_tvl_pct":round(share,4),
      "hard_blockers":blockers,"flags":flags,"green_flags":green,"unknown_facts":unknown}
    with open(a.output,"w") as f: json.dump(report,f,indent=2); f.write("\n")
    print(f"{s['pair']} on {s['chain']} ({s['pool_type']}): {score}/100 — {verdict}")
    print(f"APR {total_apr:.2f}% (fees {s['fee_apr_pct']}% + rewards {s['reward_apr_pct']}%), IL {il:.2f}% (${il_cost:.2f}), gross ${gross:.2f}, net ${net:.2f} over {int(horizon)}d")
    for b in blockers: print(f"HARD BLOCKER: {b}")
    for fl in flags: print(f"-{fl['deduction']} [{fl['code']}] {fl['message']}")
    for g in green: print(f"+ {g}")
    if unknown: print(f"Unknown facts (not scored): {', '.join(unknown)}")
    return 0

if __name__=="__main__":
    sys.exit(main())
