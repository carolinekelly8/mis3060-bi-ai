# HW6 — DAX Measure Library: AUM & Performance

MIS3060 Business Intelligence with AI · Villanova University

## Structure

```
hw06/
├── README.md                         this file
├── powerbi/
│   ├── hw06.pbix                     posted Wildcat_Star_Model + _Measures table + "Measures" report page
│   ├── measures.md                   Part A documentation and Part C answers
│   └── export_values.dax             DAX query-view queries that export every value the reconciliation needs
├── scripts/
│   └── 01_reconcile_measures.py      Part B: independent pandas recomputation + reconciliation
├── reports/
│   ├── powerbi_values.csv            Power BI numbers (measure, slice, value), exported with export_values.dax
│   ├── pandas_values.csv             every pandas value (written by the script)
│   └── measure_reconciliation.csv    measure, slice, powerbi_value, pandas_value, abs_diff, match
└── claude/
    ├── model_metadata.md             INFO.VIEW exports (Part D step 1)
    ├── dax_session.md                prompt(s) and Claude's full response(s) (Part D step 2)
    └── verification.md               how I verified Claude's measure (Part D step 3)
```

## How to run

From the `hw06/` folder, with the course virtual environment active (needs `pandas`):

```
python scripts/01_reconcile_measures.py
python scripts/01_reconcile_measures.py "path/to/Wildcat Capital Clean"
```

- **Data location:** with no argument, the script reads `C:\MIS3060\Wildcat Capital Clean\`, the folder next to this repo. The data isn't committed. The script accepts `name.csv` or a re-downloaded `name (1).csv`.
- **What it writes:** `reports/pandas_values.csv` always. Then it reads `reports/powerbi_values.csv` and writes `reports/measure_reconciliation.csv`.
- **Exit status:** 0 when every row matches. 1 when a row doesn't match (those rows are printed) or the Power BI file is missing.
- **Tolerance:** 0.01 for currency measures, exact for `Ending Clients`, 0.0001 for ratios and bps.
- **Blanks:** a blank on both sides counts as a match, e.g. `Ending AUM LY` for 2020. `Alpha Signal` is compared as text.

**Independence.** The pandas side never reads anything from Power BI. It rebuilds each DAX pattern from the CSVs:
- **Last balance:** the latest `snapshot_date` with rows in the slice.
- **SAMEPERIODLASTYEAR / DATEADD:** shift the slice's `dim_date` window and keep only dates that exist in `dim_date`.
- **Recompute-and-weight:** numerator and denominator over the slice, then divide.

Year, month and tier come from `dim_date` and `dim_client`, as in the model, not from the fact table's own `year`/`month` columns.

**Getting `powerbi_values.csv`:**
1. Open `hw06.pbix` and go to DAX query view.
2. Paste `powerbi/export_values.dax` and run **Query 1** (82 numeric rows), then **Query 2** (9 Alpha Signal rows).
3. Copy both result grids into one Excel sheet under a single `measure, slice, value` header row, and save it as `reports/powerbi_values.csv`.

The script accepts DAX-style headers (`[measure]`) and comma- or tab-separated files.

## Coverage — 91 rows

| Slice | Measures |
|---|---|
| `TOTAL` | all 16: naive SUM, Total Fees, Net Flows, measures 1–11 including LY/YoY and PM/MoM |
| `2020` … `2024` | naive SUM, 1, 4 (LY, YoY), 6, 7, 8, 9, 10 |
| `2024\|HNW`, `2024\|Retail`, `2024\|UHNW` | 1, 3, 4 (LY, YoY), 7, 8, 9, 10, 11 |
| `2024-12` | Ending AUM, Ending AUM PM, AUM MoM % |

**Result:** 91 rows, **all 91 match** (`reports/measure_reconciliation.csv`).

## Mismatches and fixes

All 91 rows matched on the first run, so neither side needed fixing. Largest difference: floating-point noise far below the tolerances (the largest is $0.0002 on the $566.7B naive SUM).

## Claude Code review findings

The script was reviewed with Claude (the Claude Code agent in the Claude app) before committing. I asked it to check `scripts/01_reconcile_measures.py` against the Part B requirements (independence from Power BI, required slices, CSV structure, tolerance) and to flag anything that could let a mismatch pass silently. It read the script line by line and tested the failure paths with deliberately broken copies of `powerbi_values.csv`.

| # | Severity | Finding | Action |
|---|---|---|---|
| 1 | Must-fix | Duplicate `measure`/`slice` rows in `powerbi_values.csv` only printed a warning, and the script kept the first copy. If a re-export appended a second, wrong value, only one copy would be compared, so a mismatch could be hidden. | The script now stops with an error and lists the duplicates. Tested by appending a duplicate row. |
| 2 | Should-fix | The check that every fact date exists in `dim_date` used `assert`, which Python skips when run with `-O`. A fact row outside `dim_date` would count in Power BI's grand total but in no year, so the totals and years would disagree. | Replaced with an explicit `ValueError`. Added the same check for `client_id`s missing from `dim_client`; a missing tier would quietly drop rows from the tier slices. |
| 3 | Should-fix | `Ending Clients` was compared with the currency tolerance (0.01). A headcount is an integer and should match exactly. | Added a separate count tolerance of 0 for `Ending Clients`. |
| 4 | Confirmed OK | **Independence:** every pandas value is computed from the CSVs and written to `pandas_values.csv` *before* `powerbi_values.csv` is opened. | No change. |
| 5 | Confirmed OK | **Coverage:** all required slices are present. That's every measure at the grand total; 1, 4, 6–10 by year; 1, 3, 4, 7–11 by tier for 2024; measure 5 for December 2024; and the naive SUM. 91 rows in total. | No change. |
| 6 | Confirmed OK | **Missing or misspelled rows:** a measure/slice row missing from the Power BI export is marked `match = False`. Tested by deleting two rows; both were flagged. | No change. |
| 7 | Confirmed OK | **Blanks:** a blank on both sides counts as a match, and a blank on one side only does not. `Ending AUM LY`, `AUM YoY %` and `Organic Growth Rate` for 2020 are correctly blank on both sides. | No change. |
| 8 | Note | `Fee Yield (bps)` uses the ratio tolerance (0.0001), which in basis points is very strict. It still matches, to about 1e-13 bps. | Kept, because the stricter test is the safer one. |

After the fixes the script was rerun: **91 rows, all match.**

## Notes

- **The model:** `hw06.pbix` is the posted `Wildcat_Star_Model.pbix`. That's the HW5 model: 8 tables, 11 relationships, `dim_date` marked as the date table on `dim_date[date]`.
- **`_Measures` table:** it holds the two base measures (`Total Fees`, `Net Flows`) plus measures 0–11.
- **File size:** `hw06.pbix` is about 22 MB, under GitHub's 100 MB limit.
- **How the script was written:** drafted with Claude, run locally, and reviewed with Claude before committing (see above).
