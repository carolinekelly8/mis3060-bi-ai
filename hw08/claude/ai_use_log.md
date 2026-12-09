# AI use log

**How AI was used:** Claude (Opus 5.5, in the Claude desktop app) built this assignment from Prompt 1, working in my repo. I pushed it to GitHub and signed in to Streamlit, and Claude deployed it. It wrote the code, the tests and the first draft of every document, including this log.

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

**What was changed:** Claude fixed the errors listed above. I have not changed the code.

## Prompt 2

> where is the app

- **What was used:** the folder location and the commands to run the app on my computer.
- **What was changed:** nothing.
- **Error:** none found.

## Prompt 3

> im signed in and it looks like this *(with a screenshot of my Streamlit Community Cloud page)*

- **What was used:** Claude checked that my push had reached GitHub, filled in the deploy form and deployed the app to https://wildcat-capital-insights-ck.streamlit.app/. It then opened all four pages and confirmed that the app is public.
- **What was changed:** the suggested web address was replaced with a readable one, and the link was added to `README.md`.
- **Error:** none found. The page was blank at first, and loaded after a reload.

## Prompt 4

> where is the ai log located

- **What was used:** the location of this file.
- **What was changed:** nothing.
- **Error:** none found.

## Prompt 5

> add the prompts that ive given you

- **What was used:** Prompts 2 to 5 in this log, which Claude wrote from our conversation.
- **What was changed:** the "to add" placeholders were replaced.
- **Error:** none found.

## Code review

The review findings and decisions are in `README.md`.
