# Part E — Design critique with Claude

> With my instructor's permission, the critique and the decisions below were made by Claude in the same session that built the report (see `README.md`). The before and after screenshots are real captures from `hw07.pbix`.

## Input

- **Screenshots:** `dashboard/page1.png` (Year = 2024) and `dashboard/page2.png` (after a drill-through on UHNW).
- **Audience:** the managing director.
- **Question:** *Where did 2024 growth come from, markets or new money, and which client segments and regions drove it?*
- **Method:** a critique against the Week 11 checklist: chart type for the data and question, sorting, one accent colour, bars from zero, insight titles, clutter, labels and accessibility. Beyond the screenshots, the critique also changed the year slicer to every other year, to test whether the dynamic titles hold.

## Top three changes recommended

1. Make the dynamic titles hold in any year, including years when AUM falls.
2. Let the bars show negative market change.
3. Make the meaning of the waterfall's colours consistent with the rest of the page.

## Suggestions and decisions

| # | Suggestion (Week 11 principle) | Decision | Reason |
|---|---|---|---|
| 1 | **Insight titles must stay true.** The titles assume growth. With 2022 selected, the waterfall says "markets drove 111% of AUM growth (−$0.78B)", the tier chart says "Retail drove the most growth (−$24M), 306% of it from markets", and the region chart says "every region grew mainly from markets", although AUM fell $702M. | **Accept** (done) | An insight title that can state something false is worse than a plain title. The four title measures were rewritten to handle a fall. For example, "In 2022, AUM fell $0.70B: markets took away $0.78B while net new money added $75.6M", and the tier and region titles now name the *largest change*, with its sign. See the before and after below. |
| 2 | **Bars from zero, and show all of the data.** The tier and region bars had their value axis forced to start at 0, so in 2022 the negative market-change segments weren't drawn at all, and the bars showed only net flows. | **Accept** (done) | Removing the forced minimum still keeps the bars anchored at zero, and now negative values extend left of zero, as they should. |
| 3 | **The share-of-growth chart is meaningless when AUM falls.** For 2022 it highlighted UHNW at −2% (the "max" of negative shares) and showed Retail at −206%. | **Accept** (done) | `Flow Share of Growth` now returns blank when a segment's AUM fell. The title explains it ("AUM fell in every tier in 2022, so there is no growth to split"), and so does the alt text. |
| 4 | **Use one consistent meaning for colour.** In the waterfall, Net flows is grey like Market change, but blue means "new money" everywhere else on the page. | **Reject** | Power BI's waterfall colours by sentiment only (increase, decrease, total) and can't colour a single category. Turning it into a stacked bar would lose the bridge to the total, which is the waterfall's whole point. The data labels and the category names make the step clear. |
| 5 | **Reduce clutter in the year slicer.** It lists "(Blank)" as an option. | **Adapt** | The blank comes from ICE12's inactive `dim_client[client_since] → dim_date` relationship: 1,532 clients joined before 2020, outside `dim_date`'s range. It doesn't change any number, and the slicer is single select and saved on 2024. Rather than add a hidden visual-level filter, which would make the filter audit harder to read, it is documented in the README's filter audit. |
| 6 | **Make small values visible.** In the tier chart, UHNW's net-flow segment ($8M) is invisible next to $1,572M of market change. | **Reject** | That near-invisibility *is* the finding. The share-of-growth chart beside it answers "where does new money matter" on a proper scale. |
| 7 | **Lines don't have to start at zero.** On Page 2, the monthly UHNW line starts at $0, which flattens the 2024 rise from about $8.1B to $9.6B. | **Reject** | For an executive audience, an honest scale is better than a dramatic one. The data labels and the "+19.58%" comparison on Page 1 already give the size of the rise. |
| 8 | **Keep the table readable.** On Page 2, the dark blue data bars made the Ending AUM figures hard to read. | **Adapt** (done during the build) | The data bars were kept, because they are the required conditional formatting, and recoloured light blue (#9ECAE1) so the figures stay readable. The column width was left as is. |

## One claim Claude made about the page that was wrong

**The page itself stated false things.** Claude wrote the dynamic title measures, and the Page 1 region title stated **"every region grew mainly from markets"** as a fixed sentence. For 2022 that is false: AUM *fell* in the Mid-Atlantic, Northeast and Southeast regions. The tier title called a −$24M change "the most growth".

Claude's earlier check had only looked at 2024, so it called the titles "correct". Testing every year in the slicer exposed the error. The new region title computes its claim instead: "Northeast had the largest AUM change (−$341M); markets moved AUM more than net flows in 5 of 5 regions".

## Before and after (Page 1, Year = 2022)

**Before.** The titles claim growth in a year when AUM fell, the negative market change is cut off in the tier and region bars, and the share chart highlights −2%:

![Before](before.png)

**After.** The titles describe the fall correctly, the negative bars are drawn from zero, and the share chart explains that no tier grew:

![After](after.png)

**After the change:**
- The report was saved back on 2024: `dashboard/page1.png` was retaken, and the 2024 titles still read the same way.
- The reconciliation was re-run and still matches 45/45. No measure that is reconciled was changed.
