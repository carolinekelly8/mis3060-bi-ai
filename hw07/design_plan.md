# HW7 Design Plan — Where Did 2024 Growth Come From?

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director, a busy executive who reads the report on a screen and is comfortable with AUM, net flows and client tiers, but not with DAX.
- **Question:** *Where did 2024 growth come from — markets or new money — and which client segments and regions drove it?*
- **What the reader must conclude in 10 seconds:**
  - 2024 AUM grew $2.08B (+19.6%) to $12.73B, and about 96% of that was market change.
  - Net new money added only $78M, an organic growth rate of 0.73%.
  - UHNW clients and the Northeast and Mid-Atlantic regions account for most of the dollars.
  - Retail is the only tier where new money is a meaningful share of growth.

## 2. Wireframes

| Page 1 — Growth Drivers | Page 2 — Segment Detail (drill-through) |
|---|---|
| ![Page 1 wireframe](design/wireframe_page1.png) | ![Page 2 wireframe](design/wireframe_page2.png) |

Each box names the visual, its fields or measures, and the question it answers. The script that draws them is `design/make_wireframes.py`.

## 3. Visual choices (Week 11 framework)

| Visual | Data types | Measures | Analysis type | Why this visual |
|---|---|---|---|---|
| 4 KPI cards | none (single values) | 1 each; Ending AUM also has a comparison subtitle | Status / headline | A card is the fastest read for one number. Ending AUM carries AUM YoY % ("+19.58% vs 2023 ($10.64bn)") so the size and growth read together. |
| Waterfall | 1 categorical (Growth Component: Net flows, Market change) | 1 (`Growth Amount`), plus the automatic Total | Composition of a change, a bridge | A waterfall is the standard way to show how parts add up to a change. The reader sees the $78M step next to the $2,007M step and the $2,085M total. |
| Stacked bar by tier | 1 categorical (3 tiers) | 2 additive flows (Net Flows, Market Change) | Comparison across categories + composition within each | Horizontal bars handle the category labels, and stacking works because both parts are flows that add to the AUM change. Sorted by market change, largest first. Net flows is the one accent colour (blue) and market change is grey. |
| Stacked bar by region | 1 categorical (5 regions) | 2 flows | Same as above | Same encoding as the tier chart, so the two can be compared at a glance. |
| Bar: share of growth from new money | 1 categorical (tier) | 1 ratio (Flow Share of Growth) | Comparison / ranking | A ratio can't be stacked or summed, so it gets a simple bar from zero. A field-value colour measure highlights only the top tier, which is the one accent. Tiers whose AUM fell are left out, because a share of a negative change has no meaning. |
| Page 2 cards (6) | none | 1 each, including a text measure (Alpha Signal) | Segment profile | These are the required segment KPIs; cards keep them scannable. |
| Line: segment AUM by month | 1 ordinal (month) | 1 balance (Ending AUM) | Trend over time | A line suits a balance over ordered time. Each month shows its own month-end balance, so nothing is added across dates. |
| Table: top 10 clients | 2 identifiers (client_id, name) | 2 (Ending AUM, alpha) | Ranking / lookup | A table is the right tool when readers need exact names and values. Data bars on Ending AUM give a quick sense of size, which is the required conditional formatting. |

**Principles applied:**
- **Bars from zero:** bars start at zero, and the forced axis minimum was removed so negative years still draw from zero. See the critique log.
- **One accent colour:** blue (#0072B2) for new money and the highlighted bar, grey for everything else.
- **Accessible colours:** the palette is colour-blind safe (Okabe–Ito blue and vermillion), and every visual has data labels so meaning never depends on colour alone.
- **Sorting:** charts are sorted by value.
- **Insight titles:** titles state the finding through dynamic measures.

## 4. Interaction plan

- **Slicers:**
  - `dim_date[year]`: dropdown, single select, saved with 2024 selected. Every number on the page is a one-year comparison.
  - `dim_advisor[region]`: dropdown, nothing selected (All).
- **Edited interactions:** none. Every visual keeps the default cross-filtering, so clicking a tier or region bar filters the rest of the page. The filter audit in `README.md` confirms that nothing changes a number silently.
- **Drill-through:** right-click a bar in the tier chart (or the flow-share chart), then choose Drill through → Segment Detail.
  - **Page 2 setup:** it has `dim_client[client_tier]` as its drill-through field with Keep all filters On, so the year and region carry over. It is hidden in view mode and has a back button.
  - **Dynamic subtitle:** names the tier, the year and any region (SELECTEDVALUE).
- **Tooltips:** the default tooltips, with formatted values. No report-page tooltip.

## 5. Prototype with Claude (before Power BI)

- **Extract:** `scripts/00_make_extract.py` builds `data/growth_extract.csv`, with 75 rows at year × tier × region. Region comes from `dim_advisor` via the fact's `advisor_id`, the same relationship as the model.
  - **Balance vs flow:** `data/README.md` labels `ending_aum` and `ending_aum_ly` as balances and `net_flows` and `market_change` as flows.
  - **Review:** Claude Code's review and the changes made are in `README.md`.
- **Prototypes:** four options in `design/prototypes/`, all available in Power BI Desktop and built from the 2024 rows only. Balances are added across tiers and regions within one year, never across years.

| Option | Week 11 assessment |
|---|---|
| 1 Waterfall (firm) | Best for the headline question: it is a bridge from last year's AUM to this year's, and it makes the $78M vs $2,007M contrast obvious. It shows only one level, though, with no segments. |
| 2 Stacked bars by tier and by region | Compares segments in dollars and shows the composition at once. The flow segments are tiny next to UHNW market change, so the "where does new money matter" story is hard to read. |
| 3 100% stacked bars | Normalises each segment to its share, so Retail's 52% stands out. But it hides size (UHNW's $1.58B looks the same as Retail's $86M), and a 100% bar is meaningless when a segment's AUM falls. |
| 4 Clustered bars, a small panel per tier | Shows flows vs market inside each tier, but each panel has its own scale, so panels can't be compared, and it is the busiest option. |

**Decision:**
- **Built:** Option 1 for the firm split and Option 2 for the tier and region splits. They answer "how much" and "which segments".
- **Instead of Option 3:** a simple bar of the share of growth from new money, with the field-value colour measure. It keeps Option 3's insight without the 100% stacking problems, and it can use fx colour, which a chart with a legend cannot.
- **Rejected:** Option 4, because of the unequal scales.

**What Claude got wrong:**
1. **Option 4's region labels.** The first version of Option 4 labelled the bars wrong. The panels shared one y-axis but each was sorted separately, so UHNW Mid-Atlantic's $500M bar was labelled "Southeast". It was fixed with a single region order for all panels.
2. **The assignment's Market Change formula.** `(Ending AUM − Ending AUM LY) − Net Flows` returns the whole $8.13B balance for 2020, because DAX treats a blank LY as 0. The measure adds a guard so it returns blank when LY is blank, and the 2020 row is reconciled (both sides blank).
3. **AUM-Weighted Alpha in ICE12.** The starting file's measure averaged every month and included suspect rows. It was replaced with the HW6 version: last snapshot, suspects excluded.
4. **The dynamic titles, found in the Part E critique.** They assumed AUM grew. For 2022 they said "Retail drove the most growth (−$24M)" and "every region grew mainly from markets". They were rewritten to handle a fall; see `claude/design_critique.md`.
5. **Adding balances across years.** Claude did *not* do this. All prototypes and checks use one year's balances, and `data/README.md` states the rule.

## 6. Claude-assisted formatting measure: `Flow Share Color` (field-value colour)

**Claude's draft** (`claude/dax_drafts.md`):
```DAX
Flow Share of Growth =
DIVIDE ( [Net Flows], [Ending AUM] - [Ending AUM LY] )

Flow Share Color =
VAR ThisShare = [Flow Share of Growth]
VAR MaxShare =
    MAXX ( ALLSELECTED ( dim_client[client_tier] ), [Flow Share of Growth] )
RETURN
    IF ( ThisShare = MaxShare, "#0072B2", "#BFBFBF" )
```

**Final DAX in `hw07.pbix`:**
```DAX
Flow Share of Growth =
-- Share of growth from new money is only defined when AUM grew
IF ( [AUM Change] > 0, DIVIDE ( [Net Flows], [AUM Change] ) )

Flow Share Color =
VAR ThisShare = [Flow Share of Growth]
VAR MaxShare =
    IF ( ISINSCOPE ( dim_advisor[region] ),
         MAXX ( ALLSELECTED ( dim_advisor[region] ), [Flow Share of Growth] ),
         MAXX ( ALLSELECTED ( dim_client[client_tier] ), [Flow Share of Growth] ) )
RETURN IF ( ThisShare = MaxShare, "#0072B2", "#A6A6A6" )
```
Applied with Format → Bars → Colour → *fx* → Field value → `Flow Share Color`, on the share-of-growth bar chart.

**What changed and why:**
1. **`AUM Change` instead of the inline subtraction, with a guard.** `AUM Change` returns blank when there is no prior year. The share is now defined only when AUM grew. Otherwise a tier whose AUM *fell* gets a negative "share" (Retail was −206% in 2022), and the max-share rule would highlight a meaningless bar.
2. **`ISINSCOPE` branch.** The draft only worked on a tier axis. The final version also works when the visual is on region, so the same measure can be reused.
3. **Grey #BFBFBF → #A6A6A6.** The darker grey gives the non-highlighted bars enough contrast against the white background while blue stays the single accent.
4. **Kept from the draft:** `ALLSELECTED`, so the highlight follows the slicers. The colour logic is still Claude's idea, and the measure's behaviour was checked for 2022, 2023 and 2024.

**Also Claude-assisted:** the `Title Growth Drivers` insight title went through the same draft → test → fix cycle (Part E). The final version handles a year in which AUM fell.
