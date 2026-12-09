# AI use log

**How AI was used:** Claude (Opus 5.5, in the Claude desktop app) built this assignment from one prompt, working in my repo. It wrote the code, the tests and the first draft of every document, including this log.

## Prompt 1

> "HW08_Streamlit_Multipage_App.md" *(attached)* do this entire assignment for me

**What Claude read first:** my Assignment 6 measures and reconciled values, my Assignment 7 report screenshots and design notes, and the clean CSVs in `ice13/`. The ICE 13 code files weren't in the repo, so Claude rebuilt that layer from the business rules in the assignment.

**What was used, by stage:**

| Stage | What Claude produced | How it was checked |
|---|---|---|
| Data and metrics | `wildcat/data.py`, `wildcat/metrics.py` | 34 tests. 56 values (every year and tier) compared with the Assignment 6 Power BI export: 56 matched. |
| Screenshot to page | Growth Overview, rebuilt from the Assignment 7 page 1 screenshot | Cards compared with Power BI, see `README.md`; `design/side_by_side_growth.png` |
| Explorers | Advisor Explorer, Client Explorer | All four pages run under 700 combinations of page, year, tier and region: no errors |
| Summary | `app_pages/summary_2024.md` | Audit table on the About page |

### Errors Claude made that the checks caught

1. **It used an option that the required Streamlit version doesn't have.** The advisor cards used `st.metric(delta_arrow=...)`. That worked on Streamlit 1.68, but `requirements.txt` promises 1.50 or newer. Running the pages on 1.50 gave `TypeError: MetricMixin.metric() got an unexpected keyword argument 'delta_arrow'`. It was removed.
2. **A chart title made no sense.** For 2023 it said "Retail got 119% of its growth from new money". Net flows ($51.9M) were larger than Retail's gain ($43.6M) because market change was negative. The title now says that new money more than explains the gain.
3. **Small display errors.** The legend covered the top bar of the tier chart, a comparison label was cut off, and negative axis labels read "$−200M". All three showed up in the screenshots and were fixed.

## Prompt 2

*(to add)*

## Prompt 3

*(to add)*

## Prompt 4

*(to add)*

## Code review

The review findings and decisions are in `README.md`.
