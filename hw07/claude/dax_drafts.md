# Claude drafts — DAX for HW7 (unreviewed)

These are **Claude's drafts**. Paste them into the `_Measures` table, test them, and record what you changed and why in `design_plan.md` §6. Numbers in the comments come from `data/growth_extract.csv` (2024).

---

## 1. Market Change (required)
```DAX
Market Change =
VAR LY = [Ending AUM LY]
RETURN
    IF ( ISBLANK ( LY ), BLANK (),             -- 2020: no prior year
         ( [Ending AUM] - LY ) - [Net Flows] )
```
- **Why there's a guard:** the assignment's version gives the wrong answer for 2020. `[Ending AUM LY]` is blank there, and DAX treats a blank as 0 when subtracting. So 2020 would show the whole $8.13B balance as "market change." The extract leaves 2020 blank, so this version matches it.
- **Expected for 2024, firm level:** 2,007,087,286.60. Format: Currency, 0 decimals.

## 2. Waterfall / split support (optional)
The waterfall needs a category axis with two steps. Create a disconnected table: **Modeling → New table**.
```DAX
Growth Component = DATATABLE ( "Component", STRING, "Sort", INTEGER,
                               { { "Net flows", 1 }, { "Market change", 2 } } )
```
Sort `Component` by `Sort`. Then:
```DAX
Growth Amount =
SWITCH ( SELECTEDVALUE ( 'Growth Component'[Component] ),
    "Net flows",     [Net Flows],
    "Market change", [Market Change] )
```
- Put `Growth Component[Component]` in the waterfall's **Category** and `Growth Amount` in **Y-axis**. The Total bar then equals Ending AUM − Ending AUM LY: $2.08B for 2024.
- For the tier and region splits, use a stacked bar with `client_tier` or `region` on the axis and two values, `[Net Flows]` and `[Market Change]`. You don't need this table for those.

## 3. Formatting measure: field-value color (one accent)
For a bar chart of **share of growth from new money** by tier or region:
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
- **Where it goes:** Format → Bars → Color → *fx* → Field value → `Flow Share Color`.
- **Highlighted bar for 2024:** Retail, 52%.
- **Region version:** swap `dim_client[client_tier]` for `dim_advisor[region]`.
- **Watch out:** Power BI turns off fx bar colors when the visual has a **Legend**. A stacked bar with Net Flows and Market Change as two values can't use this.

## 4. Formatting measure: dynamic insight title
```DAX
Title Growth Drivers =
VAR Yr     = SELECTEDVALUE ( dim_date[year] )
VAR Chg    = [Ending AUM] - [Ending AUM LY]
VAR Mkt    = [Market Change]
VAR Flows  = [Net Flows]
VAR MktPct = DIVIDE ( Mkt, Chg )
RETURN
    IF ( ISBLANK ( Mkt ) || ISBLANK ( Yr ),
         "Select one year to see what drove AUM growth",
         "In " & Yr & ", markets drove " & FORMAT ( MktPct, "0%" )
             & " of AUM growth (" & FORMAT ( Mkt / 1e9, "$#,0.00" ) & "B); net new money added "
             & FORMAT ( Flows / 1e6, "$#,0" ) & "M" )
```
- **Where it goes:** Format → Title → Text → *fx* → Field value.
- **Expected for 2024:** "In 2024, markets drove 96% of AUM growth ($2.01B); net new money added $78M".

## 5. Dynamic alt text (Format → General → Alt text → *fx*)
```DAX
Alt KPI Ending AUM =
"Ending AUM for " & SELECTEDVALUE ( dim_date[year], "the selected years" ) & " is "
    & FORMAT ( [Ending AUM] / 1e9, "$#,0.00" ) & "B, "
    & FORMAT ( [AUM YoY %], "+0.0%;-0.0%" ) & " versus the prior year."

Alt Waterfall =
"Waterfall of AUM change for " & SELECTEDVALUE ( dim_date[year] ) & ": net flows "
    & FORMAT ( [Net Flows] / 1e6, "$#,0" ) & "M and market change "
    & FORMAT ( [Market Change] / 1e9, "$#,0.00" ) & "B, a total change of "
    & FORMAT ( ( [Ending AUM] - [Ending AUM LY] ) / 1e9, "$#,0.00" ) & "B."

Alt Split by Tier =
VAR T =
    ADDCOLUMNS ( ALLSELECTED ( dim_client[client_tier] ),
        "@chg", [Ending AUM] - [Ending AUM LY], "@nf", [Net Flows] )
VAR Top1 = TOPN ( 1, T, [@chg], DESC )
RETURN
    "Bar chart splitting " & SELECTEDVALUE ( dim_date[year] ) & " AUM change into net flows and market change by client tier. "
    & CONCATENATEX ( T,
        dim_client[client_tier] & ": " & FORMAT ( [@chg] / 1e6, "$#,0" ) & "M total, "
            & FORMAT ( [@nf] / 1e6, "$#,0" ) & "M from net flows",
        "; ", [@chg], DESC )
    & ". Largest: " & MAXX ( Top1, dim_client[client_tier] ) & "."
```
- **Region version:** copy `Alt Split by Tier` and swap in `dim_advisor[region]`.
- **For the other cards:** follow the Ending AUM pattern.
- **Check:** every number in the alt text must match the visual. If the visual shows $1,581M, the alt text should say $1,581M too, not $1.58B.

## 6. Page 2 dynamic subtitle
```DAX
Subtitle Segment =
SELECTEDVALUE ( dim_client[client_tier], "All tiers" ) & " clients · "
    & SELECTEDVALUE ( dim_date[year], "All years" )
    & IF ( ISFILTERED ( dim_advisor[region] ),
           " · " & SELECTEDVALUE ( dim_advisor[region], "Multiple regions" ) )
```

## Things to test yourself (don't trust the draft)
- [ ] `Market Change` for 2020 shows blank, not the whole balance.
- [ ] The total of the tier and region bars equals the firm card: $2.08B change, $2.01B market, $78M flows.
- [ ] `ALLSELECTED` in the color and alt-text measures responds to your second slicer. Decide whether that's what you want.
- [ ] With **no year** selected, every dynamic title and alt text falls back gracefully.
