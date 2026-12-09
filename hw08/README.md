# Wildcat Capital Insights

**App URL:** https://wildcat-capital-insights-ck.streamlit.app/

MIS3060 Business Intelligence with AI · Villanova University · Assignment 8

A Streamlit app that shows how the firm, each advisor and each client is doing. It extends my Assignment 7 Power BI report.

## Pages

| Page | Question it answers | Assignment 7 page |
|---|---|---|
| Growth Overview | Did AUM growth come from markets or new money? | Replaces page 1, Growth Drivers, and the cards of page 2, Segment Detail |
| Advisor Explorer | How is each advisor doing, and is their pricing in line with the firm? | Extends page 2 (top 10 clients, now per advisor) |
| Client Explorer | How is each client doing against their benchmark? | New |
| About | What do the KPIs mean, and can I trust them? | New |

Year, client tier and region in the sidebar apply to every page. The design is in [`spec.md`](spec.md) and [`design/powerbi_to_streamlit_map.md`](design/powerbi_to_streamlit_map.md).

## Run it

From the `hw08/` folder:

```
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Test it

```
pip install pytest
pytest -q
```

```
..................................                                       [100%]
34 passed in 1.14s
```

The expected values come from `hw06/reports/`, `hw06/powerbi/measures.md` and `hw07/reports/kpi_reconciliation.csv`.

## Reconciliation

2024, all tiers, all regions:

| KPI | On screen (Growth Overview) | Assignment 6 value | Assignment 7 Power BI card | Match |
|---|---|---|---|---|
| Ending AUM | $12.73B | $12,729,572,078.86 | $12.73bn | Yes |
| Net flows | $77.5M | $77,513,055.26 | $77.51M | Yes |
| Organic growth rate | 0.73% | 0.0072817 | 0.73% | Yes |

Screenshots of every page are in `screenshots/`. A Power BI page next to its Streamlit page is in `design/side_by_side_growth.png`.

## Claude Code review findings

Claude reviewed the whole `hw08/` folder in the session that built it: balances vs. flows, caching, empty states and deployment.

| # | Finding | Decision | Reason |
|---|---|---|---|
| 1 | **Deployment.** The repo's main `.gitignore` ignores `*.csv`, so the app's data would not be pushed and the deployed app would fail. | **Fixed** | `hw08/.gitignore` now allows `data/wildcat/*.csv`. |
| 2 | **Deployment.** `st.metric(delta_arrow=...)` doesn't exist in Streamlit 1.50, the minimum in `requirements.txt`. | **Fixed** | The option was removed. The tests and pages were rerun on 1.50. |
| 3 | **Correctness.** The share-of-growth title could report more than 100% (Retail, 2023: 119%). | **Fixed** | The title now says that new money more than explains the gain. |
| 4 | **Caching.** `@st.cache_data` hands each page run its own copy of both tables, which is slower than sharing one. | **Won't fix** | Copies mean that no page can change another page's data. The tables are small enough. |
| 5 | **State.** Client Explorer's own filters reset when you leave the page. | **Won't fix** | They are page-specific by design (`spec.md`, part 4). The shared filters do persist. |
| 6 | **Balances vs. flows.** No errors. Ending AUM and clients use only the last month; flows and fees are summed. | **No change** | Covered by the trap tests. |
| 7 | **Empty states.** No errors. Clearing the tiers or regions shows a warning on every data page. | **No change** | Checked in all 700 filter combinations. |

## Known limitations

- The data is synthetic.
- **Market change** is whatever net flows don't explain, so it includes fees and other cash effects.
- **Client returns** count deposits and withdrawals as performance, so they are a guide only.
- **Suspect returns** (3,875 client-months) are left out of alpha but kept in AUM.
- About 6% of client-months have no fee record.
- An advisor's **fee gap** partly reflects client mix, because larger clients pay lower rates.
- The free app sleeps when nobody uses it and takes a minute to wake up.
