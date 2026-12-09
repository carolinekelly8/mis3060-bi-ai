"""Advisor Explorer: how is each advisor doing, and does their pricing match the firm's?"""
import pandas as pd
import streamlit as st

from wildcat import metrics as m
from wildcat import ui

year = st.session_state["year"]
st.title("How is each advisor doing?")
ui.filter_caption()

df = ui.shared_filter(st.session_state["monthly"])
this_year = df[df["year"] == year]
ui.stop_if_empty(this_year)

# Firm rate = all 25 advisors, same year and tiers, so the region filter doesn't move the yardstick
firm = ui.shared_filter(st.session_state["monthly"], by_region=False)
firm_rate = m.effective_fee_rate_bps(firm[firm["year"] == year])

# ---------- Scorecard ----------
rows = []
for (advisor, region), part in this_year.groupby(["advisor", "region"]):
    if m.ending_clients(part) == 0:
        continue
    rate = m.effective_fee_rate_bps(part)
    rows.append({"advisor": advisor, "region": region, "aum_m": m.ending_aum(part) / 1e6,
                 "clients": m.ending_clients(part), "rate": rate, "gap": rate - firm_rate,
                 "flag": m.fee_gap_flag(rate - firm_rate)})
scorecard = pd.DataFrame(rows)
ui.stop_if_empty(scorecard)
scorecard = scorecard.sort_values("aum_m", ascending=False, ignore_index=True)

below = int((scorecard["flag"] == "Below firm").sum())
above = int((scorecard["flag"] == "Above firm").sum())
st.subheader(f"{below} of {len(scorecard)} advisors price at least "
             f"{m.FEE_GAP_THRESHOLD:.0f} bps below the firm's {firm_rate:.1f} bps; "
             f"{above} price at least {m.FEE_GAP_THRESHOLD:.0f} bps above")
st.dataframe(
    scorecard, hide_index=True, width="stretch", height=420,
    column_config={
        "advisor": "Advisor", "region": "Region",
        "aum_m": st.column_config.ProgressColumn(
            "Ending AUM", format="$%.0fM", min_value=0, max_value=float(scorecard["aum_m"].max())),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "rate": st.column_config.NumberColumn("Fee rate (bps)", format="%.1f"),
        "gap": st.column_config.NumberColumn(
            "Gap vs. firm (bps)", format="%+.1f", help=f"Advisor rate minus {firm_rate:.1f} bps"),
        "flag": st.column_config.TextColumn("Flag", help="Beyond ±2 bps of the firm rate"),
    })
st.caption("Fee rate is annualized fees ÷ billed AUM. The firm rate covers all 25 advisors for the "
           "selected year and tiers. Larger clients pay lower rates, so a gap often reflects an "
           "advisor's client mix; pick one tier in the sidebar for a fairer comparison.")

# ---------- One advisor ----------
st.divider()
name = st.selectbox("Look closer at one advisor", scorecard["advisor"], key="advisor_pick")
mine, row = df[df["advisor"] == name], scorecard.set_index("advisor").loc[name]
mine_year = mine[mine["year"] == year]
split, alpha = m.growth_split(mine, year), m.weighted_alpha(mine_year)

cards = st.columns(5)
cards[0].metric("Ending AUM", m.money(split["ending_aum"]), ui.delta_vs_last_year(split, year),
                border=True, height="stretch")
cards[1].metric("Clients", f"{m.ending_clients(mine_year):,}", border=True, height="stretch")
cards[2].metric("Fee rate (bps)", f"{row['rate']:.1f}", f"{row['gap']:+.1f} bps vs firm",
                border=True, height="stretch")
cards[3].metric("Net flows", m.money(split["net_flows"]), border=True, height="stretch")
cards[4].metric(f"Alpha ({m.alpha_signal(alpha)})", m.percent(alpha, 2), border=True,
                height="stretch", help="AUM-weighted, year to date; suspect returns excluded")

snaps = ui.shared_filter(st.session_state["clients"])
book = ui.year_end(snaps, year)
book = book[book["advisor"] == name]
top = ui.top_clients(book)

left, right = st.columns([3, 2])
with left, st.container(border=True, height="stretch"):
    st.markdown(ui.text(f"**{name}'s book ended {year} at {m.money(split['ending_aum'])}**"))
    ui.show(ui.aum_trend(mine, year), "advisor_trend")
with right, st.container(border=True, height="stretch"):
    share = top["aum"].sum() / book["aum"].sum()
    st.markdown(f"**The top {len(top)} clients hold {share:.0%} of the book**")
    table = top[["client", "client_tier", "aum"]].assign(aum=top["aum"] / 1e6)
    st.dataframe(table, hide_index=True, width="stretch", height=388, column_config={
        "client": "Client", "client_tier": "Tier",
        "aum": st.column_config.ProgressColumn("Ending AUM", format="$%.1fM", min_value=0,
                                               max_value=float(table["aum"].max()))})
