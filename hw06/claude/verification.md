# Part D — Verifying Claude's `Top 10 Client Share`

**Measure:** 11, `Top 10 Client Share`. Claude's full prompt and response are in `claude/dax_session.md`.
**Claude's approach:**
1. Fix one snapshot date (`LastSnap`) in the outer filter context.
2. Build a table of the clients in context, each with their AUM on that date (`@AUM`), and drop clients with no balance on that date.
3. Take `TOPN ( 10, … , [@AUM], DESC, dim_client[client_id], ASC )`.
4. Divide the top 10's AUM by the AUM of all clients in that table.

## 1. Did Claude's measure run as written? What did its test query return?
**Yes.** It ran without edits, both as a model measure and in Claude's test query, which defines it in a `DEFINE` block. Claude used my measures table's name at the time, `_Measures (2)`, which it read from the metadata. I renamed the table to `_Measures` afterwards, as the assignment requires; the measure itself is unchanged.

Query A (grand total) returned:

| Last Snap | Clients | Ending AUM | Top 10 Share | Top 10 Share (naive) |
|---|---:|---:|---:|---:|
| 2024-12-01 | 2,325 | 12,729,572,078.86 | **0.0615893** | 0.0615893 |

**Every value matches pandas.**
- Last snapshot is 2024-12-01, with 2,325 clients on it.
- Ending AUM is $12,729,572,078.86.
- Top 10 share is 0.061589.
- The two share columns differ only in the 16th decimal place, which is floating-point noise far below the 0.0001 tolerance.

## 2. Which reconciliation rows prove it
Rows in `reports/measure_reconciliation.csv` for `Top 10 Client Share`. The pandas values come from `scripts/01_reconcile_measures.py`, which ranks clients by `aum` on the slice's last snapshot date and never reads Power BI.

| slice | pandas_value | powerbi_value | match |
|---|---:|---:|---|
| TOTAL | 0.061589 (6.16%) | 0.061589 | True |
| 2024\|HNW | 0.031397 (3.14%) | 0.031397 | True |
| 2024\|Retail | 0.018348 (1.83%) | 0.018348 | True |
| 2024\|UHNW | 0.081264 (8.13%) | 0.081264 | True |

## 3. Edge cases checked
1. **Grand total and departed clients.**
   - The firm's last snapshot is 2024-12-01. 175 clients (all `is_active = False`) left in 2022–2023 and have no balance on that date.
   - Claude's measure removes them before ranking, because their `@AUM` on 2024-12-01 is blank. So the top 10 are chosen only from the 2,325 clients still with us.
   - In pandas I also ranked every client by their *own* last balance (the "naive" approach). No departed client lands in that top 10: 0 of 10. That's why the naive column equals the correct one in this data.
2. **2024 tier table (visual-level filter `year = 2024`).**
   - Each tier row filters `dim_client`, so `VALUES ( dim_client[client_id] )` holds only that tier's clients, and the top 10 is chosen within the tier.
   - The shares differ by tier, as expected: UHNW 8.13%, HNW 3.14%, Retail 1.83%. The tier table on the **Measures** page shows exactly these values, and all three rows match pandas in the reconciliation.
   - If the same 10 clients were used for every tier, UHNW's top-10 dollars would appear as a share of the much smaller Retail total, and Retail would show far more than 1.83%.
3. **By year, including 2022.**
   - Each year uses its own last snapshot (December 1).
   - Clients who left during the year have no December balance, so they drop out of that year's ranking.
   - pandas: 2020 7.04%, 2021 6.38%, 2022 5.53%, 2023 6.04%, 2024 6.16%. The 2024 row equals the grand total, as Claude said it would.
4. **Ties.**
   - At the grand total, client #10 has $74,424,366.68 and #11 has $72,106,567.72, so there is no tie at the cut-off.
   - Claude's `client_id` tiebreaker never comes into play here. It does guarantee exactly 10 clients if a tie ever occurs.
5. **Denominator.**
   - Claude divides by `SUMX ( ClientAUM, [@AUM] )` instead of `[Ending AUM]`. The two are equal unless the fact table has `client_id`s missing from `dim_client`.
   - HW5 `check_keys.py` §3 shows 0 orphan `client_id`s, and Query A shows the two totals match.

## 4. What I changed and why
**Nothing in the DAX.** Claude's measure matched pandas at the grand total, and it already handled the two risks I was most worried about:
- departed clients being ranked on old balances, because it fixes one date first
- ties at #10, because of the `client_id` tiebreaker

It's also slightly more robust than my own draft in `measures.md`. That draft ranked by the last-date balance too, but didn't drop blank clients or break ties. So I adopted Claude's version as measure 11.

## 5. A claim Claude made that I confirmed or refuted
**Claim:** the naive version, `TOPN ( 10, VALUES ( client_id ), [Ending AUM] )`, *"should come out higher at the grand total … if any departed client was large. That gap is the bug."*

**Result: the reasoning is confirmed, but the predicted gap does not appear in this data.**
- **The mechanism is real.** In pandas, ranking by each client's own last balance and summing those balances gives a firm total of $13,149,297,714. That's $419.7M more than Ending AUM, because it includes the 175 departed clients' old balances (Part C(a)).
- **The predicted gap does not show up.** Power BI returned 0.0615893 for both the naive and the correct measure.
- **Why there's no gap.** In pandas, none of the 10 largest balances by "own last snapshot" belongs to a departed client. The departed clients weren't large enough to break into the top 10, so the naive numerator happens to be right.
- **Why Claude's version is still correct to use.** The naive version only works on this data by luck. If a large client leaves, its numerator would include assets we no longer manage, and the share could go above what's real.
