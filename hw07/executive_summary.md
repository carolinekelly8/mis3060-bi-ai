# Executive Summary — Where Did 2024 Growth Come From?

Wildcat Capital ended 2024 with $12.73B in assets under management, up 19.6% from $10.64B, a gain of $2.08B. Almost all of that came from markets rather than new money. Market change added $2.01B, about 96% of the increase. Net new money (deposits minus withdrawals) added only $77.5M, an organic growth rate of 0.73%.

The dollars came mainly from our largest clients. UHNW assets rose $1.58B, of which just $8.1M was net new money. HNW rose $418M, with $25.2M of net flows. Retail is the exception: its $86M gain was 52% new money ($44.2M), so it is the only tier where client inflows drive growth. By region, the Northeast (+$735M) and Mid-Atlantic (+$621M) led. In every region, net flows were under 5% of the gain.

The takeaway is that 2024's growth was a strong market year, not a sales year. If markets flatten, our growth will too unless we raise net flows, especially among HNW and UHNW clients.

One caution: Market Change is simply the part of the AUM change not explained by net flows. It includes fees and other cash effects as well as investment performance, so it overstates pure market return slightly.

*(193 words)*

## Audit table

All values are 2024 unless noted. "Reconciliation row" is the `measure, slice` row in `reports/kpi_reconciliation.csv`. Every row there matches Power BI and pandas.

| # | Number or claim in the summary | Measure | Reconciliation row(s) | Check | Status |
|---|---|---|---|---|---|
| 1 | AUM of $12.73B at the end of 2024 | Ending AUM | Ending AUM, 2024 = 12,729,572,078.86 | rounds to $12.73B | Correct |
| 2 | Up 19.6% | AUM YoY % | AUM YoY %, 2024 = 0.19583 | 19.58% → 19.6% | Correct |
| 3 | From $10.64B | Ending AUM LY | Ending AUM LY, 2024 = 10,644,971,737.00 | $10.64B | Correct |
| 4 | A gain of $2.08B | AUM Change = Ending AUM − Ending AUM LY | rows 1 and 3 | 12,729.57M − 10,644.97M = 2,084.60M | Correct |
| 5 | Market change added $2.01B | Market Change | Market Change, 2024 = 2,007,087,286.60 | $2.01B | Correct |
| 6 | About 96% of the increase | Market Change ÷ AUM Change | rows 4 and 5 | 2,007.09 ÷ 2,084.60 = 96.3% | Correct |
| 7 | Net new money $77.5M | Net Flows | Net Flows, 2024 = 77,513,055.26 | $77.5M | Correct |
| 8 | Organic growth rate 0.73% | Organic Growth Rate | Organic Growth Rate, 2024 = 0.007282 | 0.73% | Correct |
| 9 | UHNW rose $1.58B | AUM Change (UHNW) | Ending AUM and Ending AUM LY, 2024\|UHNW | 9,647.60M − 8,067.02M = 1,580.58M | Correct |
| 10 | UHNW: $8.1M net new money | Net Flows | Net Flows, 2024\|UHNW = 8,101,601.39 | $8.1M | Correct |
| 11 | HNW rose $418M | AUM Change (HNW) | Ending AUM and Ending AUM LY, 2024\|HNW | 2,548.52M − 2,130.15M = 418.37M | Correct |
| 12 | HNW: $25.2M net flows | Net Flows | Net Flows, 2024\|HNW = 25,227,406.26 | $25.2M | Correct |
| 13 | Retail gained $86M | AUM Change (Retail) | Ending AUM and Ending AUM LY, 2024\|Retail | 533.45M − 447.80M = 85.66M → $86M | Correct |
| 14 | Retail: 52% new money ($44.2M) | Flow Share of Growth; Net Flows | Net Flows, 2024\|Retail = 44,184,047.61; row 13 | 44.18 ÷ 85.66 = 51.6% → 52% | Correct |
| 15 | Retail is the only tier where inflows drive growth | Flow Share of Growth by tier | rows 9–14 | Retail 52%, HNW 25.23 ÷ 418.37 = 6.0%, UHNW 8.10 ÷ 1,580.58 = 0.5% | Correct (2024 only) |
| 16 | Northeast +$735M | AUM Change (region) | Ending AUM and Ending AUM LY, 2024\|Northeast | 4,530.74M − 3,795.46M = 735.28M | Correct |
| 17 | Mid-Atlantic +$621M | AUM Change (region) | Ending AUM and Ending AUM LY, 2024\|Mid-Atlantic | 3,763.92M − 3,142.94M = 620.98M | Correct |
| 18 | Net flows under 5% of each region's gain | Flow Share of Growth by region | Net Flows, Ending AUM and Ending AUM LY for the 5 region slices | Northeast 4.4%, Mid-Atlantic 3.6%, Southeast 3.4%, Midwest 3.0%, West 2.7% | **Corrected.** The first draft said "3–4%", which the West (2.7%) and the Northeast (4.4%) contradict. It was changed to "under 5%". |
| 19 | Limitation: Market Change includes fees and other cash effects | Market Change definition | the caveat text on Page 1 and in `data/README.md` | definition check | Correct |

