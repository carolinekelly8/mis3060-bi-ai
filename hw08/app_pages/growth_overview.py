"""Growth Overview: the Assignment 7 report. Did growth come from markets or new money?"""
import pandas as pd
import streamlit as st

from wildcat import metrics as m
from wildcat import ui

year = st.session_state["year"]
st.title("Where did AUM growth come from: markets or new money?")
ui.filter_caption()

df = ui.shared_filter(st.session_state["monthly"])
this_year = df[df["year"] == year]
ui.stop_if_empty(this_year)
split = m.growth_split(df, year)

# ---------- KPI cards ----------
cards = st.columns(4)
cards[0].metric("Ending AUM", m.money(split["ending_aum"]),
                ui.delta_vs_last_year(split, year), border=True, height="stretch",
                help=f"{year - 1}: {m.money(split['ending_aum_ly'])}")
cards[1].metric("Net flows (new money)", m.money(split["net_flows"]), border=True,
                height="stretch", help="Deposits minus withdrawals")
cards[2].metric("Market change", m.money(split["market_change"]), border=True, height="stretch",
                help="AUM change not explained by net flows")
cards[3].metric("Organic growth rate", m.percent(split["organic_growth_rate"], 2), border=True,
                height="stretch", help="Net flows ÷ last year's ending AUM")
st.caption("Market change is the part of the AUM change not explained by net flows. It includes "
           "investment performance plus fees and other cash effects, so it is not a pure return.")


def headline(s):
    """One sentence on what drove the year; true whether AUM rose or fell."""
    if s["aum_change"] > 0 and s["market_change"] > 0 and s["net_flows"] > 0:
        share = s["market_change"] / s["aum_change"]
        return (f"In {year}, markets drove {share:.0%} of the {m.money(s['aum_change'])} AUM gain; "
                f"net new money added {m.money(s['net_flows'])}")
    verb = "rose" if s["aum_change"] > 0 else "fell"
    return (f"In {year}, AUM {verb} {m.money(abs(s['aum_change']))}: market change "
            f"{ui.signed(s['market_change'])}, net flows {ui.signed(s['net_flows'])}")


def segment_title(table, column, noun):
    """Name the segment with the largest AUM change, with its sign."""
    top = table.loc[table["aum_change"].abs().idxmax()]
    if len(table) == 1:
        return f"{top[column]}: {ui.signed(top['aum_change'])} AUM change"
    by_market = int((table["market_change"].abs() > table["net_flows"].abs()).sum())
    return (f"{top[column]} had the largest AUM change ({ui.signed(top['aum_change'])}); markets "
            f"outweighed net flows in {by_market} of {len(table)} {noun}")


def share_title(table):
    """Title for the share-of-growth chart; segments whose AUM fell have no growth to split."""
    if table.empty:
        return f"AUM fell in every selected tier in {year}, so there is no growth to split"
    top = table.loc[table["share"].idxmax()]
    if top["share"] > 1:  # inflows larger than the gain: markets took some of it back
        return f"New money more than explains {top['client_tier']}'s gain ({top['share']:.0%} of it)"
    return (f"{top['client_tier']} got {top['share']:.0%} of its growth from new money"
            + (", the largest share" if len(table) > 1 else ""))


# ---------- Growth split ----------
if pd.isna(split["aum_change"]):
    st.info(f"{year} is the first year of data, so there is no prior year to compare with. "
            "The growth split starts in 2021.", icon=":material/info:")
else:
    by_tier = m.growth_by(df, year, "client_tier")
    by_region = m.growth_by(df, year, "region")
    grew = by_tier[by_tier["aum_change"] > 0].copy()
    grew["share"] = grew["net_flows"] / grew["aum_change"]

    left, right = st.columns(2)
    with left, st.container(border=True, height="stretch"):
        st.markdown(ui.text(f"**{headline(split)}**"))
        ui.show(ui.bridge_chart(split), "bridge")
    with right, st.container(border=True, height="stretch"):
        st.markdown(ui.text(f"**{share_title(grew)}**"))
        if not grew.empty:
            ui.show(ui.share_chart(grew, "client_tier"), "share")

    left, right = st.columns(2)
    with left, st.container(border=True, height="stretch"):
        st.markdown(ui.text(f"**{segment_title(by_tier, 'client_tier', 'tiers')}**"))
        ui.show(ui.split_chart(by_tier, "client_tier"), "tier")
    with right, st.container(border=True, height="stretch"):
        st.markdown(ui.text(f"**{segment_title(by_region, 'region', 'regions')}**"))
        ui.show(ui.split_chart(by_region, "region"), "region")

    with st.expander("See the numbers behind the charts"):
        millions = ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]
        config = {
            "ending_aum": st.column_config.NumberColumn("Ending AUM", format="$%.1fM"),
            "ending_aum_ly": st.column_config.NumberColumn("Ending AUM LY", format="$%.1fM"),
            "net_flows": st.column_config.NumberColumn("Net flows", format="$%.1fM"),
            "market_change": st.column_config.NumberColumn("Market change", format="$%.1fM"),
            "organic_growth_rate": st.column_config.NumberColumn("Organic growth", format="percent"),
            "client_tier": "Client tier", "region": "Region",
        }
        for column, table in [("client_tier", by_tier), ("region", by_region)]:
            shown = table.sort_values("ending_aum", ascending=False)
            shown = shown[[column, *millions, "organic_growth_rate"]].copy()
            shown[millions] = shown[millions] / 1e6
            st.dataframe(shown, column_config=config, hide_index=True, width="stretch")

# ---------- AUM trend ----------
with st.container(border=True):
    yoy = split["aum_yoy_pct"]
    change = "" if pd.isna(yoy) else f", {yoy * 100:+.1f}% on the year"
    st.markdown(ui.text(f"**AUM ended {year} at {m.money(split['ending_aum'])}{change}**"))
    ui.show(ui.aum_trend(df, year), "trend")

# ---------- Segment profile (Assignment 7, page 2 cards) ----------
st.subheader("Profile of the selected clients")
clients_n, alpha = m.ending_clients(this_year), m.weighted_alpha(this_year)
profile = st.columns(5)
profile[0].metric("Ending clients", f"{clients_n:,}", border=True)
profile[1].metric("Avg AUM per client",
                  m.money(split["ending_aum"] / clients_n) if clients_n else "n/a", border=True)
profile[2].metric("Fee yield (bps)", f"{m.fee_yield_bps(this_year):.1f}", border=True,
                  help="Annualized fees ÷ average AUM")
profile[3].metric("AUM-weighted alpha", m.percent(alpha, 2), border=True,
                  help="Year-to-date at the last month; suspect returns excluded")
profile[4].metric("Alpha signal", m.alpha_signal(alpha), border=True,
                  help="Outperforming at +2% or more, Lagging at -2% or less")
