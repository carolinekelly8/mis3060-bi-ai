"""Check mention_returns() and summary() from market.py (MIS3060 ICE 14, Task 3).
Run from the ice14_starter folder:  python check_returns.py
"""
import pandas as pd
from market import load_trades, load_snapshot, mention_returns, summary

# The two mentions to show in detail: (ticker, episode date). Change these to any pair you like.
EXAMPLES = [("SBUX", "2025-01-02"), ("UBER", "2025-01-03")]

trades = load_trades()
prices = load_snapshot()
total = len(trades)

for horizon in (63, 126, 252, None):
    r = mention_returns(trades, prices, horizon)
    s = summary(r)
    label = "latest close" if horizon is None else f"{horizon} trading days"
    print(f"=== Holding period: {label} ===")
    print(f"  Mentions used:    {s['mentions']}   (skipped {total - s['mentions']} of {total})")
    print(f"  Avg return:       {s['avg_return']:.2%}")
    print(f"  Avg SPY return:   {s['avg_spy_return']:.2%}")
    print(f"  Avg excess:       {s['avg_excess']:.2%}")
    print(f"  Hit rate:         {s['hit_rate']:.1%}  (share of picks that beat SPY)")
    print(f"  Total P&L:        ${s['pnl']:,.0f}  (on $1,000 per mention)")
    print()

print("=== 126-day rows for the two example mentions ===")
r126 = mention_returns(trades, prices, 126)
pd.set_option("display.width", 200)
for ticker, day in EXAMPLES:
    row = r126[(r126["ticker"] == ticker) & (r126["episode_date"] == pd.Timestamp(day))]
    if row.empty:
        print(f"{ticker} on {day}: not in the 126-day results (no such mention, or it was skipped)")
    else:
        print(row.T.to_string(header=False))   # .T turns the row sideways so it is easy to read
    print()
