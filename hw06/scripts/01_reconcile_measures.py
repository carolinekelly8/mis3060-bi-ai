"""HW6 Part B: reconcile the Power BI DAX measures with an independent pandas calculation.

Usage (from the hw06/ folder, course venv active):
    python scripts/01_reconcile_measures.py                      # data folder next to the repo
    python scripts/01_reconcile_measures.py "path/to/Wildcat Capital Clean"

Inputs
    Wildcat Capital Clean CSVs  - the source data (never anything exported from Power BI)
    reports/powerbi_values.csv  - the Power BI numbers (measure, slice, value), exported
                                  with powerbi/export_values.dax in DAX query view
Outputs
    reports/pandas_values.csv           - every pandas value (written even if Power BI values are missing)
    reports/measure_reconciliation.csv  - measure, slice, powerbi_value, pandas_value, abs_diff, match

Slice labels (must match the "slice" column in powerbi_values.csv):
    TOTAL           grand total, no filters
    2020 ... 2024   dim_date[year]
    2024|HNW        dim_client[client_tier] = HNW and dim_date[year] = 2024 (likewise Retail, UHNW)
    2024-12         dim_date[year] = 2024 and dim_date[month] = 12

How each DAX pattern is reproduced
    Last balance (LASTNONBLANK): within the slice, take the latest snapshot_date that has rows,
        then use only that date's rows.
    SAMEPERIODLASTYEAR / DATEADD: shift the slice's *calendar window* (from dim_date), keep the
        shifted dates that exist in dim_date, then take the last snapshot inside that window.
    Recompute-and-weight: compute the numerator and denominator over the slice, then divide.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]          # .../mis3060-bi-ai/hw06
REPORTS = HW_DIR / "reports"
DEFAULT_DATA = HW_DIR.parents[1] / "Wildcat Capital Clean"   # C:\MIS3060\Wildcat Capital Clean

CURRENCY_TOL = 0.01          # dollars
RATIO_TOL = 0.0001           # percentages stored as decimals, and Fee Yield in bps
COUNT_TOL = 0                # client counts must match exactly
CURRENCY_MEASURES = {
    "AUM (naive SUM)", "Ending AUM", "Avg AUM per Client", "Ending AUM LY", "Ending AUM PM",
    "Avg Monthly AUM", "Total Fees", "Net Flows",
}
COUNT_MEASURES = {"Ending Clients"}
TEXT_MEASURES = {"Alpha Signal"}
TIERS = ["HNW", "Retail", "UHNW"]


# --------------------------------------------------------------------------- loading
def find_csv(folder: Path, name: str) -> Path:
    """Accept name.csv or a re-downloaded 'name (1).csv'."""
    for candidate in (folder / f"{name}.csv", folder / f"{name} (1).csv"):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"{name}.csv not found in {folder}")


def load(folder: Path):
    snap = pd.read_csv(find_csv(folder, "fact_portfolio_snapshot"), parse_dates=["snapshot_date"])
    fees = pd.read_csv(find_csv(folder, "fact_fees"), parse_dates=["fee_date"])
    txn = pd.read_csv(find_csv(folder, "fact_transactions"), parse_dates=["txn_date"])
    client = pd.read_csv(find_csv(folder, "dim_client"))
    dates = pd.read_csv(find_csv(folder, "dim_date"), parse_dates=["date"])

    # Attributes come from the dimensions (as in Power BI), not from the fact's own year/month columns.
    tier = client[["client_id", "client_tier"]]
    cal = dates[["date", "year", "month"]]
    snap = (snap.drop(columns=["year", "month"])
                .merge(tier, on="client_id", how="left")
                .merge(cal, left_on="snapshot_date", right_on="date", how="left"))
    fees = fees.merge(tier, on="client_id", how="left").merge(cal, left_on="fee_date", right_on="date", how="left")
    txn = txn.merge(tier, on="client_id", how="left").merge(cal, left_on="txn_date", right_on="date", how="left")
    # A fact date missing from dim_date would count in Power BI's grand total but in no year, so stop here.
    for df, col in ((snap, "snapshot_date"), (fees, "fee_date"), (txn, "txn_date")):
        if df["year"].isna().any():
            raise ValueError(f"{df['year'].isna().sum()} rows have a {col} that is missing from dim_date")
        if df["client_tier"].isna().any():
            raise ValueError(f"{df['client_tier'].isna().sum()} rows have a client_id missing from dim_client")
    return snap, fees, txn, dates


# --------------------------------------------------------------------------- slices
class Slice:
    """A filter context: an optional calendar window from dim_date plus an optional client tier."""

    def __init__(self, label, dates: pd.Series, tier=None):
        self.label = label
        self.dates = pd.DatetimeIndex(dates)   # dim_date[date] values visible in this context
        self.tier = tier

    def rows(self, df, date_col):
        out = df[df[date_col].isin(self.dates)]
        if self.tier is not None:
            out = out[out["client_tier"] == self.tier]
        return out

    def shifted(self, dim_dates: pd.DatetimeIndex, years=0, months=0):
        """SAMEPERIODLASTYEAR / DATEADD: shift every visible date, keep those that exist in dim_date."""
        moved = self.dates + pd.DateOffset(years=years, months=months)
        return Slice(self.label, moved[moved.isin(dim_dates)], self.tier)


def make_slices(dates: pd.DataFrame):
    all_dates = dates["date"]
    slices = {"TOTAL": Slice("TOTAL", all_dates)}
    for y in sorted(dates["year"].unique()):
        slices[str(y)] = Slice(str(y), all_dates[dates["year"] == y])
    for t in TIERS:
        slices[f"2024|{t}"] = Slice(f"2024|{t}", all_dates[dates["year"] == 2024], tier=t)
    slices["2024-12"] = Slice("2024-12", all_dates[(dates["year"] == 2024) & (dates["month"] == 12)])
    return slices


# --------------------------------------------------------------------------- measures
def safe_div(a, b):
    """DAX DIVIDE: blank when the denominator is 0 or blank."""
    if a is None or b is None or pd.isna(a) or pd.isna(b) or b == 0:
        return np.nan
    return a / b


def last_rows(snap, s: Slice):
    """Rows at the last snapshot date in the slice (LASTNONBLANK over dim_date[date])."""
    r = s.rows(snap, "snapshot_date")
    if r.empty:
        return r
    return r[r["snapshot_date"] == r["snapshot_date"].max()]


class Measures:
    def __init__(self, snap, fees, txn, dates):
        self.snap, self.fees, self.txn = snap, fees, txn
        self.dim_dates = pd.DatetimeIndex(dates["date"])

    # 0
    def aum_naive_sum(self, s):
        r = s.rows(self.snap, "snapshot_date")
        return r["aum"].sum() if len(r) else np.nan

    # base measures
    def total_fees(self, s):
        r = s.rows(self.fees, "fee_date")
        return r["amount"].sum() if len(r) else np.nan

    def net_flows(self, s):
        r = s.rows(self.txn, "txn_date")
        dep = r.loc[r["txn_type"] == "Deposit", "amount"].sum()
        wd = r.loc[r["txn_type"] == "Withdrawal", "amount"].sum()
        return np.nan if r[r["txn_type"].isin(["Deposit", "Withdrawal"])].empty else dep - wd

    # 1, 2, 3
    def ending_aum(self, s):
        r = last_rows(self.snap, s)
        return r["aum"].sum() if len(r) else np.nan

    def ending_clients(self, s):
        r = last_rows(self.snap, s)
        return r["client_id"].nunique() if len(r) else np.nan

    def avg_aum_per_client(self, s):
        return safe_div(self.ending_aum(s), self.ending_clients(s))

    # 4
    def ending_aum_ly(self, s):
        return self.ending_aum(s.shifted(self.dim_dates, years=-1))

    def aum_yoy(self, s):
        ly = self.ending_aum_ly(s)
        return safe_div(self.ending_aum(s) - ly, ly)

    # 5
    def ending_aum_pm(self, s):
        return self.ending_aum(s.shifted(self.dim_dates, months=-1))

    def aum_mom(self, s):
        pm = self.ending_aum_pm(s)
        return safe_div(self.ending_aum(s) - pm, pm)

    # 6
    def avg_monthly_aum(self, s):
        r = s.rows(self.snap, "snapshot_date")
        return safe_div(r["aum"].sum(), r["snapshot_date"].nunique())

    # 7
    def fee_yield_bps(self, s):
        aum = s.rows(self.snap, "snapshot_date")["aum"].sum()
        return safe_div(self.total_fees(s) * 12 * 10_000, aum)

    # 8
    def organic_growth(self, s):
        return safe_div(self.net_flows(s), self.ending_aum_ly(s))

    # 9
    def weighted_alpha(self, s, include_suspect=False):
        r = last_rows(self.snap, s)
        if not include_suspect:
            r = r[r["is_return_suspect"] != 1]
        r = r[r["active_alpha_ytd"].notna()]
        return safe_div((r["aum"] * r["active_alpha_ytd"]).sum(), r["aum"].sum())

    # 10
    def alpha_signal(self, s):
        a = self.weighted_alpha(s)
        if pd.isna(a):
            return ""
        if a >= 0.02:
            return "Outperforming"
        if a <= -0.02:
            return "Lagging"
        return "In line"

    # 11
    def top10_share(self, s):
        r = last_rows(self.snap, s)
        if r.empty:
            return np.nan
        by_client = r.groupby("client_id")["aum"].sum()
        return safe_div(by_client.nlargest(10).sum(), by_client.sum())


MEASURE_FUNCS = {
    "AUM (naive SUM)": "aum_naive_sum",
    "Total Fees": "total_fees",
    "Net Flows": "net_flows",
    "Ending AUM": "ending_aum",
    "Ending Clients": "ending_clients",
    "Avg AUM per Client": "avg_aum_per_client",
    "Ending AUM LY": "ending_aum_ly",
    "AUM YoY %": "aum_yoy",
    "Ending AUM PM": "ending_aum_pm",
    "AUM MoM %": "aum_mom",
    "Avg Monthly AUM": "avg_monthly_aum",
    "Fee Yield (bps)": "fee_yield_bps",
    "Organic Growth Rate": "organic_growth",
    "AUM-Weighted Alpha": "weighted_alpha",
    "Alpha Signal": "alpha_signal",
    "Top 10 Client Share": "top10_share",
}

# Which measures are checked on which slices (Part B coverage list, plus the naive SUM everywhere it makes sense)
ALL = list(MEASURE_FUNCS)
BY_YEAR = ["AUM (naive SUM)", "Ending AUM", "Ending AUM LY", "AUM YoY %", "Avg Monthly AUM",
           "Fee Yield (bps)", "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal"]
BY_TIER_2024 = ["Ending AUM", "Avg AUM per Client", "Ending AUM LY", "AUM YoY %", "Fee Yield (bps)",
                "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share"]
DEC_2024 = ["Ending AUM", "Ending AUM PM", "AUM MoM %"]


def coverage(slices):
    plan = [("TOTAL", m) for m in ALL]
    plan += [(lbl, m) for lbl in slices if lbl.isdigit() for m in BY_YEAR]
    plan += [(f"2024|{t}", m) for t in TIERS for m in BY_TIER_2024]
    plan += [("2024-12", m) for m in DEC_2024]
    return plan


# --------------------------------------------------------------------------- Power BI side
def parse_number(x):
    """Accept raw numbers or values copied with formatting ($, commas, %, parentheses)."""
    if pd.isna(x):
        return np.nan
    t = str(x).strip()
    if t == "" or t.lower() in {"nan", "(blank)", "blank"}:
        return np.nan
    neg = t.startswith("(") and t.endswith(")")
    t = t.strip("()").replace("$", "").replace(",", "").replace(" ", "")
    pct = t.endswith("%")
    t = t.rstrip("%")
    v = float(t)
    v = v / 100 if pct else v
    return -v if neg else v


def read_powerbi(path: Path) -> pd.DataFrame:
    pbi = pd.read_csv(path, sep=None, engine="python", dtype=str, encoding="utf-8-sig")
    # DAX query view names columns like "[measure]"; normalise to plain names.
    pbi.columns = [c.strip().strip("[]").split("[")[-1].strip("]").lower() for c in pbi.columns]
    missing = {"measure", "slice", "value"} - set(pbi.columns)
    if missing:
        raise ValueError(f"{path.name} is missing column(s): {sorted(missing)}")
    pbi["measure"] = pbi["measure"].str.strip()
    pbi["slice"] = pbi["slice"].str.strip()
    return pbi[["measure", "slice", "value"]]


# --------------------------------------------------------------------------- main
def main():
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DATA
    print(f"pandas {pd.__version__} | data: {data_dir}")
    snap, fees, txn, dates = load(data_dir)
    m = Measures(snap, fees, txn, dates)
    slices = make_slices(dates)

    rows = []
    for lbl, measure in coverage(slices):
        rows.append({"measure": measure, "slice": lbl,
                     "pandas_value": getattr(m, MEASURE_FUNCS[measure])(slices[lbl])})
    pandas_df = pd.DataFrame(rows)
    REPORTS.mkdir(exist_ok=True)
    pandas_df.to_csv(REPORTS / "pandas_values.csv", index=False)
    print(f"Wrote reports/pandas_values.csv ({len(pandas_df)} rows)")

    pbi_path = REPORTS / "powerbi_values.csv"
    if not pbi_path.exists():
        print("reports/powerbi_values.csv not found - export it with powerbi/export_values.dax, then rerun.")
        sys.exit(1)
    pbi = read_powerbi(pbi_path)

    # A duplicated row could hide a mismatch (only one copy would be compared), so refuse to continue.
    dupes = pbi[pbi.duplicated(["measure", "slice"], keep=False)]
    if len(dupes):
        print(f"ERROR: {len(dupes)} duplicate measure/slice rows in powerbi_values.csv - remove them and rerun:")
        print(dupes.to_string(index=False))
        sys.exit(1)

    rec = pandas_df.merge(pbi.rename(columns={"value": "powerbi_value"}), on=["measure", "slice"],
                          how="left", indicator=True)
    rec["exported"] = rec.pop("_merge") == "both"
    extra = pbi.merge(pandas_df, on=["measure", "slice"], how="left", indicator=True)
    extra = extra[extra["_merge"] == "left_only"]
    if len(extra):   # their pandas twins show up below as unmatched rows, so the run still fails
        print(f"NOTE: {len(extra)} Power BI rows have no pandas twin (check measure/slice spelling):")
        print(extra[["measure", "slice"]].to_string(index=False))

    out = []
    for r in rec.itertuples(index=False):
        if not r.exported:                       # row missing from powerbi_values.csv
            out.append([r.measure, r.slice, np.nan, r.pandas_value, np.nan, False])
        elif r.measure in TEXT_MEASURES:         # compare labels as text; blank == blank
            pb = "" if pd.isna(r.powerbi_value) else str(r.powerbi_value).strip()
            out.append([r.measure, r.slice, pb, r.pandas_value, np.nan, pb == r.pandas_value])
        else:
            pb = parse_number(r.powerbi_value)
            pdv = float(r.pandas_value)
            tol = (CURRENCY_TOL if r.measure in CURRENCY_MEASURES
                   else COUNT_TOL if r.measure in COUNT_MEASURES else RATIO_TOL)
            if pd.isna(pb) and pd.isna(pdv):     # both blank (e.g. LY for 2020) is a match
                out.append([r.measure, r.slice, pb, pdv, np.nan, True])
            elif pd.isna(pb) or pd.isna(pdv):
                out.append([r.measure, r.slice, pb, pdv, np.nan, False])
            else:
                diff = abs(pb - pdv)
                out.append([r.measure, r.slice, pb, pdv, diff, bool(diff <= tol)])

    result = pd.DataFrame(out, columns=["measure", "slice", "powerbi_value", "pandas_value", "abs_diff", "match"])
    result.to_csv(REPORTS / "measure_reconciliation.csv", index=False, float_format="%.10g")

    n_ok = int(result["match"].sum())
    print(f"Wrote reports/measure_reconciliation.csv: {len(result)} rows, {n_ok} match, {len(result) - n_ok} do not")
    if n_ok < len(result):
        print(result[~result["match"]].to_string(index=False))
        sys.exit(1)
    print("All rows match.")


if __name__ == "__main__":
    main()
