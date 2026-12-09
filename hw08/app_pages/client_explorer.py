"""Client Explorer: find clients, download the list, and compare one client with its benchmark."""
import pandas as pd
import streamlit as st

from wildcat import metrics as m
from wildcat import ui

year = st.session_state["year"]
st.title("How is each client doing against its benchmark?")
ui.filter_caption()

snaps = ui.shared_filter(st.session_state["clients"])
book = ui.year_end(snaps, year)
ui.stop_if_empty(book)

# ---------- Page filters ----------
steps = [0, 50e3, 100e3, 250e3, 500e3, 1e6, 5e6, 10e6, 25e6, 50e6, 100e6]
one, two, three = st.columns([3, 3, 2], vertical_alignment="bottom")
profiles = sorted(st.session_state["clients"]["risk_profile"].cat.categories)
risk = one.multiselect("Risk profile", profiles, placeholder="All risk profiles", key="risk")
low, high = two.select_slider("Ending AUM range", steps, value=(steps[0], steps[-1]),
                              format_func=m.money, key="aum_range")
hide_suspect = three.toggle("Exclude suspect returns", value=True, key="hide_suspect",
                            help="Leave out clients whose year-end return is flagged as a data error")

listed = book[book["aum"].between(low, high)]
if risk:
    listed = listed[listed["risk_profile"].isin(risk)]
if hide_suspect:
    listed = listed[listed["is_return_suspect"].eq(0)]
ui.stop_if_empty(listed, "No clients match these filters. Widen the AUM range or risk profile.")
listed = listed.sort_values("aum", ascending=False)

# ---------- Client list ----------
ahead = int((listed["active_alpha_ytd"] > 0).sum())
st.subheader(f"{ahead:,} of {len(listed):,} clients beat their benchmark in {year}")
columns = ["client_id", "client", "client_tier", "risk_profile", "advisor", "region", "benchmark",
           "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd"]
shown = listed[columns].copy()
shown["aum"] /= 1e6  # show $M
rates = ["return_ytd", "benchmark_return_ytd", "active_alpha_ytd"]
shown[rates] *= 100  # show percentages


def percent_column(label):
    """A column that shows one decimal and a % sign."""
    return st.column_config.NumberColumn(label, format="%.1f%%")


st.dataframe(shown, hide_index=True, width="stretch", height=360, column_config={
    "client_id": st.column_config.NumberColumn("ID", format="%d"), "client": "Client",
    "client_tier": "Tier", "risk_profile": "Risk profile", "advisor": "Advisor",
    "region": "Region", "benchmark": "Benchmark",
    "aum": st.column_config.NumberColumn("Ending AUM", format="$%.2fM"),
    "return_ytd": percent_column("Return YTD"), "benchmark_return_ytd": percent_column("Benchmark YTD"),
    "active_alpha_ytd": percent_column("Alpha YTD")})
st.download_button("Download this list (CSV)", listed[columns].to_csv(index=False).encode("utf-8"),
                   file_name=f"wildcat_clients_{year}.csv", mime="text/csv",
                   icon=":material/download:")

# ---------- One client ----------
st.divider()
names = dict(zip(listed["client_id"], listed["client"].astype(str)))
pick = st.selectbox("Look closer at one client", list(names), key="client_pick",
                    format_func=lambda i: f"{names[i]} (ID {i})")
now = listed[listed["client_id"] == pick].iloc[0]
alpha = now["active_alpha_ytd"]
suspect = bool(now["is_return_suspect"])

st.markdown(f"**{now['client']}** · {now['client_tier']} · {now['risk_profile']} · "
            f"advisor {now['advisor']} ({now['region']}) · benchmark {now['benchmark']}")
cards = st.columns(4)
cards[0].metric("Ending AUM", m.money(now["aum"]), border=True)
cards[1].metric("Return YTD", m.percent(now["return_ytd"]), border=True)
cards[2].metric("Benchmark YTD", m.percent(now["benchmark_return_ytd"]), border=True)
cards[3].metric("Alpha YTD", m.percent(alpha), border=True, help="Return minus benchmark")
if suspect:
    st.warning("This client's year-end return is flagged as a data error, so read it with care.")

mine = snaps[snaps["client_id"] == pick]
history = mine[mine["year"] == year].copy()
if hide_suspect:  # leave a gap in the line for flagged months
    history.loc[history["is_return_suspect"].eq(1), "return_ytd"] = float("nan")
left, right = st.columns(2)
with left, st.container(border=True, height="stretch"):
    word = "ahead of" if alpha > 0 else "behind"
    st.markdown(f"**{now['client']} finished {year} {abs(alpha) * 100:.1f} points {word} "
                f"{now['benchmark']}**")
    ui.show(ui.return_chart(history, str(now["benchmark"])), "client_return")
with right, st.container(border=True, height="stretch"):
    st.markdown(ui.text(f"**Balance ended {year} at {m.money(now['aum'])}**"))
    ui.show(ui.aum_trend(mine, year), "client_trend")
st.caption("Return YTD compares the balance with the prior December, so deposits and withdrawals "
           "count as performance. Treat it as a guide, not a time-weighted return.")
