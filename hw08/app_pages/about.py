"""About: KPI definitions, data limitations and the audited AI-assisted summary."""
from pathlib import Path

import pandas as pd
import streamlit as st

from wildcat import ui

st.title("About this app")
ui.filter_caption()
st.markdown("Wildcat Capital Insights shows how the firm, each advisor and each client is doing. "
            "It extends the Assignment 7 Power BI report. The text on this page always describes "
            "the **whole firm in 2024**, whatever the sidebar filters say.")

# ---------- Audited summary ----------
st.subheader("2024 summary for the managing director")
summary = (Path(__file__).resolve().parent / "summary_2024.md").read_text(encoding="utf-8")
with st.container(border=True):
    st.badge("AI-assisted, audited", icon=":material/fact_check:", color="blue")
    st.markdown(ui.text(summary))

st.markdown("**Audit: where each number comes from**")
audit = pd.DataFrame([
    ("$12.73B ending AUM", "ending_aum", "test_ending_aum_2024"),
    ("$10.64B a year earlier", "growth_split → ending_aum_ly", "test_growth_split_2024"),
    ("Up 19.6%", "growth_split → aum_yoy_pct", "test_growth_split_2024"),
    ("$2.01B market change", "growth_split → market_change", "test_growth_split_2024"),
    ("About 96% of the increase", "growth_split → market_change ÷ aum_change",
     "$2,007.1M ÷ $2,084.6M = 96.3%; A7 executive summary, audit row 6"),
    ("$77.5M net new money", "net_flows", "test_net_flows_2024"),
    ("0.73% organic growth", "growth_split → organic_growth_rate", "test_growth_split_2024"),
    ("$48.7M in fees", "total_fees", "test_total_fees_2024"),
    ("45.5 bps on billed assets", "effective_fee_rate_bps", "test_effective_fee_rate_2024"),
    ("UHNW rose $1.58B", "growth_by tier → aum_change",
     "$9,647.6M − $8,067.0M; A7 kpi_reconciliation.csv, 2024|UHNW"),
    ("UHNW $8.1M new money", "growth_by tier → net_flows", "test_uhnw_segment_2024"),
    ("Retail $44.2M net flows", "growth_by tier → net_flows",
     "A7 kpi_reconciliation.csv, Net Flows 2024|Retail"),
    ("52% of Retail's gain", "growth_by tier → net_flows ÷ aum_change",
     "$44.2M ÷ $85.7M = 51.6%; A7 executive summary, audit row 14"),
], columns=["Number in the summary", "Metric function", "Test or reconciliation row"])
st.dataframe(audit, hide_index=True, width="stretch", height=35 * (len(audit) + 1) + 3)

# ---------- Definitions ----------
st.subheader("KPI definitions")
st.dataframe(pd.DataFrame([
    ("Ending AUM", "Balance", "Client balances in the last month of the selection; never summed across months"),
    ("Ending clients", "Balance", "Clients with a balance in the last month"),
    ("Net flows", "Flow", "Deposits − withdrawals, summed"),
    ("Total fees", "Flow", "Fee amounts, summed"),
    ("Market change", "Derived", "(Ending AUM − ending AUM last year) − net flows"),
    ("Organic growth rate", "Rate", "Net flows ÷ ending AUM last year"),
    ("Effective fee rate (bps)", "Rate", "Fees × 12 × 10,000 ÷ billed AUM"),
    ("Fee yield (bps)", "Rate", "Fees × 12 × 10,000 ÷ all monthly AUM, billed or not"),
    ("Gap vs. firm (bps)", "Rate", "Advisor fee rate − firm fee rate for the same year and tiers; flagged at ±2 bps"),
    ("AUM-weighted alpha", "Rate", "Return minus benchmark, weighted by AUM, at the last month; suspect returns excluded"),
    ("Alpha signal", "Label", "Outperforming at +2% or more, Lagging at −2% or less, otherwise In line"),
], columns=["KPI", "Type", "Definition"]), hide_index=True, width="stretch", height=35 * 12 + 3)

# ---------- Limitations ----------
st.subheader("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital, its advisors and its clients are made up for MIS3060.
- **Market change is a remainder.** It includes fees and other cash effects as well as investment performance.
- **Suspect returns.** 3,875 client-months (148 at the end of 2024) are flagged as impossible returns. Alpha leaves them out; AUM keeps them.
- **Client returns are balance growth.** Return YTD counts deposits and withdrawals as performance, so it isn't a time-weighted return.
- **Missing fees.** About 6% of client-months have no fee record, which is why fee yield (43.2 bps) is below the effective fee rate (45.5 bps).
- **First year.** Data starts in January 2020, so 2020 has no prior year and shows n/a.
- **Today's tiers.** Clients keep their current tier in every past year.
""")
