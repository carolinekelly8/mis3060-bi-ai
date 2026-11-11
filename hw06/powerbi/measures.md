# HW6 — DAX Measure Library: AUM & Performance

All measures live in the `_Measures` table of `powerbi/hw06.pbix`. Numbers quoted below come from `scripts/01_reconcile_measures.py` (pandas, computed straight from the `Wildcat Capital Clean` CSVs) and are checked against Power BI in `reports/measure_reconciliation.csv`.

**Additivity patterns** (from Assignment 5 Part C):
- **SUM:** fully additive. A plain SUM is correct over any filter (`fact_fees[amount]`, `fact_transactions[amount]` within a `txn_type`).
- **Last balance:** semi-additive. `aum` is a balance, so it is summed across clients for **one** snapshot date and never summed across dates.
- **Recompute-and-weight:** non-additive ratios. Build the numerator and denominator over the current filter, then divide. Never sum or average the stored ratios.

Data facts the measures rely on:
- Snapshots are dated the **1st of each month**, from 2020-01-01 to 2024-12-01 (60 dates).
- `active_alpha_ytd` is a **decimal** (0.02 = 2%).
- Deposits and withdrawals are stored as **positive** amounts, so their direction comes from `txn_type`.

---

## Part A — Measures

### Base measures (from the ICEs)
```DAX
Total Fees = SUM ( fact_fees[amount] )

Net Flows = CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
          - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )
```
- **Pattern:** SUM, filtered by `txn_type` for Net Flows. Format: Currency, 0 decimals.
- **Meaning:** total fee revenue, and the new money clients put in minus the money they took out.

### 0. AUM (naive SUM) — WRONG, do not use on a report
```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```
- **Pattern:** SUM, which is the wrong pattern for a balance.
- **Why it's wrong:** it adds up every monthly balance, so a year counts the same assets 12 times. For 2024 it shows $135.5B, while Wildcat actually managed $12.7B at year-end.
- Kept only to show the trap. pandas makes the same mistake with `aum.sum()`.

### 1. Ending AUM
```DAX
Ending AUM =
VAR LastSnap =
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
RETURN
    CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnap )
```
- **Pattern:** last balance. Format: Currency, 0 decimals.
- **Meaning:** the assets we manage on the last snapshot date in the selected period: the firm's "balance sheet" number.
- **Filter context:** `LASTNONBLANK` scans the dates visible in the current filter and keeps the latest one that has snapshot rows for the clients in context. Only that day's balances are summed.

### 2. Ending Clients
```DAX
Ending Clients =
VAR LastSnap =
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
RETURN
    CALCULATE ( DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ), LastSnap )
```
- **Pattern:** last balance (a headcount is also a balance). Format: Whole number.
- **Meaning:** how many clients have money with us on the last snapshot date of the period.

### 3. Avg AUM per Client
```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```
- **Pattern:** recompute-and-weight, as a ratio of two last balances. Format: Currency, 0 decimals.
- **Meaning:** the typical relationship size at period end. Use it to compare tiers or to track whether clients are getting bigger.

### 4. Ending AUM LY, AUM YoY %
```DAX
Ending AUM LY = CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )

AUM YoY % = DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```
- **Pattern:** last balance, shifted one year back; YoY % is recompute-and-weight. Format: Currency / Percentage, 2 decimals.
- **Meaning:** our balance a year earlier, and how much the book grew over the year, from markets and new money combined.
- **Filter context:** `SAMEPERIODLASTYEAR` shifts the visible dates back one year, then `[Ending AUM]` finds the last snapshot inside that shifted window.
  - The shifted filter replaces the year filter, because `dim_date` is marked as a date table.
  - 2020 is blank, because there is no 2019 data.

### 5. Ending AUM PM, AUM MoM %
```DAX
Ending AUM PM = CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )

AUM MoM % = DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```
- **Pattern:** last balance, shifted one month back; MoM % is recompute-and-weight. Format: Currency / Percentage, 2 decimals.
- **Meaning:** last month's balance and the month-over-month change. December 2024 is +4.25%, from $12.21B to $12.73B.

### 6. Avg Monthly AUM
```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```
- **Pattern:** recompute-and-weight: the sum of balances divided by the number of snapshot dates. Format: Currency, 0 decimals.
- **Meaning:** the average assets we managed during the period. This is the right base for anything earned over time, such as fees. 2024: $11.29B, against $12.73B at year-end.

### 7. Fee Yield (bps)
```DAX
Fee Yield (bps) =
DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )
```
- **Pattern:** recompute-and-weight across **two fact tables**. Both `fact_fees` and `fact_portfolio_snapshot` are filtered by the same `dim_date` and `dim_client`. Format: Decimal, 1 decimal.
- **Meaning:** annual fee revenue per dollar of AUM, in basis points. 2024: 43.2 bps firm-wide, 82.8 for Retail and 36.1 for UHNW.
- **Why the formula works:** Σaum over *n* months = *n* × average AUM, and Total Fees × 12 / *n* = annualized fees. So this is annualized fees ÷ average AUM.

### 8. Organic Growth Rate
```DAX
Organic Growth Rate = DIVIDE ( [Net Flows], [Ending AUM LY] )
```
- **Pattern:** recompute-and-weight: a flow divided by a balance. Format: Percentage, 2 decimals.
- **Meaning:** the growth from clients' new money alone, excluding market moves. 2024: 0.73% firm-wide, against 19.6% total AUM growth.

### 9. AUM-Weighted Alpha
```DAX
AUM-Weighted Alpha =
VAR LastSnap =
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
RETURN
    CALCULATE (
        DIVIDE (
            SUMX ( fact_portfolio_snapshot,
                   fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
            SUM ( fact_portfolio_snapshot[aum] )
        ),
        LastSnap,
        fact_portfolio_snapshot[is_return_suspect] <> 1,
        NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
    )
```
- **Pattern:** recompute-and-weight (Σ aum × alpha ÷ Σ aum), at the last balance date only. Format: Percentage, 2 decimals.
- **Meaning:** how the average client dollar did against its benchmark year-to-date. 2024: +1.45%.
- **Filter context:** the last snapshot date is chosen using **all** rows. The suspect and blank-alpha rows are then removed from both the numerator and the denominator.

### 10. Alpha Signal
```DAX
Alpha Signal =
VAR a = [AUM-Weighted Alpha]
RETURN
    SWITCH ( TRUE (),
        ISBLANK ( a ), BLANK (),
        a >= 0.02, "Outperforming",
        a <= -0.02, "Lagging",
        "In line" )
```
- **Pattern:** a label on top of measure 9, which is recompute-and-weight. Thresholds are ±0.02 because alpha is stored as a decimal. Format: Text.
- **Meaning:** a plain-English flag for whether we are beating benchmarks. 2022 and 2024 Retail are "Outperforming"; everything else is "In line".

### 11. Top 10 Client Share  *(drafted with Claude Desktop in Part D, adopted unchanged; see `claude/`)*
```DAX
Top 10 Client Share =
VAR LastSnap =                          -- one date, picked in the visual's context (same logic as [Ending AUM])
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
VAR ClientAUM =                         -- every client in context, valued at that one date
    FILTER (
        ADDCOLUMNS (
            VALUES ( dim_client[client_id] ),
            "@AUM", CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnap )
        ),
        NOT ISBLANK ( [@AUM] )          -- drops departed / not-yet-joined clients
    )
VAR Top10 =
    TOPN ( 10, ClientAUM, [@AUM], DESC, dim_client[client_id], ASC )   -- client_id breaks ties
VAR Top10AUM = SUMX ( Top10, [@AUM] )
VAR TotalAUM = SUMX ( ClientAUM, [@AUM] )   -- equals [Ending AUM] in the same cell
RETURN
    DIVIDE ( Top10AUM, TotalAUM )
```
- **Pattern:** recompute-and-weight: a last balance for a subset divided by the last balance for everyone. Format: Percentage, 2 decimals.
- **Meaning:** concentration risk, i.e. how much of the book walks out if our 10 biggest relationships leave. Overall: 6.16%; UHNW in 2024: 8.13%.
- **Filter context:**
  - `LastSnap` is fixed once, in the visual's context, and every client is valued at that single date. A departed client therefore has a blank `@AUM` and is dropped; it is never ranked on an old balance.
  - `VALUES ( dim_client[client_id] )` holds only the clients in the current filter, for example one tier, so the top 10 are chosen **within** that filter.
  - The `client_id` tiebreaker keeps the result to exactly 10 clients. There is no tie here anyway: #10 has $74.4M and #11 has $72.1M.
  - The denominator equals `[Ending AUM]`, because there are no orphan `client_id`s (HW5 §3).

---

## Part C — Design questions

### (a) `Ending AUM` vs `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )` with no filters

| | Value |
|---|---:|
| `Ending AUM` | **$12,729,572,079** |
| `SUMX ( VALUES ( client_id ), [Ending AUM] )` | **$13,149,297,714** |
| Difference | **$419,725,635** |

- **Why the totals differ:** SUMX runs `[Ending AUM]` once per client. Inside each iteration, `LASTNONBLANK` finds **that client's own** last snapshot. For the 2,325 clients still with us that is 2024-12-01. For the **175 clients who left** (all have `is_active = False`; 13 last appear in 2022 and 162 in 2023), it is their final month before leaving.
- **What the extra $419.7M is:** money those 175 clients took with them. It is not with Wildcat today.
- `Ending AUM` evaluates the date logic once for the whole firm, finds 2024-12-01, and sums only the balances on that date.
- **`Ending AUM` answers "How much do we manage today?"** The SUMX version mixes balances from different dates, the same mistake as the naive SUM in a quieter form.

### (b) Why 2024 `Fee Yield (bps)` is lower than the ICE 9 `Effective Fee Rate (bps)`

ICE 9's `Effective Fee Rate (bps)` = Σ`fact_fees[amount]` × 12 × 10,000 ÷ Σ`fact_fees[aum_basis]`, which is the formula from my HW5 Part C.

| 2024 | Fees | Denominator | bps |
|---|---:|---|---:|
| Effective Fee Rate | $48.71M | Σ `aum_basis`, from fact_fees = $128.39B | **45.53** |
| Fee Yield | $48.71M | Σ `aum`, from fact_portfolio_snapshot = $135.46B | **43.15** |

The numerator is the same, so the gap must be in the denominator. In pandas I matched every 2024 snapshot row to `fact_fees` on `client_id` + date:
- 27,900 snapshot client-months, of which **26,216 have a fee row and 1,684 have none**. Those 1,684 carry $7.07B of summed AUM, or **5.2%** of the 2024 denominator.
- Every fee row has a matching snapshot (0 orphans), and where both exist **`aum_basis` equals `aum` on 100% of rows**.
- Fee Yield computed on only the matched rows is exactly **45.53 bps**, which is the Effective Fee Rate. So the entire gap is the client-months with no fee.
- The missing rows aren't whole clients: every 2024 client has at least one fee, but 1,082 clients are missing some months. They're spread across all tiers (Retail 1,054, HNW 472, UHNW 158) and all months.
- The same gap appears every year: 3.3%–6.0% of AUM from 2020 to 2024.

**Data limitation:** `fact_fees` doesn't cover every client-month we manage.
- About 5% of AUM-months have no fee, and the data can't say whether those fees were waived, billed elsewhere (`fact_transactions` "Advisory Fee" debits don't reconcile, per HW5), or simply missing.
- The two measures answer different questions:
  - **Effective Fee Rate** is the price we charge on *billed* assets.
  - **Fee Yield** is what we earn on *all* assets.
- If the missing rows are a data gap rather than waivers, Fee Yield understates revenue yield by about 2.4 bps.

### (c) Why `AUM-Weighted Alpha` uses the last snapshot only, and why it excludes `is_return_suspect = 1`

**Why the last snapshot:**
- `active_alpha_ytd` is **year-to-date**: it resets every January and accumulates through December. The 2024 AUM-weighted alpha by month goes −0.01%, −0.02%, … 0.57%, 0.83%, **1.45%**.
- Only the last snapshot of a period holds the whole period's alpha.
- Summing or averaging across months mixes 1-month, 2-month, … 12-month horizons. Averaging all twelve 2024 months gives 0.32%, which understates the year's actual 1.45% by more than 1 point.
- At the grand total, the last snapshot is December 2024, so the figure is 2024 YTD alpha.

**Why exclude suspects:**
- The flagged rows carry impossible values. At the last snapshot, the 148 suspect rows have a mean alpha of 231% and a maximum of 7,134%.
- They are data errors, not performance. One of them can outweigh thousands of real clients in an average.

**Same rows, compared (grand total = 2024-12-01 snapshot):**

| | Value |
|---|---:|
| AUM-weighted, suspects excluded (the measure) | **1.45%** |
| Simple mean, same 2,177 rows (suspects excluded) | **0.88%** |
| AUM-weighted, suspects **included** | **1.67%** |
| *(Simple mean with suspects included, for context)* | *15.56%* |

- **Weighted vs simple:** the weighted figure is higher than the simple mean, so larger clients beat their benchmarks by more than small ones.
- **Including suspects:** with weighting, the 148 suspect rows hold only $15.5M of AUM, so they move the answer by 0.22 points. Unweighted, they push the mean to 15.6%. The flag matters most for unweighted averages.

### (d) Organic Growth Rate by client tier, 2024

| Tier | Net Flows | Ending AUM LY | **Organic Growth** | **AUM YoY %** | YoY − Organic (≈ market) |
|---|---:|---:|---:|---:|---:|
| Retail | $44.2M | $0.45B | **9.87%** | 19.13% | 9.3 pts |
| HNW | $25.2M | $2.13B | **1.18%** | 19.64% | 18.5 pts |
| UHNW | $8.1M | $8.07B | **0.10%** | 19.59% | 19.5 pts |
| Firm | $77.5M | $10.64B | **0.73%** | 19.58% | 18.9 pts |

**What it says:**
- All three tiers grew about 19–20% in 2024, but almost all of that came from the market, not new money.
- **Net new money comes mainly from Retail.** Retail is the only tier where organic growth is meaningful, 9.9%, and it brought in the most net dollars ($44.2M of the firm's $77.5M).
- UHNW is 76% of the book ($9.65B) but its net flows are almost zero (0.1%). Its 19.6% growth is almost entirely market performance on assets we already had.

**What it does not tell you:**
1. **Dollar impact vs rate.** Retail's 9.9% is on a small base. Net flows are $77.5M firm-wide, against $2.08B of total AUM growth.
2. **Gross activity.** Retail's net $44M is $245M of deposits minus $201M of withdrawals, so a lot of money moves in and out. A net rate hides that churn.
3. **New vs existing clients.** Each tier has the same number of clients at the end of 2023 and 2024 (Retail 1,394, HNW 687, UHNW 244). The flows come from existing clients adding money, not from winning new ones. The rate alone can't show that.
4. **Value to the firm.** Retail pays 82.8 bps and UHNW 36.1 bps (Fee Yield), so a dollar of Retail flow earns more than twice as much as a UHNW dollar. Organic growth ignores that.
5. **Tier history.** `dim_client[client_tier]` is the client's current tier, so a client who moved tiers is analysed under today's tier for all past years.
6. **Skill vs luck.** "YoY − Organic" mixes market returns with any other change in balances; it isn't a clean measure of investment skill. Alpha (measure 9) is the better gauge.
