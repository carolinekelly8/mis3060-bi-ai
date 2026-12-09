# App spec: Wildcat Capital Insights

Assignment 7's Power BI report answered "Where did 2024 growth come from?" This app rebuilds it in Streamlit and adds advisor and client drill-downs. The numbers must match Assignment 6 and Assignment 7.

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| Growth Overview | Managing director | Did AUM growth come from markets or new money, and from which tiers and regions? |
| Advisor Explorer | Managing director, head of advisors | How is each advisor doing, and is their pricing in line with the firm? |
| Client Explorer | Advisors | How is each client doing against their benchmark? |
| About | Anyone who wants to check a number | What does each KPI mean, and can I trust it? |

## 2. Design from Power BI

The Assignment 7 screenshots are `design/a7_page1_growth_drivers.png` and `design/a7_page2_segment_detail.png`. The visual-by-visual map, with everything kept, changed or added, is in [`design/powerbi_to_streamlit_map.md`](design/powerbi_to_streamlit_map.md).

| Assignment 7 page | Streamlit page | Summary |
|---|---|---|
| 1 Growth Drivers | Growth Overview | Every card and chart rebuilt; AUM trend added |
| 2 Segment Detail (drill-through by tier) | Growth Overview (profile cards) and Advisor Explorer (top 10 clients) | Drill-through becomes the sidebar tier filter, which any page can use |
| *(none)* | Advisor Explorer, Client Explorer, About | New |

## 3. Data plan

| Page | Table | Grain |
|---|---|---|
| Growth Overview | `build_monthly()` | month × client tier × advisor (4,500 rows) |
| Advisor Explorer | `build_monthly()`; `client_snapshots()` for the top 10 | same; client × month |
| Client Explorer | `client_snapshots()` | client × month (129,547 rows) |
| About | none (static text) | |

| Type | Measures | Rule |
|---|---|---|
| **Balances** | Ending AUM, Ending AUM LY, ending clients | Last month in the selection. Never summed across months. |
| **Flows** | Net flows (deposits − withdrawals), total fees | Summed over the selection. |
| **Derived** | Market change | (Ending AUM − Ending AUM LY) − net flows |
| **Rates** | Organic growth, effective fee rate, fee yield, AUM-weighted alpha | Recomputed from sums, never averaged. Alpha leaves out suspect returns. |

2020 is the first year, so anything that needs a prior year is NaN and shows as n/a, not zero.

## 4. Shared state

| Filter | Where | Scope |
|---|---|---|
| Year (`key="year"`), client tier (`key="tiers"`), region (`key="regions"`) | Sidebar, created in `streamlit_app.py` | **Every page.** Stored in `st.session_state`, so choices survive a page change. |
| Advisor to look at | Advisor Explorer | That page only |
| Risk profile, AUM range, exclude suspect returns, client to look at | Client Explorer | That page only; resets when you leave |

Two deliberate exceptions:
- **The firm fee rate** on Advisor Explorer uses the year and tier filters but not region, so the yardstick stays the same when you look at one region.
- **The About summary** always describes the whole firm in 2024, and says so.
