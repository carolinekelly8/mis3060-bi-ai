# growth_extract.csv

Built by `scripts/00_make_extract.py` with pandas, straight from the `Wildcat Capital Clean` source CSVs (not exported from Power BI).

**Grain:** one row per **year × client tier × region**. 5 years (2020–2024) × 3 tiers × 5 regions = **75 rows**.
- `region` is `dim_advisor[region]`. Each fact row's `advisor_id` is joined to `dim_advisor`, the same relationship the Power BI model uses. (Every fact row's `advisor_id` equals the client's `dim_client[advisor_id]`, so you'd get the same region either way.)
- `year` comes from `dim_date`, and `client_tier` comes from `dim_client`. Note that `client_tier` is the client's **current** tier, not their tier at the time.

| Column | Type | Definition | Matching measure |
|---|---|---|---|
| `year` | key | Calendar year (`dim_date[year]`) | — |
| `client_tier` | key | `dim_client[client_tier]`: HNW, Retail, UHNW | — |
| `region` | key | `dim_advisor[region]` | — |
| `ending_aum` | **balance** | AUM on the year's last snapshot. Snapshots are dated the 1st of each month, so the "December snapshot" is YYYY-12-01. | `[Ending AUM]` |
| `ending_aum_ly` | **balance** | The same balance one year earlier. **Blank for 2020**, because there's no 2019 data. | `[Ending AUM LY]` |
| `net_flows` | **flow** | Deposits − withdrawals, by `txn_date`, summed over the calendar year | `[Net Flows]` |
| `market_change` | **flow** (derived) | `ending_aum − ending_aum_ly − net_flows`. **Blank for 2020.** | `[Market Change]` |

## Adding rows up: what's safe and what isn't
- **Balances (`ending_aum`, `ending_aum_ly`):** within **one year**, you can add them across tiers and regions. You can **never** add them across years, because that counts the same assets once per year.
- **Flows (`net_flows`, `market_change`):** you can add them across tiers, regions *and* years. For example, 2021–2024 net flows add up to the total new money over four years.
- `market_change` is a residual. It covers investment performance **plus** fees and any other cash effects that aren't deposits or withdrawals, so it isn't a pure measure of market return.

## Check against HW6 (2024, firm level)
| | Extract (sum of 2024 rows) | HW6 measure |
|---|---:|---:|
| ending_aum | 12,729,572,078.86 | Ending AUM 12,729,572,078.86 |
| ending_aum_ly | 10,644,971,737.00 | Ending AUM LY $10.64B |
| net_flows | 77,513,055.26 | Net Flows $77.5M |
| market_change | 2,007,087,286.60 | — (new measure) |
