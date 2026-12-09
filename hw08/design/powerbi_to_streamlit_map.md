# Power BI → Streamlit map

## Assignment 7, page 1: Growth Drivers → Growth Overview

![Growth Drivers](a7_page1_growth_drivers.png)

| Power BI visual | Streamlit element | Kept, changed or added |
|---|---|---|
| Year slicer (single select) | Sidebar `st.selectbox` | Kept; now applies to every page. The "(Blank)" option is gone. |
| Region slicer | Sidebar `st.multiselect` | Changed: several regions at once. |
| *(tier was a drill-through)* | Sidebar `st.multiselect` | **Added**: tier is a shared filter. |
| 4 cards: Ending AUM, net flows, market change, organic growth | `st.metric` | Kept. The YoY comparison is a colored delta. |
| Market change caveat | `st.caption` | Kept. |
| Waterfall | Plotly bars with a `base` | Changed: Power BI colors a waterfall only by up or down, so net flows was grey there and blue everywhere else. Here blue always means new money. |
| Stacked bars by tier; by region | Plotly stacked bars | Kept. Changed: the label at the end shows the total change. |
| Share of growth from new money, by tier | Plotly bars, one accent | Kept, including leaving out tiers whose AUM fell. |
| Dynamic insight titles | Python f-strings | Kept; tested in every year, including 2022 when AUM fell. |
| *(none)* | Plotly line, AUM trend 2020–2024 | **Added** |
| *(none)* | `st.expander` with tables | **Added**: the numbers behind the charts. |

## Assignment 7, page 2: Segment Detail → Growth Overview and Advisor Explorer

![Segment Detail](a7_page2_segment_detail.png)

| Power BI visual | Streamlit element | Kept, changed or added |
|---|---|---|
| Drill-through on tier, back button | Sidebar tier filter | Changed: no right-click needed, and it works on every page. |
| Cards: Ending AUM, clients, avg AUM, fee yield, alpha, signal | `st.metric` on Growth Overview | Kept ("Profile of the selected clients"). |
| Line: segment AUM by month | AUM trend on Growth Overview | Changed: shows all five years with the chosen year highlighted. |
| Top 10 clients table with data bars | `st.dataframe` with `ProgressColumn` on Advisor Explorer | Changed: top 10 per advisor. The tier's largest clients are at the top of Client Explorer. |

## New in Streamlit

| Feature | Where |
|---|---|
| Scorecard of all 25 advisors with fee gap vs. firm and a flag | Advisor Explorer |
| One-advisor drill-down | Advisor Explorer |
| Client filters, CSV download, return vs. benchmark chart | Client Explorer |
| KPI definitions, limitations, audited summary | About |
| Automated tests (`pytest`) | `tests/` |

## Side by side

![Side by side](side_by_side_growth.png)
