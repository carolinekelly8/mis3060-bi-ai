"""KPI functions, mirroring the Assignment 6 DAX measures. No Streamlit code in this file.

Balances (aum, clients) use the LAST month in the selection and are never summed across months.
Flows (fees, net flows) are summed. Rates are recomputed from sums, never averaged.
"""
import math

import pandas as pd

NAN = float("nan")
ALPHA_THRESHOLD = 0.02      # +/- 2 percentage points, same as Assignment 6
FEE_GAP_THRESHOLD = 2.0     # +/- 2 basis points against the firm rate


def _divide(top, bottom):
    """Top / bottom, or NaN when the bottom is zero or missing."""
    return NAN if pd.isna(bottom) or bottom == 0 else float(top) / float(bottom)


def _last_month(df):
    """Only the rows of the last month in the selection."""
    return df[df["month"] == df["month"].max()]


def ending_aum(df):
    """Ending AUM: total balance in the last month of the selection (NaN if no rows)."""
    return NAN if df.empty else float(_last_month(df)["aum"].sum())


def ending_clients(df):
    """Ending clients: number of clients in the last month of the selection."""
    return 0 if df.empty else int(_last_month(df)["clients"].sum())


def total_fees(df):
    """Total fees: sum of fee amounts over the selection."""
    return float(df["fees"].sum())


def net_flows(df):
    """Net flows: Deposits minus Withdrawals, summed over the selection."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Effective fee rate (bps): fees x 12 x 10,000 / sum of billed AUM (aum_basis)."""
    return _divide(df["fees"].sum() * 12 * 10_000, df["aum_basis"].sum())


def fee_yield_bps(df):
    """Fee yield (bps): fees x 12 x 10,000 / sum of monthly AUM, billed or not."""
    return _divide(df["fees"].sum() * 12 * 10_000, df["aum"].sum())


def growth_split(df, year):
    """Split one year's AUM change into net flows and market change (NaN if no prior year)."""
    this_year = df[df["year"] == year]
    aum, aum_ly = ending_aum(this_year), ending_aum(df[df["year"] == year - 1])
    flows = net_flows(this_year)
    return {
        "ending_aum": aum,
        "ending_aum_ly": aum_ly,
        "aum_change": aum - aum_ly,                  # NaN when there is no prior year
        "aum_yoy_pct": _divide(aum - aum_ly, aum_ly),
        "net_flows": flows,
        "market_change": (aum - aum_ly) - flows,
        "organic_growth_rate": _divide(flows, aum_ly),
    }


def growth_by(df, year, column):
    """The growth split for every value of one column (e.g. tier or region), as a table."""
    rows = [{column: name, **growth_split(part, year)}
            for name, part in df.groupby(column, observed=True)]
    return pd.DataFrame(rows)


def weighted_alpha(df):
    """AUM-weighted alpha (YTD) at the last month of the selection, suspect returns excluded."""
    if df.empty:
        return NAN
    last = _last_month(df)
    return _divide(last["alpha_num"].sum(), last["alpha_den"].sum())


def alpha_signal(alpha):
    """Outperforming if alpha >= +2%, Lagging if <= -2%, otherwise In line (n/a if missing)."""
    if pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_THRESHOLD:
        return "Outperforming"
    return "Lagging" if alpha <= -ALPHA_THRESHOLD else "In line"


def fee_gap_flag(gap_bps):
    """Above firm if the gap is >= +2 bps, Below firm if <= -2 bps, otherwise In line."""
    if pd.isna(gap_bps):
        return "n/a"
    if gap_bps >= FEE_GAP_THRESHOLD:
        return "Above firm"
    return "Below firm" if gap_bps <= -FEE_GAP_THRESHOLD else "In line"


def money(value):
    """Format dollars as $12.73B / $77.5M / $4.2K, sign first for negatives, n/a if missing."""
    if value is None or pd.isna(value) or math.isinf(value):
        return "n/a"
    size = abs(value)
    # Cut-offs sit just below each unit so rounding never shows $1000.0M or $1000.0K
    if size >= 999.95e6:
        text = f"${size / 1e9:,.2f}B"
    elif size >= 999.95e3:
        text = f"${size / 1e6:,.1f}M"
    elif size >= 999.5:
        text = f"${size / 1e3:,.1f}K"
    else:
        text = f"${size:,.0f}"
    return f"-{text}" if value < 0 and text != "$0" else text


def percent(value, digits=1):
    """Format a fraction as a percentage, n/a if missing."""
    return "n/a" if value is None or pd.isna(value) else f"{value * 100:.{digits}f}%"
