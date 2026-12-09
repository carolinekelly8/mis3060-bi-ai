"""Shared page helpers: the active-filter caption, empty states and the Plotly charts."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m

ACCENT, GREY, DARK = "#0072B2", "#A6A6A6", "#404040"
ALL_TIERS, ALL_REGIONS = 3, 5


def text(value):
    """Escape $ so Streamlit markdown doesn't read two dollar amounts as a formula."""
    return value.replace("$", r"\$")


def filter_caption():
    """Show the active shared filters."""
    s = st.session_state
    tiers = "all tiers" if len(s["tiers"]) == ALL_TIERS else ", ".join(s["tiers"]) or "no tier"
    regions = ("all regions" if len(s["regions"]) == ALL_REGIONS
               else ", ".join(s["regions"]) or "no region")
    st.caption(f"Showing **{s['year']}** · **{tiers}** · **{regions}**")


def stop_if_empty(df, message="No data for this filter combination. "
                              "Choose at least one client tier and one region."):
    """Show a warning and stop the page when there is nothing to show."""
    if df.empty:
        st.warning(message, icon=":material/filter_alt_off:")
        st.stop()


def shared_filter(df, by_region=True):
    """Apply the sidebar's tier (and region) filters; all years stay in, for prior-year math."""
    keep = df["client_tier"].isin(st.session_state["tiers"])
    if by_region:
        keep &= df["region"].isin(st.session_state["regions"])
    return df[keep]


def signed(value):
    """Money with a + sign for gains."""
    label = m.money(value)
    return f"+{label}" if value > 0 else label


def _base(fig, height):
    fig.update_layout(height=height, margin=dict(l=10, r=30, t=34, b=10), template="plotly_white",
                      font=dict(size=13), legend=dict(orientation="h", yref="container", y=0.99, yanchor="top", x=0),
                      hoverlabel=dict(bgcolor="white"))
    return fig


def _money_axis(values):
    """Pick $B or $M for an axis: divisor and d3 tick suffix."""
    return (1e9, "B") if max(abs(v) for v in values) >= 1e9 else (1e6, "M")


def bridge_chart(split):
    """Net flows + market change = total AUM change; blue is new money on every chart."""
    flows, market, total = split["net_flows"], split["market_change"], split["aum_change"]
    div, unit = _money_axis([flows, market, total])
    heights = [flows, market, total]
    fig = go.Figure(go.Bar(
        x=["Net flows", "Market change", "Total AUM change"],
        y=[v / div for v in heights], base=[0, flows / div, 0],
        marker_color=[ACCENT, GREY, DARK], width=0.55,
        text=[signed(v) for v in heights], textposition="outside", cliponaxis=False,
        hovertemplate="%{x}: %{text}<extra></extra>"))
    for x0, level in [(0, flows), (1, total)]:  # connector lines between steps
        fig.add_shape(type="line", x0=x0, x1=x0 + 1, y0=level / div, y1=level / div,
                      line=dict(color=GREY, width=1, dash="dot"))
    tops = [0, flows / div, total / div]
    span = max(tops) - min(tops)
    fig.update_yaxes(tickformat="$~f", ticksuffix=unit, zeroline=True, zerolinecolor=DARK,
                     range=[min(tops) - (0.15 * span if min(tops) < 0 else 0),
                            max(tops) + 0.15 * span])
    return _base(fig, 360)


def split_chart(table, column):
    """Stacked bars (net flows + market change) per segment, largest AUM change on top."""
    t = table.sort_values("aum_change")
    div, unit = _money_axis(list(t["market_change"]) + list(t["aum_change"]))
    fig = go.Figure()
    for kpi, name, color in [("net_flows", "Net flows", ACCENT),
                             ("market_change", "Market change", GREY)]:
        fig.add_bar(y=t[column], x=t[kpi] / div, name=name, orientation="h", marker_color=color,
                    customdata=[signed(v) for v in t[kpi]],
                    hovertemplate="%{y} " + name.lower() + ": %{customdata}<extra></extra>")
    # Label the total of each bar at its end
    ends = t[["net_flows", "market_change"]].clip(lower=0).sum(axis=1) / div
    fig.add_scatter(y=t[column], x=ends, mode="text", text=["  " + signed(v) for v in t["aum_change"]],
                    textposition="middle right", showlegend=False, hoverinfo="skip",
                    cliponaxis=False)
    low = min(0, (t[["net_flows", "market_change"]].clip(upper=0).sum(axis=1) / div).min())
    high = ends.max()
    fig.update_layout(barmode="relative")
    fig.update_xaxes(tickformat="$~f", ticksuffix=unit, zeroline=True, zerolinecolor=DARK,
                     range=[low * 1.05, high + 0.28 * (high - low)])
    return _base(fig, 110 + 46 * len(t))


def share_chart(table, column):
    """Share of AUM growth that is new money; the top segment is highlighted."""
    t = table.sort_values("share")
    top = t["share"].max()
    fig = go.Figure(go.Bar(
        y=t[column], x=t["share"] * 100, orientation="h", width=0.55,
        marker_color=[ACCENT if v == top else GREY for v in t["share"]],
        text=[f"{v:.0%}" for v in t["share"]], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:.1f}% of growth from new money<extra></extra>"))
    low, high = min(0, t["share"].min() * 100), max(0, top * 100)
    fig.update_xaxes(ticksuffix="%", zeroline=True, zerolinecolor=DARK,
                     range=[low * 1.15, high * 1.18 if high else 1])
    return _base(fig, 360)


def aum_trend(df, year):
    """Month-end AUM for every year, with the selected year in the accent color."""
    s = df.groupby("month", as_index=False)["aum"].sum()
    div, unit = _money_axis(s["aum"])
    chosen = s[s["month"].dt.year == year]
    fig = go.Figure()
    for part, color, width, name in [(s, GREY, 2, "All years"), (chosen, ACCENT, 4, str(year))]:
        fig.add_scatter(x=part["month"], y=part["aum"] / div, mode="lines", name=name,
                        line=dict(color=color, width=width),
                        customdata=[m.money(v) for v in part["aum"]],
                        hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>")
    last = chosen.iloc[-1]
    fig.add_annotation(x=last["month"], y=last["aum"] / div, text=f"<b>{m.money(last['aum'])}</b>",
                       showarrow=False, yshift=16, font=dict(color=ACCENT))
    fig.update_yaxes(tickformat="$~f", ticksuffix=unit, rangemode="tozero")
    return _base(fig, 300)


def return_chart(history, benchmark):
    """A client's year-to-date return against its benchmark, month by month."""
    fig = go.Figure()
    for col, name, color in [("benchmark_return_ytd", benchmark, GREY),
                             ("return_ytd", "Client", ACCENT)]:
        fig.add_scatter(x=history["month"], y=history[col] * 100, mode="lines+markers", name=name,
                        line=dict(color=color, width=3), connectgaps=False,
                        hovertemplate="%{x|%b %Y}: %{y:.1f}%<extra>" + name + "</extra>")
    fig.update_yaxes(ticksuffix="%", zeroline=True, zerolinecolor=DARK)
    fig.update_xaxes(dtick="M1", tickformat="%b")
    return _base(fig, 320)


def show(fig, key):
    """Draw a Plotly chart at full width without the toolbar."""
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False})


def top_clients(snaps, n=10):
    """The n largest clients of a one-month client table."""
    return snaps.nlargest(n, "aum")


def year_end(snaps, year):
    """Client rows at the last month of a year."""
    rows = snaps[snaps["year"] == year]
    return rows[rows["month"] == rows["month"].max()]


def delta_vs_last_year(split, year):
    """Text for the YoY delta of an Ending AUM card (None in the first year)."""
    if pd.isna(split["aum_yoy_pct"]):
        return None
    return f"{split['aum_yoy_pct'] * 100:+.1f}% vs {year - 1}"
