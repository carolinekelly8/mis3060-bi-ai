"""Wildcat Capital Insights: entry point. Page config, data load, shared sidebar, navigation."""
import streamlit as st

from wildcat.data import build_monthly, client_snapshots, load_tables

st.set_page_config(page_title="Wildcat Capital Insights", page_icon=":material/monitoring:",
                   layout="wide")


@st.cache_data(show_spinner="Loading Wildcat Capital data...")
def load_app_data():
    """Read the CSVs once and return the two tables every page uses."""
    tables = load_tables()
    return build_monthly(tables), client_snapshots(tables)


monthly, clients = load_app_data()
# Pages read these instead of the raw files
st.session_state["monthly"] = monthly
st.session_state["clients"] = clients

# Shared filters live here, so they show on every page; key= keeps the choices when pages change
years = sorted(monthly["year"].unique(), reverse=True)
tiers = ["UHNW", "HNW", "Retail"]
regions = sorted(monthly["region"].unique())
with st.sidebar:
    st.header("Filters")
    st.selectbox("Year", years, key="year")  # newest first, so 2024 is the default
    st.multiselect("Client tier", tiers, default=tiers, key="tiers")
    st.multiselect("Region", regions, default=regions, key="regions")
    st.caption("These filters apply to every page.")

page = st.navigation([
    st.Page("app_pages/growth_overview.py", title="Growth Overview",
            icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon=":material/badge:"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon=":material/group:"),
    st.Page("app_pages/about.py", title="About", icon=":material/info:"),
])
page.run()
